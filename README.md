# Galgotias University CDOE MBA — Master Thesis Starter Template

A ready-to-use, template-compliant workspace and automation toolkit for **Galgotias University (CDOE) MBA (Online) — Semester IV Master Thesis** learners across **all specialisations** and **all thesis tracks** (Literature-Based, Primary Survey, Secondary Financial/Macro Data, and Organisational/Consulting Projects).

You only need **one starting input**: **your approved Semester 3 Final Synopsis** (`.docx` or `.pdf`). All common Galgotias CDOE guidelines, Word template styles, milestones, faculty guide directory, statistical analysis scripts, chart generators, and compliance checks are already pre-configured.

---

## Quick Start (Two Ways to Use)

### Option 1: Gemini Tasks / Web Chat (GitHub Repo Context + Synopsis Upload)
No local coding setup needed to draft!
1. In **Gemini**, connect **`knayams51/galgotias-mba-thesis-template`** as GitHub context and attach **only your approved Final Synopsis** (`.docx` or `.pdf`).
2. Paste this **Gemini Tasks Starter Prompt**:
   > *"Read `AGENTS.md`, `THESIS_GUIDE.md`, `config/course_config.json`, and `Common_Inputs_MD/` in the connected GitHub repo, plus my attached Final Synopsis. Follow the Full-Thesis-First Coherence Protocol in Web Mode (no terminal): (1) auto-extract all learner, guide, objective, and methodology details from my synopsis and list only any missing fields (like city), (2) synthesize the coherent end-to-end Chapters 1–5 Master Thesis plan (and for a literature study: verified APA 7th corpus + Appendix A matrix; for a data-based study: Appendix A questionnaire/schema, dataset generation/analysis plan, and Chapter 4 statistical results), (3) extract Chapter 1 (`1.1–1.8`) with Chapter-1-only References and strictly audit & correct it in a loop until there is 100% 1-to-1 citation parity, verified DOIs/authors/years, accurate claim-to-source attribution, and strict APA 7th alphabetical order, and (4) output my ready-to-send Phase 1 Guide Email + audited standalone Chapter 1 first, followed by the complete `md_to_docx.py`-formatted Markdown for Chapters 2–5, Executive Summary, References, and Appendices."*
3. *(Optional Word export)* Save Gemini's full Markdown output to `Drafts/Master_Thesis_Full.md` locally and compile straight into the official CDOE Word template (automatically filtering Chapter-1-only references and running strict citation audit):
   ```bash
   pip install -r requirements.txt
   python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md --chapter1-only --strict-citations --name "Your Name" --guid "GUOLPG24XXXX" --title "Your Thesis Title" --guide "Guide Name" --specialisation "Finance" --city "Your City"
   python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md --strict-citations --name "Your Name" --guid "GUOLPG24XXXX" --title "Your Thesis Title" --guide "Guide Name" --specialisation "Finance" --city "Your City"
   ```

### Option 2: Local AI Coding Agent (Antigravity, Claude Code, Codex, Cursor, Copilot)
1. **Create your own repository** from this template (click **Use this template** on GitHub -> **Create a new repository**, or clone it locally).
2. **Drop your Final Synopsis** (`.docx` or `.pdf`) into [`Synopsis/`](Synopsis/). *Nothing else is required to start.*
3. **Install dependencies & run intake** (or paste the starter prompt below in your AI coding agent):
   ```bash
   pip install -r requirements.txt
   python scripts/extract_synopsis.py
   ```

> **One-Line Local Agent Prompt:**  
> *"Read `AGENTS.md` and `THESIS_GUIDE.md`. Extract my approved synopsis from `Synopsis/`, ask me ONLY for any missing details, synthesize the coherent end-to-end Chapters 1–5 plan (including data generation/analysis or verified literature corpus), generate my custom `THESIS_EXECUTION_PLAN.md`, extract Chapter 1 and run the strict citation audit-and-correction loop (`--strict-citations`), and build both my Phase 1 `Chapter1.docx` (with guide email) and full `MasterThesis.docx`."*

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
| `scripts/md_to_docx.py` | Compile Gemini/Markdown draft into official CDOE `.docx` template | `python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md` |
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
