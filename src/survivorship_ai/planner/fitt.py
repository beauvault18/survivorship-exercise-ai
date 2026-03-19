"""FITT (Frequency, Intensity, Time, Type) mapping — deterministic baseline generator.

Cancer-specific adjustments for the 6 target types:
  - Breast: lymphedema-safe resistance, ROM focus
  - Colorectal: ostomy-aware core work, musculoskeletal monitoring
  - Prostate: ADT-focused resistance + balance, pelvic floor
  - Lung: graded aerobic + breathing, interval option, dyspnea-guided
  - Thyroid: fatigue-paced standard aerobic + resistance
  - Testicular: post-RPLND core mods, testosterone deficiency, cardiovascular health
"""

from __future__ import annotations

from survivorship_ai.planner.questionnaire import (
    Questionnaire,
    CancerType,
    SurgeryType,
    ActivityLevel,
    SymptomSeverity,
    Equipment,
)
from survivorship_ai.planner.safety import SafetyResult


class FITTPlan:
    """Baseline FITT parameters derived from questionnaire and safety gates."""

    def __init__(self):
        # Aerobic
        self.aerobic_freq_days: int = 3
        self.aerobic_intensity: str = "RPE 3-4 (moderate)"
        self.aerobic_duration_min: int = 15
        self.aerobic_type: list[str] = ["walking"]
        self.aerobic_weekly_target_min: int = 75
        self.aerobic_progression: str = "Increase 5-10 min/week if tolerated"

        # Resistance
        self.resistance_freq_days: int = 2
        self.resistance_intensity: str = "RPE 4-5 (moderate)"
        self.resistance_sets: str = "1-2"
        self.resistance_reps: str = "8-12"
        self.resistance_type: list[str] = ["bodyweight", "resistance_bands"]
        self.resistance_progression: str = "Add 1 set after 2 weeks if tolerated"

        # Flexibility
        self.flexibility_freq_days: int = 3
        self.flexibility_duration_min: int = 10
        self.flexibility_hold_seconds: int = 15
        self.flexibility_type: list[str] = ["static_stretching"]

        # Balance
        self.balance_freq_days: int = 2
        self.balance_duration_min: int = 5
        self.balance_type: list[str] = ["standing_balance"]

        # Cancer-specific components
        self.breathing_exercises: bool = False
        self.pelvic_floor: bool = False
        self.rom_focus_areas: list[str] = []

        # Session structure
        self.warmup_min: int = 5
        self.cooldown_min: int = 5
        self.session_duration_min: int = 30

        # Weekly targets (ACS guidelines)
        self.weekly_moderate_target_min: int = 150
        self.strength_days_target: int = 2


