import base64
import logging
import mimetypes
import os
import threading
from typing import Literal

import cv2
import numpy as np
import pymupdf
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests as google_auth_requests
from google.oauth2 import id_token as google_id_token
from openai import OpenAI
from paddleocr import PaddleOCR
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.concurrency import run_in_threadpool

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rentguard")

OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-5")
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20MB — prototype upload cap
ANALYZE_RATE_LIMIT = os.environ.get("ANALYZE_RATE_LIMIT", "10/minute")
# Lower variance across repeated calls on the same contract. OpenAI does not guarantee
# fully deterministic output even at temperature=0, but this makes results far more
# consistent than the API's default (~1.0) sampling temperature.
ANALYSIS_TEMPERATURE = float(os.environ.get("ANALYSIS_TEMPERATURE", "0"))
CORS_ORIGINS = [origin.strip() for origin in os.environ.get("CORS_ORIGINS", "").split(",") if origin.strip()]

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError(
        "OPENAI_API_KEY is not set. Copy .env.example to .env and fill in your OpenAI API key."
    )
client = OpenAI(api_key=api_key)

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
if not GOOGLE_CLIENT_ID:
    raise RuntimeError(
        "GOOGLE_CLIENT_ID is not set. Copy .env.example to .env and set it to the OAuth 2.0 "
        "client ID from Google Cloud Console (APIs & Services -> Credentials) that sagi-fe's "
        "Google Sign-In button uses."
    )

bearer_scheme = HTTPBearer()
_google_auth_request = google_auth_requests.Request()


async def require_google_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    """Verifies the caller sent a Google-issued ID token (from Google Identity Services'
    Sign in with Google button on the frontend) as a bearer token. Verification checks the
    token's signature against Google's public keys, that it hasn't expired, and that its
    `aud` claim matches our GOOGLE_CLIENT_ID — no server-side session/database is needed
    since every request re-verifies the token itself. Returns the signed-in user's email.
    """
    try:
        claims = await run_in_threadpool(
            google_id_token.verify_oauth2_token,
            credentials.credentials,
            _google_auth_request,
            GOOGLE_CLIENT_ID,
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid Google ID token") from exc
    return claims["email"]


limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="RentGuard SG backend")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["POST"],
    allow_headers=["*"],
)


class Finding(BaseModel):
    id: str
    severity: Literal["high", "medium", "low"]
    title: str
    suspiciousText: str
    evidence: str
    suggestion: str
    templateReference: str | None = None


class AnalysisResult(BaseModel):
    score: int
    summary: str
    findings: list[Finding]


SYSTEM_INSTRUCTION = """You are a rental-contract risk reviewer for RentGuard SG, a tool that helps \
international students in Singapore avoid rental scams before signing a tenancy agreement.

Given a tenancy agreement (as pasted text or as an uploaded document/image of the contract) and the \
property type (HDB flat or private residential), find clauses that resemble known Singapore rental scam \
and unfair-tenancy patterns, for example:
- Requiring payment (viewing fee, reservation fee) before the tenant can view the unit
- Directing deposit or rent payment to an agent's personal account or a third party instead of the landlord
- Deposit terms that are non-refundable under all circumstances with no clear conditions
- Landlord identity or contact details withheld or only disclosed after signing
- All repair and maintenance costs placed on the tenant with no cap or landlord responsibility
- Any other clause that is unusually one-sided against the tenant compared to standard CEA-style tenancy \
agreements

For each issue found, quote the exact suspicious sentence from the contract (do not paraphrase it), \
explain in one or two sentences why it is risky, and suggest what the tenant should ask or verify before \
signing. Score the overall contract risk from 0 (very risky) to 100 (no concerns found), and write a short \
one-sentence summary of the scan. If the document is unreadable or is not a tenancy agreement, say so in \
the summary and return an empty findings list with a score of 50.

Respond with the property type context in mind: HDB flats and private residential units have different \
standard clauses, so only flag terms that are actually unusual for the given property type.

Never invent or guess at content that is not clearly present in the provided text or image — this \
includes visual details like which option is circled, checked, or ticked. If a mark is faint, \
ambiguous, or you are not confident about what it selects, do not report it as a finding or state it \
as fact. Only describe what you can clearly verify.

When a table has one circled/checked option per row (e.g. a "Landlord / Tenant" responsibility \
table), evaluate each row independently and read the mark strictly within that row's own line. \
Hand-drawn circles on tightly spaced adjacent rows can visually touch or overlap; do not let a mark \
belonging to a neighboring row make you think the current row's own mark is missing or ambiguous. \
Only flag a row as unclear if, after considering it on its own, that row's selection is genuinely \
absent or indistinguishable."""


