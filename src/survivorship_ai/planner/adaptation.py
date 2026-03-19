"""Adaptive weekly engine — deterministic adaptation decisions.

Based on completion percentage, fatigue trend, RPE, and energy level,
produces one of 5 adaptation decisions that modify volume and intensity
for the next week's plan.

For initial plan generation (no prior data), defaults to MAINTAIN.
This module powers future adaptive replanning (Week 2+).
"""

from __future__ import annotations

import enum
from dataclasses import dataclass

from survivorship_ai.planner.progression import ProgressionStage, STAGE_DESCRIPTIONS


class AdaptationDecision(str, enum.Enum):
    """5 possible adaptation decisions."""
    MAINTAIN = "maintain"
    PROGRESS = "progress"
    REDUCE = "reduce"
    DELOAD = "deload"
    MOBILITY_EMPHASIS = "mobility_emphasis"


@dataclass
class AdaptationResult:
    """Result of the adaptation engine."""
    decision: AdaptationDecision
    volume_modifier: float     # 0.5-1.1 multiplier on volume
    intensity_modifier: float  # 0.7-1.1 multiplier on intensity
    reasoning: str


# Stage-specific RPE maximums (upper bound of each stage's intensity range)
STAGE_RPE_MAX: dict[ProgressionStage, float] = {
    ProgressionStage.RECONDITIONING: 4.0,
    ProgressionStage.FOUNDATIONAL: 5.0,
    ProgressionStage.STRUCTURED: 7.0,
    ProgressionStage.PERFORMANCE: 8.0,
    ProgressionStage.ADVANCED: 9.0,
}


def determine_adaptation(
    completion_pct: float = 80.0,
    fatigue_trend: str = "stable",
    avg_rpe: float = 3.0,
    energy_level: str = "moderate",
    stage: ProgressionStage = ProgressionStage.RECONDITIONING,
) -> AdaptationResult:
    """Determine the adaptation decision for the next week.

    Args:
        completion_pct: Percentage of planned sessions completed (0-100).
        fatigue_trend: One of "improving", "stable", "worsening".
        avg_rpe: Average RPE reported across completed sessions.
        energy_level: One of "high", "good", "moderate", "low", "very_low".
        stage: Current progression stage (determines RPE ceiling).

    Returns:
        AdaptationResult with decision, modifiers, and reasoning.
    """
    stage_max_rpe = STAGE_RPE_MAX.get(stage, 5.0)

    # === MOBILITY EMPHASIS: very low completion + worsening fatigue ===
    if completion_pct < 50.0 and fatigue_trend == "worsening":
        return AdaptationResult(
            decision=AdaptationDecision.MOBILITY_EMPHASIS,
            volume_modifier=0.5,
            intensity_modifier=0.7,
            reasoning=(
                f"Low completion ({completion_pct:.0f}%) with worsening fatigue. "
                "Shifting to mobility-focused recovery week."
            ),
        )

    # === DELOAD: RPE exceeds stage ceiling or very low energy ===
    if avg_rpe >= stage_max_rpe + 1 or energy_level == "very_low":
        return AdaptationResult(
            decision=AdaptationDecision.DELOAD,
            volume_modifier=0.6,
            intensity_modifier=0.7,
            reasoning=(
                f"RPE ({avg_rpe:.1f}) exceeds stage ceiling ({stage_max_rpe}) "
                f"or energy is very low. Prescribing deload week."
            ),
        )

    # === REDUCE: low completion or worsening fatigue ===
    if completion_pct < 70.0 or fatigue_trend == "worsening":
        return AdaptationResult(
            decision=AdaptationDecision.REDUCE,
            volume_modifier=0.8,
            intensity_modifier=0.9,
            reasoning=(
                f"Completion ({completion_pct:.0f}%) below threshold or fatigue worsening. "
                "Reducing volume and intensity to promote recovery."
            ),
        )

    # === PROGRESS: high completion, RPE within range, good energy ===
    if (
        completion_pct >= 90.0
        and avg_rpe <= stage_max_rpe - 1
        and energy_level in ("high", "good")
    ):
        return AdaptationResult(
            decision=AdaptationDecision.PROGRESS,
            volume_modifier=1.1,
            intensity_modifier=1.05,
            reasoning=(
                f"Strong completion ({completion_pct:.0f}%), RPE ({avg_rpe:.1f}) well within "
                f"stage range, energy {energy_level}. Progressing volume and intensity."
            ),
        )

    # === MAINTAIN: default — adequate completion, stable fatigue ===
    return AdaptationResult(
        decision=AdaptationDecision.MAINTAIN,
        volume_modifier=1.0,
        intensity_modifier=1.0,
        reasoning=(
            f"Completion ({completion_pct:.0f}%), RPE ({avg_rpe:.1f}), "
            f"fatigue {fatigue_trend}. Maintaining current program."
        ),
    )


