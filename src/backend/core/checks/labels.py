"""Tell what a line with a heading sets a limit on.

"Bathing: You may shower after 2 days" is about showering. "Driving: not for 2 weeks" names
nothing after its heading, so the heading says what it is about.
"""

from __future__ import annotations

import re
from typing import Collection

from core.checks.subjects import Subject, mentions
from core.sides import side_of_heading

# "Bathing:" at the start, or after another part, as in "Baths: 2 weeks, showers: 2 days".
_LABEL = re.compile(r"(?:^|(?<=[:;,.]\s))[^\d:;.?!]{1,60}:\s")
# "Driving: not until your visit in 2 weeks" only mentions the visit to say when.
_ONLY_SAYS_WHEN = re.compile(
    r"\b(?:with|without)\b[^,.;]*"
    r"|\b(?:until|once|while|unless|if|when|after|before)\s+(?:you|your|the|an?|all|any|our|we|it)\b"
    r"[^,.;\d]*",
    re.IGNORECASE,
)
_GOES_ON = re.compile(r"(?:then|after\s+(?:that|this)|afterwards?)\b", re.IGNORECASE)


def without_labels(sentence: str, subjects: Collection[Subject], next_sentence: str = "") -> str:
    """The sentence with a label blanked out if what comes after it names one of the subjects.

    "Do not:" is no such label. The length stays the same, so that positions hold.
    """
    labels = [label for label in _LABEL.finditer(sentence) if side_of_heading(label[0]) is None]
    ends = [label.start() for label in labels[1:]] + [len(sentence)]
    for label, end in zip(labels, ends):
        named = _named_in(sentence[label.end() : end], subjects)
        if named or _goes_on_to_another(label[0], next_sentence, subjects):
            blank = " " * len(label[0])
            sentence = sentence[: label.start()] + blank + sentence[label.end() :]
    return sentence


def _goes_on_to_another(label: str, next_sentence: str, subjects: Collection[Subject]) -> bool:
    """ "Bathing: Wait 2 days. Then you may shower." """
    if not _GOES_ON.match(next_sentence):
        return False
    return bool(_named_in(next_sentence, subjects) - _named_in(label, subjects))


def _named_in(text: str, subjects: Collection[Subject]) -> set[Subject]:
    said = _ONLY_SAYS_WHEN.sub("", text)
    return {subject for subject in subjects if mentions(subject, said)}
