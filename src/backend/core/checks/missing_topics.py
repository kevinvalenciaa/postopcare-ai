"""The topics every guide needs that have no warning sign, and the two phone numbers.

Topics with a warning sign are checked in warning_signs.py, so that one gap is one problem. A draft
starts with a line for each limit that the surgeon sets, so it is asked for each of those instead.
"""

from __future__ import annotations

from typing import Iterable, Iterator

from core.checks.findings import Kind, Need, Problem, key_for
from core.checks.guide import CheckedGuide, Line
from core.checks.subjects import TOPIC_OF, Subject, mentions, subjects_of_topic
from core.checks.surgeons_limits import SURGEONS_LIMITS, is_about, sets_the_limit
from db.models import Topic

PHONE_NUMBERS = "phone_numbers"

TOPICS = {
    Topic.food: "what to eat",
    Topic.activity: "how active to be",
    Topic.lifting: "lifting",
    Topic.showering: "washing or showering",
    Topic.driving: "driving",
    Topic.work: "going back to work",
    Topic.follow_up: "a follow-up visit",
}

# A draft is asked about the surgeon's limits instead of the other topics.
_TOPICS_WITHOUT_A_LIMIT = (Topic.food, Topic.activity)
# Their topic has another question of its own, so the key of the problem names the subject too.
_ONE_OF_SEVERAL_IN_ITS_TOPIC = {Subject.bathing, Subject.strenuous}


def check(guide: CheckedGuide) -> Iterator[Problem]:
    yield from _missing_topics(_TOPICS_WITHOUT_A_LIMIT if guide.is_drafted else TOPICS, guide)
    if guide.is_drafted:
        yield from _missing_limits(guide)
    yield from _missing_phone_numbers(guide)


def _missing_topics(topics: Iterable[Topic], guide: CheckedGuide) -> Iterator[Problem]:
    for topic in topics:
        if not any(_is_on(topic, line) for line in guide.lines if line.is_for_everyone):
            yield Problem(
                key=key_for(Kind.missing, topic),
                kind=Kind.missing,
                message=f"No line is about {TOPICS[topic]}.",
                needs=(Need.line,),
                missing=topic,
                passages=guide.passages_on(subjects_of_topic(topic)),
                suggested_lines=guide.suggested_lines(topic),
            )


def _is_on(topic: Topic, line: Line) -> bool:
    """Whether a line covers a topic. "Do not drive to the emergency room" isn't about driving."""
    named = [subject for subject in subjects_of_topic(topic) if mentions(subject, line.text)]
    is_on_something_else = named and not any(is_about(subject, line.text) for subject in named)
    return topic in line.topics and not is_on_something_else


def _missing_limits(guide: CheckedGuide) -> Iterator[Problem]:
    for subject, what in SURGEONS_LIMITS.items():
        if not any(_has_the_limit(subject, line) for line in guide.lines if line.is_for_everyone):
            topic = TOPIC_OF[subject]
            apart = (subject,) if subject in _ONE_OF_SEVERAL_IN_ITS_TOPIC else ()
            yield Problem(
                key=key_for(Kind.missing, topic, *apart),
                kind=Kind.missing,
                message=f"No line says {what}.",
                needs=(Need.line,),
                missing=topic,
                passages=guide.passages_on({subject}),
                suggested_lines=tuple(
                    line for line in guide.suggested_lines(topic) if mentions(subject, line.text)
                ),
            )


def _has_the_limit(subject: Subject, line: Line) -> bool:
    return TOPIC_OF[subject] in line.topics and sets_the_limit(subject, line.text)


def _missing_phone_numbers(guide: CheckedGuide) -> Iterator[Problem]:
    numbers = {"daytime": guide.daytime_phone, "after-hours": guide.after_hours_phone}
    absent = [name for name, number in numbers.items() if not (number or "").strip()]
    if absent:
        yield Problem(
            key=key_for(Kind.missing, PHONE_NUMBERS),
            kind=Kind.missing,
            message=f"The guide has no {' or '.join(absent)} phone number.",
            needs=(Need.phone,),
            missing=PHONE_NUMBERS,
        )
