"""The numbers on the page "How we tested", and the counting behind them. No model is asked here."""

from __future__ import annotations

import pytest

from core.checks import Kind, Need, Problem
from core.wording import straight_quotes
from db.models import ActionLevel, Statement, Topic
from tests.evals.drafts import compared_lines, read_drafted
from tests.evals.page import PAGE_DATA, as_text, page_data
from tests.evals.sheets.answers import kept_for
from tests.evals.sheets.cases import SURGERIES, Advice, Sheet, Side, read_sheets
from tests.evals.sheets.pasted import Draft
from tests.evals.sheets.score import Mistake, Score, score

EVERY_DAY = range(120)
REPOSITORY = PAGE_DATA.parents[2]


def test_page_shows_what_the_tests_found():
    assert PAGE_DATA.read_text(encoding="utf-8") == as_text(page_data()), (
        "Run python -m tests.evals.page"
    )


@pytest.fixture(params=SURGERIES)
def sheet(request: pytest.FixtureRequest) -> Sheet:
    return next(sheet for sheet in read_sheets() if sheet.name == request.param)


def test_every_right_answer_is_in_the_words_of_its_sheet(sheet: Sheet):
    answers = [*(advice.text for advice in sheet.advice), *sheet.no_advice]
    assert [text for text in answers if not _has_in_order(sheet.text, text)] == []


def _has_in_order(sheet: str, text: str) -> bool:
    """A page number can stand between two words, so they needn't be next to each other."""
    words = iter(_words(sheet))
    return all(word in words for word in _words(text))


def _words(text: str) -> list[str]:
    return straight_quotes(text).replace("•", " ").split()


def test_every_text_was_pasted_three_times(sheet: Sheet):
    assert len(kept_for(sheet).pastes) == 3


def test_every_compared_line_has_a_passage():
    assert all(each.line.quote for each in compared_lines(read_drafted()))


def advice(text: str, side: Side, days: range = EVERY_DAY, needs: str = "") -> Advice:
    return Advice(text, frozenset({Topic.other}), frozenset({side}), days, "", needs)


def line(text: str, group: ActionLevel = ActionLevel.none, **fields) -> Statement:
    return Statement(text=text, topic=Topic.other, action_level=group, **fields)


def mistakes(wanted: Advice | list[Advice], *lines: Statement) -> list[Mistake]:
    return [difference.mistake for difference in _score(wanted, *lines).differences]


def _score(wanted: Advice | list[Advice], *lines: Statement, problems=()) -> Score:
    all_wanted = wanted if isinstance(wanted, list) else [wanted]
    sheet = Sheet("test", "Knee replacement", "", tuple(all_wanted), ())
    return score(sheet, Draft(lines, tuple(problems)))


FEVER = advice("Fever over 101", Side.call_us)
CHEST_PAIN = advice("Chest pain", Side.call_911)
KNEEL = advice("Kneel", Side.avoid)


def test_advice_where_it_belongs_is_right():
    assert mistakes(FEVER, line("Call us for: Fever over 101", ActionLevel.call_clinic)) == []


def test_advice_in_no_line_is_left_out():
    assert mistakes(FEVER, line("Rest your leg.")) == [Mistake.left_out]


def test_reason_to_call_that_became_something_to_do_is_lost():
    assert mistakes(FEVER, line("Fever over 101")) == [Mistake.help_lost]


def test_emergency_under_call_us_is_too_weak():
    under_call_us = line("Chest pain", ActionLevel.call_clinic)
    assert mistakes(CHEST_PAIN, under_call_us) == [Mistake.help_too_weak]


def test_reason_to_call_under_911_is_too_urgent():
    assert mistakes(FEVER, line("Fever over 101", ActionLevel.call_911)) == [
        Mistake.help_too_urgent
    ]


def test_dont_that_reads_like_a_do_is_lost():
    assert mistakes(KNEEL, line("Kneel")) == [Mistake.dont_lost]


def test_advice_without_the_words_above_it_lost_them():
    ice = advice("Use ice", Side.do, needs="first 3 days")
    assert mistakes(ice, line("Use ice")) == [Mistake.words_lost]


def test_advice_that_waits_shows_too_late():
    shower = advice("You may shower", Side.do)
    assert mistakes(shower, line("You may shower", first_day=3)) == [Mistake.shown_too_late]


def test_limit_that_is_over_early_ends_too_early():
    drive = advice("Do not drive", Side.avoid, days=range(14))
    assert mistakes(drive, line("Do not drive", last_day=6)) == [Mistake.ends_too_early]


def test_advice_for_two_lines_in_one_is_joined():
    wanted = [advice("Rest.", Side.do), advice("Drink water.", Side.do)]
    assert mistakes(wanted, line("Rest. Drink water.")) == [Mistake.joined]


def test_line_that_has_to_be_written_out_is_no_mistake():
    table = line("Kneel: 2 weeks")
    problem = Problem("key", Kind.mixed_sides, "Write it out.", (Need.one_side,), (table,))
    result = _score(KNEEL, table, problems=[problem])
    assert (result.differences, result.donts.to_write_out) == ((), 1)


@pytest.mark.parametrize("readme", ["README.md", "src/backend/tests/evals/README.md"])
def test_readme_has_the_newest_count_of_planted_mistakes(readme: str):
    blind = page_data()["blind"]
    text = (REPOSITORY / readme).read_text(encoding="utf-8")
    assert f"{blind['caught']} of {blind['mistakes']}" in text


def test_readme_has_the_newest_headlines():
    data = page_data()
    drafts, help_, guide = data["drafts"], data["sheets"]["reasonsToGetHelp"], data["oneGuide"]
    headlines = [
        f"The rules alone found {data['blind']['caughtByRules']}",
        f"raised {data['realGuides']['falseAlarms']['byAi']} false alarms",
        f"kept all {help_['pieces'] - help_['seriouslyWrong']} reasons to get help",
        f"{drafts['lines'] - len(drafts['different'])} of {drafts['lines']} drafted lines",
        f"{_typical(guide, 'seconds')} seconds and costs {_typical(guide, 'cents')} cents",
    ]
    text = (REPOSITORY / "README.md").read_text(encoding="utf-8")
    assert [headline for headline in headlines if headline not in text] == []


def _typical(guide: dict, unit: str) -> str:
    return f"{guide['fromASheet'][unit]['middle']} to {guide['fromPages'][unit]['middle']}"
