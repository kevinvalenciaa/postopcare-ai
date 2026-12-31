"""Which findings are shown, when a rule says a part of them and the model says it twice."""

from __future__ import annotations

from typing import Any

import pytest

from core.ai_check.checker import joined
from core.ai_check.problems import problems_found_by_ai
from core.ai_check.record import AiCheck, Finding, Outcome, QuotedLine
from core.ai_check.reply import FindingKind
from core.ai_check.shown import seen_key
from core.checks.rules import check_guide
from tests.planted_faults import TODAY, build_guide
from tests.test_check_rules import GALLBLADDER, SHOWER_AFTER_48_HOURS, quoting

WRONG_HOURS = quoting(SHOWER_AFTER_48_HOURS, "You can shower 24 hours after surgery.")
HOURS = ("24 hours after surgery", "48 hours after surgery")
HOURS_AND_EXCEPTION = (
    "You can shower 24 hours after surgery",
    "48 hours after surgery, unless they’ve advised you not to",
)


def shown(line: dict[str, Any], *quotes: tuple[str, str]) -> list[str]:
    """The words of the basis in each problem by the AI, for one answer with each of the quotes."""
    guide = {"packet": GALLBLADDER, "daytime_phone": "1", "after_hours_phone": "1"}
    version, packet = build_guide(guide | {"lines": [line]})
    [statement] = version.statements
    findings = [
        Finding(FindingKind.other_meaning, (QuotedLine(seen_key(statement), words),), basis_words)
        for words, basis_words in quotes
    ]
    answers = [AiCheck(Outcome.done, findings=(finding,)) for finding in findings]
    version.ai_check = joined(answers).to_store()
    by_rules = check_guide(version, packet, TODAY).problems
    return [each.ai_finding.basis_words for each in problems_found_by_ai(version, by_rules)]


def test_finding_that_a_rule_says_is_not_shown():
    assert shown(WRONG_HOURS, HOURS) == []


@pytest.mark.parametrize(
    "quotes",
    [(HOURS, HOURS_AND_EXCEPTION), (HOURS_AND_EXCEPTION, HOURS)],
    ids=["found first", "found last"],
)
def test_finding_that_a_rule_says_does_not_hide_a_wider_one(quotes: tuple[tuple[str, str], ...]):
    assert shown(WRONG_HOURS, *quotes) == [HOURS_AND_EXCEPTION[1]]
