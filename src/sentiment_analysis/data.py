"""Load and validate labeled sentiment data."""

from pathlib import Path

import pandas as pd

from sentiment_analysis.config import DatasetConfig
from sentiment_analysis.preprocessing import normalize_text, tokenize_words

LABELS = ("negative", "positive")


def load_dataset(path: Path, config: DatasetConfig) -> pd.DataFrame:
    """Return texts and labels with one row per normalized token sequence."""
    try:
        source = pd.read_csv(path, dtype="string", keep_default_na=False)
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise ValueError(f"Cannot read dataset {path}: {exc}") from exc

    columns = [config.text_column, config.label_column]
    missing = set(columns).difference(source.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {', '.join(sorted(missing))}")

    records = source.loc[:, columns].copy()
    records.columns = ["text", "sentiment"]
    records["sentiment"] = records["sentiment"].str.strip().str.casefold()
    records["tokens"] = records["text"].map(
        lambda text: tuple(tokenize_words(normalize_text(text)))
    )

    if not records["tokens"].map(bool).all():
        raise ValueError("Dataset contains texts without any words or numbers")
    if set(records["sentiment"]) != set(LABELS):
        raise ValueError("Dataset must contain both negative and positive labels and no others")
    if (records.groupby("tokens", sort=False)["sentiment"].nunique() > 1).any():
        raise ValueError("Dataset contains conflicting labels for identical token sequences")

    return records.drop_duplicates("tokens").drop(columns="tokens").reset_index(drop=True)
