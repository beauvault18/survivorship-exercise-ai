"""Vector database indexing (Chroma, Weaviate, Pinecone)."""

from __future__ import annotations

import logging

from survivorship_ai.config import get_settings
from survivorship_ai.models import EmbeddedChunk

logger = logging.getLogger(__name__)

COLLECTION_NAME = "survivorship_exercise"


def _index_chroma(chunks: list[EmbeddedChunk], persist_path: str) -> int:
    """Index chunks into ChromaDB."""
    import chromadb

    client = chromadb.PersistentClient(path=persist_path)
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    # Batch upsert
    batch_size = 100
    total = 0
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        collection.upsert(
            ids=[c.chunk_id for c in batch],
            documents=[c.text for c in batch],
            embeddings=[c.embedding for c in batch],
            metadatas=[
                {
                    "doc_id": c.doc_id,
                    "page_range": c.metadata.get("page_range", ""),
                    "section_heading": c.metadata.get("section_heading", "") or "",
                }
                for c in batch
            ],
        )
        total += len(batch)

    logger.info("Indexed %d chunks in Chroma at %s", total, persist_path)
    return total


def index_chunks(
    chunks: list[EmbeddedChunk],
    vector_db: str | None = None,
) -> int:
    """Index embedded chunks into the configured vector database.

    Returns the number of chunks indexed.
    """
    settings = get_settings()
    vector_db = vector_db or settings.vector_db

    if vector_db == "chroma":
        return _index_chroma(chunks, settings.chroma_path)
    else:
        raise ValueError(
            f"Vector DB '{vector_db}' not yet implemented. Use 'chroma' for now."
        )
