import pytest

from core.headings import read_without_heading
from core.wording import (
    content_words,
    donts,
    is_word_for_word,
    mentions_any,
    same_words,
    sentences,
    word_stems,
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


def test_word_stems_keep_the_common_words():
    assert word_stems("Get up and walking") == {"get", "up", "and", "walk"}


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
        ("If you have a drain, please don't bathe.", ["bathe."]),
        ("You can't drive for 1 week.", ["drive for 1 week."]),
        ("Cannot drive for 1 week.", ["drive for 1 week."]),
        ("For 24 hours do not drive or sign papers.", ["drive or sign papers."]),
        ("Nothing over 10 lb.", ["over 10 lb."]),
        ("✗ Drive", ["Drive"]),
        ("✓ Walk ✗ Drive", ["Drive"]),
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
        "If you can't sleep, take your medicine.",
        "No stitches are used.",
        "Wash your hands to avoid infection.",
        "Walk every day.",
        "Call us if you can't drink.",
        "Nothing is wrong if you feel tired.",
        "⛔ Call us before you take ibuprofen",
    ],
)
def test_reassurance_symptom_or_reason_is_not_a_dont(text: str):
    assert not donts(text)


@pytest.mark.parametrize(
    ("text", "banned"),
    [
        ("Do not: lift more than 10 lb", ["lift more than 10 lb"]),
        ("DO NOT: - drive", ["drive"]),
        ("Don’t: drive", ["drive"]),
        ("Avoid: driving for 1 week", ["driving for 1 week"]),
        ("Avoid: no driving", ["driving"]),
        ("Avoid these activities for 2 weeks: driving", ["driving"]),
        ("No: driving", ["driving"]),
        ("Never: drive", ["drive"]),
        ("You should not: drive", ["drive"]),
        ("Do not do any of the following: drive", ["drive"]),
        ("Do not take: aspirin", ["take aspirin"]),
        ("Things to avoid: driving", ["driving"]),
        ("Don’ts: drive", ["drive"]),
        ("Unless we say so, do not: drive", ["drive"]),
        ("For the first 2 weeks do not: drive", ["drive"]),
        ("Activity restrictions: no driving", ["driving"]),
        ("Activity restrictions: driving for 1 week", ["driving for 1 week"]),
        ("Activity: Do not: drive", ["drive"]),
        ("DAYS 2 TO 10: AVOID: gripping hard", ["gripping hard"]),
        ("LIFTING: Nothing over 10 lb", ["over 10 lb"]),
        ("Driving: not for 2 weeks", ["Driving for 2 weeks"]),
        ("SMOKING: Don't.", ["SMOKING."]),
        ("Week 1 - week 2 - driving: not yet", ["driving yet"]),
    ],
)
def test_introduction_is_read_with_its_item(text: str, banned: list[str]):
    assert list(donts(text)) == banned


def test_dashes_in_front_of_a_heading_keep_its_ban():
    assert read_without_heading("2 weeks: - - home exercises: avoid") == "no home exercises"


@pytest.mark.parametrize(
    ("text", "banned"),
    [
        ("Avoid ibuprofen: take acetaminophen.", ["ibuprofen"]),
        ("Do not drive: ask for a ride.", ["drive"]),
        ("Driving: do not drive for 2 days.", ["drive for 2 days."]),
        ("Can I drive? No: ask us first.", []),
    ],
)
def test_other_colon_keeps_its_halves_apart(text: str, banned: list[str]):
    assert list(donts(text)) == banned


@pytest.mark.parametrize(
    "text",
    [
        "Call 911 if you have: no feeling in your leg",
        "Call us if: you can't stop throwing up",
        "Call us for: a fever, no urine for 8 hours; no bowel movement",
        "Activity restrictions: walk every day",
        "Activity restrictions: driving is OK after 2 days",
    ],
)
def test_sign_or_permission_after_an_introduction_is_not_a_dont(text: str):
    assert not donts(text)


def test_extension_does_not_end_a_sentence():
    assert sentences("Call 555-0142 ext. 3.") == ["Call 555-0142 ext. 3."]


def test_ticks_and_crosses_open_a_sentence():
    assert sentences("✓ Walk ✗ Drive") == ["✓ Walk", "✗ Drive"]


@pytest.mark.parametrize(
    "text",
    [
        "Do not take St. John's wort.",
        "Lift no more than approx. 10 lb.",
        "Take a pain pill, e.g. Tylenol.",
        "Know a cold vs. COVID-19.",
    ],
)
def test_short_form_does_not_end_a_sentence(text: str):
    assert sentences(text) == [text]


@pytest.mark.parametrize("first", ["Go to 5 Main St.", "Do not eat after 10 p.m."])
def test_sentence_can_end_with_a_short_form(first: str):
    assert sentences(f"{first} Bring your medicines.") == [first, "Bring your medicines."]


def test_doctors_title_does_not_end_a_sentence():
    text = "See Dr. Lee in 2 weeks. Bring your medicines."
    assert sentences(text) == ["See Dr. Lee in 2 weeks.", "Bring your medicines."]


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


@pytest.mark.parametrize(
    "words",
    ["cross crosses crossed crossing", "press pressing", "pass passing", "loss lose losing"],
)
def test_word_that_ends_with_ss_is_the_same_with_an_ending(words: str):
    assert len(word_stems(words)) == 1


@pytest.mark.parametrize("words", ["dress dressing", "glass glasses"])
def test_other_thing_with_the_same_beginning_is_another_word(words: str):
    assert len(word_stems(words)) == 2
