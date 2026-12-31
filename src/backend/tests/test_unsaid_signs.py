"""A warning sign on a drafted guide's pages that no line says, also if a line quotes it."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.orm import Session

from core.checks import Kind, Problem
from core.checks.rules import check_guide
from core.drafting.assembly import NumberedPages, Proposal, assemble
from core.drafting.drafter import pages_to_draft_from
from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import latest_version
from db.models import ActionLevel, Guide, GuideVersion, Origin, Statement, Topic
from ingestion.example_guides import shipped_examples
from ingestion.example_updater import update_examples
from ingestion.source_importer import PacketSource, packet_for, to_row
from tests.drafts import SURGERIES, kept_answer
from tests.test_draft_faults import draft_from
from tests.test_draft_pieces import page_source

GALLBLADDER = "keyhole-gallbladder-removal"
KNEE = "knee-replacement"
STILL_HAVE_TO_URINATE = "After surgery, sometimes people feel like they still have to urinate"
HERNIA = "inguinal-hernia-repair"
HELP = (ActionLevel.call_clinic, ActionLevel.call_911)
CALL_IF = "Call us right away if:"
WOUND = "- your wound has pus coming out of it or is painful, swollen, warm or red"
PAIN = "- pain that is severe or doesn’t get better when you take pain medicines"
WOUND_WITHOUT_PUS = "Call us right away if your wound is painful, swollen, warm or red."
SEVERE_PAIN = "Call us right away if your pain is severe."


def a_guide(page: PacketSource, *lines: tuple[str, str | None]) -> GuideVersion:
    """Drafted lines, each with the rows it quotes. One without them is the clinic's own."""
    source = to_row(page)
    statements = [
        Statement(
            text=text,
            position=position,
            topic=Topic.other,
            action_level=ActionLevel.call_clinic,
            origin=Origin.source if quote else Origin.clinic,
            source=source if quote else None,
            quote=quote,
        )
        for position, (text, quote) in enumerate(lines)
    ]
    return _drafted([source], statements)


def _drafted(sources: list, statements: list[Statement]) -> GuideVersion:
    return GuideVersion(
        guide=Guide(operation_name="Toe surgery"),
        sources=sources,
        statements=statements,
        drafting={"page_count": len(sources), "dropped": {}, "line_keys": []},
    )


def left_out(version: GuideVersion, surgery_id: str | None = None) -> list[Problem]:
    packet = packet_for(surgery_id) if surgery_id else None
    problems = check_guide(version, packet, date(2026, 12, 1)).problems
    return [each for each in problems if each.kind in (Kind.left_out_sign, Kind.left_out_part)]


def about_the_page(version: GuideVersion) -> list[Problem]:
    """Without what is asked about the app's own warning lines."""
    return [each for each in left_out(version) if ":app:" not in each.key]


# A line that says only a part


@pytest.mark.parametrize(
    ("row", "line", "words"),
    [
        (WOUND, WOUND_WITHOUT_PUS, "your wound has pus coming out of it"),
        (PAIN, SEVERE_PAIN, "doesn’t get better when you take pain medicines"),
    ],
)
def test_line_that_leaves_out_a_symptom_names_the_missing_words(row: str, line: str, words: str):
    page = page_source([CALL_IF, row])
    [problem] = about_the_page(a_guide(page, (line, f"{CALL_IF}\n{row}")))
    assert problem.message == f"This line leaves out part of its passage: “{words}”."


def test_problem_is_on_the_line_that_quotes_the_passage():
    page = page_source([CALL_IF, PAIN])
    [problem] = about_the_page(a_guide(page, (SEVERE_PAIN, f"{CALL_IF}\n{PAIN}")))
    assert [line.text for line in problem.lines] == [SEVERE_PAIN]


def test_symptom_that_another_line_says_is_not_missing():
    page = page_source([CALL_IF, PAIN])
    other = "Call us right away if pain medicine doesn’t help your pain and it won’t go away."
    assert about_the_page(a_guide(page, (SEVERE_PAIN, f"{CALL_IF}\n{PAIN}"), (other, None))) == []


def test_line_that_quotes_two_signs_and_says_one_leaves_out_the_other():
    rows = [CALL_IF, "- your belly is bloated", "- you’re coughing up blood"]
    line = "Call us right away if your belly is bloated."
    [problem] = about_the_page(a_guide(page_source(rows), (line, "\n".join(rows))))
    assert problem.source_words == ("you’re coughing up blood",)


