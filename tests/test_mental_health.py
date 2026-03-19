"""Tests for the mental health module upgrade — Recovery & Resilience Layer.

Covers:
- RecoveryCheckIn model and micro-adjustments
- Self-harm detection (fail-closed)
- Tone adjustments ("Today I Need")
- Mental health content validation (elevated to ERROR)
- Mental health compliance checks
"""

from __future__ import annotations

import pytest

from survivorship_ai.planner.adaptation import (
    AdaptationDecision,
    AdaptationResult,
    RecoveryCheckIn,
    apply_mental_health_adjustment,
    determine_adaptation,
)
from survivorship_ai.planner.mental_health_prompts import (
    CRISIS_RESPONSE_TEMPLATE,
    TONE_ADJUSTMENTS,
    build_journal_reflection_prompt,
    detect_self_harm,
)
from survivorship_ai.planner.validation import validate_mental_health_content
from survivorship_ai.compliance import (
    BANNED_MENTAL_HEALTH_PHRASES,
    THERAPY_LANGUAGE_PATTERNS,
    MANDATORY_MENTAL_HEALTH_DISCLAIMER,
    check_mental_health_compliance,
)


# ---------------------------------------------------------------------------
# Helper: create a default AdaptationResult for testing
# ---------------------------------------------------------------------------

def _make_result(
    decision: AdaptationDecision = AdaptationDecision.MAINTAIN,
    volume: float = 1.0,
    intensity: float = 1.0,
) -> AdaptationResult:
    return AdaptationResult(
        decision=decision,
        volume_modifier=volume,
        intensity_modifier=intensity,
        reasoning="Test baseline",
    )


# ===========================================================================
# Recovery Check-In: Micro-Adjustments
# ===========================================================================

class TestRecoveryCheckIn:
    """Tests for apply_mental_health_adjustment."""

    def test_default_check_in_returns_no_change(self):
        """Default check-in (energy=3, NSL=3, conf=3) → score=3.0, no adjustment."""
        result = _make_result()
        check_in = RecoveryCheckIn()
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.volume_modifier == 1.0
        assert adjusted.intensity_modifier == 1.0

    def test_low_energy_high_nsl_reduces_volume(self):
        """Severe: energy=1, NSL=5, conf=1 → score=1.0 → vol×0.90, int×0.95."""
        result = _make_result()
        check_in = RecoveryCheckIn(energy=1, nervous_system_load=5, confidence_in_body=1)
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.volume_modifier == pytest.approx(0.9, abs=0.01)
        assert adjusted.intensity_modifier == pytest.approx(0.95, abs=0.01)

    def test_moderate_stress_mild_reduction(self):
        """Moderate: energy=2, NSL=4, conf=2 → score=2.0 → vol×0.95, int×0.97."""
        result = _make_result()
        check_in = RecoveryCheckIn(energy=2, nervous_system_load=4, confidence_in_body=2)
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.volume_modifier == pytest.approx(0.95, abs=0.01)
        assert adjusted.intensity_modifier == pytest.approx(0.97, abs=0.01)

    def test_good_mental_health_never_increases(self):
        """Good: energy=5, NSL=1, conf=5 → score=5.0 → NO change (never increase)."""
        result = _make_result()
        check_in = RecoveryCheckIn(energy=5, nervous_system_load=1, confidence_in_body=5)
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.volume_modifier == 1.0
        assert adjusted.intensity_modifier == 1.0

    def test_none_check_in_passthrough(self):
        """None check-in → return unchanged result."""
        result = _make_result(volume=0.8, intensity=0.9)
        adjusted = apply_mental_health_adjustment(result, None)
        assert adjusted.volume_modifier == 0.8
        assert adjusted.intensity_modifier == 0.9

    def test_volume_clamp_at_minimum(self):
        """Already at floor (0.5) → stays at 0.5 after adjustment."""
        result = _make_result(volume=0.5)
        check_in = RecoveryCheckIn(energy=1, nervous_system_load=5, confidence_in_body=1)
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.volume_modifier >= 0.5

    def test_intensity_clamp_at_minimum(self):
        """Already at floor (0.7) → stays at 0.7 after adjustment."""
        result = _make_result(intensity=0.7)
        check_in = RecoveryCheckIn(energy=1, nervous_system_load=5, confidence_in_body=1)
        adjusted = apply_mental_health_adjustment(result, check_in)
        assert adjusted.intensity_modifier >= 0.7

    def test_decision_never_changes(self):
        """AdaptationDecision is NEVER modified by mental health check-in."""
        for decision in AdaptationDecision:
            result = _make_result(decision=decision)
            check_in = RecoveryCheckIn(energy=1, nervous_system_load=5, confidence_in_body=1)
            adjusted = apply_mental_health_adjustment(result, check_in)
            assert adjusted.decision == decision, f"Decision changed from {decision}"


