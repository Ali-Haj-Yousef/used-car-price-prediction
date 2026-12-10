"""The fixed content-hash split never leaks evaluation rows into training."""

import pandas as pd
import pytest
from splits import (
    BUCKET,
    EVAL_PERCENT,
    KEY,
    add_split_columns,
    check_separation,
    train_eval_split,
)


def release(n, start_id=0):
    """A raw-text release with unique content per row."""
    return pd.DataFrame({
        "ID": [str(start_id + i) for i in range(n)],
        "Price": [str(1000 + i) for i in range(n)],
        "Model": [f"M{i % 37}" for i in range(n)],
    })


def split(raw_text):
    return train_eval_split(add_split_columns(raw_text, raw_text))


def test_split_is_stable_and_about_twenty_percent():
    raw = release(10_000)
    train, evaluation = split(raw)
    shuffled = raw.sample(frac=1, random_state=1).reset_index(drop=True)
    _, again_eval = split(shuffled)
    assert set(evaluation.ID) == set(again_eval.ID)          # row order does not matter
    assert 0.17 < len(evaluation) / len(raw) < 0.23
    assert len(train) + len(evaluation) == len(raw)


def test_same_car_with_a_different_id_stays_on_the_same_side():
    raw = release(2_000)
    reposted = raw.copy()
    reposted["ID"] = [str(10_000 + i) for i in range(len(raw))]  # same content, new IDs
    train, evaluation = split(pd.concat([raw, reposted], ignore_index=True))
    check_separation(train, evaluation)
    assert not set(train[KEY]) & set(evaluation[KEY])


def test_cleaned_subset_keeps_its_rows_on_the_same_side():
    v1 = release(5_000)
    v2 = v1[v1.index % 7 != 0].reset_index(drop=True)         # a cleaned subset
    v1_train, _ = split(v1)
    _, v2_eval = split(v2)
    assert not set(v1_train.ID) & set(v2_eval.ID)             # never trained on v2 eval rows


def test_id_does_not_affect_the_split():
    raw = release(500)
    renumbered = raw.assign(ID=[str(99_999 - i) for i in range(len(raw))])
    a = add_split_columns(raw, raw)[BUCKET].tolist()
    b = add_split_columns(renumbered, renumbered)[BUCKET].tolist()
    assert a == b


def test_check_separation_detects_leaks():
    raw = add_split_columns(release(10), release(10))
    with pytest.raises(ValueError):
        check_separation(raw.iloc[:6], raw.iloc[4:])


def test_mismatched_raw_text_is_rejected():
    with pytest.raises(ValueError):
        add_split_columns(release(5), release(6))


def test_bucket_range():
    buckets = add_split_columns(release(500), release(500))[BUCKET]
    assert buckets.between(0, 99).all()
    assert EVAL_PERCENT == 20