def generate_fitt_baseline(q: Questionnaire, safety: SafetyResult) -> FITTPlan:
    """Generate deterministic FITT parameters from questionnaire + safety gates.

    Follows ACS/ACSM survivorship guidelines:
    - Build toward 150-300 min/week moderate activity
    - Strength training >= 2 days/week
    - Start below targets and increase gradually
    """
    plan = FITTPlan()

    # === Adjust based on current activity level ===
    if q.current_activity_level == ActivityLevel.SEDENTARY:
        plan.aerobic_duration_min = 10
        plan.aerobic_freq_days = 3
        plan.aerobic_intensity = "RPE 2-3 (light)"
        plan.aerobic_weekly_target_min = 50
        plan.resistance_sets = "1"
        plan.resistance_reps = "8-10"
    elif q.current_activity_level == ActivityLevel.LIGHT:
        plan.aerobic_duration_min = 15
        plan.aerobic_freq_days = 3
        plan.aerobic_intensity = "RPE 3-4 (light-moderate)"
        plan.aerobic_weekly_target_min = 75
        plan.resistance_sets = "1-2"
    elif q.current_activity_level == ActivityLevel.MODERATE:
        plan.aerobic_duration_min = 20
        plan.aerobic_freq_days = 4
        plan.aerobic_intensity = "RPE 4-5 (moderate)"
        plan.aerobic_weekly_target_min = 100
        plan.resistance_sets = "2"
        plan.resistance_reps = "10-12"
    elif q.current_activity_level == ActivityLevel.ACTIVE:
        plan.aerobic_duration_min = 30
        plan.aerobic_freq_days = 5
        plan.aerobic_intensity = "RPE 5-6 (moderate-vigorous)"
        plan.aerobic_weekly_target_min = 150
        plan.resistance_sets = "2-3"
        plan.resistance_reps = "10-15"

    # === Adjust for session duration preference ===
    plan.session_duration_min = q.session_duration_preference
    plan.aerobic_freq_days = min(plan.aerobic_freq_days, q.days_available)

    # === Safety cap on intensity ===
    if safety.intensity_cap:
        plan.aerobic_intensity = safety.intensity_cap
        plan.resistance_intensity = safety.intensity_cap

    # === Equipment-based type selection ===
    plan.aerobic_type = ["walking"]  # always available
    if Equipment.POOL in q.equipment_access:
        plan.aerobic_type.append("swimming")
        plan.aerobic_type.append("water_walking")
    if q.preferred_activities:
        aerobic_prefs = [a for a in q.preferred_activities if a in (
            "walking", "cycling", "swimming", "dancing", "hiking",
            "elliptical", "stationary_bike",
        )]
        plan.aerobic_type.extend(aerobic_prefs)
        plan.aerobic_type = list(set(plan.aerobic_type))

    plan.resistance_type = ["bodyweight"]
    if Equipment.RESISTANCE_BANDS in q.equipment_access:
        plan.resistance_type.append("resistance_bands")
    if Equipment.LIGHT_DUMBBELLS in q.equipment_access:
        plan.resistance_type.append("light_dumbbells")
    if Equipment.FULL_GYM in q.equipment_access:
        plan.resistance_type.extend(["machines", "cable", "dumbbells"])

    # === Symptom-based adjustments ===
    if q.fatigue in (SymptomSeverity.MODERATE, SymptomSeverity.SEVERE):
        plan.aerobic_duration_min = max(10, plan.aerobic_duration_min - 5)
        plan.aerobic_progression = "Increase only 2-5 min/week, allow rest days as needed"

    if q.neuropathy in (SymptomSeverity.MODERATE, SymptomSeverity.SEVERE):
        plan.balance_freq_days = min(q.days_available, 3)
        plan.balance_duration_min = 10
        plan.balance_type = ["supported_balance", "seated_balance", "proprioception"]

    if q.balance_issues in (SymptomSeverity.MODERATE, SymptomSeverity.SEVERE):
        plan.balance_type = ["seated_balance", "supported_standing"]

    # === Excluded modalities from safety ===
    if "high_impact" in safety.excluded_modalities:
        plan.aerobic_type = [t for t in plan.aerobic_type if t not in ("running", "jumping")]
    if "heavy_resistance" in safety.excluded_modalities:
        plan.resistance_intensity = "RPE 3-4 (light)"
        plan.resistance_sets = "1"

    # === Bone metastases: minimal plan ===
    if not safety.can_auto_plan:
        plan.aerobic_type = ["walking"]
        plan.aerobic_duration_min = 10
        plan.aerobic_intensity = "RPE 2-3 (light)"
        plan.resistance_freq_days = 0
        plan.resistance_type = []
        plan.aerobic_progression = (
            "Do NOT increase without guidance from qualified exercise professional"
        )
        return plan  # Skip cancer-specific adjustments for bone mets

    # =========================================================================
    # CANCER-SPECIFIC FITT ADJUSTMENTS
    # =========================================================================

    _adjust_breast(q, plan)
    _adjust_colorectal(q, plan)
    _adjust_prostate(q, plan)
    _adjust_lung(q, plan)
    _adjust_thyroid(q, plan)
    _adjust_testicular(q, plan)

    # =========================================================================
    # AGE-ADAPTIVE FITT ADJUSTMENTS
    # =========================================================================
    _apply_age_adjustments(q, plan)

    return plan


