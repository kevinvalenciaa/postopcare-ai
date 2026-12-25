import pytest

from core.avoid_rule import is_avoid_line

AVOID_LINES = [
    "Don't lift more than 10 lb for 2 weeks.",
    "Don’t drive until you can brake hard without pain.",
    "Do not drink alcohol",
    "do not take more than 6 caplets in 24 hours, unless directed by a doctor",
    "Never drive while taking opioids.",
    "Avoid stairs for 2 days.",
    "No heavy lifting.",
    "Please don't soak the cuts.",
    "For 2 weeks, don't lift more than 10 lb.",
    "- Don't smoke.",
    "Don't drive. Don't drink alcohol.",
    "Avoid baths.\nAvoid pools.",
    "Do NOT sit in water. And do not go into a pool until your doctor says it’s OK.",
    "Don't put the cuts under water, such as in a bath or pool, until they heal or we say it's safe.",
]

OTHER_LINES = [
    "Eat small meals at first.",
    "Take your pain medicine as prescribed. Don't drive while taking opioids.",
    "Don't drive while taking opioids. Take your pain medicine as prescribed.",
    "Avoid baths, but showers are fine.",
    "Avoid baths; take showers.",
    "Avoid baths - take showers.",
    "Avoid ibuprofen: take acetaminophen.",
    "Don't take a bath. Shower instead.",
    "Don't take a bath. And take your medicine.",
    "Don't worry if you feel tired.",
    "Don't forget to take your medicine.",
    "Don't hesitate to call us.",
    "No dressing is needed.",
    "No follow-up visit needed.",
    "Nobody should smoke near you.",
    "You don't need to change the dressing.",
    "Normal meals are fine.",
    "",
]


@pytest.mark.parametrize("text", AVOID_LINES)
def test_line_of_only_donts_is_an_avoid_line(text: str):
    assert is_avoid_line(text)


@pytest.mark.parametrize("text", OTHER_LINES)
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)