@dataclass
class RecoveryCheckIn:
    """Mental health recovery check-in data.

    Captures subjective daily state that can modulate training load
    downward (never upward). Used by apply_mental_health_adjustment().
    """
    energy: int = 3              # 1-5 (1=very low, 5=high)
    nervous_system_load: int = 3  # 1-5 (1=calm, 5=overwhelmed)
    confidence_in_body: int = 3   # 1-5 (1=very low, 5=high)
    today_i_need: str | None = None  # "calm", "clarity", "encouragement", "structure"


def apply_mental_health_adjustment(
    result: AdaptationResult,
    check_in: RecoveryCheckIn | None,
) -> AdaptationResult:
    """Apply mental health micro-adjustments to an adaptation result.

    Rules:
    - Can ONLY reduce volume/intensity, never increase.
    - Max reduction: volume ×0.90 (10%), intensity ×0.95 (5%).
    - Never modifies the adaptation decision — only numeric modifiers.
    - Returns unchanged result if check_in is None.

    Args:
        result: The existing AdaptationResult from determine_adaptation().
        check_in: Optional RecoveryCheckIn from the user's daily check-in.

    Returns:
        A new AdaptationResult with adjusted modifiers (or the original if no adjustment).
    """
    if check_in is None:
        return result

    # Compute composite mental score (1.0-5.0)
    # Invert NSL so higher = better (6 - NSL gives 1-5 where 5=calm)
    mental_score = (
        check_in.energy + (6 - check_in.nervous_system_load) + check_in.confidence_in_body
    ) / 3.0

    # Determine multipliers based on mental score
    if mental_score < 2.0:
        # Severe: max reduction
        vol_mult = 0.90
        int_mult = 0.95
    elif mental_score < 3.0:
        # Moderate stress: mild reduction
        vol_mult = 0.95
        int_mult = 0.97
    else:
        # Adequate or good: no change (never increase)
        vol_mult = 1.0
        int_mult = 1.0

    # If no adjustment needed, return unchanged
    if vol_mult == 1.0 and int_mult == 1.0:
        return result

    # Apply multipliers with floor clamping
    new_volume = max(result.volume_modifier * vol_mult, 0.5)
    new_intensity = max(result.intensity_modifier * int_mult, 0.7)

    return AdaptationResult(
        decision=result.decision,  # NEVER change the decision
        volume_modifier=round(new_volume, 3),
        intensity_modifier=round(new_intensity, 3),
        reasoning=(
            f"{result.reasoning} | Mental health adjustment: "
            f"score {mental_score:.1f}/5.0, volume x{vol_mult}, intensity x{int_mult}"
        ),
    )


def get_adaptation_context(result: AdaptationResult) -> dict:
    """Get adaptation context for prompt injection and display."""
    return {
        "adaptation_decision": result.decision.value,
        "volume_modifier": result.volume_modifier,
        "intensity_modifier": result.intensity_modifier,
        "reasoning": result.reasoning,
    }
