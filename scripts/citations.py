"""Shared APA 7th citation extraction, filtering, and strict audit utilities."""

from __future__ import annotations

import re
from typing import Any


STOPWORDS = {"of", "and", "for", "the", "in", "on", "to", "&"}
NON_AUTHOR_SINGLE_TOKENS = {
    "jan", "january", "feb", "february", "mar", "march", "apr", "april", "may",
    "jun", "june", "jul", "july", "aug", "august", "sep", "sept", "september",
    "oct", "october", "nov", "november", "dec", "december",
    "batch", "phase", "chapter", "section", "table", "figure", "appendix",
    "source", "target", "opens", "due", "india", "global", "us", "uk", "eu",
    "sun", "mon", "tue", "wed", "thu", "fri", "sat",
}
LEADING_PREP_RE = re.compile(
    r"^(?:In|From|By|Since|During|For|Across|Around|Between|Until|After|Before|The|Per|Under|See|As)\s+",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2}[a-z]?)\b")
INTEXT_PAREN_RE = re.compile(
    r"\(([A-Z][A-Za-z0-9&.,'\-\s]+?,\s*(?:19|20)\d{2}[a-z]?(?:[;,]\s*[A-Za-z0-9&.,'\-\s]*?(?:19|20)\d{2}[a-z]?)*)\)"
)
INTEXT_NARR_RE = re.compile(
    r"\b((?:[A-Z][A-Za-z'\-]+(?:\s+(?:&|and|of|for|the|[A-Z][A-Za-z'\-]+))*)(?:\s+et\s+al\.)?)\s*\(((?:19|20)\d{2}[a-z]?(?:,\s*(?:19|20)\d{2}[a-z]?)*)\)"
)
BOILERPLATE_MARKERS = ("doi.org/xx.xxxx", "Influencer credibility and purchase intention", "[List every source")


def _clean_author_phrase(raw: str) -> str:
    cleaned = LEADING_PREP_RE.sub("", raw.strip())
    cleaned = re.sub(r"\bet\s+al\.?", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^\w\s\-&]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def _is_valid_author_phrase(author_norm: str) -> bool:
    if not author_norm:
        return False
    tokens = [t for t in re.split(r"[\s,&]+", author_norm) if t]
    if not tokens:
        return False
    if len(tokens) == 1 and tokens[0] in NON_AUTHOR_SINGLE_TOKENS:
        return False
    if all(t in NON_AUTHOR_SINGLE_TOKENS or t.isdigit() for t in tokens):
        return False
    return True


def _make_acronym(phrase: str) -> str:
    tokens = [t for t in re.findall(r"[A-Za-z]+", phrase) if t.lower() not in STOPWORDS]
    return "".join(t[0].lower() for t in tokens) if len(tokens) >= 2 else ""


def extract_intext_citations(texts: list[str]) -> list[tuple[str, str]]:
    """Extract unique (normalized_author_phrase, year) tuples from body paragraphs or table cells."""
    found: set[tuple[str, str]] = set()
    for text in texts:
        for group in INTEXT_PAREN_RE.findall(text):
            for part in group.split(";"):
                years = YEAR_RE.findall(part)
                if not years:
                    continue
                first_year_pos = YEAR_RE.search(part).start()  # type: ignore[union-attr]
                author_raw = part[:first_year_pos].strip(" ,&")
                author_norm = _clean_author_phrase(author_raw)
                if _is_valid_author_phrase(author_norm):
                    for yr in years:
                        found.add((author_norm, yr))

        for author_raw, year_list in INTEXT_NARR_RE.findall(text):
            author_norm = _clean_author_phrase(author_raw)
            if not _is_valid_author_phrase(author_norm):
                continue
            for yr in YEAR_RE.findall(year_list):
                found.add((author_norm, yr))

    return sorted(found, key=lambda item: (item[0], item[1]))


