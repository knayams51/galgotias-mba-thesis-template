"""Compile a full or Chapter-1 Markdown thesis draft directly into the official CDOE Word template."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_thesis import audit_docx, print_audit_report  # noqa: E402
from citations import filter_references_for_section  # noqa: E402
from common import clean_name_for_filename, get_repo_root, load_json  # noqa: E402
from init_thesis_docx import initialize_docx  # noqa: E402


SECTION_KEYS = [
    ("EXECUTIVE SUMMARY", re.compile(r"^#\s*EXECUTIVE\s+SUMMARY\b", re.IGNORECASE)),
    ("CHAPTER 1: INTRODUCTION", re.compile(r"^#\s*CHAPTER\s*1\b", re.IGNORECASE)),
    ("CHAPTER 2: LITERATURE REVIEW", re.compile(r"^#\s*CHAPTER\s*2\b", re.IGNORECASE)),
    ("CHAPTER 3: RESEARCH METHODOLOGY", re.compile(r"^#\s*CHAPTER\s*3\b", re.IGNORECASE)),
    ("CHAPTER 4: DATA ANALYSIS AND RESULTS", re.compile(r"^#\s*CHAPTER\s*4\b", re.IGNORECASE)),
    ("CHAPTER 5: FINDINGS, CONCLUSION AND RECOMMENDATIONS", re.compile(r"^#\s*CHAPTER\s*5\b", re.IGNORECASE)),
    ("REFERENCES", re.compile(r"^#\s*REFERENCES\b", re.IGNORECASE)),
    ("APPENDICES", re.compile(r"^#\s*APPENDICES\b", re.IGNORECASE)),
]

INLINE_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")


def parse_markdown_sections(md_text: str) -> dict[str, list[str]]:
    """Split a Markdown manuscript into canonical thesis sections by top-level # headings."""
    sections: dict[str, list[str]] = {}
    current_key: str | None = None
    for raw_line in md_text.splitlines():
        matched_key = None
        for key, pattern in SECTION_KEYS:
            if pattern.match(raw_line.strip()):
                matched_key = key
                break
        if matched_key:
            current_key = matched_key
            sections.setdefault(current_key, [])
            continue
        if current_key is not None:
            sections[current_key].append(raw_line)
    return sections


def _apply_font(run: docx.text.run.Run, bold: bool = False, italic: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.bold = bold
    run.italic = italic


def _add_inline_runs(paragraph: docx.text.paragraph.Paragraph, text: str) -> None:
    """Populate a paragraph with **bold**, *italic*, and `code` tokens in Times New Roman 12 pt."""
    pos = 0
    for match in INLINE_TOKEN_RE.finditer(text):
        if match.start() > pos:
            r = paragraph.add_run(text[pos : match.start()])
            _apply_font(r)
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            r = paragraph.add_run(token[2:-2])
            _apply_font(r, bold=True)
        elif token.startswith("*") and token.endswith("*"):
            r = paragraph.add_run(token[1:-1])
            _apply_font(r, italic=True)
        else:
            r = paragraph.add_run(token[1:-1])
            _apply_font(r)
        pos = match.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        _apply_font(r)


def _format_body_paragraph(paragraph: docx.text.paragraph.Paragraph, hanging: bool = False) -> None:
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(6)
    if hanging:
        paragraph.paragraph_format.left_indent = Inches(0.5)
        paragraph.paragraph_format.first_line_indent = Inches(-0.5)


def _set_table_borders(table: docx.table.Table) -> None:
    """Apply thin grid borders to generated Word tables."""
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "888888")
        borders.append(el)
    tbl_pr.append(borders)


def _resolve_style(doc: docx.Document, style_name: str) -> Any:
    """Resolve Word style object by exact name or style_id (handles capitalized CDOE Heading names)."""
    for s in doc.styles:
        if s.name == style_name or s.style_id == style_name:
            return s
    return doc.styles["Normal"]


def _make_paragraph_element(doc: docx.Document, style_name: str = "Normal") -> tuple[docx.text.paragraph.Paragraph, Any]:
    """Create a temporary paragraph via doc.add_paragraph and detach its element for positioned insertion."""
    p = doc.add_paragraph()
    p.style = _resolve_style(doc, style_name)
    el = p._element
    el.getparent().remove(el)
    return p, el


