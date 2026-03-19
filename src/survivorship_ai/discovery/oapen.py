"""OAPEN Library discovery connector."""

from __future__ import annotations

import logging
from typing import Iterator

import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.config import load_sources_config
from survivorship_ai.models import RegistryRecord

logger = logging.getLogger(__name__)

OAPEN_REST_SEARCH = "https://library.oapen.org/rest/search"


@retry(wait=wait_random_exponential(min=1, max=30), stop=stop_after_attempt(5))
def _search_oapen(query: str, offset: int = 0, limit: int = 20) -> list[dict]:
    """Execute an OAPEN REST search with expanded metadata and bitstreams."""
    resp = httpx.get(
        OAPEN_REST_SEARCH,
        params={
            "query": query,
            "expand": "metadata,bitstreams",
            "offset": offset,
            "limit": limit,
        },
        timeout=30,
        headers={"Accept": "application/json"},
    )
    resp.raise_for_status()
    data = resp.json()
    return data if isinstance(data, list) else data.get("items", data.get("results", []))


def _extract_dc_field(metadata_list: list[dict], key: str) -> str:
    """Extract first value for a DC metadata key."""
    for entry in metadata_list:
        if entry.get("key") == key:
            return entry.get("value", "")
    return ""


def _extract_dc_fields(metadata_list: list[dict], key: str) -> list[str]:
    """Extract all values for a DC metadata key."""
    return [e.get("value", "") for e in metadata_list if e.get("key") == key]


def _find_pdf_bitstream(item: dict) -> str | None:
    """Find PDF download URL from OAPEN bitstreams."""
    for bs in item.get("bitstreams", []):
        mime = bs.get("mimeType", "").lower()
        name = bs.get("name", "").lower()
        if mime == "application/pdf" or name.endswith(".pdf"):
            link = bs.get("retrieveLink", "")
            if link:
                base = "https://library.oapen.org"
                return f"{base}{link}" if link.startswith("/") else link
    return None


def discover_oapen(query: str | None = None) -> Iterator[RegistryRecord]:
    """Discover candidate books from OAPEN."""
    config = load_sources_config()
    queries = [query] if query else config["sources"]["oapen"]["queries"]

    for q in queries:
        logger.info("OAPEN query: %s", q)
        offset = 0
        while True:
            try:
                items = _search_oapen(q, offset=offset)
            except Exception as e:
                logger.error("OAPEN search failed for query=%s offset=%d: %s", q, offset, e)
                break

            if not items:
                break

            for item in items:
                meta_list = item.get("metadata", [])
                title = _extract_dc_field(meta_list, "dc.title")
                pdf_url = _find_pdf_bitstream(item)

                if not title or not pdf_url:
                    continue

                authors = _extract_dc_fields(meta_list, "dc.contributor.author")
                org = _extract_dc_field(meta_list, "dc.publisher")
                pub_date = _extract_dc_field(meta_list, "dc.date.issued")
                license_val = _extract_dc_field(meta_list, "dc.rights")
                license_url = _extract_dc_field(meta_list, "dc.rights.uri")
                handle_url = _extract_dc_field(meta_list, "dc.identifier.uri")

                doc_id = f"oapen_{item.get('id', '')}"
                yield RegistryRecord(
                    doc_id=doc_id,
                    title=title,
                    authors=authors,
                    org=org or "OAPEN",
                    date=pub_date,
                    url=handle_url or f"https://library.oapen.org/handle/{item.get('handle', '')}",
                    download_url=pdf_url,
                    license=license_val or "UNKNOWN_PENDING_VALIDATION",
                    license_url=license_url or "UNKNOWN_PENDING_VALIDATION",
                    source_repo_id="oapen",
                )

            offset += len(items)
            if len(items) < 20:
                break