def _adjust_breast(q: Questionnaire, plan: FITTPlan) -> None:
    """Breast cancer FITT adjustments.

    - Lymphedema: progressive resistance is safe but start low
    - Post-surgery: ROM focus on shoulder/chest
    - Hormone therapy: weight-bearing + flexibility for joint symptoms
    """
    if CancerType.BREAST not in q.cancer_types:
        return

    # Post-surgery ROM focus
    if q.surgery_type in (SurgeryType.MASTECTOMY, SurgeryType.LUMPECTOMY):
        plan.rom_focus_areas.extend(["shoulder", "chest", "upper_back"])
        plan.flexibility_freq_days = max(plan.flexibility_freq_days, 4)
        plan.flexibility_type = ["static_stretching", "shoulder_rom", "chest_opener"]

    # Lymphedema-safe resistance progression
    if q.lymphedema_status != "none":
        plan.resistance_sets = "1"
        plan.resistance_reps = "10-15"
        plan.resistance_progression = (
            "Start light, increase load by no more than 10% every 2 weeks. "
            "Monitor affected limb volume/symptoms after each session."
        )

    # Aromatase inhibitor joint management
    if q.on_hormone_therapy:
        plan.flexibility_freq_days = max(plan.flexibility_freq_days, 5)
        plan.flexibility_duration_min = max(plan.flexibility_duration_min, 15)
        # Include weight-bearing for bone density
        if "walking" not in plan.aerobic_type:
            plan.aerobic_type.insert(0, "walking")


def _adjust_colorectal(q: Questionnaire, plan: FITTPlan) -> None:
    """Colorectal cancer FITT adjustments.

    - Ostomy: modified core exercises, avoid heavy Valsalva
    - Post-colectomy: timing around meals, hernia prevention
    - Evidence supports structured long-term exercise for improved DFS
    """
    if CancerType.COLORECTAL not in q.cancer_types:
        return

    # Ostomy modifications
    if q.has_ostomy:
        plan.resistance_type = [t for t in plan.resistance_type if t != "heavy_core"]
        if "heavy_valsalva" in []:  # placeholder — no heavy Valsalva
            pass
        plan.resistance_progression = (
            "Progress gradually. Avoid heavy Valsalva maneuvers. "
            "Monitor stoma site. Use supportive garment during exercise."
        )

    # Structured exercise evidence is strong — encourage adherence
    plan.aerobic_progression = (
        "Evidence supports long-term structured exercise for colorectal cancer "
        "survivors (improved disease-free survival). Increase 5-10 min/week, "
        "monitor for musculoskeletal complaints."
    )


def _adjust_prostate(q: Questionnaire, plan: FITTPlan) -> None:
    """Prostate cancer FITT adjustments.

    - ADT: resistance training priority for body composition + bone health
    - Incontinence: pelvic floor exercises
    - Older age: balance training priority
    """
    if CancerType.PROSTATE not in q.cancer_types:
        return

    # ADT-specific: prioritize resistance
    if q.on_hormone_therapy:
        plan.resistance_freq_days = max(plan.resistance_freq_days, 3)
        plan.resistance_progression = (
            "ADT evidence: progressive resistance training improves lean body mass, "
            "reduces body fat, and improves physical function. "
            "Aim for 2-3 sets of 8-12 reps targeting major muscle groups."
        )
        # Weight-bearing for bone density (ADT increases osteoporosis risk)
        if "walking" not in plan.aerobic_type:
            plan.aerobic_type.insert(0, "walking")

    # Pelvic floor
    if q.urinary_incontinence != SymptomSeverity.NONE:
        plan.pelvic_floor = True

    # Balance training for older population
    plan.balance_freq_days = max(plan.balance_freq_days, 3)
    plan.balance_duration_min = max(plan.balance_duration_min, 10)


def _adjust_lung(q: Questionnaire, plan: FITTPlan) -> None:
    """Lung cancer FITT adjustments.

    - Reduced pulmonary reserve: graded aerobic + breathing training
    - Interval training may be better tolerated
    - Longer programs (>=12 weeks) show larger effects
    - Dyspnea-guided intensity
    """
    if CancerType.LUNG not in q.cancer_types:
        return

    # Always include breathing exercises
    plan.breathing_exercises = True

    # Start conservative — pulmonary reserve concerns
    plan.aerobic_duration_min = max(10, plan.aerobic_duration_min - 5)

    # Dyspnea-based adjustments
    if q.dyspnea in (SymptomSeverity.MODERATE, SymptomSeverity.SEVERE):
        plan.aerobic_intensity = "RPE 2-3 (light), Borg dyspnea ≤4/10"
        plan.aerobic_type = ["walking", "stationary_bike"]  # lower dyspnea trigger
        plan.aerobic_progression = (
            "Use interval approach: 2-3 min activity, 1-2 min rest. "
            "Progress by reducing rest intervals before increasing duration. "
            "Monitor dyspnea with modified Borg scale."
        )

    # Post-surgical reduced capacity
    if q.surgery_type in (SurgeryType.LOBECTOMY, SurgeryType.PNEUMONECTOMY,
                          SurgeryType.WEDGE_RESECTION):
        plan.aerobic_duration_min = min(plan.aerobic_duration_min, 15)

    plan.flexibility_type.append("breathing_exercises")


