"""OCR fallback for scanned PDFs using OCRmyPDF + Tesseract."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from survivorship_ai.config import DATA_DIR

logger = logging.getLogger(__name__)


def run_ocr(input_pdf: str, output_pdf: str | None = None, language: str = "eng") -> str:
    """Run OCRmyPDF on a scanned PDF.

    Args:
        input_pdf: Path to the input PDF.
        output_pdf: Path for the OCR'd output. If None, auto-generated.
        language: Tesseract language code.

    Returns:
        Path to the OCR'd PDF.
    """
    input_path = Path(input_pdf)
    if output_pdf is None:
        ocr_dir = DATA_DIR / "ocr_pdfs"
        ocr_dir.mkdir(parents=True, exist_ok=True)
        output_path = ocr_dir / f"{input_path.stem}.ocr.pdf"
    else:
        output_path = Path(output_pdf)
        output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ocrmypdf",
        "-l", language,
        "--deskew",
        "--rotate-pages",
        "--skip-text",  # skip pages that already have text
        str(input_path),
        str(output_path),
    ]

    logger.info("Running OCR: %s", " ".join(cmd))
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,  # 10 min timeout
        )
        if result.returncode == 0:
            logger.info("OCR completed: %s", output_path)
        elif result.returncode == 6:
            # Exit code 6 means the file already has text; not an error
            logger.info("PDF already has text layer, no OCR needed: %s", input_path)
            return str(input_path)
        else:
            logger.error("OCR failed (code %d): %s", result.returncode, result.stderr)
            raise RuntimeError(f"OCRmyPDF failed: {result.stderr}")
    except FileNotFoundError:
        logger.error("ocrmypdf not found. Install with: pip install ocrmypdf")
        raise RuntimeError("ocrmypdf not installed")

    return str(output_path)
