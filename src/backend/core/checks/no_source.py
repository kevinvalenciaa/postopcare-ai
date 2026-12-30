"""The clinic's own lines that no published source covers.

A line that sets a limit needs a source that sets one too, though it may be a different one.
"Ask if you can use the stairs" doesn't support "Avoid stairs for 2 days".
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.checks import vague_words
from core.checks.findings import Kind, Need, Problem, SourcePassage, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.labels import without_labels
from core.checks.subjects import Subject, subjects_in
from core.quantities import sets_a_limit
from core.wording import content_words, donts
from db.models import ActionLevel

# A limit on one of these needs a source with a limit on the same one.
_LIMITED = {
    Subject.getting_wet: Subject.getting_wet,
    Subject.bathing: Subject.bathing,
    Subject.driving: Subject.driving,
    Subject.lifting: Subject.lifting,
    Subject.stairs: Subject.stairs,
    Subject.strenuous: Subject.moving,
    Subject.moving: Subject.moving,
    Subject.desk_work: Subject.work,
    Subject.physical_work: Subject.work,
    Subject.work: Subject.work,
    Subject.alcohol: Subject.alcohol,
    Subject.smoking: Subject.smoking,
    Subject.flying: Subject.flying,
}
# "Don't take extra" names no subject of its own.
_NAMES_NOTHING = content_words(
    "take extra more stop skip push rush overdo pull rub scrub touch pick"
)
_BODY_PARTS = re.compile(
    r"\b(?:belly|abdomen|stomach|groin|chest|shoulders?|back|legs?|knees?|feet|foot|hands?|arms?"
    r"|skin)\b",
    re.IGNORECASE,
)
# The clinic's own arrangements need no published source.
_ARRANGEMENT = re.compile(
    r"\b(?:call|phone|questions?|office|clinic|portal|bring|insurance|prescription)\b",
    re.IGNORECASE,
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    if guide.packet is None:
        return
    for line in guide.lines:
        unsupported = _unsupported_part(line, guide) if line.is_from_clinic else None
        if unsupported:
            sets_limit = sets_a_limit(unsupported) and line.level is ActionLevel.none
            missing = "sets a limit on this" if sets_limit else "covers this"
            yield Problem(
                key=key_for(Kind.no_source, words_key(unsupported)),
                kind=Kind.no_source,
                message=f"No source we loaded {missing}: “{unsupported}”",
                needs=(Need.own_rule,),
                lines=(line.statement,),
                passages=guide.passages_about(unsupported),
            )


def _passages_about(text: str, guide: CheckedGuide) -> tuple[SourcePassage, ...]:
    """Without the body parts: a passage on belly pain says nothing about a belly binder."""
    without_body_parts = _BODY_PARTS.sub("", text)
    return guide.passages_about(without_body_parts) or guide.passages_on(
        subjects_in(text)
    )


def _unsupported_part(line: Line, guide: CheckedGuide) -> Optional[str]:
    if _is_an_arrangement(line):
        return None
    if line.has_blank:
        return None  # already reported, and what goes in it will be the clinician's own
    if vague_words.length_without_a_number(line):
        return None  # already reported, and the number will be the clinician's own
    if line.level is ActionLevel.none:
        for sentence in line.sentences:
            if not _is_supported(sentence, guide):
                return sentence
    return None if _passages_about(line.text, guide) else line.text


def _is_an_arrangement(line: Line) -> bool:
    is_only_about_the_visit = line.subjects <= {
        Subject.visit,
        Subject.stitches,
        Subject.work,
    }
    has_no_subject = not line.subjects and _ARRANGEMENT.search(line.text)
    return bool(has_no_subject) or (
        Subject.visit in line.subjects and is_only_about_the_visit
    )


def _is_supported(sentence: str, guide: CheckedGuide) -> bool:
    """Only a limit or a "don't" is judged alone. The rest is judged with the whole line."""
    if sets_a_limit(sentence):
        return _has_a_limit_for_each_subject(sentence, guide)
    if any(content_words(dont) - _NAMES_NOTHING for dont in donts(sentence)):
        return bool(_passages_about(sentence, guide))
    return True


def _has_a_limit_for_each_subject(sentence: str, guide: CheckedGuide) -> bool:
    subjects = subjects_in(without_labels(sentence, _LIMITED))
    if Subject.visit in subjects:
        return True
    limited = {_LIMITED[subject] for subject in subjects if subject in _LIMITED}
    if not limited:
        return any(
            sets_a_limit(passage.text) for passage in _passages_about(sentence, guide)
        )
    return all(
        any(sets_a_limit(passage.text) for passage in guide.passages_on([subject]))
        for subject in limited
    )
