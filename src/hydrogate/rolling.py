"""Rolling-origin (walk-forward) evaluation with bootstrap confidence intervals."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import GradientBoostingRegressor

from . import features, models

_FAST_GBR = lambda: GradientBoostingRegressor(n_estimators=25, max_depth=2, learning_rate=0.12, random_state=0)


def _patch_fast_gbr():
    orig = models._gbr
    models._gbr = _FAST_GBR
    return orig


ROLLING_MODELS = (
    "persistence",
    "global",
    "log_global",
    "log_hard_gate",
    "log_soft_gate",
)
PRIMARY_MODELS = ROLLING_MODELS
GATE_COMPARE = ("log_hard_gate", "log_soft_gate")
BASELINE = "log_global"


def _origin_indices(n_rows: int, min_train: int, step_days: int, max_origins: int = 18) -> list[int]:
    starts = list(range(min_train, n_rows, step_days))
    if not starts:
        return [min_train]
    if len(starts) > max_origins:
        pick = np.linspace(0, len(starts) - 1, max_origins, dtype=int)
        starts = [starts[int(i)] for i in pick]
    return starts


def origin_metrics(f: pd.DataFrame, train_end: int, min_train: int = 400) -> dict[str, float]:
    """Fit on rows[:train_end], predict on the next origin row only (one-step ahead in feature space)."""
    tr, te = f.iloc[:train_end], f.iloc[train_end : train_end + 1]
    if te.empty:
        return {}
    out = {}
    for name in PRIMARY_MODELS:
        pred = models.MODELS[name]().fit(tr).predict(te)
        out[name] = models.rmse(te["target"], pred)
    return out


def rolling_origin_station(
    df: pd.DataFrame,
    lags: int = 7,
    horizon: int = 7,
    min_train: int = 400,
    step_days: int = 90,
) -> pd.DataFrame:
    f = features.build(df, lags, horizon)
    rows = []
    for end in _origin_indices(len(f), min_train, step_days):
        m = origin_metrics(f, end, min_train)
        if m:
            rows.append({"origin_end_idx": end, **m})
    return pd.DataFrame(rows)


def _bootstrap_median_diff(a: np.ndarray, b: np.ndarray, n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Bootstrap 95% CI for median(a) - median(b)."""
    rng = np.random.default_rng(seed)
    diffs = []
    n = len(a)
    if n < 3:
        return float(np.nan), float(np.nan), float(np.nan)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        diffs.append(np.median(a[idx]) - np.median(b[idx]))
    diffs = np.asarray(diffs)
    return float(np.median(diffs)), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def aggregate_rolling(stations: dict[str, pd.DataFrame], **kw) -> dict:
    kw.setdefault("step_days", 180)
    orig = _patch_fast_gbr()
    try:
        per_station = {name: rolling_origin_station(d, **kw) for name, d in stations.items()}
    finally:
        models._gbr = orig
    pooled = pd.concat([df.assign(station=n) for n, df in per_station.items() if len(df)], ignore_index=True)
    summary = {}
    for model in PRIMARY_MODELS:
        if model not in pooled.columns:
            continue
        vals = pooled[model].dropna().to_numpy()
        summary[model] = {
            "median_rmse": float(np.median(vals)),
            "mean_rmse": float(np.mean(vals)),
            "n_origins": int(len(vals)),
        }
    gate_wins = {}
    base = pooled[BASELINE].dropna().to_numpy()
    for g in GATE_COMPARE:
        if g not in pooled.columns:
            continue
        gvals = pooled[g].dropna().to_numpy()
        n = min(len(base), len(gvals))
        if n < 3:
            continue
        paired = pooled[[BASELINE, g]].dropna()
        better = int((paired[g] < paired[BASELINE]).sum())
        med, lo, hi = _bootstrap_median_diff(paired[g].to_numpy(), paired[BASELINE].to_numpy())
        gate_wins[g] = {
            "origins_gate_better_than_log_global": better,
            "origins_total": int(len(paired)),
            "median_rmse_diff_gate_minus_log_global": med,
            "rmse_diff_bootstrap_95": [lo, hi],
        }
    log_vs_raw = {}
    if "log_global" in pooled.columns and "global" in pooled.columns:
        paired = pooled[["global", "log_global"]].dropna()
        med, lo, hi = _bootstrap_median_diff(paired["global"].to_numpy(), paired["log_global"].to_numpy())
        log_vs_raw = {
            "origins_log_global_better": int((paired["log_global"] < paired["global"]).sum()),
            "origins_total": int(len(paired)),
            "median_rmse_reduction_raw_minus_log": med,
            "rmse_reduction_bootstrap_95": [lo, hi],
            "pct_median_improvement": float(100 * med / np.median(paired["global"])) if len(paired) else None,
        }
    return {
        "per_station_origins": {k: len(v) for k, v in per_station.items()},
        "summary": summary,
        "log_global_vs_global": log_vs_raw,
        "gating_vs_log_global": gate_wins,
    }


def write_results_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")