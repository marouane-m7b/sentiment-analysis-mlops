"""Text normalization shared by training and inference."""

import re
import unicodedata
from hashlib import sha256
from html import unescape

from nltk.tokenize import RegexpTokenizer

_HTML_TAG = re.compile(r"</?[a-z][^>]*>", re.IGNORECASE)
_URL = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
_TOKENIZER = RegexpTokenizer(r"[^\W_]+(?:'[^\W_]+)*")


def normalize_text(text: str) -> str:
    """Normalize case and whitespace and discard HTML tags and URLs."""
    text = unicodedata.normalize("NFKC", unescape(text)).casefold().replace("’", "'")
    text = _URL.sub(" ", _HTML_TAG.sub(" ", text))
    return " ".join(text.split())


def tokenize_words(normalized_text: str) -> list[str]:
    """Extract words and numbers while keeping contractions intact."""
    return _TOKENIZER.tokenize(normalized_text)


def review_key(text: str) -> bytes | None:
    """Fingerprint the token sequence seen by the classifier."""
    tokens = tokenize_words(normalize_text(text))
    return sha256(" ".join(tokens).encode("utf-8")).digest() if tokens else None
