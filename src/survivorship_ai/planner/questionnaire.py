"""Questionnaire schema — no PHI by design.

Focused on the 6 target cancer types: breast, colorectal, prostate, lung,
thyroid (largest global survivorship populations per GLOBOCAN 2022), plus
testicular (most common cancer in young men, high cure rate).
"""

from __future__ import annotations

import enum
from typing import Any

from pydantic import BaseModel, Field


class CancerType(str, enum.Enum):
    """Target cancer types by global 5-year prevalence (GLOBOCAN 2022)."""
    BREAST = "breast"           # 8.18M, 92% 5yr survival
    COLORECTAL = "colorectal"   # 5.77M, 65% 5yr survival
    PROSTATE = "prostate"       # 5.03M, 98% 5yr survival
    LUNG = "lung"               # 3.22M, 29% 5yr survival
    THYROID = "thyroid"         # 2.91M, 98.4% 5yr survival
    TESTICULAR = "testicular"   # 0.27M, ~95% 5yr survival


class TreatmentType(str, enum.Enum):
    SURGERY = "surgery"
    CHEMOTHERAPY = "chemotherapy"
    RADIATION = "radiation"
    IMMUNOTHERAPY = "immunotherapy"
    HORMONE_THERAPY = "hormone_therapy"
    TARGETED_THERAPY = "targeted_therapy"
    STEM_CELL_TRANSPLANT = "stem_cell_transplant"
    OTHER = "other"


class SurgeryType(str, enum.Enum):
    # Breast
    MASTECTOMY = "mastectomy"
    LUMPECTOMY = "lumpectomy"
    # Prostate
    PROSTATECTOMY = "prostatectomy"
    # Colorectal
    COLECTOMY = "colectomy"
    # Lung
    LOBECTOMY = "lobectomy"
    PNEUMONECTOMY = "pneumonectomy"
    WEDGE_RESECTION = "wedge_resection"
    # Thyroid
    THYROIDECTOMY = "thyroidectomy"
    # Testicular
    ORCHIECTOMY = "orchiectomy"
    RPLND = "rplnd"  # retroperitoneal lymph node dissection
    # General
    LYMPH_NODE_DISSECTION = "lymph_node_dissection"
    OTHER = "other"
    NONE = "none"


class SymptomSeverity(str, enum.Enum):
    NONE = "none"
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


