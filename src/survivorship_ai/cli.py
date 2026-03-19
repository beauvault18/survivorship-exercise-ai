"""Typer CLI entrypoint — run each pipeline stage independently."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import track

from survivorship_ai.config import DATA_DIR

app = typer.Typer(name="survivorship-ai", help="Survivorship Exercise AI pipeline CLI")
console = Console()

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def _registry_path(name: str) -> Path:
    p = DATA_DIR / "registry" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _write_records(records: list, path: Path) -> None:
    with path.open("w") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")
    console.print(f"[green]Wrote {len(records)} records to {path}[/green]")


def _read_records(path: Path):
    from survivorship_ai.models import RegistryRecord

    records = []
    with path.open() as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(RegistryRecord.model_validate_json(line))
    return records


@app.command()
def discover(
    source: str = typer.Option("doab", help="Source: doab, oapen, pmc, zenodo"),
    query: str = typer.Option(None, help="Custom search query"),
    output: str = typer.Option(None, help="Output JSONL path"),
):
    """Discover candidate documents from a source repository."""
    if source == "doab":
        from survivorship_ai.discovery.doab import discover_doab
        records = list(discover_doab(query))
    elif source == "oapen":
        from survivorship_ai.discovery.oapen import discover_oapen
        records = list(discover_oapen(query))
    elif source == "pmc":
        from survivorship_ai.discovery.pmc_oai import discover_pmc
        records = list(discover_pmc())
    elif source == "zenodo":
        from survivorship_ai.discovery.zenodo import discover_zenodo
        records = list(discover_zenodo(query))
    else:
        console.print(f"[red]Unknown source: {source}[/red]")
        raise typer.Exit(1)

    out_path = Path(output) if output else _registry_path("candidates.jsonl")
    _write_records(records, out_path)

    table = Table(title=f"Discovered {len(records)} candidates from {source}")
    table.add_column("Doc ID", max_width=30)
    table.add_column("Title", max_width=50)
    table.add_column("License")
    for r in records[:20]:
        table.add_row(r.doc_id, r.title[:50], r.license)
    console.print(table)


@app.command()
def download(
    input: str = typer.Option(None, help="Input JSONL path"),
    batch: str = typer.Option(None, help="Only process records whose doc_id starts with this prefix"),
):
    """Download PDFs for all candidate records."""
    from survivorship_ai.ingest.download import download_and_register

    in_path = Path(input) if input else _registry_path("candidates.jsonl")
    records = _read_records(in_path)
    if batch:
        records = [r for r in records if r.doc_id.startswith(batch)]
        console.print(f"[cyan]Filtered to {len(records)} records matching prefix '{batch}'[/cyan]")

    results = []
    for r in track(records, description="Downloading..."):
        results.append(download_and_register(r))

    out_path = _registry_path("downloaded.jsonl")
    _write_records(results, out_path)


@app.command(name="license-check")
def license_check(
    input: str = typer.Option(None, help="Input JSONL path"),
    batch: str = typer.Option(None, help="Only process records whose doc_id starts with this prefix"),
):
    """Run license verification on downloaded documents."""
    from survivorship_ai.ingest.license_check import verify_license

    in_path = Path(input) if input else _registry_path("downloaded.jsonl")
    records = _read_records(in_path)
    if batch:
        records = [r for r in records if r.doc_id.startswith(batch)]
        console.print(f"[cyan]Filtered to {len(records)} records matching prefix '{batch}'[/cyan]")

    results = []
    for r in track(records, description="Checking licenses..."):
        results.append(verify_license(r))

    out_path = _registry_path("licensed.jsonl")
    _write_records(results, out_path)

    # Summary
    from collections import Counter
    statuses = Counter(r.license_status.value for r in results)
    console.print(f"\n[bold]License status summary:[/bold] {dict(statuses)}")


@app.command(name="third-party-scan")
def third_party_scan(
    input: str = typer.Option(None, help="Input JSONL path"),
):
    """Scan documents for third-party content risks."""
    from survivorship_ai.ingest.third_party_scan import scan_third_party

    in_path = Path(input) if input else _registry_path("licensed.jsonl")
    records = _read_records(in_path)

    results = []
    for r in track(records, description="Scanning third-party content..."):
        results.append(scan_third_party(r))

    out_path = _registry_path("scanned.jsonl")
    _write_records(results, out_path)

    flagged = sum(1 for r in results if r.third_party_assets_flag)
    console.print(f"\n[bold]{flagged}/{len(results)} documents flagged for third-party content[/bold]")


@app.command()
def extract(
    input: str = typer.Option(None, help="Input JSONL path"),
    batch: str = typer.Option(None, help="Only process records whose doc_id starts with this prefix"),
):
    """Extract text from PDFs."""
    from survivorship_ai.ingest.pdf_extract import extract_text

    in_path = Path(input) if input else _registry_path("licensed.jsonl")
    records = _read_records(in_path)
    if batch:
        records = [r for r in records if r.doc_id.startswith(batch)]
        console.print(f"[cyan]Filtered to {len(records)} records matching prefix '{batch}'[/cyan]")

    results = []
    ocr_needed = 0
    for r in track(records, description="Extracting text..."):
        updated, extraction = extract_text(r)
        results.append(updated)
        if extraction.needs_ocr:
            ocr_needed += 1

    out_path = _registry_path("extracted.jsonl")
    _write_records(results, out_path)
    if ocr_needed:
        console.print(f"[yellow]{ocr_needed} documents need OCR[/yellow]")


@app.command()
def classify(
    input: str = typer.Option(None, help="Input JSONL path"),
    batch: str = typer.Option(None, help="Only process records whose doc_id starts with this prefix"),
):
    """Classify documents for survivorship relevance."""
    from survivorship_ai.ingest.classify import classify_survivorship

    in_path = Path(input) if input else _registry_path("extracted.jsonl")
    records = _read_records(in_path)
    if batch:
        records = [r for r in records if r.doc_id.startswith(batch)]
        console.print(f"[cyan]Filtered to {len(records)} records matching prefix '{batch}'[/cyan]")

    results = []
    for r in track(records, description="Classifying..."):
        results.append(classify_survivorship(r))

    out_path = _registry_path("registry.jsonl")
    _write_records(results, out_path)

    from collections import Counter
    stages = Counter(r.survivorship_stage.value for r in results)
    console.print(f"\n[bold]Survivorship classification:[/bold] {dict(stages)}")


@app.command()
def chunk(
    input: str = typer.Option(None, help="Input JSONL path"),
    batch: str = typer.Option(None, help="Only process records whose doc_id starts with this prefix"),
    append: bool = typer.Option(False, help="Append to existing chunks.jsonl with incremental dedup"),
):
    """Chunk extracted documents for embedding."""
    from survivorship_ai.ingest.chunk import chunk_document
    from survivorship_ai.ingest.dedup import deduplicate_chunks, deduplicate_incremental
    from survivorship_ai.models import Chunk

    in_path = Path(input) if input else _registry_path("registry.jsonl")
    records = _read_records(in_path)
    if batch:
        records = [r for r in records if r.doc_id.startswith(batch)]
        console.print(f"[cyan]Filtered to {len(records)} records matching prefix '{batch}'[/cyan]")

    new_chunks = []
    for r in track(records, description="Chunking..."):
        chunks = chunk_document(r.doc_id)
        new_chunks.extend(chunks)

    chunks_path = DATA_DIR / "chunks" / "chunks.jsonl"
    chunks_path.parent.mkdir(parents=True, exist_ok=True)

    if append and chunks_path.exists():
        # Incremental mode: load existing chunks, dedup new against all
        console.print(f"[cyan]Loading existing chunks for incremental dedup...[/cyan]")
        existing_chunks = []
        with chunks_path.open() as f:
            for line in f:
                if line.strip():
                    existing_chunks.append(Chunk.model_validate_json(line.strip()))
        console.print(f"[cyan]Existing: {len(existing_chunks)} chunks, New: {len(new_chunks)} chunks[/cyan]")

        # Exact-only dedup for incremental (fuzzy is O(n²) and too slow)
        survived = deduplicate_incremental(existing_chunks, new_chunks, fuzzy_threshold=1.0)
        console.print(f"[cyan]{len(survived)} new chunks survived dedup[/cyan]")

        # Append new chunks to existing file
        with chunks_path.open("a") as f:
            for c in survived:
                f.write(c.model_dump_json() + "\n")

        total = len(existing_chunks) + len(survived)
        console.print(f"[green]Total: {total} chunks ({len(existing_chunks)} existing + {len(survived)} new)[/green]")
    else:
        # Full mode: dedup all chunks from scratch
        all_chunks = deduplicate_chunks(new_chunks)
        with chunks_path.open("w") as f:
            for c in all_chunks:
                f.write(c.model_dump_json() + "\n")
        console.print(f"[green]Created {len(all_chunks)} chunks[/green]")


@app.command()
def embed(
    input: str = typer.Option(None, help="Input chunks JSONL path"),
):
    """Generate embeddings for chunks."""
    from survivorship_ai.models import Chunk
    from survivorship_ai.ingest.embed import embed_chunks

    in_path = Path(input) if input else DATA_DIR / "chunks" / "chunks.jsonl"
    chunks = []
    with in_path.open() as f:
        for line in f:
            if line.strip():
                chunks.append(Chunk.model_validate_json(line.strip()))

    embedded = embed_chunks(chunks)

    out_path = DATA_DIR / "embeddings" / "embedded.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as f:
        for ec in embedded:
            f.write(ec.model_dump_json() + "\n")

    console.print(f"[green]Embedded {len(embedded)} chunks[/green]")


@app.command()
def index(
    vector_db: str = typer.Option("chroma", help="Vector DB: chroma"),
    input: str = typer.Option(None, help="Input embedded chunks JSONL path"),
):
    """Index embedded chunks into vector database."""
    from survivorship_ai.models import EmbeddedChunk
    from survivorship_ai.ingest.index import index_chunks

    in_path = Path(input) if input else DATA_DIR / "embeddings" / "embedded.jsonl"
    chunks = []
    with in_path.open() as f:
        for line in f:
            if line.strip():
                chunks.append(EmbeddedChunk.model_validate_json(line.strip()))

    count = index_chunks(chunks, vector_db=vector_db)
    console.print(f"[green]Indexed {count} chunks into {vector_db}[/green]")


@app.command(name="ingest-all")
def ingest_all(
    input: str = typer.Option(None, help="Input candidates JSONL path"),
):
    """Run the full ingest pipeline: download → license → third-party → extract → classify → chunk → embed → index."""
    from survivorship_ai.ingest.download import download_and_register
    from survivorship_ai.ingest.license_check import verify_license
    from survivorship_ai.ingest.third_party_scan import scan_third_party
    from survivorship_ai.ingest.pdf_extract import extract_text
    from survivorship_ai.ingest.classify import classify_survivorship
    from survivorship_ai.ingest.chunk import chunk_document
    from survivorship_ai.ingest.dedup import deduplicate_chunks
    from survivorship_ai.ingest.embed import embed_chunks
    from survivorship_ai.ingest.index import index_chunks
    from survivorship_ai.models import IngestMode

    in_path = Path(input) if input else _registry_path("candidates.jsonl")
    records = _read_records(in_path)

    console.print(f"\n[bold]Starting full pipeline for {len(records)} candidates[/bold]\n")

    # Download
    records = [download_and_register(r) for r in track(records, description="1/8 Downloading...")]

    # License check
    records = [verify_license(r) for r in track(records, description="2/8 License check...")]

    # Filter out excluded
    records = [r for r in records if r.ingest_mode != IngestMode.EXCLUDED]
    console.print(f"  {len(records)} records after license filtering")

    # Third-party scan
    records = [scan_third_party(r) for r in track(records, description="3/8 Third-party scan...")]

    # Extract
    extracted = []
    for r in track(records, description="4/8 Extracting text..."):
        updated, _ = extract_text(r)
        extracted.append(updated)
    records = extracted

    # Classify
    records = [classify_survivorship(r) for r in track(records, description="5/8 Classifying...")]

    # Save registry
    _write_records(records, _registry_path("registry.jsonl"))

    # Chunk
    all_chunks = []
    for r in track(records, description="6/8 Chunking..."):
        all_chunks.extend(chunk_document(r.doc_id))
    all_chunks = deduplicate_chunks(all_chunks)
    console.print(f"  {len(all_chunks)} chunks after dedup")

    # Embed
    embedded = embed_chunks(all_chunks)
    console.print(f"  {len(embedded)} chunks embedded")

    # Index
    count = index_chunks(embedded)
    console.print(f"\n[green]Pipeline complete! {count} chunks indexed.[/green]")


@app.command()
def distill(
    source: str = typer.Option("chroma", help="Chunk source: 'chroma' or 'jsonl'"),
    limit: int = typer.Option(100, help="Max chunks to process"),
    batch: str = typer.Option(None, help="Batch prefix filter (ChromaDB only)"),
    input: str = typer.Option(None, help="Path to chunks.jsonl (if source=jsonl)"),
    delay: float = typer.Option(0.5, help="Seconds between LLM calls (rate limit)"),
    fresh: bool = typer.Option(False, help="Overwrite existing knowledge files instead of appending"),
):
    """Distill RAG chunks into curated knowledge objects (exercise/nutrition)."""
    from survivorship_ai.research.distill_knowledge import run_distillation

    console.print(f"\n[bold]Knowledge Distillation[/bold]")
    console.print(f"  Source: {source} | Limit: {limit} | Delay: {delay}s\n")

    counts = run_distillation(
        source=source,
        limit=limit,
        batch_filter=batch,
        chunks_path=Path(input) if input else None,
        delay=delay,
        append=not fresh,
    )

    table = Table(title="Distillation Results")
    table.add_column("Type", style="bold")
    table.add_column("Objects Written", justify="right")
    table.add_row("Exercise", str(counts.get("exercise", 0)))
    table.add_row("Nutrition", str(counts.get("nutrition", 0)))
    table.add_row("Skipped", str(counts.get("skipped", 0)), style="dim")
    console.print(table)

    console.print(f"\n[green]Knowledge objects saved to {DATA_DIR / 'knowledge'}[/green]")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Host"),
    port: int = typer.Option(8000, help="Port"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
):
    """Start the FastAPI server."""
    import uvicorn

    uvicorn.run(
        "survivorship_ai.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    app()
