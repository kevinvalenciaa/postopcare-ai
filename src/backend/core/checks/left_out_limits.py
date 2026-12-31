"""A "do not" or a time on a drafted guide's pages that no line of the guide has.

A model fails by leaving things out, and a reviewer doesn't notice what nobody shows them. So they
add each one as a line or leave it out, with one question for each topic.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Iterator, Optional

from core.checks.findings import Kind, LeftOut, Need, Problem, SourcePassage, key_for
from core.checks.guide import CheckedGuide, Line
from core.checks.left_out_signs import is_a_sign
from core.checks.said_limits import SaidLimit, is_said_in, limits_in
from core.drafting.pieces import Page, Piece, cut, is_a_whole_instruction
from core.drafting.us_words import in_us_words
from core.licences import Licence
from db.models import Source, Statement, Topic

# The first row with a word of the passage has its topic.
_WORDS_ON = {
    Topic.other: r"smok\w+|vape|fly|sex|dental|dentist",
    Topic.driving: r"driv\w+",
    Topic.showering: r"shower\w*|baths?|water|wet",
    Topic.wound_care: r"stitches|staples|clips|dressing|bandage|tape",
    Topic.food: r"alcohol|drinks?|eat|meals?|soda|caffeine",
    Topic.work: r"work",
    Topic.activity: (
        r"sit|stand|sleep|twisting|kneel|crossed|walk\w*|stairs|run|jog|sports?|activit\w+"
        r"|exercises?|stockings|socks|as much as you feel able"
    ),
    Topic.lifting: r"lift\w*|heavy",
}
_TOPIC_PATTERNS = {
    topic: re.compile(rf"\b(?:{words})\b", re.IGNORECASE) for topic, words in _WORDS_ON.items()
}
# What the question for a topic is about. The one for all other subjects names none.
_ABOUT = {
    Topic.driving: "driving",
    Topic.showering: "showers and baths",
    Topic.wound_care: "wound care",
    Topic.food: "food and drink",
    Topic.work: "work",
    Topic.activity: "activity",
    Topic.lifting: "lifting",
}


def check(guide: CheckedGuide) -> Iterator[Problem]:
    if not guide.is_drafted:
        return
    found = [
        each
        for source in guide.sources
        if source.licence != Licence.openfda  # medicines are up to the patient's own list
        for each in _left_out_of(source, guide)
    ]
    left_out = _each_once(found, guide.lines)
    for topic in Topic:
        on_topic = tuple(each for each in left_out if each.topic is topic)
        if on_topic:
            yield _question(topic, on_topic)


def _question(topic: Topic, left_out: tuple[LeftOut, ...]) -> Problem:
    about = f" about {_ABOUT[topic]}" if topic in _ABOUT else ""
    return Problem(
        key=key_for(Kind.left_out_limit, topic),
        kind=Kind.left_out_limit,
        message=f"Should the guide say this{about} too?",
        needs=(Need.line,),
        missing=topic,
        left_out=left_out,
    )


def _left_out_of(source: Source, guide: CheckedGuide) -> Iterator[LeftOut]:
    page = cut(source)
    for_others = page.pieces_of(guide.rows_for_others(source))
    not_asked = for_others | page.pieces_with(guide.not_asked(source))
    for piece in page.pieces:
        limits = limits_of(piece, page)
        unsaid = [limit for limit in limits if not is_said_in(limit, guide.lines)]
        if not unsaid or piece.index in not_asked:
            continue
        if len(unsaid) < len(limits) and _is_whole_alone(piece, page):
            yield from (_part_as_a_line(limit, piece, page) for limit in unsaid)
        else:
            yield _as_a_line(piece, page, for_others)


def limits_of(piece: Piece, page: Page) -> tuple[SaidLimit, ...]:
    """What a piece forbids or gives a time. A warning sign has a check of its own."""
    if piece.is_heading or piece.speaks_to_a_model or is_a_sign(piece, page):
        return ()
    said_before = " ".join(page.pieces[index].text for index in piece.context)
    return limits_in(in_us_words(piece.text), said_before)


def _is_whole_alone(piece: Piece, page: Page) -> bool:
    """Whether a page's terms and sense allow a line without the rest of the row or list."""
    return page.may_be_reworded and not any(map(page.is_about_a_list, piece.context))


def _part_as_a_line(unsaid: SaidLimit, piece: Piece, page: Page) -> LeftOut:
    """From a sentence that the guide has a half of, such as when to shower, but not how hot."""
    is_a_part = is_a_whole_instruction(unsaid.text, page.source)
    quote = unsaid.text if is_a_part else page.quote([piece.index])
    return _left_out(_as_a_sentence(unsaid.text), quote, page, _topic_of(piece.text))


def _as_a_line(piece: Piece, page: Page, for_others: frozenset[int]) -> LeftOut:
    if _is_whole_alone(piece, page):
        text, quote = _as_a_sentence(piece.text), page.quote([piece.index])
    else:
        text = quote = page.quote(page.whole_list_around([piece.index]) - for_others)
    return _left_out(text, quote, page, _topic_of(quote))


def _left_out(text: str, quote: str, page: Page, topic: Topic) -> LeftOut:
    line = in_us_words(text) if page.may_be_reworded else text
    return LeftOut(topic, line, (SourcePassage(quote, page.source, excerpt=(quote,)),))


def _as_a_sentence(text: str) -> str:
    end = "" if text.endswith((".", "!", "?")) else "."
    return f"{text[0].upper()}{text[1:]}{end}"


def _topic_of(text: str) -> Topic:
    topics = (topic for topic, words in _TOPIC_PATTERNS.items() if words.search(text))
    return next(topics, Topic.other)


def _each_once(found: list[LeftOut], lines: list[Line]) -> list[LeftOut]:
    """If one line would answer two passages, they are one to answer."""
    once: list[LeftOut] = []
    for new in found:
        joined = (_joined(each, new, lines) for each in once)
        same = next(((place, both) for place, both in enumerate(joined) if both), None)
        if same is None:
            once.append(new)
        else:
            place, both = same
            once[place] = both
    return once


def _joined(one: LeftOut, other: LeftOut, lines: list[Line]) -> Optional[LeftOut]:
    """The one that says more, with the passages of both. None if they say different things."""
    if one.text in other.text or other.text in one.text:  # a row, and the list that it opens
        return max(one, other, key=lambda each: len(each.text))
    for first, second in ((one, other), (other, one)):
        if _would_say(first, second, lines):
            return replace(first, passages=(*first.passages, *second.passages))
    return None


def _would_say(one: LeftOut, other: LeftOut, lines: list[Line]) -> bool:
    with_one = [*lines, Line(Statement(text=one.text))]
    return all(is_said_in(limit, with_one) for limit in limits_in(other.text))
