"""Tests for third-party content detection."""

from __future__ import annotations

import pytest

from survivorship_ai.ingest.third_party_scan import _check_publisher_carveout
from survivorship_ai.models import RegistryRecord, IngestMode


class TestPublisherCarveout:
    """Tests for _check_publisher_carveout."""

    def test_carveout_found(self):
        html = """
        <html><body>
        <p>This article is published under CC BY 4.0. However, images or other
        third party material in this article are included in the article's
        Creative Commons licence, unless indicated otherwise in a credit line
        to the material.</p>
        </body></html>
        """
        assert _check_publisher_carveout(html) is True

    def test_no_carveout(self):
        html = """
        <html><body>
        <p>This article is published under CC BY 4.0. All content is freely available.</p>
        </body></html>
        """
        assert _check_publisher_carveout(html) is False

    def test_empty_html(self):
        assert _check_publisher_carveout("") is False

    def test_third_party_material_phrase(self):
        html = "<p>third party material not included in the licence</p>"
        assert _check_publisher_carveout(html) is True


class TestScanThirdParty:
    """Tests for scan_third_party integration (without actual PDFs)."""

    def test_no_pdf_path(self, minimal_record):
        """Record without raw_pdf_path gets minimal risk assessment."""
        from survivorship_ai.ingest.third_party_scan import scan_third_party

        # Ensure no PDF path
        record = minimal_record.model_copy(update={"raw_pdf_path": None})
        result = scan_third_party(record)
        # With no PDF and no evidence, third_party flag depends on base risk
        assert isinstance(result.third_party_assets_flag, bool)
        assert 0.0 <= result.third_party_confidence <= 1.0

    def test_ingest_mode_preserved_when_not_train(self, minimal_record):
        """If ingest_mode is RAG_ONLY, third-party scan doesn't change it."""
        from survivorship_ai.ingest.third_party_scan import scan_third_party

        record = minimal_record.model_copy(
            update={"ingest_mode": IngestMode.RAG_ONLY, "raw_pdf_path": None}
        )
        result = scan_third_party(record)
        assert result.ingest_mode == IngestMode.RAG_ONLY
