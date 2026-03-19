"""RAG retrieval wrapper for the planner."""

from __future__ import annotations

import logging

from survivorship_ai.config import get_settings
from survivorship_ai.compliance import is_license_verified
from survivorship_ai.models import RetrievedSnippet
from survivorship_ai.planner.questionnaire import Questionnaire

logger = logging.getLogger(__name__)

COLLECTION_NAME = "survivorship_exercise"


def _build_query(q: Questionnaire) -> str:
    """Build a semantic search query from the questionnaire."""
    parts = []

    # Cancer type
    cancer_str = ", ".join(ct.value for ct in q.cancer_types)
    parts.append(f"cancer survivorship exercise {cancer_str}")

    # Symptoms
    symptoms = []
    if q.fatigue.value != "none":
        symptoms.append("fatigue")
    if q.pain.value != "none":
        symptoms.append("pain")
    if q.neuropathy.value != "none":
        symptoms.append("neuropathy")
    if q.balance_issues.value != "none":
        symptoms.append("balance")
    if q.lymphedema_status != "none":
        symptoms.append("lymphedema")
    if symptoms:
        parts.append(" ".join(symptoms))

    # Treatment types
    if q.treatments_received:
        treatments = " ".join(t.value for t in q.treatments_received)
        parts.append(f"post-treatment {treatments}")

    # Activity
    parts.append(f"physical activity {q.current_activity_level.value}")

    return " ".join(parts)


def retrieve_evidence(
    q: Questionnaire,
    top_k: int = 10,
) -> list[RetrievedSnippet]:
    """Retrieve relevant evidence snippets for a questionnaire.

    Uses ChromaDB vector search against the survivorship exercise index.
    """
    settings = get_settings()
    query_text = _build_query(q)
    logger.info("RAG query: %s", query_text[:200])

    if settings.vector_db == "chroma":
        return _retrieve_chroma(query_text, top_k, settings.chroma_path)
    else:
        logger.warning("Vector DB '%s' not implemented, returning empty", settings.vector_db)
        return []


def _retrieve_chroma(query_text: str, top_k: int, chroma_path: str) -> list[RetrievedSnippet]:
    """Retrieve from ChromaDB."""
    try:
        import chromadb

        client = chromadb.PersistentClient(path=chroma_path)
        collection = client.get_or_create_collection(COLLECTION_NAME)

        results = collection.query(
            query_texts=[query_text],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        logger.error("Chroma retrieval failed: %s", e)
        return []

    snippets: list[RetrievedSnippet] = []
    if not results["ids"] or not results["ids"][0]:
        return snippets

    for i, chunk_id in enumerate(results["ids"][0]):
        doc_text = results["documents"][0][i] if results["documents"] else ""
        meta = results["metadatas"][0][i] if results["metadatas"] else {}
        distance = results["distances"][0][i] if results["distances"] else 1.0
        score = 1.0 - distance  # cosine distance -> similarity

        snippets.append(
            RetrievedSnippet(
                snippet_id=chunk_id,
                text=doc_text,
                doc_title=meta.get("doc_title", ""),
                page_range=meta.get("page_range", ""),
                license=meta.get("license", ""),
                ingest_mode=meta.get("ingest_mode", "RAG-only"),
                score=score,
                metadata=meta,
            )
        )

    logger.info("Retrieved %d raw snippets (top score: %.3f)", len(snippets), snippets[0].score if snippets else 0)

    # S1 compliance: filter out snippets with missing/unverified licenses
    verified = [s for s in snippets if is_license_verified(s.license)]
    excluded = len(snippets) - len(verified)
    if excluded:
        logger.info("License filter: excluded %d snippets with unverified/missing licenses", excluded)

    return verified
