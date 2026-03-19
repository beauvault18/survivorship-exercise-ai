"""Tests for the safety gate and FITT baseline."""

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
)
from survivorship_ai.planner.safety import run_safety_gate, SafetyResult
from survivorship_ai.planner.fitt import generate_fitt_baseline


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


class TestSafetyGate:
    """Tests for run_safety_gate."""

    def test_standard_case_can_auto_plan(self):
        q = _make_questionnaire()
        result = run_safety_gate(q)
        assert result.can_auto_plan is True
        assert len(result.referral_triggers) == 0

    def test_bone_metastases_disables_auto_plan(self):
        q = _make_questionnaire(
            bone_metastases="yes",
            bone_metastases_locations=["spine", "pelvis"],
        )
        result = run_safety_gate(q)
        assert result.can_auto_plan is False
        assert any("BONE METASTASES" in t for t in result.referral_triggers)
        assert "high_impact" in result.excluded_modalities
        assert "heavy_resistance" in result.excluded_modalities

    def test_bone_metastases_unknown(self):
        q = _make_questionnaire(bone_metastases="unknown")
        result = run_safety_gate(q)
        assert result.can_auto_plan is True
        assert result.intensity_cap == "RPE 3-4"
        assert any("unknown" in f.lower() for f in result.safety_flags)

    def test_severe_lymphedema_flagged(self):
        q = _make_questionnaire(lymphedema_status="severe")
        result = run_safety_gate(q)
        assert any("lymphedema" in f.lower() for f in result.safety_flags)
        assert any("lymphedema" in r.lower() for r in result.stop_rules)

    def test_mild_lymphedema_flagged(self):
        q = _make_questionnaire(lymphedema_status="mild")
        result = run_safety_gate(q)
        assert any("lymphedema" in f.lower() for f in result.safety_flags)

    def test_severe_fatigue_caps_intensity(self):
        q = _make_questionnaire(fatigue=SymptomSeverity.SEVERE)
        result = run_safety_gate(q)
        assert result.intensity_cap is not None
        assert any("fatigue" in f.lower() for f in result.safety_flags)

    def test_severe_pain_triggers_referral(self):
        q = _make_questionnaire(pain=SymptomSeverity.SEVERE)
        result = run_safety_gate(q)
        assert len(result.referral_triggers) > 0
        assert any("pain" in t.lower() for t in result.referral_triggers)

    def test_severe_neuropathy_excludes_modalities(self):
        q = _make_questionnaire(neuropathy=SymptomSeverity.SEVERE)
        result = run_safety_gate(q)
        assert "balance_unsupported" in result.excluded_modalities

    def test_severe_balance_triggers_referral(self):
        q = _make_questionnaire(balance_issues=SymptomSeverity.SEVERE)
        result = run_safety_gate(q)
        assert any("balance" in t.lower() for t in result.referral_triggers)

    def test_no_clinician_clearance(self):
        q = _make_questionnaire(clinician_clearance=False)
        result = run_safety_gate(q)
        assert any("clearance" in f.lower() for f in result.safety_flags)
        assert len(result.required_disclaimers) > 3  # extra disclaimer added

    def test_recent_treatment_caps_intensity(self):
        q = _make_questionnaire(months_since_treatment_completion=1)
        result = run_safety_gate(q)
        assert result.intensity_cap is not None
        assert any("3 months" in f for f in result.safety_flags)

    def test_clinician_restrictions_included(self):
        q = _make_questionnaire(
            clinician_restrictions=["No overhead lifting", "Avoid running"]
        )
        result = run_safety_gate(q)
        assert any("overhead" in f.lower() for f in result.safety_flags)
        assert any("running" in f.lower() for f in result.safety_flags)

    def test_default_stop_rules_always_present(self):
        q = _make_questionnaire()
        result = run_safety_gate(q)
        assert len(result.stop_rules) >= 3
        assert any("chest pain" in r.lower() for r in result.stop_rules)

    def test_default_disclaimers_always_present(self):
        q = _make_questionnaire()
        result = run_safety_gate(q)
        assert len(result.required_disclaimers) >= 3
        assert any("medical advice" in d.lower() for d in result.required_disclaimers)