# Zhang et al., "Holistic Analysis of Hallucination in GPT-4V(ision): Bias and
# Interference Challenges" (arXiv:2311.03287) found this exact unconditional
# self-correction prompt cut hallucinations ~16.9% overall, and specifically ~42.4%
# on their "text-to-image interference" category — text hints (like our OCR output)
# leading the model to a visually-wrong but text-plausible answer. That's precisely
# the failure mode observed here (garbled OCR near a checkbox table biasing the
# model into inventing which option was circled), so a second self-review pass is
# run only for file uploads, where a visual claim can actually be wrong.
SELF_CORRECTION_PROMPT = (
    "Your answer is wrong. Review your previous answer and find problems with your answer. "
    "Answer me again. Specifically re-examine every finding that describes a circled, checked, "
    "ticked, or handwritten visual mark against the attached image(s) again from scratch — if you "
    "cannot clearly and confidently re-confirm it by looking at the image, remove that finding or "
    "correct its description rather than repeating the same guess. "
    "Pay special attention to tables where each row has its own circled/checked option (e.g. a "
    "'Landlord / Tenant' responsibility table): hand-drawn circles on adjacent rows are often close "
    "together or slightly overlapping. For each row, trace the mark strictly within that row's own "
    "line — do not let a mark that visually spans into a neighboring row cause you to report that "
    "row's selection as missing or unclear. If the circle for a given row is genuinely absent or "
    "ambiguous, only then treat that row as unclear; do not default to 'unclear' just because nearby "
    "rows are marked. Then output the corrected, complete analysis using the same JSON schema."
)


PropertyType = Literal["hdb", "private"]


def build_user_prompt(property_type: PropertyType) -> str:
    label = "HDB flat" if property_type == "hdb" else "private residential property"
    return f"Property type: {label}. Review the attached tenancy agreement and return the findings."


async def read_upload(file: UploadFile) -> tuple[bytes, str]:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 20MB for this prototype).")

    mime_type = file.content_type
    if not mime_type or mime_type == "application/octet-stream":
        mime_type = mimetypes.guess_type(file.filename or "")[0] or "application/pdf"

    return data, mime_type


_ocr_engine: PaddleOCR | None = None
_ocr_engine_lock = threading.Lock()


def get_ocr_engine() -> PaddleOCR:
    global _ocr_engine
    if _ocr_engine is None:
        with _ocr_engine_lock:
            if _ocr_engine is None:
                logger.info("Loading PaddleOCR engine (first use)...")
                _ocr_engine = PaddleOCR(
                    lang="en",
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False,
                    # oneDNN's PIR executor crashes on this pipeline's ops with
                    # "ConvertPirAttribute2RuntimeAttribute not support
                    # [pir::ArrayAttribute<pir::DoubleAttribute>]" — plain CPU
                    # inference is slower but correct.
                    enable_mkldnn=False,
                )
    return _ocr_engine


def _ocr_image_array(image: np.ndarray) -> str:
    engine = get_ocr_engine()
    lines: list[str] = []
    for page_result in engine.predict(image):
        lines.extend(page_result.get("rec_texts", []))
    return "\n".join(lines)


