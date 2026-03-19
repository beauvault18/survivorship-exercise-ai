"""Survivorship-only document classifier.

Uses keyword scoring with sigmoid mapping to classify documents as
survivorship_only, mixed, or not_survivorship based on text content.
"""

from __future__ import annotations

import logging
import math
import re

from survivorship_ai.config import load_filters_config, DATA_DIR
from survivorship_ai.models import RegistryRecord, SurvivorshipStage, ProcessingStatus

logger = logging.getLogger(__name__)


def _load_text(doc_id: str) -> str:
    """Load extracted text for a document from the extracted directory."""
    text_dir = DATA_DIR / "extracted" / doc_id
    if not text_dir.exists():
        logger.warning("No text directory for %s", doc_id)
        return ""

    pages = sorted(text_dir.glob("page_*.txt"))
    text_parts = []
    for page_file in pages:
        text_parts.append(page_file.read_text(errors="replace"))
    return "\n".join(text_parts)


def _sigmoid(x: float) -> float:
    """Sigmoid function mapping raw score to [0, 1]."""
    return 1.0 / (1.0 + math.exp(-x))


def score_survivorship(text: str) -> float:
    """Score a document's text for survivorship relevance.

    Returns a float in [0, 1] where higher = more survivorship-focused.
    """
    filters = load_filters_config()
    classifier_cfg = filters.get("survivorship_classifier", {})

    positive_keywords = classifier_cfg.get("positive_keywords", [])
    negative_keywords = classifier_cfg.get("negative_keywords", [])

    text_lower = text.lower()

    # Count positive keyword occurrences
    pos_count = 0
    for kw in positive_keywords:
        pos_count += len(re.findall(re.escape(kw.lower()), text_lower))

    # Count negative keyword occurrences
    neg_count = 0
    for kw in negative_keywords:
        neg_count += len(re.findall(re.escape(kw.lower()), text_lower))

    # Raw score: positive hits minus negative hits, scaled
    # Normalize by total keyword hits to avoid document length bias
    total = pos_count + neg_count
    if total == 0:
        return 0.5  # No signals → unknown/ambiguous

    raw_score = (pos_count - neg_count) / total  # Range: [-1, 1]

    # Map to [0, 1] via sigmoid with steepness factor
    score = _sigmoid(raw_score * 3.0)

    return round(score, 4)


def classify_stage(score: float) -> SurvivorshipStage:
    """Map a survivorship score to a stage classification."""
    filters = load_filters_config()
    thresholds = filters.get("survivorship_classifier", {}).get("thresholds", {})

    high_threshold = thresholds.get("survivorship_only", 0.75)
    low_threshold = thresholds.get("mixed_lower", 0.45)

    if score >= high_threshold:
        return SurvivorshipStage.SURVIVORSHIP_ONLY
    elif score >= low_threshold:
        return SurvivorshipStage.MIXED
    else:
        return SurvivorshipStage.NOT_SURVIVORSHIP


def classify_survivorship(record: RegistryRecord) -> RegistryRecord:
    """Classify a document for survivorship relevance.

    Updates the record's survivorship_score, survivorship_stage,
    and processing_status fields.
    """
    text = _load_text(record.doc_id)
    if not text:
        logger.warning("No text for %s, marking as unknown", record.doc_id)
        record.survivorship_stage = SurvivorshipStage.UNKNOWN
        record.survivorship_score = 0.0
        record.processing_status = ProcessingStatus.CLASSIFIED
        return record

    score = score_survivorship(text)
    stage = classify_stage(score)

    record.survivorship_score = score
    record.survivorship_stage = stage
    record.processing_status = ProcessingStatus.CLASSIFIED

    logger.info(
        "Classified %s: score=%.4f stage=%s",
        record.doc_id,
        score,
        stage.value,
    )
    return record
