"""Improvement round: hydrological context features (climatology anomaly, 14-day recession rate, 30-day range) built from the TRAINING period only; same split and gates."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hydrogate.core import fit_predict_all, load_usgs, make_xy, nse
from hydrogate.evaluate import SITES

HERE = Path(__file__).parent


def extend(X: pd.DataFrame, clim: pd.Series) -> pd.DataFrame:
    Z = X.copy()
    doy = Z.index.dayofyear.values
    Z["clim_anom"] = Z["lq0"].values - clim.reindex(doy).values
    Z["rec14"] = Z["d1"].where(Z["d1"] < 0, 0.0).rolling(14, min_periods=1).mean()
    Z["rng30"] = Z["lq0"].rolling(30, min_periods=1).max() - Z["lq0"].rolling(30, min_periods=1).min()
    Z["up14"] = Z["d1"].where(Z["d1"] > 0, 0.0).rolling(14, min_periods=1).sum()
    return Z


def run():
    out = {}
    for sid, name in SITES.items():
        q = load_usgs(HERE / "data" / "usgs" / f"q_{sid}.rdb")
        X, y = make_xy(q, 7)
        tr, te = X.index < "2015-01-01", X.index >= "2015-01-01"
        clim = X[tr].groupby(X[tr].index.dayofyear)["lq0"].median().reindex(range(1, 367)).interpolate().bfill().ffill()
        Xe = extend(X, clim)
        base = fit_predict_all(X[tr], y[tr], X[te])
        ext = fit_predict_all(Xe[tr], y[tr], Xe[te])
        obs = y[te].values
        out[sid] = {"name": name, **{f"base_{k}": nse(obs, v) for k, v in base.items()}, **{f"ext_{k}": nse(obs, v) for k, v in ext.items()}}
    mean = {k: float(np.mean([v[k] for v in out.values()])) for k in out[next(iter(out))] if k != "name"}
    return {"per_station": out, "mean_nse_log": mean}


if __name__ == "__main__":
    r = run(); (HERE / "results").mkdir(exist_ok=True); (HERE / "results" / "improved_features.json").write_text(json.dumps(r, indent=1))
    print(json.dumps({k: round(v, 3) for k, v in r["mean_nse_log"].items()}, indent=1))
    for sid, v in r["per_station"].items(): print(sid, {k: round(x, 3) for k, x in v.items() if k != "name" and k.endswith(("global", "hard_gate", "soft_gate", "blend"))})
