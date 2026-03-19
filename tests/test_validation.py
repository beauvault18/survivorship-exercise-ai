"""Tests for post-LLM structural validation."""

from __future__ import annotations

import pytest

from survivorship_ai.planner.validation import validate_plan, ValidationResult


class TestValidatePlan:
    """Tests for validate_plan."""

    @pytest.fixture
    def valid_plan(self):
        return {
            "summary": "A test exercise plan",
            "cancer_type_focus": "breast",
            "safety_flags": ["Monitor fatigue"],
            "referral_triggers": [],
            "disclaimers": [
                "This program is AI-generated for educational purposes only and is not "
                "medical advice. Consult your oncologist or licensed healthcare provider "
                "before beginning any exercise program."
            ],
            "weekly_plan": [
                {
                    "day": "Day 1",
                    "focus": "Aerobic + Flexibility",
                    "main": [
                        {
                            "name": "Walking",
                            "sets": "1",
                            "reps_or_duration": "20 min",
                            "intensity": "RPE 3-4",
                            "citation_ids": ["test_exercise_001"],
                        }
                    ],
                }
            ],
            "progression_rules": ["Increase 5 min/week if tolerated"],
            "stop_rules": ["Stop if chest pain"],
            "cancer_specific_notes": ["Breast cancer: monitor lymphedema"],
            "citations": [
                {"snippet_id": "test_exercise_001", "rationale": "Aerobic base building"}
            ],
        }

    @pytest.fixture
    def fitt_baseline(self):
        return {
            "aerobic": {
                "frequency": "3 days/week",
                "intensity": "RPE 3-4",
                "duration": "15 min",
                "type": ["walking"],
            },
            "resistance": {
                "frequency": "2 days/week",
                "intensity": "RPE 4-5",
                "sets": "1-2",
                "reps": "8-12",
            },
        }

    def test_valid_plan_passes(self, valid_plan, fitt_baseline):
        curated_ids = {"test_exercise_001"}
        result = validate_plan(valid_plan, curated_ids, fitt_baseline)
        assert len(result.errors) == 0

    def test_missing_summary_is_error(self, valid_plan, fitt_baseline):
        del valid_plan["summary"]
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("summary" in e for e in result.errors)

    def test_missing_weekly_plan_is_error(self, valid_plan, fitt_baseline):
        del valid_plan["weekly_plan"]
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("weekly_plan" in e for e in result.errors)

    def test_missing_disclaimers_is_error(self, valid_plan, fitt_baseline):
        del valid_plan["disclaimers"]
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("disclaimers" in e for e in result.errors)

    def test_missing_recommended_fields_are_warnings(self, fitt_baseline):
        minimal_plan = {
            "summary": "Test",
            "weekly_plan": [],
            "disclaimers": [],
        }
        result = validate_plan(minimal_plan, set(), fitt_baseline)
        # Should warn about missing progression_rules, stop_rules, etc.
        assert any("Recommended field" in w for w in result.warnings)

    def test_unmatched_citation_ids_warned(self, valid_plan, fitt_baseline):
        curated_ids = {"different_id"}
        result = validate_plan(valid_plan, curated_ids, fitt_baseline)
        assert any("not found in curated" in w for w in result.warnings)

    def test_no_citations_warned(self, fitt_baseline):
        plan = {
            "summary": "Test",
            "weekly_plan": [
                {"day": "Day 1", "focus": "Aerobic", "main": [
                    {"name": "Walk", "reps_or_duration": "20 min"}
                ]}
            ],
            "disclaimers": ["Test disclaimer"],
        }
        curated_ids = {"some_id"}
        result = validate_plan(plan, curated_ids, fitt_baseline)
        assert any("not be grounded" in w for w in result.warnings)

    def test_intensity_exceeding_baseline_warned(self, valid_plan, fitt_baseline):
        valid_plan["weekly_plan"][0]["main"][0]["intensity"] = "RPE 8-9"
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("exceeds FITT baseline" in w for w in result.warnings)

    def test_intensity_within_baseline_no_warning(self, valid_plan, fitt_baseline):
        valid_plan["weekly_plan"][0]["main"][0]["intensity"] = "RPE 3-4"
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert not any("exceeds FITT baseline" in w for w in result.warnings)

    def test_missing_exercise_name_is_error(self, valid_plan, fitt_baseline):
        del valid_plan["weekly_plan"][0]["main"][0]["name"]
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("missing 'name'" in e for e in result.errors)

    def test_mandatory_disclaimer_missing_warned(self, valid_plan, fitt_baseline):
        valid_plan["disclaimers"] = ["Some other disclaimer"]
        result = validate_plan(valid_plan, set(), fitt_baseline)
        assert any("Mandatory exercise disclaimer" in w for w in result.warnings)


class TestValidationResult:
    """Tests for ValidationResult helper class."""

    def test_initially_valid(self):
        r = ValidationResult()
        assert r.is_valid is True
        assert len(r.warnings) == 0
        assert len(r.errors) == 0

    def test_error_makes_invalid(self):
        r = ValidationResult()
        r.add_error("test error")
        assert r.is_valid is False

    def test_warning_keeps_valid(self):
        r = ValidationResult()
        r.add_warning("test warning")
        assert r.is_valid is True
