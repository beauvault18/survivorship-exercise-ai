"""Generic DSpace/OAI-PMH discovery connector for institutional repositories."""

from __future__ import annotations

import logging
from typing import Iterator
from xml.etree import ElementTree as ET

import httpx
from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.models import RegistryRecord

logger = logging.getLogger(__name__)

OAI_NS = "http://www.openarchives.org/OAI/2.0/"
DC_NS = "http://purl.org/dc/elements/1.1/"

SURVIVORSHIP_KEYWORDS = [
    "cancer survivorship",
    "cancer survivor",
    "post-treatment exercise",
    "survivorship exercise",
    "survivorship physical activity",
]


@retry(wait=wait_random_exponential(min=2, max=60), stop=stop_after_attempt(5))
def _oai_request(base_url: str, params: dict) -> ET.Element:
    """Make an OAI-PMH request."""
    resp = httpx.get(base_url, params=params, timeout=60)
    resp.raise_for_status()
    return ET.fromstring(resp.content)


def _extract_text(el: ET.Element | None) -> str:
    return el.text.strip() if el is not None and el.text else ""


def discover_dspace(
    oai_base_url: str,
    repo_id: str,
    from_date: str | None = None,
    until_date: str | None = None,
) -> Iterator[RegistryRecord]:
    """Harvest a DSpace repository via OAI-PMH and filter for survivorship content.

    Args:
        oai_base_url: The OAI-PMH endpoint, e.g. "https://example.edu/oai/request"
        repo_id: Short identifier for this repository, e.g. "ki_openarchive"
        from_date: ISO-8601 start date for selective harvesting
        until_date: ISO-8601 end date for selective harvesting
    """
    params: dict = {
        "verb": "ListRecords",
        "metadataPrefix": "oai_dc",
    }
    if from_date:
        params["from"] = from_date
    if until_date:
        params["until"] = until_date

    resumption_token = None
    batch = 0

    while True:
        if resumption_token:
            params = {"verb": "ListRecords", "resumptionToken": resumption_token}

        try:
            root = _oai_request(oai_base_url, params)
        except Exception as e:
            logger.error("DSpace OAI request failed (%s): %s", oai_base_url, e)
            break

        list_records = root.find(f"{{{OAI_NS}}}ListRecords")
        if list_records is None:
            break

        records = list_records.findall(f"{{{OAI_NS}}}record")
        batch += 1
        logger.info("DSpace OAI %s batch %d: %d records", repo_id, batch, len(records))

        for record in records:
            header = record.find(f"{{{OAI_NS}}}header")
            metadata = record.find(f"{{{OAI_NS}}}metadata")
            if header is None or metadata is None:
                continue
            if header.get("status") == "deleted":
                continue

            identifier = _extract_text(header.find(f"{{{OAI_NS}}}identifier"))

            # Navigate to DC elements
            dc = metadata
            title = ""
            description = ""
            creators: list[str] = []
            pub_date = ""
            rights = ""
            source_url = ""

            for child in dc.iter():
                tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                text = child.text.strip() if child.text else ""
                if tag == "title" and not title:
                    title = text
                elif tag == "description" and not description:
                    description = text
                elif tag == "creator":
                    creators.append(text)
                elif tag == "date" and not pub_date:
                    pub_date = text
                elif tag == "rights" and not rights:
                    rights = text
                elif tag == "identifier" and text.startswith("http"):
                    source_url = text

            if not title:
                continue

            # Survivorship relevance check
            combined = f"{title} {description}".lower()
            if not any(kw in combined for kw in SURVIVORSHIP_KEYWORDS):
                continue

            doc_id = f"{repo_id}_{identifier.split(':')[-1]}" if identifier else f"{repo_id}_{hash(title)}"
            yield RegistryRecord(
                doc_id=doc_id,
                title=title,
                authors=creators,
                org=repo_id,
                date=pub_date,
                url=source_url or identifier,
                download_url=source_url,
                license=rights or "UNKNOWN_PENDING_VALIDATION",
                license_url="UNKNOWN_PENDING_VALIDATION",
                source_repo_id=repo_id,
                doc_type="thesis",
            )

        # Resume
        token_el = list_records.find(f"{{{OAI_NS}}}resumptionToken")
        if token_el is not None and token_el.text:
            resumption_token = token_el.text.strip()
        else:
            break
