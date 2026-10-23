import numpy as np
import pandas as pd
import pytest

from hydrogate import evaluate_series, fuzzy_weights, load_csv, make_xy, negative_result_report, nse, run_csv, state_of


def _series(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    q = np.zeros(n)
    q[0] = 10
    for i in range(1, n):
        q[i] = q[i - 1] * 0.97 + (rng.random() < 0.03) * rng.gamma(2, 15) + 0.3
    return pd.Series(q, index=pd.date_range("2000-01-01", periods=n))


def test_loader_validation_and_features(tmp_path):
    p = tmp_path / "s.csv"
    _series(400).rename("streamflow").rename_axis("date").reset_index().to_csv(p, index=False)
    s = load_csv(p)
    X, y = make_xy(s)
    assert len(X) == len(y) and not X.isna().any().any()
    bad = tmp_path / "b.csv"
    bad.write_text("day,flow\n2020-01-01,3\n")
    with pytest.raises(ValueError):
        load_csv(bad)


def test_states_partition_and_fuzzy_weights_sum_to_one():
    X, _ = make_xy(_series())
    s = state_of(X)
    assert set(np.unique(s)) <= {0, 1, 2}
    w = fuzzy_weights(X)
    assert np.allclose(w.sum(1), 1.0) and (w >= 0).all()
    assert w[s == 0].mean(0)[0] > w[s == 2].mean(0)[0] and w[s == 1].mean(0)[1] > w[s == 2].mean(0)[1]


def test_evaluate_series_has_all_models_and_skill_over_persistence_metric_defined(tmp_path):
    r, extra = evaluate_series(_series(), split_date="2006-01-01", iters=60)
    for m in ("persistence", "global", "hard_gate", "soft_gate", "soft_global_blend"):
        assert np.isfinite(r[m]["nse_log"]) and np.isfinite(r[m]["rmse_flow"])
    assert r["global"]["nse_log"] > 0.3
    assert nse(np.arange(5.0), np.arange(5.0)) == 1.0


def test_negative_result_flag():
    good = {"nse_log": 0.9}
    bad = {"nse_log": 0.5}
    res = {"A": {"global": good, "hard_gate": bad, "soft_gate": good}, "B": {"global": good, "hard_gate": bad, "soft_gate": bad}}
    rep = negative_result_report(res)
    assert any("NEGATIVE RESULT" in l for l in rep) and any("hard gate worse than global at 2/2" in l for l in rep)
