"""Integration tests for the pipeline — tests module-level wiring without external services."""

from __future__ import annotations

import json

import pytest

from survivorship_ai.models import (
    RegistryRecord,
    Chunk,
    EmbeddedChunk,
    IngestMode,
    LicenseStatus,
    SurvivorshipStage,
    ProcessingStatus,
)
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
from survivorship_ai.planner.prompts import build_user_prompt, SYSTEM_PROMPT


class TestRecordLifecycle:
    """Test that a record can flow through status transitions."""

    def test_status_progression(self, minimal_record):
        """Record can progress through statuses via model_copy."""
        record = minimal_record
        assert record.processing_status == ProcessingStatus.PENDING

        record = record.model_copy(update={"processing_status": ProcessingStatus.DOWNLOADED})
        assert record.processing_status == ProcessingStatus.DOWNLOADED

        record = record.model_copy(
            update={
                "processing_status": ProcessingStatus.LICENSE_CHECKED,
                "license_status": LicenseStatus.VERIFIED_PERMISSIVE,
                "license": "CC BY 4.0",
                "ingest_mode": IngestMode.TRAIN,
            }
        )
        assert record.license_status == LicenseStatus.VERIFIED_PERMISSIVE
        assert record.ingest_mode == IngestMode.TRAIN

    def test_jsonl_serialization(self, sample_record):
        """Records can be serialized to JSONL format and back."""
        lines = []
        for i in range(3):
            r = sample_record.model_copy(update={"doc_id": f"doc-{i}"})
            lines.append(r.model_dump_json())

        # Parse back
        records = []
        for line in lines:
            records.append(RegistryRecord.model_validate_json(line))

        assert len(records) == 3
        assert records[0].doc_id == "doc-0"
        assert records[2].doc_id == "doc-2"


class TestChunkModel:
    """Test chunk creation and validation."""

    def test_chunk_id_format(self):
        """Chunk IDs follow doc_id:start_page-end_page:n format."""
        chunk = Chunk(
            chunk_id="test-doc:1-3:0",
            doc_id="test-doc",
            text="Some extracted text about exercise.",
            page_range="1-3",
            section_heading="Introduction",
        )
        parts = chunk.chunk_id.split(":")
        assert len(parts) == 3
        assert parts[0] == "test-doc"
        assert "-" in parts[1]


