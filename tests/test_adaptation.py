"""Tests for the adaptive weekly engine."""

from __future__ import annotations

import pytest

from survivorship_ai.planner.adaptation import (
    determine_adaptation,
    get_adaptation_context,
    AdaptationDecision,
    AdaptationResult,
    STAGE_RPE_MAX,
)
from survivorship_ai.planner.progression import ProgressionStage


class TestAdaptationDecisions:
    """Tests for determine_adaptation."""

    def test_default_is_maintain(self):
        result = determine_adaptation()
        assert result.decision == AdaptationDecision.MAINTAIN
        assert result.volume_modifier == 1.0
        assert result.intensity_modifier == 1.0

    def test_high_completion_low_rpe_good_energy_progresses(self):
        result = determine_adaptation(
            completion_pct=95.0,
            fatigue_trend="stable",
            avg_rpe=3.0,
            energy_level="good",
            stage=ProgressionStage.RECONDITIONING,
        )
        assert result.decision == AdaptationDecision.PROGRESS
        assert result.volume_modifier > 1.0
        assert result.intensity_modifier > 1.0

    def test_low_completion_reduces(self):
        result = determine_adaptation(
            completion_pct=60.0,
            fatigue_trend="stable",
            avg_rpe=4.0,
            energy_level="moderate",
        )
        assert result.decision == AdaptationDecision.REDUCE
        assert result.volume_modifier < 1.0

    def test_worsening_fatigue_reduces(self):
        result = determine_adaptation(
            completion_pct=80.0,
            fatigue_trend="worsening",
            avg_rpe=4.0,
            energy_level="moderate",
        )
        assert result.decision == AdaptationDecision.REDUCE

    def test_very_low_energy_deloads(self):
        result = determine_adaptation(
            completion_pct=80.0,
            fatigue_trend="stable",
            avg_rpe=4.0,
            energy_level="very_low",
        )
        assert result.decision == AdaptationDecision.DELOAD
        assert result.volume_modifier < 0.7

    def test_rpe_exceeds_ceiling_deloads(self):
        result = determine_adaptation(
            completion_pct=85.0,
            fatigue_trend="stable",
            avg_rpe=6.0,  # Stage 1 ceiling is 4
            energy_level="moderate",
            stage=ProgressionStage.RECONDITIONING,
        )
        assert result.decision == AdaptationDecision.DELOAD

    def test_very_low_completion_worsening_mobility(self):
        result = determine_adaptation(
            completion_pct=40.0,
            fatigue_trend="worsening",
            avg_rpe=3.0,
            energy_level="low",
        )
        assert result.decision == AdaptationDecision.MOBILITY_EMPHASIS
        assert result.volume_modifier <= 0.5

    def test_borderline_completion_maintains(self):
        result = determine_adaptation(
            completion_pct=75.0,
            fatigue_trend="stable",
            avg_rpe=4.0,
            energy_level="moderate",
        )
        assert result.decision == AdaptationDecision.MAINTAIN

    def test_high_completion_high_rpe_maintains(self):
        """High completion but RPE near ceiling → maintain, not progress."""
        result = determine_adaptation(
            completion_pct=95.0,
            fatigue_trend="stable",
            avg_rpe=4.0,  # Stage 1 max is 4, so avg_rpe > max-1
            energy_level="good",
            stage=ProgressionStage.RECONDITIONING,
        )
        assert result.decision == AdaptationDecision.MAINTAIN


class TestStageRPEMax:
    """Tests for stage RPE ceiling constants."""

    def test_all_stages_have_ceilings(self):
        for stage in ProgressionStage:
            assert stage in STAGE_RPE_MAX

    def test_ceilings_increase_with_stage(self):
        ceilings = [STAGE_RPE_MAX[s] for s in ProgressionStage]
        assert ceilings == sorted(ceilings)


class TestAdaptationContext:
    """Tests for get_adaptation_context."""

    def test_context_has_required_fields(self):
        result = determine_adaptation()
        ctx = get_adaptation_context(result)
        assert "adaptation_decision" in ctx
        assert "volume_modifier" in ctx
        assert "intensity_modifier" in ctx
        assert "reasoning" in ctx
