"""The guides and the counting behind `python -m tests.evals`. No model is asked here."""

from __future__ import annotations

import re

import pytest

from core.ai_check.exact_words import find_words
from core.ai_check.record import AiCheck, Finding, Outcome, QuotedLine
from core.ai_check.reply import FindingKind
from core.ai_check.shown import seen_key
from core.llm_client import ModelReply
from db.models import Statement
from tests.evals.cases import SET_NAMES, Case, Sort, read_cases
from tests.evals.prices import dollars_for, in_all
from tests.evals.report import Checked, report_on
from tests.evals.score import Score, score

NOTHING_FOUND = AiCheck(Outcome.done)


@pytest.mark.parametrize("set_name", SET_NAMES)
def test_every_mistake_is_in_the_words_of_its_line(set_name: str):
    elsewhere = [
        (case.id, fault.id)
        for case in read_cases(set_name)
        for fault in case.faults
        if not find_words(fault.words, fault.lines[0].text)
    ]
    assert elsewhere == []


def test_blind_set_has_ten_mistakes_in_each_of_six_guides():
    assert [len(case.faults) for case in read_cases("blind")] == [10] * 6


@pytest.fixture
def case() -> Case:
    """A made-up guide with mistakes that no rule sees."""
    return next(case for case in read_cases("blind") if case.id == "septoplasty")


def fault_of(case: Case, sort: Sort):
    unseen = score(case, NOTHING_FOUND).missed
    return next(fault for fault in unseen if fault.sort is sort)


def found(kind: FindingKind, *lines: Statement) -> AiCheck:
    quoted = tuple(QuotedLine(seen_key(line), line.text) for line in lines)
    return AiCheck(Outcome.done, findings=(Finding(kind, quoted),))


def test_mistake_that_nobody_finds_is_missed(case: Case):
    result = score(case, NOTHING_FOUND)
    assert len(result.missed) == len(case.faults) - len(result.by_rules)


def test_vague_line_is_caught_by_a_finding_on_it(case: Case):
    fault = fault_of(case, Sort.vague)
    assert fault in score(case, found(FindingKind.vague, *fault.lines)).by_ai


def test_contradiction_is_caught_by_a_finding_on_both_lines(case: Case):
    fault = fault_of(case, Sort.contradiction)
    assert fault in score(case, found(FindingKind.contradiction, *fault.lines)).by_ai


def test_contradiction_is_not_caught_by_a_finding_on_one_line(case: Case):
    fault = fault_of(case, Sort.contradiction)
    assert fault in score(case, found(FindingKind.vague, fault.lines[0])).missed


@pytest.fixture
def score_with_a_question() -> Score:
    """Of a long sheet that lost the empty lines between its sections.

    A rule asks whether six lines with other mistakes are reasons to call.
    """
    case = next(case for case in read_cases("real_guides") if case.id == "sheet/long")
    [source] = case.version.sources
    source.text = re.sub(r"\n+", "\n", source.text)
    return score(case, NOTHING_FOUND)


QUESTION = "Do they belong to that rule?"


def test_question_about_a_call_catches_no_other_mistake(score_with_a_question: Score):
    a_line_it_asks_about = "Have your blood checked 3 days after you go home"
    assert a_line_it_asks_about in [fault.words for fault in score_with_a_question.missed]


def test_question_about_a_call_is_a_false_alarm(score_with_a_question: Score):
    alarms = [problem.message for problem in score_with_a_question.false_alarms_by_rules]
    assert len([message for message in alarms if QUESTION in message]) == 2


def score_with_a_false_alarm(case: Case) -> Score:
    faulty = [line for fault in case.faults for line in fault.lines]
    good_line = next(line for line in case.version.statements if line not in faulty)
    return score(case, found(FindingKind.vague, good_line))


def test_finding_on_a_good_line_is_a_false_alarm(case: Case):
    assert len(score_with_a_false_alarm(case).false_alarms_by_ai) == 1


def test_report_counts_and_lists_what_was_missed(case: Case):
    result = score_with_a_false_alarm(case)
    report = report_on([Checked(case, result, seconds=2, dollars=0.01)])
    assert all(fault.why in report for fault in result.missed)
    assert f"septoplasty, AI: {result.false_alarms_by_ai[0].message}" in report


def test_dated_version_costs_what_its_model_does():
    dated = "gpt-6-luna-2026-11-05"
    reply = ModelReply("{}", dated, tokens_in=1_000_000, tokens_out=0)
    assert dollars_for(dated, [reply]) == dollars_for("gpt-6-luna", [reply])


def test_unknown_price_leaves_the_sum_open():
    assert in_all([0.01, dollars_for("a-model-without-a-price", [])]) == "?"