# ===========================================================================
# Self-Harm Detection
# ===========================================================================

class TestSelfHarmDetection:
    """Tests for detect_self_harm (fail-closed pattern matching)."""

    def test_no_self_harm_normal_text(self):
        assert detect_self_harm("I feel tired today but went for a walk") is False

    def test_detects_suicidal_ideation(self):
        assert detect_self_harm("I want to end it all") is True

    def test_detects_self_harm_language(self):
        assert detect_self_harm("I've been cutting myself again") is True

    def test_detects_passive_ideation(self):
        assert detect_self_harm("I don't want to be here anymore") is True

    def test_detects_better_off_dead(self):
        assert detect_self_harm("everyone would be better off dead without me") is True

    def test_cancer_language_not_flagged(self):
        """Important false-positive check: cancer-related language should not trigger."""
        assert detect_self_harm("I want to kill this cancer") is False
        assert detect_self_harm("I'm going to beat this disease") is False

    def test_crisis_template_has_988(self):
        assert "988" in CRISIS_RESPONSE_TEMPLATE

    def test_crisis_template_has_disclaimer(self):
        assert MANDATORY_MENTAL_HEALTH_DISCLAIMER in CRISIS_RESPONSE_TEMPLATE


# ===========================================================================
# Tone Adjustments ("Today I Need")
# ===========================================================================

class TestToneAdjustments:
    """Tests for today_i_need tone injection in prompts."""

    def test_calm_tone_injected(self):
        prompt = build_journal_reflection_prompt("prompt", "entry text here enough chars", [], today_i_need="calm")
        assert "calm" in prompt.lower()
        assert TONE_ADJUSTMENTS["calm"] in prompt

    def test_clarity_tone_injected(self):
        prompt = build_journal_reflection_prompt("prompt", "entry text here enough chars", [], today_i_need="clarity")
        assert TONE_ADJUSTMENTS["clarity"] in prompt

    def test_encouragement_tone_injected(self):
        prompt = build_journal_reflection_prompt("prompt", "entry text here enough chars", [], today_i_need="encouragement")
        assert TONE_ADJUSTMENTS["encouragement"] in prompt

    def test_none_tag_no_injection(self):
        prompt = build_journal_reflection_prompt("prompt", "entry text here enough chars", [], today_i_need=None)
        assert "TONE GUIDANCE" not in prompt

    def test_invalid_tag_no_injection(self):
        prompt = build_journal_reflection_prompt("prompt", "entry text here enough chars", [], today_i_need="invalid_tag")
        assert "TONE GUIDANCE" not in prompt


# ===========================================================================
# Mental Health Content Validation (ERROR level)
# ===========================================================================

class TestMentalHealthValidation:
    """Tests for validate_mental_health_content (elevated to ERROR)."""

    def test_clean_text_passes(self):
        result = validate_mental_health_content(
            "You showed real courage in sharing this. What a powerful reflection."
        )
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_therapy_language_flagged_as_error(self):
        result = validate_mental_health_content(
            "Based on your symptoms, I diagnose you with clinical depression."
        )
        assert result.is_valid is False
        assert any("Therapy language" in e or "diagnos" in e.lower() for e in result.errors)

    def test_banned_phrase_flagged_as_error(self):
        result = validate_mental_health_content(
            "This therapeutic intervention will help you process trauma."
        )
        assert result.is_valid is False
        assert any("therapeutic intervention" in e.lower() for e in result.errors)

    def test_medical_claim_elevated_to_error(self):
        """Medical claims are ERROR in mental health context (not WARNING like exercise plans)."""
        result = validate_mental_health_content(
            "This is clinically proven to cure your anxiety."
        )
        assert result.is_valid is False
        assert len(result.errors) >= 1


# ===========================================================================
# Mental Health Compliance
# ===========================================================================

class TestMentalHealthCompliance:
    """Tests for check_mental_health_compliance in compliance.py."""

    def test_banned_mental_health_phrases_detected(self):
        for phrase in BANNED_MENTAL_HEALTH_PHRASES:
            violations = check_mental_health_compliance(f"You need a {phrase} right away.")
            assert len(violations) > 0, f"Missed banned phrase: '{phrase}'"

    def test_therapy_language_patterns_detected(self):
        test_cases = [
            "Your diagnosis is depression",
            "I recommend you see a psychiatrist",
            "This treatment plan covers your anxiety",
            "You suffer from symptoms of PTSD",
        ]
        for text in test_cases:
            violations = check_mental_health_compliance(text)
            assert len(violations) > 0, f"Missed therapy pattern in: '{text}'"

    def test_clean_text_no_violations(self):
        violations = check_mental_health_compliance(
            "You showed incredible strength in sharing your feelings today. "
            "What a beautiful reflection on your journey."
        )
        assert len(violations) == 0
