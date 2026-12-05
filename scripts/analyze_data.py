"""Run descriptive, reliability, correlation, ANOVA/t-test/Chi-square, and OLS regression analyses."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_repo_root, load_json, save_json  # noqa: E402
from stats_math import (  # noqa: E402
    chi_square_independence,
    cronbach_alpha,
    independent_ttest,
    ols_regression,
    oneway_anova,
    pearson_corr,
)


def _fmt_p(p: float) -> str:
    if p < 0.001:
        return "< 0.001"
    return f"{p:.4f}"


def compute_demographics(df: pd.DataFrame, demo_cols: list[str]) -> list[dict[str, Any]]:
    """Build Table 4.1 frequency & percentage tables for categorical columns."""
    tables: list[dict[str, Any]] = []
    n = len(df)
    for col in demo_cols:
        if col not in df.columns:
            continue
        vc = df[col].astype(str).value_counts(dropna=False)
        rows = [
            {
                "category": str(cat),
                "frequency": int(cnt),
                "percentage": round(100.0 * int(cnt) / n, 2) if n else 0.0,
            }
            for cat, cnt in vc.items()
        ]
        tables.append({"variable": col, "total": int(n), "rows": rows})
    return tables


def compute_reliability(df: pd.DataFrame, schema: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Compute Cronbach's alpha for multi-item Likert constructs (Section 3.5)."""
    results: list[dict[str, Any]] = []
    if schema and "constructs" in schema:
        for c in schema["constructs"]:
            code = c["code"]
            item_cols = [col for col in df.columns if re.match(rf"^{re.escape(code)}_\d+$", col)]
            if len(item_cols) >= 2:
                alpha = cronbach_alpha(df[item_cols].to_numpy(dtype=float))
                results.append(
                    {
                        "code": code,
                        "construct": c["name"],
                        "n_items": len(item_cols),
                        "n_obs": len(df),
                        "cronbach_alpha": round(alpha, 4),
                        "interpretation": "Acceptable (>= 0.70)" if alpha >= 0.70 else "Below 0.70 threshold",
                    }
                )
        return results

    # Fallback auto-detection by prefix_digit pattern
    grouped: dict[str, list[str]] = {}
    for col in df.columns:
        m = re.match(r"^([A-Za-z0-9]+)_(\d+)$", col)
        if m:
            grouped.setdefault(m.group(1), []).append(col)
    for code, cols in grouped.items():
        if len(cols) >= 2:
            alpha = cronbach_alpha(df[cols].to_numpy(dtype=float))
            results.append(
                {
                    "code": code,
                    "construct": code,
                    "n_items": len(cols),
                    "n_obs": len(df),
                    "cronbach_alpha": round(alpha, 4),
                    "interpretation": "Acceptable (>= 0.70)" if alpha >= 0.70 else "Below 0.70 threshold",
                }
            )
    return results


def compute_descriptives(df: pd.DataFrame, numeric_cols: list[str]) -> list[dict[str, Any]]:
    """Compute N, Mean, SD, Median, Min, and Max for continuous/composite variables."""
    rows = []
    for col in numeric_cols:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            continue
        rows.append(
            {
                "variable": col,
                "n": int(len(series)),
                "mean": round(float(series.mean()), 4),
                "sd": round(float(series.std(ddof=1)), 4) if len(series) > 1 else 0.0,
                "median": round(float(series.median()), 4),
                "min": round(float(series.min()), 4),
                "max": round(float(series.max()), 4),
            }
        )
    return rows


