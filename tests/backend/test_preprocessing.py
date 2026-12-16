import pytest

from sentiment_analysis.preprocessing import normalize_text, tokenize_words


def test_normalizes_html_urls_case_and_unicode() -> None:
    text = "  &lt;b&gt;ＦＡＮＴＡＳＴＩＣ&lt;/b&gt;\n Movie! https://example.com/film "
    assert normalize_text(text) == "fantastic movie!"


def test_preserves_negation_contractions_and_accents() -> None:
    assert tokenize_words(normalize_text("It isn’t a bad film. Not a cliché!")) == [
        "it",
        "isn't",
        "a",
        "bad",
        "film",
        "not",
        "a",
        "cliché",
    ]


@pytest.mark.parametrize("text", ["", " \n ", "!!", "https://example.com"])
def test_text_without_words_has_no_tokens(text: str) -> None:
    assert tokenize_words(normalize_text(text)) == []
