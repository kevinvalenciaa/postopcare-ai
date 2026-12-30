"""What the checks return for a whole guide: the sample sheet, stable keys, order and notes."""

import json
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session

from core.checks import Findings, Kind, Need, NoteKind, check_guide
from db.guides import copy_to_draft
from db.models import Guide, GuideVersion, Origin, Statement
from ingestion.source_importer import Packet, SuggestedLine, load_packets, to_row
from tests.planted_faults import build_guide

SAMPLE_SHEET = Path(__file__).parents[1] / "demo" / "sample_sheet.json"
TODAY = date(2026, 12, 25)
PACKETS = load_packets()
SUGGESTED_LINES = [
    pytest.param(packet, line, id=f"{surgery}: {line.text[:40]}")
    for surgery, packet in PACKETS.items()
    for line in packet.suggested_lines
]


def check(raw: dict[str, Any], today: date = TODAY) -> Findings:
    version, packet = build_guide(raw)
    return check_guide(version, packet, today)


def keys(raw: dict[str, Any]) -> list[str]:
    return [problem.key for problem in check(raw).problems]


@pytest.fixture
def sheet() -> dict[str, Any]:
    return json.loads(SAMPLE_SHEET.read_text(encoding="utf-8"))


@pytest.fixture
def settled_sheet(sheet: dict[str, Any]) -> dict[str, Any]:
    """The sample sheet after a clinician has settled its four problems."""
    lines = {line["text"]: line for line in sheet["lines"]}
    lines["You may shower after 24 hours."]["text"] = "You may shower after 48 hours."
    lines["No heavy lifting."] |= {
        "text": "Don’t lift more than 10 pounds for 4 weeks.",
        "origin": "clinician",
    }
    lines["Avoid stairs for 2 days."]["origin"] = "clinician"
    sheet["lines"].append(
        {
            "topic": "bleeding",
            "text": "Call us right away if there is bleeding around your cuts.",
            "action_level": "call_clinic",
            "origin": "clinician",
        }
    )
    return sheet


# The sample sheet


def test_sample_sheet_has_exactly_its_four_problems(sheet: dict[str, Any]):
    assert [problem.message for problem in check(sheet).problems] == [
        "No line says to call the clinic for bleeding.",
        "2 lines give different times for getting the cuts wet: “24 hours” and “2 days”.",
        "“No heavy lifting.” doesn’t say how many pounds or when the limit ends.",
        "No source we loaded sets a limit on this: “Avoid stairs for 2 days.”",
    ]


def test_sample_sheet_problems_name_their_lines(sheet: dict[str, Any]):
    lines = [
        [line.position for line in problem.lines] for problem in check(sheet).problems
    ]
    assert lines == [[], [1, 5], [2], [3]]


def test_sample_sheet_problems_say_what_to_supply(sheet: dict[str, Any]):
    assert [problem.needs for problem in check(sheet).problems] == [
        (Need.line,),
        (Need.one_answer,),
        (Need.pounds, Need.end),
        (Need.own_rule,),
    ]


def test_contradiction_shows_the_sources_that_disagree(sheet: dict[str, Any]):
    contradiction = check(sheet).problems[1]
    shown = " ".join(passage.text for passage in contradiction.passages)
    assert "first 24 hours" in shown and "48 hours after surgery" in shown


def test_problem_on_a_question_sources_answer_differently_shows_them_first(
    sheet: dict[str, Any],
):
    contradiction = check(sheet).problems[1]
    [disagreement] = [
        each
        for each in PACKETS[sheet["packet"]].disagreements
        if each.question == contradiction.disagreement
    ]
    shown_first = contradiction.passages[: len(disagreement.passages)]
    assert [passage.text for passage in shown_first] == [
        passage.text for passage in disagreement.passages
    ]


def test_problem_on_another_topic_mentions_no_disagreement(sheet: dict[str, Any]):
    assert check(sheet).problems[2].disagreement is None


def test_excerpts_are_the_passages_exact_words(sheet: dict[str, Any]):
    passages = [
        passage for problem in check(sheet).problems for passage in problem.passages
    ]
    assert all(part in passage.text for passage in passages for part in passage.excerpt)


def test_missing_topic_comes_with_a_line_to_add(sheet: dict[str, Any]):
    missing = check(sheet).problems[0]
    assert [line.text for line in missing.suggested_lines] == [
        "Call us right away if there is bleeding around your cuts."
    ]


def test_settling_the_four_problems_leaves_none(settled_sheet: dict[str, Any]):
    assert check(settled_sheet).problems == ()


# Keys and order


def test_same_guide_gives_the_same_findings(sheet: dict[str, Any]):
    first, second = check(sheet), check(sheet)
    assert [(p.key, p.message) for p in first.problems] == [
        (p.key, p.message) for p in second.problems
    ]


def test_moving_lines_keeps_every_key(sheet: dict[str, Any]):
    moved = sheet | {"lines": sheet["lines"][::-1]}
    assert sorted(keys(moved)) == sorted(keys(sheet))


