import json
from pathlib import Path

import numpy as np

from research.mechanism import signed_rank


def test_signed_rank_detects_a_one_sided_shift():
    out = signed_rank(np.full(40, 1.0))
    assert out["p"] < 0.01
    assert out["fraction_positive"] == 1.0


def test_seven_day_hard_gate_loses_nse_on_every_gauge():
    path = Path(__file__).resolve().parents[1] / "results" / "mechanism.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    assert len(result["stations"]) == 5
    for station in result["stations"].values():
        models = station["h7"]["models"]
        assert models["hard_gate"]["nse_log"] < models["global"]["nse_log"]
        assert models["soft_gate"]["nse_log"] < models["global"]["nse_log"]
        assert station["h7"]["train_state_counts"]["rising"] >= 200
