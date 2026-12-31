"""A warning sign on a drafted guide's pages that no line of the guide says.

A model fails by leaving things out, also from a passage that it quotes, and a reviewer can delete
a line without knowing that no other one has its sign. So the code looks for each sign of the pages,
and of the app's own warning lines, in what the lines say. That a line quotes it isn't enough.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import Iterable, Iterator, NamedTuple, Optional, Sequence

from core.checks.findings import Kind, Need, Problem, SourcePassage, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.said_signs import Sign, says, signs_below, signs_in
from core.checks.subjects import mentions
from core.checks.warning_signs import SIGNS, URGENCY, is_covered, names_a_sign
from core.checks.warning_signs import Sign as MainSign
from core.drafting.fixed_lines import WARNING_SIGNS, FixedLine
from core.drafting.pieces import Page, Piece, cut
from core.drafting.same_meaning import share_of_words, words_of
from core.drafting.urgency import asks_for_help, urgency_of
from core.licences import is_a_drug_label
from db.models import ActionLevel, Statement, Topic

# How many of its words a line has to have, for a passage that names no sign we know.
_ENOUGH = 0.5
_NAMES_ANOTHER_SIGN = re.compile(r"\bsymptoms of\b", re.IGNORECASE)
_OPENS_THE_SIGNS_OF = re.compile(r"(?:signs|symptoms) of\b.*\b(?:include|are)\b", re.IGNORECASE)
# "Your surgeon needs to know about:". "Talk to your nurses if" is about the days in the hospital.
_WANTS_TO_HEAR = re.compile(
    r"(?=.*\b(?:us|we|doctor|surgeon|nurse|provider|team|clinic|office)\b)"
    r".*\b(?:hear|know|told|tell|talk|speak|discuss|mention|share)\b",
    re.IGNORECASE,
)
_ONLY_INFORMS = re.compile(
    r"\b(?:risks?|complications?|side effects?|normal|common|expected|may include)\b", re.IGNORECASE
)
# "If you have any other severe problems"
_SAYS_NO_MORE = words_of("any other severe problems or symptoms")
_ACTION = {ActionLevel.call_911: "call 911", ActionLevel.call_clinic: "call the clinic"}


class _Gap(NamedTuple):
    piece: Piece
    words: tuple[str, ...]  # what no line says of it
    is_whole: bool
    line: Optional[Statement]  # one that quotes it


def check(guide: CheckedGuide) -> Iterator[Problem]:
    if not guide.is_drafted:
        return
    for source in guide.sources:
        if is_a_drug_label(source):  # the model never gets one: its warnings are about the drug
            continue
        page = cut(source)
        gaps = list(_gaps(page, guide))
        yield from _in_lines(gaps, page)
        yield from _in_no_line(gaps, page)
    yield from _of_the_app(guide)


def _gaps(page: Page, guide: CheckedGuide) -> Iterator[_Gap]:
    for_others = page.pieces_of(guide.rows_for_others(page.source))
    made_from = _lines_made_from(page, guide)
    for piece in page.pieces:
        if piece.index in for_others or not is_a_sign(piece, page):
            continue
        quoting = made_from.get(piece.index, [])
        lines = _as_urgent_as(_urgency_of(piece, page), guide) + quoting
        unsaid = unsaid_of(piece, page, [line.text for line in lines])
        if unsaid:
            is_whole = len(unsaid) >= len(signs_of(piece, page))
            yield _Gap(piece, unsaid, is_whole, quoting[0].statement if quoting else None)


def _lines_made_from(page: Page, guide: CheckedGuide) -> dict[int, list[Line]]:
    """The lines on getting help that quote each piece."""
    made_from: dict[int, list[Line]] = {}
    for line in guide.lines:
        is_from_the_page = line.has_quote and line.statement.source is page.source
        if is_from_the_page and line.level is not ActionLevel.none:
            for piece in page.pieces_in(line.statement.quote):
                made_from.setdefault(piece.index, []).append(line)
    return made_from


def _as_urgent_as(level: ActionLevel, guide: CheckedGuide) -> list[Line]:
    return [
        line
        for line in guide.lines
        if line.is_for_everyone and URGENCY[line.level] >= URGENCY[level]
    ]


def signs_of(piece: Piece, page: Page) -> list[Sign]:
    return signs_below(_opening(piece, page), piece.text)


def unsaid_of(piece: Piece, page: Page, texts: Sequence[str]) -> tuple[str, ...]:
    """The words of a warning sign's passage that none of some lines say."""
    signs = signs_of(piece, page)
    if not signs:
        is_said = any(share_of_words(piece.text, text) >= _ENOUGH for text in texts)
        return () if is_said else (piece.text,)
    unsaid = (sign.text for sign in signs if not any(says(text, sign) for text in texts))
    return tuple(dict.fromkeys(unsaid))


def _in_lines(gaps: Iterable[_Gap], page: Page) -> Iterator[Problem]:
    by_line: dict[Statement, list[str]] = {}
    for gap in gaps:
        if gap.line:
            by_line.setdefault(gap.line, []).extend(gap.words)
    for line, words in by_line.items():
        yield Problem(
            key=key_for(Kind.left_out_part, words_key(line.text), words_key(" ".join(words))),
            kind=Kind.left_out_part,
            message=f"This line leaves out part of its passage: {_listed(words)}.",
            needs=(Need.line,),
            lines=(line,),
            passages=(SourcePassage(line.quote, page.source, excerpt=(line.quote,)),),
            source_words=tuple(words),
        )


