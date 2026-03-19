"""Knowledge distillation engine.

Reads chunks from the RAG corpus (ChromaDB or chunks.jsonl),
sends batches through the LLM with the distillation system prompt,
and writes validated knowledge objects to data/knowledge/.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Optional

from survivorship_ai.config import DATA_DIR, get_settings
from survivorship_ai.research.distill_prompt import (
    DISTILLATION_SYSTEM_PROMPT,
    SUPPORTED_CANCER_TYPES,
)

logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = DATA_DIR / "knowledge"
EXERCISE_FILE = KNOWLEDGE_DIR / "exercise_objects.jsonl"
NUTRITION_FILE = KNOWLEDGE_DIR / "nutrition_objects.jsonl"
SKIPPED_FILE = KNOWLEDGE_DIR / "skipped.jsonl"


# ── LLM caller ───────────────────────────────────────────────


def _call_llm(system: str, user: str) -> str:
    """Call the configured LLM and return raw text."""
    settings = get_settings()

    if settings.llm_provider == "anthropic":
        import anthropic

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key or None)
        resp = client.messages.create(
            model=settings.llm_model,
            max_tokens=4096,
            temperature=0.15,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        block = next((b for b in resp.content if b.type == "text"), None)
        return block.text if block else ""

    elif settings.llm_provider == "openai":
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key or None)
        resp = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.15,
            max_tokens=4096,
        )
        return resp.choices[0].message.content or ""

    raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


# ── Chunk loaders ────────────────────────────────────────────


def load_chunks_from_jsonl(path: Optional[Path] = None) -> list[dict]:
    """Load chunks from chunks.jsonl."""
    path = path or (DATA_DIR / "chunks.jsonl")
    if not path.exists():
        raise FileNotFoundError(f"Chunks file not found: {path}")
    chunks = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    logger.info("Loaded %d chunks from %s", len(chunks), path)
    return chunks


def load_chunks_from_chroma(
    collection_name: str = "survivorship_exercise",
    limit: int = 500,
    where_filter: Optional[dict] = None,
) -> list[dict]:
    """Load chunks directly from ChromaDB."""
    import chromadb

    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.chroma_path)
    collection = client.get_collection(collection_name)

    kwargs: dict = {"limit": limit, "include": ["documents", "metadatas"]}
    if where_filter:
        kwargs["where"] = where_filter

    results = collection.get(**kwargs)
    chunks = []
    for i, doc in enumerate(results["documents"] or []):
        meta = (results["metadatas"] or [{}])[i] if results["metadatas"] else {}
        chunks.append({
            "id": (results["ids"] or [])[i] if results["ids"] else f"chunk_{i}",
            "text": doc,
            "metadata": meta,
        })
    logger.info("Loaded %d chunks from ChromaDB collection '%s'", len(chunks), collection_name)
    return chunks


# ── Validation ───────────────────────────────────────────────


def _validate_cancer_types(obj: dict) -> bool:
    """Ensure cancer type fields only contain supported types."""
    for field in ("good_for_cancer_types", "neutral_for_cancer_types", "use_caution_for"):
        for ct in obj.get(field, []):
            if ct.lower() not in SUPPORTED_CANCER_TYPES:
                logger.warning("Invalid cancer type '%s' in field '%s'", ct, field)
                return False
    return True


def _validate_exercise_object(obj: dict) -> bool:
    """Basic structural validation for exercise knowledge objects."""
    required = ["exercise_id", "name", "movement_pattern", "primary_goal",
                "good_for_cancer_types", "red_flag_symptoms_to_stop"]
    for field in required:
        if not obj.get(field):
            logger.warning("Exercise object missing required field: %s", field)
            return False
    return _validate_cancer_types(obj)


def _validate_nutrition_object(obj: dict) -> bool:
    """Basic structural validation for nutrition knowledge objects."""
    required = ["nutrition_id", "category", "goal", "good_for_cancer_types"]
    for field in required:
        if not obj.get(field):
            logger.warning("Nutrition object missing required field: %s", field)
            return False
    return _validate_cancer_types(obj)


# ── Core distillation ────────────────────────────────────────


def distill_chunk(chunk_text: str, chunk_id: str = "") -> Optional[dict]:
    """Send a single chunk through the distillation prompt.

    Returns a validated knowledge object dict, or None if skipped/invalid.
    """
    user_prompt = (
        f"Distill the following research passage into a structured knowledge object.\n\n"
        f"--- PASSAGE (chunk_id: {chunk_id}) ---\n"
        f"{chunk_text}\n"
        f"--- END PASSAGE ---"
    )

    raw = _call_llm(DISTILLATION_SYSTEM_PROMPT, user_prompt)

    # Strip markdown fences if the LLM wraps output
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
    if raw.endswith("```"):
        raw = raw.rsplit("```", 1)[0]
    raw = raw.strip()

    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("LLM returned invalid JSON for chunk %s", chunk_id)
        return None

    # Handle skip responses
    if obj.get("skipped"):
        logger.info("Chunk %s skipped: %s", chunk_id, obj.get("reason", "unknown"))
        return obj

    obj_type = obj.get("type")
    if obj_type == "exercise":
        if _validate_exercise_object(obj):
            obj["_source_chunk_id"] = chunk_id
            return obj
        logger.warning("Exercise object from chunk %s failed validation", chunk_id)
    elif obj_type == "nutrition":
        if _validate_nutrition_object(obj):
            obj["_source_chunk_id"] = chunk_id
            return obj
        logger.warning("Nutrition object from chunk %s failed validation", chunk_id)
    else:
        logger.warning("Unknown object type '%s' from chunk %s", obj_type, chunk_id)

    return None


def distill_batch(
    chunks: list[dict],
    delay: float = 0.5,
) -> dict:
    """Distill a batch of chunks.

    Returns {"exercise": [...], "nutrition": [...], "skipped": [...]}.
    """
    results: dict[str, list] = {"exercise": [], "nutrition": [], "skipped": []}
    total = len(chunks)

    for i, chunk in enumerate(chunks):
        chunk_id = chunk.get("id", f"chunk_{i}")
        text = chunk.get("text", "")
        if not text or len(text.strip()) < 50:
            logger.info("Skipping chunk %s — too short", chunk_id)
            continue

        logger.info("[%d/%d] Distilling chunk %s ...", i + 1, total, chunk_id)

        try:
            obj = distill_chunk(text, chunk_id)
        except Exception:
            logger.exception("Error distilling chunk %s", chunk_id)
            obj = None

        if obj is None:
            continue
        elif obj.get("skipped"):
            results["skipped"].append(obj)
        elif obj.get("type") == "exercise":
            results["exercise"].append(obj)
        elif obj.get("type") == "nutrition":
            results["nutrition"].append(obj)

        # Rate-limit
        if delay > 0:
            time.sleep(delay)

    logger.info(
        "Distillation complete: %d exercise, %d nutrition, %d skipped",
        len(results["exercise"]),
        len(results["nutrition"]),
        len(results["skipped"]),
    )
    return results


# ── Persistence ──────────────────────────────────────────────


def _load_existing_ids(path: Path) -> set[str]:
    """Load IDs already written so we can deduplicate."""
    ids: set[str] = set()
    if not path.exists():
        return ids
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                obj = json.loads(line)
                oid = obj.get("exercise_id") or obj.get("nutrition_id") or ""
                if oid:
                    ids.add(oid)
    return ids


def save_results(results: dict, append: bool = True) -> dict[str, int]:
    """Write knowledge objects to JSONL files.

    Returns counts of newly written objects.
    """
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

    written = {"exercise": 0, "nutrition": 0, "skipped": 0}

    # Exercise
    existing_ex = _load_existing_ids(EXERCISE_FILE) if append else set()
    mode = "a" if append else "w"
    with open(EXERCISE_FILE, mode) as f:
        for obj in results.get("exercise", []):
            if obj.get("exercise_id") not in existing_ex:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")
                existing_ex.add(obj["exercise_id"])
                written["exercise"] += 1

    # Nutrition
    existing_nu = _load_existing_ids(NUTRITION_FILE) if append else set()
    with open(NUTRITION_FILE, mode) as f:
        for obj in results.get("nutrition", []):
            if obj.get("nutrition_id") not in existing_nu:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")
                existing_nu.add(obj["nutrition_id"])
                written["nutrition"] += 1

    # Skipped
    with open(SKIPPED_FILE, mode) as f:
        for obj in results.get("skipped", []):
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            written["skipped"] += 1

    logger.info(
        "Saved: %d exercise, %d nutrition, %d skipped",
        written["exercise"], written["nutrition"], written["skipped"],
    )
    return written


# ── Convenience runner ───────────────────────────────────────


def run_distillation(
    source: str = "chroma",
    limit: int = 100,
    batch_filter: Optional[str] = None,
    chunks_path: Optional[Path] = None,
    delay: float = 0.5,
    append: bool = True,
) -> dict[str, int]:
    """Full pipeline: load chunks → distill → save.

    Args:
        source: "chroma" or "jsonl"
        limit: max chunks to process
        batch_filter: optional batch prefix for ChromaDB where filter
        chunks_path: path to chunks.jsonl (if source="jsonl")
        delay: seconds between LLM calls
        append: append to existing files (dedup by ID)

    Returns:
        counts of written objects
    """
    # Load
    if source == "chroma":
        where = {"batch": {"$eq": batch_filter}} if batch_filter else None
        chunks = load_chunks_from_chroma(limit=limit, where_filter=where)
    else:
        chunks = load_chunks_from_jsonl(chunks_path)
        chunks = chunks[:limit]

    if not chunks:
        logger.warning("No chunks to distill.")
        return {"exercise": 0, "nutrition": 0, "skipped": 0}

    # Distill
    results = distill_batch(chunks, delay=delay)

    # Save
    return save_results(results, append=append)