def _make_table_element(doc: docx.Document, rows_data: list[list[str]]) -> Any:
    """Create a styled Word table from Markdown rows and detach its element for positioned insertion."""
    ncols = max(len(r) for r in rows_data)
    tbl = doc.add_table(rows=len(rows_data), cols=ncols)
    _set_table_borders(tbl)
    for r_idx, row in enumerate(rows_data):
        for c_idx in range(ncols):
            val = row[c_idx] if c_idx < len(row) else ""
            cell = tbl.rows[r_idx].cells[c_idx]
            cp = cell.paragraphs[0]
            cp.paragraph_format.line_spacing = 1.15
            cp.paragraph_format.space_after = Pt(2)
            _add_inline_runs(cp, val)
            if r_idx == 0:
                for run in cp.runs:
                    run.bold = True
    el = tbl._tbl
    el.getparent().remove(el)
    return el


def _parse_table_block(lines: list[str], start_idx: int) -> tuple[list[list[str]], int]:
    """Consume contiguous pipe-delimited Markdown table lines, skipping alignment separator row."""
    rows: list[list[str]] = []
    idx = start_idx
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        raw = lines[idx].strip().strip("|")
        cells = [c.strip() for c in raw.split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c) or c == "" for c in cells):
            rows.append(cells)
        idx += 1
    return rows, idx


def _build_section_elements(doc: docx.Document, lines: list[str], repo_root: Path, is_references: bool = False) -> list[Any]:
    """Convert Markdown lines for a section into detached OOXML elements."""
    elements: list[Any] = []
    idx = 0
    while idx < len(lines):
        stripped = lines[idx].strip()
        if not stripped or stripped == "---":
            idx += 1
            continue

        if stripped.startswith("|") and idx + 1 < len(lines) and lines[idx + 1].strip().startswith("|"):
            rows, idx = _parse_table_block(lines, idx)
            if rows:
                elements.append(_make_table_element(doc, rows))
            continue

        img_m = IMAGE_RE.match(stripped)
        if img_m:
            alt_text, rel_path = img_m.group(1).strip(), img_m.group(2).strip()
            img_path = Path(rel_path) if Path(rel_path).is_absolute() else (repo_root / rel_path)
            if not img_path.exists():
                img_path = repo_root / "Drafts" / rel_path
            if img_path.exists():
                p, el = _make_paragraph_element(doc, "Normal")
                p.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(str(img_path), width=Inches(5.8))
                elements.append(el)
            elif alt_text:
                p, el = _make_paragraph_element(doc, "Normal")
                _add_inline_runs(p, f"[{alt_text}]")
                elements.append(el)
            idx += 1
            continue

        if stripped.startswith("### "):
            p, el = _make_paragraph_element(doc, "Heading 3")
            p.add_run(stripped[4:].strip())
            elements.append(el)
        elif stripped.startswith("## "):
            p, el = _make_paragraph_element(doc, "Heading 2")
            p.add_run(stripped[3:].strip())
            elements.append(el)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            p, el = _make_paragraph_element(doc, "Normal")
            _format_body_paragraph(p)
            p.paragraph_format.left_indent = Inches(0.25)
            _add_inline_runs(p, "• " + stripped[2:].strip())
            elements.append(el)
        else:
            p, el = _make_paragraph_element(doc, "Normal")
            _format_body_paragraph(p, hanging=is_references)
            _add_inline_runs(p, stripped)
            elements.append(el)
        idx += 1

    return elements


def _find_heading_index(body_children: list[Any], heading_prefix: str) -> int | None:
    target = heading_prefix.upper()
    for i, el in enumerate(body_children):
        if not el.tag.endswith("p"):
            continue
        txt = "".join(el.itertext()).strip().upper()
        if txt.startswith(target):
            return i
    return None


def replace_section_in_docx(doc: docx.Document, heading_key: str, new_elements: list[Any]) -> bool:
    """Replace template body elements under a given Heading 1 up to the next major section boundary."""
    body = doc.element.body
    children = list(body)
    start_idx = _find_heading_index(children, heading_key)
    if start_idx is None:
        return False

    stop_prefixes = ["TABLE OF CONTENTS"] + [k for k, _ in SECTION_KEYS]
    end_idx = len(children) - 1  # Keep trailing <w:sectPr>
    for i in range(start_idx + 1, len(children)):
        el = children[i]
        if el.tag.endswith("sectPr"):
            end_idx = i
            break
        xml_s = etree.tostring(el, encoding="unicode")
        if "sectPr" in xml_s:
            end_idx = i
            break
        if el.tag.endswith("p"):
            txt = "".join(el.itertext()).strip().upper()
            if any(txt.startswith(sp) for sp in stop_prefixes):
                end_idx = i
                break

    for el in children[start_idx + 1 : end_idx]:
        body.remove(el)

    anchor = children[start_idx]
    insert_pos = list(body).index(anchor) + 1
    for offset, new_el in enumerate(new_elements):
        body.insert(insert_pos + offset, new_el)
    return True


