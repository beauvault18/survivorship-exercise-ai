"""Tests for age-adaptive safety and FITT adjustments."""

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
from survivorship_ai.planner.safety import run_safety_gate
from survivorship_ai.planner.fitt import generate_fitt_baseline


def _make_questionnaire(**overrides) -> Questionnaire:
    defaults = {
        "cancer_types": [CancerType.BREAST],
        "treatments_received": [TreatmentType.SURGERY],
        "surgery_type": SurgeryType.LUMPECTOMY,
        "months_since_treatment_completion": 12,
        "fatigue": SymptomSeverity.NONE,
        "pain": SymptomSeverity.NONE,
        "neuropathy": SymptomSeverity.NONE,
        "balance_issues": SymptomSeverity.NONE,
        "current_activity_level": ActivityLevel.MODERATE,
        "minutes_per_week_current": 100,
        "equipment_access": [Equipment.HOME_BASIC],
        "preferred_activities": ["walking"],
        "days_available": 4,
        "session_duration_preference": 45,
        "clinician_clearance": True,
    }
    defaults.update(overrides)
    return Questionnaire(**defaults)


class TestAgeSafetyAdaptations:
    """Tests for age-adaptive safety flags."""

    def test_no_age_no_flags(self):
        q = _make_questionnaire(age=None)
        safety = run_safety_gate(q)
        assert not any("Age " in f for f in safety.safety_flags)

    def test_young_no_age_flags(self):
        q = _make_questionnaire(age=35)
        safety = run_safety_gate(q)
        assert not any("Age 35" in f for f in safety.safety_flags)

    def test_age_60_joint_friendly(self):
        q = _make_questionnaire(age=60)
        safety = run_safety_gate(q)
        age_flags = [f for f in safety.safety_flags if "Age 60" in f]
        assert len(age_flags) > 0
        assert any("joint" in f.lower() for f in age_flags)

    def test_age_65_balance_priority(self):
        q = _make_questionnaire(age=65)
        safety = run_safety_gate(q)
        age_flags = [f for f in safety.safety_flags if "Age 65" in f]
        assert len(age_flags) > 0
        assert any("balance" in f.lower() for f in age_flags)

    def test_age_70_cardiovascular_monitoring(self):
        q = _make_questionnaire(age=72)
        safety = run_safety_gate(q)
        age_flags = [f for f in safety.safety_flags if "Age 72" in f]
        assert len(age_flags) > 0
        assert any("cardiovascular" in f.lower() or "sarcopenia" in f.lower() for f in age_flags)


class TestAgeFITTAdjustments:
    """Tests for age-adaptive FITT modifications."""

    def test_no_age_default_warmup(self):
        q = _make_questionnaire(age=None)
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.warmup_min == 5  # default

    def test_age_60_extended_warmup(self):
        q = _make_questionnaire(age=60)
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.warmup_min >= 7

    def test_age_65_balance_freq(self):
        q = _make_questionnaire(age=65)
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.balance_freq_days >= 3
        assert fitt.flexibility_freq_days >= 4

    def test_age_70_session_cap(self):
        q = _make_questionnaire(age=70, session_duration_preference=60)
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        assert fitt.session_duration_min <= 45

    def test_age_never_caps_ambition(self):
        """Age adjustments should never prevent exercise — only modulate."""
        q = _make_questionnaire(age=75, current_activity_level=ActivityLevel.ACTIVE)
        safety = run_safety_gate(q)
        fitt = generate_fitt_baseline(q, safety)
        # Should still have aerobic and resistance
        assert fitt.aerobic_freq_days > 0
        assert fitt.resistance_freq_days > 0
