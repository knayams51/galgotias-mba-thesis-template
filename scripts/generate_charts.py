"""Generate clean Chapter 4 PNG charts from analysis_results.json or corpus metrics."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_repo_root, load_json  # noqa: E402

try:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore

    _HAS_MPL = True
except ImportError:
    _HAS_MPL = False


PALETTE = ["#1F4E79", "#2E75B6", "#4472C4", "#548235", "#BF9000", "#C55A11"]


def _load_pil_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/calibrib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _pil_bar_chart(
    title: str,
    labels: list[str],
    values: list[float],
    y_label: str,
    out_path: Path,
    value_fmt: str = "{:.1f}",
    horizontal: bool = False,
) -> None:
    """Render a clean, high-resolution bar chart using Pillow when matplotlib is unavailable."""
    w, h = 1500, 880
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f_title = _load_pil_font(30, bold=True)
    f_axis = _load_pil_font(22, bold=True)
    f_tick = _load_pil_font(19, bold=False)

    draw.text((70, 32), title, fill="#1B365D", font=f_title)
    left, top, right, bottom = (320 if horizontal else 130), 110, w - 90, h - 140
    draw.rectangle([left, top, right, bottom], outline="#D0D7DE", width=2)

    max_val = max(values) * 1.18 if values and max(values) > 0 else 1.0
    n = max(1, len(labels))

    if not horizontal:
        for i in range(6):
            yv = max_val * i / 5.0
            py = int(bottom - (bottom - top) * (yv / max_val))
            draw.line([(left, py), (right, py)], fill="#EAECEF", width=1)
            tick_s = value_fmt.format(yv)
            tw = draw.textlength(tick_s, font=f_tick)
            draw.text((left - tw - 14, py - 11), tick_s, fill="#4A5568", font=f_tick)

        slot_w = (right - left) / n
        bar_w = max(24, min(110, slot_w * 0.54))
        for idx, (lbl, val) in enumerate(zip(labels, values)):
            cx = left + (idx + 0.5) * slot_w
            x0, x1 = int(cx - bar_w / 2), int(cx + bar_w / 2)
            bar_h = int((bottom - top) * (val / max_val))
            y0 = bottom - bar_h
            color = PALETTE[idx % len(PALETTE)]
            draw.rectangle([x0, y0, x1, bottom], fill=color)
            val_txt = value_fmt.format(val)
            vw = draw.textlength(val_txt, font=f_tick)
            draw.text((cx - vw / 2, max(top + 6, y0 - 28)), val_txt, fill="#1B365D", font=f_tick)
            short_lbl = lbl if len(lbl) <= 18 else lbl[:16] + ".."
            lw = draw.textlength(short_lbl, font=f_tick)
            draw.text((cx - lw / 2, bottom + 18), short_lbl, fill="#2D3748", font=f_tick)

        # Vertical rotated Y-axis label
        yw = int(draw.textlength(y_label, font=f_axis)) + 20
        lbl_img = Image.new("RGBA", (yw, 40), (255, 255, 255, 0))
        lbl_draw = ImageDraw.Draw(lbl_img)
        lbl_draw.text((10, 6), y_label, fill="#4A5568", font=f_axis)
        rot = lbl_img.rotate(90, expand=True)
        img.paste(rot, (24, int((top + bottom) / 2 - rot.height / 2)), rot)
    else:
        for i in range(6):
            xv = max_val * i / 5.0
            px = int(left + (right - left) * (xv / max_val))
            draw.line([(px, top), (px, bottom)], fill="#EAECEF", width=1)
            tick_s = value_fmt.format(xv)
            tw = draw.textlength(tick_s, font=f_tick)
            draw.text((px - tw / 2, bottom + 14), tick_s, fill="#4A5568", font=f_tick)

        slot_h = (bottom - top) / n
        bar_h = max(22, min(64, slot_h * 0.56))
        for idx, (lbl, val) in enumerate(zip(labels, values)):
            cy = top + (idx + 0.5) * slot_h
            y0, y1 = int(cy - bar_h / 2), int(cy + bar_h / 2)
            bw = int((right - left) * (val / max_val))
            color = PALETTE[idx % len(PALETTE)]
            draw.rectangle([left, y0, left + bw, y1], fill=color)
            short_lbl = lbl if len(lbl) <= 24 else lbl[:22] + ".."
            lw = draw.textlength(short_lbl, font=f_tick)
            draw.text((left - lw - 14, cy - 11), short_lbl, fill="#2D3748", font=f_tick)
            draw.text((left + bw + 12, cy - 11), value_fmt.format(val), fill="#1B365D", font=f_tick)
        xw = draw.textlength(y_label, font=f_axis)
        draw.text(((left + right) / 2 - xw / 2, h - 55), y_label, fill="#4A5568", font=f_axis)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, dpi=(300, 300))


def _mpl_bar_chart(
    title: str,
    labels: list[str],
    values: list[float],
    y_label: str,
    out_path: Path,
    value_fmt: str = "{:.1f}",
    horizontal: bool = False,
) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=300)
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]
    if horizontal:
        bars = ax.barh(labels, values, color=colors, height=0.55)
        ax.invert_yaxis()
        ax.set_xlabel(y_label, fontsize=10, fontweight="bold")
        for bar, v in zip(bars, values):
            ax.text(v + max(values) * 0.015, bar.get_y() + bar.get_height() / 2, value_fmt.format(v), va="center", fontsize=9)
        ax.set_xlim(0, max(values) * 1.18 if values else 1)
    else:
        bars = ax.bar(labels, values, color=colors, width=0.55)
        ax.set_ylabel(y_label, fontsize=10, fontweight="bold")
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + max(values) * 0.015, value_fmt.format(v), ha="center", fontsize=9)
        ax.set_ylim(0, max(values) * 1.18 if values else 1)
        if any(len(lbl) > 12 for lbl in labels):
            plt.xticks(rotation=18, ha="right")
    ax.set_title(title, fontsize=12, fontweight="bold", color="#1B365D", pad=12)
    ax.grid(axis="x" if horizontal else "y", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def render_bar(
    title: str,
    labels: list[str],
    values: list[float],
    y_label: str,
    out_path: Path,
    value_fmt: str = "{:.1f}",
    horizontal: bool = False,
) -> None:
    """Dispatch chart rendering to matplotlib when available or Pillow fallback."""
    if _HAS_MPL:
        _mpl_bar_chart(title, labels, values, y_label, out_path, value_fmt, horizontal)
    else:
        _pil_bar_chart(title, labels, values, y_label, out_path, value_fmt, horizontal)


def generate_from_analysis(results: dict[str, Any], fig_dir: Path, mode: str) -> list[Path]:
    """Generate Chapter 4 figures from Drafts/analysis_results.json."""
    created: list[Path] = []
    fig_idx = 1

    # Figure 4.1: Primary demographic distribution or first descriptive overview
    demos = results.get("demographics", [])
    if demos:
        d0 = demos[0]
        p = fig_dir / f"Figure_4_{fig_idx}_{d0['variable']}.png"
        render_bar(
            f"Respondent Distribution by {d0['variable']} (N = {results['n_observations']})",
            [r["category"] for r in d0["rows"]],
            [float(r["percentage"]) for r in d0["rows"]],
            "Percentage (%)",
            p,
            value_fmt="{:.1f}%",
        )
        created.append(p)
        fig_idx += 1

    # Figure 4.2: Construct / Variable Mean Scores
    descs = results.get("descriptives", [])
    if descs:
        p = fig_dir / f"Figure_4_{fig_idx}_Variable_Means.png"
        render_bar(
            "Descriptive Mean Comparison Across Study Variables",
            [d["variable"] for d in descs],
            [float(d["mean"]) for d in descs],
            "Mean Value",
            p,
            value_fmt="{:.2f}",
            horizontal=len(descs) > 4,
        )
        created.append(p)
        fig_idx += 1

    # Figure 4.3: Group means from ANOVA hypothesis if present
    for hyp in results.get("hypotheses", []):
        if hyp.get("group_means"):
            gm = hyp["group_means"]
            p = fig_dir / f"Figure_4_{fig_idx}_{hyp['hypothesis']}_Group_Means.png"
            render_bar(
                f"{hyp['hypothesis']}: Group Mean Comparison (p = {hyp['p_display']})",
                [g["group"] for g in gm],
                [float(g["mean"]) for g in gm],
                "Group Mean",
                p,
                value_fmt="{:.2f}",
            )
            created.append(p)
            fig_idx += 1

    # Figure 4.4: Regression Standardized Beta weights if regression ran
    reg = results.get("regression")
    if reg:
        preds = [c for c in reg["coefficients"] if c["term"] != "Intercept" and c["std_beta"] is not None]
        if preds:
            p = fig_dir / f"Figure_4_{fig_idx}_Regression_Predictors.png"
            render_bar(
                f"Standardized Predictor Impact on {reg['target']} (R² = {reg['r2']:.3f})",
                [c["term"] for c in preds],
                [abs(float(c["std_beta"])) for c in preds],
                "Absolute Standardized Beta",
                p,
                value_fmt="{:.3f}",
                horizontal=True,
            )
            created.append(p)
            fig_idx += 1

    return created


def generate_from_literature(metrics: dict[str, Any], fig_dir: Path) -> list[Path]:
    """Generate Chapter 4 charts from a literature corpus summary JSON."""
    created: list[Path] = []
    for idx, chart in enumerate(metrics.get("charts", []), start=1):
        p = fig_dir / f"Figure_4_{idx}_{chart.get('slug', 'Chart')}.png"
        render_bar(
            chart["title"],
            chart["labels"],
            [float(v) for v in chart["values"]],
            chart.get("axis_label", "Count"),
            p,
            value_fmt=chart.get("value_fmt", "{:.0f}"),
            horizontal=bool(chart.get("horizontal", False)),
        )
        created.append(p)
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Chapter 4 PNG figures.")
    parser.add_argument("--mode", choices=["survey", "secondary", "literature"], default="survey")
    parser.add_argument("--results", default="Drafts/analysis_results.json", help="Input JSON path.")
    args = parser.parse_args()

    root = get_repo_root()
    in_path = Path(args.results)
    if not in_path.is_absolute():
        in_path = root / in_path
    data = load_json(in_path)
    fig_dir = root / "Drafts" / "Figures"

    if args.mode == "literature":
        files = generate_from_literature(data, fig_dir)
    else:
        files = generate_from_analysis(data, fig_dir, args.mode)

    for f in files:
        print(f"Generated figure: {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
