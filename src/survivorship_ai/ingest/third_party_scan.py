"""Third-party content detection in PDFs (images, credit lines, publisher carveouts)."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from survivorship_ai.config import load_filters_config
from survivorship_ai.models import RegistryRecord, IngestMode

logger = logging.getLogger(__name__)


def _count_image_blocks(pdf_path: str) -> int:
    """Count image blocks in a PDF using PyMuPDF."""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(pdf_path)
        image_count = 0
        for page in doc:
            blocks = page.get_text("dict")["blocks"]
            image_count += sum(1 for b in blocks if b.get("type") == 1)
        doc.close()
        return image_count
    except Exception as e:
        logger.warning("Image block detection failed for %s: %s", pdf_path, e)
        return -1


def _scan_credit_indicators(pdf_path: str, max_pages: int | None = None) -> list[dict]:
    """Scan PDF text for third-party credit indicators.

    Returns a list of matches with page number and matched text.
    """
    filters = load_filters_config()
    indicators = filters["third_party_detection"]["credit_indicators"]

    matches = []
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        pages_to_scan = len(reader.pages) if max_pages is None else min(len(reader.pages), max_pages)

        for i in range(pages_to_scan):
            text = reader.pages[i].extract_text() or ""
            for indicator in indicators:
                # Case-insensitive search
                pattern = re.compile(re.escape(indicator), re.IGNORECASE)
                for match in pattern.finditer(text):
                    context_start = max(0, match.start() - 50)
                    context_end = min(len(text), match.end() + 50)
                    matches.append({
                        "page": i + 1,
                        "indicator": indicator,
                        "context": text[context_start:context_end].strip(),
                    })
    except Exception as e:
        logger.warning("Credit indicator scan failed for %s: %s", pdf_path, e)

    return matches


def _check_publisher_carveout(html: str) -> bool:
    """Check if landing page HTML contains publisher carveout statements."""
    if not html:
        return False

    filters = load_filters_config()
    carveout_phrases = filters["third_party_detection"]["publisher_carveout_phrases"]

    html_lower = html.lower()
    return any(phrase.lower() in html_lower for phrase in carveout_phrases)


def scan_third_party(record: RegistryRecord) -> RegistryRecord:
    """Scan a document for third-party content risks.

    Updates third_party_assets_flag and confidence, and may downgrade ingest_mode.
    """
    risk_score = 0.0
    reasons = []

    # 1. Check for images in PDF
    if record.raw_pdf_path:
        image_count = _count_image_blocks(record.raw_pdf_path)
        if image_count > 0:
            risk_score += 0.3
            reasons.append(f"{image_count} image blocks detected")
        elif image_count == -1:
            risk_score += 0.1  # uncertainty
            reasons.append("Image detection failed (uncertain)")

    # 2. Check for credit indicators in PDF text
    if record.raw_pdf_path:
        credit_matches = _scan_credit_indicators(record.raw_pdf_path)
        if credit_matches:
            risk_score += 0.4
            indicators_found = set(m["indicator"] for m in credit_matches)
            reasons.append(f"Credit indicators found: {indicators_found}")

    # 3. Check landing page for publisher carveout
    evidence_dir = Path(record.license_evidence_paths[0]).parent if record.license_evidence_paths else None
    if evidence_dir:
        html_path = evidence_dir / "landing_page.html"
        if html_path.exists():
            html = html_path.read_text(encoding="utf-8", errors="replace")
            if _check_publisher_carveout(html):
                risk_score += 0.3
                reasons.append("Publisher carveout statement found on landing page")

    third_party_flag = risk_score >= 0.3
    confidence = min(risk_score, 1.0)

    # If flagged and was set to train, downgrade to RAG-only
    ingest_mode = record.ingest_mode
    if third_party_flag and ingest_mode == IngestMode.TRAIN:
        ingest_mode = IngestMode.RAG_ONLY
        logger.info(
            "Downgraded %s from train to RAG-only due to third-party risks: %s",
            record.doc_id,
            reasons,
        )

    return record.model_copy(
        update={
            "third_party_assets_flag": third_party_flag,
            "third_party_confidence": confidence,
            "ingest_mode": ingest_mode,
        }
    )
