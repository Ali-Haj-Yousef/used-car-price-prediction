"""The fixed split never leaks evaluation cars into training."""

import pandas as pd
import pytest
from splits import (
    EVAL_PERCENT,
    bucket,
    check_separation,
    train_eval_split,
    tuning_split,
)


def frame(ids):
    return pd.DataFrame({"ID": ids, "Price": range(len(ids))})


def test_split_is_stable_and_about_twenty_percent():
    df = frame(range(10_000))
    train, evaluation = train_eval_split(df)
    again_train, again_eval = train_eval_split(df.sample(frac=1, random_state=1))
    assert set(evaluation.ID) == set(again_eval.ID)          # order does not matter
    assert 0.17 < len(evaluation) / len(df) < 0.23
    assert len(train) + len(evaluation) == len(df)


def test_subset_version_keeps_its_cars_on_the_same_side():
    v1 = frame(range(5_000))
    v2 = v1[v1.ID % 7 != 0]                                    # a cleaned subset
    v1_train, _ = train_eval_split(v1)
    _, v2_eval = train_eval_split(v2)
    assert not set(v1_train.ID) & set(v2_eval.ID)             # never trained on v2 eval


def test_duplicate_rows_stay_together():
    df = frame([7, 7, 7, 8, 8])
    train, evaluation = train_eval_split(df)
    check_separation(train, evaluation)


def test_tuning_split_uses_training_rows_only():
    train, evaluation = train_eval_split(frame(range(2_000)))
    fit, validation = tuning_split(train)
    assert not (set(fit.ID) | set(validation.ID)) & set(evaluation.ID)
    assert len(validation) > 0 and len(fit) > len(validation)
    with pytest.raises(ValueError):
        tuning_split(evaluation)


def test_check_separation_detects_leaks():
    with pytest.raises(ValueError):
        check_separation(frame([1, 2, 3]), frame([3, 4]))


def test_bucket_range():
    assert all(0 <= bucket(i) < 100 for i in range(500))
    assert EVAL_PERCENT == 20
