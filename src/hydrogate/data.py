"""Streamflow data: CSV loader (date, streamflow) and a synthetic generator (seasonal base flow + rain pulses through a linear reservoir)."""
import numpy as np
import pandas as pd


def load_csv(path):
    d = pd.read_csv(path, parse_dates=["date"]).sort_values("date")
    return d[["date", "streamflow"]].dropna().reset_index(drop=True)


def synthetic_station(n_days=365 * 4, seed=42, k=0.82, rain_rate=1 / 6, scale=10.0):
    """Daily flow: seasonal base + exponentially distributed rain pulses routed through a linear reservoir with recession constant k."""
    rng = np.random.default_rng(seed)
    t = np.arange(n_days)
    seasonal = 20 + 15 * np.sin(2 * np.pi * t / 365 - np.pi / 2)
    rain = np.zeros(n_days)
    wet = rng.random(n_days) < rain_rate * (1 + 0.5 * np.sin(2 * np.pi * t / 365 - np.pi / 2))
    rain[wet] = rng.exponential(scale, wet.sum())
    q = np.zeros(n_days)
    s = 0.0
    for i in range(n_days):
        s = k * s + rain[i]
        q[i] = s
    flow = np.maximum(seasonal * 0.5 + q + rng.normal(0, 0.8, n_days), 0.1)
    return pd.DataFrame({"date": pd.date_range("2018-01-01", periods=n_days), "streamflow": flow})


def synthetic_stations(n=5, n_days=365 * 4, seed=0):
    return {f"S{i + 1}": synthetic_station(n_days, seed + 10 * i, k=0.70 + 0.05 * i, rain_rate=0.12 + 0.03 * i) for i in range(n)}
