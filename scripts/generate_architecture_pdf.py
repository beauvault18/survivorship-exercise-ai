"""Generate the Rebuilt To Inspire Technical Architecture PDF."""

from fpdf import FPDF
import os


class ArchitecturePDF(FPDF):
    """Custom PDF with header/footer branding."""

    def header(self):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "Rebuilt To Inspire  |  Technical Architecture Overview", align="R")
        self.ln(4)
        self.set_draw_color(0, 102, 204)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(130, 130, 130)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(0, 70, 150)
        self.ln(4)
        self.cell(0, 9, title)
        self.ln(3)
        self.set_draw_color(0, 102, 204)
        self.set_line_width(0.3)
        self.line(10, self.get_y(), 120, self.get_y())
        self.ln(5)

    def subsection_title(self, title):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(40, 40, 40)
        self.ln(2)
        self.cell(0, 7, title)
        self.ln(7)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, text)
        self.ln(2)

    def bullet(self, text, indent=15):
        x = self.get_x()
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.set_x(indent)
        self.cell(5, 5.5, chr(149))
        self.multi_cell(0, 5.5, text)
        self.ln(1)

    def bold_bullet(self, bold_part, rest, indent=15):
        self.set_x(indent)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.cell(5, 5.5, chr(149))
        self.set_font("Helvetica", "B", 10)
        self.write(5.5, bold_part)
        self.set_font("Helvetica", "", 10)
        self.write(5.5, rest)
        self.ln(6.5)

    def code_block(self, text):
        self.set_font("Courier", "", 8)
        self.set_fill_color(240, 240, 245)
        self.set_text_color(30, 30, 30)
        lines = text.split("\n")
        x_start = self.get_x() + 5
        # Background rect
        block_height = len(lines) * 4.2 + 4
        if self.get_y() + block_height > 270:
            self.add_page()
        y_start = self.get_y()
        self.rect(12, y_start, 186, block_height, "F")
        self.ln(2)
        for line in lines:
            self.set_x(14)
            self.cell(0, 4.2, line)
            self.ln(4.2)
        self.ln(4)

    def table_row(self, cells, widths, bold=False, fill=False):
        self.set_font("Helvetica", "B" if bold else "", 9)
        if fill:
            self.set_fill_color(230, 240, 255)
        self.set_text_color(30, 30, 30)
        max_h = 5.5
        # Calculate row height based on content
        row_heights = []
        for i, cell in enumerate(cells):
            n_lines = max(1, len(self.multi_cell(widths[i], 5.5, cell, split_only=True)))
            row_heights.append(n_lines * 5.5)
        row_h = max(row_heights)

        x_start = self.get_x()
        y_start = self.get_y()

        if y_start + row_h > 270:
            self.add_page()
            y_start = self.get_y()

        for i, cell in enumerate(cells):
            x = x_start + sum(widths[:i])
            self.set_xy(x, y_start)
            self.set_font("Helvetica", "B" if bold else "", 9)
            if fill:
                self.rect(x, y_start, widths[i], row_h, "F")
            self.set_draw_color(180, 180, 180)
            self.rect(x, y_start, widths[i], row_h, "D")
            self.set_xy(x + 1.5, y_start + 1)
            self.multi_cell(widths[i] - 3, 5, cell)

        self.set_y(y_start + row_h)


