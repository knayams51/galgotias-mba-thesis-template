"""Generate a realistic, objective-mapped primary survey dataset and data dictionary."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_repo_root, load_json  # noqa: E402


def _zscore(arr: np.ndarray) -> np.ndarray:
    sd = float(np.std(arr))
    return (arr - float(np.mean(arr))) / sd if sd > 0 else np.zeros_like(arr)


def generate_survey_dataframe(schema: dict[str, Any], seed_override: int | None = None, n_override: int | None = None) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Generate demographic variables, Likert items, and composite construct scores from schema."""
    n = int(n_override or schema.get("target_sample_size", 150))
    seed = int(seed_override if seed_override is not None else schema.get("random_seed", 42))
    rng = np.random.default_rng(seed)

    rows: dict[str, Any] = {"Respondent_ID": [f"R{idx:03d}" for idx in range(1, n + 1)]}
    for demo in schema.get("demographics", []):
        cats = demo["categories"]
        weights = np.array(demo.get("weights", [1.0] * len(cats)), dtype=float)
        weights /= weights.sum()
        rows[demo["name"]] = rng.choice(cats, size=n, p=weights)

    df = pd.DataFrame(rows)
    latent_scores: dict[str, np.ndarray] = {}
    codebook: list[dict[str, str]] = [
        {"column": demo["name"], "role": "Demographic", "scale": "Nominal/Ordinal", "prompt": " / ".join(demo["categories"])}
        for demo in schema.get("demographics", [])
    ]

    constructs = schema.get("constructs", [])
    independents = [c for c in constructs if c.get("role", "independent") != "dependent"]
    dependents = [c for c in constructs if c.get("role") == "dependent"]

    shared_method = rng.normal(0.0, 1.0, size=n)
    for c in independents:
        # Mild realistic positive inter-predictor correlation (~0.25-0.35)
        raw_latent = 0.45 * shared_method + np.sqrt(1 - 0.45 ** 2) * rng.normal(0.0, 1.0, size=n)
        latent_scores[c["code"]] = _zscore(raw_latent)

    for c in dependents:
        beta_map = c.get("beta_from", {})
        signal = np.zeros(n, dtype=float)
        for pred_code, beta in beta_map.items():
            if pred_code in latent_scores:
                signal += float(beta) * latent_scores[pred_code]
        shift_cfg = c.get("group_shift")
        if shift_cfg and shift_cfg.get("column") in df.columns:
            col_vals = df[shift_cfg["column"]].astype(str)
            for grp, shift in shift_cfg.items():
                if grp == "column":
                    continue
                signal[col_vals == str(grp)] += float(shift)
        noise = rng.normal(0.0, 0.65, size=n)
        latent_scores[c["code"]] = _zscore(signal + noise)

    for c in constructs:
        code = c["code"]
        k = int(c.get("items", 4))
        mean_target = float(c.get("mean_target", 3.7))
        sd_target = float(c.get("sd_target", 0.75))
        loading = float(c.get("factor_loading", 0.78))
        loading = max(0.45, min(0.92, loading))
        err_sd = float(np.sqrt(1.0 - loading ** 2))
        prompts = c.get("item_prompts", [])

        item_cols: list[str] = []
        for idx in range(1, k + 1):
            col_name = f"{code}_{idx}"
            z_item = loading * latent_scores[code] + err_sd * rng.normal(0.0, 1.0, size=n)
            cont = mean_target + sd_target * z_item
            likert = np.clip(np.rint(cont), 1, 5).astype(int)
            df[col_name] = likert
            item_cols.append(col_name)
            prompt = prompts[idx - 1] if idx - 1 < len(prompts) else f"{c['name']} indicator item {idx}"
            codebook.append(
                {
                    "column": col_name,
                    "role": f"{c['name']} ({c.get('role', 'construct')})",
                    "scale": "5-point Likert (1=Strongly Disagree .. 5=Strongly Agree)",
                    "prompt": prompt,
                }
            )
        df[f"{code}_Mean"] = np.round(df[item_cols].mean(axis=1), 4)
        codebook.append(
            {
                "column": f"{code}_Mean",
                "role": f"{c['name']} Composite Mean",
                "scale": "Continuous (1.00–5.00)",
                "prompt": f"Mean of {', '.join(item_cols)}",
            }
        )

    return df, codebook


def write_outputs(df: pd.DataFrame, codebook: list[dict[str, str]], schema: dict[str, Any], out_dir: Path) -> None:
    """Save CSV, formatted Excel workbook, and Markdown data dictionary / Appendix A prompt table."""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "survey_responses.csv"
    xlsx_path = out_dir / "survey_responses.xlsx"
    dict_path = out_dir / "data_dictionary.md"

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    codebook_df = pd.DataFrame(codebook)
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Survey_Responses", index=False)
        codebook_df.to_excel(writer, sheet_name="Data_Dictionary", index=False)

    lines = [
        f"# Survey Data Dictionary — {schema.get('study_title', 'MBA Study')}",
        "",
        f"- **Sample Size (`N`):** `{len(df)}`",
        f"- **CSV Output:** `Data/processed/{csv_path.name}`",
        f"- **Excel Workbook:** `Data/processed/{xlsx_path.name}`",
        "",
        "| Column | Construct / Role | Scale | Questionnaire Item / Categories |",
        "| --- | --- | --- | --- |",
    ]
    for row in codebook:
        lines.append(f"| `{row['column']}` | {row['role']} | {row['scale']} | {row['prompt']} |")
    dict_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate structured survey dataset from a JSON schema.")
    parser.add_argument("--schema", default="config/survey_schema.example.json", help="Path to survey schema JSON.")
    parser.add_argument("--seed", type=int, default=None, help="Override random seed.")
    parser.add_argument("--n", type=int, default=None, help="Override sample size.")
    args = parser.parse_args()

    root = get_repo_root()
    schema_path = Path(args.schema)
    if not schema_path.is_absolute():
        schema_path = root / schema_path
    schema = load_json(schema_path)

    df, codebook = generate_survey_dataframe(schema, seed_override=args.seed, n_override=args.n)
    out_dir = root / "Data" / "processed"
    write_outputs(df, codebook, schema, out_dir)
    print(f"Generated survey dataset: {len(df)} rows, {len(df.columns)} columns -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
