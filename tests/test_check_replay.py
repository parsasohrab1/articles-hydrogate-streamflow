from pathlib import Path

import pandas as pd
import pytest

from hydrogate.check_replay import compare_run, compare_table


def test_reject_reference_as_output():
    with pytest.raises(ValueError, match="fresh"):
        compare_run(Path("results/external_replay"))


@pytest.mark.parametrize("column,value", [
    ("normalized_mae", 0.706742), ("recall", 0.213675), ("site", "other"),
    ("n", 1819), ("coverage", float("nan")),
])
def test_detect_metric_or_identity_drift(column, value):
    frozen = pd.DataFrame([dict(site="fixture", n=1820, normalized_mae=0.705091,
                                coverage=0.941758, recall=0.209402)])
    actual = frozen.copy()
    actual.loc[0, column] = value
    with pytest.raises(AssertionError):
        compare_table(actual, frozen)


def test_allow_roundoff_but_not_row_loss():
    frame = pd.DataFrame({"nse": [0.066668, 0.177512]})
    compare_table(frame + 1e-13, frame)
    with pytest.raises(AssertionError):
        compare_table(frame.head(1), frame)