def test_sign_that_no_line_quotes_is_in_no_line():
    page = page_source([CALL_IF, "- you have pain in your chest or upper back"])
    [problem] = about_the_page(a_guide(page, ("Call us if you have chest pain.", None)))
    assert problem.message == "A warning sign from “A page” is in no line: “upper back”."


def test_another_part_that_goes_missing_later_is_a_new_problem():
    page = page_source([CALL_IF, "- you have pain in your chest or upper back"])
    [back] = about_the_page(a_guide(page, ("Call us if you have chest pain.", None)))
    [both] = about_the_page(a_guide(page, ("Call us if you have questions.", None)))
    assert back.key != both.key


def test_signs_of_a_list_whose_call_is_in_another_sentence_are_warning_signs():
    rows = [
        "If you have symptoms of a stuck hernia, seek medical help right away.",
        "Symptoms of a stuck hernia may include",
        "- a hernia bulge that is suddenly larger than before",
    ]
    [problem] = about_the_page(a_guide(page_source(rows), ("Call us if you vomit.", None)))
    assert problem.passages[0].text.endswith("- a hernia bulge that is suddenly larger than before")


def test_line_with_all_the_missing_words_settles_the_problem():
    version = with_every_line(KNEE)
    assert "nosebleed" in left_out(version, KNEE)[0].message
    line = version.statements[0]
    line.text = "Call us if a cut or nosebleed doesn’t stop bleeding, or if a bruise gets bigger."
    assert not any("nosebleed" in each.message for each in left_out(version, KNEE))


# "Not used in the draft"


def unused_after(surgery_id: str, pieces: tuple[int, ...], wording: str) -> tuple[str, ...]:
    numbered = NumberedPages(pages_to_draft_from(packet_for(surgery_id)))
    line = Proposal(pieces, Topic.other, ActionLevel.call_clinic, wording)
    page, _ = numbered.place_of(pieces[0])
    draft = assemble(numbered, [line])
    assert wording in [each.text for each in draft.lines]
    return next(each.texts for each in draft.unused if each.source is page.source)


def number_of(surgery_id: str, text: str) -> int:
    numbered = NumberedPages(pages_to_draft_from(packet_for(surgery_id)))
    return next(
        numbered.number_of(page, piece.index)
        for page in numbered.pages
        for piece in page.pieces
        if piece.text == text
    )


BLOATED, BLOOD = "your tummy is bloated", "you're coughing up blood"


def test_passage_that_a_line_quotes_without_saying_it_is_not_used():
    pieces = (number_of(GALLBLADDER, BLOATED), number_of(GALLBLADDER, BLOOD))
    unused = unused_after(GALLBLADDER, pieces, "Call us right away if your belly is bloated.")
    assert BLOOD in unused and BLOATED not in unused


# The app's own warning lines


def with_every_line(surgery_id: str) -> GuideVersion:
    """The kept draft, with each line's urgency and passage."""
    sources = {page.url: to_row(page) for page in pages_to_draft_from(packet_for(surgery_id))}
    statements = [
        Statement(
            position=position,
            text=line.text,
            topic=line.topic,
            action_level=line.action_level,
            origin=line.origin,
            source=sources[line.source.url] if line.source else None,
            quote=line.quote,
        )
        for position, line in enumerate(draft_from(surgery_id, kept_answer(surgery_id).lines).lines)
    ]
    return _drafted(list(sources.values()), statements)


def without(version: GuideVersion, start: str) -> GuideVersion:
    kept = [line for line in version.statements if not line.text.startswith(start)]
    assert len(kept) == len(version.statements) - 1
    version.statements = kept
    return version


def test_deleted_line_of_the_app_is_asked_about_if_no_other_says_its_sign():
    version = without(with_every_line(HERNIA), "Call us right away if your pain gets worse")
    assert (
        "No line says to call the clinic for this: “your pain gets worse instead of better”."
        in [problem.message for problem in left_out(version, HERNIA)]
    )


# Deleting a line

