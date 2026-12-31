"""Which warning signs a text names, and whether a line says each of them."""

import pytest

from core.checks.said_signs import says, signs_below, signs_in

WOUND = "your wound has pus coming out of it or is painful, swollen, warm or red"


def names(text: str) -> list[str]:
    return [sign.text for sign in signs_in(text)]


def unsaid(passage: str, line: str) -> list[str]:
    return [sign.text for sign in signs_in(passage) if not says(line, sign)]


@pytest.mark.parametrize(
    ("text", "signs"),
    [
        (
            WOUND,
            ["your wound has pus coming out of it", "is painful", "swollen", "warm", "red"],
        ),
        (
            "pain that is severe or doesn’t get better",
            ["pain that is severe", "doesn’t get better"],
        ),
        ("pain in your chest or upper back", ["pain in your chest", "upper back"]),
        ("severe or lasting vomiting", ["lasting vomiting", "severe or lasting vomiting"]),
        ("burning when you urinate", ["burning when you urinate"]),
        ("a fall, even if you do not think that you have hurt yourself", ["a fall"]),
        ("you have a temperature of 38C or above", ["you have a temperature of 38C"]),
        (
            "you vomit blood or something that looks like coffee grounds",
            ["you vomit blood", "something that looks like coffee grounds"],
        ),
        ("symptoms of a blocked bowel, such as bloating and nausea", ["bloating", "nausea"]),
    ],
)
def test_each_sign_of_a_passage_is_named(text: str, signs: list[str]):
    assert names(text) == signs


@pytest.mark.parametrize(
    "text",
    [
        "Redness may be harder to see on brown skin.",
        "If you take ibuprofen, stop and call us if you vomit blood.",
        "Call us right away.",
        "Ask for an urgent GP appointment or call NHS 111.",
    ],
)
def test_text_that_warns_nobody_or_only_some_names_no_sign(text: str):
    assert names(text) == []


@pytest.mark.parametrize(
    ("passage", "line", "left_out"),
    [
        (
            WOUND,
            "Call us if your wound is painful, swollen, warm or red.",
            ["your wound has pus coming out of it"],
        ),
        (
            "pain that is severe or doesn’t get better when you take pain medicines",
            "Call us right away if your pain is severe.",
            ["doesn’t get better when you take pain medicines"],
        ),
        ("a fever or chills", "Call us if you have a fever.", ["chills"]),
        ("pain in your chest or upper back", "Call 911 for chest pain.", ["upper back"]),
        ("your wound is warm", "Call us if you feel hot, cold or shivery.", ["your wound is warm"]),
        ("you feel sick", "Call us if you throw up.", ["you feel sick"]),
    ],
)
def test_sign_that_a_line_leaves_out_is_found(passage: str, line: str, left_out: list[str]):
    assert unsaid(passage, line) == left_out


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("cramping pain in your leg", "Call us if you have pain in your leg."),
        ("severe belly pain", "Call us if your tummy hurts."),
        ("severe or continuous vomiting", "Call us if you keep throwing up."),
        ("vomiting that won’t stop", "Call us if you can’t keep fluids down."),
        ("bleeding so heavily that you soak a pad in an hour", "Call us if you bleed a lot."),
        (
            "pain that is not controlled by your medicine",
            "Call us if pain won’t go away with pain pills.",
        ),
        ("a high temperature, or feel hot, cold or shivery", "Call us for a fever or chills."),
        ("your wound is oozing pus", "Call us if pus comes out of your cut."),
        ("bleeding that soaks your bandage", "Call us if you are bleeding a lot."),
        ("a bruise keeps getting bigger", "Call us if a cut opens, or if a bruise gets bigger."),
        (
            "a cut or something like a nosebleed that doesn’t stop bleeding",
            "Call us if a cut or nosebleed doesn’t stop bleeding.",
        ),
    ],
)
def test_other_or_broader_words_say_the_sign(passage: str, line: str):
    assert unsaid(passage, line) == []


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("pain that does not go away", "Call us if your pain is severe."),
        ("pain that does not go away", "Call us if severe pain does not go away."),
        ("you feel faint", "Call us if you feel faint and it does not go away."),
        ("pain in your belly", "Call us if you have pain in your leg."),
        ("bleeding", "Call us if your nose bleeds and doesn’t stop."),
        ("New pain in your leg", "Call us if you have throbbing or cramping pain in your leg."),
        ("New pain in your leg", "Call us if your leg is tender."),
        ("any other severe problems", "Call 911 for chest pain or any other severe pain."),
    ],
)
def test_narrower_line_does_not_say_the_sign(passage: str, line: str):
    assert unsaid(passage, line) == [passage]


