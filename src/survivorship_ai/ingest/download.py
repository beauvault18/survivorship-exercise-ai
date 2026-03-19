"""PDF download with checksum and page count."""

from __future__ import annotations

import hashlib
import logging
import re
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
from pypdf import PdfReader

from survivorship_ai.config import DATA_DIR
from survivorship_ai.models import RegistryRecord, ProcessingStatus

logger = logging.getLogger(__name__)

# Browser-like headers so open-access publishers don't reject us as a bot.
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/pdf,*/*;q=0.9",
    "Accept-Language": "en-US,en;q=0.9",
}

# Minimum plausible size for a real PDF (in bytes).  Anything smaller is
# almost certainly an HTML error/redirect page that slipped through.
_MIN_PDF_BYTES = 5_000


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_valid_pdf(path: Path) -> bool:
    """Check the file starts with the %PDF magic bytes and meets min size."""
    if not path.exists():
        return False
    if path.stat().st_size < _MIN_PDF_BYTES:
        return False
    with path.open("rb") as f:
        magic = f.read(5)
    return magic == b"%PDF-"


def _pmc_id_from_url(url: str) -> str | None:
    """Extract PMC ID (e.g. 'PMC11300927') from a PMC URL."""
    m = re.search(r"(PMC\d+)", url)
    return m.group(1) if m else None


def _is_pmc_url(url: str) -> bool:
    """Check if a URL points to PMC."""
    return "ncbi.nlm.nih.gov/pmc/" in url or "pmc.ncbi.nlm.nih.gov/" in url


def _download_pmc_pdf(url: str, out_path: Path, timeout_s: int = 180) -> None:
    """Download a PDF from PMC via the OA FTP tar.gz package.

    PMC now serves a JS proof-of-work challenge on direct PDF URLs, so the
    official OA API + tar.gz package is the only reliable programmatic path.
    """
    pmc_id = _pmc_id_from_url(url)
    if not pmc_id:
        raise ValueError(f"Cannot extract PMC ID from URL: {url}")

    # Step 1: query the OA API for the tar.gz link
    api_url = f"https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id={pmc_id}"
    logger.info("Querying PMC OA API for %s", pmc_id)
    resp = requests.get(api_url, timeout=30, headers=_HEADERS)
    resp.raise_for_status()

    root = ET.fromstring(resp.text)
    tgz_href = None
    for link in root.iter("link"):
        if link.get("format") == "tgz":
            tgz_href = link.get("href", "")
            break

    if not tgz_href:
        raise ValueError(f"No OA tar.gz package found for {pmc_id}")

    # Convert ftp:// to https://
    tgz_url = tgz_href.replace(
        "ftp://ftp.ncbi.nlm.nih.gov", "https://ftp.ncbi.nlm.nih.gov"
    )
    logger.info("Downloading OA package: %s", tgz_url)

    # Step 2: download the tar.gz to a temp file
    with tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        with requests.get(
            tgz_url, stream=True, timeout=timeout_s, headers=_HEADERS
        ) as r:
            r.raise_for_status()
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    tmp.write(chunk)

    # Step 3: extract the main PDF (skip supplements like *-s001.pdf)
    try:
        with tarfile.open(tmp_path, "r:gz") as tar:
            pdf_members = [
                m
                for m in tar.getmembers()
                if m.name.endswith(".pdf")
                and not re.search(r"-s0?\d+\.pdf$", m.name)
            ]
            if not pdf_members:
                raise ValueError(
                    f"No main PDF found in OA package for {pmc_id}. "
                    f"Article may only have NXML — manual download required."
                )
            # Take the largest PDF (most likely the main article)
            pdf_member = max(pdf_members, key=lambda m: m.size)
            logger.info("Extracting %s from tar.gz", pdf_member.name)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(pdf_member) as src, out_path.open("wb") as dst:  # type: ignore[union-attr]
                dst.write(src.read())
    finally:
        tmp_path.unlink(missing_ok=True)

    if not _is_valid_pdf(out_path):
        size = out_path.stat().st_size if out_path.exists() else 0
        out_path.unlink(missing_ok=True)
        raise ValueError(
            f"Extracted file from {pmc_id} is not a valid PDF ({size} bytes)."
        )


def download_pdf(url: str, out_path: Path, timeout_s: int = 120) -> None:
    """Download a PDF file with streaming."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(
        url, stream=True, timeout=timeout_s, allow_redirects=True, headers=_HEADERS
    ) as r:
        r.raise_for_status()
        content_type = r.headers.get("content-type", "").lower()
        if "pdf" not in content_type and "octet-stream" not in content_type:
            logger.warning("Unexpected content-type %s for %s", content_type, url)
        with out_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)

    # Validate the downloaded file is actually a PDF
    if not _is_valid_pdf(out_path):
        size = out_path.stat().st_size if out_path.exists() else 0
        out_path.unlink(missing_ok=True)
        raise ValueError(
            f"Downloaded file is not a valid PDF ({size} bytes). "
            f"Server likely returned an HTML error page."
        )


def pdf_page_count(path: Path) -> int:
    """Get page count from a PDF file using pypdf."""
    try:
        reader = PdfReader(str(path))
        return len(reader.pages)
    except Exception as e:
        logger.error("Failed to read page count from %s: %s", path, e)
        return -1


def download_and_register(record: RegistryRecord) -> RegistryRecord:
    """Download a PDF and update the registry record with checksum, page count, file size.

    Returns an updated copy of the record.
    """
    pdf_dir = DATA_DIR / "raw_pdfs"
    pdf_path = pdf_dir / f"{record.doc_id}.pdf"

    if pdf_path.exists() and _is_valid_pdf(pdf_path):
        logger.info("Valid PDF already exists: %s", pdf_path)
    else:
        if pdf_path.exists():
            logger.warning(
                "Removing invalid/incomplete PDF: %s (%d bytes)",
                pdf_path, pdf_path.stat().st_size,
            )
            pdf_path.unlink()
        logger.info("Downloading %s -> %s", record.download_url, pdf_path)
        try:
            if _is_pmc_url(record.download_url):
                _download_pmc_pdf(record.download_url, pdf_path)
            else:
                download_pdf(record.download_url, pdf_path)
        except Exception as e:
            logger.error("Download failed for %s: %s", record.doc_id, e)
            return record.model_copy(
                update={
                    "processing_status": ProcessingStatus.FAILED,
                    "error_message": f"Download failed: {e}",
                }
            )

    # Compute checksum
    checksum = sha256_file(pdf_path)
    file_size = pdf_path.stat().st_size
    pages = pdf_page_count(pdf_path)

    return record.model_copy(
        update={
            "checksum": checksum,
            "pages": pages,
            "file_size_bytes": file_size,
            "raw_pdf_path": str(pdf_path),
            "processing_status": ProcessingStatus.DOWNLOADED,
        }
    )
