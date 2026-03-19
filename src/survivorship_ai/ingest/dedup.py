"""Chunk deduplication using MinHash / text similarity."""

from __future__ import annotations

import hashlib
import logging

from survivorship_ai.models import Chunk

logger = logging.getLogger(__name__)


def _text_hash(text: str) -> str:
    """Simple content hash for exact dedup."""
    normalized = " ".join(text.lower().split())
    return hashlib.md5(normalized.encode()).hexdigest()


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    """Compute Jaccard similarity between two sets of tokens."""
    if not a or not b:
        return 0.0
    intersection = a & b
    union = a | b
    return len(intersection) / len(union)


def _shingle(text: str, k: int = 5) -> set[str]:
    """Generate k-shingles (character n-grams) from text."""
    normalized = " ".join(text.lower().split())
    return {normalized[i : i + k] for i in range(len(normalized) - k + 1)}


def deduplicate_chunks(
    chunks: list[Chunk],
    exact: bool = True,
    fuzzy_threshold: float = 0.85,
) -> list[Chunk]:
    """Remove duplicate chunks.

    Args:
        chunks: Input chunks.
        exact: Remove exact text duplicates.
        fuzzy_threshold: Jaccard similarity threshold for near-duplicate removal.

    Returns:
        Deduplicated list of chunks.
    """
    if not chunks:
        return []

    result: list[Chunk] = []
    seen_hashes: set[str] = set()
    seen_shingles: list[set[str]] = []

    for chunk in chunks:
        # Exact dedup
        if exact:
            h = _text_hash(chunk.text)
            if h in seen_hashes:
                logger.debug("Exact duplicate removed: %s", chunk.chunk_id)
                continue
            seen_hashes.add(h)

        # Fuzzy dedup
        if fuzzy_threshold < 1.0:
            shingles = _shingle(chunk.text)
            is_near_dup = False
            for existing in seen_shingles:
                if _jaccard_similarity(shingles, existing) >= fuzzy_threshold:
                    is_near_dup = True
                    logger.debug("Near-duplicate removed: %s", chunk.chunk_id)
                    break
            if is_near_dup:
                continue
            seen_shingles.append(shingles)

        result.append(chunk)

    removed = len(chunks) - len(result)
    if removed:
        logger.info("Dedup: removed %d/%d chunks", removed, len(chunks))

    return result


def deduplicate_incremental(
    existing_chunks: list[Chunk],
    new_chunks: list[Chunk],
    exact: bool = True,
    fuzzy_threshold: float = 0.85,
) -> list[Chunk]:
    """Deduplicate new chunks against existing + new, without re-comparing existing vs existing.

    This is O(n_new * n_total) instead of O(n_total^2), making it much faster
    when appending a batch to an already-deduped corpus.

    Args:
        existing_chunks: Already-deduped chunks (not compared against each other).
        new_chunks: New chunks to dedup against everything.
        exact: Remove exact text duplicates.
        fuzzy_threshold: Jaccard similarity threshold for near-duplicate removal.

    Returns:
        List of new chunks that survived dedup (does NOT include existing chunks).
    """
    if not new_chunks:
        return []

    # Pre-compute hashes and shingles for existing chunks
    seen_hashes: set[str] = set()
    seen_shingles: list[set[str]] = []

    logger.info("Building dedup index from %d existing chunks...", len(existing_chunks))
    for chunk in existing_chunks:
        if exact:
            seen_hashes.add(_text_hash(chunk.text))
        if fuzzy_threshold < 1.0:
            seen_shingles.append(_shingle(chunk.text))

    # Now dedup new chunks against everything
    result: list[Chunk] = []
    for chunk in new_chunks:
        if exact:
            h = _text_hash(chunk.text)
            if h in seen_hashes:
                logger.debug("Exact duplicate removed: %s", chunk.chunk_id)
                continue
            seen_hashes.add(h)

        if fuzzy_threshold < 1.0:
            shingles = _shingle(chunk.text)
            is_near_dup = False
            for existing in seen_shingles:
                if _jaccard_similarity(shingles, existing) >= fuzzy_threshold:
                    is_near_dup = True
                    logger.debug("Near-duplicate removed: %s", chunk.chunk_id)
                    break
            if is_near_dup:
                continue
            seen_shingles.append(shingles)

        result.append(chunk)

    removed = len(new_chunks) - len(result)
    if removed:
        logger.info("Incremental dedup: removed %d/%d new chunks", removed, len(new_chunks))
    else:
        logger.info("Incremental dedup: kept all %d new chunks", len(new_chunks))

    return result
