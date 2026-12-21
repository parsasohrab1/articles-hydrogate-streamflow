#!/usr/bin/env python3
"""Build manuscript figures from results.json and per_station.csv."""

from __future__ import annotations

import json
import pathlib
import sys

import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main() -> None:
    results = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    summary = pd.read_csv(ROOT / "results/usgs_daily/summary.csv", index_col=0)
    order = [
        "persistence",
        "seasonal_naive",
        "climatology",
        "global",
        "hard_gate",
        "soft_gate",
        "log_global",
        "log_hard_gate",
        "log_soft_gate",
    ]
    order = [m for m in order if m in summary.index]
    fig_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(order, [summary.loc[m, "median_rmse"] for m in order], color="#2c5f8a")
    ax.set_xlabel("Median RMSE (ft³/s) — seven gauges, 30% hold-out")
    ax.set_title("HydroGate USGS benchmark (2010–2024)")
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_median_rmse.png", dpi=150)
    plt.close(fig)

    roll = results.get("rolling_origin", {}).get("summary", {})
    if roll:
        models = ["global", "log_global", "log_hard_gate", "log_soft_gate"]
        models = [m for m in models if m in roll]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(
            models,
            [roll[m]["median_rmse"] for m in models],
            color=["#888", "#2c5f8a", "#c44e52", "#c44e52"],
        )
        ax.set_ylabel("Median RMSE (ft³/s)")
        ax.set_title("Rolling-origin origins every 90 days")
        fig.tight_layout()
        fig.savefig(fig_dir / "fig2_rolling_rmse.png", dpi=150)
        plt.close(fig)

    print(f"Wrote figures under {fig_dir}")


if __name__ == "__main__":
    main()