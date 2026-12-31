"""A "do not" or a time on a drafted guide's pages that no line has: who is asked, and how."""

from __future__ import annotations

import re
from datetime import date
from functools import lru_cache
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.action_words import asks_for_help
from core.blanks import blanks
from core.checks import Kind
from core.checks.left_out_limits import limits_of
from core.checks.rules import check_guide
from core.checks.said_limits import limits_in
from core.checks.subjects import Subject
from core.checks.surgeons_limits import sets_the_limit
from core.drafting.drafter import pages_to_draft_from
from core.drafting.pieces import cut
from core.licences import Licence
from core.review.changes import add_left_out
from db.models import ActionLevel, Guide, GuideVersion, Origin, Statement, Topic
from ingestion.source_importer import PacketSource, load_packets, packet_for, to_row
from tests.drafts import SURGERIES, kept_answer
from tests.fake_openai import FakeModel
from tests.test_draft_faults import draft_from
from tests.test_draft_pieces import page_source
from tests.test_drafts_api import confirm_all, drafted, leave_out, settle_all
from tests.test_reviews_api import ReviewScreen, stored_line

GALLBLADDER = "keyhole-gallbladder-removal"
KNEE = "knee-replacement"
MOST_QUESTIONS = 8
WATER = "Make sure the water is not too hot, as it can make the wounds bleed."
NO_FLYING = "Do not fly for 48 hours after having a laparoscopy."
NO_FLYING_ON_THE_PAGE = "do not fly for 48 hours after having a laparoscopy"
EMERGENCY_ROOM = "Do not drive to the emergency room."


def a_draft(pages: list[PacketSource], *lines: str) -> GuideVersion:
    return GuideVersion(
        guide=Guide(operation_name="Toe surgery"),
        sources=[to_row(page) for page in pages],
        statements=[a_line(text, position) for position, text in enumerate(lines)],
        drafting={"page_count": len(pages), "dropped": {}, "line_keys": []},
    )


def a_line(text: str, position: int) -> Statement:
    return Statement(
        text=text,
        position=position,
        topic=Topic.other,
        action_level=ActionLevel.none,
        origin=Origin.clinic,
    )


def asked_about(version: GuideVersion, surgery_id: str | None = None):
    packet = packet_for(surgery_id) if surgery_id else None
    problems = check_guide(version, packet, date(2026, 12, 1)).problems
    return [problem for problem in problems if problem.kind is Kind.left_out_limit]


def passages_asked(*rows: str, lines: tuple[str, ...] = (), licence: Licence = Licence.nhs):
    questions = asked_about(a_draft([page_source(list(rows), licence)], *lines))
    return [each for question in questions for each in question.left_out]


def texts_asked(*rows: str, **page: Any) -> list[str]:
    return [each.text for each in passages_asked(*rows, **page)]


# What is asked


@pytest.mark.parametrize("text", ["Do not fly for 48 hours.", "Use a cane for 3 weeks."])
def test_what_no_line_says_is_asked(text: str):
    assert texts_asked(text) == [text]


def test_what_a_line_says_is_not_asked():
    assert texts_asked("Do not fly for 48 hours.", lines=("Do not fly for 2 days.",)) == []


def test_plain_advice_is_not_asked():
    assert texts_asked("Walk a little more each day.") == []


def test_warning_sign_has_a_check_of_its_own():
    assert texts_asked("Call 911 if you cannot breathe.") == []


def test_sheet_that_was_pasted_is_not_asked_about():
    version = a_draft([page_source(["Do not fly for 48 hours."])])
    version.drafting = None
    assert asked_about(version) == []


def test_passages_on_one_topic_are_one_question():
    version = a_draft([page_source(["Avoid soda.", "Do not drink alcohol.", "Never smoke."])])
    assert [len(question.left_out) for question in asked_about(version)] == [2, 1]


