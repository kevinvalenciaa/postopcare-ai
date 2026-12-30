"""A warning sign on a drafted guide's pages that no line of the guide covers.

A model fails by leaving things out, and a reviewer can delete a line without knowing that no other
one has its sign. So the code looks for signs among the pieces that no line quotes now.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import Iterator

from core.checks.findings import Kind, Need, Problem, SourcePassage, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.subjects import mentions
from core.checks.warning_signs import SIGNS, URGENCY, names_a_sign
from core.drafting.pieces import Page, Piece, cut
from core.drafting.same_meaning import share_of_words, words_of
from core.drafting.urgency import asks_for_help, urgency_of
from core.licences import is_a_drug_label
from db.models import ActionLevel, Topic

# How many of a sign's words a line has to have to cover it.
_ENOUGH = 0.5
_NAMES_ANOTHER_SIGN = re.compile(r"\bsymptoms of\b", re.IGNORECASE)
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
# "Bleeding that soaks your bandage" doesn't cover bleeding from one of these.
_PLACES = words_of("belly groin vagina penis bottom nosebleed bruise urinate")


def check(guide: CheckedGuide) -> Iterator[Problem]:
    """One problem for each list of signs, so that one line can settle it."""
    if not guide.is_drafted:
        return
    for source in guide.sources:
        if is_a_drug_label(source):  # the model never gets one: its warnings are about the drug
            continue
        page = cut(source)
        for_others = page.pieces_of(guide.rows_for_others(source))
        uncovered = [
            piece
            for piece in _signs_not_quoted(page, guide)
            if piece.index not in for_others and not _is_covered(piece, page, guide)
        ]
        for _, signs in groupby(uncovered, key=lambda piece: piece.context or piece.index):
            yield _problem(list(signs), page)


def _signs_not_quoted(page: Page, guide: CheckedGuide) -> list[Piece]:
    quoted = {
        piece.index
        for line in guide.lines
        if line.has_quote and line.statement.source is page.source
        for piece in page.pieces_in(line.statement.quote)
    }
    return [piece for piece in page.pieces if piece.index not in quoted and _is_a_sign(piece, page)]


def _is_a_sign(piece: Piece, page: Page) -> bool:
    if piece.is_heading or piece.speaks_to_a_model or words_of(piece.text) <= _SAYS_NO_MORE:
        return False
    if _is_in_a_list_of_signs(piece, page):
        return True
    names_one = names_a_sign(piece.text) or _NAMES_ANOTHER_SIGN.search(piece.text)
    return bool(names_one) and (_is_urgent(page.quote([piece.index])) or asks_for_help(piece.text))


def _is_in_a_list_of_signs(piece: Piece, page: Page) -> bool:
    about_its_list = filter(page.is_about_a_list, piece.context)
    opening = "\n".join(page.pieces[index].text for index in about_its_list)
    if _is_urgent(opening):
        return True
    # "Problems we want to hear about:" above "A fever" and "Dark urine"
    may_ask_for_a_call = _WANTS_TO_HEAR.search(opening) and not _ONLY_INFORMS.search(opening)
    in_the_list = (other.text for other in page.pieces if other.context == piece.context)
    return bool(may_ask_for_a_call) and any(map(names_a_sign, in_the_list))


def _is_urgent(text: str) -> bool:
    return urgency_of(text) is not ActionLevel.none


def _is_covered(piece: Piece, page: Page, guide: CheckedGuide) -> bool:
    needed = URGENCY[_urgency_of_signs(page.quote([piece.index]))]
    return any(
        _names_the_same_sign(piece.text, line.text)
        for line in guide.lines
        if line.is_for_everyone and URGENCY[line.level] >= needed
    )


def _urgency_of_signs(quote: str) -> ActionLevel:
    """A sign is always a reason to call, even in words that don't say so."""
    return urgency_of(quote) if _is_urgent(quote) else ActionLevel.call_clinic


def _names_the_same_sign(sign: str, line: str) -> bool:
    is_elsewhere = (words_of(sign) & _PLACES) - words_of(line)
    if is_elsewhere:
        return False
    return share_of_words(sign, line) >= _ENOUGH or any(
        mentions(each.subject, sign) and mentions(each.subject, line) for each in SIGNS
    )


def _topic_of(quote: str) -> Topic:
    return next((sign.topic for sign in SIGNS if mentions(sign.subject, quote)), Topic.other)


def _problem(signs: list[Piece], page: Page) -> Problem:
    quote = page.quote(piece.index for piece in signs)
    count = "A warning sign" if len(signs) == 1 else f"{len(signs)} warning signs"
    verb = "is" if len(signs) == 1 else "are"
    return Problem(
        key=key_for(Kind.left_out_sign, words_key(quote)),
        kind=Kind.left_out_sign,
        message=f"{count} from “{page.source.title}” {verb} in no line.",
        needs=(Need.line,),
        missing=_topic_of(quote),
        missing_level=_urgency_of_signs(quote),
        passages=(SourcePassage(quote, page.source, excerpt=(quote,)),),
    )
