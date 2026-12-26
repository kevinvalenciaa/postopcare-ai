"""Find the lines that send a patient to emergency care, in any wording.

A line that names emergency care counts, unless it surely sends nobody there. So a new wording is
under "Call 911", where a reviewer can move it, instead of missing from it.
"""

from __future__ import annotations

import re

from core.one_rule import mentions_a_medicine
from core.wording import sentences, straight_quotes

_911 = r"(?:\b(?:911|9-1-1|9 1 1)\b|\bnine[- ]one[- ]one\b)"
_CREW = r"(?:ambulances?|paramedics?|EMS|EMTs?)"
_ER = r"(?-i:\bER\b|\bED\b|\bE\.[RD]\.)"
_PLACE = rf"(?:emergency (?:room|department|dept|care|center|services?)\b|{_ER})"
_NAMES_IT = re.compile(
    rf"{_911}|\b{_CREW}\b|\bemergenc(?:y|ies)\b|\blife-?threatening\b|{_ER}", re.IGNORECASE
)
_SENDS_THERE = re.compile(
    rf"{_911}|\b(?:call|phone|dial|get)(?:ing)? (?:for )?(?:the |an? )?(?:{_CREW}\b|{_PLACE})"
    r"|\b(?:go|get|come|head|return|report|proceed|visit|seek|need|seen|taken"
    rf"|(?:take|drive|bring) \w+)\b[^.;:]{{0,40}}?{_PLACE}"
    r"|\b(?:get|seek|need) (?:\w+ )?emergency (?:help|care|treatment|attention)\b",
    re.IGNORECASE,
)

_CARE = rf"(?:{_911}|{_CREW}\b|emergency \w+|{_ER})"
_FEW_WORDS = r"(?: (?!(?:call|go|home|and|but|or)\b)[\w'-]+){0,4}? "
# "If you go to the emergency room, bring this sheet" and "Do not call 911 for refills". "Do not go
# to the ER alone" and "Don't call 911 unless you have chest pain" do send someone.
_IF_YOU_ARE_THERE = (
    r"\b(?:if|when|whenever|before|after|once) you(?:'re|'ve)?"
    r"(?: (?:are|were|have|had|ever|do|get|end up|need to|have to))*"
    r" (?:go|went|gone|come|visit|leave|left|been|seen|treated|taken|sent|in|at)"
    rf"{_FEW_WORDS}{_CARE}"
    rf"|\b(?:bring|take|show|give) (?:it|this|these|a copy)\b[^.,;:]*?{_CARE}"
)
_NO_NEED = (
    r"\b(?:(?:do not|don't|never) (?:call|dial|phone|go|come|use|visit)"
    r"|(?:no need|not necessary|(?:do not|don't) (?:need|have)|need not)"
    r"(?: to (?:call|dial|phone|go|come|use|visit|be))?)"
    rf"{_FEW_WORDS}{_CARE}(?![^.]*\b(?:unless|except|alone|yourself|on your own|without|until)\b)"
)
_SENDS_NOBODY = re.compile(
    rf"{_IF_YOU_ARE_THERE}|{_NO_NEED}|\bnon-?emergenc(?:y|ies)\b"
    r"|\b(?:not|isn't|aren't|no|never) (?:(?:an?|medical|considered|usually) )*emergenc(?:y|ies)\b"
    r"|\bemergency (?:\w+ )?(?:contacts?|surger(?:y|ies)|operations?|procedures?|c-?sections?"
    r"|stops?|brak\w+|release|exits?|lights?|kits?|cord|refills?)\b"
    r"|\b(?:keep|put|write|save|post)\b[^.,;:]* emergency (?:phone )?numbers?\b"
    r"|\b(?:our|office's|clinic's) (?:[\w-]+ )?emergency (?:line|number|phone)\b"
    r"|(?-i:\bED) (?:medicines?|medications?|meds|pills?|drugs?)\b",
    re.IGNORECASE,
)
# "Metformin ER" is a slow-release pill.
_ER_AFTER_A_WORD = re.compile(rf"\b(?P<word>[\w'-]+) {_ER}")
_LEADS_TO_A_PLACE = frozenset(
    "the an a to in at or and any your nearest closest local hospital hospital's visit".split()
)


def names_emergency_care(text: str) -> bool:
    """Whether a line has to be under "Call 911" until a reviewer moves it."""
    return any(_NAMES_IT.search(sentence) for sentence in _sentences_about_care(text))


def sends_to_emergency_care(text: str) -> bool:
    """Whether the words clearly send the patient there, so that no reviewer can move the line."""
    return any(_SENDS_THERE.search(sentence) for sentence in _sentences_about_care(text))


def _sentences_about_care(text: str) -> list[str]:
    """Each sentence without the words that surely send nobody to emergency care."""
    plain = (" ".join(sentence.split()) for sentence in sentences(straight_quotes(text)))
    return [_SENDS_NOBODY.sub("_", _without_pills(sentence)) for sentence in plain]


def _without_pills(sentence: str) -> str:
    if not mentions_a_medicine(sentence):
        return sentence
    return _ER_AFTER_A_WORD.sub(
        lambda match: match[0] if match["word"].lower() in _LEADS_TO_A_PLACE else "_", sentence
    )
