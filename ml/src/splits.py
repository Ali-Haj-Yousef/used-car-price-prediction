"""Fixed train / evaluation split shared by every dataset version.

A car belongs to the held-out evaluation set when a hash of its listing ID
falls in the first EVAL_PERCENT buckets. The assignment does not depend on
the dataset version, row order or a random seed, so:

* the champion and a candidate are always scored on the same cars;
* a model trained on one version never saw the evaluation cars of another
  (v2 is a cleaned subset of v1, so its evaluation set is a subset too);
* training-time tuning uses a separate validation slice carved from the
  training cars only.
"""

import hashlib

import pandas as pd

SPLIT_RULE = "md5(ID) % 100 < 20 -> eval"
EVAL_PERCENT = 20
TUNING_PERCENT = 15  # of all buckets, taken from the training side


def bucket(listing_id) -> int:
    """Stable bucket 0-99 for a listing ID."""
    return int(hashlib.md5(str(listing_id).encode()).hexdigest(), 16) % 100


def is_eval(listing_id) -> bool:
    return bucket(listing_id) < EVAL_PERCENT


def train_eval_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows into (train, eval) by listing ID."""
    mask = df["ID"].map(is_eval)
    return df[~mask], df[mask]


def tuning_split(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split training rows into (fit, validation) for hyperparameter search."""
    buckets = train["ID"].map(bucket)
    if (buckets < EVAL_PERCENT).any():
        raise ValueError("tuning_split received evaluation rows")
    validation = buckets < EVAL_PERCENT + TUNING_PERCENT
    return train[~validation], train[validation]


def check_separation(train: pd.DataFrame, evaluation: pd.DataFrame) -> None:
    """Raise if any listing ID appears on both sides of the split."""
    overlap = set(train["ID"]) & set(evaluation["ID"])
    if overlap:
        raise ValueError(f"{len(overlap)} listing IDs in both train and eval")
