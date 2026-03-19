"""Embedding generation using OpenAI or local SentenceTransformers."""

from __future__ import annotations

import logging
from typing import Iterable

from tenacity import retry, wait_random_exponential, stop_after_attempt

from survivorship_ai.config import get_settings
from survivorship_ai.models import Chunk, EmbeddedChunk

logger = logging.getLogger(__name__)


def _batched(items: list, batch_size: int) -> Iterable[list]:
    """Yield successive batches."""
    for i in range(0, len(items), batch_size):
        yield items[i : i + batch_size]


@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(8))
def _embed_openai(texts: list[str], model: str) -> list[list[float]]:
    """Embed texts using OpenAI API with retry/backoff."""
    from openai import OpenAI

    client = OpenAI()
    resp = client.embeddings.create(model=model, input=texts)
    return [d.embedding for d in resp.data]


def _embed_local(texts: list[str], model_name: str) -> list[list[float]]:
    """Embed texts using a local SentenceTransformers model."""
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    embeddings = model.encode(texts, batch_size=32, show_progress_bar=True)
    return [emb.tolist() for emb in embeddings]


def embed_chunks(
    chunks: list[Chunk],
    provider: str | None = None,
    model: str | None = None,
    batch_size: int = 64,
) -> list[EmbeddedChunk]:
    """Generate embeddings for a list of chunks.

    Args:
        chunks: Input chunks.
        provider: 'openai' or 'local'. Defaults to settings.
        model: Model name/ID. Defaults to settings.
        batch_size: Batch size for API/model calls.

    Returns:
        List of EmbeddedChunk objects.
    """
    settings = get_settings()
    provider = provider or settings.embedding_provider
    model = model or settings.embedding_model

    texts = [c.text for c in chunks]
    all_embeddings: list[list[float]] = []

    logger.info("Embedding %d chunks with %s/%s", len(texts), provider, model)

    if provider == "openai":
        for batch in _batched(texts, batch_size):
            embs = _embed_openai(batch, model)
            all_embeddings.extend(embs)
    elif provider == "local":
        all_embeddings = _embed_local(texts, model)
    else:
        raise ValueError(f"Unknown embedding provider: {provider}")

    result = []
    for chunk, embedding in zip(chunks, all_embeddings):
        result.append(
            EmbeddedChunk(
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                text=chunk.text,
                embedding=embedding,
                metadata={
                    **chunk.metadata,
                    "page_range": chunk.page_range,
                    "section_heading": chunk.section_heading,
                    "token_count_approx": chunk.token_count_approx,
                },
            )
        )

    logger.info("Embedded %d chunks successfully", len(result))
    return result
