"""PubMed Central OAI-PMH discovery connector."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Iterator
from xml.etree import ElementTree as ET

import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.models import RegistryRecord

logger = logging.getLogger(__name__)

PMC_OAI_BASE = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/"

# OAI-PMH XML namespace
OAI_NS = "http://www.openarchives.org/OAI/2.0/"
DC_NS = "http://purl.org/dc/elements/1.1/"

SURVIVORSHIP_KEYWORDS = [
    "cancer survivorship",
    "cancer survivor",
    "post-treatment",
    "survivorship exercise",
    "survivorship physical activity",
]


@retry(wait=wait_random_exponential(min=2, max=60), stop=stop_after_attempt(5))
def _oai_request(params: dict) -> ET.Element:
    """Make an OAI-PMH request and return parsed XML root."""
    resp = httpx.get(PMC_OAI_BASE, params=params, timeout=60)
    resp.raise_for_status()
    return ET.fromstring(resp.content)


def _extract_text(element: ET.Element | None) -> str:
    """Extract text from an XML element, or empty string."""
    return element.text.strip() if element is not None and element.text else ""


def _is_survivorship_relevant(title: str, description: str) -> bool:
    """Quick keyword check for survivorship relevance."""
    combined = f"{title} {description}".lower()
    return any(kw in combined for kw in SURVIVORSHIP_KEYWORDS)


def discover_pmc(
    from_date: str | None = None,
    until_date: str | None = None,
) -> Iterator[RegistryRecord]:
    """Harvest PMC OAI-PMH records and filter for survivorship exercise content.

    Yields records tagged as doc_type=article, ingest_mode=RAG-only by default.
    """
    if not from_date:
        from_date = (date.today() - timedelta(days=30)).isoformat()
    if not until_date:
        until_date = date.today().isoformat()

    params = {
        "verb": "ListRecords",
        "metadataPrefix": "oai_dc",
        "from": from_date,
        "until": until_date,
    }

    resumption_token = None
    batch = 0

    while True:
        if resumption_token:
            params = {"verb": "ListRecords", "resumptionToken": resumption_token}

        try:
            root = _oai_request(params)
        except Exception as e:
            logger.error("PMC OAI request failed: %s", e)
            break

        list_records = root.find(f"{{{OAI_NS}}}ListRecords")
        if list_records is None:
            logger.info("No ListRecords element found, stopping.")
            break

        records = list_records.findall(f"{{{OAI_NS}}}record")
        batch += 1
        logger.info("PMC OAI batch %d: %d records", batch, len(records))

        for record in records:
            header = record.find(f"{{{OAI_NS}}}header")
            metadata = record.find(f"{{{OAI_NS}}}metadata")
            if header is None or metadata is None:
                continue

            # Check for deleted records
            if header.get("status") == "deleted":
                continue

            identifier = _extract_text(header.find(f"{{{OAI_NS}}}identifier"))

            # Find Dublin Core metadata
            dc = metadata.find(f"{{{OAI_NS}}}dc") or metadata.find(".//{http://purl.org/dc/elements/1.1/}*/..")
            if dc is None:
                # Try to find DC elements directly
                dc = metadata

            title_el = dc.find(f"{{{DC_NS}}}title") if dc is not None else None
            title = _extract_text(title_el)

            desc_el = dc.find(f"{{{DC_NS}}}description") if dc is not None else None
            description = _extract_text(desc_el)

            if not title or not _is_survivorship_relevant(title, description):
                continue

            # Extract other fields
            creators = [
                _extract_text(c)
                for c in (dc.findall(f"{{{DC_NS}}}creator") if dc is not None else [])
            ]
            date_el = dc.find(f"{{{DC_NS}}}date") if dc is not None else None
            pub_date = _extract_text(date_el)

            rights_el = dc.find(f"{{{DC_NS}}}rights") if dc is not None else None
            rights = _extract_text(rights_el)

            # Construct PMC URL from identifier
            pmc_id = identifier.split(":")[-1] if identifier else ""
            url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmc_id}/" if pmc_id else ""

            doc_id = f"pmc_{pmc_id}" if pmc_id else f"pmc_{hash(title)}"
            yield RegistryRecord(
                doc_id=doc_id,
                title=title,
                authors=creators,
                org="PubMed Central",
                date=pub_date,
                url=url,
                download_url=url,  # PMC articles accessed via web
                license=rights or "UNKNOWN_PENDING_VALIDATION",
                license_url="UNKNOWN_PENDING_VALIDATION",
                source_repo_id="pmc",
                doc_type="article",
            )

        # Check for resumption token
        token_el = list_records.find(f"{{{OAI_NS}}}resumptionToken")
        if token_el is not None and token_el.text:
            resumption_token = token_el.text.strip()
        else:
            break