class ActivityLevel(str, enum.Enum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"


class AthleteBackground(str, enum.Enum):
    """Pre-diagnosis athletic background — informs progression staging."""
    NONE = "none"
    RECREATIONAL = "recreational"       # Casual gym-goer, jogger, etc.
    STRENGTH = "strength"               # Powerlifting, bodybuilding, CrossFit
    ENDURANCE = "endurance"             # Runners, cyclists, triathletes
    TEAM_SPORT = "team_sport"           # Soccer, basketball, etc.
    MIXED = "mixed"                     # Multiple disciplines


class PreDiagnosisActivity(str, enum.Enum):
    """Pre-diagnosis general activity level — broader than AthleteBackground."""
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"
    ATHLETE = "athlete"


class PrimaryGoal(str, enum.Enum):
    """Primary training goal — drives weekly structure and track selection."""
    GENERAL_FITNESS = "general_fitness"
    STRENGTH_REBUILD = "strength_rebuild"
    ENDURANCE_REBUILD = "endurance_rebuild"
    WEIGHT_MANAGEMENT = "weight_management"
    FLEXIBILITY_MOBILITY = "flexibility_mobility"
    FATIGUE_MANAGEMENT = "fatigue_management"
    RETURN_TO_SPORT = "return_to_sport"


class SecondaryEmphasis(str, enum.Enum):
    """Secondary emphasis — modifies accessory work within ±20% volume bounds."""
    NONE = "none"
    CORE_STABILITY = "core_stability"
    BALANCE = "balance"
    BONE_DENSITY = "bone_density"
    JOINT_HEALTH = "joint_health"
    CARDIOVASCULAR = "cardiovascular"
    MUSCLE_PRESERVATION = "muscle_preservation"
    PAIN_MANAGEMENT = "pain_management"


class LongTermAmbition(str, enum.Enum):
    """Long-term ambition — informs progression ceiling and pacing."""
    MAINTENANCE = "maintenance"
    PROGRESSIVE_FITNESS = "progressive_fitness"
    SPORT_RETURN = "sport_return"
    PEAK_PERFORMANCE = "peak_performance"


class Equipment(str, enum.Enum):
    NONE = "none"
    RESISTANCE_BANDS = "resistance_bands"
    LIGHT_DUMBBELLS = "light_dumbbells"
    FULL_GYM = "full_gym"
    HOME_BASIC = "home_basic"
    POOL = "pool"


class Questionnaire(BaseModel):
    """Survivorship exercise questionnaire — NO PHI fields.

    Focused on 6 cancer types: breast, colorectal, prostate, lung, thyroid, testicular.
    """

    # Cancer and treatment history (coarse, non-identifying)
    cancer_types: list[CancerType] = Field(
        ..., min_length=1, description="Cancer type(s) experienced"
    )
    cancer_stages: dict[str, str] = Field(
        default_factory=dict,
        description="Cancer stage per type, e.g. {'breast': 'Stage II'}",
    )
    treatments_received: list[TreatmentType] = Field(default_factory=list)
    treatment_dates: dict[str, str] = Field(
        default_factory=dict,
        description="Last treatment date per type, e.g. {'chemotherapy': '2025-06'}",
    )
    surgery_type: SurgeryType = Field(default=SurgeryType.NONE)
    months_since_treatment_completion: int = Field(
        ..., ge=0, description="Months since completing curative treatment"
    )

    # Current symptoms
    fatigue: SymptomSeverity = Field(default=SymptomSeverity.NONE)
    pain: SymptomSeverity = Field(default=SymptomSeverity.NONE)
    neuropathy: SymptomSeverity = Field(default=SymptomSeverity.NONE)
    balance_issues: SymptomSeverity = Field(default=SymptomSeverity.NONE)

    # Cancer-specific symptoms
    dyspnea: SymptomSeverity = Field(
        default=SymptomSeverity.NONE,
        description="Shortness of breath — especially relevant for lung cancer survivors",
    )
    urinary_incontinence: SymptomSeverity = Field(
        default=SymptomSeverity.NONE,
        description="Urinary issues — especially relevant for prostate cancer survivors",
    )

    # Lymphedema (breast, gynecological)
    lymphedema_status: str = Field(
        default="none",
        description="'none', 'at_risk', 'mild', 'moderate', 'severe'",
    )
    lymphedema_limb: str | None = Field(
        default=None, description="Affected limb if applicable (e.g. 'left_arm')"
    )

    # Ostomy (colorectal)
    has_ostomy: bool = Field(
        default=False,
        description="Has a colostomy or ileostomy — relevant for colorectal survivors",
    )

    # RPLND (testicular)
    had_rplnd: bool = Field(
        default=False,
        description="Had retroperitoneal lymph node dissection — relevant for testicular survivors",
    )

    # Hormone therapy status (prostate, breast)
    on_hormone_therapy: bool = Field(
        default=False,
        description="Currently on ADT (prostate) or aromatase inhibitors (breast)",
    )

    # Bone metastases (critical safety gate)
    bone_metastases: str = Field(
        default="no",
        description="'yes', 'no', or 'unknown'",
    )
    bone_metastases_locations: list[str] = Field(
        default_factory=list,
        description="e.g. ['spine', 'pelvis', 'femur']",
    )

    # Cardiopulmonary status (lung, general)
    heart_or_lung_disease: bool = Field(
        default=False,
        description="Comorbid heart or lung disease — ACS universal referral trigger",
    )

    # Demographics (non-identifying)
    age: int | None = Field(
        default=None, ge=18, le=120,
        description="Age in years — used for age-adaptive recovery modulation",
    )

    # Current activity and fitness
    current_activity_level: ActivityLevel = Field(default=ActivityLevel.SEDENTARY)
    minutes_per_week_current: int = Field(
        default=0, ge=0, description="Current weekly activity minutes"
    )

    # Practical
    equipment_access: list[Equipment] = Field(
        default_factory=lambda: [Equipment.NONE]
    )
    preferred_activities: list[str] = Field(
        default_factory=list,
        description="e.g. ['walking', 'swimming', 'yoga']",
    )
    days_available: int = Field(default=3, ge=1, le=7)
    session_duration_preference: int = Field(
        default=30, ge=10, le=90, description="Preferred session length in minutes"
    )

    # Goal and track selection
    pre_diagnosis_activity: PreDiagnosisActivity = Field(
        default=PreDiagnosisActivity.MODERATELY_ACTIVE,
        description="General pre-diagnosis activity level",
    )
    primary_goal: PrimaryGoal = Field(
        default=PrimaryGoal.GENERAL_FITNESS,
        description="Primary training goal — drives weekly structure",
    )
    secondary_emphasis: SecondaryEmphasis = Field(
        default=SecondaryEmphasis.NONE,
        description="Secondary emphasis — modifies accessory volume ±20%",
    )
    long_term_ambition: LongTermAmbition = Field(
        default=LongTermAmbition.MAINTENANCE,
        description="Long-term ambition — informs progression ceiling",
    )

    # Athletic background (for progression staging)
    athlete_background: AthleteBackground = Field(
        default=AthleteBackground.NONE,
        description="Pre-diagnosis athletic background",
    )
    pre_diagnosis_activity_description: str = Field(
        default="",
        description="Brief description of pre-diagnosis activity (e.g. 'ran 40 miles/week', 'competed in powerlifting')",
    )
    goal_return_to_sport: bool = Field(
        default=False,
        description="Whether the survivor has a goal of returning to a specific sport/activity",
    )
    weight_change_concern: str = Field(
        default="none",
        description="'none', 'weight_gain', 'muscle_loss', 'both'",
    )

    # Sleep (recovery factor)
    sleep_hours: str = Field(
        default="7_to_8",
        description="Typical nightly sleep: 'less_than_6', '6_to_7', '7_to_8', '8_to_9', '9_plus'",
    )

    # Clinical clearance
    clinician_clearance: bool = Field(
        default=False,
        description="Has a clinician cleared this person for exercise?",
    )
    clinician_restrictions: list[str] = Field(
        default_factory=list,
        description="Any specific restrictions from clinician",
    )
