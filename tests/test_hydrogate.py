import numpy as np
import pandas as pd

from hydrogate import benchmark, cli, data, features, models


def test_synthetic_station_shape_and_positive():
    d = data.synthetic_station(500, seed=1)
    assert list(d.columns) == ["date", "streamflow"] and (d.streamflow > 0).all() and len(d) == 500


def test_csv_loader(tmp_path):
    f = tmp_path / "s.csv"
    pd.DataFrame({"date": ["2020-01-02", "2020-01-01"], "streamflow": [3.0, 2.0]}).to_csv(f, index=False)
    assert list(data.load_csv(f).streamflow) == [2.0, 3.0]


def test_state_uses_only_past_values():
    q = pd.Series([10, 10, 10, 10, 20, 20, 20, 5, 5, 5], dtype=float)
    s, r = features.hydrograph_state(q, window=3)
    assert s.iloc[4] == 0 and s.iloc[8] == 1 and s.iloc[3] == 2     # rising, receding, stable
    q2 = q.copy(); q2.iloc[9] = 999                                  # a future change cannot alter an earlier state
    assert (features.hydrograph_state(q2, 3)[0].iloc[:9] == s.iloc[:9]).all()


def test_membership_rows_sum_to_one_and_follow_state():
    m = features.membership(np.array([-0.5, 0.0, 0.5]))
    assert np.allclose(m.sum(1), 1) and m[0].argmax() == 1 and m[1].argmax() == 2 and m[2].argmax() == 0


def test_target_is_future_flow():
    d = data.synthetic_station(500, seed=0)
    f = features.build(d, lags=7, horizon=7)
    assert len(f) < len(d) and (f.target > 0).all() and (f.now > 0).all()
    k = 200
    assert np.isclose(f.target.iloc[k], f.lag0.iloc[k + 7]) if k + 7 < len(f) else True
    assert (f.columns.str.startswith("lag").sum()) == 7


def test_metrics():
    y = np.array([1.0, 2, 3, 4])
    assert models.rmse(y, y) == 0 and models.nse(y, y) == 1 and models.nse(y, np.full(4, y.mean())) == 0


def test_chronological_split_and_models_beat_persistence():
    st = data.synthetic_stations(2, 365 * 3, seed=0)
    t, s, v = benchmark.run(st)
    assert set(t.model) == set(models.MODELS) and v.global_better_than_persistence.any()
    assert {"seasonal_naive", "climatology"}.issubset(set(t.model))
    assert 0 < s.loc["global", "median_nse"] <= 1


def test_report_flags_negative_result():
    import pandas as pd
    v = pd.DataFrame({"hard_gate_better_than_global": [False, False, True], "soft_gate_better_than_global": [True, False, False], "global_better_than_persistence": [True] * 3})
    assert "NEGATIVE RESULT" in benchmark.report(None, v)


def test_cli(tmp_path):
    cli.main(["run", "--stations", "2", "--years", "3", "--out", str(tmp_path)])
    assert (tmp_path / "summary.csv").exists() and (tmp_path / "verdict.csv").exists()


def test_log_models_return_finite_nonnegative_predictions():
    stations = data.synthetic_stations(2, 365 * 3, seed=7)
    for station in stations.values():
        f = features.build(station)
        split = int(len(f) * 0.7)
        train, test = f.iloc[:split], f.iloc[split:]
        for model_cls in (models.LogGlobal, models.LogHardGate, models.LogSoftGate):
            pred = model_cls().fit(train).predict(test)
            assert np.isfinite(pred).all()
            assert (pred >= 0).all()
