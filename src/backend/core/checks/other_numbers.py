"""A phone number in a line that is neither of the clinic's two.

"Get help" shows such a line beside both numbers, so a patient could see three. That can be right,
since a pharmacy or a nurse line has its own number. The clinician decides.
"""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple

from core.checks.findings import Kind, Need, Problem, key_for
from core.checks.guide import CheckedGuide, Line

_DASH = r"[-‐‑–.]"
_BETWEEN = rf" ?(?:{_DASH}|/)? ?"
_AREA_CODE = r"(?:\([2-9]\d\d\)|[2-9]\d\d)"
_WITH_AN_AREA_CODE = rf"(?:\+?1{_BETWEEN})?{_AREA_CODE}{_BETWEEN}[2-9]\d\d{_BETWEEN}\d{{4}}"
# "500-1000 mg" is an amount.
_ENDS = r"(?![\d-]|\s*(?:mg|mcg|ml|units?|steps?|calories)\b)"
_NUMBER = rf"(?<![\d-])(?:{_WITH_AN_AREA_CODE}|[2-9]\d\d{_DASH}\d{{4}}){_ENDS}"
# Without a dash, seven digits can be part of an address, unless the line says to call them.
_TO_CALL = rf"\b(?:call|phone|dial|text)\b[^\d.;\n]*(?P<to_call>[2-9]\d\d ?\d{{4}}){_ENDS}"
# "GO-NURSE" stands for seven digits. A phone ignores the last letter of "CONTACTS".
_NO_DIGITS_ALONE = rf"(?!\d{{4}}|(?:\d{_DASH}?){{7}})"
_SEVEN_KEYS = rf"{_NO_DIGITS_ALONE}(?:[a-z\d]{_DASH}?){{6}}[a-z\d][a-z]*\b"
_SEVEN_CAPITALS = rf"(?-i:{_NO_DIGITS_ALONE}(?:[A-Z\d](?:{_DASH}| )?){{6}}[A-Z\d][A-Z]*\b)"
# "800-CALORIE MEALS" are amounts.
_NO_UNIT = r"(?!(?:mc?g|ml|units?|steps?|feet|foot|miles?|grams?|calories?|milli\w+|micro\w+)\b)"
_TOLL_FREE = r"8(?:00|88|77|66|55|44|33|22)"
_OPENS_WITH_CAPITALS = (
    rf"(?:\+?1{_BETWEEN}{_AREA_CODE}{_BETWEEN}|\([2-9]\d\d\){_BETWEEN}|{_TOLL_FREE}{_DASH}"
    rf"|[2-9]\d\d{_DASH}(?=[2-9]\d\d{_DASH}))"
)
_WITH_LETTERS = (
    rf"(?<![\w-])(?:1{_DASH}{_AREA_CODE}{_DASH}{_NO_UNIT}{_SEVEN_KEYS}"
    rf"|{_OPENS_WITH_CAPITALS}{_NO_UNIT}{_SEVEN_CAPITALS})"
)
_NO_HOURS = rf"(?![2-9][03]0{_DASH}(?:noon|midnight)\b)"  # "Call us between 700-Midnight."
_LETTERS_TO_CALL = (
    rf"\b(?:call|phone|dial|text)\b[^\d.;\n]*{_NO_HOURS}(?P<letters_to_call>"
    rf"[2-9]\d\d{_DASH}{_NO_UNIT}(?:{_SEVEN_KEYS}|(?-i:[A-Z]{{4,6}})\b))"
)
# Nobody calls a fax, so its number is matched without a name.
_PHONE_NUMBER = re.compile(
    rf"\bfax\b[^\d.;\n]*(?:{_NUMBER}|{_WITH_LETTERS})|(?P<number>{_NUMBER})|{_TO_CALL}"
    rf"|(?P<with_letters>{_WITH_LETTERS})|{_LETTERS_TO_CALL}",
    re.IGNORECASE,
)

