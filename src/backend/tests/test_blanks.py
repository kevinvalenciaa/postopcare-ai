import pytest

from core.blanks import blanks


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("See Dr. ____ on ____", ["____", "____"]),
        ("Take ___ tablets", ["___"]),
        ("Lift no more than ____lbs", ["____"]),
        ("Your visit is on [date].", ["[date]"]),
        ("Call [clinic's phone number]", ["[clinic's phone number]"]),
        ("No driving for [insert number of days]", ["[insert number of days]"]),
        ("Take [ ] tablets", ["[ ]"]),
        ("See {surgeon name}", ["{surgeon name}"]),
        ("Come back in *** weeks", ["***"]),
        ("Come back in [X] weeks", ["[X]"]),
        ("Come back in XX days", ["XX"]),
        ("See Dr. ...... in 2 weeks", ["......"]),
        ("Follow-up visit: TBD", ["TBD"]),
    ],
)
def test_blank_is_found_however_it_is_drawn(text: str, found: list[str]):
    assert blanks(text) == found


@pytest.mark.parametrize(
    "text",
    [
        "Take Tylenol [acetaminophen] for pain.",
        "Lift no more than [10 lb].",
        "Don't play martial arts [like karate].",
        "[x] No driving for 2 days",
        "*** CALL 911 ***",
        "Some bruising is normal.....",
        "Rest - then walk.",
        "See my_clinic.com/after_surgery",
        "Write down each dose (date and time).",
        "Call (402) 555-0136.",
    ],
)
def test_words_and_marks_that_say_something_are_not_blanks(text: str):
    assert not blanks(text)
