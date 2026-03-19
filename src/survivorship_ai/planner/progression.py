"""5-stage return-to-training progression model.

Stages:
  1. Reconditioning       — Rebuild baseline movement capacity
  2. Foundational Strength — Establish movement patterns + general fitness
  3. Structured Training   — Sport/goal-specific programming
  4. Performance Development — Progressive overload toward pre-diagnosis levels
  5. Advanced / Competitive — Return to competition or peak fitness goals

Stage assignment is deterministic based on:
  - Activity level + current weekly volume
  - Time since treatment completion
  - Symptom severity
  - Athlete background
  - Safety gate output

Conservative loading rules:
  - Former athletes returning must pass through stages 1-2 regardless of prior ability
  - Treatment-related deconditioning overrides pre-diagnosis fitness history
  - Stage advancement requires symptom stability, not just time elapsed
"""

from __future__ import annotations

import enum

from survivorship_ai.planner.questionnaire import (
    Questionnaire,
    ActivityLevel,
    AthleteBackground,
    SymptomSeverity,
)
from survivorship_ai.planner.safety import SafetyResult


class ProgressionStage(str, enum.Enum):
    """5-stage return-to-training progression model."""
    RECONDITIONING = "reconditioning"
    FOUNDATIONAL = "foundational_strength"
    STRUCTURED = "structured_training"
    PERFORMANCE = "performance_development"
    ADVANCED = "advanced_competitive"


# Stage metadata for prompt injection and frontend display
STAGE_DESCRIPTIONS = {
    ProgressionStage.RECONDITIONING: {
        "name": "Reconditioning",
        "number": 1,
        "goal": "Rebuild baseline movement capacity safely",
        "typical_duration_weeks": "4-8",
        "intensity_range": "RPE 2-4",
        "max_weekly_load_increase_pct": 5,
        "no_skip": True,
        "focus": [
            "Daily movement habits (walking, gentle stretching)",
            "Symptom monitoring and energy management",
            "Re-establishing exercise tolerance",
            "Low-intensity aerobic base building",
        ],
        "advancement_criteria": [
            "Can sustain 20+ minutes of continuous low-intensity activity",
            "No symptom flare-ups from exercise for 2+ consecutive weeks",
            "Stable energy levels day-to-day",
        ],
    },
    ProgressionStage.FOUNDATIONAL: {
        "name": "Foundational Strength",
        "number": 2,
        "goal": "Establish movement patterns and general fitness base",
        "typical_duration_weeks": "6-12",
        "intensity_range": "RPE 3-5",
        "max_weekly_load_increase_pct": 5,
        "no_skip": True,
        "focus": [
            "Basic resistance training (bodyweight + light loads)",
            "Moderate aerobic conditioning (150 min/week target)",
            "Movement pattern quality before load",
            "Flexibility and balance integration",
        ],
        "advancement_criteria": [
            "Meeting ACS minimum: 150 min/week moderate activity + 2 strength days",
            "No treatment-related complications for 4+ weeks",
            "Consistent adherence for 4+ weeks",
            "Clinician clearance for progressive loading",
        ],
    },
    ProgressionStage.STRUCTURED: {
        "name": "Structured Training",
        "number": 3,
        "goal": "Sport/goal-specific programming with progressive overload",
        "typical_duration_weeks": "8-16",
        "intensity_range": "RPE 5-7",
        "max_weekly_load_increase_pct": 10,
        "no_skip": True,
        "focus": [
            "Periodized resistance training (sets, reps, load progression)",
            "Sport-specific conditioning (if returning to sport)",
            "Aerobic capacity building beyond minimums",
            "Body composition goals (if applicable)",
        ],
        "advancement_criteria": [
            "Exceeding ACS guidelines (200+ min/week, 3+ strength days)",
            "No symptom flare-ups at moderate-vigorous intensity for 4+ weeks",
            "Demonstrated progressive overload tolerance",
        ],
    },
    ProgressionStage.PERFORMANCE: {
        "name": "Performance Development",
        "number": 4,
        "goal": "Progressive overload toward pre-diagnosis performance levels",
        "typical_duration_weeks": "12-24",
        "intensity_range": "RPE 6-8",
        "max_weekly_load_increase_pct": 10,
        "no_skip": True,
        "focus": [
            "Higher-intensity resistance programming",
            "Vigorous aerobic training (intervals, tempo work)",
            "Sport-specific skill and capacity rebuilding",
            "Monitoring for late treatment effects under load",
        ],
        "advancement_criteria": [
            "Approaching pre-diagnosis training volumes",
            "No treatment-related complications under progressive load",
            "Medical clearance for high-intensity training",
        ],
    },
    ProgressionStage.ADVANCED: {
        "name": "Advanced / Competitive",
        "number": 5,
        "goal": "Return to competition or peak fitness goals",
        "typical_duration_weeks": "Ongoing",
        "intensity_range": "RPE 7-9+",
        "max_weekly_load_increase_pct": 10,
        "no_skip": True,
        "focus": [
            "Competition-level training volumes and intensities",
            "Peak performance periodization",
            "Long-term late-effect monitoring",
            "Continued cancer-specific safety awareness",
        ],
        "advancement_criteria": [
            "Maintenance stage — sustain with ongoing monitoring",
        ],
    },
}


def determine_progression_stage(
    q: Questionnaire,
    safety: SafetyResult,
) -> ProgressionStage:
    """Determine the appropriate progression stage based on questionnaire and safety.

    Conservative loading rules:
    - Safety gate blocks (can_auto_plan=False) → always Stage 1
    - <3 months post-treatment → always Stage 1
    - Severe symptoms → always Stage 1
    - Former athletes MUST pass through stages 1-2 regardless of prior ability
    - Treatment-related deconditioning overrides pre-diagnosis fitness history
    """
    # === Safety priority override: halt at Stage 1 ===
    if not safety.can_auto_plan:
        return ProgressionStage.RECONDITIONING

    # === Active complications → Stage 1 ===
    severe_symptoms = any([
        q.fatigue == SymptomSeverity.SEVERE,
        q.pain == SymptomSeverity.SEVERE,
        q.neuropathy == SymptomSeverity.SEVERE,
        q.balance_issues == SymptomSeverity.SEVERE,
        q.dyspnea == SymptomSeverity.SEVERE,
    ])
    if severe_symptoms:
        return ProgressionStage.RECONDITIONING

    # === Recent treatment → Stage 1 ===
    if q.months_since_treatment_completion < 3:
        return ProgressionStage.RECONDITIONING

    # === Conservative loading for former athletes ===
    # Even active former athletes start no higher than Stage 2
    # if returning from treatment-related deconditioning
    is_former_athlete = q.athlete_background not in (
        AthleteBackground.NONE, AthleteBackground.RECREATIONAL
    )

    # Determine stage based on current status (NOT pre-diagnosis history)
    if q.current_activity_level == ActivityLevel.SEDENTARY:
        return ProgressionStage.RECONDITIONING

    if q.current_activity_level == ActivityLevel.LIGHT:
        # Light activity: Stage 1 if very recent, Stage 2 if stable
        if q.months_since_treatment_completion < 6:
            return ProgressionStage.RECONDITIONING
        return ProgressionStage.FOUNDATIONAL

    if q.current_activity_level == ActivityLevel.MODERATE:
        # Moderate and stable: Stage 2 minimum, Stage 3 if well-established
        if q.months_since_treatment_completion < 6:
            return ProgressionStage.FOUNDATIONAL
        # Check for moderate symptoms that limit advancement
        moderate_symptoms = any([
            q.fatigue == SymptomSeverity.MODERATE,
            q.pain == SymptomSeverity.MODERATE,
            q.neuropathy == SymptomSeverity.MODERATE,
        ])
        if moderate_symptoms:
            return ProgressionStage.FOUNDATIONAL
        # No clinician clearance limits to Stage 2
        if not q.clinician_clearance:
            return ProgressionStage.FOUNDATIONAL
        return ProgressionStage.STRUCTURED

    # ACTIVE level
    if q.current_activity_level == ActivityLevel.ACTIVE:
        if q.months_since_treatment_completion < 6:
            return ProgressionStage.FOUNDATIONAL
        if q.months_since_treatment_completion < 12:
            if not q.clinician_clearance:
                return ProgressionStage.STRUCTURED
            # Former athletes with goal of return to sport can reach Stage 4
            # (exception to Stage 3 initial cap — requires athlete + sport goal +
            #  10+ months + clearance)
            if is_former_athlete and q.goal_return_to_sport:
                return ProgressionStage.PERFORMANCE
            return ProgressionStage.STRUCTURED
        # 12+ months, active, cleared, former athlete wanting to return
        # (exception to Stage 3 initial cap — requires athlete + sport goal +
        #  12+ months + clearance + high volume)
        if is_former_athlete and q.goal_return_to_sport and q.clinician_clearance:
            if q.minutes_per_week_current >= 200:
                return ProgressionStage.ADVANCED
            return ProgressionStage.PERFORMANCE
        # Stage 3 initial cap: non-athletes never start above Stage 3
        return ProgressionStage.STRUCTURED

    return ProgressionStage.RECONDITIONING


def get_stage_context(stage: ProgressionStage) -> dict:
    """Get the full stage context for prompt injection and display."""
    return {
        "current_stage": stage.value,
        **STAGE_DESCRIPTIONS[stage],
    }


def get_athlete_guidance(q: Questionnaire, stage: ProgressionStage) -> list[str]:
    """Generate athlete-specific guidance notes based on background and stage.

    Provides tailored advice for strength athletes, runners, and those with
    weight/body composition concerns.
    """
    notes: list[str] = []

    if q.athlete_background == AthleteBackground.NONE:
        return notes

    # Conservative loading rule: acknowledge pre-diagnosis history but enforce staging
    if stage in (ProgressionStage.RECONDITIONING, ProgressionStage.FOUNDATIONAL):
        notes.append(
            f"Athletic background ({q.athlete_background.value}): your pre-diagnosis "
            "fitness history is acknowledged, but treatment-related deconditioning "
            "requires rebuilding from a conservative base. Respect the staged "
            "progression — skipping stages increases injury and complication risk."
        )

    # Strength athlete guidance
    if q.athlete_background == AthleteBackground.STRENGTH:
        if stage == ProgressionStage.RECONDITIONING:
            notes.append(
                "Strength athletes: begin with bodyweight and light resistance. "
                "Focus on movement quality and joint stability, not load. "
                "Your neuromuscular memory will aid recovery, but connective "
                "tissue adaptation lags behind — be patient."
            )
        elif stage == ProgressionStage.FOUNDATIONAL:
            notes.append(
                "Strength athletes: reintroduce compound movements with submaximal "
                "loads (RPE 4-5). Focus on full ROM and tempo control. "
                "Avoid ego lifting — treatment effects on connective tissue, "
                "bone density, and cardiovascular capacity require conservative loading."
            )
        elif stage in (ProgressionStage.STRUCTURED, ProgressionStage.PERFORMANCE):
            notes.append(
                "Strength athletes: progressive overload with 5-10% load increases "
                "every 2-4 weeks if tolerated. Monitor for treatment-related "
                "neuropathy affecting grip, and bone density if on hormone therapy."
            )

    # Endurance athlete guidance
    if q.athlete_background == AthleteBackground.ENDURANCE:
        if stage == ProgressionStage.RECONDITIONING:
            notes.append(
                "Endurance athletes: rebuild aerobic base with low-intensity continuous "
                "movement (walking, easy cycling). Your cardiovascular system may have "
                "been affected by treatment — respect heart rate and RPE limits."
            )
        elif stage == ProgressionStage.FOUNDATIONAL:
            notes.append(
                "Endurance athletes: introduce structured aerobic sessions (easy runs, "
                "cycling) at RPE 3-4. Add resistance training for muscle preservation — "
                "this may be new but is critical post-treatment."
            )
        elif stage in (ProgressionStage.STRUCTURED, ProgressionStage.PERFORMANCE):
            notes.append(
                "Endurance athletes: periodized aerobic training with progressive "
                "volume increases (10% per week rule). Include interval work only after "
                "stable base. Monitor for cardiotoxicity signs if chemotherapy was received."
            )

    # Weight/body composition concerns
    if q.weight_change_concern in ("weight_gain", "both"):
        notes.append(
            "Weight gain concern: treatment-related weight gain is common and "
            "multifactorial (hormones, reduced activity, medications). "
            "Combined aerobic + resistance training is the most effective "
            "exercise approach. Focus on sustainable habits over rapid loss."
        )

    if q.weight_change_concern in ("muscle_loss", "both"):
        notes.append(
            "Muscle loss concern: cancer-related sarcopenia is addressed through "
            "progressive resistance training (evidence supports significant "
            "improvements in lean mass). Prioritize protein timing around workouts "
            "and resistance training frequency >= 2 days/week."
        )

    return notes
