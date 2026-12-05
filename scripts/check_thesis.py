"""Audit a thesis DOCX draft for template fidelity, word budgets, placeholders, APA citations, and local similarity."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from citations import audit_citations  # noqa: E402
from common import get_repo_root, load_json  # noqa: E402


PLACEHOLDER_RE = re.compile(
    r"\[(?:Guidance:|To be e-signed|Insert chart|Right-click|TITLE OF|Title of|Full Name|Learner's Full Name|GUID|City|DD/MM/YYYY|__\s*|e\.g\.|3–5 keywords)[^\]]*\]",
    re.IGNORECASE,
)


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
        if upper.startswith("TABLE OF CONTENTS"):
            current = "PRELIM_LISTS"
            continue
        m = re.match(r"^CHAPTER\s+[1-5]\b", upper)
        if m:
            current = m.group(0)
            continue
        if upper.startswith("REFERENCES"):
            current = "REFERENCES"
            continue
        if upper.startswith("APPENDICES"):
            current = "APPENDICES"
            continue
        counts[current] = counts.get(current, 0) + count_words(txt)
    return counts


def extract_body_and_references(doc: docx.Document) -> tuple[list[str], list[str]]:
    """Collect body text (paragraphs + body tables between Chapter 1 and References) and reference lines."""
    body_texts: list[str] = []
    ref_entries: list[str] = []
    mode = "prelim"

    for el in doc.element.body:
        tag = el.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(el.itertext()).strip()
            if not txt:
                continue
            upper = txt.upper()
            if upper.startswith("CHAPTER 1"):
                mode = "body"
                continue
            if upper.startswith("REFERENCES"):
                mode = "refs"
                continue
            if upper.startswith("APPENDICES"):
                mode = "appendices"
                continue
            if mode == "body":
                body_texts.append(txt)
            elif mode == "refs" and not txt.startswith("["):
                ref_entries.append(txt)
        elif tag == "tbl" and mode == "body":
            tbl_txt = " ".join("".join(tc.itertext()).strip() for tc in el.iter() if tc.tag.endswith("tc"))
            if tbl_txt.strip():
                body_texts.append(tbl_txt)

    return body_texts, ref_entries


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


def audit_docx(docx_path: Path, root: Path, scope: str = "full") -> dict[str, Any]:
    """Run all layout, placeholder, word-budget, strict citation, and similarity checks."""
    course = load_json(root / "config" / "course_config.json")
    rules = course["formatting_and_rules"]
    doc = docx.Document(str(docx_path))

    sec_issues = []
    for idx, sec in enumerate(doc.sections):
        w, h = sec.page_width.inches, sec.page_height.inches
        if abs(w - 8.27) > 0.15 or abs(h - 11.69) > 0.15:
            sec_issues.append(f"Section {idx} size is {w:.2f}x{h:.2f} in (expected A4 8.27x11.69)")
        for mname, val in [
            ("top", sec.top_margin.inches),
            ("bottom", sec.bottom_margin.inches),
            ("left", sec.left_margin.inches),
            ("right", sec.right_margin.inches),
        ]:
            if abs(val - 1.0) > 0.08:
                sec_issues.append(f"Section {idx} {mname} margin is {val:.2f} in (expected 1.00 in)")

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

    body_texts, ref_entries = extract_body_and_references(doc)
    citation_audit = audit_citations(body_texts, ref_entries)

    syn_md = root / "Drafts" / "synopsis_extracted.md"
    sim_pct = None
    if syn_md.exists():
        all_body = "\n".join(p.text for p in doc.paragraphs)
        sim_pct = round(local_ngram_similarity(all_body, syn_md.read_text(encoding="utf-8")), 2)

    strict_passed = (
        len(sec_issues) == 0
        and citation_audit["passed"]
        and (scope != "chapter1" or len(placeholders) == 0)
    )

    return {
        "file": str(docx_path),
        "scope": scope,
        "section_issues": sec_issues,
        "placeholder_count": len(placeholders),
        "placeholders_sample": placeholders[:10],
        "chapter_words": {f"CHAPTER {i}": section_words.get(f"CHAPTER {i}", 0) for i in range(1, 6)},
        "chapters_1_to_5_words": ch1_5_words,
        "target_words_range": [rules["word_budget_min"], rules["word_budget_max"]],
        "executive_summary_words": exec_words,
        "citation_audit": citation_audit,
        "local_6gram_overlap_vs_synopsis_pct": sim_pct,
        "strict_passed": strict_passed,
    }


def print_audit_report(report: dict[str, Any]) -> None:
    ca = report["citation_audit"]
    print(f"=== Thesis Compliance Audit ({report['scope']}): {Path(report['file']).name} ===")
    print(f"Layout issues       : {len(report['section_issues'])} {report['section_issues']}")
    print(f"Open placeholders   : {report['placeholder_count']} {report['placeholders_sample']}")
    print(f"Ch 1-5 word count   : {report['chapters_1_to_5_words']} (target {report['target_words_range'][0]}-{report['target_words_range'][1]})")
    print(f"Per-chapter words   : {report['chapter_words']}")
    print(f"Exec Summary words  : {report['executive_summary_words']} (target 300-500)")
    print(f"References count    : {ca['references_count']} | In-text cite keys: {ca['intext_citation_count']}")
    print(f"Unmatched cites     : {ca['unmatched_intext_citations']}")
    print(f"Uncited references  : {ca['uncited_bibliography_entries']}")
    print(f"Duplicate refs      : {ca['duplicate_references']}")
    print(f"Alphabetical issues : {ca['alphabetical_order_issues']}")
    print(f"Malformed/template  : {ca['malformed_or_boilerplate_references']}")
    if report["local_6gram_overlap_vs_synopsis_pct"] is not None:
        print(f"Local 6-gram vs syn : {report['local_6gram_overlap_vs_synopsis_pct']}%")
    print(f"Citation Audit Pass : {ca['passed']} | Strict Gate Pass: {report['strict_passed']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a Galgotias MBA thesis DOCX for compliance.")
    parser.add_argument("docx_path", help="Path to the .docx file to audit.")
    parser.add_argument("--scope", choices=["full", "chapter1"], default="full", help="Audit scope.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if strict layout or citation checks fail.")
    args = parser.parse_args()

    root = get_repo_root()
    target = Path(args.docx_path)
    if not target.is_absolute():
        target = root / target

    report = audit_docx(target, root, scope=args.scope)
    print_audit_report(report)
    if args.strict and not report["strict_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
