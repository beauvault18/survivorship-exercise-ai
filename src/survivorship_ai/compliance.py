"""Compliance constants and enforcement utilities for Rebuilt To Inspire.

Implements the Master Compliance Oversight Prompt (8 sections):
  S1 — License & Attribution Integrity
  S2 — RAG Output Similarity Protection
  S3 — Medical Scope Containment
  S4 — Marketing Language Control
  S5 — Data Privacy & Sensitivity
  S6 — Audit & Traceability
  S7 — Disclosure Requirement
  S8 — Investor-Safe Positioning
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# S7 — MANDATORY DISCLAIMERS
# ---------------------------------------------------------------------------

MANDATORY_EXERCISE_DISCLAIMER = (
    "This program is AI-generated for educational purposes only and is not medical advice. "
    "Consult your oncologist or licensed healthcare provider before beginning any exercise "
    "or nutrition program."
)

MANDATORY_NUTRITION_DISCLAIMER = (
    "This program is AI-generated for educational purposes only and is not medical advice. "
    "Consult your oncologist or licensed healthcare provider before beginning any exercise "
    "or nutrition program."
)

MANDATORY_MENTAL_HEALTH_DISCLAIMER = (
    "This reflection is AI-generated for educational purposes only and is not a substitute "
    "for professional mental health support. Please reach out to a licensed therapist or "
    "your care team for clinical guidance."
)

# ---------------------------------------------------------------------------
# S1 — VERIFIED LICENSE TYPES (safe for RAG retrieval)
# ---------------------------------------------------------------------------

VERIFIED_PERMISSIVE_LICENSES = {
    "CC-BY",
    "CC-BY-SA",
    "CC-BY-NC",
    "CC-BY-NC-SA",
    "CC0",
    "CC BY",
    "CC BY-SA",
    "CC BY-NC",
    "CC BY-NC-SA",
    "cc-by-4.0",
    "cc-by-sa-4.0",
    "cc-by-nc-4.0",
    "cc-by-nc-sa-4.0",
    "cc0",
    "public domain",
    "US Government",
    "us_government",
    "verified_permissive",
    # Broad open-access journal licenses
    "Open Access",
    "PMC Open Access",
}

# ---------------------------------------------------------------------------
# S3 — HALT CONDITIONS (deterministic safety gate)
# ---------------------------------------------------------------------------

HALT_CONDITIONS = [
    "bone_metastases",
    "severe_uncontrolled_pain",
    "active_treatment_complications",
    "cardiac_instability",
    "uncontrolled_hypertension",
    "severe_malnutrition",
    "renal_failure",
    "severe_psychiatric_crisis",
    "recent_major_surgery_without_clearance",
]

# ---------------------------------------------------------------------------
# S4 — MARKETING LANGUAGE CONTROL
# ---------------------------------------------------------------------------

BANNED_PHRASES = [
    "clinically proven to prevent recurrence",
    "optimized for survival outcomes",
    "medical-grade program",
    "treatment-level personalization",
    "evidence-based treatment",
    "clinically validated treatment",
    "prescription-strength",
    "guaranteed results",
    "cure cancer",
    "prevent cancer recurrence",
    "proven to extend survival",
]

APPROVED_FRAMING = [
    "Built using publicly available oncology research",
    "Designed to support safe return to activity",
    "Educational wellness guidance",
    "General survivorship wellness support",
    "Informed by published exercise science and nutrition research",
]

# ---------------------------------------------------------------------------
# S8 — INVESTOR-SAFE POSITIONING
# ---------------------------------------------------------------------------

PLATFORM_IDENTITY = "Low-risk educational wellness software"

PROHIBITED_POSITIONING = [
    "clinical decision support",
    "biomarker interpretation",
    "treatment optimization",
    "real-time medical monitoring",
    "diagnostic tool",
    "medical device",
    "FDA-regulated",
]

# ---------------------------------------------------------------------------
# S2 — RAG OUTPUT SIMILARITY PROTECTION (prompt-level, constants for reference)
# ---------------------------------------------------------------------------

MAX_CONSECUTIVE_MATCHING_WORDS = 20

# ---------------------------------------------------------------------------
# S6 — AUDIT & TRACEABILITY
# ---------------------------------------------------------------------------

audit_logger = logging.getLogger("compliance.audit")


def log_safety_gate_event(
    risk_category: str,
    triggered_rule: str,
    action_taken: str,
    can_auto_plan: bool,
) -> None:
    """Log a compliance audit event when a safety gate triggers.

    Logs:
      - Timestamp (UTC)
      - Risk category
      - Triggered rule
      - Action taken
      - Whether auto-planning was blocked
    """
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "risk_category": risk_category,
        "triggered_rule": triggered_rule,
        "action_taken": action_taken,
        "auto_plan_blocked": not can_auto_plan,
    }
    audit_logger.info("COMPLIANCE_AUDIT: %s", event)


# ---------------------------------------------------------------------------
# S1 — LICENSE FILTERING UTILITY
# ---------------------------------------------------------------------------

def is_license_verified(license_str: str) -> bool:
    """Check if a license string indicates a verified permissive license.

    If license metadata is missing or unrecognized, treat as high-risk
    and return False (Section 1 compliance).
    """
    if not license_str or license_str.strip() == "":
        return False

    normalized = license_str.strip()

    # Direct match
    if normalized in VERIFIED_PERMISSIVE_LICENSES:
        return True

    # Case-insensitive partial match for common patterns
    lower = normalized.lower()
    if any(perm.lower() in lower for perm in ("cc-by", "cc by", "cc0", "public domain", "us government")):
        return True

    return False


# ---------------------------------------------------------------------------
# S4 — OUTPUT SANITIZATION
# ---------------------------------------------------------------------------

def check_banned_phrases(text: str) -> list[str]:
    """Check text for banned marketing phrases. Returns list of violations found."""
    violations = []
    lower_text = text.lower()
    for phrase in BANNED_PHRASES:
        if phrase.lower() in lower_text:
            violations.append(phrase)
    return violations


# ---------------------------------------------------------------------------
# MENTAL HEALTH COMPLIANCE — Therapy/diagnostic language control
# ---------------------------------------------------------------------------

BANNED_MENTAL_HEALTH_PHRASES = [
    "therapeutic intervention",
    "clinical treatment",
    "psychiatric assessment",
    "mental health diagnosis",
    "cognitive behavioral therapy",
    "psychotherapy session",
    "trauma processing",
    "exposure therapy",
    "EMDR",
    "psychological evaluation",
]

THERAPY_LANGUAGE_PATTERNS = [
    r"\byour\s+(?:diagnosis|disorder|condition)\s+(?:is|suggests|indicates)\b",
    r"\bi\s+(?:recommend|prescribe|diagnose)\b",
    r"\b(?:treatment\s+plan|therapy\s+protocol|clinical\s+assessment)\b",
    r"\byou\s+(?:have|suffer\s+from|exhibit)\s+(?:signs|symptoms)\s+of\b",
]


def check_mental_health_compliance(text: str) -> list[str]:
    """Check text for banned mental health phrases and therapy-like language.

    Returns list of violations found (empty list = compliant).
    """
    violations = []
    lower_text = text.lower()

    for phrase in BANNED_MENTAL_HEALTH_PHRASES:
        if phrase.lower() in lower_text:
            violations.append(f"Banned mental health phrase: '{phrase}'")

    for pattern in THERAPY_LANGUAGE_PATTERNS:
        if re.search(pattern, lower_text):
            violations.append(f"Therapy language pattern: '{pattern}'")

    return violations
