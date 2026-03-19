"""Text cleaning and normalization for extracted PDF text."""

from __future__ import annotations

import re


def clean_text(text: str) -> str:
    """Clean extracted PDF text.

    - Remove headers/footers (repeated short lines)
    - Fix hyphenation at line breaks
    - Normalize whitespace
    - Remove page numbers
    """
    lines = text.split("\n")
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()

        # Skip likely page numbers (standalone numbers)
        if re.match(r"^\d{1,4}$", stripped):
            continue

        # Skip very short repeated headers/footers (< 10 chars, all caps or common patterns)
        if len(stripped) < 10 and stripped.isupper():
            continue

        cleaned_lines.append(stripped)

    text = "\n".join(cleaned_lines)

    # Fix hyphenation at line breaks: "exer-\ncise" -> "exercise"
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

    # Collapse multiple blank lines to single
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Normalize whitespace within lines
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


def clean_pages(pages: list[dict]) -> list[dict]:
    """Clean a list of page dicts (each with 'text' and 'page_number')."""
    return [
        {**page, "text": clean_text(page["text"])}
        for page in pages
        if clean_text(page["text"])  # drop empty pages
    ]