def build_pdf():
    pdf = ArchitecturePDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # ======================================================================
    # COVER PAGE
    # ======================================================================
    pdf.add_page()
    pdf.ln(50)
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(0, 70, 150)
    pdf.cell(0, 15, "Rebuilt To Inspire", align="C")
    pdf.ln(18)
    pdf.set_font("Helvetica", "", 16)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 10, "Technical Architecture Overview", align="C")
    pdf.ln(30)
    pdf.set_draw_color(0, 102, 204)
    pdf.set_line_width(0.8)
    pdf.line(60, pdf.get_y(), 150, pdf.get_y())
    pdf.ln(15)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 7, "RAG-Powered Educational Wellness Platform", align="C")
    pdf.ln(7)
    pdf.cell(0, 7, "for Cancer Survivors", align="C")
    pdf.ln(25)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, "779 Research Documents  |  22,405 Indexed Chunks  |  6 Cancer Types", align="C")
    pdf.ln(6)
    pdf.cell(0, 6, "102 Automated Tests  |  8-Section Compliance Layer", align="C")
    pdf.ln(30)
    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 6, "February 2026", align="C")

    # ======================================================================
    # 1. WHAT IT IS
    # ======================================================================
    pdf.add_page()
    pdf.section_title("1. What It Is")
    pdf.body_text(
        "Rebuilt To Inspire is a RAG-powered (Retrieval-Augmented Generation) wellness platform "
        "for cancer survivors. It generates personalized exercise plans, nutrition plans, and "
        "mental health journaling reflections  -- all grounded in open-access research and "
        "constrained by deterministic safety gates."
    )

    pdf.section_title("2. Who It Serves")
    pdf.body_text(
        "Cancer survivors across 6 types: breast, colorectal, prostate, lung, thyroid, and "
        "testicular. The target users are people in survivorship phase (post-treatment) who want "
        "structured, evidence-informed guidance for returning to physical activity, improving "
        "nutrition, and processing their experience emotionally."
    )

    pdf.section_title("3. Why It Exists")
    pdf.body_text(
        "There is no affordable, personalized tool that combines cancer-specific exercise science, "
        "nutrition guidance, and mental health support into one platform. Oncologists don't have time "
        "to write custom fitness plans. Personal trainers aren't trained in post-chemo neuropathy or "
        "post-RPLND core restrictions. This fills that gap as an educational wellness tool (not a "
        "medical device)."
    )

    # ======================================================================
    # 2. SYSTEM ARCHITECTURE
    # ======================================================================
    pdf.add_page()
    pdf.section_title("4. System Architecture")

    pdf.code_block(
        "FRONTEND (Next.js + TypeScript + Tailwind + shadcn/ui)\n"
        "  Supabase Auth -> Dashboard -> Questionnaires -> Plans\n"
        "           |\n"
        "           | POST /plan, /nutrition-plan, /journal/reflect\n"
        "           v\n"
        "BACKEND (FastAPI + Python 3.13)\n"
        "  +---------------+  +----------+  +-----------------+\n"
        "  | Safety Gate   |->| FITT     |->| RAG Retrieval   |\n"
        "  | (deterministic|  | Baseline |  | (ChromaDB +     |\n"
        "  |  rule engine) |  | (rule    |  |  license filter) |\n"
        "  +-------+-------+  +----+-----+  +-------+---------+\n"
        "          |               |                 |\n"
        "          v               v                 v\n"
        "  +----------------------------------------------+\n"
        "  |       Constrained LLM Generation              |\n"
        "  | (System prompt + safety + FITT + evidence)    |\n"
        "  +----------------------------------------------+\n"
        "                       |\n"
        "                       v\n"
        "  +----------------------------------------------+\n"
        "  |       Compliance Layer (S1-S8)                |\n"
        "  |  - Mandatory disclaimer injection             |\n"
        "  |  - Banned phrase checking                     |\n"
        "  |  - Audit logging                              |\n"
        "  +----------------------------------------------+\n"
        "           |\n"
        "           v\n"
        "RAG CORPUS (ChromaDB)\n"
        "  22,405 chunks from 779 documents\n"
        "  479 exercise/fitness + 300 nutrition papers\n"
        "  All open-access (CC-BY, CC0, US Gov)\n"
        "  Embedded with all-MiniLM-L6-v2 (local, on-device)"
    )

    # ======================================================================
    # 3. THE THREE ENDPOINTS
    # ======================================================================
    pdf.add_page()
    pdf.section_title("5. The Three Endpoints")

    pdf.subsection_title("5.1  POST /plan   --  Exercise Plan Generation")
    pdf.body_text("Pipeline (4 deterministic steps + 1 LLM step):")

    pdf.bold_bullet("1. Safety Gate (safety.py)  -- ",
        "Pure rule engine, no ML. Evaluates questionnaire for halt conditions "
        "(bone metastases, severe pain, cardiac issues, etc.). Per-cancer rules: lymphedema for "
        "breast, ostomy for colorectal, ADT effects for prostate, dyspnea for lung, RPLND "
        "restrictions for testicular. Outputs: can_auto_plan boolean, safety flags, referral "
        "triggers, intensity caps, excluded modalities, stop rules. If can_auto_plan=False, the "
        "LLM only generates low-risk movement guidance.")

    pdf.bold_bullet("2. FITT Baseline (fitt.py)  -- ",
        "Deterministic algorithm generating starting exercise parameters (Frequency, Intensity, "
        "Time, Type) based on questionnaire answers and safety results. The LLM is constrained "
        "to these bounds  -- it cannot exceed them.")

    pdf.bold_bullet("3. RAG Retrieval (rag.py)  -- ",
        "Builds a semantic query from the questionnaire (cancer type + symptoms + treatments + "
        "activity level), searches ChromaDB via cosine similarity, returns top-k evidence snippets. "
        "License filter (S1 compliance): snippets with unverified/missing licenses are excluded "
        "before they reach the LLM.")

    pdf.bold_bullet("4. Constrained LLM Generation  -- ",
        "System prompt contains: identity/scope rules, RAG compliance (no verbatim, 20-word limit, "
        "synthesize), marketing language control, clinical safety rules, halt conditions, output JSON "
        "schema. The LLM receives the questionnaire, safety assessment, FITT baseline, and evidence "
        "snippets. It generates a structured weekly plan citing specific snippet IDs.")

    pdf.bold_bullet("5. Post-processing  -- ",
        "Server-side: merges deterministic safety flags into LLM output (so they cannot be omitted), "
        "injects mandatory disclaimer, checks for banned marketing phrases.")

    pdf.subsection_title("5.2  POST /nutrition-plan   --  Nutrition Plan Generation")
    pdf.body_text(
        "Similar structure but no RAG retrieval (nutrition knowledge is in the system prompt, "
        "informed by the 300 nutrition papers in the corpus). Questionnaire includes: cancer type, "
        "treatment phase, medications, allergies, digestive issues, cooking skill, budget, and "
        "optionally the user's exercise schedule (for calorie/macro alignment). Has its own halt "
        "conditions (severe malnutrition, renal failure, uncontrolled diabetes)."
    )

    pdf.subsection_title("5.3  POST /journal/reflect   --  Mental Health Journaling")
    pdf.body_text(
        "Lightest endpoint. User writes a journal entry with emotional tags, LLM generates a 2-4 "
        "sentence compassionate reflection. No RAG, no safety gate (no exercise/nutrition risk). "
        "Has crisis detection  -- if self-harm/suicidal ideation is detected, response includes "
        "988 Suicide & Crisis Lifeline. Mandatory mental health disclaimer appended server-side."
    )

    # ======================================================================
    # 4. DATA PIPELINE
    # ======================================================================
    pdf.add_page()
    pdf.section_title("6. The Data Pipeline")
    pdf.body_text("How research papers become queryable evidence:")

    pdf.code_block(
        "seed_registry.py (779 RegistryRecords)\n"
        "        |\n"
        "        v\n"
        "    download    -> PDFs saved to data/pdfs/\n"
        "        |\n"
        "        v\n"
        "  license-check -> Verify CC-BY/CC0/public domain\n"
        "        |\n"
        "        v\n"
        "third-party-scan -> Flag docs with embedded copyrighted content\n"
        "        |\n"
        "        v\n"
        "     extract    -> PDF -> plain text (PyMuPDF + OCR fallback)\n"
        "        |\n"
        "        v\n"
        "    classify    -> Survivorship relevance scoring\n"
        "        |\n"
        "        v\n"
        "      chunk     -> Sliding window chunking + dedup (MD5)\n"
        "        |\n"
        "        v\n"
        "      embed     -> all-MiniLM-L6-v2 (local, Apple Silicon MPS)\n"
        "        |\n"
        "        v\n"
        "      index     -> ChromaDB upsert (persistent on-disk)"
    )

    pdf.body_text(
        "Each step is a separate CLI command (survivorship-ai download, survivorship-ai extract, "
        "etc.) and can be run incrementally with --batch PREFIX to process only specific document "
        "batches. The --append flag on the chunk command enables incremental deduplication against "
        "the existing corpus without reprocessing everything."
    )

    # ======================================================================
    # 5. COMPLIANCE LAYER
    # ======================================================================
    pdf.add_page()
    pdf.section_title("7. Compliance Layer (compliance.py)")
    pdf.body_text(
        "Centralized module implementing 8 sections of the Master Compliance Oversight Prompt:"
    )

    widths = [18, 55, 117]
    pdf.table_row(["Section", "What It Does", "Where Enforced"], widths, bold=True, fill=True)
    pdf.table_row(["S1", "License & Attribution Integrity  -- Only CC-BY/CC0/public domain sources reach the LLM",
                    "rag.py  -- is_license_verified() filter on every retrieval"], widths)
    pdf.table_row(["S2", "RAG Output Similarity Protection  -- No >20 consecutive matching words from any source",
                    "System prompts (LLM instruction-level enforcement)"], widths)
    pdf.table_row(["S3", "Medical Scope Containment  -- Never diagnose, prescribe, treat, cure, or predict recurrence",
                    "safety.py (deterministic halt) + system prompts"], widths)
    pdf.table_row(["S4", "Marketing Language Control  -- 11 banned phrases, 5 approved framings, runtime check",
                    "System prompts + check_banned_phrases() in API post-processing"], widths)
    pdf.table_row(["S5", "Data Privacy & Sensitivity  -- No PII in logs/embeddings, health data confidential",
                    "Architectural (no user data stored in vectors or logs)"], widths)
    pdf.table_row(["S6", "Audit & Traceability  -- Safety gate triggers logged with timestamp, category, rule, action",
                    "log_safety_gate_event() called in safety.py on every trigger"], widths)
    pdf.table_row(["S7", "Disclosure Requirement  -- Mandatory disclaimer on every response",
                    "API post-processing (server-side injection, cannot be omitted by LLM)"], widths)
    pdf.table_row(["S8", "Investor-Safe Positioning  -- Educational wellness software identity enforced",
                    "System prompts + prohibited positioning list in compliance.py"], widths)

    pdf.ln(6)
    pdf.subsection_title("Defense in Depth")
    pdf.body_text("Compliance is enforced at 3 independent layers:")
    pdf.bold_bullet("Layer 1: Prompt-level  -- ", "LLM is instructed not to generate non-compliant content.")
    pdf.bold_bullet("Layer 2: Deterministic pre-processing  -- ", "Safety gate blocks high-risk cases before the LLM runs.")
    pdf.bold_bullet("Layer 3: Server-side post-processing  -- ", "Disclaimers injected, banned phrases flagged, safety flags merged regardless of LLM output.")

    # ======================================================================
    # 6. SAFETY GATE DETAIL
    # ======================================================================
    pdf.add_page()
    pdf.section_title("8. Safety Gate Detail")
    pdf.body_text(
        "The safety gate is a two-layer deterministic rule engine that runs BEFORE any LLM generation. "
        "It implements the ACS (American Cancer Society) pre-exercise screening model."
    )

    pdf.subsection_title("Layer 1: Universal Screening")
    pdf.bullet("Bone metastases -> auto-plan disabled, referral required")
    pdf.bullet("Heart or lung disease -> medical clearance required, intensity capped at RPE 3-4")
    pdf.bullet("Moderate/severe lymphedema -> compression garments required, gradual progression")
    pdf.bullet("Severe fatigue -> sessions limited to 10-15 min, RPE-guided")
    pdf.bullet("Severe pain -> referral to care team before exercise")
    pdf.bullet("Severe neuropathy -> balance training emphasis, exclude unsupported exercises")
    pdf.bullet("Severe balance issues -> fall risk assessment, seated/supported exercises")
    pdf.bullet("No clinician clearance -> conservative parameters, clearance recommended")
    pdf.bullet("< 3 months post-treatment -> very gradual progression, delayed effects monitoring")

    pdf.subsection_title("Layer 2: Cancer-Specific Rules")

    pdf.bold_bullet("Breast: ", "Post-mastectomy/lumpectomy ROM, lymphedema arm-side monitoring, aromatase inhibitor joint management, bone density concerns.")
    pdf.bold_bullet("Colorectal: ", "Ostomy precautions (no heavy Valsalva, stoma protection), post-colectomy hernia risk, musculoskeletal AE monitoring per trial data.")
    pdf.bold_bullet("Prostate: ", "ADT sarcopenia/osteoporosis/metabolic syndrome, pelvic floor exercises for incontinence, fall risk in older patients with balance issues.")
    pdf.bold_bullet("Lung: ", "Reduced pulmonary reserve, dyspnea-guided intensity (modified Borg scale), SpO2 monitoring, interval training tolerance, breathing exercises, post-surgical capacity adjustments.")
    pdf.bold_bullet("Thyroid: ", "Fatigue-based symptom pacing, post-thyroidectomy neck ROM restrictions, levothyroxine medication timing.")
    pdf.bold_bullet("Testicular: ", "Post-RPLND core/abdominal restrictions, cisplatin-induced neuropathy, cardiovascular late effects from platinum chemo, testosterone deficiency (muscle preservation, bone density), Raynaud's phenomenon monitoring.")

    # ======================================================================
    # 7. TECH STACK
    # ======================================================================
    pdf.add_page()
    pdf.section_title("9. Tech Stack")

    widths2 = [55, 135]
    pdf.table_row(["Component", "Technology"], widths2, bold=True, fill=True)
    pdf.table_row(["Frontend", "Next.js 16+ (App Router), TypeScript, Tailwind CSS, shadcn/ui"], widths2)
    pdf.table_row(["Authentication", "Supabase (email/password)"], widths2)
    pdf.table_row(["Backend API", "FastAPI (Python 3.13)"], widths2)
    pdf.table_row(["Vector Database", "ChromaDB (persistent, on-disk)"], widths2)
    pdf.table_row(["Embeddings", "sentence-transformers/all-MiniLM-L6-v2 (local, MPS-accelerated)"], widths2)
    pdf.table_row(["LLM", "Claude API (constrained generation with structured JSON output)"], widths2)
    pdf.table_row(["CLI", "Typer + Rich (pipeline management)"], widths2)
    pdf.table_row(["Data Models", "Pydantic v2 (strict validation, JSON serialization)"], widths2)
    pdf.table_row(["Tests", "pytest (102 tests  -- safety gate, FITT, pipeline, schema, classifier)"], widths2)

    # ======================================================================
    # 8. KEY NUMBERS
    # ======================================================================
    pdf.ln(8)
    pdf.section_title("10. Key Numbers")

    pdf.bold_bullet("779 documents ", "in the corpus (479 exercise + 300 nutrition)")
    pdf.bold_bullet("22,405 chunks ", "indexed in ChromaDB")
    pdf.bold_bullet("6 cancer types ", "with per-type safety rules, FITT adjustments, and nutritional guidelines")
    pdf.bold_bullet("102 tests ", "passing (42 safety/FITT, 60 pipeline/schema/classifier)")
    pdf.bold_bullet("476/479 ", "PDF documents have verified permissive licenses")
    pdf.bold_bullet("All embeddings run locally ", " -- no patient data sent to external embedding services")
    pdf.bold_bullet("3 API endpoints ", " -- exercise plan, nutrition plan, journal reflection")
    pdf.bold_bullet("8-section compliance layer ", " -- license integrity, similarity protection, medical scope, marketing control, privacy, audit trail, disclosure, positioning")

    # ======================================================================
    # 9. FILE STRUCTURE
    # ======================================================================
    pdf.add_page()
    pdf.section_title("11. Key File Map")

    pdf.code_block(
        "survivorship-exercise-ai/\n"
        "  src/survivorship_ai/\n"
        "    api/\n"
        "      main.py              # FastAPI app, 3 endpoints, post-processing\n"
        "      deps.py              # LLM client dependency injection\n"
        "    planner/\n"
        "      questionnaire.py     # Pydantic questionnaire schema (6 cancer types)\n"
        "      safety.py            # Deterministic safety gate (2-layer rule engine)\n"
        "      fitt.py              # FITT baseline generator (deterministic)\n"
        "      rag.py               # ChromaDB retrieval + license filtering\n"
        "      prompts.py           # Exercise system prompt + compliance rules\n"
        "      nutrition_prompts.py # Nutrition system prompt + compliance rules\n"
        "      mental_health_prompts.py  # Journal reflection prompt\n"
        "    ingest/\n"
        "      download.py          # PDF downloader (PMC OA API, MDPI CDN)\n"
        "      license_check.py     # License verification (URL + metadata)\n"
        "      third_party_scan.py  # Third-party content risk scanner\n"
        "      pdf_extract.py       # PDF -> text (PyMuPDF + OCR fallback)\n"
        "      classify.py          # Survivorship relevance scorer\n"
        "      chunk.py             # Sliding window chunker\n"
        "      dedup.py             # Exact + fuzzy (Jaccard) deduplication\n"
        "      embed.py             # Sentence-transformer embeddings\n"
        "      index.py             # ChromaDB indexing\n"
        "    compliance.py          # Centralized compliance constants (S1-S8)\n"
        "    models.py              # Pydantic models (RegistryRecord, Chunk, etc.)\n"
        "    config.py              # Settings and paths\n"
        "    cli.py                 # Typer CLI (pipeline commands)\n"
        "  scripts/\n"
        "    seed_registry.py       # 779 RegistryRecord entries\n"
        "    fetch_batch8.py        # NCBI E-utilities fetcher (exercise)\n"
        "    fetch_batch9_nutrition.py  # NCBI E-utilities fetcher (nutrition)\n"
        "  tests/\n"
        "    test_safety_gate.py    # 42 safety + FITT tests\n"
        "    test_pipeline_integration.py\n"
        "    test_registry_schema.py\n"
        "    test_license_check.py\n"
        "    test_survivorship_classifier.py\n"
        "    test_third_party_scan.py"
    )

    # ======================================================================
    # 10. MANDATORY DISCLAIMER
    # ======================================================================
    pdf.ln(6)
    pdf.section_title("12. Mandatory Disclosure (S7)")
    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.multi_cell(0, 5.5,
        "Every user-facing output from this platform ends with:\n\n"
        "\"This program is AI-generated for educational purposes only and is not medical advice. "
        "Consult your oncologist or licensed healthcare provider before beginning any exercise or "
        "nutrition program.\""
    )

    return pdf


if __name__ == "__main__":
    pdf = build_pdf()
    output_path = os.path.expanduser("~/Desktop/Rebuilt_To_Inspire_Technical_Architecture.pdf")
    pdf.output(output_path)
    print(f"PDF saved to: {output_path}")
