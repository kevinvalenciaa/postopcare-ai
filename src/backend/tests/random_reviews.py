"""Somebody who clicks around on the review page without a plan, to try what no test thought of."""

from __future__ import annotations

from random import Random
from typing import Any, Callable, Optional

from httpx import Response

from db.models import Topic
from tests.ai_checks import CONTRADICTING, HALF_A_DONT, VAGUE
from tests.test_reviews_api import BLEEDING_LINE, TABLE, UNCLEAR_LIST, ReviewScreen, undoing

TEXTS = (
    BLEEDING_LINE,
    *CONTRADICTING,
    HALF_A_DONT,
    VAGUE,
    TABLE["text"],
    UNCLEAR_LIST["text"],
    "Call 911 if you have chest pain or can’t breathe.",
    "Call us if you have a fever over 101°F.",
    "Do not drink alcohol for 48 hours.",
    "Don’t lift more than 10 lb for 2 weeks.",
    "Don’t lift more than 20 lb for 2 weeks.",
    "Drive home.",
    "If you have a drain, empty it twice a day.",
    "No heavy lifting.",
    "See Dr. ____ in 2 weeks.",
    "Walk a little every day.",
    "You may shower after 2 days.",
)
GROUPS = (None, "none", "normal", "call_clinic", "call_911")
# Few enough to change each of them again and again. That is where an old result would show.
LINES_TO_CHANGE = 4
Click = Callable[[ReviewScreen, Random], Optional[Response]]


def click_somewhere(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    """The answer, or nothing if the page has none of what the click is for."""
    click = chance.choice(CLICKS)
    return click(screen, chance)


def _one_of(shown: list[Any], chance: Random) -> Any:
    return chance.choice(shown) if shown else None


def _a_line(screen: ReviewScreen, chance: Random) -> Any:
    return _one_of(screen.shown["lines"][:LINES_TO_CHANGE], chance)


def _reword(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    line = _a_line(screen, chance)
    group = chance.choice(GROUPS)
    return line and screen.reword(line["text"], chance.choice(TEXTS), actionLevel=group)


def _change_topic(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    line = _a_line(screen, chance)
    return line and screen.reword(line["text"], line["text"], topic=chance.choice([*Topic]))


def _write(screen: ReviewScreen, chance: Random) -> Response:
    return screen.write(chance.choice(TEXTS), chance.choice([*Topic]), chance.choice(GROUPS))


def _write_out(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    line = _a_line(screen, chance)
    return line and screen.write_out(line["text"], "\n".join(chance.sample(TEXTS, 2)))


def _delete(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    line = _a_line(screen, chance)
    return line and screen.try_to_delete(line["text"])


def _undo(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    edit = _one_of(screen.shown["edits"], chance)
    return edit and screen.send("DELETE", *undoing(edit))


def _keep(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    problem = _one_of(screen.shown["problems"], chance)
    return problem and screen.send("POST", "/problems/keep", {"key": problem["key"]})


def _answer_a_passage(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    passages = [each for problem in screen.shown["problems"] for each in problem["leftOut"]]
    passage, answer = _one_of(passages, chance), chance.choice(("add", "confirm"))
    return passage and screen.send("POST", f"/left-out/{answer}", {"key": passage["key"]})


def _answer_a_suggestion(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    suggestion = _one_of(screen.shown["suggestions"], chance)
    answer = chance.choice(("add", "skip"))
    return suggestion and screen.send("POST", f"/suggestions/{answer}", {"key": suggestion["key"]})


def _confirm(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    step = _one_of(screen.shown["steps"], chance)
    return step and screen.send("POST", "/topics/confirm", {"topic": step["topic"]})


def _withdraw_an_answer(screen: ReviewScreen, chance: Random) -> Optional[Response]:
    decision = _one_of(screen.shown["decisions"], chance)
    return decision and screen.send("DELETE", f"/decisions/{decision['id']}")


def _change_phones(screen: ReviewScreen, chance: Random) -> Response:
    daytime, after_hours = chance.choice(("", "555-0100")), chance.choice(("", "555-0199"))
    return screen.send("PUT", "/phones", {"daytimePhone": daytime, "afterHoursPhone": after_hours})


def _ask_the_model(screen: ReviewScreen, _chance: Random) -> Response:
    return screen.send("POST", "/ai-check")


CLICKS: tuple[Click, ...] = (
    *[_reword] * 4,
    _change_topic,
    _write,
    _write_out,
    _delete,
    *[_undo] * 2,  # or a guide only ever moves away from what it was
    _keep,
    _answer_a_passage,
    _answer_a_suggestion,
    _confirm,
    _withdraw_an_answer,
    _change_phones,
    _ask_the_model,
)
