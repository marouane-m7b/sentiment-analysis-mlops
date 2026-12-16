import csv
import io
import logging
import tarfile
from hashlib import sha256
from pathlib import Path

import pytest

from sentiment_analysis import imdb

REVIEWS = [
    ("aclImdb/train/pos/0_8.txt", b"Excellent movie!"),
    ("aclImdb/train/neg/0_2.txt", b"Poor movie."),
    ("aclImdb/test/pos/0_9.txt", b"excellent movie"),
    ("aclImdb/test/neg/0_3.txt", b"A dull film, with weak acting.\nNeeds work."),
    ("aclImdb/train/unsup/0_0.txt", b"An unlabeled review"),
]


def write_archive(path: Path, entries: list[tuple[str, bytes]]) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for name, content in entries:
            member = tarfile.TarInfo(name)
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))


def test_prepare_archive_preserves_official_rows_and_reports_duplicates(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    archive, output = tmp_path / "fixture.tar.gz", tmp_path / "sentiment.csv"
    write_archive(archive, REVIEWS)
    with caplog.at_level(logging.INFO):
        imdb.prepare_archive(archive, output, reviews_per_group=1)
    with output.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert {(row["split"], row["sentiment"]) for row in rows} == {
        ("train", "positive"),
        ("train", "negative"),
        ("test", "positive"),
        ("test", "negative"),
    }
    assert len(rows) == 4
    assert {row["text"] for row in rows} == {data.decode() for _, data in REVIEWS[:4]}
    assert "1 extra rows, 1 keys shared across splits" in caplog.text


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        (REVIEWS[1:], "Unexpected IMDb review counts"),
        (REVIEWS + [REVIEWS[0]], "Duplicate review ID"),
        (REVIEWS + [("aclImdb/train/neg/1_9.txt", b"extra")], "Rating does not match"),
        (REVIEWS + [("aclImdb/test/neg/invalid.txt", b"oops")], "Malformed review entry"),
        (REVIEWS + [("aclImdb/test/pos/1_8.txt", b"!!!")], "Empty or malformed review"),
        (REVIEWS + [("aclImdb/test/pos/2_8.txt", b"\xff")], "Invalid UTF-8"),
        (REVIEWS + [("../outside.txt", b"no")], "Unsafe archive entry"),
    ],
)
def test_invalid_archive_never_replaces_csv(
    tmp_path: Path, entries: list[tuple[str, bytes]], message: str
) -> None:
    archive, output = tmp_path / "invalid.tar.gz", tmp_path / "sentiment.csv"
    write_archive(archive, entries)
    output.write_text("previous CSV", encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        imdb.prepare_archive(archive, output, reviews_per_group=1)
    assert output.read_text(encoding="utf-8") == "previous CSV"


def test_acquisition_verifies_download_then_reuses_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture = tmp_path / "fixture.tar.gz"
    write_archive(fixture, REVIEWS)
    content = fixture.read_bytes()
    monkeypatch.setattr(imdb, "ARCHIVE_SHA256", sha256(content).hexdigest())
    requests = []

    def download(url: str, *, timeout: int) -> io.BytesIO:
        requests.append((url, timeout))
        return io.BytesIO(content)

    monkeypatch.setattr(imdb, "urlopen", download)
    cached = tmp_path / "raw" / "imdb.tar.gz"
    imdb.acquire_archive(cached)
    imdb.acquire_archive(cached)
    assert cached.read_bytes() == content
    assert requests == [(imdb.SOURCE_URL, 60)]

    cached.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        imdb.acquire_archive(cached)
    assert len(requests) == 1
