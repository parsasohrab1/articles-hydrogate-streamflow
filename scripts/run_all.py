#!/usr/bin/env python3
"""Reproduce maturity level 5 evidence: static hold-out + rolling-origin on committed USGS CSVs."""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hydrogate import benchmark, data, rolling  # noqa: E402


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def load_usgs_stations() -> dict[str, pd.DataFrame]:
    paths = sorted((ROOT / "data/real/usgs_daily").glob("USGS_*.csv"))
    if not paths:
        raise SystemExit("No USGS CSVs under data/real/usgs_daily")
    return {p.stem: data.load_csv(p) for p in paths}


def main() -> None:
    out = ROOT / "results" / "usgs_daily"
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "data/real/usgs_daily/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    stations = load_usgs_stations()
    per, summary, verdict = benchmark.run(stations)
    per.to_csv(out / "per_station.csv", index=False)
    summary.to_csv(out / "summary.csv")
    verdict.to_csv(out / "verdict.csv")

    rolling_meta = rolling.aggregate_rolling(stations, min_train=400, step_days=180)
    rolling_path = out / "rolling_summary.json"
    rolling_path.write_text(json.dumps(rolling_meta, indent=2) + "\n", encoding="utf-8")

    n_stations = len(stations)
    log_cmp = rolling_meta.get("log_global_vs_global", {})
    gate_cmp = rolling_meta.get("gating_vs_log_global", {})

    payload = {
        "maturity_level": 5,
        "maturity_note": (
            "Integrated prototype validated on committed public USGS daily mean discharge "
            "with chronological hold-out, rolling-origin replay, bootstrap intervals, and "
            "named baselines. Not an operational forecast deployment."
        ),
        "data_provenance": {
            "source": "USGS Water Data OGC API daily mean discharge",
            "url": "https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items",
            "manifest": str(manifest_path.relative_to(ROOT)),
            "manifest_sha256": _sha256(manifest_path),
            "retrieved": manifest.get("retrieved_utc"),
            "station_count": n_stations,
            "station_days": sum(len(d) for d in stations.values()),
        },
        "protocol": {
            "horizon_days": 7,
            "holdout_train_fraction": 0.7,
            "rolling_min_train_rows": 400,
            "rolling_step_days": 180,
        },
        "holdout_median_rmse_ft3s": summary["median_rmse"].to_dict(),
        "holdout_median_nse": summary["median_nse"].to_dict(),
        "holdout_verdict_counts": {
            col: int(verdict[col].sum()) for col in verdict.columns
        },
        "rolling_origin": rolling_meta,
        "headline": {
            "log_global_median_rmse_holdout": float(summary.loc["log_global", "median_rmse"]),
            "global_median_rmse_holdout": float(summary.loc["global", "median_rmse"]),
            "pct_median_rmse_reduction_raw_to_log_holdout": float(
                100
                * (summary.loc["global", "median_rmse"] - summary.loc["log_global", "median_rmse"])
                / summary.loc["global", "median_rmse"]
            ),
            "holdout_log_hard_gate_wins_vs_log_global": int(
                verdict["log_hard_gate_better_than_log_global"].sum()
            ),
            "holdout_log_soft_gate_wins_vs_log_global": int(
                verdict["log_soft_gate_better_than_log_global"].sum()
            ),
            "rolling_origins_total": log_cmp.get("origins_total"),
            "rolling_log_global_better_than_raw_origins": log_cmp.get("origins_log_global_better"),
            "rolling_median_rmse_reduction_pct": log_cmp.get("pct_median_improvement"),
            "rolling_log_hard_gate_better_origins": gate_cmp.get("log_hard_gate", {}).get(
                "origins_gate_better_than_log_global"
            ),
            "rolling_log_soft_gate_better_origins": gate_cmp.get("log_soft_gate", {}).get(
                "origins_gate_better_than_log_global"
            ),
        },
        "reproduce": "python3 scripts/run_all.py && pytest -q",
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
    }

    results_path = ROOT / "results.json"
    results_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    pack = pathlib.Path(
        "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/docs/articles/6-RESUB-DEC21/hydrogate/results.json"
    )
    if pack.parent.exists():
        pack.write_text(results_path.read_text(encoding="utf-8"), encoding="utf-8")
    print(json.dumps(payload["headline"], indent=2))


if __name__ == "__main__":
    main()