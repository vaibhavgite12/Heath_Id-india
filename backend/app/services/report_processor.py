"""Medical report text extraction and image/PDF validation for AI analysis."""
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.config import get_settings
from app.core.exceptions import BadRequestError
from app.core.storage import ALLOWED_MIME_TYPES

MAX_EXTRACTED_CHARS = 15000


@dataclass(frozen=True)
class ExtractedReportContent:
    mime_type: str
    extracted_text: str | None
    raw_bytes: bytes | None
    extraction_method: str  # "pdf_text" | "ocr_text" | "multimodal_pdf" | "multimodal_image"


def _try_optional_tesseract(file_path: Path) -> str | None:
    """Use pytesseract if installed with a system Tesseract binary; otherwise return None."""
    try:
        import pytesseract  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        with Image.open(file_path) as img:
            text = pytesseract.image_to_string(img)
        cleaned = (text or "").strip()
        return cleaned[:MAX_EXTRACTED_CHARS] if len(cleaned) >= 20 else None
    except Exception:
        return None


def extract_report_content(file_path: Path, mime_type: str) -> ExtractedReportContent:
    """Validate file size/integrity and extract text or multimodal bytes for AI processing."""
    if mime_type not in ALLOWED_MIME_TYPES:
        raise BadRequestError("Unsupported report file type for AI analysis")

    limit = get_settings().max_upload_size_bytes
    size = file_path.stat().st_size
    if size <= 0:
        raise BadRequestError("Report file is empty")
    if size > limit:
        raise BadRequestError(f"Report file exceeds the maximum allowed size of {limit} bytes")

    if mime_type == "application/pdf":
        try:
            reader = PdfReader(str(file_path))
            chunks = []
            total = 0
            for page in reader.pages:
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    chunks.append(page_text)
                    total += len(page_text)
                if total >= MAX_EXTRACTED_CHARS:
                    break
            joined = "\n\n".join(chunks).strip()[:MAX_EXTRACTED_CHARS]
        except (PdfReadError, OSError, ValueError):
            raise BadRequestError("Unable to read PDF file; it may be corrupted") from None

        if len(joined) >= 40:
            return ExtractedReportContent(
                mime_type=mime_type,
                extracted_text=joined,
                raw_bytes=None,
                extraction_method="pdf_text",
            )

        # Scanned PDF without embedded text: pass raw PDF bytes for multimodal AI processing.
        return ExtractedReportContent(
            mime_type=mime_type,
            extracted_text=None,
            raw_bytes=file_path.read_bytes(),
            extraction_method="multimodal_pdf",
        )

    # Image report (JPEG / PNG): verify image integrity first.
    try:
        with Image.open(file_path) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise BadRequestError("Unable to read image file; it may be corrupted") from None

    ocr_text = _try_optional_tesseract(file_path)
    if ocr_text:
        return ExtractedReportContent(
            mime_type=mime_type,
            extracted_text=ocr_text,
            raw_bytes=None,
            extraction_method="ocr_text",
        )

    return ExtractedReportContent(
        mime_type=mime_type,
        extracted_text=None,
        raw_bytes=file_path.read_bytes(),
        extraction_method="multimodal_image",
    )