def _in_no_line(gaps: Iterable[_Gap], page: Page) -> Iterator[Problem]:
    """One problem for each list of signs, so that one line can settle it."""
    alone = [gap for gap in gaps if not gap.line]
    for _, in_the_list in groupby(alone, key=lambda gap: gap.piece.context or gap.piece.index):
        yield _problem(list(in_the_list), page)


def _problem(gaps: list[_Gap], page: Page) -> Problem:
    quote = _quote((gap.piece for gap in gaps), page)
    words = [words for gap in gaps for words in gap.words]
    is_all_of_them = all(gap.is_whole for gap in gaps)
    count = len(gaps) if is_all_of_them else len(words)
    signs = "A warning sign" if count == 1 else f"{count} warning signs"
    verb = "is" if count == 1 else "are"
    named = "" if is_all_of_them else f": {_listed(words)}"
    # Another part of a passage can be missing later, and that is a new question.
    parts = [] if is_all_of_them else [words_key(" ".join(words))]
    return Problem(
        key=key_for(Kind.left_out_sign, words_key(quote), *parts),
        kind=Kind.left_out_sign,
        message=f"{signs} from “{page.source.title}” {verb} in no line{named}.",
        needs=(Need.line,),
        missing=_topic_of(quote),
        missing_level=_urgency_of_signs(quote),
        passages=(SourcePassage(quote, page.source, excerpt=(quote,)),),
    )


def _of_the_app(guide: CheckedGuide) -> Iterator[Problem]:
    """Signs of our own warning lines, once a reviewer has changed or deleted one of them.

    A subject that no line is about at all is up to core/checks/warning_signs.py.
    """
    for subject, fixed in zip(SIGNS, WARNING_SIGNS, strict=True):
        texts = [line.text for line in _as_urgent_as(fixed.action_level, guide)]
        signs = signs_in(fixed.text)
        unsaid = [sign.text for sign in signs if not any(says(text, sign) for text in texts)]
        if unsaid and is_covered(subject, guide):
            yield _no_longer_said(unsaid, subject, fixed, guide)


def _no_longer_said(
    words: list[str], subject: MainSign, fixed: FixedLine, guide: CheckedGuide
) -> Problem:
    return Problem(
        key=key_for(Kind.left_out_sign, "app", words_key(" ".join(words))),
        kind=Kind.left_out_sign,
        message=f"No line says to {_ACTION[fixed.action_level]} for this: {_listed(words)}.",
        needs=(Need.line,),
        missing=fixed.topic,
        missing_level=fixed.action_level,
        passages=guide.passages_on([subject.subject]),
    )


def _listed(words: Sequence[str]) -> str:
    quoted = [f"“{each}”" for each in words]
    return " and ".join([", ".join(quoted[:-1]), quoted[-1]] if len(quoted) > 1 else quoted)


def _topic_of(quote: str) -> Topic:
    return next((sign.topic for sign in SIGNS if mentions(sign.subject, quote)), Topic.other)


def is_a_sign(piece: Piece, page: Page) -> bool:
    if piece.is_heading or piece.speaks_to_a_model or words_of(piece.text) <= _SAYS_NO_MORE:
        return False
    if _is_in_a_list_of_signs(piece, page):
        return True
    names_one = names_a_sign(piece.text) or _NAMES_ANOTHER_SIGN.search(piece.text)
    return (
        bool(names_one)
        and (_is_urgent(page.quote([piece.index])) or asks_for_help(piece.text))
        and not any(_calls_about(piece, other) for other in page.pieces)
    )


def _is_in_a_list_of_signs(piece: Piece, page: Page) -> bool:
    opening = _opening(piece, page)
    if _is_urgent(opening):
        return True
    # "Problems we want to hear about:" above "A fever" and "Dark urine"
    may_ask_for_a_call = _WANTS_TO_HEAR.search(opening) and not _ONLY_INFORMS.search(opening)
    in_the_list = (other.text for other in page.pieces if other.context == piece.context)
    return bool(may_ask_for_a_call) and any(map(names_a_sign, in_the_list))


def _opening(piece: Piece, page: Page) -> str:
    """What the page says about the whole list that a sign is in."""
    indexes = [*filter(page.is_about_a_list, piece.context), *_callers(piece, page)]
    return "\n".join(page.pieces[index].text for index in sorted(indexes))


def _callers(piece: Piece, page: Page) -> list[int]:
    """ "If you have symptoms of a stuck hernia, seek help", for "Symptoms of a stuck hernia are"."""
    openings = [page.pieces[index] for index in piece.context]
    return [
        other.index
        for opening in openings
        if _NAMES_ANOTHER_SIGN.search(opening.text)
        for other in page.pieces
        if _calls_about(other, opening)
    ]


def _calls_about(piece: Piece, opening: Piece) -> bool:
    return (
        piece.index != opening.index
        and _OPENS_THE_SIGNS_OF.match(opening.text) is not None
        and _NAMES_ANOTHER_SIGN.search(piece.text) is not None
        and words_of(opening.text) - words_of("include") <= words_of(piece.text)
        and _is_urgent(piece.text)
    )


def _is_urgent(text: str) -> bool:
    return urgency_of(text) is not ActionLevel.none


def _urgency_of(piece: Piece, page: Page) -> ActionLevel:
    return _urgency_of_signs(_quote([piece], page))


def _urgency_of_signs(quote: str) -> ActionLevel:
    """A sign is always a reason to call, even in words that don't say so."""
    return urgency_of(quote) if _is_urgent(quote) else ActionLevel.call_clinic


def _quote(pieces: Iterable[Piece], page: Page) -> str:
    return page.quote(i for piece in pieces for i in (*_callers(piece, page), piece.index))