def compute_correlation_matrix(df: pd.DataFrame, numeric_cols: list[str]) -> dict[str, Any]:
    """Compute pairwise Pearson r and p-value matrix."""
    cols = [c for c in numeric_cols if c in df.columns]
    matrix: list[dict[str, Any]] = []
    for i, c1 in enumerate(cols):
        for c2 in cols[i + 1 :]:
            res = pearson_corr(df[c1].to_numpy(dtype=float), df[c2].to_numpy(dtype=float))
            matrix.append(
                {
                    "var1": c1,
                    "var2": c2,
                    "r": round(res["r"], 4),
                    "t": round(res["t"], 4),
                    "p": round(res["p"], 6),
                    "significant_05": bool(res["p"] < 0.05),
                }
            )
    return {"variables": cols, "pairs": matrix}


def evaluate_hypotheses(df: pd.DataFrame, schema: dict[str, Any] | None) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Run hypothesis tests declared in schema and return summary rows + detailed regression output."""
    if not schema or not schema.get("hypotheses"):
        return [], None

    summary_rows: list[dict[str, Any]] = []
    regression_detail: dict[str, Any] | None = None

    for hyp in schema["hypotheses"]:
        hid = hyp["id"]
        stmt = hyp["statement"]
        test_type = hyp["test"].lower()

        if test_type == "pearson":
            x_col, y_col = hyp["x"], hyp["y"]
            res = pearson_corr(df[x_col].to_numpy(dtype=float), df[y_col].to_numpy(dtype=float))
            p_val = res["p"]
            summary_rows.append(
                {
                    "hypothesis": hid,
                    "statement": stmt,
                    "test_used": f"Pearson Correlation (r = {res['r']:.3f})",
                    "statistic": round(res["r"], 4),
                    "p_value": round(p_val, 6),
                    "p_display": _fmt_p(p_val),
                    "result": "Rejected" if p_val < 0.05 else "Not rejected",
                    "group_means": None,
                }
            )
        elif test_type == "anova":
            grp_col, tgt_col = hyp["group_col"], hyp["target_col"]
            grouped = []
            grp_means = []
            for label, sub in df.groupby(grp_col, sort=False):
                vals = sub[tgt_col].to_numpy(dtype=float)
                grouped.append(vals)
                grp_means.append(
                    {
                        "group": str(label),
                        "n": int(len(vals)),
                        "mean": round(float(np.mean(vals)), 4),
                        "sd": round(float(np.std(vals, ddof=1)), 4) if len(vals) > 1 else 0.0,
                    }
                )
            res = oneway_anova(grouped)
            p_val = res["p"]
            summary_rows.append(
                {
                    "hypothesis": hid,
                    "statement": stmt,
                    "test_used": f"One-way ANOVA (F({res['df1']}, {res['df2']}) = {res['f']:.3f})",
                    "statistic": round(res["f"], 4),
                    "p_value": round(p_val, 6),
                    "p_display": _fmt_p(p_val),
                    "result": "Rejected" if p_val < 0.05 else "Not rejected",
                    "group_means": grp_means,
                }
            )
        elif test_type == "ttest":
            grp_col, tgt_col = hyp["group_col"], hyp["target_col"]
            levels = list(df[grp_col].dropna().unique())[:2]
            res = independent_ttest(
                df.loc[df[grp_col] == levels[0], tgt_col].to_numpy(dtype=float),
                df.loc[df[grp_col] == levels[1], tgt_col].to_numpy(dtype=float),
            )
            p_val = res["p"]
            summary_rows.append(
                {
                    "hypothesis": hid,
                    "statement": stmt,
                    "test_used": f"Independent t-test (t = {res['t']:.3f})",
                    "statistic": round(res["t"], 4),
                    "p_value": round(p_val, 6),
                    "p_display": _fmt_p(p_val),
                    "result": "Rejected" if p_val < 0.05 else "Not rejected",
                    "group_means": None,
                }
            )
        elif test_type == "chi_square":
            ctab = pd.crosstab(df[hyp["col_a"]], df[hyp["col_b"]])
            res = chi_square_independence(ctab.to_numpy(dtype=float))
            p_val = res["p"]
            summary_rows.append(
                {
                    "hypothesis": hid,
                    "statement": stmt,
                    "test_used": f"Chi-square (χ²({res['df']}) = {res['chi2']:.3f})",
                    "statistic": round(res["chi2"], 4),
                    "p_value": round(p_val, 6),
                    "p_display": _fmt_p(p_val),
                    "result": "Rejected" if p_val < 0.05 else "Not rejected",
                    "group_means": None,
                }
            )
        elif test_type == "regression":
            preds = hyp["predictors"]
            tgt = hyp["target"]
            reg = ols_regression(df[preds].to_numpy(dtype=float), df[tgt].to_numpy(dtype=float), preds)
            reg["target"] = tgt
            reg["predictors"] = preds
            regression_detail = reg
            p_val = reg["model_p"]
            summary_rows.append(
                {
                    "hypothesis": hid,
                    "statement": stmt,
                    "test_used": f"Multiple OLS Regression (R² = {reg['r2']:.3f}, F = {reg['f']:.3f})",
                    "statistic": round(reg["f"], 4),
                    "p_value": round(p_val, 6),
                    "p_display": _fmt_p(p_val),
                    "result": "Rejected" if p_val < 0.05 else "Not rejected",
                    "group_means": None,
                }
            )

    return summary_rows, regression_detail


def render_markdown_report(results: dict[str, Any]) -> str:
    """Format analysis results into clean Markdown tables ready for Chapters 3 and 4."""
    lines = [
        f"# Statistical Analysis Summary (`N = {results['n_observations']}`)",
        "",
        f"- **Dataset:** `{results['input_file']}`",
        "",
    ]

    if results["reliability"]:
        lines.extend(
            [
                "## 1. Reliability Analysis (For Section 3.5)",
                "",
                "| Construct Code | Construct Name | Items (`k`) | Cronbach's Alpha | Assessment |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for r in results["reliability"]:
            lines.append(
                f"| `{r['code']}` | {r['construct']} | {r['n_items']} | {r['cronbach_alpha']:.4f} | {r['interpretation']} |"
            )
        lines.append("")

    if results["demographics"]:
        lines.extend(
            [
                "## 2. Demographic / Categorical Profile (Table 4.1)",
                "",
                "| Variable | Category | Frequency | Percentage (%) |",
                "| --- | --- | --- | --- |",
            ]
        )
        for blk in results["demographics"]:
            for idx, r in enumerate(blk["rows"]):
                v_label = blk["variable"] if idx == 0 else ""
                lines.append(f"| {v_label} | {r['category']} | {r['frequency']} | {r['percentage']:.2f} |")
        lines.append(f"| **Total** | | **{results['n_observations']}** | **100.00** |")
        lines.append("")

    if results["descriptives"]:
        lines.extend(
            [
                "## 3. Descriptive Statistics",
                "",
                "| Variable | N | Mean | Std. Dev. | Median | Min | Max |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for d in results["descriptives"]:
            lines.append(
                f"| `{d['variable']}` | {d['n']} | {d['mean']:.4f} | {d['sd']:.4f} | {d['median']:.4f} | {d['min']:.4f} | {d['max']:.4f} |"
            )
        lines.append("")

    if results["correlations"]["pairs"]:
        lines.extend(
            [
                "## 4. Pearson Correlation Matrix",
                "",
                "| Variable 1 | Variable 2 | Pearson `r` | `t` | `p`-value | Significant (`α = 0.05`) |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for p in results["correlations"]["pairs"]:
            lines.append(
                f"| `{p['var1']}` | `{p['var2']}` | {p['r']:.4f} | {p['t']:.4f} | {_fmt_p(p['p'])} | {'Yes' if p['significant_05'] else 'No'} |"
            )
        lines.append("")

    reg = results.get("regression")
    if reg:
        lines.extend(
            [
                f"## 5. Multiple Regression Model (Target: `{reg['target']}`)",
                "",
                f"- **$R$:** `{reg['r']:.4f}` | **$R^2$:** `{reg['r2']:.4f}` | **Adjusted $R^2$:** `{reg['adj_r2']:.4f}` | **$F({reg['df1']}, {reg['df2']})$:** `{reg['f']:.4f}` | **$p$:** `{_fmt_p(reg['model_p'])}`",
                "",
                "| Predictor | Unstandardized `B` | Std. Error | Standardized `Beta` | `t` | `p`-value | VIF |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for c in reg["coefficients"]:
            beta_str = f"{c['std_beta']:.4f}" if c["std_beta"] is not None else "—"
            vif_str = f"{c['vif']:.3f}" if c["vif"] is not None else "—"
            lines.append(
                f"| `{c['term']}` | {c['b']:.4f} | {c['se']:.4f} | {beta_str} | {c['t']:.4f} | {_fmt_p(c['p'])} | {vif_str} |"
            )
        lines.append("")

    if results["hypotheses"]:
        lines.extend(
            [
                "## 6. Summary of Hypothesis Testing (Table 4.x — Section 4.6)",
                "",
                "| Hypothesis | Statement | Test Used | p-value | Result |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for h in results["hypotheses"]:
            lines.append(
                f"| {h['hypothesis']} | {h['statement']} | {h['test_used']} | {h['p_display']} | {h['result']} |"
            )
        lines.append("")

    return "\n".join(lines)


def run_analysis(input_csv: Path, schema: dict[str, Any] | None, root: Path) -> dict[str, Any]:
    """Execute full statistical suite and save JSON + Markdown outputs."""
    df = pd.read_csv(input_csv)
    if schema and "demographics" in schema:
        demo_cols = [d["name"] for d in schema["demographics"]]
    else:
        demo_cols = [
            c
            for c in df.select_dtypes(exclude=[np.number]).columns
            if not c.endswith("_ID") and df[c].nunique() <= 20
        ]

    if schema and "constructs" in schema:
        metric_cols = [f"{c['code']}_Mean" for c in schema["constructs"] if f"{c['code']}_Mean" in df.columns]
    elif schema and "variables" in schema:
        metric_cols = [v["name"] for v in schema["variables"] if v["name"] in df.columns]
    else:
        metric_cols = [
            c
            for c in df.select_dtypes(include=[np.number]).columns
            if c.lower() not in {"year"} and not re.match(r"^[A-Za-z0-9]+_\d+$", c)
        ]

    reliability = compute_reliability(df, schema)
    demographics = compute_demographics(df, demo_cols)
    descriptives = compute_descriptives(df, metric_cols)
    correlations = compute_correlation_matrix(df, metric_cols)
    hypotheses, regression = evaluate_hypotheses(df, schema)

    results = {
        "input_file": str(input_csv.relative_to(root)) if input_csv.is_relative_to(root) else str(input_csv),
        "n_observations": int(len(df)),
        "reliability": reliability,
        "demographics": demographics,
        "descriptives": descriptives,
        "correlations": correlations,
        "regression": regression,
        "hypotheses": hypotheses,
    }
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze processed survey or secondary CSV datasets.")
    parser.add_argument("--input", required=True, help="Path to processed CSV file.")
    parser.add_argument("--schema", default=None, help="Optional schema JSON defining constructs and hypotheses.")
    args = parser.parse_args()

    root = get_repo_root()
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = root / input_path
    schema = None
    if args.schema:
        sp = Path(args.schema)
        if not sp.is_absolute():
            sp = root / sp
        schema = load_json(sp)

    results = run_analysis(input_path, schema, root)
    json_out = root / "Drafts" / "analysis_results.json"
    md_out = root / "Drafts" / "Data_Analysis_Summary.md"
    save_json(json_out, results)
    md_out.write_text(render_markdown_report(results), encoding="utf-8")

    print(f"Analysis complete (N={results['n_observations']}) -> {json_out}")
    print(f"Markdown tables ready -> {md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