def test_questions_have_messages_of_their_own():
    version = a_draft([page_source(["Avoid soda.", "Do not fly for 48 hours."])])
    assert [question.message for question in asked_about(version)] == [
        "Should the guide say this about food and drink too?",
        "Should the guide say this too?",
    ]


def test_two_pages_that_say_the_same_are_asked_about_once():
    pages = [
        page_source(["Do not smoke."]),
        page_source(["Do NOT smoke for 4 weeks."], Licence.ahrq),
    ]
    [question] = asked_about(a_draft(pages))
    [passage] = question.left_out
    assert [each.text for each in passage.passages] == [
        "Do not smoke.",
        "Do NOT smoke for 4 weeks.",
    ]


def test_two_conditions_are_two_passages():
    rows = ("Do not drink alcohol for 48 hours.", "Do not drink alcohol while you take opioids.")
    assert texts_asked(*rows) == list(rows)


# What a passage becomes as a line


def test_only_the_half_that_no_line_has_is_asked():
    row = "You can shower after 48 hours, but make sure the water is not too hot."
    [passage] = passages_asked(row, lines=("You may shower ____ after surgery.",))
    assert passage.text == "Make sure the water is not too hot."
    assert passage.passages[0].text == "make sure the water is not too hot."


def test_page_with_exact_quotes_is_offered_as_a_whole_list():
    rows = ("In the first weeks:", "- Avoid soda.", "- Eat small meals.")
    [passage] = passages_asked(*rows, licence=Licence.ahrq)
    assert passage.text == passage.passages[0].text == "\n".join(rows)


def test_word_that_only_fits_the_uk_is_replaced():
    [passage] = passages_asked("Do not fly for 48 hours after keyhole surgery.")
    assert passage.text == "Do not fly for 48 hours after laparoscopic surgery."


def test_passage_keeps_the_word_of_its_page():
    [passage] = passages_asked("Do not fly for 48 hours after keyhole surgery.")
    assert passage.passages[0].text == "Do not fly for 48 hours after keyhole surgery."


# The drafts of the surgeries we have pages for


def version_of(surgery_id: str) -> GuideVersion:
    lines = [line.text for line in draft_from(surgery_id, kept_answer(surgery_id).lines).lines]
    return a_draft(pages_to_draft_from(packet_for(surgery_id)), *lines)


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_draft_has_at_most_eight_questions(surgery_id: str):
    assert 0 < len(asked_about(version_of(surgery_id), surgery_id)) <= MOST_QUESTIONS


@pytest.mark.parametrize(
    ("surgery_id", "words"),
    [
        (GALLBLADDER, "do not drink alcohol for 48 hours"),
        (GALLBLADDER, "do not fly for 48 hours"),
        (GALLBLADDER, "Do NOT smoke, vape, or chew tobacco for at least 4 weeks"),
        (GALLBLADDER, "Do NOT drink alcohol while you still take any pain medication"),
        (GALLBLADDER, "make sure the water is not too hot"),
        (KNEE, "do NOT have any dental work done"),
        (KNEE, "any kind of surgery or medical procedures for 3 or 4 months"),
        (KNEE, "Do NOT run or jog in the weeks after surgery"),
    ],
)
def test_draft_asks_about_what_it_once_left_out(surgery_id: str, words: str):
    questions = asked_about(version_of(surgery_id), surgery_id)
    shown = [
        passage.text
        for question in questions
        for left_out in question.left_out
        for passage in left_out.passages
    ]
    assert any(words in text for text in shown)


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_guide_without_lines_is_asked_about_every_limit(surgery_id: str):
    """Except those on the list of what isn't asked, and the ones for another surgery."""
    packet = packet_for(surgery_id)
    pages = pages_to_draft_from(packet)
    shown = [
        passage.text
        for question in asked_about(a_draft(pages), surgery_id)
        for left_out in question.left_out
        for passage in left_out.passages
    ]
    for page in map(cut, pages):
        skipped = page.pieces_of(page.source.for_others)
        skipped |= page.pieces_with(page.source.not_asked.texts)
        for piece in page.pieces:
            if limits_of(piece, page) and piece.index not in skipped:
                assert any(piece.text in text for text in shown), piece.text


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_every_part_that_is_not_asked_would_be_asked_otherwise(surgery_id: str):
    """So the lists in the packets hold nothing that has no effect."""
    for page in map(cut, load_packets()[surgery_id.replace("-", "_")].sources):
        for index in page.pieces_with(page.source.not_asked.texts):
            assert limits_of(page.pieces[index], page), page.pieces[index].text


