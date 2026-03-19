"""License verification: landing page parsing, PDF text scan, and evidence bundling."""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from survivorship_ai.config import DATA_DIR, load_sources_config
from survivorship_ai.models import RegistryRecord, LicenseStatus, IngestMode, ProcessingStatus

logger = logging.getLogger(__name__)

# Regex patterns for Creative Commons license URLs
CC_LICENSE_PATTERN = re.compile(
    r"https?://creativecommons\.org/(?:licenses|publicdomain)/([a-z0-9\-]+)/(\d\.\d)",
    re.IGNORECASE,
)

CC0_PATTERN = re.compile(
    r"https?://creativecommons\.org/publicdomain/zero/1\.0",
    re.IGNORECASE,
)

PUBLIC_DOMAIN_PATTERN = re.compile(
    r"https?://creativecommons\.org/publicdomain/mark/1\.0",
    re.IGNORECASE,
)


def _normalize_license(raw: str) -> tuple[str, str]:
    """Normalize a license string to canonical form and URL.

    Returns (canonical_name, license_url).
    """
    raw_lower = raw.lower().strip()

    # Check for CC0
    m = CC0_PATTERN.search(raw)
    if m:
        return "CC0 1.0", m.group(0)

    # Check for Public Domain
    m = PUBLIC_DOMAIN_PATTERN.search(raw)
    if m:
        return "PUBLIC_DOMAIN", m.group(0)

    # Check for CC licenses
    m = CC_LICENSE_PATTERN.search(raw)
    if m:
        license_type = m.group(1).upper()
        version = m.group(2)
        canonical = f"CC {license_type} {version}"
        return canonical, m.group(0)

    # Check text strings
    if "cc by" in raw_lower and "nc" not in raw_lower and "nd" not in raw_lower:
        return "CC BY (version unknown)", ""
    if "cc0" in raw_lower or "public domain" in raw_lower:
        return "CC0 1.0", ""
    if "cc by-nc" in raw_lower or "cc by-nd" in raw_lower:
        return f"RESTRICTIVE ({raw[:60]})", ""

    return raw.strip(), ""


def _is_permissive(canonical: str) -> bool:
    """Check if a canonical license name is in the training allowlist."""
    config = load_sources_config()
    allowlist = config.get("license_allowlist", [])
    canonical_upper = canonical.upper()
    return any(allowed.upper() in canonical_upper for allowed in allowlist)


def check_landing_page(url: str) -> tuple[str, str]:
    """Fetch a landing page and extract license information.

    Returns (license_url_found, raw_html) for evidence bundling.
    """
    try:
        resp = httpx.get(url, timeout=30, follow_redirects=True)
        resp.raise_for_status()
    except Exception as e:
        logger.warning("Failed to fetch landing page %s: %s", url, e)
        return "", ""

    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # Method 1: rel="license" link (CC recommended machine-readable)
    license_link = soup.find("a", rel="license")
    if license_link and license_link.get("href"):
        return license_link["href"], html

    # Method 2: search all links for CC URLs
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        if CC_LICENSE_PATTERN.search(href) or CC0_PATTERN.search(href):
            return href, html

    # Method 3: search visible text
    text = soup.get_text(" ", strip=True)
    for pattern in [CC_LICENSE_PATTERN, CC0_PATTERN, PUBLIC_DOMAIN_PATTERN]:
        m = pattern.search(text)
        if m:
            return m.group(0), html

    # Method 4: meta tags
    for meta in soup.find_all("meta"):
        content = meta.get("content", "")
        for pattern in [CC_LICENSE_PATTERN, CC0_PATTERN]:
            m = pattern.search(content)
            if m:
                return m.group(0), html

    return "", html


def check_pdf_text_for_license(pdf_path: str, max_pages: int = 5) -> str:
    """Scan the first few pages of a PDF for license URLs."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        pages_to_check = min(len(reader.pages), max_pages)
        for i in range(pages_to_check):
            text = reader.pages[i].extract_text() or ""
            for pattern in [CC_LICENSE_PATTERN, CC0_PATTERN, PUBLIC_DOMAIN_PATTERN]:
                m = pattern.search(text)
                if m:
                    return m.group(0)
    except Exception as e:
        logger.warning("PDF license scan failed for %s: %s", pdf_path, e)

    return ""


def _save_evidence(doc_id: str, html: str, license_url: str) -> list[str]:
    """Save license evidence artifacts."""
    evidence_dir = DATA_DIR / "evidence" / doc_id
    evidence_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    if html:
        html_path = evidence_dir / "landing_page.html"
        html_path.write_text(html, encoding="utf-8")
        paths.append(str(html_path))

    if license_url:
        url_path = evidence_dir / "license_url.txt"
        url_path.write_text(license_url, encoding="utf-8")
        paths.append(str(url_path))

    return paths


def verify_license(record: RegistryRecord) -> RegistryRecord:
    """Run full license verification on a record.

    Checks landing page, PDF text, and normalizes the license.
    Returns an updated record with license_status and evidence paths.
    """
    license_sources: list[str] = []

    # 1. Check existing license field from metadata
    if record.license and record.license != "UNKNOWN_PENDING_VALIDATION":
        canonical, url = _normalize_license(record.license)
        if url:
            license_sources.append(url)
        elif canonical != record.license.strip():
            # Normalized successfully but no URL (e.g. "US Government Public Domain" → "CC0 1.0")
            license_sources.append(canonical)

    # 1b. Check license_url field (e.g. "https://creativecommons.org/licenses/by/4.0/")
    if record.license_url:
        license_sources.append(record.license_url)

    # 2. Check landing page
    landing_license_url, landing_html = "", ""
    if record.url:
        landing_license_url, landing_html = check_landing_page(record.url)
        if landing_license_url:
            license_sources.append(landing_license_url)

    # 3. Check PDF text
    pdf_license_url = ""
    if record.raw_pdf_path:
        pdf_license_url = check_pdf_text_for_license(record.raw_pdf_path)
        if pdf_license_url:
            license_sources.append(pdf_license_url)

    # Determine best license
    best_license = "UNKNOWN_PENDING_VALIDATION"
    best_url = ""
    for src in license_sources:
        canonical, url = _normalize_license(src)
        if _is_permissive(canonical):
            best_license = canonical
            best_url = url or src
            break
        if canonical != src:  # successfully normalized to a non-permissive but known form
            best_license = canonical
            best_url = url or src
            break

    # Determine status
    if best_license == "UNKNOWN_PENDING_VALIDATION":
        license_status = LicenseStatus.UNKNOWN
    elif _is_permissive(best_license):
        license_status = LicenseStatus.VERIFIED_PERMISSIVE
    elif "RESTRICTIVE" in best_license.upper():
        license_status = LicenseStatus.RESTRICTIVE
    else:
        license_status = LicenseStatus.AMBIGUOUS

    # Save evidence
    evidence_paths = _save_evidence(record.doc_id, landing_html, best_url)

    # Determine ingest mode
    ingest_mode = record.ingest_mode
    if license_status == LicenseStatus.VERIFIED_PERMISSIVE:
        ingest_mode = IngestMode.TRAIN
    elif license_status == LicenseStatus.RESTRICTIVE:
        ingest_mode = IngestMode.EXCLUDED
    else:
        ingest_mode = IngestMode.RAG_ONLY

    return record.model_copy(
        update={
            "license": best_license,
            "license_url": best_url,
            "license_status": license_status,
            "license_snapshot_date": date.today().isoformat(),
            "license_evidence_paths": evidence_paths,
            "ingest_mode": ingest_mode,
            "processing_status": ProcessingStatus.LICENSE_CHECKED,
        }
    )