# Behind a label, such as "Nurse line:", less has to look like a phone number.
_IN_BRACKETS = r"(?: \((?!fax\b)[^()\d]*\))?"
_NAMES_A_PHONE = (
    r"\b(?:call|phone|telephone|tel|dial|text|(?:reach|contact) (?:us|(?:our|the|your) \w+)"
    r"|(?:our|clinic|office) number"
    r"|(?:nurses?|help|hot|advice|care|crisis|emergency|information|triage)[- ]?line)\b"
)
_WHO_ANSWERS = (
    r"\b(?:nurses?|doctor|surgeon|office|clinic|hospital|pharmacy|days?|daytime|nights?|weekends?"
    r"|after[- ]hours|emergenc(?:y|ies)|appointments?|scheduling|questions|contact|number"
    r"|front desk|billing|switchboard|operator|clinic line|cast room|therapy)"
)
_NAMES_WHO_ANSWERS = rf"{_WHO_ANSWERS}{_IN_BRACKETS} ?[:?] ?"
_NAMES_SOMETHING_ELSE = (  # "Account number:", unlike "Cast room:" and "Case manager:"
    r"\b(?:(?<!cast )(?<!emergency )(?<!recovery )rooms?|suite|unit|floor|building|bed|box"
    r"|address|zip|id|account|acct|member|patient|policy|group|claim|invoice|case|chart|record"
    r"|reference|ref|order|item|lot|model|serial|version|form|booklet|leaflet|handout|document"
    r"|page|code|pin|password|passcode|extension|ext|mrn|ndc|npi|license|badge|ticket|locker"
    r"|implant|device"
    r"|hours|open|time|date|size|goal|limit|diet|dose|weight|calories|steps"
    r"|(?:confirmation|booking|tracking|part|product|catalog|prescription|rx|visit|study|bill|tax)"
    r"(?= (?:number|no|code)\b))"
    rf"(?: (?:numbers?|no|code))?{_IN_BRACKETS} ?[:#]? ?"
)
_UP_TO_IT = r"(?:(?!\bfax\b)[^\d.;\n]){0,60}"
_RIGHT_BEFORE_IT = (
    rf"(?: (?:us|numbers?|(?:our|the) \w+(?: line)?))?{_IN_BRACKETS}(?: (?:at|is))?:? ?"
)
_THREE_DIGITS = r"(?!(?:[2-9]11|988)\b)[2-9]\d\d"  # "CALL 911 FOR HELP"
_NOTHING_ELSE = (  # "Office: 800 MAIN STREET" and "300-West Building"
    r"(?!(?:north|south|east|west|main|center|floor|level"
    r"|(?:pounds?|dollars?|minutes?|hours?|meters?|yards?|noon|midnight)\b)"
    r"|[a-z ]*\b(?:street|st|avenue|ave|road|rd|drive|dr|lane|boulevard|blvd|way|highway|parkway"
    r"|building|tower|wing|floor)\b)"
)
_NO_SENTENCE = (  # "WEEKENDS: 800 TO NOON" and "CALL 402 IF YOU ARE LATE"
    r"(?!(?:to|until|till|and|or|if|from|for|when|before|after|at|in|on|is|are|by|with)\b)"
)
_FOUR_TO_SIX_LETTERS = r"(?-i:[A-Z](?:[A-Z]{3,5}|[a-z]{3,5}))\b"
_WITH_A_DASH = (
    rf"(?:\([2-9]\d\d\) ?|{_THREE_DIGITS}{_DASH}){_NO_UNIT}{_NOTHING_ELSE}"
    rf"(?:{_SEVEN_KEYS}|{_FOUR_TO_SIX_LETTERS})"
)
_WITH_SPACES = rf" {_NO_UNIT}{_NOTHING_ELSE}{_NO_SENTENCE}{_SEVEN_CAPITALS}"
_ONLY_DIGITS = rf"[2-9]\d\d ?\d{{4}}{_ENDS}(?! (?-i:[A-Z]))"  # unlike "300 4500 Main Street"
# Matched without a name too, but "Fax or phone: 402-GO-NURSE" is a number to call.
_NOT_TO_CALL = (
    rf"(?:\bfax\b(?:(?!{_NAMES_A_PHONE})[^\d.,;\n]){{0,60}}|{_NAMES_SOMETHING_ELSE})"
    rf"(?:{_WITH_A_DASH}|{_ONLY_DIGITS}|{_THREE_DIGITS}{_WITH_SPACES})"
)
_BEHIND_A_LABEL = re.compile(
    rf"{_NOT_TO_CALL}"
    rf"|(?:{_NAMES_A_PHONE}{_UP_TO_IT}|{_NAMES_WHO_ANSWERS})(?P<number>{_WITH_A_DASH}|{_ONLY_DIGITS})"
    rf"|{_NAMES_A_PHONE}{_RIGHT_BEFORE_IT}(?P<with_spaces>{_THREE_DIGITS}{_WITH_SPACES})"
    rf"|{_NAMES_WHO_ANSWERS}(?P<toll_free>{_TOLL_FREE}{_WITH_SPACES})",
    re.IGNORECASE,
)
# With any other label, the number has to stand alone and can't be what "300-Regular" may be.
_HOURS = r"(?![2-9][0-5]0 [12]\d[0-5]0\b)"  # "800 1700"
_CLEARLY_A_NUMBER = (
    rf"(?:(?:\([2-9]\d\d\) ?|{_THREE_DIGITS}{_DASH}){_NO_UNIT}{_NOTHING_ELSE}"
    rf"(?=(?-i:[A-Z\d]+\b)|[a-z\d]+{_DASH}){_SEVEN_KEYS}"
    rf"|{_HOURS}{_ONLY_DIGITS}|{_TOLL_FREE}{_WITH_SPACES})"
)
_A_LABEL_AND_A_NUMBER = re.compile(
    r"\W*(?:(?!.*\bfax\b)[^:\d]{2,40}:"
    rf"|(?:(?:our|the|your) )?(?:\w+ )?{_WHO_ANSWERS}{_IN_BRACKETS})"
    rf" ?(?P<number>{_CLEARLY_A_NUMBER})\W*",
    re.IGNORECASE,
)
_KEYPAD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "22233344455566677778889999")
_EXTENSION = re.compile(r"(?:ext|x|#).*", re.IGNORECASE)

