"""Tests for core registry schema and Pydantic models."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from survivorship_ai.models import (
    RegistryRecord,
    Chunk,
    EmbeddedChunk,
    RetrievedSnippet,
    IngestMode,
    SurvivorshipStage,
    LicenseStatus,
    ProcessingStatus,
)


class TestRegistryRecord:
    """Tests for the RegistryRecord model."""

    def test_required_fields(self):
        """RegistryRecord requires doc_id, title, date, url, download_url, source_repo_id."""
        with pytest.raises(ValidationError):
            RegistryRecord()  # type: ignore[call-arg]

    def test_minimal_creation(self, minimal_record):
        """Minimal record has expected defaults."""
        assert minimal_record.doc_id == "test-minimal-001"
        assert minimal_record.license == "UNKNOWN_PENDING_VALIDATION"
        assert minimal_record.license_status == LicenseStatus.UNKNOWN
        assert minimal_record.ingest_mode == IngestMode.RAG_ONLY
        assert minimal_record.survivorship_stage == SurvivorshipStage.UNKNOWN
        assert minimal_record.pages == -1
        assert minimal_record.third_party_assets_flag is True
        assert minimal_record.processing_status == ProcessingStatus.PENDING

    def test_full_creation(self, sample_record):
        """Full record stores all fields."""
        assert sample_record.doc_id == "test-doc-001"
        assert sample_record.license_status == LicenseStatus.VERIFIED_PERMISSIVE
        assert sample_record.ingest_mode == IngestMode.TRAIN
        assert len(sample_record.authors) == 2

    def test_json_round_trip(self, sample_record):
        """RegistryRecord can serialize to JSON and back."""
        json_str = sample_record.model_dump_json()
        parsed = json.loads(json_str)
        restored = RegistryRecord.model_validate(parsed)
        assert restored.doc_id == sample_record.doc_id
        assert restored.license == sample_record.license
        assert restored.ingest_mode == sample_record.ingest_mode

    def test_model_copy_update(self, minimal_record):
        """model_copy with update creates a new record with changed fields."""
        updated = minimal_record.model_copy(
            update={"license": "CC BY 4.0", "license_status": LicenseStatus.VERIFIED_PERMISSIVE}
        )
        assert updated.license == "CC BY 4.0"
        assert updated.license_status == LicenseStatus.VERIFIED_PERMISSIVE
        # Original unchanged
        assert minimal_record.license == "UNKNOWN_PENDING_VALIDATION"

    def test_survivorship_score_bounds(self):
        """survivorship_score must be between 0 and 1."""
        with pytest.raises(ValidationError):
            RegistryRecord(
                doc_id="test", title="T", date="2024-01-01",
                url="http://x", download_url="http://x", source_repo_id="t",
                survivorship_score=1.5,
            )
        with pytest.raises(ValidationError):
            RegistryRecord(
                doc_id="test", title="T", date="2024-01-01",
                url="http://x", download_url="http://x", source_repo_id="t",
                survivorship_score=-0.1,
            )


class TestChunk:
    """Tests for Chunk model."""

    def test_chunk_creation(self):
        chunk = Chunk(
            chunk_id="doc1:1-3:0",
            doc_id="doc1",
            text="Some text about exercise after cancer treatment.",
            page_range="1-3",
            section_heading="Introduction",
        )
        assert chunk.chunk_id == "doc1:1-3:0"
        assert chunk.token_count_approx == 0  # default

    def test_chunk_json_round_trip(self):
        chunk = Chunk(chunk_id="doc1:1-1:0", doc_id="doc1", text="Test")
        json_str = chunk.model_dump_json()
        restored = Chunk.model_validate_json(json_str)
        assert restored.chunk_id == chunk.chunk_id


class TestEmbeddedChunk:
    """Tests for EmbeddedChunk model."""

    def test_embedded_chunk_creation(self):
        ec = EmbeddedChunk(
            chunk_id="doc1:1-1:0",
            doc_id="doc1",
            text="Test",
            embedding=[0.1, 0.2, 0.3],
        )
        assert len(ec.embedding) == 3


class TestRetrievedSnippet:
    """Tests for RetrievedSnippet model."""

    def test_retrieved_snippet(self):
        snippet = RetrievedSnippet(
            snippet_id="doc1:5-7:2",
            text="Exercise is beneficial for cancer survivors.",
            doc_title="Cancer Exercise Guide",
            page_range="5-7",
            license="CC BY 4.0",
            ingest_mode="train",
            score=0.89,
        )
        assert snippet.score == 0.89
        assert snippet.ingest_mode == "train"


class TestEnums:
    """Tests for all enums."""

    def test_ingest_mode_values(self):
        assert IngestMode.TRAIN.value == "train"
        assert IngestMode.RAG_ONLY.value == "RAG-only"
        assert IngestMode.EXCLUDED.value == "excluded"

    def test_survivorship_stage_values(self):
        assert SurvivorshipStage.SURVIVORSHIP_ONLY.value == "survivorship_only"
        assert SurvivorshipStage.MIXED.value == "mixed"
        assert SurvivorshipStage.NOT_SURVIVORSHIP.value == "not_survivorship"

    def test_license_status_values(self):
        assert LicenseStatus.VERIFIED_PERMISSIVE.value == "verified_permissive"
        assert LicenseStatus.RESTRICTIVE.value == "restrictive"

    def test_processing_status_pipeline_order(self):
        """Processing statuses cover the full pipeline."""
        expected = [
            "pending", "downloaded", "license_checked", "extracted",
            "classified", "chunked", "embedded", "indexed", "failed",
        ]
        actual = [s.value for s in ProcessingStatus]
        assert actual == expected
