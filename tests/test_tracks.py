"""Tests for the track logic module."""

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
    PrimaryGoal,
    SecondaryEmphasis,
    LongTermAmbition,
)
from survivorship_ai.planner.safety import run_safety_gate
from survivorship_ai.planner.progression import determine_progression_stage, ProgressionStage
from survivorship_ai.planner.tracks import (
    determine_tracks,
    get_track_context,
    TrackResult,
    TRACK_TEMPLATES,
    EARLY_STAGE_TEMPLATE,
)


def _make_questionnaire(**overrides) -> Questionnaire:
    defaults = {
        "cancer_types": [CancerType.BREAST],
        "treatments_received": [TreatmentType.SURGERY],
        "surgery_type": SurgeryType.MASTECTOMY,
        "months_since_treatment_completion": 8,
        "fatigue": SymptomSeverity.MILD,
        "pain": SymptomSeverity.NONE,
        "neuropathy": SymptomSeverity.NONE,
        "balance_issues": SymptomSeverity.NONE,
        "current_activity_level": ActivityLevel.MODERATE,
        "minutes_per_week_current": 100,
        "equipment_access": [Equipment.HOME_BASIC],
        "preferred_activities": ["walking"],
        "days_available": 5,
        "session_duration_preference": 30,
        "clinician_clearance": True,
        "primary_goal": PrimaryGoal.GENERAL_FITNESS,
        "secondary_emphasis": SecondaryEmphasis.NONE,
    }
    defaults.update(overrides)
    return Questionnaire(**defaults)


class TestTrackAssignment:
    """Tests for determine_tracks."""

    def test_default_general_fitness(self):
        q = _make_questionnaire()
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert result.primary_track == PrimaryGoal.GENERAL_FITNESS

    def test_strength_rebuild_track(self):
        q = _make_questionnaire(primary_goal=PrimaryGoal.STRENGTH_REBUILD)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert result.primary_track == PrimaryGoal.STRENGTH_REBUILD

    def test_stage_1_uses_early_template(self):
        q = _make_questionnaire(
            months_since_treatment_completion=1,
            current_activity_level=ActivityLevel.SEDENTARY,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.RECONDITIONING
        result = determine_tracks(q, safety, stage)
        # All session types should be from the early stage template
        for focus in result.weekly_structure.values():
            assert focus in EARLY_STAGE_TEMPLATE

    def test_stage_2_uses_early_template(self):
        q = _make_questionnaire(
            months_since_treatment_completion=8,
            current_activity_level=ActivityLevel.LIGHT,
        )
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        assert stage == ProgressionStage.FOUNDATIONAL
        result = determine_tracks(q, safety, stage)
        for focus in result.weekly_structure.values():
            assert focus in EARLY_STAGE_TEMPLATE

    def test_days_available_caps_schedule(self):
        q = _make_questionnaire(days_available=3)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert len(result.weekly_structure) <= 3

    def test_safety_override_heavy_resistance(self):
        q = _make_questionnaire(bone_metastases="yes")
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        # heavy_resistance is excluded → resistance should become resistance_light
        for focus in result.weekly_structure.values():
            assert focus != "resistance"


class TestSecondaryEmphasis:
    """Tests for secondary emphasis volume modifiers."""

    def test_no_emphasis_modifier_is_1(self):
        q = _make_questionnaire(secondary_emphasis=SecondaryEmphasis.NONE)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert result.volume_modifier == 1.0

    def test_muscle_preservation_increases_volume(self):
        q = _make_questionnaire(secondary_emphasis=SecondaryEmphasis.MUSCLE_PRESERVATION)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert result.volume_modifier > 1.0
        assert result.volume_modifier <= 1.2

    def test_pain_management_decreases_volume(self):
        q = _make_questionnaire(secondary_emphasis=SecondaryEmphasis.PAIN_MANAGEMENT)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert result.volume_modifier < 1.0
        assert result.volume_modifier >= 0.8

    def test_volume_modifier_clamped(self):
        """Volume modifier should never exceed ±20% (0.8-1.2)."""
        q = _make_questionnaire(secondary_emphasis=SecondaryEmphasis.MUSCLE_PRESERVATION)
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        assert 0.8 <= result.volume_modifier <= 1.2


class TestTrackContext:
    """Tests for get_track_context."""

    def test_context_has_required_fields(self):
        q = _make_questionnaire()
        safety = run_safety_gate(q)
        stage = determine_progression_stage(q, safety)
        result = determine_tracks(q, safety, stage)
        ctx = get_track_context(result)
        assert "primary_track" in ctx
        assert "primary_track_description" in ctx
        assert "secondary_emphasis" in ctx
        assert "volume_modifier" in ctx
        assert "weekly_structure" in ctx

    def test_all_goals_have_templates(self):
        for goal in PrimaryGoal:
            assert goal in TRACK_TEMPLATES
