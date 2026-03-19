"""Shared test fixtures."""

from __future__ import annotations

import pytest

from survivorship_ai.models import RegistryRecord, IngestMode, LicenseStatus, ProcessingStatus


@pytest.fixture
def sample_record() -> RegistryRecord:
    """A basic registry record for testing."""
    return RegistryRecord(
        doc_id="test-doc-001",
        title="Exercise After Cancer Treatment: A Comprehensive Guide",
        authors=["Smith, J.", "Doe, A."],
        org="Open University Press",
        date="2024-06-15",
        url="https://example.com/books/test-doc-001",
        download_url="https://example.com/books/test-doc-001/download.pdf",
        license="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        license_status=LicenseStatus.VERIFIED_PERMISSIVE,
        pages=200,
        file_size_bytes=5_000_000,
        cancer_types=["general"],
        ingest_mode=IngestMode.TRAIN,
        checksum="abc123def456",
        source_repo_id="doab",
        processing_status=ProcessingStatus.LICENSE_CHECKED,
    )


@pytest.fixture
def minimal_record() -> RegistryRecord:
    """A minimal registry record with defaults."""
    return RegistryRecord(
        doc_id="test-minimal-001",
        title="Minimal Test Document",
        date="2024-01-01",
        url="https://example.com/minimal",
        download_url="https://example.com/minimal.pdf",
        source_repo_id="test",
    )
