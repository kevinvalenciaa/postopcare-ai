"""Ask the model to compare a guide's lines with what they are based on, and with each other."""

from __future__ import annotations

import hashlib
import json
import logging
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Iterable, Iterator, Optional, Sequence

import openai
from pydantic import ValidationError

from core.ai_check.exact_words import find_words
from core.ai_check.found_twice import without_repeats
from core.ai_check.record import AiCheck, Finding, Outcome, QuotedLine
from core.ai_check.reply import CheckedLine, CheckReply, FindingKind, ReportedMistake
from core.ai_check.shown import CARE_HEADINGS, ShownGuide, ShownLine
from core.llm_client import ModelReply, UnusableReplyError, generate_json

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gpt-6.1-terra"
ANSWERS_PER_CHECK = 2  # each finds a few mistakes that the other misses
TIMEOUT_SECONDS = 45  # most guides take 5 to 20 seconds

_PROMPT = (Path(__file__).parents[2] / "prompts" / "check_guide.txt").read_text(encoding="utf-8")
_SCHEMA = CheckReply.model_json_schema()
_FINGERPRINT = hashlib.sha256((_PROMPT + json.dumps(_SCHEMA)).encode()).hexdigest()
PROMPT_VERSION = f"check_guide@{_FINGERPRINT[:12]}"


def check_or_say_why_not(guide: ShownGuide) -> AiCheck:
    """For a new guide, which opens with or without a check."""
    try:
        return check_lines(guide)
    except openai.APITimeoutError:
        return AiCheck(Outcome.too_slow)
    except (UnusableReplyError, openai.OpenAIError) as error:
        # Only the kind of error, because its text can quote the request.
        logger.warning("The model did not check a guide: %s", type(error).__name__)
        return AiCheck(Outcome.failed)


def check_lines(guide: ShownGuide) -> AiCheck:
    """Ask the model twice at the same time, and keep what either answer finds.

    One usable answer is enough. If there is none, it raises what went wrong with the first:
        UnusableReplyError: The model refused, or its answer was empty, cut off or not usable.
        openai.OpenAIError: The request failed or took too long.
    """
    with ThreadPoolExecutor(ANSWERS_PER_CHECK) as pool:
        asked = [pool.submit(_answer_about, guide) for _ in range(ANSWERS_PER_CHECK)]
    return joined(_usable(asked))


def joined(answers: Sequence[AiCheck]) -> AiCheck:
    findings = [finding for answer in answers for finding in answer.findings]
    return replace(answers[0], findings=tuple(without_repeats(findings)))


def with_earlier_findings(check: AiCheck, earlier: Optional[AiCheck]) -> AiCheck:
    """Asked again, the model can miss a mistake that it found before.

    Of two findings that say the same, the earlier one stays, because the reviewer may have
    settled it.
    """
    findings = [*(earlier.findings if earlier else ()), *check.findings]
    return replace(check, findings=tuple(without_repeats(findings)))


def _usable(asked: Iterable[Future[AiCheck]]) -> list[AiCheck]:
    answers: list[AiCheck] = []
    errors: list[Exception] = []
    for each in asked:
        try:
            answers.append(each.result())
        except (UnusableReplyError, openai.OpenAIError) as error:
            errors.append(error)
    if not answers:
        raise errors[0]
    for error in errors:
        logger.warning("One of the answers about a guide is missing: %s", type(error).__name__)
    return answers


def _answer_about(guide: ShownGuide) -> AiCheck:
    return confirmed_check(ask_about(guide), guide)


def ask_about(guide: ShownGuide) -> ModelReply:
    return generate_json(
        prompt=guide.text,
        system=_PROMPT,
        schema_name="checked_guide",
        schema=_SCHEMA,
        timeout_seconds=TIMEOUT_SECONDS,
        default_model=DEFAULT_MODEL,
    )


def confirmed_check(reply: ModelReply, guide: ShownGuide) -> AiCheck:
    """What is left of the model's answer once the code has looked for its words."""
    return AiCheck(
        outcome=Outcome.done,
        model_version=reply.model,
        prompt_version=PROMPT_VERSION,
        line_keys=tuple(line.key for line in guide.lines),
        findings=tuple(_confirmed(_read(reply.text, guide.lines), guide.lines)),
    )


def _read(answer: str, lines: Sequence[ShownLine]) -> list[CheckedLine]:
    try:
        checked = CheckReply.model_validate_json(answer).lines
    except ValidationError:
        # Not chained: the error quotes the answer, and it would end up in a log.
        raise UnusableReplyError("The model's answer did not have the right form.") from None
    skipped = set(range(1, len(lines) + 1)) - {each.line for each in checked}
    if skipped:
        raise UnusableReplyError(f"The model's answer skipped {len(skipped)} lines.")
    return checked


def _confirmed(checked: Iterable[CheckedLine], lines: Sequence[ShownLine]) -> Iterator[Finding]:
    """The findings whose words are where the model says they are."""
    for each in checked:
        line = _numbered(each.line, lines)
        for mistake in each.mistakes if line else ():
            finding = _finding(mistake, line, lines)
            if finding:
                yield finding


def _finding(
    mistake: ReportedMistake, line: ShownLine, lines: Sequence[ShownLine]
) -> Optional[Finding]:
    quoted = _quoted(line, mistake.words)
    if quoted is None or _is_right_by_design(mistake, line):
        return None
    if mistake.kind is FindingKind.vague:
        return Finding(mistake.kind, (quoted,))
    if mistake.kind is FindingKind.contradiction:
        other = _numbered(mistake.other_line, lines)
        other_quoted = _quoted(other, mistake.other_words)
        is_a_pair = other_quoted is not None and other is not line
        return Finding(mistake.kind, (quoted, other_quoted)) if is_a_pair else None
    basis_words = line.basis and find_words(mistake.other_words, line.basis.text)
    if not basis_words:
        return None
    return Finding(mistake.kind, (quoted,), basis_words, mistake.belongs_under)


def _is_right_by_design(mistake: ReportedMistake, line: ShownLine) -> bool:
    """What the model can't know about how the app words and files its lines."""
    if mistake.kind is FindingKind.vague:
        return line.is_from_the_app
    if mistake.kind is FindingKind.wrong_heading:
        # "Don't drink alcohol with opioids" is as clear under "Medicines" as under "Avoid".
        better = mistake.belongs_under
        return better in (None, line.heading) or {line.heading, better} <= CARE_HEADINGS
    return False


def _numbered(number: Optional[int], lines: Sequence[ShownLine]) -> Optional[ShownLine]:
    return lines[number - 1] if number is not None and 1 <= number <= len(lines) else None


def _quoted(line: Optional[ShownLine], words: Optional[str]) -> Optional[QuotedLine]:
    found = line and find_words(words, line.text)
    return QuotedLine(line.key, found) if found else None
