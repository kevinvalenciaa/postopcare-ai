"""The words that a model says are in a text have to be there."""

import pytest

from core.ai_check.exact_words import find_words

SHEET = "Do not drive\nfor 2 weeks.  Don’t lift more than 10 lb."


@pytest.mark.parametrize(
    ("words", "found"),
    [
        ("drive for 2 weeks", "drive\nfor 2 weeks"),
        ("DO NOT DRIVE", "Do not drive"),
        ("Don't lift", "Don’t lift"),
        ("“more than 10 lb.”", "more than 10 lb"),
    ],
)
def test_words_are_returned_as_the_text_has_them(words: str, found: str):
    assert find_words(words, SHEET) == found


@pytest.mark.parametrize("words", ["driv", "drive for 3 weeks", "drive 2 weeks", "", " … ", None])
def test_words_that_are_not_there_are_not_found(words: str | None):
    assert find_words(words, SHEET) is None
