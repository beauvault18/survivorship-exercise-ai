"""Ingest web-sourced text content into the pipeline.

Bypasses download/extract steps by writing text directly to the extracted
directory, then appends registry records to extracted.jsonl so that
classify → chunk → embed → index can process them.

Usage:
    python scripts/ingest_web_content.py --content-dir data/web_content/

The content directory should contain one .txt file per "document", named
by doc_id (e.g., cscs_chapter_01.txt).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from survivorship_ai.config import DATA_DIR
from survivorship_ai.models import (
    RegistryRecord,
    LicenseStatus,
    IngestMode,
    ProcessingStatus,
)

# ── CSCS Chapter metadata ──────────────────────────────────────────────
CSCS_CHAPTERS = {
    "cscs_chapter_01": {
        "title": "CSCS Chapter 1: Structure and Function of Body Systems",
        "topics": "musculoskeletal, neuromuscular, cardiovascular, respiratory systems",
    },
    "cscs_chapter_02": {
        "title": "CSCS Chapter 2: Biomechanics of Resistance Exercise",
        "topics": "levers, force-velocity, torque, joint mechanics, muscle actions",
    },
    "cscs_chapter_03": {
        "title": "CSCS Chapter 3: Bioenergetics of Exercise and Training",
        "topics": "phosphagen, glycolytic, oxidative energy systems, metabolism, substrates",
    },
    "cscs_chapter_04": {
        "title": "CSCS Chapter 4: Endocrine Responses to Resistance Exercise",
        "topics": "hormones, testosterone, GH, cortisol, insulin, endocrine adaptations",
    },
    "cscs_chapter_05": {
        "title": "CSCS Chapter 5: Adaptations to Anaerobic Training Programs",
        "topics": "neural adaptations, hypertrophy, fiber type, strength gains, power",
    },
    "cscs_chapter_06": {
        "title": "CSCS Chapter 6: Adaptations to Aerobic Endurance Training Programs",
        "topics": "VO2max, cardiac output, mitochondrial density, lactate threshold",
    },
    "cscs_chapter_07": {
        "title": "CSCS Chapter 7: Age- and Sex-Related Differences and Their Implications for Resistance Exercise",
        "topics": "youth training, aging, hormonal differences, special populations",
    },
    "cscs_chapter_08": {
        "title": "CSCS Chapter 8: Psychology of Athletic Preparation and Performance",
        "topics": "motivation, goal setting, imagery, arousal, anxiety, self-efficacy",
    },
    "cscs_chapter_09": {
        "title": "CSCS Chapter 9: Basic Nutrition Factors in Health",
        "topics": "macronutrients, micronutrients, hydration, energy balance, dietary guidelines",
    },
    "cscs_chapter_10": {
        "title": "CSCS Chapter 10: Nutrition Strategies for Maximizing Performance",
        "topics": "pre/post workout nutrition, protein timing, carb loading, supplements",
    },
    "cscs_chapter_11": {
        "title": "CSCS Chapter 11: Performance-Enhancing Substances and Methods",
        "topics": "anabolic steroids, stimulants, blood doping, banned substances, testing",
    },
    "cscs_chapter_12": {
        "title": "CSCS Chapter 12: Principles of Test Selection and Administration",
        "topics": "validity, reliability, test protocols, norms, assessment principles",
    },
    "cscs_chapter_13": {
        "title": "CSCS Chapter 13: Administration, Scoring, and Interpretation of Selected Tests",
        "topics": "1RM testing, Wingate, vertical jump, agility tests, body composition",
    },
    "cscs_chapter_14": {
        "title": "CSCS Chapter 14: Warm-Up and Flexibility Training",
        "topics": "static/dynamic stretching, PNF, warm-up protocols, ROM, injury prevention",
    },
    "cscs_chapter_15": {
        "title": "CSCS Chapter 15: Exercise Technique for Free Weight and Machine Exercises",
        "topics": "squat, bench press, deadlift, power clean, exercise form, spotting",
    },
    "cscs_chapter_16": {
        "title": "CSCS Chapter 16: Exercise Technique for Alternative Modes and Nontraditional Implement Training",
        "topics": "kettlebells, bands, suspension training, bodyweight exercises, unconventional tools",
    },
    "cscs_chapter_17": {
        "title": "CSCS Chapter 17: Program Design for Resistance Training",
        "topics": "needs analysis, exercise selection, load, volume, rest periods, frequency",
    },
    "cscs_chapter_18": {
        "title": "CSCS Chapter 18: Program Design for Plyometric Training",
        "topics": "stretch-shortening cycle, plyometric drills, depth jumps, intensity, progression",
    },
    "cscs_chapter_19": {
        "title": "CSCS Chapter 19: Program Design for Speed, Agility, and Speed Endurance",
        "topics": "sprint mechanics, acceleration, deceleration, COD, agility drills",
    },
    "cscs_chapter_20": {
        "title": "CSCS Chapter 20: Program Design for Aerobic Endurance Training",
        "topics": "aerobic programming, FITT, heart rate zones, interval training, long slow distance",
    },
    "cscs_chapter_21": {
        "title": "CSCS Chapter 21: Periodization",
        "topics": "linear, undulating, block periodization, macrocycle, mesocycle, microcycle, peaking",
    },
    "cscs_chapter_22": {
        "title": "CSCS Chapter 22: Rehabilitation and Reconditioning Strategies",
        "topics": "injury rehab, return to play, tissue healing, therapeutic exercise, progression",
    },
    "cscs_chapter_23": {
        "title": "CSCS Chapter 23: Facility Design, Layout, and Organization",
        "topics": "gym layout, equipment spacing, safety, flooring, ventilation, capacity",
    },
    "cscs_chapter_24": {
        "title": "CSCS Chapter 24: Legal Issues and Insurance",
        "topics": "liability, waivers, standard of care, negligence, risk management",
    },
}


def create_cscs_record(doc_id: str, meta: dict) -> RegistryRecord:
    """Create a RegistryRecord for a CSCS web-sourced chapter."""
    chapter_num = doc_id.replace("cscs_chapter_", "")
    return RegistryRecord(
        doc_id=doc_id,
        title=meta["title"],
        authors=["PTPioneer.com (CSCS Study Guide)"],
        org="PTPioneer.com",
        date="2025-01-01",
        url=f"https://www.ptpioneer.com/cscs-chapter-{int(chapter_num)}/",
        download_url=f"https://www.ptpioneer.com/cscs-chapter-{int(chapter_num)}/",
        license="Web content (educational fair use)",
        license_url="https://www.ptpioneer.com/",
        license_status=LicenseStatus.AMBIGUOUS,
        cancer_types=["general"],
        doc_type="web_study_guide",
        source_repo_id="cscs_web",
        ingest_mode=IngestMode.RAG_ONLY,
        processing_status=ProcessingStatus.EXTRACTED,
    )


def ingest_web_content(content_dir: Path) -> None:
    """Save web content text files to extracted dirs and create registry records."""
    content_dir = Path(content_dir)
    if not content_dir.exists():
        print(f"Content directory not found: {content_dir}")
        return

    extracted_jsonl = DATA_DIR / "registry" / "extracted.jsonl"

    # Read existing records
    existing_ids = set()
    existing_records = []
    if extracted_jsonl.exists():
        with extracted_jsonl.open() as f:
            for line in f:
                line = line.strip()
                if line:
                    rec = RegistryRecord.model_validate_json(line)
                    existing_ids.add(rec.doc_id)
                    existing_records.append(rec)

    new_records = []
    for txt_file in sorted(content_dir.glob("*.txt")):
        doc_id = txt_file.stem
        text = txt_file.read_text(encoding="utf-8")

        if not text.strip():
            print(f"  SKIP (empty): {doc_id}")
            continue

        # Save to extracted directory
        extracted_dir = DATA_DIR / "extracted" / doc_id
        extracted_dir.mkdir(parents=True, exist_ok=True)
        page_file = extracted_dir / "page_0001.txt"
        page_file.write_text(text, encoding="utf-8")
        print(f"  Saved {len(text):,} chars → {page_file}")

        # Create registry record
        if doc_id in CSCS_CHAPTERS:
            record = create_cscs_record(doc_id, CSCS_CHAPTERS[doc_id])
        else:
            record = RegistryRecord(
                doc_id=doc_id,
                title=doc_id.replace("_", " ").title(),
                authors=["Unknown"],
                org="Web source",
                date="2025-01-01",
                url="",
                download_url="",
                license="Unknown",
                license_url="",
                license_status=LicenseStatus.AMBIGUOUS,
                cancer_types=["general"],
                doc_type="web_content",
                source_repo_id="web",
                ingest_mode=IngestMode.RAG_ONLY,
                processing_status=ProcessingStatus.EXTRACTED,
            )

        if doc_id not in existing_ids:
            new_records.append(record)
            existing_ids.add(doc_id)
        else:
            print(f"  UPDATE (exists): {doc_id}")

    # Append new records to extracted.jsonl
    all_records = existing_records + new_records
    with extracted_jsonl.open("w") as f:
        for rec in all_records:
            f.write(rec.model_dump_json() + "\n")

    print(f"\nAdded {len(new_records)} new records to {extracted_jsonl}")
    print(f"Total records in extracted.jsonl: {len(all_records)}")
    print("\nNext step: run classify → chunk → embed → index")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ingest web content into RAG pipeline")
    parser.add_argument(
        "--content-dir",
        default=str(DATA_DIR / "web_content"),
        help="Directory containing .txt files (one per doc_id)",
    )
    args = parser.parse_args()
    ingest_web_content(Path(args.content_dir))
