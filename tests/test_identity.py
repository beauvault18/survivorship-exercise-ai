"""Tests for the identity evolution module."""

from __future__ import annotations

import pytest

from survivorship_ai.planner.identity import (
    determine_identity_level,
    get_identity_context,
    IdentityLevel,
    IDENTITY_TONE,
)
from survivorship_ai.planner.safety import SafetyResult


class TestIdentityLevelAssignment:
    """Tests for determine_identity_level."""

    def test_week_1_is_resting(self):
        level = determine_identity_level(week_number=1)
        assert level == IdentityLevel.RESTING_ATHLETE

    def test_week_2_is_returning(self):
        level = determine_identity_level(week_number=2)
        assert level == IdentityLevel.RETURNING_ATHLETE

    def test_week_3_is_rebuilding(self):
        level = determine_identity_level(week_number=3)
        assert level == IdentityLevel.REBUILDING_ATHLETE

    def test_week_4_is_resilient(self):
        level = determine_identity_level(week_number=4)
        assert level == IdentityLevel.RESILIENT_ATHLETE

    def test_week_5_cycles_to_resting(self):
        """Identity cycles every 4 weeks."""
        level = determine_identity_level(week_number=5)
        assert level == IdentityLevel.RESTING_ATHLETE

    def test_week_8_is_resilient(self):
        level = determine_identity_level(week_number=8)
        assert level == IdentityLevel.RESILIENT_ATHLETE


class TestSafetyOverride:
    """Tests for safety clamping to RESTING_ATHLETE."""

    def test_cant_auto_plan_clamps_to_resting(self):
        safety = SafetyResult()
        safety.can_auto_plan = False
        level = determine_identity_level(week_number=4, safety=safety)
        assert level == IdentityLevel.RESTING_ATHLETE

    def test_intensity_cap_clamps_to_resting(self):
        safety = SafetyResult()
        safety.intensity_cap = "RPE 3-4"
        level = determine_identity_level(week_number=3, safety=safety)
        assert level == IdentityLevel.RESTING_ATHLETE

    def test_normal_safety_allows_progression(self):
        safety = SafetyResult()
        level = determine_identity_level(week_number=4, safety=safety)
        assert level == IdentityLevel.RESILIENT_ATHLETE


class TestIdentityContext:
    """Tests for get_identity_context."""

    def test_all_levels_have_context(self):
        for level in IdentityLevel:
            ctx = get_identity_context(level)
            assert "identity_level" in ctx
            assert "identity_name" in ctx
            assert "tone" in ctx
            assert "sample_voice" in ctx
            assert "coaching_approach" in ctx

    def test_all_levels_have_tone_info(self):
        for level in IdentityLevel:
            assert level in IDENTITY_TONE
