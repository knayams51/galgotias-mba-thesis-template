"""Extract learner, guide, objectives, RQs/hypotheses, and track from a Synopsis (.docx or .pdf)."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import docx
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    clean_name_for_filename,
    get_repo_root,
    lookup_guide_email,
    save_json,
)


def find_synopsis_file(synopsis_dir: Path, explicit_path: str | None = None) -> Path:
    """Locate the learner's .docx or .pdf synopsis inside Synopsis/."""
    if explicit_path:
        target = Path(explicit_path)
        if not target.exists():
            raise FileNotFoundError(f"Synopsis file not found: {target}")
        return target

    candidates = [
        p
        for p in sorted(synopsis_dir.iterdir())
        if p.is_file() and p.suffix.lower() in {".docx", ".pdf"} and not p.name.startswith("~$")
    ]
    if not candidates:
        raise FileNotFoundError(
            f"No .docx or .pdf synopsis found in {synopsis_dir}. Drop your approved Synopsis there first."
        )
    return candidates[0]


def read_docx_content(path: Path) -> tuple[list[str], list[list[list[str]]]]:
    """Extract ordered paragraphs and table rows from a DOCX file."""
    document = docx.Document(str(path))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    tables: list[list[list[str]]] = []
    for table in document.tables:
        rows = [[cell.text.strip().replace("\n", " ") for cell in row.cells] for row in table.rows]
        if rows:
            tables.append(rows)
    return paragraphs, tables


def read_pdf_content(path: Path) -> tuple[list[str], list[list[list[str]]]]:
    """Extract text lines from a PDF synopsis."""
    reader = PdfReader(str(path))
    lines: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if line:
                lines.append(line)
    return lines, []


def _extract_kv_from_sources(paragraphs: list[str], tables: list[list[list[str]]]) -> dict[str, str]:
    """Collect key-value metadata from table cells and colon-delimited lines."""
    kv: dict[str, str] = {}
    for table in tables:
        for row in table:
            if len(row) >= 2:
                k = row[0].rstrip(":").strip().lower()
                v = row[1].strip()
                if k and v and k not in kv:
                    kv[k] = v
    for line in paragraphs:
        if ":" in line:
            left, right = line.split(":", 1)
            if 2 <= len(left.strip()) <= 45 and right.strip():
                k = left.strip().lower()
                if k not in kv:
                    kv[k] = right.strip()
    return kv


def _pick_kv(kv: dict[str, str], keys: list[str]) -> str:
    """Return the first non-empty matching value for candidate key substrings."""
    for target in keys:
        for k, v in kv.items():
            if target in k and v and "[" not in v:
                return v
    return ""


def _extract_section_block(lines: list[str], heading_regex: str) -> str:
    """Grab text following a section heading until the next SECTION heading."""
    capturing = False
    buf: list[str] = []
    sec_re = re.compile(r"^(SECTION\s+\d+|CHAPTER\s+\d+|\d+\.\s+[A-Z ]{4,})", re.IGNORECASE)
    start_re = re.compile(heading_regex, re.IGNORECASE)
    for line in lines:
        if start_re.search(line):
            capturing = True
            continue
        if capturing:
            if sec_re.match(line):
                break
            buf.append(line)
    return "\n".join(buf).strip()


