"""Which questions say that the published sources disagree."""

from __future__ import annotations

from datetime import date

from core.checks.findings import Problem
from core.checks.rules import check_guide
from core.drafting.drafter import pages_to_draft_from
from ingestion.source_importer import packet_for
from tests.test_left_out_limits import GALLBLADDER, KNEE, a_draft


def question(surgery_id: str, key: str) -> Problem:
    """The one that an empty draft gets."""
    packet = packet_for(surgery_id)
    version = a_draft(pages_to_draft_from(packet), "Rest.")
    [asked] = [
        problem
        for problem in check_guide(version, packet, date(2026, 12, 1)).problems
        if problem.key == key
    ]
    return asked


def test_missing_shower_line_shows_that_sources_disagree_on_showers():
    assert question(GALLBLADDER, "missing:showering").disagreement


def test_missing_bath_line_mentions_no_disagreement_on_showers():
    assert question(GALLBLADDER, "missing:showering:bathing").disagreement is None


def test_missing_bath_line_shows_what_the_sources_say_about_baths():
    passages = question(GALLBLADDER, "missing:showering:bathing").passages
    assert passages and all(
        "bath" in passage.text or "swim" in passage.text for passage in passages
    )


def test_left_out_passage_on_when_to_drive_shows_the_disagreement():
    assert question(KNEE, "left_out_limit:driving").disagreement


def test_left_out_passage_on_another_rule_mentions_no_disagreement():
    packet = packet_for(KNEE)
    version = a_draft(pages_to_draft_from(packet), "Don’t drive for ____ after surgery.")
    problems = check_guide(version, packet, date(2026, 12, 1)).problems
    [asked] = [each for each in problems if each.key == "left_out_limit:driving"]
    assert "Do not drive to the emergency room." in [each.text for each in asked.left_out]
    assert asked.disagreement is None