BY_FEVER = "“a fever of 101.5 °F or higher” and “feel hot, cold or shivery” say it"
# The only lines for help that nobody misses, by their first row, and what says the same.
SAID_BY_OTHERS = {
    "Call 911 if you have chest pain.": "the list under “Call 911 or go to the Emergency Room”",
    "Call 911 if you have trouble breathing.": "the same list",
    "Call 911 or go to the Emergency Room:": "the lines on chest pain and trouble breathing."
    " “Any other severe problems” names no sign",
    "Call us right away if your pain gets worse instead of better.": "“If your pain is WORSE”",
    "Call us right away if you keep throwing up.": "“throwing up”, or “continuous vomiting”",
    "Call us right away if you feel sick to your stomach or are throwing up.": "the line on a"
    " stuck hernia, with nausea and vomiting",
    "Call us right away if you have severe or continuous vomiting.": "“keep throwing up”",
    "Call us right away if you have bleeding that soaks your bandage or doesn’t stop.": "any"
    " bleeding from the wound, or a bandage soaked with blood",
    "Call us right away if you have a fever.": BY_FEVER,
    "Call us right away if you feel hot, cold or shivery.": "“a fever” and “chills”",
    "Call us right away if you have chills.": "“cold or shivery”",
    "Call us right away if your wound has pus, or gets more red, swollen or warm.": "the line on"
    " a wound that has pus or is painful, swollen, warm or red",
    "Call us right away if your wound is oozing.": "“fluid or pus … is coming from your wound”",
    "Let us know if there’s any fluid or pus coming from the area.": "the same words",
    "Call us right away if you have new or worse pain or swelling in your leg.": "pain that gets"
    " worse, and the lines on throbbing pain and on swelling in the leg",
    "Call us right away if you have swelling, tenderness, throbbing or cramping pain in your"
    " leg.": "“new or worse pain or swelling in your leg”",
    "Call us right away if you have throbbing or cramping pain in your leg.": "the same line",
    "If you take ibuprofen, stop and get medical help right away if you have an allergic reaction,"
    " such as hives, swelling in your face, wheezing, a rash or blisters.": "nobody says it. It is"
    " from a drug label, and the patient has a medicine list",
    "If you take ibuprofen, stop and call us right away if you feel faint, vomit blood, have"
    " bloody or black stools, or have stomach pain that doesn’t get better.": "as above",
}


def warnings_nobody_misses(version: GuideVersion, surgery_id: str) -> set[str]:
    lines, before = list(version.statements), what_is_raised(version, surgery_id)
    silent = set()
    for line in [line for line in lines if line.action_level in HELP]:
        version.statements = [other for other in lines if other is not line]
        if what_is_raised(version, surgery_id) <= before:
            silent.add(line.text.split("\n")[0])
    version.statements = lines
    return silent


def what_is_raised(version: GuideVersion, surgery_id: str) -> set[str]:
    problems = check_guide(version, packet_for(surgery_id), date(2026, 12, 1)).problems
    return {problem.key for problem in problems} | {
        passage.text for problem in problems for passage in problem.left_out
    }


@pytest.mark.parametrize("surgery_id", SURGERIES)
def test_deleting_any_warning_of_a_draft_is_asked_about(surgery_id: str):
    silent = warnings_nobody_misses(with_every_line(surgery_id), surgery_id)
    assert silent <= SAID_BY_OTHERS.keys()


@pytest.mark.parametrize("surgery_id", EXAMPLE_ADDRESSES)
def test_deleting_any_warning_of_an_example_is_asked_about(session: Session, surgery_id: str):
    update_examples(session, shipped_examples())
    session.commit()
    with session.no_autoflush:
        example = latest_version(session, EXAMPLE_ADDRESSES[surgery_id])
        silent = warnings_nobody_misses(example, surgery_id)
    assert silent <= SAID_BY_OTHERS.keys()


@pytest.mark.parametrize(
    ("surgery_id", "start"),
    [
        (HERNIA, "Call us right away if a hernia bulge is suddenly larger"),
        (GALLBLADDER, STILL_HAVE_TO_URINATE),
        (KNEE, STILL_HAVE_TO_URINATE),
    ],
)
def test_warning_that_once_went_unasked_is_asked_about(surgery_id: str, start: str):
    before = left_out(with_every_line(surgery_id), surgery_id)
    after = left_out(without(with_every_line(surgery_id), start), surgery_id)
    assert {each.key for each in after} - {each.key for each in before}
