"""Tests for the 5-stage return-to-training progression model."""

from __future__ import annotations

import pytest

from survivorship_ai.planner.questionnaire import (
    Questionnaire,
    CancerType,
    TreatmentType,
    SurgeryType,
    SymptomSeverity,
    ActivityLevel,
    Equipment,
    AthleteBackground,
)
from survivorship_ai.planner.safety import run_safety_gate
from survivorship_ai.planner.progression import (
    determine_progression_stage,
    get_stage_context,
    get_athlete_guidance,
    ProgressionStage,
    STAGE_DESCRIPTIONS,
)


def _make_questionnaire(**overrides) -> Questionnaire:
    """Create a questionnaire with sensible defaults and overrides."""
    defaults = {
        "cancer_types": [CancerType.BREAST],
        "treatments_received": [TreatmentType.SURGERY, TreatmentType.CHEMOTHERAPY],
        "surgery_type": SurgeryType.MASTECTOMY,
        "months_since_treatment_completion": 6,
        "fatigue": SymptomSeverity.MILD,
        "pain": SymptomSeverity.NONE,
        "neuropathy": SymptomSeverity.NONE,
        "balance_issues": SymptomSeverity.NONE,
        "current_activity_level": ActivityLevel.LIGHT,
        "minutes_per_week_current": 60,
        "equipment_access": [Equipment.HOME_BASIC],
        "preferred_activities": ["walking", "yoga"],
        "days_available": 4,
        "session_duration_preference": 30,
        "clinician_clearance": True,
    }
    defaults.update(overrides)
    return Questionnaire(**defaults)


