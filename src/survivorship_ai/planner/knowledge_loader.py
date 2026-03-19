"""Curated knowledge loader for production plan generation.

Reads pre-distilled exercise and nutrition knowledge objects from JSONL
files on disk. No ChromaDB, no embeddings, no live research retrieval.

Knowledge versioning: Each response includes a version hash and timestamp
derived from the JSONL file modification time. This ensures traceability
of which knowledge base was used to generate each plan.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Optional

from survivorship_ai.config import DATA_DIR
from survivorship_ai.planner.questionnaire import Questionnaire

logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = DATA_DIR / "knowledge"
EXERCISE_FILE = KNOWLEDGE_DIR / "exercise_objects.jsonl"
NUTRITION_FILE = KNOWLEDGE_DIR / "nutrition_objects.jsonl"
VERSION_FILE = KNOWLEDGE_DIR / "version.json"


# ── Cached loaders (read once, serve many) ───────────────────


@lru_cache(maxsize=1)
def _load_exercise_objects() -> list[dict]:
    """Load all curated exercise knowledge objects from disk."""
    if not EXERCISE_FILE.exists():
        logger.warning("Exercise knowledge file not found: %s", EXERCISE_FILE)
        return []
    objects = []
    with open(EXERCISE_FILE) as f:
        for line in f:
            line = line.strip()
            if line:
                objects.append(json.loads(line))
    logger.info("Loaded %d curated exercise objects", len(objects))
    return objects


@lru_cache(maxsize=1)
def _load_nutrition_objects() -> list[dict]:
    """Load all curated nutrition knowledge objects from disk."""
    if not NUTRITION_FILE.exists():
        logger.warning("Nutrition knowledge file not found: %s", NUTRITION_FILE)
        return []
    objects = []
    with open(NUTRITION_FILE) as f:
        for line in f:
            line = line.strip()
            if line:
                objects.append(json.loads(line))
    logger.info("Loaded %d curated nutrition objects", len(objects))
    return objects


def reload_knowledge() -> None:
    """Clear cached knowledge objects (e.g. after a distillation run)."""
    _load_exercise_objects.cache_clear()
    _load_nutrition_objects.cache_clear()
    _get_knowledge_version.cache_clear()


@lru_cache(maxsize=1)
def _get_knowledge_version() -> dict:
    """Compute knowledge version from file content hash and modification time."""
    version_info = {
        "knowledge_version": "none",
        "knowledge_last_updated": "unknown",
    }

    if not EXERCISE_FILE.exists():
        return version_info

    # Hash the file content for a deterministic version ID
    hasher = hashlib.sha256()
    with open(EXERCISE_FILE, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    if NUTRITION_FILE.exists():
        with open(NUTRITION_FILE, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)

    version_info["knowledge_version"] = hasher.hexdigest()[:12]

    # Use file modification time as "last updated"
    mtime = os.path.getmtime(EXERCISE_FILE)
    dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
    version_info["knowledge_last_updated"] = dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    return version_info


def get_knowledge_version() -> dict:
    """Get the current knowledge base version and timestamp.

    Returns:
        {"knowledge_version": "<sha256_prefix>", "knowledge_last_updated": "<ISO8601>"}
    """
    return _get_knowledge_version()


def get_all_exercise_ids() -> set[str]:
    """Get the set of all exercise_id values in the curated knowledge base."""
    objects = _load_exercise_objects()
    return {obj.get("exercise_id", "") for obj in objects if obj.get("exercise_id")}


# ── Filtering / matching ─────────────────────────────────────


def _cancer_type_match(obj: dict, cancer_types: list[str]) -> bool:
    """Check if a knowledge object is relevant for the given cancer types."""
    good = {ct.lower() for ct in obj.get("good_for_cancer_types", [])}
    neutral = {ct.lower() for ct in obj.get("neutral_for_cancer_types", [])}
    requested = {ct.lower() for ct in cancer_types}
    return bool(requested & (good | neutral))


def _is_safe_for(obj: dict, questionnaire: Questionnaire) -> bool:
    """Check if a knowledge object should be excluded based on avoid_if flags."""
    avoid_flags = [f.lower() for f in obj.get("avoid_if", [])]
    if not avoid_flags:
        return True

    # Check against questionnaire conditions
    if questionnaire.bone_metastases == "yes":
        for flag in avoid_flags:
            if "bone" in flag or "metast" in flag:
                return False

    if questionnaire.heart_or_lung_disease:
        for flag in avoid_flags:
            if "cardiac" in flag or "cardiovascular" in flag or "arrhythmia" in flag:
                return False

    if questionnaire.dyspnea.value == "severe":
        for flag in avoid_flags:
            if "dyspnea" in flag:
                return False

    return True


def _score_exercise_relevance(obj: dict, questionnaire: Questionnaire) -> float:
    """Score how relevant an exercise object is for this questionnaire.

    Higher score = more relevant. Used for ranking.
    """
    score = 0.0
    cancer_types = [ct.value for ct in questionnaire.cancer_types]

    # Direct cancer type match in good_for
    good = {ct.lower() for ct in obj.get("good_for_cancer_types", [])}
    for ct in cancer_types:
        if ct.lower() in good:
            score += 3.0

    # Treatment-specific relevance
    treatments = {t.value for t in questionnaire.treatments_received}
    considerations = obj.get("treatment_specific_considerations", {})
    for treatment_key, guidance in considerations.items():
        if guidance and isinstance(guidance, str) and len(guidance) > 5:
            if treatment_key.lower() in ("chemotherapy",) and "chemotherapy" in treatments:
                score += 1.0
            elif treatment_key.lower() in ("radiation",) and "radiation" in treatments:
                score += 1.0
            elif treatment_key.lower() == "adt" and questionnaire.on_hormone_therapy:
                score += 1.5
            elif treatment_key.lower() == "post_mastectomy" and questionnaire.surgery_type.value == "mastectomy":
                score += 1.5
            elif treatment_key.lower() == "rplnd" and questionnaire.had_rplnd:
                score += 2.0
            elif treatment_key.lower() == "lobectomy" and questionnaire.surgery_type.value == "lobectomy":
                score += 1.5

    # Side-effect relevance
    modifications = obj.get("common_side_effect_modifications", {})
    if questionnaire.fatigue.value != "none" and modifications.get("fatigue"):
        score += 0.5
    if questionnaire.neuropathy.value != "none" and modifications.get("neuropathy"):
        score += 0.5
    if questionnaire.lymphedema_status != "none" and modifications.get("lymphedema"):
        score += 0.5
    if questionnaire.dyspnea.value != "none" and modifications.get("dyspnea"):
        score += 0.5
    if questionnaire.balance_issues.value != "none" and modifications.get("balance_deficits"):
        score += 0.5

    return score


# ── Public API ───────────────────────────────────────────────


def load_exercise_knowledge(
    questionnaire: Questionnaire,
    top_k: int = 10,
) -> list[dict]:
    """Load and rank curated exercise objects for a given questionnaire.

    Returns the top-k most relevant exercise knowledge objects,
    filtered for safety and scored by cancer type + treatment + symptom match.
    """
    all_objects = _load_exercise_objects()
    if not all_objects:
        logger.warning("No curated exercise objects available")
        return []

    cancer_types = [ct.value for ct in questionnaire.cancer_types]

    # Filter: cancer type match + safety check
    candidates = [
        obj for obj in all_objects
        if _cancer_type_match(obj, cancer_types) and _is_safe_for(obj, questionnaire)
    ]

    # Score and rank
    scored = [(obj, _score_exercise_relevance(obj, questionnaire)) for obj in candidates]
    scored.sort(key=lambda x: x[1], reverse=True)

    results = [obj for obj, _ in scored[:top_k]]
    logger.info(
        "Knowledge loader: %d/%d exercise objects matched, returning top %d",
        len(candidates), len(all_objects), len(results),
    )
    return results


def load_nutrition_knowledge(
    cancer_types: list[str],
    top_k: int = 10,
) -> list[dict]:
    """Load curated nutrition objects for the given cancer types."""
    all_objects = _load_nutrition_objects()
    if not all_objects:
        logger.warning("No curated nutrition objects available")
        return []

    candidates = [
        obj for obj in all_objects
        if _cancer_type_match(obj, cancer_types)
    ]

    # For nutrition, return all matching (no complex scoring yet)
    results = candidates[:top_k]
    logger.info(
        "Knowledge loader: %d/%d nutrition objects matched, returning top %d",
        len(candidates), len(all_objects), len(results),
    )
    return results
