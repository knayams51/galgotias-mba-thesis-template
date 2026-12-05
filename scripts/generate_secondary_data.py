"""Prepare secondary quantitative / financial / macroeconomic datasets for analysis."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_repo_root, load_json  # noqa: E402


def ingest_raw_file(raw_path: Path, out_dir: Path) -> Path:
    """Clean and normalize a real raw CSV or Excel dataset into Data/processed/secondary_data.csv."""
    if raw_path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(raw_path)
    else:
        df = pd.read_csv(raw_path)
    df.columns = [str(c).strip().replace(" ", "_") for c in df.columns]
    df = df.dropna(how="all")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_out = out_dir / "secondary_data.csv"
    df.to_csv(csv_out, index=False, encoding="utf-8-sig")
    return csv_out


def fetch_worldbank_series(indicator: str, countries: list[str], start_year: int, end_year: int, out_dir: Path) -> Path:
    """Fetch official indicator data from the public World Bank v2 API."""
    country_str = ";".join(c.strip().upper() for c in countries)
    url = f"https://api.worldbank.org/v2/country/{country_str}/indicator/{indicator}?date={start_year}:{end_year}&format=json&per_page=1000"
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise RuntimeError(f"No World Bank observations returned for indicator {indicator}")

    records = []
    for entry in payload[1]:
        if entry.get("value") is None:
            continue
        records.append(
            {
                "Country_Code": entry["countryiso3code"],
                "Country_Name": entry["country"]["value"],
                "Year": int(entry["date"]),
                "Indicator_ID": indicator,
                "Indicator_Name": entry["indicator"]["value"],
                "Value": float(entry["value"]),
            }
        )
    df = pd.DataFrame(records).sort_values(["Country_Code", "Year"]).reset_index(drop=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_out = out_dir / "secondary_data.csv"
    df.to_csv(csv_out, index=False, encoding="utf-8-sig")
    return csv_out


def generate_panel_from_schema(schema: dict[str, Any], out_dir: Path, seed_override: int | None = None) -> Path:
    """Build a structured Entity x Year secondary panel dataset from schema."""
    seed = int(seed_override if seed_override is not None else schema.get("random_seed", 42))
    rng = np.random.default_rng(seed)

    entities = schema.get("entities", [f"Entity_{i}" for i in range(1, 11)])
    years = schema.get("years", [2020, 2021, 2022, 2023, 2024, 2025])
    rows = [{"Entity": ent, "Year": yr} for ent in entities for yr in years]
    df = pd.DataFrame(rows)
    n = len(df)

    # Entity-level fixed effect so panel observations have realistic firm heterogeneity
    entity_effect = {ent: float(rng.normal(0.0, 0.35)) for ent in entities}
    ent_vec = df["Entity"].map(entity_effect).to_numpy()

    variables = schema.get("variables", [])
    independents = [v for v in variables if v.get("role", "independent") != "dependent"]
    dependents = [v for v in variables if v.get("role") == "dependent"]

    for var in independents:
        mean = float(var.get("mean", 10.0))
        sd = float(var.get("sd", 3.0))
        vals = mean + sd * (0.5 * ent_vec + rng.normal(0.0, 1.0, size=n))
        lo = var.get("min")
        hi = var.get("max")
        if lo is not None:
            vals = np.maximum(float(lo), vals)
        if hi is not None:
            vals = np.minimum(float(hi), vals)
        df[var["name"]] = np.round(vals, 4)

    for var in dependents:
        base = float(var.get("base", 1.0))
        noise_sd = float(var.get("noise_sd", 0.3))
        vals = np.full(n, base, dtype=float) + 0.3 * ent_vec + rng.normal(0.0, noise_sd, size=n)
        for pred_name, beta in var.get("beta_from", {}).items():
            if pred_name in df.columns:
                vals += float(beta) * df[pred_name].to_numpy(dtype=float)
        df[var["name"]] = np.round(vals, 4)

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_out = out_dir / "secondary_data.csv"
    xlsx_out = out_dir / "secondary_data.xlsx"
    dict_out = out_dir / "data_dictionary.md"

    df.to_csv(csv_out, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx_out, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Secondary_Panel", index=False)

    dict_lines = [
        f"# Secondary Dataset Dictionary — {schema.get('study_title', 'Secondary Empirical Study')}",
        "",
        f"- **Observations (`N`):** `{len(df)}` ({len(entities)} entities × {len(years)} years)",
        f"- **CSV Output:** `Data/processed/{csv_out.name}`",
        "",
        "| Variable | Role | Summary Range / Specification |",
        "| --- | --- | --- |",
        "| `Entity` | Panel ID | Cross-sectional unit |",
        "| `Year` | Time Index | Observation year |",
    ]
    for v in variables:
        dict_lines.append(f"| `{v['name']}` | {v.get('role', 'variable')} | min={v.get('min', '—')}, max={v.get('max', '—')} |")
    dict_out.write_text("\n".join(dict_lines) + "\n", encoding="utf-8")
    return csv_out


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare secondary quantitative/financial datasets.")
    parser.add_argument("--raw", help="Path to a raw CSV/XLSX dataset to clean and save.")
    parser.add_argument("--worldbank-indicator", help="World Bank indicator code, e.g. NY.GDP.MKTP.KD.ZG.")
    parser.add_argument("--countries", default="IND,USA,GBR", help="Comma-separated ISO3 country codes.")
    parser.add_argument("--years", default="2015:2025", help="Year range start:end.")
    parser.add_argument("--schema", default="config/secondary_schema.example.json", help="Panel schema JSON path.")
    parser.add_argument("--seed", type=int, default=None, help="Optional random seed override.")
    args = parser.parse_args()

    root = get_repo_root()
    out_dir = root / "Data" / "processed"

    if args.raw:
        raw_path = Path(args.raw)
        if not raw_path.is_absolute():
            raw_path = root / raw_path
        out = ingest_raw_file(raw_path, out_dir)
        print(f"Normalized raw dataset -> {out}")
        return 0

    if args.worldbank_indicator:
        start_y, end_y = [int(y) for y in args.years.split(":", 1)]
        countries = [c.strip() for c in args.countries.split(",") if c.strip()]
        out = fetch_worldbank_series(args.worldbank_indicator, countries, start_y, end_y, out_dir)
        print(f"Fetched World Bank data -> {out}")
        return 0

    schema_path = Path(args.schema)
    if not schema_path.is_absolute():
        schema_path = root / schema_path
    schema = load_json(schema_path)
    out = generate_panel_from_schema(schema, out_dir, seed_override=args.seed)
    print(f"Generated secondary panel dataset -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
