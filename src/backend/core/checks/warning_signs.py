"""The warning signs every guide needs, each with the right action beside it, and a few that only
some guides name.

This list is ours, and a clinician has to confirm it before real use.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator, Optional

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.subjects import Subject, mentions, words_on
from core.quantities import Measure
from core.wording import straight_quotes
from db.models import ActionLevel, Topic


@dataclass(frozen=True)
class Sign:
    subject: Subject
    topic: Topic
    level: ActionLevel  # the least urgent one it may have
    name: str
    other_number: Optional[str] = None  # a number to call that is right for it, too


SIGNS = (
    Sign(Subject.chest_pain, Topic.clot_signs, ActionLevel.call_911, "chest pain"),
    Sign(Subject.breathing, Topic.clot_signs, ActionLevel.call_911, "trouble breathing"),
    Sign(Subject.leg, Topic.clot_signs, ActionLevel.call_clinic, "a painful or swollen leg"),
    Sign(Subject.bleeding, Topic.bleeding, ActionLevel.call_clinic, "bleeding"),
    Sign(Subject.fever, Topic.infection, ActionLevel.call_clinic, "a fever"),
    Sign(Subject.infection, Topic.infection, ActionLevel.call_clinic, "a cut that looks infected"),
    Sign(Subject.nausea, Topic.nausea, ActionLevel.call_clinic, "throwing up that won’t stop"),
    Sign(Subject.worse_pain, Topic.pain, ActionLevel.call_clinic, "pain that gets worse"),
)
SIGNS_OF_SOME_GUIDES = (
    Sign(
        Subject.self_harm,
        Topic.other,
        ActionLevel.call_911,
        "thoughts of suicide or self-harm",
        other_number="988",  # the crisis line
    ),
)
_ALL_SIGNS = (*SIGNS, *SIGNS_OF_SOME_GUIDES)
TOPICS_WITH_SIGNS = frozenset(sign.topic for sign in SIGNS)

URGENCY = {
    ActionLevel.none: 0,
    ActionLevel.normal: 0,
    ActionLevel.call_clinic: 1,
    ActionLevel.call_911: 2,
}
_ACTION = {ActionLevel.call_911: "call 911", ActionLevel.call_clinic: "call the clinic"}
_SAYS_911 = re.compile(r"\b911\b|\bemergency\b|\bambulance\b|\bER\b")
_SAYS_CALL_US = re.compile(
    r"\b(?:call|phone|contact|tell|text)\w* (?:us|(?:the|our|your) (?:\w+ )?"
    r"(?:office|clinic|surgeon|doctor|nurse|team))\b",
    re.IGNORECASE,
)
_SEVERE = re.compile(
    r"\b(?:soak\w*|severe\w*|unbearable|uncontrolled|pus|constant\w*"
    r"|(?:a lot of|lots of|heavy) (?:pain|blood|bleeding)"
    r"|(?:won't|doesn't|does not|will not|can't|cannot|never) stop\w*|nonstop|keeps? (?:\w+ing))\b",
    re.IGNORECASE,
)
_MAY_BE_SERIOUS = re.compile(r"\b(?:worse\w*|calf|calves)\b", re.IGNORECASE)
LOWEST_FEVER = 100.4  # °F
_IS_A_WARNING = re.compile(
    r"\b(?:call|phone|contact|tell us|let us know|emergency|911|get help|seek|look out|signs? of"
    r"|warning|(?:watch|look|check)\b[^.]*\bfor)\b",
    re.IGNORECASE,
)


def names_a_sign(text: str) -> bool:
    return any(mentions(sign.subject, text) for sign in _ALL_SIGNS)


def needs_911(text: str) -> bool:
    return any(
        mentions(sign.subject, text) for sign in _ALL_SIGNS if sign.level is ActionLevel.call_911
    )


def asks_about(line: Line, guide: CheckedGuide) -> bool:
    return bool(_signs_with_the_wrong_action(line, guide))


def check(guide: CheckedGuide) -> Iterator[Problem]:
    too_weak = {
        line: signs for line in guide.lines if (signs := _signs_with_the_wrong_action(line, guide))
    }
    for line, signs in too_weak.items():
        yield _wrong_action(line, signs, guide)

    reported = {sign for signs in too_weak.values() for sign in signs}
    absent = [sign for sign in SIGNS if sign not in reported and not is_covered(sign, guide)]
    for topic in dict.fromkeys(sign.topic for sign in absent):
        yield _missing(topic, [sign for sign in absent if sign.topic == topic], guide)


def is_covered(sign: Sign, guide: CheckedGuide) -> bool:
    return any(
        _gives_action_for(sign, line.text, line.level)
        for line in guide.lines
        if line.is_for_everyone
    )


def _gives_action_for(sign: Sign, text: str, level: ActionLevel) -> bool:
    if sign.other_number and re.search(rf"\b{sign.other_number}\b", text):
        return mentions(sign.subject, text)
    return (
        URGENCY[level] >= URGENCY[sign.level]
        and mentions(sign.subject, text)
        and not _words_say_only_call_us(sign, text)
    )


def _signs_with_the_wrong_action(line: Line, guide: CheckedGuide) -> list[Sign]:
    """A 911 sign is wrong wherever it is too weak, since the patient may read only that line.

    So is a severe sign that is called normal. Any other is wrong only if no line gets it right.
    """
    return [
        sign
        for sign in _ALL_SIGNS
        if mentions(sign.subject, line.text)
        and not _gives_action_for(sign, line.text, line.level)
        and (
            _calls_a_severe_sign_normal(sign, line)
            or _needs_a_call(line)
            and (sign.level is ActionLevel.call_911 or not is_covered(sign, guide))
        )
    ]


def _calls_a_severe_sign_normal(sign: Sign, line: Line) -> bool:
    """ "Bleeding that soaks the bandage is normal". A little bleeding can be."""
    if line.level is not ActionLevel.normal:
        return False
    return sign.level is ActionLevel.call_911 or _is_severe(line)


def _is_severe(line: Line) -> bool:
    return _SEVERE.search(straight_quotes(line.text)) is not None


def _needs_a_call(line: Line) -> bool:
    """ "If the pain gets worse, rest" does, unlike "your cuts will hurt"."""
    if line.is_drug_label:
        return False  # its "warning" is about the drug, and its words can't be changed
    return (
        line.level is ActionLevel.call_clinic
        or _IS_A_WARNING.search(line.text) is not None
        or _is_severe(line)
        or _MAY_BE_SERIOUS.search(line.text) is not None
        or any(q.measure is Measure.temperature and q.high >= LOWEST_FEVER for q in line.quantities)
    )


def _words_say_only_call_us(sign: Sign, text: str) -> bool:
    """Filed under 911, but worded "call us", for a sign that needs 911."""
    return (
        sign.level is ActionLevel.call_911
        and _SAYS_911.search(text) is None
        and _SAYS_CALL_US.search(text) is not None
    )


def _wrong_action(line: Line, signs: list[Sign], guide: CheckedGuide) -> Problem:
    level = max((sign.level for sign in signs), key=URGENCY.__getitem__)
    names = _listed([sign.name for sign in signs if sign.level is level])
    subjects = [sign.subject for sign in signs]
    says_so = _SAYS_911 if level is ActionLevel.call_911 else _SAYS_CALL_US
    gap = (
        f"it isn’t listed under “{_ACTION[level]}”"
        if says_so.search(line.text)
        else f"it doesn’t tell the patient to {_ACTION[level]}"
    )
    return Problem(
        key=key_for(Kind.warning_level, "+".join(subjects), words_key(line.text)),
        kind=Kind.warning_level,
        message=f"This line is about {names}, but {gap}.",
        needs=(Need.action,),
        lines=(line.statement,),
        passages=guide.passages_on(subjects),
        words=tuple(words for subject in subjects for words in words_on(subject, line.text)),
    )


def _missing(topic: Topic, signs: list[Sign], guide: CheckedGuide) -> Problem:
    subjects = [sign.subject for sign in signs]
    actions = " or ".join(
        f"to {_ACTION[level]} for {_listed([sign.name for sign in signs if sign.level is level])}"
        for level in dict.fromkeys(sign.level for sign in signs)
    )
    return Problem(
        key=key_for(Kind.missing, topic, "+".join(subjects)),
        kind=Kind.missing,
        message=f"No line says {actions}.",
        needs=(Need.line,),
        missing=topic,
        missing_level=max((sign.level for sign in signs), key=URGENCY.__getitem__),
        passages=guide.passages_on(subjects),
        suggested_lines=tuple(
            line
            for line in guide.suggested_lines(topic)
            if any(_gives_action_for(sign, line.text, line.action_level) for sign in signs)
        ),
    )


def _listed(names: list[str]) -> str:
    return " or ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
