import pandas as pd

from . import features, models


def run_station(df, lags=7, horizon=7, train_frac=0.7):
    f = features.build(df, lags, horizon)
    k = int(len(f) * train_frac)
    tr, te = f.iloc[:k], f.iloc[k:]              # chronological split: the test period is entirely later than training
    rows = []
    for name, M in models.MODELS.items():
        p = M().fit(tr).predict(te)
        rows.append({"model": name, "rmse": models.rmse(te["target"], p), "nse": models.nse(te["target"], p)})
    return pd.DataFrame(rows)


def run(stations, **kw):
    """stations: dict name -> DataFrame(date, streamflow). Returns long metrics, station medians, and per-station comparisons."""
    t = pd.concat([run_station(d, **kw).assign(station=n) for n, d in stations.items()], ignore_index=True)
    wide = t.pivot(index="station", columns="model", values="rmse")
    verdict = pd.DataFrame({
        "hard_gate_better_than_global": wide["hard_gate"] < wide["global"],
        "soft_gate_better_than_global": wide["soft_gate"] < wide["global"],
        "log_global_better_than_global": wide["log_global"] < wide["global"],
        "log_hard_gate_better_than_log_global": wide["log_hard_gate"] < wide["log_global"],
        "log_soft_gate_better_than_log_global": wide["log_soft_gate"] < wide["log_global"],
        "global_better_than_persistence": wide["global"] < wide["persistence"],
    })
    summary = t.groupby("model")[["rmse", "nse"]].median().rename(columns={"rmse": "median_rmse", "nse": "median_nse"})
    return t, summary, verdict


def report(summary, verdict):
    n = len(verdict)
    lines = [
        f"Hard gate beat the raw global model at {int(verdict.hard_gate_better_than_global.sum())} of {n} stations.",
        f"Soft gate beat the raw global model at {int(verdict.soft_gate_better_than_global.sum())} of {n} stations.",
        f"Log-global beat the raw global model at {int(verdict.log_global_better_than_global.sum())} of {n} stations.",
        f"Log-hard-gate beat log-global at {int(verdict.log_hard_gate_better_than_log_global.sum())} of {n} stations.",
        f"Log-soft-gate beat log-global at {int(verdict.log_soft_gate_better_than_log_global.sum())} of {n} stations.",
    ]
    if verdict.hard_gate_better_than_global.sum() <= n // 2:
        lines.append("NEGATIVE RESULT: raw hard gating does not improve the forecast at most stations.")
    return "\n".join(lines)
