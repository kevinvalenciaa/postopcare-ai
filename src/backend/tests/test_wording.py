import pytest

from core.wording import (
    content_words,
    donts,
    is_word_for_word,
    mentions_any,
    same_words,
    sentences,
)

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


@pytest.mark.parametrize(
    ("text", "banned"),
    [
        ("Don’t drive for 2 days.", ["drive for 2 days."]),
        ("Do NOT smoke.", ["smoke."]),
        ("Never lift the baby.", ["lift the baby."]),
        ("Avoid stairs.", ["stairs."]),
        ("No swimming.", ["swimming."]),
        ("Stay out of the pool.", ["the pool."]),
        ("For 2 weeks, don't drive.", ["drive."]),
        ("Showers are fine, but no baths.", ["baths."]),
        ("Rest.\n- Do not smoke\n- Do not drink", ["smoke", "drink"]),
        ("You should not drive.", ["drive."]),
    ],
)
def test_dont_is_found_however_it_is_worded(text: str, banned: list[str]):
    assert list(donts(text)) == banned


@pytest.mark.parametrize(
    "text",
    [
        "Don’t worry if you feel tired.",
        "You don't need to stay in bed.",
        "Don’t wait to call us.",
        "No stitches need to come out, and no dressing is needed.",
        "Call us if you can't stop throwing up.",
        "Wash your hands to avoid infection.",
        "Walk every day.",
    ],
)
def test_reassurance_symptom_or_reason_is_not_a_dont(text: str):
    assert not donts(text)


def test_each_bullet_is_a_sentence():
    assert sentences("Call us if:\n- you have a fever of 101.5\n- you bleed") == [
        "Call us if:",
        "you have a fever of 101.5",
        "you bleed",
    ]


def test_answer_stays_with_its_question():
    text = "How long will I be off work? Three weeks. Then come back."
    assert sentences(text) == ["How long will I be off work? Three weeks.", "Then come back."]


def test_endings_do_not_change_the_subject():
    assert content_words("Don't drive") == content_words("driving")
