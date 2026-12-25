"""The topics every guide needs that have no warning sign, and the two phone numbers.

Topics with a warning sign are checked in warning_signs.py, so that one gap is one problem.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for
from core.checks.guide import CheckedGuide
from core.checks.subjects import TOPIC_OF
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


def check(guide: CheckedGuide) -> Iterator[Problem]:
    covered = {topic for line in guide.lines if line.is_for_everyone for topic in line.topics}
    for topic, name in TOPICS.items():
        if topic not in covered:
            subjects = [subject for subject, its_topic in TOPIC_OF.items() if its_topic is topic]
            yield Problem(
                key=key_for(Kind.missing, topic),
                kind=Kind.missing,
                message=f"No line is about {name}.",
                needs=(Need.line,),
                missing=topic,
                passages=guide.passages_on(subjects),
                suggested_lines=guide.suggested_lines(topic),
            )
    yield from _missing_phone_numbers(guide)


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
