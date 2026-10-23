"""HydroGate core: loading, lag/seasonal features, hydrograph states (SRS FR-01..FR-03), global model, hard gate, fuzzy soft gate (FR-04, FR-05, SRS section 4)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

LAGS = (0, 1, 2, 3, 7, 14, 30)           # days back from the forecast origin (0 = today's flow)


def load_csv(path) -> pd.Series:
    """FR-01: CSV with columns date, streamflow (positive daily flow)."""
    df = pd.read_csv(path)
    for c in ("date", "streamflow"):
        if c not in df:
            raise ValueError(f"missing column: {c}")
    s = pd.Series(pd.to_numeric(df["streamflow"], errors="coerce").values, index=pd.to_datetime(df["date"]))
    return s.where(s > 0).dropna()


def load_usgs(path) -> pd.Series:
    """USGS NWIS daily-values RDB file (parameter 00060)."""
    rows = [l.split("\t") for l in Path(path).read_text().splitlines() if l and not l.startswith("#")]
    df = pd.DataFrame(rows[2:], columns=rows[0])
    col = [c for c in df.columns if c.endswith("00060_00003")][0]
    s = pd.to_numeric(df[col], errors="coerce")
    s.index = pd.to_datetime(df["datetime"])
    return s.where(s > 0).dropna()


def make_xy(q: pd.Series, horizon: int = 7, lags: Sequence[int] = LAGS) -> Tuple[pd.DataFrame, pd.Series]:
    """FR-02: log-flow lags, short-term changes, rolling means and seasonal sin/cos of day of year; target = log flow `horizon` days ahead."""
    lq = np.log(q.asfreq("D").interpolate(limit=5))
    X = pd.DataFrame({f"lq{l}": lq.shift(l) for l in lags})
    X["d1"] = lq - lq.shift(1)
    X["d3"] = lq - lq.shift(3)
    X["m7"] = lq.rolling(7).mean()
    X["m30"] = lq.rolling(30).mean()
    doy = lq.index.dayofyear.values
    X["doy_s"] = np.sin(2 * np.pi * doy / 365.25)
    X["doy_c"] = np.cos(2 * np.pi * doy / 365.25)
    y = lq.shift(-horizon)
    ok = X.notna().all(axis=1) & y.notna()
    return X[ok], y[ok]


def hydrograph_slope(X: pd.DataFrame) -> np.ndarray:
    """Local slope of log flow over 3 days (used for state labels and fuzzy memberships). FR-03 (3-day change of the flow, see README note)."""
    return X["d3"].values


def state_of(X: pd.DataFrame, rise: float = 0.08, fall: float = -0.01) -> np.ndarray:
    """FR-03 hard labels: 0 = rising, 1 = receding, 2 = stable."""
    d = hydrograph_slope(X)
    return np.where(d > rise, 0, np.where(d < fall, 1, 2))


def fuzzy_weights(X: pd.DataFrame, rise: float = 0.08, fall: float = -0.01, tau: float = 0.03) -> np.ndarray:
    """Soft state memberships (rows sum to 1): sigmoid memberships for rising and receding, remainder = stable."""
    s = hydrograph_slope(X)
    mu_r = 1 / (1 + np.exp(-(s - rise) / tau))
    mu_f = 1 / (1 + np.exp(-(fall - s) / tau))
    mu_s = np.clip(1 - mu_r - mu_f, 0, None) + 1e-6
    w = np.column_stack([mu_r, mu_f, mu_s])
    return w / w.sum(axis=1, keepdims=True)


def _gbm(seed, iters):
    return HistGradientBoostingRegressor(max_iter=iters, learning_rate=0.06, random_state=seed)


def fit_predict_all(Xtr, ytr, Xte, seed: int = 0, iters: int = 150, min_n: int = 200, rise: float = 0.08, fall: float = -0.01, tau: float = 0.03) -> Dict[str, np.ndarray]:
    """FR-04/FR-05 + soft gate: returns predictions of persistence, global, hard gate, soft gate, and 50/50 soft+global blend."""
    glob_m = _gbm(seed, iters).fit(Xtr, ytr)
    glob = glob_m.predict(Xte)
    st_tr, st_te = state_of(Xtr, rise, fall), state_of(Xte, rise, fall)
    state_preds = np.column_stack([glob] * 3)                    # fall back to the global model when a state has too few training days
    hard = glob.copy()
    for s in (0, 1, 2):
        if (st_tr == s).sum() >= min_n:
            m = _gbm(seed, iters).fit(Xtr[st_tr == s], ytr[st_tr == s])
            state_preds[:, s] = m.predict(Xte)
            if (st_te == s).any():
                hard[st_te == s] = state_preds[st_te == s, s]
    soft = np.sum(fuzzy_weights(Xte, rise, fall, tau) * state_preds, axis=1)
    return {"persistence": Xte["lq0"].values, "global": glob, "hard_gate": hard, "soft_gate": soft, "soft_global_blend": 0.5 * soft + 0.5 * glob}


def nse(obs: np.ndarray, sim: np.ndarray) -> float:
    return float(1 - np.sum((obs - sim) ** 2) / np.sum((obs - obs.mean()) ** 2))


def rmse(obs: np.ndarray, sim: np.ndarray) -> float:
    return float(np.sqrt(np.mean((obs - sim) ** 2)))
