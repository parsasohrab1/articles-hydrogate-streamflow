"""Check fresh USGS outputs against the published snapshot, never loading a model."""
import argparse
import json
from pathlib import Path

import pandas as pd

REFERENCE = Path("results/external_replay")
TABLES = ("per_gauge.csv", "per_regime.csv", "warning_by_gauge.csv")


def compare_table(actual, expected):
    pd.testing.assert_frame_equal(
        actual, expected, check_exact=False, rtol=1e-10, atol=1e-10
    )


def compare_run(output, reference=REFERENCE):
    if output.resolve() == reference.resolve():
        raise ValueError("Use a fresh output directory, not the reference directory")
    for filename in TABLES:
        compare_table(pd.read_csv(output / filename), pd.read_csv(reference / filename))

    actual = json.loads((output / "summary.json").read_text())
    expected = json.loads((reference / "summary.json").read_text())
    for key in ("site_records", "development_gauges", "external_gauges", "train_rows",
                "calibration_rows", "test_rows", "train_target_max", "calibration_target_max"):
        if actual[key] != expected[key]:
            raise ValueError(f"Mismatch in {key}")
    for key in ("warnings_median_by_gauge", "median_per_gauge"):
        compare_table(pd.DataFrame(actual[key]), pd.DataFrame(expected[key]))
    for key in ("radii", "warning_threshold"):
        compare_table(pd.DataFrame([actual[key]]), pd.DataFrame([expected[key]]))

    replay = pd.read_csv(output / "replay.csv")
    if len(replay) != expected["test_rows"] or replay.duplicated(["site", "origin"]).any():
        raise ValueError("Unexpected replay size or duplicate site/origin")
    sample = replay.groupby(["group", "site"]).head(30).reset_index(drop=True)
    compare_table(sample, pd.read_csv(reference / "replay_sample.csv"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    compare_run(parser.parse_args().output)
    print("Frozen metrics, split metadata and forecast sample reproduced.")