@pytest.mark.parametrize(
    "line",
    [
        "Call us if there is blood in your stool.",
        "Call us if you have bloody stools.",
        "Call us if there is blood in your urine.",
        "Call us if your gums bleed.",
        "Call us if your ears are bleeding.",
        "Call us if your breasts bleed.",
        "Call us if your stomach is bleeding.",
    ],
)
def test_bleeding_somewhere_else_is_not_bleeding_around_a_wound(line: str):
    assert unsaid("bleeding around your wounds", line) == ["bleeding around your wounds"]


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("blood in your stool", "Call us if you have bloody stools."),
        ("bloody urine", "Call us if there is blood in your pee."),
        ("your gums bleed", "Call us if you have any bleeding."),
        ("black stools", "Call us if your poop is black."),
        ("pain in your belly", "Call us if your stomach hurts."),
        ("you feel faint", "Call us if you feel faint, or have pain in your belly."),
    ],
)
def test_place_in_other_words_is_the_same_place(passage: str, line: str):
    assert unsaid(passage, line) == []


@pytest.mark.parametrize(
    "line",
    [
        "Call 911 if you have any other severe problems.",
        "Call 911 for any other serious symptoms.",
        "Call 911 if you think something is wrong.",
        "Call 911 in any emergency.",
    ],
)
def test_line_for_everything_else_says_any_other_severe_problems(line: str):
    assert unsaid("any other severe problems", line) == []


# Fevers


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("a fever", "Call us if you have a fever of 101.5 °F or higher."),
        ("a high temperature", "Call us if your temperature is over 101."),
        ("a fever of 100.4 °F or higher", "Call us if you have a fever over 103 °F."),
        ("a fever of 100.4 °F or higher", "Call us if you have a fever (over 103 °F)."),
        ("a temperature of 38 °C or above", "Call us for a fever above 101 °F."),
        ("a fever of 101 °F", "Call us for a fever. A fever is 103 °F or higher."),
        ("a fever", "Check your temperature twice a day. Call us if it is over 103 °F."),
        ("a fever", "Call us if you feel hot, cold or shivery."),
    ],
)
def test_line_for_a_higher_fever_does_not_say_a_lower_one(passage: str, line: str):
    assert unsaid(passage, line) == [passage.removesuffix(" or higher").removesuffix(" or above")]


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("a fever of 101.5 °F or higher", "Call us if you have a fever."),
        ("a fever of 101.5 °F or higher", "Call us if you have a fever over 100.4 °F."),
        ("a fever of 101.5 °F or higher", "Call us for a fever of 101.5 degrees F."),
        ("a temperature of 38 °C or above", "Call us for a fever of 100.4 °F or higher."),
        ("a fever of 100.4 °F or higher", "Call us if your temperature is above 38 °C."),
        ("a fever", "Call us for a temperature of 100.4 °F or higher."),
    ],
)
def test_line_for_a_lower_fever_says_a_higher_one(passage: str, line: str):
    assert unsaid(passage, line) == []


def test_line_that_says_what_counts_as_a_fever_says_a_fever():
    line = "Call us right away if you have a fever. A fever is 101.5 °F or higher."
    assert unsaid("a fever", line) == []


def test_opening_of_a_list_says_more_about_each_sign():
    [nausea] = signs_below("Call us if you still have:", "nausea")
    assert not says("Call us if you have severe nausea.", nausea)
    assert says("Call us if you continue to have nausea.", nausea)