def test_filing_a_line_under_another_topic_keeps_its_key(sheet: dict[str, Any]):
    moved = deepcopy(sheet)
    moved["lines"][1]["topic"] = "activity"
    assert sorted(keys(moved)) == sorted(keys(sheet))


def test_editing_one_line_keeps_the_other_keys(sheet: dict[str, Any]):
    before = keys(sheet)
    sheet["lines"][1]["text"] = "Don’t lift more than 10 pounds for 4 weeks."
    settled = {key for key in before if key.startswith("vague")}
    assert set(before) - set(keys(sheet)) == settled


def test_copying_a_guide_to_a_new_version_keeps_every_key(
    session: Session, sheet: dict[str, Any]
):
    version, packet = build_guide(sheet)
    version.guide = Guide(operation_name=sheet["operation_name"])
    version.number = 1
    session.add(version)
    session.commit()
    before = [problem.key for problem in check_guide(version, packet, TODAY).problems]

    draft = copy_to_draft(session, version)
    session.commit()

    assert [
        problem.key for problem in check_guide(draft, packet, TODAY).problems
    ] == before


def test_every_problem_has_its_own_key(sheet: dict[str, Any]):
    sheet["lines"] = sheet["lines"][:3] * 2
    assert len(keys(sheet)) == len(set(keys(sheet)))


def test_riskiest_problems_come_first(settled_sheet: dict[str, Any]):
    settled_sheet["lines"] = [
        {"topic": "other", "text": "Call your GP about results."},
        {"topic": "other", "text": "Questions? Call 555-0142."},
        {"topic": "lifting", "text": "No heavy lifting."},
        {"topic": "medicines", "text": "Take your medicine for a few days."},
        *(
            line
            for line in settled_sheet["lines"]
            if line["topic"] not in ("lifting", "bleeding")
        ),
    ]
    problems = check(settled_sheet).problems
    assert [problem.kind for problem in problems] == [
        Kind.missing,  # bleeding
        Kind.other_number,
        Kind.vague,  # the medicine
        Kind.vague,  # lifting
        Kind.wrong_country,
    ]


# Suggested lines


def add_line(packet: Packet, *lines: SuggestedLine) -> GuideVersion:
    return GuideVersion(
        daytime_phone="555-0100",
        after_hours_phone="555-0199",
        statements=[
            Statement(
                position=position,
                topic=line.topic,
                text=line.text,
                action_level=line.action_level,
                first_day=line.first_day,
                last_day=line.last_day,
                option=line.option,
                origin=Origin.source,
                source=to_row(line.passage.source),
                quote=line.passage.text,
            )
            for position, line in enumerate(lines)
        ],
    )


@pytest.mark.parametrize(("packet", "line"), SUGGESTED_LINES)
def test_suggested_line_raises_no_problem(packet: Packet, line: SuggestedLine):
    problems = check_guide(add_line(packet, line), packet, TODAY).problems
    assert [problem.message for problem in problems if problem.lines] == []


@pytest.mark.parametrize("packet", PACKETS.values(), ids=PACKETS)
def test_suggested_lines_raise_no_problem_together(packet: Packet):
    problems = check_guide(
        add_line(packet, *packet.suggested_lines), packet, TODAY
    ).problems
    assert [problem.message for problem in problems if problem.lines] == []


@pytest.mark.parametrize("packet", PACKETS.values(), ids=PACKETS)
def test_adding_the_offered_lines_settles_each_problem_that_had_one(packet: Packet):
    empty = check_guide(add_line(packet), packet, TODAY).problems
    offered = {problem.key: problem.suggested_lines for problem in empty}
    added = [line for lines in offered.values() for line in lines]

    left = {
        problem.key
        for problem in check_guide(add_line(packet, *added), packet, TODAY).problems
    }

    assert [key for key, lines in offered.items() if lines and key in left] == []


# No published source


def test_guide_without_a_packet_is_told_once(sheet: dict[str, Any]):
    notes = check(sheet | {"packet": None}).notes
    assert [note.kind for note in notes].count(NoteKind.no_published_source) == 1


def test_guide_without_a_packet_still_gets_the_checks_that_need_no_source(
    sheet: dict[str, Any],
):
    kinds = [problem.kind for problem in check(sheet | {"packet": None}).problems]
    assert kinds == [Kind.missing, Kind.contradiction, Kind.vague]


# Notes


def test_reading_level_is_a_note(settled_sheet: dict[str, Any]):
    kinds = [note.kind for note in check(settled_sheet).notes]
    assert kinds == [NoteKind.compared_with, NoteKind.reading_level]


def test_line_from_an_overdue_source_is_a_note(settled_sheet: dict[str, Any]):
    settled_sheet["lines"].append(
        {
            "topic": "other",
            "passage": "keyhole-smoke",
            "text": "Don’t smoke. It can take your body longer to heal.",
        }
    )
    overdue = [
        note
        for note in check(settled_sheet).notes
        if note.kind is NoteKind.source_overdue
    ]
    assert [note.message for note in overdue] == [
        "“Laparoscopy (keyhole surgery)” was due for review by its publisher on December 20, 2026."
    ]
