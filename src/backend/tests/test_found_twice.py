"""The same mistake is reported once, however often the model names it."""

import pytest

from core.ai_check.found_twice import without_repeats
from core.ai_check.record import Finding, QuotedLine
from core.ai_check.reply import FindingKind
from core.ai_check.shown import Heading

LEFT_OUT = Finding(FindingKind.left_out, (QuotedLine("a", "rub it"),), "Do not rub it")


def compared(kind: FindingKind, words: str, basis_words: str, key: str = "a") -> Finding:
    return Finding(kind, (QuotedLine(key, words),), basis_words)


@pytest.mark.parametrize(
    "repeat",
    [
        compared(FindingKind.left_out, "rub it", "Do not rub it"),
        compared(FindingKind.left_out, "You can rub it dry", "not rub it"),
        compared(FindingKind.other_meaning, "rub it", "Do not rub it"),
    ],
    ids=["the same", "longer quote", "other kind of difference"],
)
def test_repeat_is_left_out(repeat: Finding):
    assert without_repeats([LEFT_OUT, repeat]) == [LEFT_OUT]


@pytest.mark.parametrize(
    "another",
    [
        compared(FindingKind.left_out, "rub it", "Do not rub it", key="b"),
        compared(FindingKind.left_out, "each day", "Do not rub it"),
        compared(FindingKind.left_out, "rub it", "for 2 weeks"),
        Finding(FindingKind.vague, (QuotedLine("a", "rub it"),)),
    ],
    ids=["other line", "other words", "other part of the basis", "other kind"],
)
def test_another_finding_is_kept(another: Finding):
    assert without_repeats([LEFT_OUT, another]) == [LEFT_OUT, another]


def test_another_heading_for_the_same_words_is_kept():
    quoted = (QuotedLine("a", "a fever"),)
    call_911, call_us = (
        Finding(FindingKind.wrong_heading, quoted, "fever", heading)
        for heading in (Heading.call_911, Heading.call_us)
    )
    assert without_repeats([call_911, call_us]) == [call_911, call_us]


def test_contradiction_is_the_same_from_either_line():
    one, other = QuotedLine("a", "stay in bed"), QuotedLine("b", "go for a walk")
    pair = Finding(FindingKind.contradiction, (one, other))
    assert without_repeats([pair, Finding(FindingKind.contradiction, (other, one))]) == [pair]
