"""Shared utilities for path resolution, configuration loading, and guide lookup."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def get_repo_root() -> Path:
    """Return the repository root directory containing config/ and scripts/."""
    return Path(__file__).resolve().parent.parent


def load_json(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON file into a dictionary."""
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: Path, data: dict[str, Any]) -> None:
    """Write a dictionary to a UTF-8 JSON file with readable indentation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def clean_name_for_filename(full_name: str) -> str:
    """Format a learner name into CamelCase-like alphanumeric string for filenames."""
    tokens = re.findall(r"[A-Za-z0-9]+", full_name.strip())
    if not tokens:
        return "LearnerName"
    return "".join(token[0].upper() + token[1:] if len(token) > 1 else token.upper() for token in tokens)


def load_faculty_directory(repo_root: Path | None = None) -> dict[str, dict[str, str]]:
    """Parse Common_Inputs_MD/Faculty_Guide_Directory.md into a lookup table by normalized name."""
    root = repo_root or get_repo_root()
    directory_path = root / "Common_Inputs_MD" / "Faculty_Guide_Directory.md"
    guides: dict[str, dict[str, str]] = {}
    if not directory_path.exists():
        return guides

    with directory_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.startswith("|") or "@galgotiasonline.edu.in" not in line:
                continue
            parts = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
            if len(parts) < 3:
                continue
            raw_name = re.sub(r"\*.*?\*", "", parts[1]).strip()
            email = parts[2].strip()
            key = normalize_person_name(raw_name)
            guides[key] = {"name": raw_name, "email": email}
    return guides


def normalize_person_name(name: str) -> str:
    """Normalize honorifics and whitespace for fuzzy faculty name matching."""
    cleaned = re.sub(r"\b(dr|mr|ms|mrs|prof)\.?\b", "", name, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def lookup_guide_email(guide_name: str, repo_root: Path | None = None) -> tuple[str, str]:
    """Match a faculty guide name against the CDOE directory and return (canonical_name, email)."""
    if not guide_name or "MISSING" in guide_name:
        return guide_name, ""
    guides = load_faculty_directory(repo_root)
    target = normalize_person_name(guide_name)
    if target in guides:
        entry = guides[target]
        return entry["name"], entry["email"]
    for key, entry in guides.items():
        if target and (target in key or key in target):
            return entry["name"], entry["email"]
    return guide_name.strip(), ""
