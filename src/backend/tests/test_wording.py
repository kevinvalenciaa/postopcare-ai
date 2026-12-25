import pytest

from core.wording import is_word_for_word, mentions_any, same_words

PAGE = "After surgery:\n- wait 10 days\n- do not lift more than 4,000 grams"


@pytest.mark.parametrize(
    "passage",
    ["wait 10 days", "After surgery: - wait 10 days", "- wait 10 days\n- do not lift"],
)
def test_passage_is_found_whatever_its_line_breaks(passage: str):
    assert is_word_for_word(passage, PAGE)


@pytest.mark.parametrize(
    "passage",
    ["wait 1", "more than 4", "ait 10 days", "Wait 10 days", "wait ten days", "", "  "],
)
def test_passage_that_differs_is_not_found(passage: str):
    assert not is_word_for_word(passage, PAGE)


def test_line_breaks_do_not_change_the_words():
    assert same_words("Keep the cuts dry.", "Keep the\n cuts dry.")


def test_punctuation_changes_the_words():
    assert not same_words("Keep the cuts dry", "Keep the cuts dry.")


@pytest.mark.parametrize("line", ["No BATH yet.", "Avoid baths, or a hot tub.", "(bath)"])
def test_phrase_is_found_in_any_case(line: str):
    assert mentions_any(line, ["bath", "hot tub"])


def test_part_of_a_word_is_not_a_mention():
    assert not mentions_any("Ask for help getting to the bathroom.", ["bath"])
