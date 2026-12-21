import numpy as np
import pandas as pd
from scipy.special import expit

STATES = ["rising", "receding", "stable"]


def hydrograph_state(q, window=3, thr=0.05):
    """State from the relative change of the last `window` days (only past data): rising, receding or stable."""
    r = (q - q.shift(window)) / (q.shift(window) + 1e-9)
    return pd.Series(np.select([r > thr, r < -thr], [0, 1], 2), index=q.index), r


def membership(r, thr=0.05, width=0.03):
    """Soft (fuzzy) membership of rising / receding / stable from the same relative change; rows sum to one."""
    rise = expit((r - thr) / width)
    rec = expit(-(r + thr) / width)
    stable = np.clip(1 - rise - rec, 0, None)
    m = np.stack([rise, rec, stable], 1)
    return m / m.sum(1, keepdims=True)


def build(df, lags=7, horizon=7):
    """Lag and seasonal features at day t and the target flow at t+horizon."""
    q = df["streamflow"]
    f = pd.DataFrame({f"lag{i}": q.shift(i) for i in range(0, lags)})
    doy = df["date"].dt.day_of_year
    f["sin"], f["cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    state, r = hydrograph_state(q)
    f["state"], f["rel_change"] = state, r
    f["doy"] = doy
    # value 365 days before the forecast target time (seasonal naive reference)
    f["seasonal_ref"] = q.shift(-horizon + 365)
    f["target"] = q.shift(-horizon)
    f["now"] = q
    return f.dropna().reset_index(drop=True)
