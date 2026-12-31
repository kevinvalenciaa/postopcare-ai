"""A finding is left out only if a rule says the same about the same words."""

from typing import Optional

import pytest

from core.ai_check.record import Finding, QuotedLine
from core.ai_check.reply import FindingKind
from core.ai_check.said_by_rules import is_said_by
from core.ai_check.shown import Heading, seen_key
from core.checks.findings import Kind, Need, Problem
from db.models import Statement
from tests.test_check_rules import (
    GALLBLADDER,
    KNEE,
    NO_BATH_FOR_2_WEEKS,
    SHOWER_AFTER_48_HOURS,
    line,
    problems,
    quoting,
)


WALK_WITHOUT_AID = "walk-without-aid"  # after about 6 weeks


def is_left_out(
    kind: FindingKind,
    *quotes: str,
    of: list[dict],
    basis_words: Optional[str] = None,
    belongs_under: Optional[Heading] = None,
    packet: str = GALLBLADDER,
) -> bool:
    """Whether a rule already says it, for a finding with one quote from each of the lines."""
    found = problems(*of, packet=packet)
    assert found, "no rule says anything about the lines"
    flagged = {statement.text: statement for problem in found for statement in problem.lines}
    lines = [flagged[each["text"]] for each in of]
    finding = Finding(
        kind=kind,
        lines=tuple(QuotedLine(seen_key(own), words) for own, words in zip(lines, quotes)),
        basis_words=basis_words,
        belongs_under=belongs_under,
    )
    return any(is_said_by(rule, finding, lines) for rule in found)


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("No heavy lifting.", "heavy lifting"),
        ("Don’t soak in a tub.", "soak in a tub"),
        ("Keep the cuts dry for a few days.", "dry for a few days"),
        ("Come back in 2 weeks.", "in 2 weeks"),
        ("Rest for ____ days.", "____ days"),
    ],
)
def test_same_unclear_words_are_left_out(text: str, words: str):
    assert is_left_out(FindingKind.vague, words, of=[line(text)])


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("No heavy lifting until you feel ready.", "until you feel ready"),
        ("No heavy lifting until you feel ready.", "heavy lifting until you feel ready"),
        ("No heavy lifting or wild games for 2 weeks.", "heavy lifting or wild games"),
        ("Come back in 2 weeks. Don’t overdo it.", "Don’t overdo it"),
    ],
)
def test_other_unclear_words_on_the_line_are_kept(text: str, words: str):
    assert not is_left_out(FindingKind.vague, words, of=[line(text)])


def test_same_changed_number_is_left_out():
    changed = quoting(SHOWER_AFTER_48_HOURS, "You can shower 24 hours after surgery.")
    assert is_left_out(
        FindingKind.other_meaning, "24 hours after surgery", of=[changed], basis_words="48 hours"
    )


def test_other_difference_beside_a_changed_number_is_kept():
    changed = quoting(SHOWER_AFTER_48_HOURS, "You can shower 24 hours after surgery.")
    assert not is_left_out(
        FindingKind.other_meaning, "You can shower", of=[changed], basis_words="48 hours"
    )


def test_lost_number_is_left_out():
    lost = quoting(SHOWER_AFTER_48_HOURS, "You can shower after surgery.")
    assert is_left_out(
        FindingKind.left_out,
        "shower after surgery",
        of=[lost],
        basis_words="48 hours after surgery",
    )


@pytest.mark.parametrize(
    ("text", "words", "basis_words"),
    [
        (
            "Try walking with an aid after about 4 weeks.",
            "walking with an aid after about 4 weeks",
            "walking without an aid after about 6 weeks",
        ),
        ("Try walking with an aid.", "walking with an aid", "without an aid after about 6 weeks"),
        (
            "Try walking with an aid for 20 pounds.",
            "walking with an aid for 20 pounds",
            "walking without an aid",
        ),
    ],
    ids=["other number", "lost number", "number that the source doesn't have"],
)
def test_other_meaning_around_a_wrong_number_is_kept(text: str, words: str, basis_words: str):
    turned_around = quoting(WALK_WITHOUT_AID, text)
    assert not is_left_out(
        FindingKind.other_meaning, words, of=[turned_around], basis_words=basis_words, packet=KNEE
    )