_WITH_AREA_CODE = 10
_WITHOUT_AREA_CODE = 7
_POISON_CONTROL = "8002221222"


class _Mention(NamedTuple):
    line: Line
    sentence: str
    number: str  # as written
    readings: tuple[str, ...]  # "555-CARDIAC" can be 555-227-3422 or 555-2273


def check(guide: CheckedGuide) -> Iterator[Problem]:
    clinic_numbers = [
        _digits(phone or "") for phone in (guide.daytime_phone, guide.after_hours_phone)
    ]
    if not all(clinic_numbers):
        return  # that is already a problem, and the number in the line may be the one to fill in
    known = [*clinic_numbers, _POISON_CONTROL]
    others = [
        mention
        for mention in _mentions(guide)
        if not any(_can_be(mention, number) for number in known)
    ]
    for number, mentions in _by_number(others).items():
        yield Problem(
            key=key_for(Kind.other_number, number),
            kind=Kind.other_number,
            message=_message(mentions),
            needs=(Need.number_to_call,),
            lines=tuple(dict.fromkeys(mention.line.statement for mention in mentions)),
        )


def _mentions(guide: CheckedGuide) -> Iterator[_Mention]:
    for line in guide.lines:
        for sentence in line.sentences:
            for match in _PHONE_NUMBER.finditer(sentence):
                if number := match["number"] or match["to_call"]:
                    yield _Mention(line, sentence, number, (_digits(number),))
                elif name := match["with_letters"]:
                    yield _Mention(line, sentence, name, (_digits_on_keypad(name),))
                elif name := match["letters_to_call"]:
                    yield _Mention(line, sentence, name, _with_and_without_area_code(name))
            for number in _numbers_behind_labels(sentence):
                yield _Mention(line, sentence, number, _with_and_without_area_code(number))


def _numbers_behind_labels(sentence: str) -> Iterator[str]:
    """ "402-GO-NURSE" in "Nurse line: 402-GO-NURSE", without what is a number anywhere."""
    rest = _PHONE_NUMBER.sub(" ", sentence)
    matches = list(_BEHIND_A_LABEL.finditer(rest))
    for match in matches:
        if number := match["number"] or match["with_spaces"] or match["toll_free"]:
            yield number
    if not matches and (match := _A_LABEL_AND_A_NUMBER.fullmatch(rest)):
        yield match["number"]


def _by_number(mentions: list[_Mention]) -> dict[str, list[_Mention]]:
    """Group "555-0142" with "(402) 555-0142", but not that one with "(712) 555-0142"."""
    numbers = sorted((m.readings for m in mentions), key=_clearest_first)
    groups: dict[str, list[_Mention]] = {}
    for mention in mentions:
        same = next(number for number, *_ in numbers if _can_be(mention, number))
        groups.setdefault(same, []).append(mention)
    return groups


def _clearest_first(readings: tuple[str, ...]) -> tuple[int, int]:
    """Numbers with one reading come first, and among them those with an area code."""
    return len(readings), -len(readings[0])


def _digits(phone: str) -> str:
    """The digits to compare, without an extension or the 1 in front of an area code."""
    digits = re.sub(r"\D", "", _EXTENSION.sub("", phone))
    return digits.removeprefix("1") if len(digits) > _WITH_AREA_CODE else digits


def _digits_on_keypad(name: str) -> str:
    """8004668773 for "1-800-GO-NURSE"."""
    digits = re.sub(r"\D", "", name.upper().translate(_KEYPAD)).removeprefix("1")
    has_area_code = len(digits) >= _WITH_AREA_CODE
    return digits[: _WITH_AREA_CODE if has_area_code else _WITHOUT_AREA_CODE]


def _with_and_without_area_code(name: str) -> tuple[str, ...]:
    """The 402 of "402-GO-NURSE" is an area code. The 555 of "555-CARDIAC" need not be one."""
    digits = _digits_on_keypad(name)
    return tuple(dict.fromkeys((digits, digits[:_WITHOUT_AREA_CODE])))


def _can_be(mention: _Mention, number: str) -> bool:
    return any(_is_same_number(digits, number) for digits in mention.readings)


def _is_same_number(one: str, other: str) -> bool:
    """Whether two numbers are the same, though one may lack its area code."""
    if _WITHOUT_AREA_CODE in (len(one), len(other)):
        return one[-_WITHOUT_AREA_CODE:] == other[-_WITHOUT_AREA_CODE:]
    return one == other


def _message(mentions: list[_Mention]) -> str:
    first = mentions[0]
    lines = {mention.line for mention in mentions}
    opening = f"“{first.sentence}” gives" if len(lines) == 1 else f"{len(lines)} lines give"
    return f"{opening} {first.number}, which isn’t the daytime or the after-hours number."
