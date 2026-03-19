"""Tests for the survivorship document classifier."""

from __future__ import annotations

import pytest

from survivorship_ai.ingest.classify import (
    score_survivorship,
    classify_stage,
    _sigmoid,
)
from survivorship_ai.models import SurvivorshipStage


class TestSigmoid:
    """Tests for the sigmoid helper."""

    def test_sigmoid_zero(self):
        assert _sigmoid(0) == 0.5

    def test_sigmoid_positive(self):
        assert _sigmoid(5) > 0.99

    def test_sigmoid_negative(self):
        assert _sigmoid(-5) < 0.01

    def test_sigmoid_bounds(self):
        """Sigmoid output is always in [0, 1]."""
        for x in [-100, -10, -1, 0, 1, 10, 100]:
            val = _sigmoid(x)
            assert 0 <= val <= 1


class TestScoreSurvivorship:
    """Tests for score_survivorship."""

    def test_high_survivorship_text(self):
        text = (
            "This guide is for cancer survivors living well beyond cancer treatment. "
            "Survivorship care includes managing late effects and return to work programs. "
            "Post-treatment exercise is critical for cancer-free individuals in remission. "
            "Follow-up care should address survivorship needs."
        )
        score = score_survivorship(text)
        assert score > 0.7, f"Expected high survivorship score, got {score}"

    def test_low_survivorship_text(self):
        text = (
            "Prehabilitation before surgery is critical. During chemotherapy patients "
            "should focus on perioperative exercise. Neoadjuvant treatment protocols "
            "recommend prehab programs. Pre-surgical conditioning reduces inpatient rehabilitation time."
        )
        score = score_survivorship(text)
        assert score < 0.5, f"Expected low survivorship score, got {score}"

    def test_mixed_text(self):
        text = (
            "Exercise during and after cancer treatment. Survivorship care post-treatment "
            "and prehabilitation before surgery are both important. Cancer survivors should "
            "exercise during chemotherapy and continue into survivorship."
        )
        score = score_survivorship(text)
        assert 0.3 < score < 0.8, f"Expected mixed score, got {score}"

    def test_no_signals(self):
        text = "This book discusses cooking techniques for Italian cuisine."
        score = score_survivorship(text)
        assert score == 0.5, "Text with no signals should return 0.5"

    def test_empty_text(self):
        score = score_survivorship("")
        assert score == 0.5


class TestClassifyStage:
    """Tests for classify_stage."""

    def test_survivorship_only(self):
        assert classify_stage(0.85) == SurvivorshipStage.SURVIVORSHIP_ONLY

    def test_mixed(self):
        assert classify_stage(0.60) == SurvivorshipStage.MIXED

    def test_not_survivorship(self):
        assert classify_stage(0.30) == SurvivorshipStage.NOT_SURVIVORSHIP

    def test_boundary_high(self):
        """Score exactly at survivorship_only threshold."""
        assert classify_stage(0.75) == SurvivorshipStage.SURVIVORSHIP_ONLY

    def test_boundary_low(self):
        """Score exactly at mixed_lower threshold."""
        assert classify_stage(0.45) == SurvivorshipStage.MIXED

    def test_just_below_mixed(self):
        assert classify_stage(0.44) == SurvivorshipStage.NOT_SURVIVORSHIP