def compile_markdown_to_docx(
    md_path: Path,
    repo_root: Path,
    profile: dict[str, Any],
    course: dict[str, Any],
    chapter1_only: bool = False,
) -> Path:
    """Initialize official CDOE template and inject parsed Markdown sections cleanly."""
    guid = profile.get("guid", "GUOLPG24XXXX")
    if "MISSING" in guid:
        guid = "GUOLPG24XXXX"
    clean_name = clean_name_for_filename(profile.get("full_name", "LearnerName"))
    suffix = "Chapter1.docx" if chapter1_only else "MasterThesis.docx"
    out_path = repo_root / f"{guid}_{clean_name}_{suffix}"

    template_path = repo_root / "Common_Inputs" / "Master_Thesis_Report_Template.docx"
    initialize_docx(template_path, out_path, profile, course, chapter1_only=chapter1_only)

    doc = docx.Document(str(out_path))
    sections = parse_markdown_sections(md_path.read_text(encoding="utf-8"))

    target_keys = (
        ["CHAPTER 1: INTRODUCTION", "REFERENCES"]
        if chapter1_only
        else [k for k, _ in SECTION_KEYS]
    )

    if chapter1_only and "CHAPTER 1: INTRODUCTION" in sections and "REFERENCES" in sections:
        filtered_refs, unmatched = filter_references_for_section(
            sections["CHAPTER 1: INTRODUCTION"], sections["REFERENCES"]
        )
        sections["REFERENCES"] = filtered_refs
        if unmatched:
            print(f"WARNING: Unmatched Chapter 1 in-text citations detected: {unmatched}")

    for key in target_keys:
        if key not in sections:
            continue
        new_els = _build_section_elements(doc, sections[key], repo_root, is_references=(key == "REFERENCES"))
        replace_section_in_docx(doc, key, new_els)

    doc.save(str(out_path))
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile a Markdown thesis draft into the official CDOE Word template.")
    parser.add_argument("--input", required=True, help="Path to Markdown draft (e.g. Drafts/Master_Thesis_Full.md).")
    parser.add_argument("--chapter1-only", action="store_true", help="Compile standalone Phase 1 Chapter 1 DOCX (filters References to Chapter 1 only).")
    parser.add_argument("--strict-citations", action="store_true", help="Exit with code 1 if post-compile citation audit finds any discrepancy.")
    parser.add_argument("--name", help="Override learner full name if student_profile.json is absent.")
    parser.add_argument("--guid", help="Override learner GUID if student_profile.json is absent.")
    parser.add_argument("--title", help="Override thesis title if student_profile.json is absent.")
    parser.add_argument("--guide", help="Override faculty guide name if student_profile.json is absent.")
    parser.add_argument("--specialisation", help="Override MBA specialisation.")
    parser.add_argument("--city", help="Override declaration city.")
    args = parser.parse_args()

    root = get_repo_root()
    course = load_json(root / "config" / "course_config.json")
    profile_path = root / "config" / "student_profile.json"
    profile: dict[str, Any] = load_json(profile_path) if profile_path.exists() else {}

    for field, val in [
        ("full_name", args.name),
        ("guid", args.guid),
        ("thesis_title", args.title),
        ("guide_name", args.guide),
        ("specialisation", args.specialisation),
        ("city", args.city),
    ]:
        if val:
            profile[field] = val

    md_path = Path(args.input)
    if not md_path.is_absolute():
        md_path = root / md_path

    out_path = compile_markdown_to_docx(md_path, root, profile, course, chapter1_only=args.chapter1_only)
    print(f"Compiled Word thesis -> {out_path}")

    scope = "chapter1" if args.chapter1_only else "full"
    audit_report = audit_docx(out_path, root, scope=scope)
    print_audit_report(audit_report)
    if args.strict_citations and not audit_report["citation_audit"]["passed"]:
        print("STRICT CITATION AUDIT FAILED: Fix discrepancies above and re-run.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
