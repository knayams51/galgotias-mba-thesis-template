"""Audit a thesis DOCX draft for template fidelity, word budgets, placeholders, APA citations, and local similarity."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_repo_root, load_json  # noqa: E402


PLACEHOLDER_RE = re.compile(
    r"\[(?:Guidance:|To be e-signed|Insert chart|Right-click|TITLE OF|Title of|Full Name|Learner's Full Name|GUID|City|DD/MM/YYYY|__\s*|e\.g\.|3–5 keywords)[^\]]*\]",
    re.IGNORECASE,
)
INTEXT_PAREN_RE = re.compile(r"\(([A-Z][A-Za-z0-9&.,'\-\s]+?\b(?:19|20)\d{2}[a-z]?(?:;\s*[A-Z][A-Za-z0-9&.,'\-\s]+?\b(?:19|20)\d{2}[a-z]?)*)\)")
INTEXT_NARR_RE = re.compile(r"\b([A-Z][A-Za-z\-]+)(?:\s+et\s+al\.|\s+&\s+[A-Z][A-Za-z\-]+)?\s*\(((?:19|20)\d{2}[a-z]?)\)")


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+(?:[-']\w+)*\b", text))


def compute_chapter_words(doc: docx.Document) -> dict[str, int]:
    """Tally word counts per major section (Executive Summary, Chapters 1-5)."""
    counts: dict[str, int] = {}
    current = "PRELIMS"
    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        upper = txt.upper()
        if upper.startswith("EXECUTIVE SUMMARY"):
            current = "EXECUTIVE SUMMARY"
            continue
        elif upper.startswith("TABLE OF CONTENTS"):
            current = "PRELIM_LISTS"
            continue
        elif re.match(r"^CHAPTER\s+[1-5]\b", upper):
            current = re.match(r"^CHAPTER\s+[1-5]", upper).group(0)
            continue
        elif upper.startswith("REFERENCES"):
            current = "REFERENCES"
            continue
        elif upper.startswith("APPENDICES"):
            current = "APPENDICES"
            continue
        counts[current] = counts.get(current, 0) + count_words(txt)

    return counts


def extract_apa_checks(doc: docx.Document) -> tuple[set[str], list[str]]:
    """Extract (Author, Year) keys from body text and Bibliography lines from REFERENCES."""
    in_body = False
    in_refs = False
    cite_keys: set[str] = set()
    ref_entries: list[str] = []

    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        upper = txt.upper()
        if upper.startswith("CHAPTER 1"):
            in_body = True
            in_refs = False
        elif upper.startswith("REFERENCES"):
            in_body = False
            in_refs = True
            continue
        elif upper.startswith("APPENDICES"):
            in_refs = False

        if in_body:
            for match in INTEXT_PAREN_RE.findall(txt):
                for part in match.split(";"):
                    yr_m = re.search(r"((?:19|20)\d{2}[a-z]?)", part)
                    auth_m = re.match(r"^\s*([A-Za-z0-9\-]+)", part)
                    if auth_m and yr_m:
                        cite_keys.add(f"{auth_m.group(1).lower()}_{yr_m.group(1)}")
            for auth, yr in INTEXT_NARR_RE.findall(txt):
                cite_keys.add(f"{auth.lower()}_{yr}")
        elif in_refs and not txt.startswith("["):
            ref_entries.append(txt)

    return cite_keys, ref_entries


def local_ngram_similarity(doc_text: str, synopsis_text: str, n: int = 6) -> float:
    """Compute fraction of document word n-grams overlapping with synopsis text."""
    doc_tokens = re.findall(r"\b\w+\b", doc_text.lower())
    syn_tokens = re.findall(r"\b\w+\b", synopsis_text.lower())
    if len(doc_tokens) < n or len(syn_tokens) < n:
        return 0.0
    syn_grams = {tuple(syn_tokens[i : i + n]) for i in range(len(syn_tokens) - n + 1)}
    doc_grams = [tuple(doc_tokens[i : i + n]) for i in range(len(doc_tokens) - n + 1)]
    hits = sum(1 for g in doc_grams if g in syn_grams)
    return 100.0 * hits / max(1, len(doc_grams))


def audit_docx(docx_path: Path, root: Path) -> dict[str, Any]:
    """Run all compliance checks against a thesis DOCX file."""
    course = load_json(root / "config" / "course_config.json")
    rules = course["formatting_and_rules"]
    doc = docx.Document(str(docx_path))

    # Page setup checks
    sec_issues = []
    for idx, sec in enumerate(doc.sections):
        w, h = sec.page_width.inches, sec.page_height.inches
        if abs(w - 8.27) > 0.15 or abs(h - 11.69) > 0.15:
            sec_issues.append(f"Section {idx} size is {w:.2f}x{h:.2f} in (expected A4 8.27x11.69)")
        for mname, val in [("top", sec.top_margin.inches), ("bottom", sec.bottom_margin.inches), ("left", sec.left_margin.inches), ("right", sec.right_margin.inches)]:
            if abs(val - 1.0) > 0.08:
                sec_issues.append(f"Section {idx} {mname} margin is {val:.2f} in (expected 1.00 in)")

    # Unreplaced placeholders
    placeholders: list[str] = []
    for p in doc.paragraphs:
        placeholders.extend(PLACEHOLDER_RE.findall(p.text))
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                placeholders.extend(PLACEHOLDER_RE.findall(cell.text))

    section_words = compute_chapter_words(doc)
    ch1_5_words = sum(section_words.get(f"CHAPTER {i}", 0) for i in range(1, 6))
    exec_words = section_words.get("EXECUTIVE SUMMARY", 0)

    cite_keys, ref_entries = extract_apa_checks(doc)
    ref_keys = set()
    for ref in ref_entries:
        yr_m = re.search(r"\(((?:19|20)\d{2}[a-z]?)\)", ref)
        auth_m = re.match(r"^([A-Za-z\-]+)", ref)
        if auth_m and yr_m:
            ref_keys.add(f"{auth_m.group(1).lower()}_{yr_m.group(1)}")

    unmatched_cites = sorted(cite_keys - ref_keys)
    uncited_refs = sorted(ref_keys - cite_keys)

    # Optional similarity vs extracted synopsis
    syn_md = root / "Drafts" / "synopsis_extracted.md"
    sim_pct = None
    if syn_md.exists():
        all_body = "\n".join(p.text for p in doc.paragraphs)
        sim_pct = round(local_ngram_similarity(all_body, syn_md.read_text(encoding="utf-8")), 2)

    return {
        "file": str(docx_path),
        "section_issues": sec_issues,
        "placeholder_count": len(placeholders),
        "placeholders_sample": placeholders[:10],
        "chapter_words": {f"CHAPTER {i}": section_words.get(f"CHAPTER {i}", 0) for i in range(1, 6)},
        "chapters_1_to_5_words": ch1_5_words,
        "target_words_range": [rules["word_budget_min"], rules["word_budget_max"]],
        "executive_summary_words": exec_words,
        "references_count": len(ref_entries),
        "intext_citation_keys": len(cite_keys),
        "unmatched_intext_citations": unmatched_cites,
        "uncited_bibliography_entries": uncited_refs,
        "local_6gram_overlap_vs_synopsis_pct": sim_pct,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a Galgotias MBA thesis DOCX for compliance.")
    parser.add_argument("docx_path", help="Path to the .docx file to audit.")
    args = parser.parse_args()

    root = get_repo_root()
    target = Path(args.docx_path)
    if not target.is_absolute():
        target = root / target

    report = audit_docx(target, root)
    print(f"=== Thesis Compliance Audit: {Path(report['file']).name} ===")
    print(f"Layout issues       : {len(report['section_issues'])} {report['section_issues']}")
    print(f"Open placeholders   : {report['placeholder_count']} {report['placeholders_sample']}")
    print(f"Ch 1-5 word count   : {report['chapters_1_to_5_words']} (target {report['target_words_range'][0]}-{report['target_words_range'][1]})")
    print(f"Per-chapter words   : {report['chapter_words']}")
    print(f"Exec Summary words  : {report['executive_summary_words']} (target 300-500)")
    print(f"References count    : {report['references_count']} (minimum 15)")
    print(f"Unmatched cites     : {report['unmatched_intext_citations']}")
    print(f"Uncited references  : {report['uncited_bibliography_entries']}")
    if report["local_6gram_overlap_vs_synopsis_pct"] is not None:
        print(f"Local 6-gram vs syn : {report['local_6gram_overlap_vs_synopsis_pct']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