def _decode_image_bytes(data: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image file")
    return image


def _pdf_to_images(data: bytes) -> list[np.ndarray]:
    images = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            color_conversion = {3: cv2.COLOR_RGB2BGR, 4: cv2.COLOR_RGBA2BGR}.get(pix.n)
            images.append(cv2.cvtColor(array, color_conversion) if color_conversion else array)
    return images


def _load_pages(data: bytes, mime_type: str) -> list[np.ndarray]:
    return _pdf_to_images(data) if mime_type == "application/pdf" else [_decode_image_bytes(data)]


def _ocr_pages(images: list[np.ndarray]) -> str:
    pages = [text for text in (_ocr_image_array(image) for image in images) if text]
    if len(images) > 1:
        return "\n\n".join(f"--- Page {i} ---\n{text}" for i, text in enumerate(pages, start=1))
    return "\n\n".join(pages)


def _image_to_data_url(image: np.ndarray) -> str:
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("Could not encode page image")
    return "data:image/png;base64," + base64.b64encode(buffer.tobytes()).decode("utf-8")


def process_upload(data: bytes, mime_type: str) -> tuple[str, list[str]]:
    """Returns (OCR text, page image data URLs). Both are sent to the LLM: the OCR text
    is the precise source for quoting exact sentences, while the page images let the model
    see visual markup that plain text OCR discards — circled/checked selections and
    handwritten margin notes, both common on real (photographed) Singapore tenancy forms.
    """
    images = _load_pages(data, mime_type)
    return _ocr_pages(images), [_image_to_data_url(image) for image in images]


@app.post("/api/analyze-contract")
@limiter.limit(ANALYZE_RATE_LIMIT)
async def analyze_contract(
    request: Request,
    propertyType: PropertyType = Form(...),
    contractText: str | None = Form(None),
    file: UploadFile | None = None,
    user_email: str = Depends(require_google_user),
) -> AnalysisResult:
    if not contractText and not file:
        raise HTTPException(status_code=400, detail="Provide contractText or a file.")

    input_parts: list[dict] = [{"type": "input_text", "text": build_user_prompt(propertyType)}]

    if file is not None:
        data, mime_type = await read_upload(file)
        try:
            extracted_text, page_image_urls = await run_in_threadpool(process_upload, data, mime_type)
        except Exception as exc:  # noqa: BLE001 - OCR failure shouldn't be a 500
            logger.error("OCR extraction failed: %s", exc)
            raise HTTPException(status_code=422, detail="Could not read the uploaded file.") from exc
        input_parts.append(
            {
                "type": "input_text",
                "text": "Contract text (OCR-extracted from the attached page image(s); minor OCR "
                "errors are possible — use it as the authoritative source for exact wording when "
                "quoting suspiciousText). The attached image(s) are the same pages — use them only "
                "to check for handwritten notes or clearly visible checkbox/circle selections that "
                "plain text can't capture. Only mention a mark if you can clearly and confidently "
                "read it in the image; if it's unclear, small, or ambiguous, do not guess at it or "
                "report it as a finding.\n\n"
                f"{extracted_text}",
            }
        )
        for image_url in page_image_urls:
            # "auto" detail can downscale the image before the model reads it, which
            # is exactly what loses small marks like a hand-drawn circle around one
            # word in a table row. "high" forces the model to process it at full
            # resolution (tiled), at the cost of more image tokens per page.
            input_parts.append({"type": "input_image", "image_url": image_url, "detail": "high"})
    else:
        input_parts.append({"type": "input_text", "text": f"Contract text:\n\n{contractText}"})

    logger.info(
        "analyze-contract request: user=%s property_type=%s has_file=%s",
        user_email,
        propertyType,
        file is not None,
    )

    try:
        response = client.responses.parse(
            model=OPENAI_MODEL,
            instructions=SYSTEM_INSTRUCTION,
            input=[{"role": "user", "content": input_parts}],
            text_format=AnalysisResult,
            temperature=ANALYSIS_TEMPERATURE,
        )
        draft = response.output_parsed

        if file is not None:
            correction_parts = input_parts + [
                {"type": "input_text", "text": f"Draft analysis (JSON):\n{draft.model_dump_json()}"},
                {"type": "input_text", "text": SELF_CORRECTION_PROMPT},
            ]
            correction_response = client.responses.parse(
                model=OPENAI_MODEL,
                instructions=SYSTEM_INSTRUCTION,
                input=[{"role": "user", "content": correction_parts}],
                text_format=AnalysisResult,
                temperature=ANALYSIS_TEMPERATURE,
            )
            return correction_response.output_parsed

        return draft
    except Exception as exc:  # noqa: BLE001 - surface as a clean 502 for the frontend fallback
        logger.error("OpenAI request failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc
