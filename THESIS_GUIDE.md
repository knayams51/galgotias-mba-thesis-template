# Galgotias University CDOE MBA — Master Thesis Execution Guide (All Tracks)

This document is the canonical workflow and technical playbook for preparing a **Semester IV Master Thesis** at **Centre for Distance and Online Education (CDOE), Galgotias University**, starting from **only the learner's Final Approved Synopsis**.

---

## 0. Execution Modes & Synopsis-Only Intake

This repository supports **two seamless execution modes** starting from **only the learner's Final Approved Synopsis** (`.docx` or `.pdf`):

- **Mode A — Local Coding Agent (Shell Available: Antigravity, Claude Code, Codex, Cursor, Copilot):**
  Drop the synopsis into [`Synopsis/`](Synopsis/), run `scripts/*.py` directly, and generate `.csv`, `.png`, and formatted `.docx` files locally.
- **Mode B — Gemini Tasks / Web Chat (GitHub Repo Context + Uploaded Synopsis, No Local Terminal):**
  Read [`config/course_config.json`](config/course_config.json), [`Common_Inputs_MD/`](Common_Inputs_MD/), [`config/`](config/) schemas, and the uploaded Synopsis directly—**do not stop or fail because no local shell is attached**. Produce complete, `scripts/md_to_docx.py`-compatible Markdown (plus sandbox Python/CSV calculations where available) that the learner can submit directly or convert into official CDOE Word `.docx` files locally in one command (`python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md`).

### 0.1 Full-Thesis-First Coherence Protocol (Even When Asked for "Chapter 1")

Whenever the learner asks for **Chapter 1** (or asks to prepare the thesis end-to-end from their Synopsis):

1. **Synthesize the Full End-to-End Architecture First:** Before drafting Chapter 1 (`1.1–1.8`), design and lock the coherent end-to-end Chapters 1–5 blueprint so every objective, research question/hypothesis, scope boundary, and chapter summary in Chapter 1 matches Chapters 2–5 exactly:
   - **Literature-Based Track:** Build and verify the `25–35` scholarly + `5–8` regulatory corpus (using live search / DOI verification; never invent references), `Appendix A` Evidence Extraction Matrix, thematic Chapter 2 (`2.2.1–2.2.k`), Chapter 3 PRISMA-adapted methodology, Chapter 4 corpus synthesis & tables, Chapter 5 findings/recommendations, and APA 7th references.
   - **Data-Based Track (Primary Survey / Secondary Empirical / Consulting):** Design the objective-mapped Questionnaire or Secondary Variable Schema (`Appendix A`), ingest raw data or generate/calculate a synopsis-aligned dataset (`Data/processed/` locally, or sandbox Python / deterministic structured tables in Gemini web mode), run reliability (`Cronbach's alpha`), descriptives, correlations, ANOVA/t-test/Chi-square/OLS regression for Chapter 4, and align Chapter 5 findings and recommendations directly to those computed numbers.
2. **Extract Chapter 1 & Run Strict Citation Audit-and-Correction Loop (Mandatory Gate):**
   After synthesizing the coherent Chapters 1–5 master draft, **extract Chapter 1 (`1.1–1.8`)** for Phase 1 submission and execute a strict audit-and-fix loop before releasing it:
   - **Step A — Chapter-1-Only Reference Filtering:** Filter the master bibliography so the standalone Chapter 1 deliverable includes **strictly and only** the references actually cited in Chapter 1 (never leave uncited Chapters 2–5 references inside Chapter 1). Locally, `scripts/md_to_docx.py --chapter1-only` performs this filtering automatically.
   - **Step B — 5-Point Strict Citation Audit (Loop Until Zero Errors):**
     1. **1-to-1 Parity:** Every `(Author, Year)` and `Author (Year)` in Chapter 1 matches one entry in Chapter 1 References, and every entry in Chapter 1 References is cited at least once in Chapter 1.
     2. **Metadata Verification:** Cross-verify exact author spelling, initials, publication year, journal/issuer, volume/issue/pages, and live DOI/URL for every cited source (via live search or consulted source files; never cite unverified references or template placeholders).
     3. **Claim-to-Source Attribution Accuracy:** Verify every quantitative claim, sample size, jurisdiction, and regulatory status (e.g., non-binding guide vs. exposure draft vs. binding rule) attributed to a citation in Chapter 1 directly against the consulted source—correct any overclaim, conflation, or misattribution.
     4. **APA 7th Formatting & Alphabetical Order:** Enforce strict alphabetical bibliography sorting, `&` inside parenthetical vs. `and` in narrative text, proper `et al.` formatting, and zero duplicate entries.
     5. **Repeat Until Clean:** Correct every discrepancy across both `Master_Thesis_Full` and `Chapter 1`, then re-run `python scripts/check_thesis.py <Chapter1.docx> --scope chapter1 --strict` (or re-verify the full parity & attribution table in Gemini Web Mode) in a loop until **0 errors remain**.
3. **Deliver Both Phase 1 (Chapter 1) and the Full Master Draft:**
   - **In Mode A (Local Agent):** Produce **both** `<GUID>_<Name>_Chapter1.docx` (strictly audited standalone Phase 1 deliverable + `Drafts/Guide_Email_Phase1.md`) **and** `<GUID>_<Name>_MasterThesis.docx` (complete Chapters 1–5 working draft) plus `Drafts/Master_Thesis_Full.md`.
   - **In Mode B (Gemini Tasks / Web Chat):** After running the 5-point strict citation audit-and-correction loop internally (reporting a brief audit summary confirming `0` unmatched/uncited references and verified attributions), output using the exact top-level headings `# EXECUTIVE SUMMARY`, `# CHAPTER 1: INTRODUCTION`, `# CHAPTER 2: LITERATURE REVIEW`, `# CHAPTER 3: RESEARCH METHODOLOGY`, `# CHAPTER 4: DATA ANALYSIS AND RESULTS`, `# CHAPTER 5: FINDINGS, CONCLUSION AND RECOMMENDATIONS`, `# REFERENCES`, and `# APPENDICES` so `scripts/md_to_docx.py` can compile it cleanly. Start immediately with **(a) Extracted Intake Profile & Any Missing Personal Fields** (using `[City]` etc. as non-blocking placeholders), **(b) Ready-to-Send Phase 1 Guide Email**, **(c) Audited Standalone Chapter 1 (`1.1–1.8` + Chapter-1-Only APA References)**, and **(d) Complete Chapters 2–5 + Executive Summary + Full References + Appendix A** (if chat output limits prevent emitting all 10,000–14,000 words in one message, emit `(a)–(c)` + full Chapters 2–5 blueprint in Message 1, and label `"Continue Part 2 (Chapters 2–3 & Appendix A)"` / `"Continue Part 3 (Chapters 4–5, Executive Summary & References)"` cleanly with zero truncation).

### 0.2 Intake Steps (Extract First, Ask Only Missing Fields)

1. **Read Shared University Baselines (Read-Only):**
   - [`config/course_config.json`](config/course_config.json) — Batch, dates, deadlines, formatting rules, CIE/SEE weights.
   - [`Common_Inputs_MD/Course_Master_Thesis_Final_Phase.md`](Common_Inputs_MD/Course_Master_Thesis_Final_Phase.md) — Official LMS course rules & viva-voce rules.
   - [`Common_Inputs_MD/Master_Thesis_Report_Template.md`](Common_Inputs_MD/Master_Thesis_Report_Template.md) — Exact 9 template rules, prelims, chapter skeleton, and tables.
   - [`Common_Inputs_MD/Faculty_Guide_Directory.md`](Common_Inputs_MD/Faculty_Guide_Directory.md) — 20 CDOE faculty guide email IDs and mandatory email subject convention.

2. **Extract Synopsis Metadata:**
   - *Mode A (Terminal):* Run `python scripts/extract_synopsis.py` on [`Synopsis/`](Synopsis/) to populate `Drafts/synopsis_extracted.md` and `config/student_profile.json`.
   - *Mode B (Web/Gemini):* Parse the uploaded Synopsis directly to extract Full Name, GUID, Specialisation, Title, Guide Name (match email in `Faculty_Guide_Directory.md`), Objectives, RQs/Hypotheses, and Methodology Track.

3. **Ask ONLY Missing Fields (Single Concise Intake Prompt — Never Block One-Shot Synthesis):**
   Never re-ask anything already found in the synopsis. List or ask only genuinely missing items:
   - `city` (for the Declaration signature block, e.g., `New Delhi`, `Bengaluru`, `Ranchi`)
   - `guide_name` / `guide_email` (only if absent from the synopsis and unmatched in `Faculty_Guide_Directory.md`)
   - `thesis_track` confirmation (`literature_based`, `primary_survey`, `secondary_empirical`, or `organisational_consulting`)
   - **If Data-Based:** Ask whether the learner has raw data (`Data/raw/`) or wants a synopsis-aligned dataset generated via `scripts/generate_survey_data.py` / `scripts/generate_secondary_data.py` (when running in Gemini one-shot mode, proceed immediately with a synopsis-aligned schema/dataset and flag it for learner review).

4. **Generate Execution Plan & Word File (Mode A / Post-Gemini Local Conversion):**
   Create `THESIS_EXECUTION_PLAN.md` anchored to `config/course_config.json`, then run:
   ```bash
   python scripts/init_thesis_docx.py
   # Or, if compiling from Gemini/Markdown output (with strict citation audit gate):
   python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md --chapter1-only --strict-citations
   python scripts/md_to_docx.py --input Drafts/Master_Thesis_Full.md --strict-citations
   ```

---

## 1. Track Selection & Data Pipeline

Choose the track that matches the approved Synopsis methodology (and Chapter 4 expectations):

### Track A: Literature-Based / Systematic Synthesis
- **When to use:** Secondary conceptual/systematic/meta-synthesis study reviewing academic papers & regulatory reports.
- **Data Collection Tool (`Appendix A`):** Systematic Literature Search Protocol & Evidence Extraction Matrix (databases, Boolean strings, publication window, inclusion/exclusion rules, PRISMA-adapted screening counts, structured extraction table).
- **Source Target:** `25–35` peer-reviewed scholarly papers + `5–8` authoritative regulatory/industry reports (exceeding the CDOE `>=15` minimum). Verify every reference 1-to-1 before citing.
- **Chapter 4 Structure:** `4.2` Corpus Profile (`Table 4.1` + `Figure 4.1`), `4.3–4.5` Objective-by-Objective Evidence Synthesis with comparison matrices and charts, **omit `4.6 Summary of Hypothesis Testing`** and **omit `Appendix C`**.

### Track B: Primary Survey / Quantitative Questionnaire Study
- **When to use:** Descriptive, exploratory, or causal study collecting respondent perceptions (e.g., 5-point Likert scales, demographics, consumer/employee/manager surveys).
- **Data Collection Tool (`Appendix A`):** Build a complete, objective-mapped structured Questionnaire (Section A: Demographics; Sections B–D: multi-item 5-point Likert constructs mapped 1-to-1 to Objectives & Hypotheses).
- **Dataset Preparation:**
  - *Option B1 (Real Survey Data):* Place exported Google Forms / survey `.csv` or `.xlsx` in `Data/raw/` and normalize into `Data/processed/survey_responses.csv`.
  - *Option B2 (Generate Survey Dataset):* Author a synopsis-specific schema at `config/survey_schema.json` (using [`config/survey_schema.example.json`](config/survey_schema.example.json) as reference) defining demographics, multi-item constructs, item prompts, target sample size (`N`), group effects, and hypotheses (`H01`–`H0k`), then run:
    ```bash
    python scripts/generate_survey_data.py --schema config/survey_schema.json
    ```
    This creates `Data/processed/survey_responses.csv`, `Data/processed/survey_responses.xlsx`, and `Data/processed/data_dictionary.md`.
- **Statistical Analysis & Visuals:**
  - Create `config/analysis_spec.json` (or let `analyze_data.py` read `config/survey_schema.json`) and run:
    ```bash
    python scripts/analyze_data.py --input Data/processed/survey_responses.csv --schema config/survey_schema.json
    python scripts/generate_charts.py --mode survey --results Drafts/analysis_results.json
    ```
  - Outputs Cronbach's alpha reliability (`Section 3.5`), respondent demographics (`Table 4.1`), construct descriptives, Pearson correlations, t-tests / one-way ANOVA / Chi-square / OLS multiple regression, `Table 4.x: Summary of hypothesis testing` (`Section 4.6`), and `Figure 4.1+` PNG charts.

### Track C: Secondary Quantitative / Financial / Macro Data Study
- **When to use:** Finance, Economics, Operations, or Marketing analytics using company financials, market returns, ratios, macro indicators, or public datasets.
- **Dataset Preparation:**
  - *Option C1 (Real CSV / World Bank API):* Place real financial/panel CSVs in `Data/raw/` or fetch live World Bank indicators via:
    ```bash
    python scripts/generate_secondary_data.py --worldbank-indicator NY.GDP.MKTP.KD.ZG --countries IND,USA,CHN --years 2015:2025
    ```
  - *Option C2 (Schema-Driven Secondary Panel):* Customize `config/secondary_schema.json` (from [`config/secondary_schema.example.json`](config/secondary_schema.example.json)) and run:
    ```bash
    python scripts/generate_secondary_data.py --schema config/secondary_schema.json
    ```
- **Statistical Analysis & Visuals:**
  ```bash
  python scripts/analyze_data.py --input Data/processed/secondary_data.csv --schema config/secondary_schema.json
  python scripts/generate_charts.py --mode secondary --results Drafts/analysis_results.json
  ```
- **Appendix A:** Secondary Data Extraction Sheet & Variable Definitions (formulae, units, period, source databases).

