"""Fixed train / evaluation split shared by every dataset version.

Rule (from ml/README_data.md, section 5): a row belongs to the held-out
evaluation set when the MD5 of its content - every column except ID, taken
as the raw text in the CSV - is below 20 modulo 100 (about 20% of rows).

Why content instead of ID:

* the same car posted twice under different IDs (3,199 such rows in v2)
  always lands on the same side, so it cannot leak from training into
  evaluation;
* the split does not depend on a seed or on row order, and v2 is a cleaned
  subset of v1, so every v2 evaluation row is also a v1 evaluation row and
  a model trained on v1 never saw a v2 evaluation car;
* the champion and every candidate are scored on the same rows.

Evaluation rows are never used for fitting.
"""

import hashlib

import pandas as pd

SPLIT_RULE = "md5(all columns except ID) % 100 < 20 -> eval"
EVAL_PERCENT = 20
KEY = "_content_key"
BUCKET = "_split_bucket"
SEPARATOR = "\x1f"


def content_keys(raw_text: pd.DataFrame) -> pd.Series:
    """MD5 of each row's raw text, every column except ID."""
    columns = [c for c in raw_text.columns if c not in ("ID", KEY, BUCKET)]
    joined = raw_text[columns].astype(str).agg(SEPARATOR.join, axis=1)
    return joined.map(lambda text: hashlib.md5(text.encode("utf-8")).hexdigest())


def bucket_of(key: str) -> int:
    """Stable bucket 0-99 for a content key."""
    return int(key, 16) % 100


def add_split_columns(frame: pd.DataFrame, raw_text: pd.DataFrame) -> pd.DataFrame:
    """Attach the content key and bucket computed from the raw CSV text.

    ``raw_text`` must be the same file read with ``dtype=str`` and
    ``keep_default_na=False``, in the same row order as ``frame``.
    """
    if len(frame) != len(raw_text):
        raise ValueError("frame and raw_text must have the same rows")
    keys = content_keys(raw_text)
    out = frame.copy()
    out[KEY] = keys.to_numpy()
    out[BUCKET] = keys.map(bucket_of).to_numpy()
    return out


def train_eval_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows into (train, eval) by their content bucket."""
    evaluation = df[BUCKET] < EVAL_PERCENT
    return df[~evaluation], df[evaluation]


def check_separation(train: pd.DataFrame, evaluation: pd.DataFrame) -> None:
    """Raise if the same content (ignoring ID) appears on both sides."""
    overlap = set(train[KEY]) & set(evaluation[KEY])
    if overlap:
        raise ValueError(f"{len(overlap)} rows with the same content in train and eval")
