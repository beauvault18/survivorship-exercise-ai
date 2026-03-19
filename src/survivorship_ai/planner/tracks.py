"""Track logic — primary goal drives weekly structure, secondary modifies accessories.

The primary goal determines the fundamental weekly training structure (which days
focus on resistance vs aerobic vs flexibility). The secondary emphasis modifies
accessory work volume within ±20% bounds.

Safety and stage always override track preferences:
- Stage 1-2: simplified general conditioning structure regardless of track
- Safety excluded modalities: remove conflicting session types
- Intensity caps: respected within track structure
"""

from __future__ import annotations

from dataclasses import dataclass, field

from survivorship_ai.planner.questionnaire import (
    Questionnaire,
    PrimaryGoal,
    SecondaryEmphasis,
)
from survivorship_ai.planner.progression import ProgressionStage
from survivorship_ai.planner.safety import SafetyResult


@dataclass
class TrackResult:
    """Result of track assignment."""
    primary_track: PrimaryGoal
    secondary_emphasis: SecondaryEmphasis
    weekly_structure: dict = field(default_factory=dict)
    volume_modifier: float = 1.0  # 0.8-1.2 for secondary emphasis


# Weekly structure templates by primary goal.
# Each maps day numbers (1-7) to session focus.
# Actual days used are capped by questionnaire.days_available.
TRACK_TEMPLATES: dict[PrimaryGoal, list[str]] = {
    PrimaryGoal.GENERAL_FITNESS: [
        "aerobic", "resistance", "aerobic", "resistance",
        "flexibility", "aerobic_light", "rest",
    ],
    PrimaryGoal.STRENGTH_REBUILD: [
        "resistance", "aerobic", "resistance", "aerobic",
        "resistance", "flexibility", "rest",
    ],
    PrimaryGoal.ENDURANCE_REBUILD: [
        "aerobic", "resistance", "aerobic", "aerobic",
        "resistance", "aerobic_light", "rest",
    ],
    PrimaryGoal.WEIGHT_MANAGEMENT: [
        "aerobic", "resistance", "aerobic", "resistance",
        "aerobic", "flexibility", "rest",
    ],
    PrimaryGoal.FLEXIBILITY_MOBILITY: [
        "flexibility", "aerobic", "flexibility", "resistance",
        "flexibility", "aerobic_light", "rest",
    ],
    PrimaryGoal.FATIGUE_MANAGEMENT: [
        "aerobic_light", "resistance_light", "flexibility",
        "aerobic_light", "resistance_light", "rest", "rest",
    ],
    PrimaryGoal.RETURN_TO_SPORT: [
        "resistance", "aerobic", "resistance", "aerobic",
        "sport_specific", "flexibility", "rest",
    ],
}

# Simplified templates for Stages 1-2 (general conditioning)
EARLY_STAGE_TEMPLATE: list[str] = [
    "aerobic_light", "resistance_light", "flexibility",
    "aerobic_light", "resistance_light", "rest", "rest",
]

# Volume modifiers by secondary emphasis
SECONDARY_VOLUME_MODIFIERS: dict[SecondaryEmphasis, dict] = {
    SecondaryEmphasis.NONE: {"modifier": 1.0, "accessory_focus": None},
    SecondaryEmphasis.CORE_STABILITY: {"modifier": 1.1, "accessory_focus": "core"},
    SecondaryEmphasis.BALANCE: {"modifier": 1.1, "accessory_focus": "balance"},
    SecondaryEmphasis.BONE_DENSITY: {"modifier": 1.15, "accessory_focus": "weight_bearing"},
    SecondaryEmphasis.JOINT_HEALTH: {"modifier": 0.9, "accessory_focus": "mobility"},
    SecondaryEmphasis.CARDIOVASCULAR: {"modifier": 1.15, "accessory_focus": "aerobic"},
    SecondaryEmphasis.MUSCLE_PRESERVATION: {"modifier": 1.2, "accessory_focus": "resistance"},
    SecondaryEmphasis.PAIN_MANAGEMENT: {"modifier": 0.85, "accessory_focus": "gentle_movement"},
}


