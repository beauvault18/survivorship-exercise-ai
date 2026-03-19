"""Zenodo REST API discovery connector."""

from __future__ import annotations

import logging
from typing import Iterator

import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.config import load_sources_config
from survivorship_ai.models import RegistryRecord

logger = logging.getLogger(__name__)

ZENODO_API = "https://zenodo.org/api/records"


@retry(wait=wait_random_exponential(min=1, max=30), stop=stop_after_attempt(3))
def _search_zenodo(query: str, page: int = 1, size: int = 20) -> dict:
    """Search Zenodo REST API."""
    resp = httpx.get(
        ZENODO_API,
        params={
            "q": query,
            "type": "publication",
            "page": page,
            "size": size,
            "sort": "bestmatch",
            "access_right": "open",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def _find_pdf_file(files: list[dict]) -> str | None:
    """Find a PDF file link from Zenodo record files."""
    for f in files:
        if f.get("key", "").lower().endswith(".pdf"):
            return f.get("links", {}).get("self", "")
    return None


MAX_RESULTS_PER_QUERY = 100  # Cap to avoid paginating through thousands of loose matches


def discover_zenodo(query: str | None = None) -> Iterator[RegistryRecord]:
    """Discover candidate records from Zenodo."""
    config = load_sources_config()
    queries = [query] if query else config["sources"]["zenodo"]["queries"]

    seen_ids: set[str] = set()
    for q in queries:
        logger.info("Zenodo query: %s", q)
        page = 1
        collected = 0
        while collected < MAX_RESULTS_PER_QUERY:
            try:
                data = _search_zenodo(q, page=page)
            except Exception as e:
                logger.error("Zenodo search failed for query=%s page=%d: %s", q, page, e)
                break

            hits = data.get("hits", {}).get("hits", [])
            if not hits:
                break

            for hit in hits:
                meta = hit.get("metadata", {})
                title = meta.get("title", "")
                if not title:
                    continue

                # Find PDF
                files = hit.get("files", [])
                pdf_url = _find_pdf_file(files)
                if not pdf_url:
                    continue

                # Extract creators
                creators = meta.get("creators", [])
                authors = [c.get("name", "") for c in creators]

                # License
                license_info = meta.get("license", {})
                license_id = license_info.get("id", "") if isinstance(license_info, dict) else str(license_info)

                # Date
                pub_date = meta.get("publication_date", "")

                # DOI / URL
                doi = hit.get("doi", "")
                url = f"https://doi.org/{doi}" if doi else hit.get("links", {}).get("html", "")

                doc_id = f"zenodo_{hit.get('id', '')}"
                yield RegistryRecord(
                    doc_id=doc_id,
                    title=title,
                    authors=authors,
                    org="Zenodo",
                    date=pub_date,
                    url=url,
                    download_url=pdf_url,
                    license=license_id or "UNKNOWN_PENDING_VALIDATION",
                    license_url="UNKNOWN_PENDING_VALIDATION",
                    source_repo_id="zenodo",
                )

            page += 1
            total = data.get("hits", {}).get("total", 0)
            if page * 20 >= total:
                break