class TestProgressionStageAssignment:
    """Tests for determine_progression_stage."""

    def test_bone_metastases_always_stage_1(self):
        """Safety gate block → always reconditioning."""
        q = _make_questionnaire(
            bone_metastases="yes",
            current_activity_level=ActivityLevel.ACTIVE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_severe_symptoms_always_stage_1(self):
        """Severe fatigue → always reconditioning."""
        q = _make_questionnaire(
            fatigue=SymptomSeverity.SEVERE,
            current_activity_level=ActivityLevel.MODERATE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_severe_pain_always_stage_1(self):
        q = _make_questionnaire(
            pain=SymptomSeverity.SEVERE,
            current_activity_level=ActivityLevel.ACTIVE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_recent_treatment_always_stage_1(self):
        """<3 months post-treatment → reconditioning."""
        q = _make_questionnaire(
            months_since_treatment_completion=2,
            current_activity_level=ActivityLevel.MODERATE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_sedentary_always_stage_1(self):
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.SEDENTARY,
            months_since_treatment_completion=12,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_light_recent_stage_1(self):
        """Light activity + <6 months → reconditioning."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.LIGHT,
            months_since_treatment_completion=4,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_light_established_stage_2(self):
        """Light activity + 6+ months → foundational."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.LIGHT,
            months_since_treatment_completion=8,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.FOUNDATIONAL

    def test_moderate_with_symptoms_stage_2(self):
        """Moderate activity but moderate symptoms → foundational."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.MODERATE,
            months_since_treatment_completion=8,
            fatigue=SymptomSeverity.MODERATE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.FOUNDATIONAL

    def test_moderate_stable_cleared_stage_3(self):
        """Moderate activity, stable, cleared → structured."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.MODERATE,
            months_since_treatment_completion=8,
            fatigue=SymptomSeverity.MILD,
            clinician_clearance=True,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.STRUCTURED

    def test_moderate_no_clearance_stage_2(self):
        """Moderate activity but no clinician clearance → foundational."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.MODERATE,
            months_since_treatment_completion=8,
            clinician_clearance=False,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.FOUNDATIONAL

    def test_active_former_athlete_stage_4(self):
        """Active former athlete with sport goal → performance."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.ACTIVE,
            months_since_treatment_completion=10,
            athlete_background=AthleteBackground.STRENGTH,
            goal_return_to_sport=True,
            clinician_clearance=True,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.PERFORMANCE

    def test_active_long_term_athlete_stage_5(self):
        """Active 12+ months, former athlete, high volume → advanced."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.ACTIVE,
            months_since_treatment_completion=18,
            minutes_per_week_current=250,
            athlete_background=AthleteBackground.ENDURANCE,
            goal_return_to_sport=True,
            clinician_clearance=True,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.ADVANCED


class TestConservativeLoadingRules:
    """Tests for conservative loading rules for former athletes."""

    def test_former_athlete_sedentary_stays_stage_1(self):
        """Former strength athlete but sedentary → stage 1 (not skipped)."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.SEDENTARY,
            months_since_treatment_completion=12,
            athlete_background=AthleteBackground.STRENGTH,
            goal_return_to_sport=True,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_former_athlete_recent_treatment_stays_stage_1(self):
        """Former endurance athlete but <3 months post → stage 1."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.ACTIVE,
            months_since_treatment_completion=1,
            athlete_background=AthleteBackground.ENDURANCE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_non_athlete_active_stage_3(self):
        """Non-athlete but active and stable → structured training."""
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.ACTIVE,
            months_since_treatment_completion=8,
            athlete_background=AthleteBackground.NONE,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.STRUCTURED


class TestAthleteGuidance:
    """Tests for get_athlete_guidance."""

    def test_no_athlete_no_notes(self):
        q = _make_questionnaire(athlete_background=AthleteBackground.NONE)
        notes = get_athlete_guidance(q, ProgressionStage.RECONDITIONING)
        assert len(notes) == 0

    def test_strength_athlete_reconditioning(self):
        q = _make_questionnaire(athlete_background=AthleteBackground.STRENGTH)
        notes = get_athlete_guidance(q, ProgressionStage.RECONDITIONING)
        assert len(notes) >= 2  # conservative + strength-specific
        assert any("bodyweight" in n.lower() for n in notes)

    def test_endurance_athlete_foundational(self):
        q = _make_questionnaire(athlete_background=AthleteBackground.ENDURANCE)
        notes = get_athlete_guidance(q, ProgressionStage.FOUNDATIONAL)
        assert any("aerobic" in n.lower() or "resistance" in n.lower() for n in notes)

    def test_weight_gain_concern(self):
        q = _make_questionnaire(
            athlete_background=AthleteBackground.RECREATIONAL,
            weight_change_concern="weight_gain",
        )
        notes = get_athlete_guidance(q, ProgressionStage.FOUNDATIONAL)
        assert any("weight gain" in n.lower() for n in notes)

    def test_muscle_loss_concern(self):
        q = _make_questionnaire(
            athlete_background=AthleteBackground.RECREATIONAL,
            weight_change_concern="muscle_loss",
        )
        notes = get_athlete_guidance(q, ProgressionStage.STRUCTURED)
        assert any("muscle" in n.lower() or "sarcopenia" in n.lower() for n in notes)


class TestStageContext:
    """Tests for get_stage_context and STAGE_DESCRIPTIONS."""

    def test_all_stages_have_descriptions(self):
        for stage in ProgressionStage:
            assert stage in STAGE_DESCRIPTIONS

    def test_stage_context_has_required_fields(self):
        for stage in ProgressionStage:
            ctx = get_stage_context(stage)
            assert "current_stage" in ctx
            assert "name" in ctx
            assert "number" in ctx
            assert "goal" in ctx
            assert "intensity_range" in ctx
            assert "focus" in ctx
            assert "advancement_criteria" in ctx

    def test_stage_numbers_sequential(self):
        numbers = [STAGE_DESCRIPTIONS[s]["number"] for s in ProgressionStage]
        assert numbers == [1, 2, 3, 4, 5]

    def test_stage_1_lowest_intensity(self):
        ctx = get_stage_context(ProgressionStage.RECONDITIONING)
        assert "2-4" in ctx["intensity_range"]

    def test_stage_5_highest_intensity(self):
        ctx = get_stage_context(ProgressionStage.ADVANCED)
        assert "9" in ctx["intensity_range"]


class TestSafetyPriorityOverride:
    """Tests for safety priority override — halt progression for active complications."""

    def test_severe_dyspnea_halts_progression(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.LUNG],
            dyspnea=SymptomSeverity.SEVERE,
            current_activity_level=ActivityLevel.ACTIVE,
            months_since_treatment_completion=24,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_severe_neuropathy_halts_progression(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.TESTICULAR],
            neuropathy=SymptomSeverity.SEVERE,
            current_activity_level=ActivityLevel.ACTIVE,
            athlete_background=AthleteBackground.STRENGTH,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING

    def test_severe_balance_halts_progression(self):
        q = _make_questionnaire(
            balance_issues=SymptomSeverity.SEVERE,
            current_activity_level=ActivityLevel.MODERATE,
            months_since_treatment_completion=12,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING
