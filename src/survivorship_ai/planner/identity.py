"""4-week identity evolution system.

Identity levels affect TONE ONLY — never exercise selection, safety, or stage.

The identity evolves on a 4-week review cycle based on completion percentage.
For initial plan generation (Week 1), identity always starts at RESTING_ATHLETE.
Safety overrides clamp identity to RESTING_ATHLETE regardless of week.
"""

from __future__ import annotations

import enum

from survivorship_ai.planner.progression import ProgressionStage
from survivorship_ai.planner.safety import SafetyResult


class IdentityLevel(str, enum.Enum):
    """4-level identity evolution — affects tone, not exercise."""
    RESTING_ATHLETE = "resting_athlete"
    RETURNING_ATHLETE = "returning_athlete"
    REBUILDING_ATHLETE = "rebuilding_athlete"
    RESILIENT_ATHLETE = "resilient_athlete"


# Identity-to-tone mapping
IDENTITY_TONE: dict[IdentityLevel, dict] = {
    IdentityLevel.RESTING_ATHLETE: {
        "name": "Resting Athlete",
        "tone": "Gentle, welcoming, patient",
        "sample_voice": "Your body remembers strength. We're here to reawaken it.",
        "coaching_approach": (
            "Emphasize safety and permission to rest. Celebrate showing up. "
            "Use language that honors the body's healing capacity."
        ),
    },
    IdentityLevel.RETURNING_ATHLETE: {
        "name": "Returning Athlete",
        "tone": "Encouraging, forward-looking, supportive",
        "sample_voice": "You're building momentum. Each session is a step forward.",
        "coaching_approach": (
            "Acknowledge progress. Build confidence through consistency. "
            "Gently introduce structure while maintaining flexibility."
        ),
    },
    IdentityLevel.REBUILDING_ATHLETE: {
        "name": "Rebuilding Athlete",
        "tone": "Confident, structured, purposeful",
        "sample_voice": "Your foundation is solid. Now we build on it.",
        "coaching_approach": (
            "Focus on progressive challenge. Introduce training concepts. "
            "Treat the person as capable and growing."
        ),
    },
    IdentityLevel.RESILIENT_ATHLETE: {
        "name": "Resilient Athlete",
        "tone": "Empowering, proud, affirming",
        "sample_voice": "You've earned this strength. Own it.",
        "coaching_approach": (
            "Celebrate earned resilience. Speak to their demonstrated commitment. "
            "Empower autonomous training decisions within safety bounds."
        ),
    },
}


def determine_identity_level(
    week_number: int = 1,
    safety: SafetyResult | None = None,
) -> IdentityLevel:
    """Determine identity level based on week number within a 4-week cycle.

    Args:
        week_number: Current week (1-based). Cycles every 4 weeks.
        safety: Safety result — if severe, clamps to RESTING_ATHLETE.

    Returns:
        IdentityLevel for tone guidance.
    """
    # Safety override: severe conditions → always resting
    if safety and not safety.can_auto_plan:
        return IdentityLevel.RESTING_ATHLETE
    if safety and safety.intensity_cap:
        # If there's an intensity cap, stay conservative
        return IdentityLevel.RESTING_ATHLETE

    # Map week within 4-week cycle
    cycle_week = ((week_number - 1) % 4) + 1

    if cycle_week == 1:
        return IdentityLevel.RESTING_ATHLETE
    elif cycle_week == 2:
        return IdentityLevel.RETURNING_ATHLETE
    elif cycle_week == 3:
        return IdentityLevel.REBUILDING_ATHLETE
    else:
        return IdentityLevel.RESILIENT_ATHLETE


def get_identity_context(level: IdentityLevel) -> dict:
    """Get identity context for prompt injection and display."""
    tone_info = IDENTITY_TONE[level]
    return {
        "identity_level": level.value,
        "identity_name": tone_info["name"],
        "tone": tone_info["tone"],
        "sample_voice": tone_info["sample_voice"],
        "coaching_approach": tone_info["coaching_approach"],
    }