def test_wrong_number_in_the_same_words_is_left_out():
    wrong = quoting(WALK_WITHOUT_AID, "Try walking without an aid after about 4 weeks.")
    assert is_left_out(
        FindingKind.other_meaning,
        "without an aid after about 4 weeks",
        of=[wrong],
        basis_words="walking without an aid after about 6 weeks",
        packet=KNEE,
    )


def test_same_dropped_dont_is_left_out():
    dropped = quoting(NO_BATH_FOR_2_WEEKS, "Take a bath in the first 2 weeks after surgery.")
    [rule] = problems(dropped, packet=GALLBLADDER)
    assert is_left_out(
        FindingKind.left_out,
        "Take a bath",
        of=[dropped],
        basis_words=f"Do not {rule.source_words[0]}",
    )


def test_other_part_beside_a_dropped_dont_is_kept():
    dropped = quoting(NO_BATH_FOR_2_WEEKS, "Take a bath in the first 2 weeks after surgery.")
    assert not is_left_out(
        FindingKind.left_out, "Take a bath", of=[dropped], basis_words="2 weeks after your surgery"
    )


def test_same_contradiction_is_left_out():
    assert is_left_out(
        FindingKind.contradiction,
        "dry for 7 days",
        "shower after 48 hours",
        of=[line("Keep the cuts dry for 7 days."), line("You may shower after 48 hours.")],
    )


def test_other_contradiction_around_the_times_is_kept():
    """The rule only says that the times differ, not whether the patient may stand."""
    sitting = "Shower sitting down after 7 days"
    standing = "Shower standing up after 48 hours"
    lines = [line(f"{sitting}."), line(f"{standing}.")]
    assert not is_left_out(FindingKind.contradiction, sitting, standing, of=lines)


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Do not drive for 2 weeks", "You may drive after 6 weeks"),
        ("Do not lift anything for 2 weeks", "No lifting for 6 weeks"),
    ],
    ids=["a ban and a permission", "more words on one side"],
)
def test_contradiction_in_the_times_alone_is_left_out(one: str, other: str):
    lines = [line(f"{one}."), line(f"{other}.")]
    assert is_left_out(FindingKind.contradiction, one, other, of=lines)


def test_other_contradiction_between_the_lines_is_kept():
    assert not is_left_out(
        FindingKind.contradiction,
        "Rest in bed",
        "Go for a walk",
        of=[
            line("Rest in bed. Keep the cuts dry for 7 days."),
            line("Go for a walk. You may shower after 48 hours."),
        ],
    )


def test_same_sign_with_the_wrong_action_is_left_out():
    assert is_left_out(
        FindingKind.wrong_heading,
        "chest pain or trouble breathing",
        of=[line("Call us for chest pain or trouble breathing.", action_level="call_clinic")],
        belongs_under=Heading.call_911,
    )


def test_other_sign_on_the_line_is_kept():
    assert not is_left_out(
        FindingKind.wrong_heading,
        "a cold, blue foot",
        of=[line("Call us for chest pain or a cold, blue foot.", action_level="call_clinic")],
        belongs_under=Heading.call_911,
    )


def test_line_that_a_rule_cannot_read_hides_nothing():
    """The rule on tables says that a line is unclear, not which of its words are."""
    table = line("Activity\tOK\tNOT OK\nWalk\t✓\nDrive\t\t✓")
    assert not is_left_out(FindingKind.vague, "Walk", of=[table])


PASSAGE_HALF = "doesn’t get better when you take pain medicines"


@pytest.mark.parametrize(
    ("basis_words", "is_said"),
    [(PASSAGE_HALF, True), (f"{PASSAGE_HALF}, or you have a fever", False)],
)
def test_missing_part_is_left_out_only_if_the_rule_names_all_of_it(basis_words: str, is_said: bool):
    severe = Statement(text="Call us right away if your pain is severe.")
    rule = Problem(
        key="left_out_part",
        kind=Kind.left_out_part,
        message="",
        needs=(Need.line,),
        lines=(severe,),
        source_words=(PASSAGE_HALF,),
    )
    finding = Finding(
        kind=FindingKind.left_out,
        lines=(QuotedLine("key", "your pain is severe"),),
        basis_words=basis_words,
        belongs_under=None,
    )
    assert is_said_by(rule, finding, [severe]) is is_said
