"""DOAB (Directory of Open Access Books) discovery connector."""

from __future__ import annotations

import logging
from typing import Iterator

import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.config import load_sources_config
from survivorship_ai.models import RegistryRecord

logger = logging.getLogger(__name__)

DOAB_REST_SEARCH = "https://directory.doabooks.org/rest/search"


@retry(wait=wait_random_exponential(min=1, max=30), stop=stop_after_attempt(5))
def _search_doab(query: str, offset: int = 0, limit: int = 20) -> dict:
    """Execute a DOAB REST search query."""
    resp = httpx.get(
        DOAB_REST_SEARCH,
        params={
            "query": query,
            "offset": offset,
            "limit": limit,
            "expand": "metadata,bitstreams",
        },
        timeout=30,
        headers={"Accept": "application/json"},
    )
    resp.raise_for_status()
    return resp.json()


def _extract_metadata(item: dict) -> dict:
    """Extract metadata fields from a DOAB REST item."""
    metadata = {}
    for entry in (item.get("metadata") or []):
        key = entry.get("key", "")
        value = entry.get("value", "")
        if key == "dc.title":
            metadata.setdefault("title", value)
        elif key == "dc.contributor.author":
            metadata.setdefault("authors", [])
            metadata["authors"].append(value)
        elif key == "dc.publisher":
            metadata.setdefault("org", value)
        elif key == "dc.date.issued":
            metadata.setdefault("date", value)
        elif key == "dc.rights.uri":
            metadata.setdefault("license_url", value)
        elif key == "dc.rights":
            metadata.setdefault("license", value)
        elif key == "dc.identifier.uri":
            metadata.setdefault("url", value)
        elif key == "dc.subject":
            metadata.setdefault("subjects", [])
            metadata["subjects"].append(value)
    return metadata


def _find_pdf_bitstream(item: dict) -> str | None:
    """Find the PDF download URL from bitstreams."""
    for bitstream in (item.get("bitstreams") or []):
        name = bitstream.get("name", "").lower()
        mime = bitstream.get("mimeType", "").lower()
        if mime == "application/pdf" or name.endswith(".pdf"):
            link = bitstream.get("retrieveLink", "")
            if link:
                return f"https://directory.doabooks.org{link}"
    return None


def discover_doab(query: str | None = None) -> Iterator[RegistryRecord]:
    """Discover candidate books from DOAB.

    If no query provided, uses all queries from sources.yaml.
    """
    config = load_sources_config()
    queries = [query] if query else config["sources"]["doab"]["queries"]

    for q in queries:
        logger.info("DOAB query: %s", q)
        offset = 0
        while True:
            try:
                data = _search_doab(q, offset=offset)
            except Exception as e:
                logger.error("DOAB search failed for query=%s offset=%d: %s", q, offset, e)
                break

            items = data if isinstance(data, list) else data.get("items", data.get("results", []))
            if not items:
                break

            for item in items:
                meta = _extract_metadata(item)
                pdf_url = _find_pdf_bitstream(item)

                if not meta.get("title") or not pdf_url:
                    continue

                doc_id = f"doab_{item.get('id', '')}"
                yield RegistryRecord(
                    doc_id=doc_id,
                    title=meta.get("title", ""),
                    authors=meta.get("authors", []),
                    org=meta.get("org", "DOAB"),
                    date=meta.get("date", ""),
                    url=meta.get("url", ""),
                    download_url=pdf_url,
                    license=meta.get("license", "UNKNOWN_PENDING_VALIDATION"),
                    license_url=meta.get("license_url", "UNKNOWN_PENDING_VALIDATION"),
                    source_repo_id="doab",
                )

            offset += len(items)
            if len(items) < 20:
                break
