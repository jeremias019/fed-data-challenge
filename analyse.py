#!/usr/bin/env python3
"""
CONNECT-AF-style Isolated Algorithm Analysis
===============================================

Reframed to ground this deliverable explicitly in CONNECT-AF, per the
challenge brief's requirement to "respect the exemplar." This computes
anticoagulation coverage by region — the same CLASS of statistic used in
Torabi et al. (2022), the single-TRE study CONNECT-AF's cross-TRE work
extends (their headline finding: coverage rose from ~50% to ~70% in
Wales, 2012-2018).

IMPORTANT — what this is and is not:
  - This uses ENTIRELY SYNTHETIC data, generated for this demo only.
  - The numbers below are NOT Torabi et al.'s real findings, and are NOT
    CONNECT-AF's real (ongoing, unpublished) results. CONNECT-AF is a
    12-month project; implying we have its results would violate the
    "respect the exemplar" requirement. This script exists solely to
    demonstrate the TECHNICAL PATTERN such an analysis would follow.
  - "Region" here stands in for CONNECT-AF's three real partner TREs
    (SAIL Databank, East of England SDE, DPUK), labelled to make that
    connection clear, not because this data comes from them.

Structural requirements (verified against the real Submission API source,
SwanseaUniversityMedical/5s-Tes) are unchanged from earlier versions:
absolute I/O paths, runs once and exits, one isolated statistic per run,
per-group disclosure check before any release.
"""

import argparse
import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEFAULT_INPUT = os.environ.get("InputPath", "/data/synthetic_af_cohort.csv")
DEFAULT_OUTPUT = os.environ.get("OutputPath", "/outputs/result.json")
DEFAULT_CHART = os.environ.get("ChartPath", "/outputs/chart.png")
DISCLOSURE_THRESHOLD = int(os.environ.get("DisclosureThreshold", "5"))


def parse_args():
    parser = argparse.ArgumentParser(
        description="CONNECT-AF-style anticoagulation coverage analysis (synthetic data)"
    )
    parser.add_argument("--input", default=DEFAULT_INPUT,
                         help="Absolute path to input CSV")
    parser.add_argument("--output", default=DEFAULT_OUTPUT,
                         help="Absolute path to write the JSON result")
    parser.add_argument("--chart", default=DEFAULT_CHART,
                         help="Absolute path to write the aggregate-only chart")
    parser.add_argument("--no-chart", action="store_true")
    return parser.parse_args()


def load_cohort(path: str) -> list[dict]:
    if not os.path.isabs(path):
        raise ValueError(f"Input path '{path}' must be an absolute path.")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def compute_anticoagulation_coverage_by_region(rows: list[dict]) -> dict:
    """
    An isolated algorithm: a proportion, grouped by region. In a real
    CONNECT-AF-style deployment, each TRE would compute this independently
    for its own region, and only these small aggregate figures would be
    combined afterwards — never patient-level records.
    """
    by_region: dict[str, list[int]] = {}
    for r in rows:
        by_region.setdefault(r["region"], []).append(int(r["on_anticoagulation"]))

    coverage = {}
    counts = {}
    for region, values in by_region.items():
        coverage[region] = round(100 * sum(values) / len(values), 1)
        counts[region] = len(values)

    return {
        "statistic": "anticoagulation_coverage_pct_by_region",
        "value": coverage,
        "group_counts": counts,
        "n": len(rows),
        "note": "SYNTHETIC DATA — illustrative of the statistic class Torabi et al. (2022) "
                "used, not a reproduction of their findings or CONNECT-AF's actual results.",
    }


def disclosure_check(result: dict, threshold: int) -> tuple[bool, str]:
    small_groups = {g: c for g, c in result.get("group_counts", {}).items() if c < threshold}
    if small_groups:
        return False, f"suppressed: region(s) below threshold {threshold}: {small_groups}"
    return True, f"all regions meet disclosure threshold ({threshold})"


def render_chart(result: dict, path: str) -> None:
    regions = list(result["value"].keys())
    values = list(result["value"].values())

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(regions, values, color="#0f766e")
    ax.set_title("Anticoagulation Coverage by Region (Synthetic)")
    ax.set_ylabel("Coverage (%)")
    ax.set_ylim(0, 100)
    for i, v in enumerate(values):
        ax.text(i, v, f"{v}%", ha="center", va="bottom", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    args = parse_args()

    print("CONNECT-AF-style Analysis — SYNTHETIC DATA — isolated algorithm demo")
    print(f"Input:  {args.input}")
    print(f"Output: {args.output}")

    try:
        rows = load_cohort(args.input)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    result = compute_anticoagulation_coverage_by_region(rows)
    ok, note = disclosure_check(result, DISCLOSURE_THRESHOLD)
    result["disclosure_check"] = {"passed": ok, "note": note}

    if not os.path.isabs(args.output):
        print(f"ERROR: output path must be absolute.", file=sys.stderr)
        sys.exit(1)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    if ok:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"Result written: {result}")

        if not args.no_chart:
            os.makedirs(os.path.dirname(args.chart), exist_ok=True)
            render_chart(result, args.chart)
            print(f"Chart written to {args.chart}")
    else:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump({"statistic": result["statistic"], "suppressed": True, "reason": note}, f, indent=2)
        print(f"Result suppressed: {note}")

    print("Completed.")


if __name__ == "__main__":
    main()
