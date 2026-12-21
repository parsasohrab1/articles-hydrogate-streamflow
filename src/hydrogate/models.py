import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from . import features

FEATS = None


def _gbr(seed=0):
    return GradientBoostingRegressor(n_estimators=120, max_depth=3, learning_rate=0.08, random_state=seed)


def cols(f):
    return [c for c in f.columns if c.startswith("lag") or c in ("sin", "cos")]


def _fit_log_model(f, c, sample_weight=None):
    target = np.log1p(np.clip(f["target"].to_numpy(dtype=float), 0.0, None))
    return _gbr().fit(f[c], target, sample_weight=sample_weight)


def _predict_log_model(model, f, c):
    prediction = np.expm1(model.predict(f[c]))
    return np.clip(prediction, 0.0, None)


class Global:
    def fit(self, f):
        self.c = cols(f)
        self.m = _gbr().fit(f[self.c], f["target"])
        return self

    def predict(self, f):
        return self.m.predict(f[self.c])


class LogGlobal:
    """Global model trained on log1p discharge to reduce domination by peak-flow magnitudes."""
    def fit(self, f):
        self.c = cols(f)
        self.m = _fit_log_model(f, self.c)
        return self

    def predict(self, f):
        return _predict_log_model(self.m, f, self.c)


class HardGate:
    """One model per hydrograph state; the state of the current day selects the model. States with too few days fall back to the global model."""

    def __init__(self, min_n=40):
        self.min_n = min_n

    def fit(self, f):
        self.c = cols(f)
        self.glob = Global().fit(f)
        self.m = {s: _gbr().fit(f.loc[f.state == s, self.c], f.loc[f.state == s, "target"]) for s in range(3) if (f.state == s).sum() >= self.min_n}
        return self

    def predict(self, f):
        p = self.glob.predict(f)
        for s, m in self.m.items():
            k = (f.state == s).values
            if k.any():
                p[k] = m.predict(f.loc[k, self.c])
        return p


class LogHardGate:
    """Hard-gated log1p models with a global log1p fallback."""
    def __init__(self, min_n=40):
        self.min_n = min_n

    def fit(self, f):
        self.c = cols(f)
        self.glob = _fit_log_model(f, self.c)
        self.m = {
            s: _fit_log_model(f.loc[f.state == s], self.c)
            for s in range(3)
            if (f.state == s).sum() >= self.min_n
        }
        return self

    def predict(self, f):
        p = _predict_log_model(self.glob, f, self.c)
        for s, model in self.m.items():
            mask = (f.state == s).values
            if mask.any():
                p[mask] = _predict_log_model(model, f.loc[mask], self.c)
        return p


class SoftGate:
    """Fuzzy gate: each state model is trained with membership weights and predictions are blended with the memberships of the current day."""

    def fit(self, f):
        self.c = cols(f)
        self.glob = Global().fit(f)
        w = features.membership(f["rel_change"].values)
        self.m = [_gbr().fit(f[self.c], f["target"], sample_weight=w[:, s] + 1e-3) for s in range(3)]
        return self

    def predict(self, f):
        w = features.membership(f["rel_change"].values)
        return sum(w[:, s] * self.m[s].predict(f[self.c]) for s in range(3))


class LogSoftGate:
    """Fuzzy state models fitted on log1p targets; blend predictions after inverse transformation."""
    def fit(self, f):
        self.c = cols(f)
        w = features.membership(f["rel_change"].values)
        self.m = [
            _fit_log_model(f, self.c, sample_weight=w[:, s] + 1e-3)
            for s in range(3)
        ]
        return self

    def predict(self, f):
        w = features.membership(f["rel_change"].values)
        p = np.column_stack([
            _predict_log_model(model, f, self.c)
            for model in self.m
        ])
        return np.sum(w * p, axis=1)


class Persistence:
    def fit(self, f):
        return self

    def predict(self, f):
        return f["now"].values.copy()


class SeasonalNaive:
    """Forecast equals discharge on the same calendar position one year before the target time."""

    def fit(self, f):
        return self

    def predict(self, f):
        return np.clip(f["seasonal_ref"].to_numpy(dtype=float), 0.0, None)


class Climatology:
    """Mean target discharge per day-of-year from the training sample."""

    def fit(self, f):
        self._mu = f.groupby("doy")["target"].mean().to_dict()
        self._fallback = float(f["target"].mean())
        return self

    def predict(self, f):
        return np.array([self._mu.get(int(d), self._fallback) for d in f["doy"]], dtype=float)


MODELS = {
    "persistence": Persistence,
    "seasonal_naive": SeasonalNaive,
    "climatology": Climatology,
    "global": Global,
    "log_global": LogGlobal,
    "hard_gate": HardGate,
    "soft_gate": SoftGate,
    "log_hard_gate": LogHardGate,
    "log_soft_gate": LogSoftGate,
}


def rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


def nse(y, p):
    y, p = np.asarray(y), np.asarray(p)
    denominator = np.sum((y - y.mean()) ** 2)
    return float(1 - np.sum((y - p) ** 2) / denominator) if denominator > 0 else float("nan")