def detect_thesis_track(full_text: str) -> tuple[str, str]:
    """Infer the most likely thesis track from synopsis terminology."""
    text = full_text.lower()
    survey_hits = sum(
        kw in text
        for kw in [
            "questionnaire",
            "likert",
            "primary data",
            "google form",
            "cronbach",
            "respondents",
            "survey",
            "sample size",
        ]
    )
    lit_hits = sum(
        kw in text
        for kw in [
            "literature-based",
            "literature based",
            "secondary literature",
            "systematic review",
            "thematic synthesis",
            "no primary",
            "conceptual synthesis",
        ]
    )
    sec_emp_hits = sum(
        kw in text
        for kw in [
            "annual report",
            "balance sheet",
            "stock",
            "nifty",
            "bse",
            "nse",
            "time series",
            "panel data",
            "financial ratios",
            "rbi",
            "world bank",
            "regression on secondary",
        ]
    )
    org_hits = sum(
        kw in text
        for kw in [
            "organisational study",
            "organizational study",
            "workplace study",
            "consulting project",
            "case organisation",
            "problem-solving project",
        ]
    )

    scores = {
        "literature_based": lit_hits * 2,
        "primary_survey": survey_hits,
        "secondary_empirical": sec_emp_hits,
        "organisational_consulting": org_hits * 2,
    }
    best_track = max(scores, key=lambda k: scores[k])
    if scores[best_track] == 0:
        return "primary_survey", "Defaulted (methodology signals neutral; please confirm with learner)"
    reasons = [f"{k}={v}" for k, v in scores.items() if v > 0]
    return best_track, f"Detected from synopsis keywords ({', '.join(reasons)})"


