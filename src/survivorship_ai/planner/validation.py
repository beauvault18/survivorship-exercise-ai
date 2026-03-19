"""Post-LLM structural validation for generated exercise plans.

Validates the LLM output against deterministic rules:
  1. All exercises reference valid curated knowledge object IDs
  2. No medical claims or diagnostic language
  3. Intensity ranges stay within FITT baseline bounds
  4. Required fields are present and well-formed
  5. Mandatory disclaimer is included
  6. Weekly plan structure is valid
"""

from __future__ import annotations

import logging
import re
from typing import Any

from survivorship_ai.compliance import (
    MANDATORY_EXERCISE_DISCLAIMER,
    check_banned_phrases,
    check_mental_health_compliance,
    BANNED_MENTAL_HEALTH_PHRASES,
    THERAPY_LANGUAGE_PATTERNS,
)

logger = logging.getLogger(__name__)


class ValidationResult:
    """Result of post-LLM plan validation."""

    def __init__(self):
        self.is_valid: bool = True
        self.warnings: list[str] = []
        self.errors: list[str] = []
        self.corrections_applied: list[str] = []

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)
        logger.warning("Plan validation warning: %s", msg)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        self.is_valid = False
        logger.error("Plan validation error: %s", msg)

    def add_correction(self, msg: str) -> None:
        self.corrections_applied.append(msg)
        logger.info("Plan validation correction: %s", msg)


# Medical claim patterns to reject
MEDICAL_CLAIM_PATTERNS = [
    r"\bcure[sd]?\b",
    r"\bdiagnos[ei]",
    r"\bprescri(?:be|ption)",
    r"\btreat(?:s|ing|ment of)\s+(?:your\s+)?cancer\b",
    r"\bprevent\s+(?:cancer|recurrence|metast)",
    r"\bclinically\s+proven\b",
    r"\bguaranteed?\b",
    r"\bmedical[\s-]grade\b",
]

# Proprietary program patterns — MUST NOT appear in generated plans
PROPRIETARY_PROGRAM_PATTERNS = [
    r"\bCrossFit\b",
    r"\bP90X\b",
    r"\bStarting\s+Strength\b",
    r"\b5/3/1\b",
    r"\bStrongLifts\b",
    r"\bInsanity\b",
    r"\bT25\b",
    r"\bOrangeTheory\b",
    r"\bBarry'?s\s+Bootcamp\b",
    r"\bBeachbody\b",
    r"\bAthlean[\s-]?X\b",
    r"\bPeloton\s+program",
]

# Stage RPE ceilings for compliance checking
STAGE_RPE_CEILINGS: dict[int, int] = {
    1: 4,   # Reconditioning: RPE 2-4
    2: 5,   # Foundational: RPE 3-5
    3: 7,   # Structured: RPE 5-7
    4: 8,   # Performance: RPE 6-8
    5: 10,  # Advanced: RPE 7-9+
}


def validate_plan(
    plan: dict[str, Any],
    curated_exercise_ids: set[str],
    fitt_baseline: dict[str, Any],
    stage_number: int | None = None,
) -> ValidationResult:
    """Validate an LLM-generated exercise plan against structural rules.

    Args:
        plan: The parsed JSON plan from LLM output
        curated_exercise_ids: Set of valid exercise_id values from the curated knowledge base
        fitt_baseline: The deterministic FITT baseline for comparison
        stage_number: Current progression stage number (1-5) for compliance checking

    Returns:
        ValidationResult with warnings, errors, and any corrections applied.
    """
    result = ValidationResult()

    # 1. Required top-level fields
    _validate_required_fields(plan, result)

    # 2. Weekly plan structure
    _validate_weekly_plan(plan, result)

    # 3. Exercise citation validation (if curated IDs available)
    if curated_exercise_ids:
        _validate_exercise_citations(plan, curated_exercise_ids, result)

    # 4. Medical claim detection
    _validate_no_medical_claims(plan, result)

    # 5. Banned marketing phrases (S4 compliance)
    _validate_no_banned_phrases(plan, result)

    # 6. Mandatory disclaimer check
    _validate_disclaimers(plan, result)

    # 7. Intensity range validation
    _validate_intensity_ranges(plan, fitt_baseline, result)

    # 8. Proprietary program detection
    _validate_no_proprietary_programs(plan, result)

    # 9. Stage RPE compliance
    if stage_number is not None:
        _validate_stage_compliance(plan, stage_number, result)

    # 10. Load cap compliance
    _validate_load_caps(plan, result)

    return result


