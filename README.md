# Galgotias University CDOE MBA — Master Thesis Starter Template

A ready-to-use, template-compliant workspace and automation toolkit for **Galgotias University (CDOE) MBA (Online) — Semester IV Master Thesis** learners across **all specialisations** and **all thesis tracks** (Literature-Based, Primary Survey, Secondary Financial/Macro Data, and Organisational/Consulting Projects).

You only need **one starting input**: **your approved Semester 3 Final Synopsis** (`.docx` or `.pdf`). All common Galgotias CDOE guidelines, Word template styles, milestones, faculty guide directory, statistical analysis scripts, chart generators, and compliance checks are already pre-configured.

---

## Quick Start (3 Steps)

1. **Create your own repository** from this template (click **Use this template** on GitHub -> **Create a new repository**, or clone it locally).
2. **Drop your Final Synopsis** (`.docx` or `.pdf`) into [`Synopsis/`](Synopsis/). *Nothing else is required to start.*
3. **Install dependencies & run intake** (or open this folder in your AI coding assistant—Antigravity, Claude Code, Codex, Cursor, or GitHub Copilot—and paste the starter prompt below):
   ```bash
   pip install -r requirements.txt
   python scripts/extract_synopsis.py
   ```

### One-Line Starter Prompt for Any AI Assistant
> *"Read `AGENTS.md` and `THESIS_GUIDE.md`. Extract my approved synopsis from `Synopsis/`, ask me ONLY for any missing details (such as city or data-track preference), generate my custom `THESIS_EXECUTION_PLAN.md`, initialize my Word thesis file from the official template, and guide me phase-by-phase through submission and viva prep."*

---

## What Is Included vs. What You Provide

| Component | Included in Template? | Location | Notes |
| --- | --- | --- | --- |
| **Course Rules, Grading & Deadlines** | Yes (Shared Baseline) | [`Common_Inputs/`](Common_Inputs/), [`Common_Inputs_MD/`](Common_Inputs_MD/) | Official CDOE Semester IV LMS course instructions (`CIE 30% + SEE 70%`, `<15%` plagiarism, viva rules). |
| **Official Word Report Template** | Yes (Shared Baseline) | [`Common_Inputs/Master_Thesis_Report_Template.docx`](Common_Inputs/Master_Thesis_Report_Template.docx) | Unmodified Galgotias CDOE `.docx` with logo, Times New Roman 12 pt, 1.5 spacing, A4 1-in margins, and Word TOC field. |
| **Faculty Guide Directory** | Yes (Sanitized) | [`Common_Inputs_MD/Faculty_Guide_Directory.md`](Common_Inputs_MD/Faculty_Guide_Directory.md) | 20 official faculty guide email IDs and mandatory subject line rules (no student PII included). |
| **Batch & Milestone Config** | Yes (Editable) | [`config/course_config.json`](config/course_config.json) | Pre-filled with **Batch Jan 2024–2025 (Dec 2026 / Jan 2027)**. Future batches only edit this JSON file. |
| **Your Final Synopsis** | **You provide this** | [`Synopsis/`](Synopsis/) | Drop your `.docx` or `.pdf` synopsis here to auto-populate Name, GUID, Title, Guide, Objectives, RQs/Hypotheses & Track. |
| **Dataset (for Data-Based Tracks)** | Optional / Generated | [`Data/`](Data/), [`scripts/`](scripts/) | Bring your own `.csv`/`.xlsx` in `Data/raw/` **OR** generate synopsis-aligned survey/empirical datasets via `scripts/`. |

---

## Supported Thesis Tracks

The workflow adapts automatically to whatever methodology your approved Synopsis specifies:

1. **Literature-Based / Systematic Synthesis**
   - PRISMA-adapted screening funnel, `25–35` scholarly + `5–8` regulatory verified APA 7th corpus, Evidence Extraction Matrix (`Appendix A`), thematic synthesis, and corpus charts.
2. **Primary Survey / Questionnaire Study (Data-Based)**
   - Builds an objective-mapped Likert Questionnaire (`Appendix A`), supports **real CSV/XLSX import** OR **schema-driven survey data generation** (`scripts/generate_survey_data.py`), computes **Cronbach's alpha, demographics, correlations, t-tests, ANOVA, Chi-square, and OLS regression** (`scripts/analyze_data.py`), and renders 300-DPI charts (`scripts/generate_charts.py`).
3. **Secondary Quantitative / Financial / Macro Study (Data-Based)**
   - Supports real CSV/XLSX financial data, live **World Bank indicator fetching**, or schema-driven empirical panels (`scripts/generate_secondary_data.py`) + statistical testing & charting.
4. **Organisational / Workplace / Consulting Project**
   - Combines firm-level diagnostic metrics with `Appendix C` permission workflow and a consulting action matrix in Chapter 5.

---

## Repository Structure

```text
├── Common_Inputs/            # Official CDOE PDF & DOCX template (read-only)
├── Common_Inputs_MD/         # Machine-readable baselines + sanitized 20-guide directory
├── config/                   # Batch dates/rules + example survey & secondary schemas
├── Synopsis/                 # Drop ONLY your approved Final Synopsis (.docx / .pdf) here
├── Data/
│   ├── raw/                  # Optional real survey CSVs or financial datasets
│   └── processed/            # Clean datasets + data_dictionary.md consumed by analysis
├── Drafts/
│   └── Figures/              # Generated 300-DPI charts, extraction matrices, summaries
├── scripts/                  # CLI tools for extraction, data generation, stats, charts, DOCX & QA
├── THESIS_GUIDE.md           # Full 7-phase, 4-track canonical thesis execution SOP
├── AGENTS.md                 # Instructions for AI coding assistants (also CLAUDE.md / Copilot)
└── requirements.txt
```

---

## Key Scripts Reference

| Script | Purpose | Example Command |
| --- | --- | --- |
| `scripts/extract_synopsis.py` | Parse `.docx`/`.pdf` synopsis, match guide email, detect track | `python scripts/extract_synopsis.py` |
| `scripts/init_thesis_docx.py` | Initialize `GUID_FullName_MasterThesis.docx` from official template | `python scripts/init_thesis_docx.py` |
| `scripts/generate_survey_data.py` | Generate realistic Likert + demographic dataset from schema | `python scripts/generate_survey_data.py --schema config/survey_schema.json` |
| `scripts/generate_secondary_data.py` | Fetch World Bank data, normalize raw CSV, or generate panel dataset | `python scripts/generate_secondary_data.py --schema config/secondary_schema.json` |
| `scripts/analyze_data.py` | Compute Cronbach's alpha, descriptives, correlations, ANOVA, t-test, OLS | `python scripts/analyze_data.py --input Data/processed/survey_responses.csv --schema config/survey_schema.json` |
| `scripts/generate_charts.py` | Render publication-clean 300-DPI PNG figures for Chapter 4 | `python scripts/generate_charts.py --mode survey --results Drafts/analysis_results.json` |
| `scripts/check_thesis.py` | Audit placeholders, Ch 1–5 word budget, fonts/margins & APA citation match | `python scripts/check_thesis.py GUOLPG24XXXX_Name_MasterThesis.docx` |

---

## Submission & Assessment Summary (`config/course_config.json`)

- **Length:** `35–50` pages (`~10,000–14,000` words) across Chapters 1–5 (Times New Roman 12 pt, 1.5 spacing, A4, 1-inch margins).
- **References:** `>= 15` credible sources in **APA 7th edition** (100% in-text to bibliography match).
- **Plagiarism & Final File:** `< 15%` similarity (attach summary as `Appendix B`); human verification and e-signatures on `Declaration`, `Originality and AI Use Declaration`, and `Certificate from the Guide`; single PDF uploaded to LMS as `GUID_FullName_MasterThesis.pdf`.
- **Grading:** `Final Marks = (CIE/100 × 0.30) + (SEE/100 × 0.70)` (minimum `15/50` in CIE, `15/50` in Viva, and `40/100` overall).
