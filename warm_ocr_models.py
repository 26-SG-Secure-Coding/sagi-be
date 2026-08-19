"""Pre-downloads PaddleOCR's model weights into the image during `docker build`,
so the container doesn't need network access to the model host at runtime and the
first real request isn't slow. Deliberately does not import main.py — that module
requires OPENAI_API_KEY/GOOGLE_CLIENT_ID to be set, which aren't available at build time.
"""

from paddleocr import PaddleOCR

PaddleOCR(
    lang="en",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    enable_mkldnn=False,
)
