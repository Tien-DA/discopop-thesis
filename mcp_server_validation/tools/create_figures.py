#!/usr/bin/env python3
"""Create the evaluation figures and paired statistics from benchmark runs.

For every task, the most recent run directory that contains all four main
conditions (direct, full_discopop, mcp, force_mcp) is used. Results are read
from each run's result.json. Figures are written as PDF files.

Usage (from mcp_server_validation/tools or any directory):
    python3 create_figures.py [--runs-dir DIR] [--out-dir DIR]
"""

import argparse
import glob
import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

TOOLS_DIR = Path(__file__).resolve().parent
BENCH_DIR = TOOLS_DIR.parent

MODES = ["direct", "full_discopop", "mcp", "force_mcp"]
LABELS = {
    "direct": "Direct",
    "full_discopop": "Full DiscoPoP",
    "mcp": "Optional MCP",
    "force_mcp": "Forced MCP",
}
COLORS = {
    "direct": "#7f7f7f",
    "full_discopop": "#1f77b4",
    "mcp": "#ff7f0e",
    "force_mcp": "#d62728",
}
SPEEDUP_LABEL = "candidate_4_workers_vs_serial_reference"
MCP_PREFIX = "mcp__discopop_mcp_server__"


def load_latest_complete_runs(runs_dir: Path) -> dict:
    """Map case name -> {mode: result} using the latest run with all main modes."""
    latest = {}
    for path in sorted(glob.glob(str(runs_dir / "*" / "result.json"))):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        modes = {m: r for m, r in data.items() if isinstance(r, dict) and "mode" in r}
        if not modes:
            continue
        case = next(iter(modes.values())).get("case")
        if all(m in modes for m in MODES):
            latest[case] = modes  # sorted by run name, so the latest run wins
    return latest


def speedup_of(result: dict):
    report = (result.get("performance") or {}).get("report") or {}
    for comparison in report.get("comparisons", []):
        if comparison.get("label") == SPEEDUP_LABEL:
            return comparison.get("ratio")
    return None


def print_statistics(latest: dict, tasks_speedup: list, tokens: dict, speedup: dict) -> None:
    print(f"Tasks with complete results: {len(latest)}")
    print()
    print("Tokens relative to direct (Wilcoxon signed-rank, tasks higher / lower):")
    for mode in MODES[1:]:
        diff = tokens[mode] - tokens["direct"]
        p = wilcoxon(tokens[mode], tokens["direct"]).pvalue
        ratio = np.median(tokens[mode] / tokens["direct"])
        print(
            f"  {mode:14s} median ratio {ratio:.2f}  p={p:.2g}  "
            f"higher {int((diff > 0).sum())}  lower {int((diff < 0).sum())}"
        )
    print()
    print(f"Four-worker speedup vs serial reference ({len(tasks_speedup)} tasks, log2 scale):")
    for mode in MODES[1:]:
        a = np.log2([speedup[mode][c] for c in tasks_speedup])
        b = np.log2([speedup["direct"][c] for c in tasks_speedup])
        p = wilcoxon(a, b).pvalue
        print(
            f"  {mode:14s} median difference {np.median(a - b):+.3f}  p={p:.2g}  "
            f"faster {int((a > b).sum())}  slower {int((a < b).sum())}"
        )