def _validate_required_fields(plan: dict, result: ValidationResult) -> None:
    """Check that required top-level fields are present."""
    required = ["summary", "weekly_plan", "disclaimers"]
    for field in required:
        if field not in plan:
            result.add_error(f"Missing required field: {field}")
        elif field == "weekly_plan" and not isinstance(plan[field], list):
            result.add_error("weekly_plan must be a list")
        elif field == "disclaimers" and not isinstance(plan[field], list):
            result.add_error("disclaimers must be a list")

    recommended = [
        "safety_flags", "referral_triggers", "progression_rules",
        "stop_rules", "cancer_specific_notes", "citations",
    ]
    for field in recommended:
        if field not in plan:
            result.add_warning(f"Recommended field missing: {field}")


def _validate_weekly_plan(plan: dict, result: ValidationResult) -> None:
    """Validate weekly plan structure and exercise entries."""
    weekly = plan.get("weekly_plan", [])
    if not weekly:
        result.add_warning("Empty weekly_plan")
        return

    for i, day in enumerate(weekly):
        if not isinstance(day, dict):
            result.add_error(f"Day {i} is not a valid object")
            continue

        if "day" not in day:
            result.add_warning(f"Day {i} missing 'day' label")
        if "focus" not in day:
            result.add_warning(f"Day {i} missing 'focus' description")

        # Validate main exercises
        main = day.get("main", [])
        if isinstance(main, list):
            for j, ex in enumerate(main):
                if not isinstance(ex, dict):
                    result.add_error(f"Day {i}, exercise {j} is not a valid object")
                    continue
                if "name" not in ex:
                    result.add_error(f"Day {i}, exercise {j} missing 'name'")
                if "reps_or_duration" not in ex and "sets" not in ex:
                    result.add_warning(
                        f"Day {i}, exercise '{ex.get('name', '?')}' missing volume info"
                    )


def _validate_exercise_citations(
    plan: dict,
    curated_ids: set[str],
    result: ValidationResult,
) -> None:
    """Check that exercise citation_ids reference valid curated knowledge objects."""
    weekly = plan.get("weekly_plan", [])
    cited_ids: set[str] = set()
    unmatched_ids: set[str] = set()

    for day in weekly:
        if not isinstance(day, dict):
            continue
        for ex in day.get("main", []):
            if not isinstance(ex, dict):
                continue
            for cid in ex.get("citation_ids", []):
                cited_ids.add(cid)
                if cid not in curated_ids:
                    unmatched_ids.add(cid)

    # Also check top-level citations
    for citation in plan.get("citations", []):
        if isinstance(citation, dict):
            sid = citation.get("snippet_id", "")
            if sid:
                cited_ids.add(sid)
                if sid not in curated_ids:
                    unmatched_ids.add(sid)

    if unmatched_ids:
        result.add_warning(
            f"Citation IDs not found in curated knowledge: {sorted(unmatched_ids)}"
        )

    if not cited_ids and curated_ids:
        result.add_warning(
            "No exercises reference curated knowledge IDs — plan may not be grounded"
        )


def _validate_no_medical_claims(plan: dict, result: ValidationResult) -> None:
    """Detect medical claims or diagnostic language in the plan."""
    import json
    plan_text = json.dumps(plan).lower()

    for pattern in MEDICAL_CLAIM_PATTERNS:
        matches = re.findall(pattern, plan_text)
        if matches:
            result.add_warning(
                f"Potential medical claim detected (pattern: {pattern}): {matches[:3]}"
            )


def _validate_no_banned_phrases(plan: dict, result: ValidationResult) -> None:
    """Check for S4 banned marketing phrases."""
    import json
    plan_text = json.dumps(plan)
    violations = check_banned_phrases(plan_text)
    if violations:
        for v in violations:
            result.add_warning(f"S4 banned phrase: '{v}'")


def _validate_disclaimers(plan: dict, result: ValidationResult) -> None:
    """Ensure the mandatory disclaimer is present."""
    disclaimers = plan.get("disclaimers", [])
    if not disclaimers:
        result.add_error("No disclaimers in plan")
        return

    if MANDATORY_EXERCISE_DISCLAIMER not in disclaimers:
        result.add_warning("Mandatory exercise disclaimer not found — will be appended")


