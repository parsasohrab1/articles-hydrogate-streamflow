"""FR-06 / FR-07: evaluation per station (log-flow and flow space), CSV outputs and an automatic negative-result statement."""

from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

from .core import fit_predict_all, load_csv, load_usgs, make_xy, nse, rmse

SITES = {"01646500": "Potomac (DC)", "03339000": "Vermilion (IL)", "06191500": "Yellowstone (MT)", "09380000": "Colorado/Lees Ferry (AZ)", "12113000": "Green (WA)"}
MODELS = ["persistence", "global", "hard_gate", "soft_gate", "soft_global_blend"]


def evaluate_series(q, split_date: str = "2015-01-01", horizon: int = 7, seed: int = 0, iters: int = 150, tau: float = 0.03) -> Dict:
    X, y = make_xy(q, horizon)
    tr, te = X.index < split_date, X.index >= split_date
    preds = fit_predict_all(X[tr], y[tr], X[te], seed, iters, tau=tau)
    obs = y[te].values
    out = {"n_test": int(te.sum())}
    for name in MODELS:
        p = preds[name]
        out[name] = {"nse_log": nse(obs, p), "rmse_log": rmse(obs, p), "nse_flow": nse(np.exp(obs), np.exp(p)), "rmse_flow": rmse(np.exp(obs), np.exp(p))}
    return out, {"index": X.index[te], "obs": obs, "preds": preds}


def negative_result_report(res: Dict[str, Dict]) -> List[str]:
    """FR-07: plain statements; flags every station where a gate is worse than the global model."""
    lines = []
    for sid, r in res.items():
        for gate in ("hard_gate", "soft_gate"):
            d = r[gate]["nse_log"] - r["global"]["nse_log"]
            lines.append(f"{sid}: {gate} NSE(log) {'WORSE' if d < 0 else 'better'} than global by {abs(d):.3f}")
    n_hard = sum(r["hard_gate"]["nse_log"] < r["global"]["nse_log"] for r in res.values())
    n_soft = sum(r["soft_gate"]["nse_log"] < r["global"]["nse_log"] for r in res.values())
    lines.append(f"SUMMARY: hard gate worse than global at {n_hard}/{len(res)} stations; soft gate worse at {n_soft}/{len(res)} stations.")
    if n_hard >= len(res) / 2:
        lines.append("NEGATIVE RESULT: the hard gate does not improve on the global model (SRS FR-07).")
    return lines


def run_usgs(data_dir, out_dir, **kw) -> Dict[str, Dict]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = {}
    t0 = time.time()
    for sid, name in SITES.items():
        f = Path(data_dir) / f"q_{sid}.rdb"
        if f.exists():
            r, _ = evaluate_series(load_usgs(f), **kw)
            res[sid] = {"name": name, **r}
    res_seconds = time.time() - t0
    with open(out_dir / "metrics.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["station", "name", "model", "nse_log", "rmse_log", "nse_flow", "rmse_flow", "n_test"])
        for sid, r in res.items():
            for m in MODELS:
                w.writerow([sid, r["name"], m, round(r[m]["nse_log"], 4), round(r[m]["rmse_log"], 4), round(r[m]["nse_flow"], 4), round(r[m]["rmse_flow"], 2), r["n_test"]])
    report = negative_result_report(res) + [f"runtime_seconds={res_seconds:.1f}"]
    (out_dir / "report.txt").write_text("\n".join(report), encoding="utf8")
    return res


def run_csv(path, out_dir, **kw) -> Dict:
    """Single station from a date,streamflow CSV; writes predictions.csv and metrics.csv."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    r, extra = evaluate_series(load_csv(path), **kw)
    with open(out_dir / "predictions.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "observed_log_flow_h"] + MODELS)
        for i, d in enumerate(extra["index"]):
            w.writerow([d.date(), round(extra["obs"][i], 5)] + [round(extra["preds"][m][i], 5) for m in MODELS])
    with open(out_dir / "metrics.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "nse_log", "rmse_log", "nse_flow", "rmse_flow"])
        for m in MODELS:
            w.writerow([m] + [round(r[m][k], 4) for k in ("nse_log", "rmse_log", "nse_flow", "rmse_flow")])
    return r
