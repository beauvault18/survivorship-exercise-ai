"""PDF text extraction using pdfplumber (primary) and PyMuPDF (fallback)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from survivorship_ai.config import DATA_DIR
from survivorship_ai.models import RegistryRecord, ProcessingStatus

logger = logging.getLogger(__name__)


@dataclass
class PageText:
    page_number: int
    text: str
    char_count: int = 0
    extraction_method: str = "pdfplumber"


@dataclass
class ExtractionResult:
    doc_id: str
    pages: list[PageText] = field(default_factory=list)
    total_chars: int = 0
    needs_ocr: bool = False
    extraction_method: str = "pdfplumber"


def _extract_with_pdfplumber(pdf_path: str) -> ExtractionResult:
    """Extract text using pdfplumber (layout-aware, good for structured text)."""
    import pdfplumber

    result = ExtractionResult(doc_id="")
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pt = PageText(
                page_number=i + 1,
                text=text,
                char_count=len(text),
                extraction_method="pdfplumber",
            )
            result.pages.append(pt)
            result.total_chars += len(text)

    return result


def _extract_with_pymupdf(pdf_path: str) -> ExtractionResult:
    """Extract text using PyMuPDF (robust fallback)."""
    import fitz

    result = ExtractionResult(doc_id="", extraction_method="pymupdf")
    doc = fitz.open(pdf_path)
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text("text") or ""
        pt = PageText(
            page_number=i + 1,
            text=text,
            char_count=len(text),
            extraction_method="pymupdf",
        )
        result.pages.append(pt)
        result.total_chars += len(text)
    doc.close()

    return result


def extract_text(record: RegistryRecord) -> tuple[RegistryRecord, ExtractionResult]:
    """Extract text from a PDF, trying pdfplumber first, then PyMuPDF.

    If extraction yield is very low (< 100 chars/page avg), flags for OCR.
    """
    pdf_path = record.raw_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        return record.model_copy(
            update={
                "processing_status": ProcessingStatus.FAILED,
                "error_message": "PDF file not found for extraction",
            }
        ), ExtractionResult(doc_id=record.doc_id)

    # Try pdfplumber first
    try:
        result = _extract_with_pdfplumber(pdf_path)
        result.doc_id = record.doc_id
    except Exception as e:
        logger.warning("pdfplumber failed for %s, trying PyMuPDF: %s", record.doc_id, e)
        try:
            result = _extract_with_pymupdf(pdf_path)
            result.doc_id = record.doc_id
        except Exception as e2:
            logger.error("All extraction failed for %s: %s", record.doc_id, e2)
            return record.model_copy(
                update={
                    "processing_status": ProcessingStatus.FAILED,
                    "error_message": f"Extraction failed: {e2}",
                }
            ), ExtractionResult(doc_id=record.doc_id)

    # Check if OCR is needed
    avg_chars_per_page = result.total_chars / max(len(result.pages), 1)
    if avg_chars_per_page < 100:
        result.needs_ocr = True
        logger.info(
            "Low text yield for %s (avg %.0f chars/page), flagging for OCR",
            record.doc_id,
            avg_chars_per_page,
        )

    # Save extracted text
    extracted_dir = DATA_DIR / "extracted" / record.doc_id
    extracted_dir.mkdir(parents=True, exist_ok=True)
    for pt in result.pages:
        page_path = extracted_dir / f"page_{pt.page_number:04d}.txt"
        page_path.write_text(pt.text, encoding="utf-8")

    return record.model_copy(
        update={"processing_status": ProcessingStatus.EXTRACTED}
    ), result
