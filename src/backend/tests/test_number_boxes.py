"""A number goes into the line's own words, and the finished line settles the problem."""

from collections.abc import Iterator
from typing import Optional

import pytest

from core.checks import Amount, Kind, LineToFill, NumberBox, Problem, check_guide
from core.guide_days import days_in
from db.models import GuideVersion, Origin, Statement
from ingestion.source_importer import Packet
from tests.planted_faults import SETS, TODAY, build_guide, plant, read_set

TYPED = {
    Amount.pounds: "15 lb",
    Amount.time: "3 weeks",
    Amount.temperature: "101°F",
    Amount.times_a_day: "3 times a day",
}


def filled(line: LineToFill, answers: dict[Amount, str] = TYPED) -> str:
    return "".join(
        answers[part.asks_for] if isinstance(part, NumberBox) else part
        for part in line.parts
    )


def problems_on(*texts: str, topic: str = "other") -> tuple[Problem, ...]:
    lines = [{"topic": topic, "text": text, "origin": "clinician"} for text in texts]
    phones = {"daytime_phone": "555-0100", "after_hours_phone": "555-0199"}
    version, packet = build_guide({"packet": None, "lines": lines} | phones)
    problems = check_guide(version, packet, TODAY).problems
    return tuple(problem for problem in problems if problem.missing is None)


def finished_lines(*texts: str, answers: dict[Amount, str] = TYPED) -> list[str]:
    [problem] = problems_on(*texts)
    return [filled(line, answers) for line in problem.fill_in.lines]


@pytest.mark.parametrize(
    ("text", "finished"),
    [
        ("No heavy lifting.", "Don’t lift more than 15 lb for 3 weeks."),
        ("No heavy lifting for 2 weeks.", "Don’t lift more than 15 lb for 2 weeks."),
        ("Avoid heavy lifting.", "Avoid lifting over 15 lb for 3 weeks."),
        ("Don’t lift anything heavy.", "Don’t lift anything over 15 lb for 3 weeks."),
        ("Don’t lift heavy objects.", "Don’t lift objects over 15 lb for 3 weeks."),
        ("Don’t drive.", "Don’t drive for 3 weeks."),
        ("Don’t drive for a while.", "Don’t drive for 3 weeks."),
        ("Don’t lift over 10 pounds.", "Don’t lift over 10 pounds for 3 weeks."),
        ("Limited lifting for 2 weeks.", "Lifting up to 15 lb for 2 weeks."),
    ],
)
def test_number_goes_into_the_lines_own_words(text: str, finished: str):
    assert finished_lines(text) == [finished]


def test_words_after_the_limit_stay_after_it():
    assert finished_lines("Don’t drive because the pills make you sleepy.") == [
        "Don’t drive for 3 weeks because the pills make you sleepy."
    ]


def test_line_with_no_words_for_a_weight_gets_a_sentence():
    text = "Don’t lift your heavy suitcase for 2 weeks."
    assert finished_lines(text) == [f"{text} The most you may lift is 15 lb."]


def test_one_answer_goes_into_both_lines():
    lines = finished_lines(
        "You may shower after 24 hours.",
        "Keep the cuts dry for 2 days.",
        answers={Amount.time: "48 hours"},
    )
    assert lines == [
        "You may shower after 48 hours.",
        "Keep the cuts dry for 48 hours.",
    ]


def test_contradiction_offers_the_amounts_the_lines_give():
    [problem] = problems_on(
        "You may shower after 24 hours.", "Keep the cuts dry for 2 days."
    )
    assert problem.fill_in.choices == ("24 hours", "2 days")


def test_vague_limit_offers_no_number():
    [problem] = problems_on("No heavy lifting.")
    assert problem.fill_in.choices == ()


def test_amount_that_no_other_fits_has_no_box():
    [problem] = problems_on(
        "You can drive the day after surgery.", "Don’t drive for 2 weeks after surgery."
    )
    assert problem.kind is Kind.contradiction and problem.fill_in is None


def test_line_with_an_amount_for_each_patient_has_no_box():
    [problem] = problems_on(
        "Wait 6 weeks to drive after a total knee replacement, or 3 weeks after a partial one.",
        "You can drive 4 weeks after surgery.",
    )
    assert problem.kind is Kind.contradiction and problem.fill_in is None


def test_fever_gets_a_temperature():
    fever = problems_on("Call us if you have a fever.")[-1]
    assert [filled(line) for line in fever.fill_in.lines] == [
        "Call us if you have a fever over 101°F."
    ]


# Every guide and fault in the fixtures


def guides() -> Iterator[tuple[GuideVersion, Optional[Packet]]]:
    for data in map(read_set, SETS):
        clean = {guide["id"]: guide for guide in data["guides"]}
        yield from map(build_guide, clean.values())
        for fault in data["faults"]:
            yield build_guide(plant(clean[fault["guide"]], fault))


def fill(line: Statement, text: str) -> None:
    line.text, line.origin, line.source, line.quote = text, Origin.clinician, None, None
    line.first_day, line.last_day = days_in(text, line.topic)


def test_filling_the_boxes_settles_the_problem_in_every_fixture():
    still_open = []
    for version, packet in guides():
        for problem in check_guide(version, packet, TODAY).problems:
            if problem.fill_in is None:
                continue
            for line in problem.fill_in.lines:
                fill(line.line, filled(line))
            after = check_guide(version, packet, TODAY).problems
            still_open += [problem.message for each in after if each.key == problem.key]
    assert still_open == []