def figure_tokens(latest: dict, tokens: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    data = [tokens[m] / 1e3 for m in MODES]
    box = ax.boxplot(data, showfliers=False, widths=0.5, patch_artist=True)
    for patch, mode in zip(box["boxes"], MODES):
        patch.set_facecolor(COLORS[mode])
        patch.set_alpha(0.25)
    for i, (values, mode) in enumerate(zip(data, MODES)):
        jitter = np.random.default_rng(i).normal(i + 1, 0.06, len(values))
        ax.scatter(jitter, values, s=10, color=COLORS[mode], alpha=0.8, zorder=3)
    ax.set_yscale("log")
    ax.set_xticks(range(1, len(MODES) + 1))
    ax.set_xticklabels([LABELS[m] for m in MODES])
    ax.set_ylabel("Total tokens per task (thousands, log scale)")
    ax.set_title(f"Token consumption per task and condition (n = {len(latest)})", loc="left")
    ax.grid(axis="y", ls=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out / "fig_tokens_per_condition.pdf")
    plt.close(fig)


def figure_token_ratio(tokens: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    ratios = [np.log2(tokens[m] / tokens["direct"]) for m in MODES[1:]]
    box = ax.boxplot(ratios, showfliers=False, widths=0.5, patch_artist=True)
    for patch, mode in zip(box["boxes"], MODES[1:]):
        patch.set_facecolor(COLORS[mode])
        patch.set_alpha(0.25)
    for i, (values, mode) in enumerate(zip(ratios, MODES[1:])):
        jitter = np.random.default_rng(10 + i).normal(i + 1, 0.06, len(values))
        ax.scatter(jitter, values, s=10, color=COLORS[mode], alpha=0.8, zorder=3)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(range(1, len(MODES)))
    ax.set_xticklabels([LABELS[m] for m in MODES[1:]])
    ax.set_yticks([-1, 0, 1, 2, 3])
    ax.set_yticklabels(["÷2", "1×", "×2", "×4", "×8"])
    ax.set_ylabel("Tokens relative to direct (per task)")
    ax.set_title("Per-task token ratio against the direct condition", loc="left")
    ax.grid(axis="y", ls=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out / "fig_token_ratio_vs_direct.pdf")
    plt.close(fig)


def figure_speedup(tasks: list, speedup: dict, out: Path) -> None:
    Z = np.array([[np.log2(speedup[m][c]) for m in MODES] for c in tasks])
    fig, ax = plt.subplots(figsize=(5.6, 8.2))
    norm = TwoSlopeNorm(vmin=-2, vcenter=0, vmax=2.3)
    image = ax.imshow(Z, cmap="RdBu", norm=norm, aspect="auto")
    for i, task in enumerate(tasks):
        for j, mode in enumerate(MODES):
            value = speedup[mode][task]
            dark = abs(np.log2(value)) > 1.1
            ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=6.5,
                    color="white" if dark else "black")
    ax.set_xticks(range(len(MODES)))
    ax.set_xticklabels([LABELS[m] for m in MODES], rotation=20, ha="right")
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t.replace("polybench_", "") for t in tasks], fontsize=7.5)
    ax.set_title(f"Four-worker speedup over serial reference (n = {len(tasks)})", loc="left")
    bar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02)
    bar.set_label("speedup (blue above 1, red below 1)")
    bar.set_ticks([-2, -1, 0, 1, 2])
    bar.set_ticklabels(["0.25", "0.5", "1", "2", "4"])
    fig.tight_layout()
    fig.savefig(out / "fig_speedup_heatmap.pdf")
    plt.close(fig)


def figure_tools(latest: dict, out: Path) -> None:
    calls = Counter()
    tasks_using = Counter()
    for modes in latest.values():
        tools = (modes["force_mcp"].get("mcp") or {}).get("tools", {})
        for name, count in tools.items():
            short = name.replace(MCP_PREFIX, "")
            calls[short] += count
            tasks_using[short] += 1
    names = [n for n, _ in calls.most_common()]
    values = [calls[n] for n in names]
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    y = np.arange(len(names))
    ax.barh(y, values, color=COLORS["force_mcp"], alpha=0.8,
            label=f"total calls ({sum(values)})")
    ax.barh(y, [tasks_using[n] for n in names], color="none", edgecolor="black",
            hatch="///", lw=0.6, label=f"tasks using the tool (of {len(latest)})")
    for yi, value in zip(y, values):
        ax.text(value + 1, yi, str(value), va="center", fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlabel("Count")
    ax.set_title("MCP tool usage in the forced condition", loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "fig_tool_usage_forced.pdf")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs-dir", type=Path, default=BENCH_DIR / "runs")
    parser.add_argument("--out-dir", type=Path, default=TOOLS_DIR / "figures")
    args = parser.parse_args()

    plt.rcParams.update({
        "font.size": 9,
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
    })

    latest = load_latest_complete_runs(args.runs_dir)
    if not latest:
        print(f"No complete runs found in {args.runs_dir}", file=sys.stderr)
        return 1

    cases = sorted(latest)
    tokens = {m: np.array([latest[c][m]["tokens"]["total"] for c in cases], float) for m in MODES}
    speedup = {m: {} for m in MODES}
    for mode in MODES:
        for case in cases:
            value = speedup_of(latest[case][mode])
            if value is not None:
                speedup[mode][case] = value
    tasks_speedup = [c for c in cases if all(c in speedup[m] for m in MODES)]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    print_statistics(latest, tasks_speedup, tokens, speedup)
    figure_tokens(latest, tokens, args.out_dir)
    figure_token_ratio(tokens, args.out_dir)
    figure_speedup([c for c in tasks_speedup], speedup, args.out_dir)
    figure_tools(latest, args.out_dir)
    print()
    print(f"Figures written to {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
