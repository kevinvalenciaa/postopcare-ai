"""Every "do not", "never" and "avoid" in a source has to survive in the line, and none be added."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Iterable, Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line, quoted_passage_first
from core.checks.subjects import subjects_in
from core.introductions import read_through_introduction
from core.licences import may_reword
from core.wording import content_words, donts, sentences, straight_quotes

# Other ways to hold a patient back. A line may use one in place of a "do not".
_HOLDS_BACK = re.compile(
    r"\b(?:no more than|not more than|at most|wait|stay off|skip|stop \w+ing|keep\b.*\bdry)\b",
    re.IGNORECASE,
)
# A source with any of these may be the reason for a "do not" it doesn't spell out.
_RESTRICTS = re.compile(
    r"\b(?:not|never|avoid|no|cannot|wait|until|unless|off|dry|only|without|instead|rather|less"
    r"|limit\w*|stop|before|safe)\b|n't\b",
    re.IGNORECASE,
)
# A "not" with the word or two after it, as in "do not need to be removed" and "doesn't stop."
_NEGATED = re.compile(
    r"(?:\bnot|n't|\bnever)\s+(?!to\b)([a-z]+(?:\s+[a-z]+|(?=\s*(?:[.,;\n]|$))))", re.IGNORECASE
)
_NOT_NEGATED = r"(?<!\bnot )(?<!n't )(?<!\bnever )(?<!\bno )\b"
_TOLD_NOT_TO = re.compile(r"\b(?:advised|told|asked) you not to\b", re.IGNORECASE)
_TOLD_TO = re.compile(r"\b(?:advised|told|asked) you to\b", re.IGNORECASE)


def check(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    quote = line.statement.quote
    for dont in _lost_donts(line.text, quote):
        message = f"The source says not to “{_short(dont)}”. The line doesn’t."
        yield replace(_problem(line, guide, dont, message), source_words=(_short(dont),))
    for negated in _lost_nots(line.text, quote):
        message = f"The source says “not {negated}”. The line leaves out the “not”."
        yield replace(_problem(line, guide, negated, message), source_words=(negated,))
    if not donts(quote) and not _RESTRICTS.search(straight_quotes(quote)):
        for dont in donts(line.text):
            message = f"The line says not to “{_short(dont)}”. Its source doesn’t."
            yield replace(_problem(line, guide, dont, message), words=(_short(dont),))


def _lost_donts(text: str, quote: str) -> list[str]:
    bans = donts(text)
    kept = [*bans, *_held_back(text)]
    lost = [
        dont
        for dont in donts(quote)
        if not (bans and not content_words(dont))  # "It's not safe" goes with the one before it
        and not any(content_words(dont) & content_words(own) for own in kept)
    ]
    if len(bans) < len(donts(quote)):
        return lost
    # None is gone, so one may only use other words: "don't drink alcohol" and "avoid beer".
    return [d for d in lost if not any(subjects_in(d) & subjects_in(own) for own in bans)]


def _held_back(text: str) -> list[str]:
    return [sentence for sentence in sentences(text) if _HOLDS_BACK.search(sentence)]


def _lost_nots(text: str, quote: str) -> Iterator[str]:
    """What the source says with a "not", and the line without one.

    It finds "stitches need to be removed", which isn't a ban, and one "do not" gone out of two
    on the same subject.
    """
    text, quote = _read_through(text), _read_through(quote)
    already_lost = _lost_donts(text, quote)
    outside_bans = _without(donts(text), text)
    outside_limits = _without(_held_back(text), outside_bans)
    for negated in dict.fromkeys(match[1] for match in _NEGATED.finditer(quote)):
        if any(dont.startswith(negated) for dont in already_lost):
            continue
        is_a_ban = any(dont.startswith(negated) for dont in donts(quote))
        where = outside_limits if is_a_ban else outside_bans
        if _says_plainly(negated, where) and not _says_plainly(negated, quote):
            yield negated
    if _TOLD_NOT_TO.search(quote) and _TOLD_TO.search(text):
        yield "to"


def _read_through(text: str) -> str:
    """ "Do not: drive" has its "not" beside its verb too."""
    return "\n".join(map(read_through_introduction, sentences(straight_quotes(text))))


def _without(parts: Iterable[str], text: str) -> str:
    for part in parts:
        text = text.replace(part, "")
    return text


def _says_plainly(words: str, text: str) -> bool:
    """Whether a text has these words with no "not" before them."""
    verb, *rest = words.split()
    plain = _NOT_NEGATED + r"\s+".join([rf"{verb}(?:e?s)?", *rest]) + r"\b"
    return re.search(plain, text, re.IGNORECASE) is not None


def _short(dont: str) -> str:
    return dont.rstrip(' ."').splitlines()[0]


def _problem(line: Line, guide: CheckedGuide, dont: str, message: str) -> Problem:
    can_reword = may_reword(line.statement.source.licence)
    return Problem(
        key=key_for(Kind.dropped_dont, words_key(line.statement.quote), words_key(dont)),
        kind=Kind.dropped_dont,
        message=message,
        needs=(Need.source_wording if can_reword else Need.exact_words,),
        lines=(line.statement,),
        passages=quoted_passage_first(line, guide),
    )