def extract_profile(synopsis_path: Path, repo_root: Path) -> tuple[dict[str, Any], str]:
    """Parse synopsis file and return structured profile dict plus raw markdown extract."""
    if synopsis_path.suffix.lower() == ".docx":
        paragraphs, tables = read_docx_content(synopsis_path)
    else:
        paragraphs, tables = read_pdf_content(synopsis_path)

    full_text = "\n".join(paragraphs)
    kv = _extract_kv_from_sources(paragraphs, tables)

    guid_match = re.search(r"\b(GUOL[A-Z0-9]{4,})\b", full_text)
    guid = _pick_kv(kv, ["enrolment", "enrollment", "guid"]) or (guid_match.group(1) if guid_match else "")
    full_name = _pick_kv(kv, ["learner name", "student name", "submitted by", "full name", "name"])
    specialisation = _pick_kv(kv, ["specialisation", "specialization"])
    guide_raw = _pick_kv(kv, ["faculty guide", "allocated guide", "guide"])
    learner_email = _pick_kv(kv, ["learner email", "email"])
    contact = _pick_kv(kv, ["contact", "phone", "mobile"])

    title = _extract_section_block(paragraphs, r"SECTION\s*1\b|TITLE\s+OF\s+RESEARCH")
    if not title:
        title = _pick_kv(kv, ["title of research", "thesis title", "title"])
    title = title.splitlines()[0].strip() if title else ""

    canonical_guide, guide_email = lookup_guide_email(guide_raw, repo_root)

    # Extract objectives from tables or numbered O1/O2/O3 lines
    objectives: list[str] = []
    for table in tables:
        header = " ".join(table[0]).lower()
        if "objective" in header:
            for row in table[1:]:
                stmt = " ".join(row[1:]).strip() if len(row) > 1 else row[0]
                if stmt:
                    objectives.append(stmt)
    if not objectives:
        obj_block = _extract_section_block(paragraphs, r"SECTION\s*4\b|RESEARCH\s+OBJECTIVES")
        for line in obj_block.splitlines():
            if re.match(r"^(O\d+|\d+[\.\)])\s+", line) or len(line) > 25:
                objectives.append(re.sub(r"^(O\d+|\d+[\.\)])\s*", "", line).strip())

    # Extract RQs / hypotheses
    rqs_hypotheses: list[str] = []
    for table in tables:
        header = " ".join(table[0]).lower()
        if "question" in header or "hypothes" in header:
            for row in table[1:]:
                rqs_hypotheses.append(" | ".join(c for c in row if c))
    if not rqs_hypotheses:
        rq_block = _extract_section_block(paragraphs, r"SECTION\s*5\b|RESEARCH\s+QUESTIONS|HYPOTHESES")
        for line in rq_block.splitlines():
            if line.strip():
                rqs_hypotheses.append(line.strip())

    track, track_reason = detect_thesis_track(
        full_text + "\n" + "\n".join(" | ".join(r) for t in tables for r in t)
    )

    missing_fields: list[str] = ["city"]
    if not full_name:
        missing_fields.append("full_name")
    if not guid:
        missing_fields.append("guid")
    if not title:
        missing_fields.append("thesis_title")
    if not specialisation or specialisation.upper() == "MBA":
        missing_fields.append("specialisation")
    if not canonical_guide:
        missing_fields.append("guide_name")
    if not guide_email:
        missing_fields.append("guide_email")

    clean_name = clean_name_for_filename(full_name) if full_name else "LearnerName"
    profile: dict[str, Any] = {
        "synopsis_source": str(synopsis_path.relative_to(repo_root)),
        "full_name": full_name or "[MISSING - ASK LEARNER]",
        "guid": guid or "[MISSING - ASK LEARNER]",
        "specialisation": specialisation or "[MISSING - ASK LEARNER]",
        "thesis_title": title or "[MISSING - ASK LEARNER]",
        "thesis_track": track,
        "track_detection_note": track_reason,
        "guide_name": canonical_guide or "[MISSING - ASK LEARNER]",
        "guide_designation": "Assistant Professor",
        "guide_email": guide_email or "[MISSING - ASK LEARNER]",
        "learner_email": learner_email or "",
        "contact_number": contact or "",
        "city": "[MISSING - ASK LEARNER]",
        "working_docx_filename": f"{guid or 'GUOLPG24XXXX'}_{clean_name}_MasterThesis.docx",
        "final_pdf_filename": f"{guid or 'GUOLPG24XXXX'}_{clean_name}_MasterThesis.pdf",
        "objectives": objectives,
        "research_questions_and_hypotheses": rqs_hypotheses,
        "missing_fields_to_ask_learner": missing_fields,
    }

    md_lines = [
        "# Extracted Synopsis Summary",
        "",
        f"- **Source File:** `{profile['synopsis_source']}`",
        f"- **Learner Name:** {profile['full_name']}",
        f"- **GUID:** `{profile['guid']}`",
        f"- **Specialisation:** {profile['specialisation']}",
        f"- **Thesis Title:** {profile['thesis_title']}",
        f"- **Detected Thesis Track:** `{profile['thesis_track']}` *({profile['track_detection_note']})*",
        f"- **Faculty Guide:** {profile['guide_name']} ({profile['guide_email'] or 'email missing'})",
        f"- **Target Output File:** `{profile['final_pdf_filename']}`",
        "",
        "## Missing Fields to Ask Learner (Ask ONLY These)",
        "",
    ]
    for field in missing_fields:
        md_lines.append(f"- `{field}`")
    if track in {"primary_survey", "secondary_empirical", "organisational_consulting"}:
        md_lines.append("- `data_source_choice` (import real CSV/XLSX in `Data/raw/` OR generate synopsis-aligned dataset via `scripts/`)")

    md_lines.extend(["", "## Extracted Objectives", ""])
    for idx, obj in enumerate(objectives, 1):
        md_lines.append(f"{idx}. {obj}")

    md_lines.extend(["", "## Extracted Research Questions / Hypotheses", ""])
    for item in rqs_hypotheses:
        md_lines.append(f"- {item}")

    md_lines.extend(["", "## Full Synopsis Text (Reference Extract)", "", "```text", full_text[:12000], "```", ""])
    return profile, "\n".join(md_lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract learner metadata and thesis structure from Synopsis/.")
    parser.add_argument("--input", help="Optional explicit path to a .docx or .pdf synopsis.")
    args = parser.parse_args()

    repo_root = get_repo_root()
    synopsis_path = find_synopsis_file(repo_root / "Synopsis", args.input)
    profile, markdown_summary = extract_profile(synopsis_path, repo_root)

    profile_out = repo_root / "config" / "student_profile.json"
    md_out = repo_root / "Drafts" / "synopsis_extracted.md"
    save_json(profile_out, profile)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.write_text(markdown_summary, encoding="utf-8")

    print(f"Extracted synopsis: {synopsis_path.name}")
    print(f"Detected track    : {profile['thesis_track']} ({profile['track_detection_note']})")
    print(f"Profile saved     : {profile_out}")
    print(f"Summary saved     : {md_out}")
    print(f"Ask learner only  : {', '.join(profile['missing_fields_to_ask_learner'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