# Deleting a line

# The only lines with a "not" or a time that nobody misses, and why.
NOT_MISSED = {
    "Don’t drive for 48 hours after surgery.": "the line on braking hard limits driving too",
    "Don’t drive until you can brake hard without any pain or discomfort.": "so does 48 hours",
    "Don’t play sports or do hard exercise for ____ after surgery.": "the page on knees has a line on"
    " high-impact and one on low-impact sports",
    "It may take several months or longer to fully recover.": "it tells what to expect",
    "When going up and down stairs:\n- Have someone help you.\n- Use the handrail on the side you did"
    " NOT have surgery on.\n- Go up or down one step at a time.": "its “not” is about which side",
    "Acetaminophen 500 mg caplets: “do not take more than 6 caplets in 24 hours, unless directed by"
    " a doctor”": "a drug label, and the patient has a medicine list",
}


def with_every_passage(surgery_id: str) -> GuideVersion:
    return a_draft(pages_to_draft_from(packet_for(surgery_id)), *_every_line(surgery_id))


@lru_cache
def _every_line(surgery_id: str) -> tuple[str, ...]:
    version = version_of(surgery_id)
    while asked := [each.text for ask in asked_about(version, surgery_id) for each in ask.left_out]:
        lines = [*(line.text for line in version.statements), *asked]
        version = a_draft(pages_to_draft_from(packet_for(surgery_id)), *lines)
    return tuple(line.text for line in version.statements)


def lines_nobody_misses(version: GuideVersion, surgery_id: str) -> list[str]:
    """Those with a limit that raise no problem at all when a reviewer deletes them."""
    lines, before = list(version.statements), what_is_raised(version, surgery_id)
    silent = []
    for line in filter(gives_a_limit, lines):
        version.statements = [other for other in lines if other is not line]
        if what_is_raised(version, surgery_id) <= before:
            silent.append(line.text)
    version.statements = lines
    return silent


def gives_a_limit(line: Statement) -> bool:
    """A warning sign has a check of its own."""
    is_a_warning = asks_for_help(line.text) and line.text != EMERGENCY_ROOM
    says_what_is_normal = re.search(r"\b(?:is|are) normal\b", line.text)
    has_one = limits_in(line.text) or blanks(line.text)
    return bool(has_one) and not (is_a_warning or says_what_is_normal)


def what_is_raised(version: GuideVersion, surgery_id: str) -> set[str]:
    problems = check_guide(version, packet_for(surgery_id), date(2026, 12, 1)).problems
    passages = {passage.text for problem in problems for passage in problem.left_out}
    return passages | {problem.key for problem in problems if not problem.left_out}


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_deleting_any_limit_of_a_draft_is_asked_about(surgery_id: str):
    silent = lines_nobody_misses(with_every_passage(surgery_id), surgery_id)
    assert set(silent) <= NOT_MISSED.keys()


@pytest.mark.parametrize(
    ("limit", "message"),
    [
        ("Don’t lift more than", "No line says how much patients may lift."),
        ("Don’t drive for", "No line says when patients may drive."),
        ("You may shower", "No line says when patients may shower."),
        ("Don’t take a bath", "No line says when patients may take a bath or swim."),
        ("You may go back to work", "No line says when patients may go back to work."),
        (
            ("Don’t play sports", "Walking is usually good"),  # the second is on low-impact sports
            "No line says when patients may play sports or do hard exercise.",
        ),
        ("Come back for", "No line says when to come back for a visit."),
    ],
)
@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_draft_without_a_limit_of_the_surgeon_says_so(
    surgery_id: str, limit: str | tuple[str, ...], message: str
):
    version = with_every_passage(surgery_id)
    version.statements = [line for line in version.statements if not line.text.startswith(limit)]
    problems = check_guide(version, packet_for(surgery_id), date(2026, 12, 1)).problems
    assert message in [problem.message for problem in problems]