def determine_tracks(
    q: Questionnaire,
    safety: SafetyResult,
    stage: ProgressionStage,
) -> TrackResult:
    """Determine primary track and secondary emphasis with weekly structure.

    Safety and stage always override track preferences.
    """
    result = TrackResult(
        primary_track=q.primary_goal,
        secondary_emphasis=q.secondary_emphasis,
    )

    # Stage 1-2: override to simplified general conditioning
    if stage in (ProgressionStage.RECONDITIONING, ProgressionStage.FOUNDATIONAL):
        template = EARLY_STAGE_TEMPLATE
    else:
        template = TRACK_TEMPLATES.get(q.primary_goal, TRACK_TEMPLATES[PrimaryGoal.GENERAL_FITNESS])

    # Cap to available days
    days = min(q.days_available, 7)
    day_schedule = template[:days]

    # Safety overrides: replace excluded session types
    if "high_impact" in safety.excluded_modalities:
        day_schedule = [
            s.replace("sport_specific", "aerobic_light") for s in day_schedule
        ]
    if "heavy_resistance" in safety.excluded_modalities:
        day_schedule = [
            s.replace("resistance", "resistance_light") for s in day_schedule
        ]
    if "heavy_valsalva" in safety.excluded_modalities:
        day_schedule = [
            s.replace("resistance", "resistance_light") if s == "resistance" else s
            for s in day_schedule
        ]

    # Build weekly structure
    result.weekly_structure = {
        f"day_{i+1}": focus for i, focus in enumerate(day_schedule)
    }

    # Apply secondary emphasis volume modifier (clamped to ±20%)
    secondary_config = SECONDARY_VOLUME_MODIFIERS.get(
        q.secondary_emphasis,
        SECONDARY_VOLUME_MODIFIERS[SecondaryEmphasis.NONE],
    )
    result.volume_modifier = max(0.8, min(1.2, secondary_config["modifier"]))

    return result


def get_track_context(result: TrackResult) -> dict:
    """Get track context for prompt injection."""
    secondary_config = SECONDARY_VOLUME_MODIFIERS.get(
        result.secondary_emphasis,
        SECONDARY_VOLUME_MODIFIERS[SecondaryEmphasis.NONE],
    )

    return {
        "primary_track": result.primary_track.value,
        "primary_track_description": _get_track_description(result.primary_track),
        "secondary_emphasis": result.secondary_emphasis.value,
        "accessory_focus": secondary_config.get("accessory_focus"),
        "volume_modifier": result.volume_modifier,
        "weekly_structure": result.weekly_structure,
    }


def _get_track_description(goal: PrimaryGoal) -> str:
    """Get a human-readable description of the primary track."""
    descriptions = {
        PrimaryGoal.GENERAL_FITNESS: (
            "Balanced program emphasizing overall health: aerobic conditioning, "
            "foundational resistance training, and flexibility."
        ),
        PrimaryGoal.STRENGTH_REBUILD: (
            "Resistance-focused program rebuilding muscular strength and function. "
            "Progressive overload with aerobic conditioning for recovery."
        ),
        PrimaryGoal.ENDURANCE_REBUILD: (
            "Aerobic-focused program rebuilding cardiovascular endurance. "
            "Resistance training included for injury prevention and muscle preservation."
        ),
        PrimaryGoal.WEIGHT_MANAGEMENT: (
            "Combined aerobic and resistance program optimized for healthy body composition. "
            "Higher caloric expenditure through balanced training volume."
        ),
        PrimaryGoal.FLEXIBILITY_MOBILITY: (
            "Flexibility-focused program with mobility work as the primary driver. "
            "Aerobic and resistance work included at moderate volume."
        ),
        PrimaryGoal.FATIGUE_MANAGEMENT: (
            "Gentle, symptom-paced program prioritizing energy conservation. "
            "Low-intensity sessions with built-in rest days and flexibility."
        ),
        PrimaryGoal.RETURN_TO_SPORT: (
            "Sport-specific preparation with progressive conditioning. "
            "Resistance and aerobic base building with sport-specific sessions."
        ),
    }
    return descriptions.get(goal, descriptions[PrimaryGoal.GENERAL_FITNESS])
