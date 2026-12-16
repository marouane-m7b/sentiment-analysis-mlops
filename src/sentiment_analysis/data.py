"""Load and validate labeled sentiment data."""

from pathlib import Path

import pandas as pd

from sentiment_analysis.config import DatasetConfig
from sentiment_analysis.preprocessing import review_key

LABELS = ("negative", "positive")
OFFICIAL_SPLITS = ("train", "test")


def load_dataset(path: Path, config: DatasetConfig) -> pd.DataFrame:
    """Validate labels and preserve all assignments for datasets with an official split."""
    try:
        source = pd.read_csv(path, dtype="string", keep_default_na=False)
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError(f"Cannot read dataset {path}: {exc}") from exc

    columns = [config.text_column, config.label_column]
    missing = set(columns).difference(source.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {', '.join(sorted(missing))}")
    if not isinstance(source.index, pd.RangeIndex):
        raise ValueError("Malformed CSV records: fields do not match the header")

    named_columns = {config.text_column: "text", config.label_column: "sentiment"}
    if config.split_column in source:
        named_columns[config.split_column] = "split"
    records = source.loc[:, list(named_columns)].rename(columns=named_columns)
    records["sentiment"] = records["sentiment"].str.strip().str.casefold()
    records["review_key"] = records["text"].map(review_key)

    if records["review_key"].isna().any():
        raise ValueError("Dataset contains texts without any words or numbers")
    if set(records["sentiment"]) != set(LABELS):
        raise ValueError("Dataset must contain both negative and positive labels and no others")
    if "split" in records:
        if set(records["split"]) != set(OFFICIAL_SPLITS):
            raise ValueError("Split column must contain both train and test and no other values")
        return records
    if (records.groupby("review_key", sort=False)["sentiment"].nunique() > 1).any():
        raise ValueError("Dataset contains conflicting labels for identical token sequences")

    return records.drop_duplicates("review_key").drop(columns="review_key").reset_index(drop=True)