@pytest.mark.parametrize(
    ("line", "says_when"),
    [
        ("Shower with warm water, not hot.", False),
        ("Never shower in hot water.", False),
        ("You may shower with warm water.", True),
        ("Shower with warm water after 2 days.", True),
        ("Shower with warm water after two days.", True),
        ("Shower with warm water once your bandage is off.", True),
        ("Showers with warm water are fine.", True),
        ("Shower every day with warm water.", True),
        ("Feel free to shower with warm water.", True),
        ("Go ahead and shower with warm water.", True),
        ("You will be able to shower with warm water.", True),
        ("Shower with warm water, as usual.", True),
    ],
)
def test_how_warm_the_water_is_does_not_say_when_a_shower_is_fine(line: str, says_when: bool):
    assert sets_the_limit(Subject.getting_wet, line) is says_when


OFF_LIMITS = (
    "Any high-impact sports or activities where you could fall or get hit are off limits for good "
    "(permanently)."
)
ASK_ABOUT_LOW_IMPACT = (
    "Find out when you can do other low-impact activities (like swimming, biking, or golfing) in "
    "the months after surgery."
)


def is_silent_on_sports(*lines: str) -> bool:
    version = a_draft(pages_to_draft_from(packet_for(KNEE)), *lines)
    problems = check_guide(version, packet_for(KNEE), date(2026, 12, 1)).problems
    return "missing:activity:strenuous" in [problem.key for problem in problems]


def test_a_line_on_high_impact_and_one_on_low_impact_sports_are_on_all_sports():
    assert not is_silent_on_sports(OFF_LIMITS, ASK_ABOUT_LOW_IMPACT)


@pytest.mark.parametrize("line", [OFF_LIMITS, ASK_ABOUT_LOW_IMPACT])
def test_a_line_on_half_of_the_sports_leaves_the_rest_open(line: str):
    assert is_silent_on_sports(line)


@pytest.mark.parametrize(
    "line",
    [
        "You can try low-impact activities, such as walking.",
        "Do low-impact exercise, such as walking, until you feel tired.",
        "Do low-impact exercise, such as walking, unless it hurts.",
        "Do low-impact exercise, such as walking, when you can.",
    ],
)
def test_low_impact_sports_need_a_when(line: str):
    assert is_silent_on_sports("Avoid high-impact sports.", line)


@pytest.mark.parametrize(
    "line",
    [
        "You can do low-impact sports after 6 weeks.",
        "Don’t do low-impact sports until you can walk without a limp.",
        "Do only low-impact exercise until your surgeon says other sports are OK.",
        "We’ll tell you when you may do low-impact sports.",
    ],
)
def test_time_or_go_ahead_for_low_impact_sports_is_a_when(line: str):
    assert not is_silent_on_sports("Avoid high-impact sports.", line)


# Answering


@pytest.fixture
def draft(client: TestClient, fake_model: FakeModel) -> ReviewScreen:
    return drafted(client)


def open_passages(screen: ReviewScreen) -> dict[str, dict[str, Any]]:
    return {
        passage["text"]: passage
        for problem in screen.shown["problems"]
        for passage in problem["leftOut"]
    }


def add(screen: ReviewScreen, text: str) -> None:
    screen.settle("POST", "/left-out/add", {"key": open_passages(screen)[text]["key"]})


def keep_out(screen: ReviewScreen, text: str) -> None:
    screen.settle("POST", "/left-out/confirm", {"key": open_passages(screen)[text]["key"]})


