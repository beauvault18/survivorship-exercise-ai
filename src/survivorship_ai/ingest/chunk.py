"""Document chunking with section detection and page anchoring."""

from __future__ import annotations

import re
from pathlib import Path

from survivorship_ai.config import DATA_DIR
from survivorship_ai.models import Chunk
from survivorship_ai.ingest.clean import clean_text

# Target chunk size in characters (~600-1200 tokens ≈ 2400-4800 chars)
MIN_CHUNK_CHARS = 800
MAX_CHUNK_CHARS = 3600
OVERLAP_CHARS = 200

# Heading detection patterns
HEADING_PATTERNS = [
    re.compile(r"^#{1,4}\s+.+$", re.MULTILINE),  # Markdown headings
    re.compile(r"^\d+(\.\d+)*\s+[A-Z]", re.MULTILINE),  # Numbered sections
    re.compile(r"^[A-Z][A-Z0-9 \-:]{6,}$", re.MULTILINE),  # ALL CAPS headings
    re.compile(r"^Chapter\s+\d+", re.MULTILINE | re.IGNORECASE),  # Chapter headings
]


def _detect_headings(text: str) -> list[tuple[int, str]]:
    """Find heading positions and text in the document."""
    headings = []
    for pattern in HEADING_PATTERNS:
        for match in pattern.finditer(text):
            headings.append((match.start(), match.group().strip()))
    # Sort by position, deduplicate nearby headings
    headings.sort(key=lambda x: x[0])
    return headings


def _split_by_headings(text: str) -> list[tuple[str, str]]:
    """Split text into sections by detected headings.

    Returns list of (heading, section_text) tuples.
    """
    headings = _detect_headings(text)
    if not headings:
        return [("", text)]

    sections = []
    for i, (pos, heading) in enumerate(headings):
        end_pos = headings[i + 1][0] if i + 1 < len(headings) else len(text)
        section_text = text[pos:end_pos].strip()
        sections.append((heading, section_text))

    # Include text before first heading if any
    if headings[0][0] > 0:
        preamble = text[: headings[0][0]].strip()
        if preamble:
            sections.insert(0, ("", preamble))

    return sections


def _split_section_into_chunks(
    section_text: str,
    heading: str,
) -> list[str]:
    """Split a section into appropriately-sized chunks."""
    if len(section_text) <= MAX_CHUNK_CHARS:
        return [section_text] if section_text.strip() else []

    chunks = []
    paragraphs = re.split(r"\n\n+", section_text)
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= MAX_CHUNK_CHARS:
            current_chunk = f"{current_chunk}\n\n{para}" if current_chunk else para
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            # If single paragraph exceeds max, hard-split by sentences
            if len(para) > MAX_CHUNK_CHARS:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                sub_chunk = ""
                for sent in sentences:
                    if len(sub_chunk) + len(sent) + 1 <= MAX_CHUNK_CHARS:
                        sub_chunk = f"{sub_chunk} {sent}" if sub_chunk else sent
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk.strip())
                        sub_chunk = sent
                if sub_chunk:
                    current_chunk = sub_chunk
                else:
                    current_chunk = ""
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(current_chunk.strip())

    return [c for c in chunks if c]


def chunk_document(
    doc_id: str,
    pages: list[dict] | None = None,
) -> list[Chunk]:
    """Chunk a document into retrieval-ready pieces.

    Args:
        doc_id: Document identifier.
        pages: List of dicts with 'page_number' and 'text'. If None, reads from extracted dir.

    Returns:
        List of Chunk objects with page-anchored chunk_ids.
    """
    # Load pages from extracted dir if not provided
    if pages is None:
        extracted_dir = DATA_DIR / "extracted" / doc_id
        if not extracted_dir.exists():
            return []
        pages = []
        for page_file in sorted(extracted_dir.glob("page_*.txt")):
            page_num = int(page_file.stem.split("_")[1])
            text = page_file.read_text(encoding="utf-8")
            pages.append({"page_number": page_num, "text": text})

    if not pages:
        return []

    # Combine all pages into full text, tracking page boundaries
    full_text = ""
    page_boundaries: list[tuple[int, int, int]] = []  # (start_char, end_char, page_num)
    for page in pages:
        start = len(full_text)
        cleaned = clean_text(page["text"])
        full_text += cleaned + "\n\n"
        page_boundaries.append((start, len(full_text), page["page_number"]))

    # Split by headings, then into chunks
    sections = _split_by_headings(full_text)

    chunks: list[Chunk] = []
    chunk_idx = 0

    for heading, section_text in sections:
        sub_chunks = _split_section_into_chunks(section_text, heading)
        for sub_text in sub_chunks:
            # Determine page range for this chunk
            chunk_start = full_text.find(sub_text)
            chunk_end = chunk_start + len(sub_text)
            start_page = 1
            end_page = 1
            for start, end, page_num in page_boundaries:
                if chunk_start >= start and chunk_start < end:
                    start_page = page_num
                if chunk_end > start and chunk_end <= end:
                    end_page = page_num

            page_range = f"{start_page}-{end_page}" if start_page != end_page else str(start_page)
            chunk_id = f"{doc_id}:{page_range}:{chunk_idx}"

            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    text=sub_text,
                    page_range=page_range,
                    section_heading=heading or None,
                    token_count_approx=len(sub_text) // 4,
                    metadata={
                        "start_page": start_page,
                        "end_page": end_page,
                    },
                )
            )
            chunk_idx += 1

    return chunks
