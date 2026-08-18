import base64
import logging
import mimetypes
import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from openai import OpenAI
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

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

API_TOKEN = os.environ.get("API_TOKEN")
if not API_TOKEN:
    raise RuntimeError(
        "API_TOKEN is not set. Copy .env.example to .env and fill in a shared secret "
        "(e.g. `openssl rand -hex 32`)."
    )

# HTTPBearer keeps the wire format identical to what an OAuth2 access token would use
# (`Authorization: Bearer <token>`), so swapping this shared-secret check for real
# OAuth2/JWT verification later only means changing require_bearer_token's body — the
# route dependency and the frontend's request shape stay the same.
bearer_scheme = HTTPBearer()


async def require_bearer_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> None:
    if credentials.credentials != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid bearer token")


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
standard clauses, so only flag terms that are actually unusual for the given property type."""


PropertyType = Literal["hdb", "private"]


def build_user_prompt(property_type: PropertyType) -> str:
    label = "HDB flat" if property_type == "hdb" else "private residential property"
    return f"Property type: {label}. Review the attached tenancy agreement and return the findings."


async def read_upload(file: UploadFile) -> tuple[str, str]:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 20MB for this prototype).")

    mime_type = file.content_type
    if not mime_type or mime_type == "application/octet-stream":
        mime_type = mimetypes.guess_type(file.filename or "")[0] or "application/pdf"

    return base64.b64encode(data).decode("utf-8"), mime_type


@app.post("/api/analyze-contract", dependencies=[Depends(require_bearer_token)])
@limiter.limit(ANALYZE_RATE_LIMIT)
async def analyze_contract(
    request: Request,
    propertyType: PropertyType = Form(...),
    contractText: str | None = Form(None),
    file: UploadFile | None = None,
) -> AnalysisResult:
    if not contractText and not file:
        raise HTTPException(status_code=400, detail="Provide contractText or a file.")

    input_parts: list[dict] = [{"type": "input_text", "text": build_user_prompt(propertyType)}]

    if file is not None:
        b64_data, mime_type = await read_upload(file)
        data_url = f"data:{mime_type};base64,{b64_data}"
        if mime_type.startswith("image/"):
            input_parts.append({"type": "input_image", "image_url": data_url})
        else:
            input_parts.append(
                {"type": "input_file", "filename": file.filename or "contract", "file_data": data_url}
            )
    else:
        input_parts.append({"type": "input_text", "text": f"Contract text:\n\n{contractText}"})

    logger.info("analyze-contract request: property_type=%s has_file=%s", propertyType, file is not None)

    try:
        response = client.responses.parse(
            model=OPENAI_MODEL,
            instructions=SYSTEM_INSTRUCTION,
            input=[{"role": "user", "content": input_parts}],
            text_format=AnalysisResult,
            temperature=ANALYSIS_TEMPERATURE,
        )
    except Exception as exc:  # noqa: BLE001 - surface as a clean 502 for the frontend fallback
        logger.error("OpenAI request failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    return response.output_parsed
