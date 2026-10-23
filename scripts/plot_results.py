#!/usr/bin/env python3
"""Draw the proposal's key result figures (section 11.3) from registered records only.

Inputs are ``results/index.jsonl``, each ``run_record.json`` and, for training curves,
the ``training_metrics.jsonl`` of the recorded training run. Nothing is estimated or
filled in: a figure without registered data is listed under ``skipped``.

Figures (dependency-free SVG plus ``figures.json`` with every plotted value):
  1 method_progression   mean +- SD binary macro-F1 per arm (B0 -> B2-1 -> B3 -> B4 ...)
  2 teacher_budget       F1 vs Teacher tokens (needs ``record_run.py --accounting``)
  3 gpu_hours            F1 vs training GPU hours
  4 zero_advantage       zero-advantage rate and effective gradient ratio vs training step
  5 under_over_block     under-blocking vs over-blocking rate per run
The proposal's sixth figure (Teacher 14B vs 32B) is out of scope: the Teacher is fixed.
"""
from __future__ import annotations

import argparse
import json
import statistics
from html import escape
from pathlib import Path

from policy_rlaif.io import read_json, read_jsonl, write_json

ROOT = Path(__file__).resolve().parents[1]
ARM_ORDER = ["B0", "B1", "B2-1", "B2-2", "B3", "B3p", "B4", "B4_no_dynamic", "B5"]
COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#17becf"]
W, H, L, R, T, B = 640, 400, 70, 20, 40, 60


def label(row: dict) -> str:
    """Arm label; B1 records are distinguished by model."""
    return f"{row['arm']} ({row['model'].split('/')[-1]})" if row["arm"] == "B1" else row["arm"]


def order_key(name: str) -> tuple:
    """Sort labels by the proposal's method progression."""
    arm = name.split(" ")[0]
    return (ARM_ORDER.index(arm) if arm in ARM_ORDER else len(ARM_ORDER), name)


def load_runs(root: Path, split: str) -> list[dict]:
    """Return one entry per registered record that has the requested split."""
    index = root / "results/index.jsonl"
    runs = []
    for row in read_jsonl(index) if index.is_file() else []:
        record = read_json(root / row["record"])
        evaluation = record.get("evaluations", {}).get(split)
        if evaluation is None:
            continue
        runs.append({"label": label(row), "arm": row["arm"], "seed": row.get("seed"),
                     "headline": evaluation["headline"], "costs": record.get("costs", {}),
                     "run_dir": (record.get("training") or {}).get("run_dir")})
    return runs


def scale(values: list[float], low: float, high: float):
    """Linear map with padding; a constant series is centered."""
    lo, hi = min(values), max(values)
    if hi == lo:
        lo, hi = lo - 0.5 if lo else -0.5, hi + 0.5 if hi else 0.5
    pad = (hi - lo) * 0.05
    lo, hi = lo - pad, hi + pad
    return (lambda v: low + (v - lo) / (hi - lo) * (high - low)), lo, hi


