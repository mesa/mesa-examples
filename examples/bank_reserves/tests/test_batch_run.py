import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import batch_run


def test_run_batch_exports_all_combinations_and_steps():
    max_steps = 2
    df = batch_run.run_batch(iterations=1, max_steps=max_steps)

    expected_combos = {
        (25, 5, 5),
        (25, 10, 5),
        (100, 5, 5),
        (100, 10, 5),
    }
    param_cols = ["init_people", "rich_threshold", "reserve_percent"]
    assert not df[param_cols].isna().any().any()

    actual_combos = {tuple(row) for row in df[param_cols].drop_duplicates().to_numpy()}
    assert actual_combos == expected_combos

    expected_steps = list(range(max_steps + 1))
    assert len(df) == len(expected_combos) * len(expected_steps)
    for _, group in df.groupby("RunId"):
        assert sorted(group["Step"].tolist()) == expected_steps
        assert group["iteration"].unique().tolist() == [0]


def test_run_batch_records_replication_ids():
    df = batch_run.run_batch(
        br_params={
            "init_people": [10],
            "rich_threshold": [5],
            "reserve_percent": [5],
        },
        iterations=2,
        max_steps=1,
    )

    assert sorted(df["iteration"].unique().tolist()) == [0, 1]
    assert len(df) == 2 * 2


def test_run_batch_raises_on_failed_or_aborted_runs():
    with pytest.raises(RuntimeError, match="Batch run incomplete"):
        batch_run.run_batch(
            br_params={
                "init_people": ["invalid"],
                "rich_threshold": [5],
                "reserve_percent": [5],
            },
            iterations=1,
            max_steps=1,
        )
