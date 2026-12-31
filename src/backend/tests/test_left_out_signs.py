"""Warning signs on a drafted guide's pages that no line has: which lists and sentences count."""

from __future__ import annotations

from datetime import date

import pytest

from core.checks import Kind, Problem
from core.checks.rules import check_guide
from core.drafting.assembly import NumberedPages, Proposal, assemble
from core.drafting.drafter import pages_to_draft_from
from core.licences import Licence
from db.models import ActionLevel, GuideVersion, Source, Statement, Topic
from ingestion.source_importer import Packet, PacketSource, packet_for, to_row
from tests.drafts import SURGERIES, kept_answer
from tests.test_draft_pieces import page_source

TODAY = date(2026, 12, 30)
CALL_RIGHT_AWAY = "Call RIGHT AWAY:"
KNEE_SIGNS_NO_OTHER_LINE_HAS = (
    "If the bandage moves and part of the wound is NOT covered",
    "If you feel sick to your stomach",
    "If it’s painful or hard to urinate",
    "If you have pain in your belly",
)


def left_out(
    sources: list[PacketSource],
    proposals: list[Proposal],
    packet: Packet | None = None,
    without: str | None = None,
) -> list[Problem]:
    pages = pages_to_draft_from(packet) if packet else sources
    rows: dict[str, Source] = {source.id: to_row(source) for source in sources}
    draft = assemble(NumberedPages(pages), proposals)
    version = GuideVersion(
        drafting={}, daytime_phone="402-555-0100", after_hours_phone="402-555-0199"
    )
    version.sources = list(rows.values())
    version.statements = [
        Statement(
            position=position,
            topic=line.topic,
            text=line.text,
            action_level=line.action_level,
            origin=line.origin,
            source=rows[line.source.id] if line.source else None,
            quote=line.quote,
        )
        for position, line in enumerate(draft.lines, start=1)
        if without is None or without not in line.text
    ]
    problems = check_guide(version, packet, TODAY).problems
    return [problem for problem in problems if problem.kind is Kind.left_out_sign]


def left_out_of_kept_draft(surgery_id: str, without: str | None = None) -> list[Problem]:
    packet = packet_for(surgery_id)
    proposals = [
        Proposal(
            tuple(line["pieces"]),
            Topic(line["topic"]),
            ActionLevel(line["action_level"]),
            line["wording"],
        )
        for line in kept_answer(surgery_id).lines
    ]
    return left_out(packet.sources, proposals, packet, without)


def left_out_of_page(*rows: str, licence: Licence = Licence.nhs) -> str:
    """What is reported of a page that no line quotes."""
    page = page_source(["Rest at home for a few days.", *rows, "Eat what you like."], licence)
    return "\n".join(problem.passages[0].text for problem in left_out([page], []))


@pytest.mark.parametrize("sign", KNEE_SIGNS_NO_OTHER_LINE_HAS)
def test_sign_below_call_right_away_does_not_go_missing(sign: str):
    problems = left_out_of_kept_draft("knee-replacement", without=CALL_RIGHT_AWAY)
    assert any(sign in problem.passages[0].text for problem in problems)


@pytest.mark.parametrize(
    "opening",
    [
        "Call RIGHT AWAY:",
        "Call us right away for:",
        "Contact your surgeon:",
        "Contact your surgeon right away with:",
        "Tell your nurse about:",
        "Let us know about:",
        "Go to urgent care with:",
        "When To Call",
        "Warning signs:",
    ],
)
@pytest.mark.parametrize("licence", [Licence.nhs, Licence.ahrq])
def test_opening_that_asks_for_a_call_makes_its_list_signs(opening: str, licence: Licence):
    signs = ("Pain in your belly", "Pee that is dark brown")
    reported = left_out_of_page(opening, *(f"- {sign}" for sign in signs), licence=licence)
    assert all(sign in reported for sign in signs)


def test_list_that_we_want_to_hear_about_has_signs():
    rows = ("- A fever over 101", "- Pee that is dark brown")
    assert "dark brown" in left_out_of_page("Problems we want to hear about:", *rows)


@pytest.mark.parametrize(
    "rows",
    [
        ("Call your doctor's office to schedule:", "- Your first visit", "- A visit with a nurse"),
        ("Ask your surgeon when you can:", "- Drive", "- Swim"),
        ("Possible problems after surgery include:", "- Infection", "- Bleeding"),
        ("Tell your doctor about any medicines you take:", "- Aspirin", "- Vitamins"),
        ("Bring to your visit:", "- A list of your medicines", "- Your insurance card"),
    ],
)
def test_list_of_something_else_has_no_signs(rows: tuple[str, ...]):
    assert left_out_of_page(*rows) == ""


@pytest.mark.parametrize(
    "sentence",
    [
        "Contact the office right away with bleeding from your bottom.",
        "Report bleeding from your vagina to your nurse.",
        "Bleeding from your bottom needs a call to your surgeon right away.",
    ],
)
def test_sentence_that_asks_for_a_call_without_an_if_is_a_sign(sentence: str):
    assert left_out_of_page(sentence) == sentence


@pytest.mark.parametrize(
    "sentence",
    [
        "Bleeding from your bottom is rare.",
        "Call your surgeon's office before you take medicine that can cause a nosebleed.",
    ],
)
def test_sentence_that_asks_for_no_call_is_no_sign(sentence: str):
    assert left_out_of_page(sentence) == ""


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_drug_label_leaves_out_no_sign(surgery_id: str):
    messages = [problem.message for problem in left_out_of_kept_draft(surgery_id)]
    assert not any("openFDA" in message for message in messages)
