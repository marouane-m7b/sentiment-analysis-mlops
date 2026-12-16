"""Prepare the original Stanford IMDb labeled reviews."""

import argparse
import csv
import logging
import re
import tarfile
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from sentiment_analysis.data import LABELS, OFFICIAL_SPLITS
from sentiment_analysis.preprocessing import review_key

SOURCE_URL = "https://ai.stanford.edu/~amaas/data/sentiment/aclImdb_v1.tar.gz"
ARCHIVE_SHA256 = "c40f74a18d3b61f90feba1e17730e0d38e8b97c05fde7008942e91923d1658fe"
_REVIEW_FILENAME = re.compile(r"(\d+)_(\d+)\.txt")
_FOLDERS = {"neg": "negative", "pos": "positive"}
logger = logging.getLogger(__name__)


def verify_archive(path: Path) -> None:
    with path.open("rb") as archive:
        if file_digest(archive, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError(f"SHA-256 mismatch for {path}; expected Stanford IMDb v1.0")
    with tarfile.open(path, "r:gz") as archive:
        if archive.next() is None:
            raise ValueError(f"Archive is empty: {path}")


def acquire_archive(path: Path) -> None:
    """Reuse a verified local archive or publish a complete verified download."""
    if path.exists():
        verify_archive(path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        pending = Path(directory) / path.name
        with urlopen(SOURCE_URL, timeout=60) as response, pending.open("wb") as target:
            copyfileobj(response, target)
        verify_archive(pending)
        pending.replace(path)


def prepare_archive(path: Path, output: Path, *, reviews_per_group: int = 12_500) -> None:
    """Read regular review entries directly; archive paths are never written to disk."""
    expected = {(split, label): reviews_per_group for split in OFFICIAL_SPLITS for label in LABELS}
    counts: Counter[tuple[str, str]] = Counter()
    rows: dict[tuple[str, str, int], str] = {}
    review_splits: dict[bytes, set[str]] = defaultdict(set)
    review_labels: dict[bytes, set[str]] = defaultdict(set)

    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            entry = PurePosixPath(member.name)
            if (
                entry.is_absolute()
                or ".." in entry.parts
                or "\\" in member.name
                or not (member.isdir() or member.isfile())
            ):
                raise ValueError(f"Unsafe archive entry: {member.name}")
            parts = entry.parts
            if (
                len(parts) < 3
                or parts[0] != "aclImdb"
                or parts[1] not in OFFICIAL_SPLITS
                or parts[2] not in _FOLDERS
            ):
                continue
            if len(parts) == 3 and member.isdir():
                continue
            match = _REVIEW_FILENAME.fullmatch(entry.name)
            if len(parts) != 4 or not member.isfile() or match is None:
                raise ValueError(f"Malformed review entry: {member.name}")

            split, label = parts[1], _FOLDERS[parts[2]]
            review_id, rating = map(int, match.groups())
            if rating not in (range(7, 11) if label == "positive" else range(1, 5)):
                raise ValueError(f"Rating does not match the label: {member.name}")
            row_id = (split, label, review_id)
            if row_id in rows:
                raise ValueError(f"Duplicate review ID: {member.name}")
            review = archive.extractfile(member)
            if review is None:
                raise ValueError(f"Missing review contents: {member.name}")
            with review:
                try:
                    text = review.read().decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise ValueError(f"Invalid UTF-8 review: {member.name}") from exc
            key = review_key(text)
            if key is None or "\x00" in text:
                raise ValueError(f"Empty or malformed review text: {member.name}")

            rows[row_id] = text
            counts[split, label] += 1
            review_splits[key].add(split)
            review_labels[key].add(label)

    if counts != expected:
        raise ValueError(f"Unexpected IMDb review counts: {dict(counts)}; expected {expected}")
    logger.info("Prepared counts: %s", dict(sorted(counts.items())))
    logger.info(
        "Duplicate token sequences: %d extra rows, %d keys shared across splits, "
        "%d keys with conflicting labels. All source rows are preserved in the CSV.",
        len(rows) - len(review_splits),
        sum(len(splits) > 1 for splits in review_splits.values()),
        sum(len(labels) > 1 for labels in review_labels.values()),
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        pending = Path(directory) / output.name
        with pending.open("w", encoding="utf-8", newline="") as destination:
            # CRLF record boundaries make csv.writer quote both CR and LF inside reviews.
            writer = csv.writer(destination)
            writer.writerow(("text", "sentiment", "split"))
            for (split, label, _), text in sorted(rows.items()):
                writer.writerow((text, label, split))
        pending.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/raw/aclImdb_v1.tar.gz"))
    parser.add_argument("--output", type=Path, default=Path("data/raw/sentiment.csv"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        if args.archive.resolve() == args.output.resolve():
            raise ValueError("Archive and CSV paths must be distinct")
        acquire_archive(args.archive)
        prepare_archive(args.archive, args.output)
    except (OSError, tarfile.TarError, ValueError) as exc:
        logger.error("IMDb preparation failed: %s", exc)
        return 1
    return 0