def test_added_passage_is_a_line_from_its_source(draft: ReviewScreen):
    add(draft, NO_FLYING)
    line = stored_line(draft, NO_FLYING)
    assert (line.origin, line.quote) == (Origin.source, NO_FLYING_ON_THE_PAGE)


def test_added_passage_is_no_longer_asked_about(draft: ReviewScreen):
    add(draft, NO_FLYING)
    assert NO_FLYING not in open_passages(draft)


def test_line_that_was_added_can_be_taken_out_again(draft: ReviewScreen):
    add(draft, NO_FLYING)
    draft.delete(NO_FLYING)
    assert NO_FLYING in open_passages(draft)


def test_half_of_a_sentence_raises_no_other_problem(draft: ReviewScreen):
    add(draft, WATER)
    added = draft.line(WATER)["id"]
    assert not any(added in problem["lineIds"] for problem in draft.shown["problems"])


def test_added_line_that_names_the_emergency_room_goes_under_911(draft: ReviewScreen):
    add(draft, EMERGENCY_ROOM)
    assert draft.line(EMERGENCY_ROOM)["actionLevel"] == "call_911"


def test_added_line_that_may_send_for_help_goes_under_call_us(session: Session):
    row = "Do not go to bed with a soaked bandage without calling us."
    version = a_draft([page_source([row])])
    [question] = asked_about(version)
    line = add_left_out(session, version, question.left_out[0])
    assert (line.text, line.action_level) == (row, ActionLevel.call_clinic)


def test_passage_that_is_left_out_is_no_longer_asked_about(draft: ReviewScreen):
    keep_out(draft, NO_FLYING)
    assert NO_FLYING not in open_passages(draft)


def test_passage_that_is_left_out_is_in_the_list_of_answers(draft: ReviewScreen):
    keep_out(draft, NO_FLYING)
    [decision] = draft.shown["decisions"]
    assert (decision["choice"], decision["about"]) == ("left_out", NO_FLYING)


def test_leaving_out_can_be_undone(draft: ReviewScreen):
    keep_out(draft, NO_FLYING)
    [decision] = draft.shown["decisions"]
    draft.settle("DELETE", f"/decisions/{decision['id']}")
    assert NO_FLYING in open_passages(draft)


def test_question_cannot_be_kept_as_a_whole(draft: ReviewScreen):
    question = draft.problem(Kind.left_out_limit)
    assert question["keepAs"] is None
    assert draft.send("POST", "/problems/keep", {"key": question["key"]}).status_code == 409


@pytest.mark.parametrize("answer", ["add", "confirm"])
def test_passage_that_is_not_asked_about_cannot_be_answered(draft: ReviewScreen, answer: str):
    keep_out(draft, NO_FLYING)
    refused = draft.send("POST", f"/left-out/{answer}", {"key": "left_out:other"})
    assert refused.status_code == 404


def test_guide_is_not_approved_before_every_passage_has_an_answer(draft: ReviewScreen):
    settle_all(draft)
    last = next(each for each in draft.shown["decisions"] if each["about"] == NO_FLYING)
    draft.settle("DELETE", f"/decisions/{last['id']}")
    confirm_all(draft)
    assert draft.approve().status_code == 409
    keep_out(draft, NO_FLYING)
    assert draft.approve().status_code == 200


def test_new_version_does_not_ask_again(draft: ReviewScreen):
    settle_all(draft)
    confirm_all(draft)
    draft.settle("POST", "/approval", {})
    draft.settle("POST", "/draft")
    assert open_passages(draft) == {}


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_adding_every_passage_answers_every_question(
    client: TestClient, fake_model: FakeModel, surgery_id: str
):
    screen = drafted(client, surgery_id)
    while asked := open_passages(screen):
        add(screen, next(iter(asked)))
    assert Kind.left_out_limit not in screen.kinds()


def test_leaving_out_every_passage_answers_the_question(draft: ReviewScreen):
    question = draft.problem(Kind.left_out_limit)
    leave_out(draft, question)
    assert question["key"] not in [problem["key"] for problem in draft.shown["problems"]]