def _validate_intensity_ranges(
    plan: dict,
    fitt_baseline: dict,
    result: ValidationResult,
) -> None:
    """Warn if exercises exceed the FITT baseline intensity cap."""
    weekly = plan.get("weekly_plan", [])

    # Extract RPE cap from baseline
    aerobic_intensity = fitt_baseline.get("aerobic", {}).get("intensity", "")
    rpe_match = re.search(r"RPE\s*(\d+)-?(\d+)?", aerobic_intensity)
    if not rpe_match:
        return

    max_rpe = int(rpe_match.group(2) or rpe_match.group(1))

    for day in weekly:
        if not isinstance(day, dict):
            continue
        for ex in day.get("main", []):
            if not isinstance(ex, dict):
                continue
            intensity = ex.get("intensity", "")
            ex_rpe = re.search(r"RPE\s*(\d+)-?(\d+)?", str(intensity))
            if ex_rpe:
                ex_max = int(ex_rpe.group(2) or ex_rpe.group(1))
                if ex_max > max_rpe + 1:  # Allow 1 RPE above for individual exercises
                    result.add_warning(
                        f"Exercise '{ex.get('name', '?')}' intensity RPE {ex_max} "
                        f"exceeds FITT baseline cap RPE {max_rpe}"
                    )


def _validate_no_proprietary_programs(plan: dict, result: ValidationResult) -> None:
    """Detect proprietary program references in the plan."""
    import json
    plan_text = json.dumps(plan)

    for pattern in PROPRIETARY_PROGRAM_PATTERNS:
        matches = re.findall(pattern, plan_text, re.IGNORECASE)
        if matches:
            result.add_error(
                f"Proprietary program reference detected: {matches[0]}. "
                "Only public-domain exercise science principles are allowed."
            )


def _validate_stage_compliance(
    plan: dict,
    stage_number: int,
    result: ValidationResult,
) -> None:
    """Verify exercise RPE stays within stage ceiling."""
    ceiling = STAGE_RPE_CEILINGS.get(stage_number)
    if ceiling is None:
        return

    weekly = plan.get("weekly_plan", [])
    for day in weekly:
        if not isinstance(day, dict):
            continue
        for ex in day.get("main", []):
            if not isinstance(ex, dict):
                continue
            intensity = str(ex.get("intensity", ""))
            rpe_match = re.search(r"RPE\s*(\d+)-?(\d+)?", intensity)
            if rpe_match:
                ex_max = int(rpe_match.group(2) or rpe_match.group(1))
                if ex_max > ceiling:
                    result.add_warning(
                        f"Stage {stage_number} compliance: exercise "
                        f"'{ex.get('name', '?')}' RPE {ex_max} exceeds "
                        f"stage ceiling RPE {ceiling}"
                    )


def _validate_load_caps(plan: dict, result: ValidationResult) -> None:
    """Check that progression rules don't exceed 10% weekly load increase."""
    rules = plan.get("progression_rules", [])
    if not isinstance(rules, list):
        return

    for rule in rules:
        if not isinstance(rule, str):
            continue
        # Look for percentage increases > 10%
        pct_matches = re.findall(r"(\d+)%", rule)
        for pct_str in pct_matches:
            pct = int(pct_str)
            if pct > 10 and any(
                word in rule.lower()
                for word in ["increase", "progress", "add", "raise", "weekly"]
            ):
                result.add_warning(
                    f"Load cap: progression rule specifies {pct}% increase, "
                    "which exceeds the 10% weekly maximum."
                )


# ---------------------------------------------------------------------------
# Mental health content validation — elevated to ERROR level
# ---------------------------------------------------------------------------

def validate_mental_health_content(text: str) -> ValidationResult:
    """Validate mental health content (journal reflections, etc.) against compliance rules.

    Unlike exercise plan validation where medical claims are warnings,
    mental health content uses ERROR level for all violations — this is
    stricter because mental health content carries higher risk.

    Checks:
    1. Medical claim patterns → ERROR
    2. Banned mental health phrases → ERROR
    3. Therapy language patterns → ERROR
    4. S4 banned marketing phrases → ERROR
    """
    result = ValidationResult()

    lower_text = text.lower()

    # 1. Medical claim patterns (elevated from WARNING to ERROR)
    for pattern in MEDICAL_CLAIM_PATTERNS:
        matches = re.findall(pattern, lower_text)
        if matches:
            result.add_error(
                f"Medical claim in mental health content (pattern: {pattern}): {matches[:3]}"
            )

    # 2. Banned mental health phrases
    for phrase in BANNED_MENTAL_HEALTH_PHRASES:
        if phrase.lower() in lower_text:
            result.add_error(f"Banned mental health phrase: '{phrase}'")

    # 3. Therapy language patterns
    for pattern in THERAPY_LANGUAGE_PATTERNS:
        if re.search(pattern, lower_text):
            result.add_error(f"Therapy language detected: '{pattern}'")

    # 4. S4 banned marketing phrases
    violations = check_banned_phrases(text)
    for v in violations:
        result.add_error(f"S4 banned phrase in mental health content: '{v}'")

    return result
