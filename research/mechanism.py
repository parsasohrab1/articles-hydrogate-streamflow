"""State, season, and horizon tests of hydrograph-state gating on the five USGS gauges.

The published table only compares whole-test NSE. This script asks where a gate
could still help: rising limbs, a single season, or a one-day horizon. Every
number written to results/mechanism.json is computed here from the local RDB
files. Paired tests use the daily squared error on log flow.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from hydrogate.core import fit_predict_all, load_usgs, make_xy, nse, state_of
from hydrogate.evaluate import SITES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "usgs"
OUT = ROOT / "results"
FIG = OUT / "figures"
MODELS = ["persistence", "global", "hard_gate", "soft_gate", "soft_global_blend"]
STATES = {0: "rising", 1: "receding", 2: "stable"}
SEASONS = {"DJF": (12, 1, 2), "MAM": (3, 4, 5), "JJA": (6, 7, 8), "SON": (9, 10, 11)}
SPLIT = "2015-01-01"


def signed_rank(diff: np.ndarray) -> dict:
    """Two-sided Wilcoxon signed-rank test, normal approximation, no ties correction."""
    d = np.asarray(diff, dtype=float)
    d = d[np.isfinite(d) & (np.abs(d) > 0)]
    n = int(d.size)
    if n < 10:
        return {"n": n, "p": None, "z": None, "mean_diff": None}
    ranks = pd.Series(np.abs(d)).rank(method="average").to_numpy()
    w_pos = float(ranks[d > 0].sum())
    mu = n * (n + 1) / 4.0
    var = n * (n + 1) * (2 * n + 1) / 24.0
    z = (w_pos - mu) / math.sqrt(var)
    p = float(math.erfc(abs(z) / math.sqrt(2.0)))
    return {
        "n": n,
        "z": z,
        "p": p,
        "mean_diff": float(d.mean()),
        "median_diff": float(np.median(d)),
        "fraction_positive": float(np.mean(d > 0)),
    }


def _skill(obs, pred) -> dict:
    if obs.size < 30 or np.allclose(obs, obs.mean()):
        return {"n": int(obs.size), "nse_log": None}
    return {"n": int(obs.size), "nse_log": nse(obs, pred)}


def one_horizon(q: pd.Series, horizon: int, iters: int = 150) -> dict:
    X, y = make_xy(q, horizon)
    tr, te = X.index < SPLIT, X.index >= SPLIT
    preds = fit_predict_all(X[tr], y[tr], X[te], seed=0, iters=iters)
    obs = y[te].to_numpy()
    st_te = state_of(X[te])
    st_tr = state_of(X[tr])
    months = X.index[te].month
    by_model = {}
    for name in MODELS:
        p = preds[name]
        by_model[name] = {
            "nse_log": nse(obs, p),
            "by_state": {STATES[s]: _skill(obs[st_te == s], p[st_te == s]) for s in (0, 1, 2)},
            "by_season": {},
        }
        for season, mos in SEASONS.items():
            mask = np.isin(months, mos)
            by_model[name]["by_season"][season] = _skill(obs[mask], p[mask])
    se = {name: (obs - preds[name]) ** 2 for name in MODELS}
    tests = {}
    for gate in ("hard_gate", "soft_gate", "soft_global_blend"):
        tests[gate] = signed_rank(se[gate] - se["global"])
        tests[gate + "_by_state"] = {
            STATES[s]: signed_rank(se[gate][st_te == s] - se["global"][st_te == s]) for s in (0, 1, 2)
        }
    return {
        "horizon_days": horizon,
        "n_train": int(tr.sum()),
        "n_test": int(te.sum()),
        "train_state_counts": {STATES[s]: int((st_tr == s).sum()) for s in (0, 1, 2)},
        "test_state_counts": {STATES[s]: int((st_te == s).sum()) for s in (0, 1, 2)},
        "models": by_model,
        "paired_squared_error_minus_global": tests,
    }


def run(iters: int = 150) -> dict:
    stations = {}
    for sid, name in SITES.items():
        q = load_usgs(DATA / f"q_{sid}.rdb")
        stations[sid] = {
            "name": name,
            "n_days": int(q.shape[0]),
            "start": str(q.index.min().date()),
            "end": str(q.index.max().date()),
            "h1": one_horizon(q, 1, iters=iters),
            "h7": one_horizon(q, 7, iters=iters),
        }
        print(sid, "h7 global", round(stations[sid]["h7"]["models"]["global"]["nse_log"], 4), flush=True)
    return {
        "split": SPLIT,
        "target": "log daily discharge, USGS parameter 00060",
        "iters": iters,
        "seed": 0,
        "hypothesis": (
            "A hydrograph-state specialist should beat one global model on the rising limb, "
            "where recession-dominated training days would otherwise pull the fit."
        ),
        "stations": stations,
    }


def _bars(ax, labels, series, title, ylabel):
    x = np.arange(len(labels))
    width = 0.18
    for i, (name, vals) in enumerate(series.items()):
        ax.bar(x + (i - 1.5) * width, vals, width, label=name)
    ax.set_xticks(x, labels, rotation=20, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=7)


def figures(result: dict) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    sids = list(result["stations"])
    labels = [result["stations"][s]["name"].split(" (")[0] for s in sids]
    h7 = [result["stations"][s]["h7"] for s in sids]

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {m: [st["models"][m]["nse_log"] for st in h7] for m in ("persistence", "global", "hard_gate", "soft_gate")},
        "Seven-day NSE on log discharge",
        "NSE (log flow)",
    )
    fig.tight_layout()
    fig.savefig(FIG / "fig01_nse_models.png", dpi=160)
    plt.close()

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {
            "hard − global": [st["models"]["hard_gate"]["nse_log"] - st["models"]["global"]["nse_log"] for st in h7],
            "soft − global": [st["models"]["soft_gate"]["nse_log"] - st["models"]["global"]["nse_log"] for st in h7],
            "blend − global": [st["models"]["soft_global_blend"]["nse_log"] - st["models"]["global"]["nse_log"] for st in h7],
        },
        "Gating skill relative to the global model (7-day)",
        "Δ NSE (log flow)",
    )
    ax.axhline(0, color="black", lw=0.8)
    fig.tight_layout()
    fig.savefig(FIG / "fig02_delta_nse.png", dpi=160)
    plt.close()

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {
            state: [
                (st["models"]["hard_gate"]["by_state"][state]["nse_log"] or np.nan)
                - (st["models"]["global"]["by_state"][state]["nse_log"] or np.nan)
                for st in h7
            ]
            for state in ("rising", "receding", "stable")
        },
        "Hard-gate minus global NSE inside each hydrograph state",
        "Δ NSE (log flow)",
    )
    ax.axhline(0, color="black", lw=0.8)
    fig.tight_layout()
    fig.savefig(FIG / "fig03_state_delta.png", dpi=160)
    plt.close()

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {
            "1-day global": [result["stations"][s]["h1"]["models"]["global"]["nse_log"] for s in sids],
            "1-day hard": [result["stations"][s]["h1"]["models"]["hard_gate"]["nse_log"] for s in sids],
            "7-day global": [st["models"]["global"]["nse_log"] for st in h7],
            "7-day hard": [st["models"]["hard_gate"]["nse_log"] for st in h7],
        },
        "Horizon does not rescue the hard gate",
        "NSE (log flow)",
    )
    fig.tight_layout()
    fig.savefig(FIG / "fig04_horizon.png", dpi=160)
    plt.close()

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {
            "hard worse (fraction of days)": [
                st["paired_squared_error_minus_global"]["hard_gate"]["fraction_positive"] for st in h7
            ],
            "blend worse (fraction of days)": [
                st["paired_squared_error_minus_global"]["soft_global_blend"]["fraction_positive"] for st in h7
            ],
        },
        "Share of test days with larger squared log-error than the global model",
        "Fraction of days",
    )
    ax.axhline(0.5, color="black", lw=0.8, ls="--")
    ax.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(FIG / "fig05_day_fraction.png", dpi=160)
    plt.close()

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    _bars(
        ax,
        labels,
        {
            season: [
                (st["models"]["hard_gate"]["by_season"][season]["nse_log"] or np.nan)
                - (st["models"]["global"]["by_season"][season]["nse_log"] or np.nan)
                for st in h7
            ]
            for season in SEASONS
        },
        "Hard-gate minus global NSE by season",
        "Δ NSE (log flow)",
    )
    ax.axhline(0, color="black", lw=0.8)
    fig.tight_layout()
    fig.savefig(FIG / "fig06_season_delta.png", dpi=160)
    plt.close()


def main() -> None:
    result = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mechanism.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    figures(result)
    print("wrote", OUT / "mechanism.json")


if __name__ == "__main__":
    main()
