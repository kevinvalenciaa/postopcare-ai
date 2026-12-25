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
    "You should not drive for 2 days.",
    "No driving while you are taking opioids.",
    "Don't drive until Dr. Lee says it's safe.",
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
    "Don't wait to call us.",
    "No restrictions.",
    "No driving. take your pain medicine.",
    "If you can't sleep, take your pain medicine.",
    "Skip a dose if you feel sick.",
    "You can't feel your arm for the first day.",
    "You should not feel pain when you walk.",
    "",
]

DONTS_AFTER_AN_INTRODUCTION = [
    "Do not: lift more than 10 lb",
    "Don’t: soak the cuts",
    "Avoid: driving for 1 week",
    "No: heavy lifting",
    "Never: drive while taking opioids",
    "You should not: drive",
    "Things to avoid: stairs",
    "For 2 weeks, do not: drive",
    "Activity restrictions: No lifting over 10 lb",
    "Activity restrictions: driving for 1 week",
]

OTHERS_AFTER_AN_INTRODUCTION = [
    "Do not: worry if you feel tired",
    "Avoid: baths, but showers are fine",
    "Avoid: baths. Take your medicine.",
    "Activity restrictions: walk every day",
    "Activity restrictions: take your pain medicine first",
    "Activity restrictions: driving is OK after 2 days",
    "Activity restrictions: lifting 10 lb or less",
    "Activity restrictions: none",
    "Do: walk every day",
    "Call us if you have: no bowel movement for 3 days",
    "If you can't: call us",
    "Can I drive? No: ask us first",
    "Do not:",
]


@pytest.mark.parametrize("text", [*AVOID_LINES, *DONTS_AFTER_AN_INTRODUCTION])
def test_line_of_only_donts_is_an_avoid_line(text: str):
    assert is_avoid_line(text)


@pytest.mark.parametrize("text", [*OTHER_LINES, *OTHERS_AFTER_AN_INTRODUCTION])
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)
