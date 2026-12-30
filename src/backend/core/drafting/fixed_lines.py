"""The lines of every draft that the model may not decide.

- A limit has a blank, because only the surgeon can set it. No number from a source goes in.
- The core warning signs are the ones in core/checks/warning_signs.py, each in its right group.
- Medicines are up to the list that the patient was given.

This wording is ours, and a clinician has to confirm it before real use.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.blanks import BLANK
from core.checks.subjects import Subject
from core.checks.warning_signs import SIGNS
from db.models import ActionLevel, Topic


@dataclass(frozen=True)
class FixedLine:
    text: str
    topic: Topic
    action_level: ActionLevel = ActionLevel.none


# core/checks/number_boxes.py turns the blanks into boxes for a number.
LIMITS = tuple(
    FixedLine(text.replace("[ ]", BLANK), topic)
    for text, topic in (
        ("Don’t lift more than [ ] for [ ] after surgery.", Topic.lifting),
        ("Don’t drive for [ ] after surgery.", Topic.driving),
        ("You may shower [ ] after surgery.", Topic.showering),
        ("Don’t take a bath or swim for [ ] after surgery.", Topic.showering),
        ("You may go back to work [ ] after surgery.", Topic.work),
        (
            "Don’t play sports or do hard exercise for [ ] after surgery.",
            Topic.activity,
        ),
        ("Come back for your follow-up visit [ ] after surgery.", Topic.follow_up),
    )
)

_TEXT_FOR_SIGN = {
    Subject.chest_pain: "Call 911 if you have chest pain.",
    Subject.breathing: "Call 911 if you have trouble breathing.",
    Subject.leg: "Call us right away if you have new or worse pain or swelling in your leg.",
    Subject.bleeding: (
        "Call us right away if you have bleeding that soaks your bandage or doesn’t stop."
    ),
    Subject.fever: "Call us right away if you have a fever.",
    Subject.infection: (
        "Call us right away if your wound has pus, or gets more red, swollen or warm."
    ),
    Subject.nausea: "Call us right away if you keep throwing up.",
    Subject.worse_pain: "Call us right away if your pain gets worse instead of better.",
}
WARNING_SIGNS = tuple(
    FixedLine(_TEXT_FOR_SIGN[sign.subject], sign.topic, sign.level) for sign in SIGNS
)

MEDICINES = FixedLine("Follow the medicine list you were given.", Topic.medicines)

FIXED_LINES = (*WARNING_SIGNS, MEDICINES, *LIMITS)