class TestPlannerPipeline:
    """Integration tests for the planner pipeline (safety → FITT → prompt)."""

    @pytest.fixture
    def standard_questionnaire(self):
        return Questionnaire(
            cancer_types=[CancerType.BREAST],
            treatments_received=[TreatmentType.SURGERY, TreatmentType.CHEMOTHERAPY],
            surgery_type=SurgeryType.MASTECTOMY,
            months_since_treatment_completion=8,
            fatigue=SymptomSeverity.MILD,
            pain=SymptomSeverity.NONE,
            neuropathy=SymptomSeverity.NONE,
            balance_issues=SymptomSeverity.NONE,
            current_activity_level=ActivityLevel.LIGHT,
            minutes_per_week_current=60,
            equipment_access=[Equipment.HOME_BASIC, Equipment.RESISTANCE_BANDS],
            preferred_activities=["walking", "swimming"],
            days_available=4,
            session_duration_preference=30,
            clinician_clearance=True,
        )

    @pytest.fixture
    def high_risk_questionnaire(self):
        return Questionnaire(
            cancer_types=[CancerType.PROSTATE],
            treatments_received=[TreatmentType.RADIATION, TreatmentType.HORMONE_THERAPY],
            surgery_type=SurgeryType.NONE,
            months_since_treatment_completion=2,
            fatigue=SymptomSeverity.SEVERE,
            pain=SymptomSeverity.MODERATE,
            neuropathy=SymptomSeverity.SEVERE,
            balance_issues=SymptomSeverity.SEVERE,
            lymphedema_status="moderate",
            bone_metastases="yes",
            bone_metastases_locations=["spine", "pelvis"],
            current_activity_level=ActivityLevel.SEDENTARY,
            minutes_per_week_current=0,
            equipment_access=[Equipment.NONE],
            preferred_activities=[],
            days_available=3,
            session_duration_preference=15,
            clinician_clearance=False,
        )

    def test_standard_pipeline(self, standard_questionnaire):
        """Standard case: safety passes, FITT generates, prompt builds."""
        safety = run_safety_gate(standard_questionnaire)
        assert safety.can_auto_plan is True

        fitt = generate_fitt_baseline(standard_questionnaire, safety)
        assert fitt.aerobic_freq_days >= 2

        # Build prompt with empty knowledge objects (no distilled data in tests)
        prompt = build_user_prompt(standard_questionnaire, safety, fitt, knowledge_objects=[])
        assert "QUESTIONNAIRE" in prompt
        assert "SAFETY ASSESSMENT" in prompt
        assert "FITT BASELINE" in prompt
        assert "CURATED EXERCISE KNOWLEDGE" in prompt

    def test_high_risk_pipeline(self, high_risk_questionnaire):
        """High-risk case: safety blocks auto-plan, FITT is minimal."""
        safety = run_safety_gate(high_risk_questionnaire)
        assert safety.can_auto_plan is False
        assert len(safety.referral_triggers) > 0
        assert len(safety.safety_flags) > 3  # multiple flags

        fitt = generate_fitt_baseline(high_risk_questionnaire, safety)
        # Should be very conservative
        assert fitt.aerobic_duration_min <= 15

        prompt = build_user_prompt(high_risk_questionnaire, safety, fitt, knowledge_objects=[])
        assert "Can auto-plan: False" in prompt
        assert "bone" in prompt.lower()

    def test_system_prompt_has_required_elements(self):
        """System prompt contains all required constraints."""
        assert "Safety first" in SYSTEM_PROMPT
        assert "Knowledge constraints" in SYSTEM_PROMPT
        assert "exercise_id" in SYSTEM_PROMPT.lower()
        assert "JSON" in SYSTEM_PROMPT
        assert "150-300 min/week" in SYSTEM_PROMPT or "150" in SYSTEM_PROMPT
        assert "RPE" in SYSTEM_PROMPT

    def test_prompt_includes_questionnaire_data(self, standard_questionnaire):
        """User prompt includes questionnaire fields."""
        safety = run_safety_gate(standard_questionnaire)
        fitt = generate_fitt_baseline(standard_questionnaire, safety)
        prompt = build_user_prompt(standard_questionnaire, safety, fitt, knowledge_objects=[])

        # Check questionnaire data is present
        assert "breast" in prompt.lower()
        assert "mastectomy" in prompt.lower()
        assert "walking" in prompt.lower()

    def test_prompt_includes_knowledge_objects(self, standard_questionnaire):
        """User prompt includes curated knowledge objects when provided."""
        knowledge = [
            {
                "exercise_id": "crc_aerobic_activity_guideline",
                "name": "Aerobic Activity for CRC Survivorship",
                "movement_pattern": "locomotion",
                "primary_goal": "cardiovascular",
                "good_for_cancer_types": ["colorectal"],
                "treatment_specific_considerations": {},
                "common_side_effect_modifications": {},
                "progression_framework": {"entry_level": "Walking 20 min"},
                "red_flag_symptoms_to_stop": ["chest pain"],
                "contraindication_flags": [],
            },
        ]
        safety = run_safety_gate(standard_questionnaire)
        fitt = generate_fitt_baseline(standard_questionnaire, safety)
        prompt = build_user_prompt(standard_questionnaire, safety, fitt, knowledge_objects=knowledge)

        assert "crc_aerobic_activity_guideline" in prompt
        assert "locomotion" in prompt
        assert "CURATED EXERCISE KNOWLEDGE" in prompt