def parse_reference_entry(ref_line: str) -> dict[str, Any]:
    """Parse an APA 7th bibliography string into author metadata, year, and quality flags."""
    yr_m = re.search(r"\(((?:19|20)\d{2}[a-z]?)\)", ref_line)
    year = yr_m.group(1) if yr_m else ""
    author_block = ref_line[: yr_m.start()].strip(" .") if yr_m else ref_line.split(".", 1)[0].strip()
    lead_m = re.match(r"^\s*([A-Za-z][A-Za-z'\-]+)", author_block)
    lead_surname = lead_m.group(1).lower() if lead_m else ""
    author_norm = _clean_author_phrase(author_block)
    acronym = _make_acronym(author_block)

    explicit_acro_m = re.search(r"[\[(]([A-Za-z0-9\s&]{2,20})[\])]", author_block)
    explicit_acro = explicit_acro_m.group(1).strip().lower() if explicit_acro_m else ""

    has_boilerplate = any(marker.lower() in ref_line.lower() for marker in BOILERPLATE_MARKERS)
    has_placeholder = bool(re.search(r"\[(?:List every|Delete|Author|Title)\b", ref_line, re.IGNORECASE))

    return {
        "raw": ref_line.strip(),
        "year": year,
        "author_block": author_block,
        "author_norm": author_norm,
        "lead_surname": lead_surname,
        "acronym": acronym,
        "explicit_acro": explicit_acro,
        "sort_key": re.sub(r"[^a-z0-9]+", " ", author_norm).strip() + f" {year}",
        "malformed": (not year or not lead_surname or has_boilerplate or has_placeholder),
    }


def _citation_matches_ref(cite_author: str, cite_year: str, ref: dict[str, Any]) -> bool:
    if cite_year != ref["year"]:
        return False
    first_tok = re.split(r"[\s,&]+", cite_author)[0]
    if first_tok and first_tok == ref["lead_surname"]:
        return True
    if cite_author == ref["author_norm"]:
        return True
    if ref["acronym"] and (cite_author == ref["acronym"] or first_tok == ref["acronym"]):
        return True
    if ref["explicit_acro"] and (cite_author == ref["explicit_acro"] or first_tok == ref["explicit_acro"]):
        return True
    if cite_author in ref["author_norm"]:
        return True
    return False


def audit_citations(body_texts: list[str], ref_lines: list[str]) -> dict[str, Any]:
    """Run strict 1-to-1 parity, duplicate, alphabetical order, and format checks."""
    cites = extract_intext_citations(body_texts)
    parsed_refs = [parse_reference_entry(r) for r in ref_lines if r.strip()]

    matched_ref_indices: set[int] = set()
    unmatched_cites: list[str] = []

    for c_auth, c_yr in cites:
        hits = [idx for idx, ref in enumerate(parsed_refs) if _citation_matches_ref(c_auth, c_yr, ref)]
        if hits:
            matched_ref_indices.update(hits)
        else:
            unmatched_cites.append(f"{c_auth} ({c_yr})")

    uncited_refs = [parsed_refs[i]["raw"] for i in range(len(parsed_refs)) if i not in matched_ref_indices]

    seen_sigs: set[str] = set()
    duplicates: list[str] = []
    for ref in parsed_refs:
        sig = f"{ref['lead_surname']}_{ref['year']}_{ref['raw'][:60].lower()}"
        if sig in seen_sigs:
            duplicates.append(ref["raw"])
        seen_sigs.add(sig)

    order_issues: list[str] = []
    for i in range(len(parsed_refs) - 1):
        k1, k2 = parsed_refs[i]["sort_key"], parsed_refs[i + 1]["sort_key"]
        if k1 > k2:
            order_issues.append(
                f"'{parsed_refs[i]['author_block']} ({parsed_refs[i]['year']})' precedes '{parsed_refs[i + 1]['author_block']} ({parsed_refs[i + 1]['year']})'"
            )

    malformed_refs = [r["raw"] for r in parsed_refs if r["malformed"]]

    return {
        "intext_citation_count": len(cites),
        "references_count": len(parsed_refs),
        "matched_reference_indices": sorted(matched_ref_indices),
        "unmatched_intext_citations": unmatched_cites,
        "uncited_bibliography_entries": uncited_refs,
        "duplicate_references": duplicates,
        "alphabetical_order_issues": order_issues,
        "malformed_or_boilerplate_references": malformed_refs,
        "passed": not (unmatched_cites or uncited_refs or duplicates or order_issues or malformed_refs),
    }


def filter_references_for_section(section_lines: list[str], full_ref_lines: list[str]) -> tuple[list[str], list[str]]:
    """Filter full thesis references down to ONLY entries cited in the given section lines."""
    clean_refs = [line.strip() for line in full_ref_lines if line.strip() and not line.strip().startswith("#")]
    audit = audit_citations(section_lines, clean_refs)
    kept = [clean_refs[i] for i in audit["matched_reference_indices"]]
    return kept, audit["unmatched_intext_citations"]
