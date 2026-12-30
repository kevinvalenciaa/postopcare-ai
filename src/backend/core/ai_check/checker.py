"""Ask the model to compare a guide's lines with what they are based on, and with each other."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable, Iterator, Optional, Sequence

from pydantic import ValidationError

from core.ai_check.exact_words import find_words
from core.ai_check.record import AiCheck, Finding, Outcome, QuotedLine, seen_key
from core.ai_check.reply import CheckedLine, CheckReply, FindingKind, ReportedMistake
from core.ai_check.shown import CARE_HEADINGS, as_shown_to_the_model, basis_of, heading_of
from core.llm_client import UnusableReplyError, generate_json
from db.models import GuideVersion, Origin, Statement

DEFAULT_MODEL = "gpt-6.2-sol"
TIMEOUT_SECONDS = 60

_PROMPT = (Path(__file__).parents[2] / "prompts" / "check_guide.txt").read_text(encoding="utf-8")
_SCHEMA = CheckReply.model_json_schema()
_FINGERPRINT = hashlib.sha256((_PROMPT + json.dumps(_SCHEMA)).encode()).hexdigest()
PROMPT_VERSION = f"check_guide@{_FINGERPRINT[:12]}"


def check_lines(version: GuideVersion) -> AiCheck:
    """Check a guide with one request to the model.

    Raises:
        UnusableReplyError: The model refused, or its answer was empty, cut off or not usable.
        openai.OpenAIError: The request failed or took too long.
    """
    lines = list(version.statements)
    line_keys = tuple(map(seen_key, lines))
    reply = generate_json(
        prompt=as_shown_to_the_model(version),
        system=_PROMPT,
        schema_name="checked_guide",
        schema=_SCHEMA,
        timeout_seconds=TIMEOUT_SECONDS,
        default_model=DEFAULT_MODEL,
    )
    return AiCheck(
        outcome=Outcome.done,
        model_version=reply.model,
        prompt_version=PROMPT_VERSION,
        line_keys=line_keys,
        findings=tuple(_confirmed(_read(reply.text), lines)),
    )


def _read(answer: str) -> list[CheckedLine]:
    try:
        return CheckReply.model_validate_json(answer).lines
    except ValidationError:
        # Not chained: the error quotes the answer, and it would end up in a log.
        raise UnusableReplyError("The model's answer did not have the right form.") from None


def _confirmed(checked: Iterable[CheckedLine], lines: Sequence[Statement]) -> Iterator[Finding]:
    """The findings whose words are where the model says they are."""
    for each in checked:
        line = _numbered(each.line, lines)
        for mistake in each.mistakes if line else ():
            finding = _finding(mistake, line, lines)
            if finding:
                yield finding


def _finding(
    mistake: ReportedMistake, line: Statement, lines: Sequence[Statement]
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
    basis = basis_of(line)
    basis_words = basis and find_words(mistake.other_words, basis.text)
    if not basis_words:
        return None
    return Finding(mistake.kind, (quoted,), basis_words, mistake.belongs_under)


def _is_right_by_design(mistake: ReportedMistake, line: Statement) -> bool:
    """What the model can't know about how the app words and files its lines."""
    if mistake.kind is FindingKind.vague:
        return line.origin is Origin.fixed_list  # the same words in every draft
    if mistake.kind is FindingKind.wrong_heading:
        # "Don't drink alcohol with opioids" is as clear under "Medicines" as under "Avoid".
        shown, better = heading_of(line), mistake.belongs_under
        return better in (None, shown) or {shown, better} <= CARE_HEADINGS
    return False


def _numbered(number: Optional[int], lines: Sequence[Statement]) -> Optional[Statement]:
    return lines[number - 1] if number is not None and 1 <= number <= len(lines) else None


def _quoted(line: Optional[Statement], words: Optional[str]) -> Optional[QuotedLine]:
    found = line and find_words(words, line.text)
    return QuotedLine(seen_key(line), found) if found else None