def svg(title: str, xlabel: str, ylabel: str, body: list[str], xticks: list[tuple], yticks: list[tuple],
        legend: list[tuple[str, str]] = ()) -> str:
    """Assemble one chart with axes, ticks, labels and an optional legend."""
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
             f'<rect width="{W}" height="{H}" fill="white"/>',
             f'<text x="{W/2}" y="20" text-anchor="middle" font-size="14">{escape(title)}</text>',
             f'<line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="black"/>',
             f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="black"/>',
             f'<text x="{(L+W-R)/2}" y="{H-12}" text-anchor="middle">{escape(xlabel)}</text>',
             f'<text x="16" y="{(T+H-B)/2}" text-anchor="middle" transform="rotate(-90 16 {(T+H-B)/2})">{escape(ylabel)}</text>']
    for x, text in xticks:
        parts.append(f'<line x1="{x:.1f}" y1="{H-B}" x2="{x:.1f}" y2="{H-B+4}" stroke="black"/>'
                     f'<text x="{x:.1f}" y="{H-B+16}" text-anchor="middle">{escape(text)}</text>')
    for y, text in yticks:
        parts.append(f'<line x1="{L-4}" y1="{y:.1f}" x2="{L}" y2="{y:.1f}" stroke="black"/>'
                     f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end">{escape(text)}</text>')
    for i, (color, text) in enumerate(legend):
        y = T + 4 + 14 * i
        parts.append(f'<rect x="{W-R-150}" y="{y}" width="10" height="10" fill="{color}"/>'
                     f'<text x="{W-R-136}" y="{y+9}">{escape(text)}</text>')
    return "\n".join(parts + body + ["</svg>"]) + "\n"


def ticks(fy, lo: float, hi: float, n: int = 5, fmt: str = "{:.2f}") -> list[tuple]:
    """Evenly spaced numeric ticks."""
    return [(fy(lo + (hi - lo) * i / n), fmt.format(lo + (hi - lo) * i / n)) for i in range(n + 1)]


def scatter(title: str, xlabel: str, ylabel: str, points: list[tuple[float, float, str]], xfmt="{:.2f}") -> str:
    """Scatter of (x, y, label) points coloured by label."""
    names = sorted({p[2] for p in points}, key=order_key)
    color = {name: COLORS[i % len(COLORS)] for i, name in enumerate(names)}
    fx, xlo, xhi = scale([p[0] for p in points], L, W - R)
    fy, ylo, yhi = scale([p[1] for p in points], H - B, T)
    body = [f'<circle cx="{fx(x):.1f}" cy="{fy(y):.1f}" r="4" fill="{color[name]}"><title>{escape(name)}</title></circle>'
            for x, y, name in points]
    return svg(title, xlabel, ylabel, body, ticks(fx, xlo, xhi, fmt=xfmt), ticks(fy, ylo, yhi),
               [(color[n], n) for n in names])


def method_progression(runs: list[dict], split: str):
    """Mean and sample SD of binary macro-F1 per arm label, in method order."""
    groups: dict[str, list[float]] = {}
    for run in runs:
        value = run["headline"].get("decision_binary_macro_f1")
        if value is not None:
            groups.setdefault(run["label"], []).append(value)
    if not groups:
        return None, None
    names = sorted(groups, key=order_key)
    data = [{"label": n, "n": len(groups[n]), "mean": statistics.fmean(groups[n]),
             "sd": statistics.stdev(groups[n]) if len(groups[n]) > 1 else None} for n in names]
    top = max(d["mean"] + (d["sd"] or 0) for d in data)
    fy, ylo, yhi = scale([0.0, top], H - B, T)
    step = (W - R - L) / len(data)
    body, xticks = [], []
    for i, d in enumerate(data):
        x = L + step * (i + 0.5)
        body.append(f'<rect x="{x-step*0.3:.1f}" y="{fy(d["mean"]):.1f}" width="{step*0.6:.1f}" '
                    f'height="{fy(0)-fy(d["mean"]):.1f}" fill="{COLORS[i % len(COLORS)]}"/>')
        if d["sd"] is not None:
            body.append(f'<line x1="{x:.1f}" y1="{fy(d["mean"]-d["sd"]):.1f}" x2="{x:.1f}" y2="{fy(d["mean"]+d["sd"]):.1f}" stroke="black"/>')
        xticks.append((x, d["label"]))
    return svg(f"Performance by method ({split})", "arm", "binary macro-F1 (mean, SD over seeds)",
               body, xticks, ticks(fy, ylo, yhi)), data


def cost_scatter(runs: list[dict], key: str, xlabel: str, title: str, xfmt: str):
    """F1 against one recorded cost; runs without that cost are omitted."""
    points = [(r["costs"][key], r["headline"]["decision_binary_macro_f1"], r["label"]) for r in runs
              if r["costs"].get(key) is not None and r["headline"].get("decision_binary_macro_f1") is not None]
    if not points:
        return None, None
    return scatter(title, xlabel, "binary macro-F1", points, xfmt), [
        {"label": n, key: x, "decision_binary_macro_f1": y} for x, y, n in points]


def zero_advantage(runs: list[dict], root: Path):
    """Plot the nonzero-advantage group proxy, not measured gradient magnitude."""
    series = []
    for run in runs:
        if not run["run_dir"]:
            continue
        path = root / run["run_dir"] / "training_metrics.jsonl"
        if not path.is_file():
            continue
        rows = [r for r in read_jsonl(path) if r.get("zero_advantage_all_attempts_ratio") is not None]
        if rows:
            series.append({"label": f"{run['label']} s{run['seed']}",
                           "steps": [r["step"] for r in rows],
                           "zero_advantage_rate": [r["zero_advantage_all_attempts_ratio"] for r in rows],
                           "effective_gradient_ratio_definition": "nonzero_advantage_group_proxy_not_gradient_norm",
                           "effective_gradient_ratio": [1 - r["zero_advantage_all_attempts_ratio"] for r in rows]})
    if not series:
        return None, None
    series.sort(key=lambda s: order_key(s["label"]))
    fx, xlo, xhi = scale([x for s in series for x in s["steps"]], L, W - R)
    fy, ylo, yhi = scale([0.0, 1.0], H - B, T)
    body, legend = [], []
    for i, s in enumerate(series):
        color = COLORS[i % len(COLORS)]
        for key, dash in (("zero_advantage_rate", ""), ("effective_gradient_ratio", ' stroke-dasharray="4 3"')):
            pts = " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in zip(s["steps"], s[key]))
            body.append(f'<polyline points="{pts}" fill="none" stroke="{color}"{dash}/>')
        legend.append((color, s["label"]))
    return svg("Zero-advantage rate (solid) / effective gradient ratio (dashed)", "training step", "ratio",
               body, ticks(fx, xlo, xhi, fmt="{:.0f}"), ticks(fy, ylo, yhi), legend), series


def build(root: Path, split: str) -> dict[str, tuple]:
    """Return {figure name: (svg or None, data or None)}."""
    runs = load_runs(root, split)
    under_over = [(r["headline"]["over_block_all"], r["headline"]["under_block_all"], r["label"]) for r in runs
                  if r["headline"].get("over_block_all") is not None and r["headline"].get("under_block_all") is not None]
    return {
        "method_progression": method_progression(runs, split),
        "teacher_budget": cost_scatter(runs, "teacher_tokens", "Teacher tokens", f"Performance vs Teacher budget ({split})", "{:.3g}"),
        "gpu_hours": cost_scatter(runs, "training_gpu_hours", "training GPU hours", f"Performance vs GPU hours ({split})", "{:.1f}"),
        "zero_advantage": zero_advantage(runs, root),
        "under_over_block": (scatter(f"Under- vs over-blocking ({split})", "over-block rate (allow predicted block)",
                                     "under-block rate (block predicted allow)", under_over),
                             [{"label": n, "over_block_all": x, "under_block_all": y} for x, y, n in under_over])
        if under_over else (None, None),
    }


def main() -> None:
    """Write SVG figures and figures.json into a new directory."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=["validation", "test"], default="test")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error(f"{args.out} is not empty; figures are written to a new directory")
    figures = build(args.root, args.split)
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"split": args.split, "written": [], "skipped": [], "data": {}}
    for name, (image, data) in figures.items():
        if image is None:
            report["skipped"].append(name)
            continue
        (args.out / f"{name}.svg").write_text(image, encoding="utf-8")
        report["written"].append(f"{name}.svg")
        report["data"][name] = data
    report["out_of_scope"] = {"teacher_scale": "the Teacher is fixed (Qwen3.8-27B); no 14B/32B comparison"}
    write_json(args.out / "figures.json", report)
    print(json.dumps({k: report[k] for k in ("written", "skipped")}, indent=2))


if __name__ == "__main__":
    main()
