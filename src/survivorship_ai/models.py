"""Core Pydantic models for the registry, chunks, and pipeline artifacts."""

from __future__ import annotations

import enum
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class IngestMode(str, enum.Enum):
    TRAIN = "train"
    RAG_ONLY = "RAG-only"
    EXCLUDED = "excluded"


class SurvivorshipStage(str, enum.Enum):
    SURVIVORSHIP_ONLY = "survivorship_only"
    MIXED = "mixed"
    NOT_SURVIVORSHIP = "not_survivorship"
    UNKNOWN = "unknown"


class LicenseStatus(str, enum.Enum):
    VERIFIED_PERMISSIVE = "verified_permissive"
    AMBIGUOUS = "ambiguous"
    RESTRICTIVE = "restrictive"
    UNKNOWN = "unknown"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    DOWNLOADED = "downloaded"
    LICENSE_CHECKED = "license_checked"
    EXTRACTED = "extracted"
    CLASSIFIED = "classified"
    CHUNKED = "chunked"
    EMBEDDED = "embedded"
    INDEXED = "indexed"
    FAILED = "failed"


class RegistryRecord(BaseModel):
    """Document registry record — the manifest for every discovered document."""

    doc_id: str = Field(..., description="Stable ID (e.g. sha256 prefix or slug)")
    title: str
    authors: list[str] = Field(default_factory=list)
    org: str = Field(default="", description="Publisher or institution")
    date: str = Field(..., description="ISO-8601 publication or last-update date")
    url: str = Field(..., description="Canonical landing page URL")
    download_url: str = Field(..., description="Direct PDF download URL")
    license: str = Field(default="UNKNOWN_PENDING_VALIDATION")
    license_url: str = Field(default="UNKNOWN_PENDING_VALIDATION")
    license_status: LicenseStatus = Field(default=LicenseStatus.UNKNOWN)
    license_snapshot_date: str = Field(default="")
    pages: int = Field(default=-1)
    file_size_bytes: int = Field(default=-1)
    cancer_types: list[str] = Field(default_factory=lambda: ["general"])
    survivorship_stage: SurvivorshipStage = Field(default=SurvivorshipStage.UNKNOWN)
    survivorship_score: float = Field(default=0.0, ge=0.0, le=1.0)
    modalities: list[str] = Field(default_factory=list)
    third_party_assets_flag: bool = Field(default=True)
    third_party_confidence: float = Field(default=0.0)
    ingest_mode: IngestMode = Field(default=IngestMode.RAG_ONLY)
    checksum: str = Field(default="UNKNOWN_PENDING_DOWNLOAD")
    source_repo_id: str = Field(..., description="doab, oapen, pmc, zenodo, etc.")
    license_evidence_paths: list[str] = Field(default_factory=list)
    processing_status: ProcessingStatus = Field(default=ProcessingStatus.PENDING)
    error_message: str | None = None
    doc_type: str = Field(default="book", description="book, thesis, article, etc.")
    raw_pdf_path: str | None = None
    ocr_pdf_path: str | None = None


class Chunk(BaseModel):
    """A text chunk extracted from a document, ready for embedding."""

    chunk_id: str = Field(..., description="Format: doc_id:start_page-end_page:n")
    doc_id: str
    text: str
    page_range: str = Field(default="", description="e.g. '1-3'")
    section_heading: str | None = None
    token_count_approx: int = Field(default=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EmbeddedChunk(BaseModel):
    """A chunk with its embedding vector."""

    chunk_id: str
    doc_id: str
    text: str
    embedding: list[float]
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedSnippet(BaseModel):
    """A chunk returned by vector search, with similarity score."""

    snippet_id: str
    text: str
    doc_title: str
    page_range: str
    license: str
    ingest_mode: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)
