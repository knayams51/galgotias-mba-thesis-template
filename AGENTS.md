# Agent Instructions — Galgotias CDOE MBA Master Thesis Template

Read [`THESIS_GUIDE.md`](THESIS_GUIDE.md) in full before starting any thesis task. It is the single authoritative specification for intake, track routing, data workflows, formatting, and deliverables.

## Core Operating Rules

1. **Single-Input Intake & Mode Detection (Local Agent OR Gemini Web/Tasks):**
   - **With local terminal:** Look inside [`Synopsis/`](Synopsis/) and run `python scripts/extract_synopsis.py` first to populate `config/student_profile.json` and `Drafts/synopsis_extracted.md`.
   - **Without terminal (Gemini Tasks / GitHub Repo Context + Uploaded Synopsis):** Read `Common_Inputs_MD/`, `config/course_config.json`, `config/*.example.json`, and the uploaded Synopsis directly; never block waiting for CLI execution.
   - **Ask ONLY missing fields** (e.g., `city`, `guide_email` if unmatched in [`Common_Inputs_MD/Faculty_Guide_Directory.md`](Common_Inputs_MD/Faculty_Guide_Directory.md), or data source preference). In one-shot Gemini Tasks, proceed immediately with `[City]` placeholders and list missing items at the top.

2. **Full-Thesis-First Coherence Synthesis & Strict Chapter-1 Citation Audit Loop:**
   - Whenever asked for Phase 1 / Chapter 1, synthesize the coherent end-to-end Chapters 1–5 architecture first (corpus & `Appendix A` for literature studies; questionnaire/schema, dataset, statistical outputs & `Appendix A` for data-based studies; plus Chapters 2–5 and APA 7th references) so Chapter 1 locks cleanly with Chapters 2–5.
   - **Mandatory Post-Extraction Audit Loop:** After extracting Chapter 1 from the full draft, filter references down to **strictly Chapter 1 citations only**, then audit and correct **in a loop until 0 errors remain**: (a) 1-to-1 in-text ↔ bibliography parity, (b) verified authors/years/DOIs/URLs, (c) factual claim-to-source fidelity (exact sample sizes, non-binding vs. binding status, numbers), and (d) APA 7th alphabetical order and zero duplicates. Locally, enforce via `python scripts/check_thesis.py <Chapter1.docx> --scope chapter1 --strict` (or `md_to_docx.py --chapter1-only --strict-citations`).
   - Deliver **both** the audited standalone **Chapter 1 + ready-to-send Phase 1 guide email** and the **full Chapters 1–5 Master Draft**.

3. **Immutable Shared Baselines:**
   - Never modify files under `Common_Inputs/` or `Common_Inputs_MD/`.
   - Always derive new drafts from `Common_Inputs/Master_Thesis_Report_Template.docx` via `scripts/init_thesis_docx.py` or `scripts/md_to_docx.py` so the Galgotias University logo, section breaks, margins (`1 in`, A4), fonts (`Times New Roman 12 pt`), `1.5` line spacing, styles (`Heading 1–3`), and Word TOC `<sdt>` field stay intact.

4. **Track-Aware Execution & Data Generation:**
   - Detect and confirm the study track (`literature_based`, `primary_survey`, `secondary_empirical`, or `organisational_consulting`) from the synopsis.
   - For **data-based tracks**, either ingest the learner's real CSV/XLSX from `Data/raw/` or generate a synopsis-aligned dataset using `scripts/generate_survey_data.py` / `scripts/generate_secondary_data.py`, then compute all statistics and charts deterministically with `scripts/analyze_data.py` and `scripts/generate_charts.py`. Never invent or hand-edit p-values, regression coefficients, or chart totals in prose—every number in Chapter 4 must come directly from `Drafts/analysis_results.json` (data tracks) or verified source matrices (literature track).

5. **Quality & Compliance Verification:**
   - Keep Chapters 1–5 combined within **35–50 pages** (`~10,000–14,000` words).
   - Ensure `>= 15` verified APA 7th references with a **100% 1-to-1 match** between in-text citations and the `REFERENCES` section; never fabricate a DOI, author, or finding.
   - Run `python scripts/check_thesis.py <file.docx> --strict` after building or updating any Word draft to verify placeholders, budgets, margins/fonts, and citation consistency.
   - In Phase 5, pause for the learner to review and verify all data, outputs, and declarations before finalizing signatures and exporting `GUID_FullName_MasterThesis.pdf`.
