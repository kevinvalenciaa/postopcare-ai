"""Find the lines that send a patient to emergency care, in any wording.

A line that names emergency care counts, unless it surely sends nobody there. So a new wording is
under "Call 911", where a reviewer can move it, instead of missing from it.
"""

from __future__ import annotations

import re

from core.checks.medicines import names_a_medicine
from core.checks.warning_signs import names_a_sign
from core.one_rule import SYMPTOM
from core.opening_hours import says_only_opening_hours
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

_CREW_OR_PLACE = rf"(?:{_CREW}\b|emergency \w+|{_ER})"
_CARE = rf"(?:{_911}|{_CREW_OR_PLACE})"
# What sends nobody there must not reach into what does: "Take this list and go to the ER".
_SAME_STEP = (
    r"(?: (?!(?:call|dial|phone|go|get|seek|need|use|visit|see|head|ask|report|return|proceed"
    r"|home|and|but|or|then)\b)[\w'-]+)"
)
_FEW_WORDS = rf"{_SAME_STEP}{{0,4}}? "
_NO_REASON_FOLLOWS = r"(?!.*\b(?:if|when|whenever|for|in case)\b)"
# "Do not go to the ER by car" sends the patient there in another way.
_ANOTHER_WAY = (
    r"(?:alone|yourself|on your own|by (?:car|taxi|cab|bus|bike)|on foot"
    r"|in (?:an?|your|your own) (?:car|taxi|cab))"
)
# "If you go to the emergency room, bring this sheet" and "Do not call 911 for refills". "Do not go
# to the ER alone" and "Don't call 911 unless you have chest pain" do send someone.
_IF_YOU_ARE_THERE = (
    r"\b(?:if|when|whenever|before|after|once) you(?:'re|'ve)?"
    r"(?: (?:are|were|have|had|ever|do|get|end up|need to|have to))*"
    r" (?:go|went|gone|come|visit|visited|leave|left|been|seen|treated|taken|sent|in|at)"
    rf"{_FEW_WORDS}{_CREW_OR_PLACE}"
    rf"|^(?:please |always )?(?:bring|take|show|give) (?:it|this|these|a copy)"
    rf"{_SAME_STEP}*? {_CARE}{_NO_REASON_FOLLOWS}"
)
_NO_NEED = (
    r"\b(?:(?:do not|don't|never) (?:call|dial|phone|go|come|use|visit)"
    r"|(?:no need|not necessary|(?:do not|don't) (?:need|have)|need not)"
    r"(?: to (?:call|dial|phone|go|come|use|visit|be))?)"
    rf"{_FEW_WORDS}{_CARE}(?![^.]*\b(?:unless|except|without|until|{_ANOTHER_WAY})\b)"
)
_SENDS_NOBODY = re.compile(
    rf"{_IF_YOU_ARE_THERE}|{_NO_NEED}|\bnon-?emergenc(?:y|ies)\b"
    r"|\b(?:not|isn't|aren't|no|never) (?:(?:an?|medical|considered|usually) )*emergenc(?:y|ies)\b"
    r"|\bemergency (?:\w+ )?(?:contacts?|surger(?:y|ies)|operations?|procedures?|c-?sections?"
    r"|stops?|brak\w+|release|exits?|lights?|kits?|cord|refills?)\b"
    rf"|\b(?:keep|put|write|save|post){_FEW_WORDS}emergency (?:phone )?numbers?\b"
    r"|\b(?:our|office's|clinic's) (?:[\w-]+ )?emergency (?:line|number|phone)\b"
    r"|(?-i:\bED) (?:medicines?|medications?|meds|pills?|drugs?)\b",
    re.IGNORECASE,
)
# "Metformin ER" is a slow-release pill. "The pediatric ER" isn't.
_NAME_AND_ER = re.compile(
    rf"(?P<takes>\b(?:take|taking|continue|restart|resume|start|stop|hold|skip) (?:your )?)?"
    rf"\b(?P<name>(?!(?:the|an?|to|at|your|any)\b)[\w'-]+) {_ER}"
    r"(?P<dose>:? (?:[\d,.]+ ?(?:mg|mcg|milligrams?)|tablets?|pills?|capsules?)\b)?",
    re.IGNORECASE,
)
# "Bleeding that soaks a pad in an hour: hospital."
_REASON_AND_HOSPITAL = re.compile(
    r"(?P<reason>.+?)(?::| [-–—]) (?:(?:the|your|nearest|closest|local) )*hospital"
    r"(?: (?:now|right away|immediately|at once))?\W*",
    re.IGNORECASE,
)
_SYMPTOM = re.compile(rf"\b{SYMPTOM}\b", re.IGNORECASE)
# "Get medical help right away" doesn't say where. For an allergy with one of these signs, that is
# 911: a throat can swell shut within minutes.
_ALLERGY = re.compile(r"\ballerg\w+\b", re.IGNORECASE)
_SIGN_OF_A_SEVERE_ALLERGY = re.compile(
    r"\bshock\b|\bwheez\w+|\bfacial swelling\b"
    r"|\bswell\w*\b[^.;:]{0,30}\b(?:face|lips?|tongue|throat)\b"
    r"|\b(?:face|lips?|tongue|throat)\b[^.;:,]{0,20}\bswell\w*",
    re.IGNORECASE,
)
_GETS_MEDICAL_HELP = re.compile(
    r"\b(?:get|seek|need) (?:\w+ )?medical (?:help|care|attention)\b", re.IGNORECASE
)


def names_emergency_care(text: str) -> bool:
    """Whether a line has to be under "Call 911" until a reviewer moves it."""
    return _gets_help_for_a_severe_allergy(text) or any(
        _NAMES_IT.search(sentence) or _answers_a_symptom_with_the_hospital(sentence)
        for sentence in _sentences_about_care(text)
    )


def _gets_help_for_a_severe_allergy(text: str) -> bool:
    needed = (_ALLERGY, _SIGN_OF_A_SEVERE_ALLERGY, _GETS_MEDICAL_HELP)
    return all(words.search(text) for words in needed)


def _answers_a_symptom_with_the_hospital(sentence: str) -> bool:
    parts = _REASON_AND_HOSPITAL.fullmatch(sentence)
    if parts is None:
        return False
    return names_a_sign(parts["reason"]) or _SYMPTOM.search(parts["reason"]) is not None


def sends_to_emergency_care(text: str) -> bool:
    """Whether the words clearly send the patient there, so that no reviewer can move the line."""
    return any(_SENDS_THERE.search(sentence) for sentence in _sentences_about_care(text))


def _sentences_about_care(text: str) -> list[str]:
    """Each sentence without the words that surely send nobody to emergency care."""
    if says_only_opening_hours(text):
        return []
    plain = (" ".join(sentence.split()) for sentence in sentences(straight_quotes(text)))
    return [_SENDS_NOBODY.sub("_", _without_pills(sentence)) for sentence in plain]


def _without_pills(sentence: str) -> str:
    return _NAME_AND_ER.sub(lambda match: "_" if _is_a_pill(match) else match[0], sentence)


def _is_a_pill(match: re.Match) -> bool:
    return bool(match["takes"] or match["dose"]) or names_a_medicine(match["name"])
