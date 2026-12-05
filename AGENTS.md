# Agent Instructions — Galgotias CDOE MBA Master Thesis Template

Read [`THESIS_GUIDE.md`](THESIS_GUIDE.md) in full before starting any thesis task. It is the single authoritative specification for intake, track routing, data workflows, formatting, and deliverables.

## Core Operating Rules

1. **Single-Input Intake (Synopsis Only):**
   - Look inside [`Synopsis/`](Synopsis/) for the learner's `.docx` or `.pdf` synopsis.
   - Run `python scripts/extract_synopsis.py` first to populate `config/student_profile.json` and `Drafts/synopsis_extracted.md`.
   - **Only ask the learner for fields genuinely missing** from `config/student_profile.json` (e.g., `city` for declarations, `guide_email` if unmatched in [`Common_Inputs_MD/Faculty_Guide_Directory.md`](Common_Inputs_MD/Faculty_Guide_Directory.md), weekly slot, and data-track choice if the synopsis proposes an empirical/survey study). Never ask the learner to re-type details already present in their synopsis.

2. **Immutable Shared Baselines:**
   - Never modify files under `Common_Inputs/` or `Common_Inputs_MD/`.
   - Always derive new drafts from `Common_Inputs/Master_Thesis_Report_Template.docx` via `scripts/init_thesis_docx.py` so the Galgotias University logo, section breaks, margins (`1 in`, A4), fonts (`Times New Roman 12 pt`), `1.5` line spacing, styles (`Heading 1–3`), and Word TOC `<sdt>` field stay intact.

3. **Track-Aware Execution & Data Generation:**
   - Detect and confirm the study track (`literature_based`, `primary_survey`, `secondary_empirical`, or `organisational_consulting`) from the synopsis.
   - For **data-based tracks**, either ingest the learner's real CSV/XLSX from `Data/raw/` or generate a synopsis-aligned dataset using `scripts/generate_survey_data.py` / `scripts/generate_secondary_data.py`, then compute all statistics and charts deterministically with `scripts/analyze_data.py` and `scripts/generate_charts.py`. Never invent or hand-edit p-values, regression coefficients, or chart totals in prose—every number in Chapter 4 must come directly from `Drafts/analysis_results.json` (data tracks) or verified source matrices (literature track).

4. **Quality & Compliance Verification:**
   - Keep Chapters 1–5 combined within **35–50 pages** (`~10,000–14,000` words).
   - Ensure `>= 15` verified APA 7th references with a **100% 1-to-1 match** between in-text citations and the `REFERENCES` section; never fabricate a DOI, author, or finding.
   - Run `python scripts/check_thesis.py <file.docx>` after building or updating any Word draft to verify placeholders, budgets, margins/fonts, and citation consistency.
   - In Phase 5, pause for the learner to review and verify all data, outputs, and declarations before finalizing signatures and exporting `GUID_FullName_MasterThesis.pdf`.
