"""Tests for license verification logic."""

from __future__ import annotations

import pytest

from survivorship_ai.ingest.license_check import (
    _normalize_license,
    _is_permissive,
    CC_LICENSE_PATTERN,
    CC0_PATTERN,
    PUBLIC_DOMAIN_PATTERN,
)
from survivorship_ai.models import (
    RegistryRecord,
    LicenseStatus,
    IngestMode,
)


class TestNormalizeLicense:
    """Tests for _normalize_license."""

    def test_cc_by_url(self):
        canonical, url = _normalize_license("https://creativecommons.org/licenses/by/4.0/")
        assert canonical == "CC BY 4.0"
        assert "creativecommons.org" in url

    def test_cc_by_sa_url(self):
        canonical, url = _normalize_license("https://creativecommons.org/licenses/by-sa/4.0/")
        assert canonical == "CC BY-SA 4.0"

    def test_cc0_url(self):
        canonical, url = _normalize_license("https://creativecommons.org/publicdomain/zero/1.0")
        assert canonical == "CC0 1.0"

    def test_public_domain_url(self):
        canonical, url = _normalize_license("https://creativecommons.org/publicdomain/mark/1.0")
        assert canonical == "PUBLIC_DOMAIN"

    def test_cc_by_text_string(self):
        canonical, url = _normalize_license("CC BY")
        assert "CC BY" in canonical

    def test_restrictive_license(self):
        canonical, url = _normalize_license("cc by-nc something")
        assert "RESTRICTIVE" in canonical

    def test_unknown_string(self):
        canonical, url = _normalize_license("some random license text")
        assert canonical == "some random license text"
        assert url == ""

    def test_embedded_url_in_text(self):
        text = "Licensed under https://creativecommons.org/licenses/by/4.0/ terms"
        canonical, url = _normalize_license(text)
        assert canonical == "CC BY 4.0"


class TestRegexPatterns:
    """Tests for CC license regex patterns."""

    def test_cc_license_pattern_matches(self):
        assert CC_LICENSE_PATTERN.search("https://creativecommons.org/licenses/by/4.0/")
        assert CC_LICENSE_PATTERN.search("http://creativecommons.org/licenses/by-sa/3.0")
        assert CC_LICENSE_PATTERN.search("https://creativecommons.org/licenses/by-nc-nd/4.0/")

    def test_cc_license_pattern_no_match(self):
        assert not CC_LICENSE_PATTERN.search("https://example.com/license")
        assert not CC_LICENSE_PATTERN.search("creativecommons.org without protocol")

    def test_cc0_pattern(self):
        assert CC0_PATTERN.search("https://creativecommons.org/publicdomain/zero/1.0")
        assert not CC0_PATTERN.search("https://creativecommons.org/licenses/by/4.0/")

    def test_public_domain_pattern(self):
        assert PUBLIC_DOMAIN_PATTERN.search("https://creativecommons.org/publicdomain/mark/1.0")


class TestIsPermissive:
    """Tests for _is_permissive."""

    def test_cc_by_is_permissive(self):
        assert _is_permissive("CC BY 4.0")

    def test_cc0_is_permissive(self):
        assert _is_permissive("CC0 1.0")

    def test_cc_by_sa_not_in_allowlist(self):
        """CC BY-SA is not in the default license allowlist."""
        assert not _is_permissive("CC BY-SA 4.0")

    def test_restrictive_not_permissive(self):
        assert not _is_permissive("RESTRICTIVE (cc by-nc)")

    def test_unknown_not_permissive(self):
        assert not _is_permissive("some unknown license")
