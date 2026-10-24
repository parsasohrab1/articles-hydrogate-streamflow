import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from . import features

FEATS = None


def _gbr(seed=0):
    return GradientBoostingRegressor(n_estimators=120, max_depth=3, learning_rate=0.08, random_state=seed)


def cols(f):
    return [c for c in f.columns if c.startswith("lag") or c in ("sin", "cos")]


class Global:
    def fit(self, f):
        self.c = cols(f)
        self.m = _gbr().fit(f[self.c], f["target"])
        return self

    def predict(self, f):
        return self.m.predict(f[self.c])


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


class Persistence:
    def fit(self, f):
        return self

    def predict(self, f):
        return f["now"].values.copy()


MODELS = {"persistence": Persistence, "global": Global, "hard_gate": HardGate, "soft_gate": SoftGate}


def rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


def nse(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))