### Track D: Organisational / Workplace or Consulting Problem-Solving Project
- **When to use:** In-depth diagnosis of a problem inside one organisation (often the learner's employer) with an implementation action plan.
- **Dataset & Appendices:** Supports either Track B (internal employee/customer survey) or Track C (operational/KPI/cost dataset), plus **`Appendix C: Organisation Permission Letter`** (disguise firm name in `1.2` if requested).
- **Chapter 5 Focus:** Consulting-grade action plan in `5.3` (`Recommendation | Owner | Timeline | Resource Need | Expected KPI Impact | Linked Finding`).

---

## 2. Seven-Phase Execution Schedule & Deliverables

Read exact milestone dates from [`config/course_config.json`](config/course_config.json).

| Phase | Milestone Anchor | Core Deliverables | Channel |
| --- | --- | --- | --- |
| **Phase 0** | Orientation + within 2 days | `config/student_profile.json`, `THESIS_EXECUTION_PLAN.md`, initialized `GUID_FullName_MasterThesis.docx`, kickoff email to guide (`Master Thesis Final – <GUID> – <Name>`) | Email to Guide |
| **Phase 1** | Week 1 Saturday (`phase_1_chapter_1_deadline`) | Topic re-confirmed + **Chapter 1 (`1.1–1.8`, 6–7 pages / ~1,700–2,000 words)** + standalone `GUID_FullName_Chapter1.docx` | Email to Guide |
| **Phase 2** | Week 2 Saturday (`phase_2_chapters_2_3_tool_deadline`) | **Chapter 2 (`11–13` pages)** + **Chapter 3 (`6–7` pages)** + **`Appendix A`** (Questionnaire or Literature/Data Extraction Tool) | Email to Guide |
| **Phase 3** | Week 3 Saturday (`phase_3_chapter_4_deadline`) | Data collection/generation/extraction + `analyze_data.py` + `generate_charts.py` + **Chapter 4 (`11–13` pages)** | Email to Guide |
| **Phase 4** | Week 4 Saturday (`phase_4_chapter_5_complete_draft_deadline`) | **Chapter 5 (`6–8` pages)** + APA 7th References + **Executive Summary (`300–500` words, written last)** + TOC/Lists update + `check_thesis.py` audit | Email to Guide |
| **Phase 5** | `phase_5_certificate_plagiarism_deadline` & `phase_5_final_lms_deadline` | Plagiarism check (`<15%`, attach as `Appendix B`); human verification & review of all data/analysis/findings; 1-page `Certificate from the Guide` PDF e-signed by guide; learner e-signs `Declaration` & `Originality and AI Use Declaration`; final PDF `GUID_FullName_MasterThesis.pdf` uploaded | Guide Email + **LMS Upload** |
| **Phase 6** | `phase_6_viva_start_date` onwards | Viva deck (`<=10 slides`, `<=10 min` presentation), government photo ID check, 20-min recorded online viva (`70%` SEE weight) | Online Viva Panel |

---

## 3. Non-Negotiable Formatting & Assessment Rules

### Formatting Fidelity (Official CDOE Template)
1. **File Name:** `GUID_FullName_MasterThesis.docx` / `.pdf` (no spaces in `FullName`, e.g., `GUOLPG24XXXX_RahulSharma_MasterThesis.pdf`).
2. **Page Setup:** **A4**, **1-inch margins** all around, **Times New Roman 12 pt**, **1.5 line spacing**. Add subsections only with Word `Heading 2` / `Heading 3` styles. Never add decorative colored boxes.
3. **Page 1 Cleanup:** `scripts/init_thesis_docx.py` automatically deletes the template's `"HOW TO USE THIS TEMPLATE"` box while preserving the Galgotias University logo on the Cover Page.
4. **Length Budget (Chapters 1–5 combined, excluding prelims & appendices):** **35–50 pages** (~**10,000–14,000 words**). Target **40–46 pages** (~11,500–13,500 words) for margin safety:
   - Ch 1: `6–7` pages (`1,700–2,000` words)
   - Ch 2: `11–13` pages (`3,200–3,800` words)
   - Ch 3: `6–7` pages (`1,700–2,000` words)
   - Ch 4: `11–13` pages (`3,200–3,800` words)
   - Ch 5: `6–8` pages (`1,800–2,200` words)
5. **Tables & Figures:**
   - Number sequentially by chapter (`Table 2.1`, `Figure 2.1`, `Table 3.1`, `Table 4.1`, `Figure 4.1`).
   - **Table titles go ABOVE** the table; **Figure titles go BELOW** the figure, with `Source: ...` underneath both.
   - Follow every table/chart with a concise plain-business-language `Interpretation:` paragraph.
6. **Executive Summary:** `300–500` words, **written last**, **zero citations, tables, or figures**, plus `3–5` keywords.
7. **References:** At least `15` credible sources (aim for `25–40`), **APA 7th edition**, alphabetical order, hanging indent, **100% 1-to-1 match** between in-text citations and Reference list. Delete the 3 sample references from the template.
8. **Preliminary Lists & TOC:** Populate `List of Tables`, `List of Figures`, and `List of Abbreviations`, then update the Word TOC (`Right-click -> Update Field -> Update entire table`) before final PDF export.
9. **Verification & Declarations:** Run `python scripts/check_thesis.py <docx_path>` before Phase 5. After the learner reviews and verifies all data, tables, charts, and findings, complete the plagiarism check (`<15%`, Appendix B), obtain the guide's e-signed `Certificate from the Guide`, sign both learner declarations (`Declaration` & `Originality and AI Use Declaration`), and export the final single PDF.

### CIE & SEE Grading Formula
- **CIE (50 marks, Guide):** 5 components at 10 marks each (`Problem Identification`, `Literature Review with Applicability`, `Experimental Methodology`, `Result Analysis`, `Conclusion and Findings`) — corresponding 1-to-1 with Chapters 1–5.
- **SEE (50 marks, Two-Faculty Panel):** `Viva-voce and Presentation`.
- **Final Score:** $\text{Final} = (\text{CIE}_{/100} \times 0.30) + (\text{SEE}_{/100} \times 0.70)$.
- **Pass Criteria:** Must clear **all three**: `>= 15/50` in CIE, `>= 15/50` in Viva, and `>= 40/100` overall.
