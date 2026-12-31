"""Lists of symptoms below a heading that only looks like a ban.

"Some pain is expected. These are normal:" above "Bruising" and "Stop and rest if you:" above "Feel
dizzy" say what they mean. No list has every sign of danger or every piece of advice that could
stand there, so an item counts only if it is known to be a harmless symptom.
"""

from __future__ import annotations

import re
from typing import Sequence

from core.harmless_words import has_only_harmless_words
from core.wording import straight_quotes

_SAYS_THEY_ARE_NORMAL = re.compile(
    r"(?:.*\.\s+)?(?:(?:all\s+of\s+)?these|the\s+following)\s+(?:(?:symptoms|feelings|changes|things)"
    r"\s+)?are\s+(?:all\s+)?(?:normal|common|expected)\b",
    re.IGNORECASE,
)
_RESTS_WHEN_NEEDED = re.compile(  # unlike "Stop if you", which doesn't say what to stop
    r"(?:(?:stop|pause),?\s+(?:and\s+)?)?(?:rest|sit\s+down|lie\s+down|slow\s+down"
    r"|take\s+a\s+(?:break|rest))\s+(?:if|when)\s+you"
    r"(?:'re|\s+(?:are|feel|get|have|notice))?(?:\s+any\s+of\s+(?:these|the\s+following))?\W*",
    re.IGNORECASE,
)

_MILD = r"(?:mild|slight|minor|some|a\s+(?:little|bit(?:\s+of)?))"
# Whole symptoms, not single words: "swelling" and "a sore throat" are harmless, and "throat
# swelling" isn't. Signs of an overdose, an allergy or a stroke are missing: "sleepy", "itching",
# "weakness", "numb".
_SYMPTOM = (
    r"(?:bruis(?:es|ing)|swelling|sore(?:ness)?|sore\s+(?:throat|muscles)|stiff(?:ness)?"
    r"|tired(?:ness)?|weak|dizz(?:y|iness)|light-?headed(?:ness)?|gas|bloat(?:ed|ing)"
    r"|hoarse(?:ness)?|hoarse\s+voice|dry\s+mouth)"
)
_HARMLESS_IF_MILD = r"(?:pain|discomfort|cramps|cramping)"
_ONE = rf"(?:(?:a\s+)?(?:{_MILD}\s+)?{_SYMPTOM}|{_MILD}\s+{_HARMLESS_IF_MILD})"
_ONLY_HARMLESS = re.compile(
    rf"(?:you\s+)?(?:(?:feel|feeling|are|get|have)\s+)?{_ONE}(?:(?:,|,?\s+(?:and|or))\s+{_ONE})*"
    r"[\s.,;]*",
    re.IGNORECASE,
)


def lists_only_symptoms(heading: str, items: Sequence[str]) -> bool:
    return _is_about_symptoms(straight_quotes(heading)) and all(map(_is_harmless, items))


def _is_about_symptoms(heading: str) -> bool:
    says_they_are_normal = _SAYS_THEY_ARE_NORMAL.match(heading) is not None
    is_harmless = says_they_are_normal and has_only_harmless_words(heading)
    return is_harmless or _RESTS_WHEN_NEEDED.fullmatch(heading) is not None


def _is_harmless(item: str) -> bool:
    return _ONLY_HARMLESS.fullmatch(item) is not None
