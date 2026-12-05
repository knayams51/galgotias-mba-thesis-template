"""Initialize the working DOCX thesis (and optional Chapter 1 draft) from the official CDOE template."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import docx
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import clean_name_for_filename, get_repo_root, load_json  # noqa: E402


def _replace_in_paragraph(paragraph: docx.text.paragraph.Paragraph, replacements: dict[str, str]) -> None:
    """Replace placeholder strings across runs while preserving run formatting."""
    text = paragraph.text
    updated = text
    for old, new in replacements.items():
        if old in updated:
            updated = updated.replace(old, new)
    if updated == text:
        return

    # Replace cleanly inside runs when exact substring is inside one run; otherwise consolidate
    replaced_via_runs = False
    for run in paragraph.runs:
        for old, new in replacements.items():
            if old in run.text:
                run.text = run.text.replace(old, new)
                replaced_via_runs = True
    if not replaced_via_runs or any(old in paragraph.text for old in replacements):
        if paragraph.runs:
            first = paragraph.runs[0]
            first.text = updated
            for extra in paragraph.runs[1:]:
                extra.text = ""
        else:
            paragraph.text = updated


def _replace_in_table(table: docx.table.Table, replacements: dict[str, str]) -> None:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                _replace_in_paragraph(p, replacements)


def remove_instruction_box(document: docx.Document) -> None:
    """Delete the Page 1 'HOW TO USE THIS TEMPLATE' table while keeping the logo paragraph intact."""
    body = document.element.body
    children = list(body)
    if len(children) >= 2 and children[1].tag.endswith("tbl"):
        tbl_text = "".join(children[1].itertext())
        if "HOW TO USE THIS TEMPLATE" in tbl_text:
            body.remove(children[1])
            if children[0].tag.endswith("p") and not "".join(children[0].itertext()).strip():
                body.remove(children[0])


def build_replacements(profile: dict[str, Any], course: dict[str, Any]) -> dict[str, str]:
    """Build exact placeholder replacements mapped from student_profile.json and course_config.json."""
    title = profile.get("thesis_title", "[Title of the Thesis]")
    full_name = profile.get("full_name", "[Full Name]")
    guid = profile.get("guid", "[GUID]")
    spec = profile.get("specialisation", "[Specialisation]")
    guide_name = profile.get("guide_name", "[Guide's Name]")
    guide_desig = profile.get("guide_designation", "Assistant Professor")
    city = profile.get("city", "[City]")
    batch = course.get("batch", "Jan 2024–2025")
    report_date = course.get("report_month_year", "December 2026")

    return {
        "[TITLE OF YOUR THESIS IN CAPITAL LETTERS]": title.upper(),
        "[Title of the Thesis]": title,
        "[Learner's Full Name]": full_name,
        "[Full Name]": full_name,
        "[GUID]": guid,
        "[e.g. Finance and Marketing]": spec,
        "[Guide's Name]": guide_name,
        "[Designation]": guide_desig,
        "Jan 2024–2025": batch,
        "December 2026": report_date,
        "Place: [City]": f"Place: {city}" if "MISSING" not in city else "Place: [City]",
    }


def sanitize_certificate_table(document: docx.Document) -> None:
    """Ensure Guide's Certificate Place/Date lines remain blank for guide completion."""
    for tbl in document.tables:
        flat = " ".join(c.text for r in tbl.rows for c in r.cells)
        if "Signature of the Guide" in flat:
            for row in tbl.rows:
                for cell in row.cells:
                    for cp in cell.paragraphs:
                        if cp.text.strip().startswith("Place:"):
                            cp.text = "Place: "
                        elif cp.text.strip().startswith("Date:"):
                            cp.text = "Date: "


def initialize_docx(
    template_path: Path,
    out_path: Path,
    profile: dict[str, Any],
    course: dict[str, Any],
    chapter1_only: bool = False,
) -> Path:
    """Create the learner's working DOCX from the official CDOE template."""
    doc = docx.Document(str(template_path))
    remove_instruction_box(doc)

    replacements = build_replacements(profile, course)
    for p in doc.paragraphs:
        if "[To be e-signed by the guide." in p.text:
            p.text = ""
            continue
        _replace_in_paragraph(p, replacements)
    for tbl in doc.tables:
        _replace_in_table(tbl, replacements)

    sanitize_certificate_table(doc)

    if chapter1_only:
        # Retain Cover Page + Chapter 1 + References only for Phase 1 guide submission
        body = doc.element.body
        skip = False
        for el in list(body):
            if el.tag.endswith("sectPr"):
                continue
            txt = "".join(el.itertext()).strip()
            if txt.startswith("DECLARATION"):
                skip = True
            elif txt.startswith("CHAPTER 1: INTRODUCTION"):
                skip = False
            elif txt.startswith("CHAPTER 2: LITERATURE REVIEW"):
                skip = True
            elif txt.startswith("REFERENCES"):
                skip = False
            elif txt.startswith("APPENDICES"):
                skip = True
            if skip and "sectPr" not in etree.tostring(el, encoding="unicode"):
                body.remove(el)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize working thesis DOCX from official CDOE template.")
    parser.add_argument("--chapter1-only", action="store_true", help="Also emit standalone Phase 1 Chapter 1 DOCX.")
    args = parser.parse_args()

    root = get_repo_root()
    course = load_json(root / "config" / "course_config.json")
    profile_path = root / "config" / "student_profile.json"
    if not profile_path.exists():
        raise FileNotFoundError("config/student_profile.json not found. Run scripts/extract_synopsis.py first.")
    profile = load_json(profile_path)

    template_path = root / "Common_Inputs" / "Master_Thesis_Report_Template.docx"
    guid = profile.get("guid", "GUOLPG24XXXX")
    if "MISSING" in guid:
        guid = "GUOLPG24XXXX"
    clean_name = clean_name_for_filename(profile.get("full_name", "LearnerName"))
    master_out = root / f"{guid}_{clean_name}_MasterThesis.docx"
    initialize_docx(template_path, master_out, profile, course, chapter1_only=False)
    print(f"Initialized master thesis DOCX -> {master_out}")

    if args.chapter1_only:
        ch1_out = root / f"{guid}_{clean_name}_Chapter1.docx"
        initialize_docx(template_path, ch1_out, profile, course, chapter1_only=True)
        print(f"Initialized Phase 1 Chapter 1 DOCX -> {ch1_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