class TestCancerSpecificSafety:
    """Tests for cancer-type-specific safety rules."""

    def test_breast_surgery_rom_flag(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.BREAST],
            surgery_type=SurgeryType.MASTECTOMY,
        )
        result = run_safety_gate(q)
        assert any("shoulder" in f.lower() or "breast surgery" in f.lower() for f in result.safety_flags)

    def test_breast_lymphedema_evidence(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.BREAST],
            lymphedema_status="mild",
        )
        result = run_safety_gate(q)
        assert any("resistance" in f.lower() and "lymphedema" in f.lower() for f in result.safety_flags)

    def test_breast_hormone_therapy(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.BREAST],
            on_hormone_therapy=True,
        )
        result = run_safety_gate(q)
        assert any("aromatase" in f.lower() or "hormone therapy" in f.lower() for f in result.safety_flags)

    def test_colorectal_ostomy_referral(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.COLORECTAL],
            surgery_type=SurgeryType.COLECTOMY,
            has_ostomy=True,
        )
        result = run_safety_gate(q)
        assert any("ostomy" in t.lower() for t in result.referral_triggers)
        assert any("stoma" in f.lower() for f in result.safety_flags)

    def test_colorectal_exercise_evidence_note(self):
        q = _make_questionnaire(cancer_types=[CancerType.COLORECTAL])
        result = run_safety_gate(q)
        assert any("disease-free survival" in f.lower() or "phase 3" in f.lower() for f in result.safety_flags)

    def test_prostate_adt_flags(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.PROSTATE],
            surgery_type=SurgeryType.PROSTATECTOMY,
            on_hormone_therapy=True,
        )
        result = run_safety_gate(q)
        assert any("adt" in f.lower() or "androgen deprivation" in f.lower() for f in result.safety_flags)
        assert any("sarcopenia" in f.lower() for f in result.safety_flags)

    def test_prostate_incontinence(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.PROSTATE],
            urinary_incontinence=SymptomSeverity.MODERATE,
        )
        result = run_safety_gate(q)
        assert any("pelvic floor" in f.lower() or "incontinence" in f.lower() for f in result.safety_flags)

    def test_lung_pulmonary_flags(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.LUNG],
            surgery_type=SurgeryType.LOBECTOMY,
        )
        result = run_safety_gate(q)
        assert any("pulmonary" in f.lower() for f in result.safety_flags)
        assert any("spo2" in r.lower() or "dyspnea" in r.lower() for r in result.stop_rules)

    def test_lung_severe_dyspnea_referral(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.LUNG],
            dyspnea=SymptomSeverity.SEVERE,
        )
        result = run_safety_gate(q)
        assert any("dyspnea" in t.lower() or "pulmonary" in t.lower() for t in result.referral_triggers)

    def test_lung_heart_lung_disease(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.LUNG],
            heart_or_lung_disease=True,
        )
        result = run_safety_gate(q)
        assert any("heart" in t.lower() or "lung disease" in t.lower() for t in result.referral_triggers)

    def test_thyroid_fatigue(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.THYROID],
            fatigue=SymptomSeverity.MODERATE,
        )
        result = run_safety_gate(q)
        assert any("thyroid" in f.lower() and "fatigue" in f.lower() for f in result.safety_flags)

    def test_thyroid_thyroidectomy(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.THYROID],
            surgery_type=SurgeryType.THYROIDECTOMY,
        )
        result = run_safety_gate(q)
        assert any("thyroidectomy" in f.lower() or "neck" in f.lower() for f in result.safety_flags)

    def test_testicular_cardiovascular_note(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.TESTICULAR],
            surgery_type=SurgeryType.ORCHIECTOMY,
        )
        result = run_safety_gate(q)
        assert any("cardiovascular" in f.lower() for f in result.safety_flags)

    def test_testicular_rplnd_core_restriction(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.TESTICULAR],
            had_rplnd=True,
        )
        result = run_safety_gate(q)
        assert any("rplnd" in f.lower() for f in result.safety_flags)
        assert "heavy_valsalva" in result.excluded_modalities


class TestFITTBaseline:
    """Tests for generate_fitt_baseline."""

    def test_standard_case(self):
        q = _make_questionnaire()
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)

        assert fitt.aerobic_freq_days >= 2
        assert fitt.aerobic_duration_min >= 10
        assert fitt.resistance_freq_days >= 2

    def test_sedentary_starts_low(self):
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.SEDENTARY,
            minutes_per_week_current=0,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)

        assert fitt.aerobic_duration_min <= 20
        assert fitt.aerobic_freq_days <= 3

    def test_active_gets_higher_baseline(self):
        q = _make_questionnaire(
            current_activity_level=ActivityLevel.ACTIVE,
            minutes_per_week_current=200,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)

        assert fitt.aerobic_duration_min >= 25

    def test_bone_metastases_minimal_plan(self):
        q = _make_questionnaire(bone_metastases="yes")
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)

        # Should have very conservative parameters
        assert fitt.aerobic_duration_min <= 15
        assert "RPE" in fitt.aerobic_intensity or "light" in fitt.aerobic_intensity.lower()


class TestCancerSpecificFITT:
    """Tests for cancer-type-specific FITT adjustments."""

    def test_breast_rom_focus(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.BREAST],
            surgery_type=SurgeryType.MASTECTOMY,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert "shoulder" in fitt.rom_focus_areas
        assert fitt.flexibility_freq_days >= 4

    def test_breast_lymphedema_resistance(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.BREAST],
            lymphedema_status="mild",
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.resistance_sets == "1"  # start conservative

    def test_colorectal_progression_note(self):
        q = _make_questionnaire(cancer_types=[CancerType.COLORECTAL])
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert "disease-free survival" in fitt.aerobic_progression.lower()

    def test_prostate_adt_resistance_priority(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.PROSTATE],
            on_hormone_therapy=True,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.resistance_freq_days >= 3
        assert fitt.balance_freq_days >= 3

    def test_prostate_pelvic_floor(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.PROSTATE],
            urinary_incontinence=SymptomSeverity.MILD,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.pelvic_floor is True

    def test_lung_breathing_exercises(self):
        q = _make_questionnaire(cancer_types=[CancerType.LUNG])
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.breathing_exercises is True

    def test_lung_dyspnea_interval(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.LUNG],
            dyspnea=SymptomSeverity.MODERATE,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert "interval" in fitt.aerobic_progression.lower()
        assert "borg" in fitt.aerobic_intensity.lower() or "borg" in fitt.aerobic_progression.lower()

    def test_thyroid_fatigue_pacing(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.THYROID],
            fatigue=SymptomSeverity.MODERATE,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert "pacing" in fitt.aerobic_progression.lower() or "vary" in fitt.aerobic_progression.lower()

    def test_thyroid_neck_rom(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.THYROID],
            surgery_type=SurgeryType.THYROIDECTOMY,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert "neck" in fitt.rom_focus_areas

    def test_testicular_aerobic_priority(self):
        q = _make_questionnaire(
            cancer_types=[CancerType.TESTICULAR],
            surgery_type=SurgeryType.ORCHIECTOMY,
        )
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.aerobic_freq_days >= 3
        assert fitt.aerobic_weekly_target_min >= 150