def _adjust_thyroid(q: Questionnaire, plan: FITTPlan) -> None:
    """Thyroid cancer FITT adjustments.

    - Generally straightforward: standard aerobic + resistance
    - Primary target: fatigue management via structured activity
    - Post-thyroidectomy: neck ROM considerations
    """
    if CancerType.THYROID not in q.cancer_types:
        return

    # Fatigue pacing
    if q.fatigue != SymptomSeverity.NONE:
        plan.aerobic_progression = (
            "Thyroid cancer fatigue: symptom-based pacing recommended. "
            "Allow intensity to vary day to day. Home-based aerobic + resistance "
            "programs shown to improve fatigue and quality of life."
        )

    # Post-thyroidectomy neck considerations
    if q.surgery_type == SurgeryType.THYROIDECTOMY:
        plan.rom_focus_areas.append("neck")
        plan.flexibility_type.append("gentle_neck_stretching")


def _adjust_testicular(q: Questionnaire, plan: FITTPlan) -> None:
    """Testicular cancer FITT adjustments.

    - Post-RPLND: core exercise modifications, hernia prevention
    - Testosterone deficiency: resistance training priority
    - Younger population: may tolerate faster progression
    - Cardiovascular health: aerobic exercise priority (platinum late effects)
    """
    if CancerType.TESTICULAR not in q.cancer_types:
        return

    # Post-RPLND core modifications
    if q.had_rplnd:
        plan.resistance_progression = (
            "Post-RPLND: progress core exercises very gradually. Avoid heavy Valsalva "
            "maneuvers. Start with isometric core activation before dynamic exercises. "
            "Monitor for hernia symptoms at incision site."
        )

    # Testosterone deficiency: prioritize resistance + weight-bearing
    if q.on_hormone_therapy:
        plan.resistance_freq_days = max(plan.resistance_freq_days, 3)
        plan.resistance_progression = (
            "Testosterone deficiency: progressive resistance training improves muscle mass, "
            "bone density, and metabolic health. Aim for 2-3 sets targeting major muscle groups."
        )
        if "walking" not in plan.aerobic_type:
            plan.aerobic_type.insert(0, "walking")

    # Cardiovascular health priority (platinum late effects)
    plan.aerobic_freq_days = max(plan.aerobic_freq_days, 3)
    plan.aerobic_weekly_target_min = max(plan.aerobic_weekly_target_min, 150)


def _apply_age_adjustments(q: Questionnaire, plan: FITTPlan) -> None:
    """Age-adaptive FITT adjustments.

    Modulates warm-up, cool-down, balance, flexibility, and session duration.
    Never caps ambition — only modulates recovery and progression speed.
    """
    if q.age is None:
        return

    if q.age >= 70:
        # Extended warm-up and cool-down
        plan.warmup_min = max(plan.warmup_min, 10)
        plan.cooldown_min = max(plan.cooldown_min, 10)
        # Session duration cap for safety
        plan.session_duration_min = min(plan.session_duration_min, 45)
        # Balance priority
        plan.balance_freq_days = max(plan.balance_freq_days, 3)
        plan.balance_duration_min = max(plan.balance_duration_min, 10)
        # Flexibility priority
        plan.flexibility_freq_days = max(plan.flexibility_freq_days, 4)
        # Joint-friendly resistance
        plan.resistance_reps = "10-15"

    elif q.age >= 65:
        # Extended warm-up and cool-down
        plan.warmup_min = max(plan.warmup_min, 8)
        plan.cooldown_min = max(plan.cooldown_min, 8)
        # Balance priority
        plan.balance_freq_days = max(plan.balance_freq_days, 3)
        plan.balance_duration_min = max(plan.balance_duration_min, 10)
        # Flexibility priority
        plan.flexibility_freq_days = max(plan.flexibility_freq_days, 4)
        # Joint-friendly resistance
        plan.resistance_reps = "10-15"

    elif q.age >= 60:
        # Extended warm-up and cool-down
        plan.warmup_min = max(plan.warmup_min, 7)
        plan.cooldown_min = max(plan.cooldown_min, 7)
        # Balance awareness
        plan.balance_freq_days = max(plan.balance_freq_days, 3)
