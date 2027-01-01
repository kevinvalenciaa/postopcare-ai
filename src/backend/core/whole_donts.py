"""Tell a "don't" that fills an instruction from one that goes on to a step.

"Do not drive, lift or swim" is one don't. "Do not smoke, drink 8 glasses of water a day" is not.
core/dont_parts.py reads each part behind a comma, an "and" or a bracket. This finds the parts.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional

from core.blanks import blanks
from core.dont_parts import Part, gives_an_order, read_part
from core.dont_words import (
    DOING_SOMETHING,
    HOW_OFTEN,
    NEVER_ASKED,
    NEXT_CLAUSE,
    SAYS_WHEN_OR_WHY,
    SO_THAT,
    SOMEONE_MUST,
    THING,
    THINGS,
)
from core.headings import ACTIVITY_VERBS
from core.introductions import CROSSES, LEAD_IN, STEP
from core.next_rows import rows_in
from core.wording import split_dont

# A capital can also begin a step that lost its full stop: "Do not smoke, Hydrate". So a name
# counts only in brackets, or where a list of medicines goes on: "alcohol, Xanax and driving".
_NAME = rf"(?!{STEP}|{THING}\b|\w+ing\b)(?-i:[A-Z][\w-]+(?:\s+[A-Z][\w-]*)*)"
_MEDICINE = rf"(?:(?-i:{THING})|{_NAME})"
_ENDS_HERE = r"(?=\W*$|\s+(?:for|until|unless|while|when|if|without)\b)"
_NAMES_IN_A_LIST = re.compile(
    rf"(?:^|(?<=\s)){_MEDICINE}(?:(?:(?:,\s*{_NAME})+,?)?\s+and\s+{_NAME}{_ENDS_HERE}"
    rf"|(?:,\s*{_NAME})+(?=,|\s+and\s))"
    rf"|(?<=^take\s)(?:any\s+)?{_MEDICINE}(?:,\s*{_NAME})+{_ENDS_HERE}",
    re.IGNORECASE,
)
_HARM = r"(?:falls|falling|hits|tackles|injur(?:y|ies)|infections?|bleeding|blood\s+clots)"
_LIST_OF_RISKS = re.compile(
    rf"(?<=\brisk\sof\s){_HARM}(?:,\s*{_HARM})*,?\s+and\s+{_HARM}(?=\W*$|,)", re.IGNORECASE
)
_ONLY_NAMES = re.compile(
    rf"{_MEDICINE}(?:(?:,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+){_MEDICINE})*", re.IGNORECASE
)
# The last "or" in "drive, lift or swim" makes all of it one don't. "Sip water or juice" can still
# be a step, so several words count only if none of them starts one, or if "or" or the next verb
# shows that they belong to a list.
_ITEM = (
    rf"(?=\S)(?!{SAYS_WHEN_OR_WHY}|(?:for|after|before|if|when)\b)"
    r"(?!(?:please\s+)?(?:call|contact|page|phone)\s+(?:911|our|the|us|your)\b)"
    rf"(?:(?!{HOW_OFTEN}|\d(?!\d*\s*(?:degrees|pounds|lbs?)\b)|\bor\b)[^,])+?"
)
_NO_STEP = rf"(?!{STEP}|(?:sip|hydrate|gargle|prop|switch|choose|relax|breathe|do\s+your)\b)"
_BANNED_VERB = (
    rf"(?:{ACTIVITY_VERBS}|chew|spit|blow|rub|scratch|sneeze|sign|shave|douche|ride"
    r"|wear\s+(?:tight|contact|high|makeup|jewelry))\b"
)
_WORD = rf"(?:{NEVER_ASKED}|{THINGS}|[\w'-]+(?=\s*,|\s+or\b))"
_LAST_ITEM = (
    rf"(?!{SAYS_WHEN_OR_WHY}|(?:for|after|before|if|when|at|you|it)\b)(?![^,]*{HOW_OFTEN})"
    rf"(?!(?:(?!{NEXT_CLAUSE}).)*\b(?:is|are)\s+(?:ok|okay|fine|safe|allowed|best|better)\b)"
)
_OR_LIST = re.compile(
    rf",\s*(?:{_ITEM}(?:,\s*{_ITEM})*(?:\s*,\s*or\s+|\s+or\s+(?={_BANNED_VERB}|{DOING_SOMETHING}))"
    rf"|{_WORD}(?:,\s*{_WORD})*\s+or\s+"
    rf"|{_NO_STEP}{_ITEM}(?:,\s*{_NO_STEP}{_ITEM})*\s*,?\s+or\s+{_NO_STEP}){_LAST_ITEM}",
    re.IGNORECASE,
)

_OR_SOMEONE_MUST = re.compile(rf"\bor\s+{SOMEONE_MUST}", re.IGNORECASE)
_BY_DOING = re.compile(r"\bby\s+\w+ing\b", re.IGNORECASE)

# What stands between two parts: "gum, fish oil", "golf/tennis", "salt & sugar", "beer plus wine"
_ALSO = (
    r"(?:and|plus|also|(?<!\buntil\s)(?<!\bbefore\s)then"
    rf"|(?<!\bsay\s)(?<!\bsays\s)(?<!\bdo\s)(?!{SO_THAT})so)"
)
_SLASH = r"(?<=[a-z])(?:/(?=[a-z])|\s[/+]\s(?=(?-i:[a-z])))"
_SIGN = rf"(?:[()\[\]]|,(?!\d{{3}}\b)|(?<!\w)&|&(?!\w)|{_SLASH}|\.\.+|…)"
# "Do not lift so you can heal", unlike "do not drive so take a cab" and "..., so you can walk"
_TO_THIS_END = (
    r"so\s+(?:you|we|it|they|the|your)\b(?!\s+(?:\w+\s+)?(?:should|must|needs?|ha(?:s|ve))\b)"
)
_JOINT = re.compile(
    rf"\s*{_SIGN}\s*(?:(?:{_ALSO}|just|please)\s+)*"
    rf"|\s+(?!{_TO_THIS_END}){_ALSO}\s+(?:(?:{_ALSO}|just|please)\s+)*",
    re.IGNORECASE,
)
_MEANS_OR = re.compile(r"\s*[/+]\s*")  # "golf/tennis" and "push / pull"
# "No solid food for 24 hours, then toast" and "Avoid baths, just take showers"
_TURNS_AROUND = re.compile(r"\b(?:then|just)\b", re.IGNORECASE)
_ASIDE = re.compile(r"\s*[(\[]([^()\[\]]*)[)\]]")
_AND_OR = re.compile(r"\band/or\b", re.IGNORECASE)
_CROSS_BEHIND = re.compile(rf"\s*[{CROSSES}]\ufe0f?\W*$")
_A_WORD = re.compile(r"\w")
_WITH = re.compile(r"\bw/\s*", re.IGNORECASE)
_X_TIMES = re.compile(r"\sx\s(?=\d)", re.IGNORECASE)  # "None x 2 weeks"

# "Stay out of bed" and "Keep your arm out of the sling" name none of these.
_BAD_FOR_A_WOUND = (
    r"(?:(?:the|any|a|direct|hot|swimming)\s+)*(?:sun(?:light|shine)?|water|(?:bath)?tubs?|baths?"
    r"|showers?|spray|pools?|lakes?|rivers?|ocean|sea|saunas?)\b"
)
_KEEP_AWAY = (
    r"(?:(?:you\s+(?:should|must|need\s+to|have\s+to)|try\s+to)\s+)?"
    r"(?:stay\s+away\s+from\s+(?=\w)"
    r"|(?:stay|keep(?:\s+(?:it|them|(?:your|the)(?:\s+(?!(?:and|or)\b)\w+){1,5}))?)"
    rf"\s+(?:out\s+of|away\s+from)\s+{_BAD_FOR_A_WOUND}"
    rf"(?:(?:,\s*|\s+)(?:(?:and|or)\s+)?{_BAD_FOR_A_WOUND})*"
    r"(?=\W*$|\s+(?:for|until|while|when|if|unless|during|after|as)\b))"
)
_KEEPS_AWAY = re.compile(rf"{LEAD_IN}{_KEEP_AWAY}", re.IGNORECASE)
_OR = re.compile(r",?\s+or\s+", re.IGNORECASE)
_AND_KEEPS_AWAY = re.compile(rf"(?:,\s+(?:and\s+)?|\s+and\s+)(?={_KEEP_AWAY})", re.IGNORECASE)


class _Dont(NamedTuple):
    opening: str  # "Do not ", or all of "Stay out of the pool"
    rest: str


def is_only_a_dont(instruction: str) -> bool:
    """Whether an instruction is a "don't" that gives no order of its own beside it."""
    dont = _dont_in(instruction)
    return dont is not None and Part.step not in _parts_behind(dont)


def only_keeps_away(instruction: str) -> bool:
    """ "Stay out of the sun", and "do not smoke, and stay away from people who do"."""
    donts = _donts_that_keep_away(instruction)
    return bool(donts) and not any(Part.step in _parts_behind(dont) for dont in donts)


def may_add_a_step(instruction: str) -> bool:
    """Whether a part of a "don't" could be one more, or something to do."""
    dont = _dont_in(instruction)
    donts = [dont] if dont else _donts_that_keep_away(instruction)
    return any(Part.unclear in _parts_behind(dont) for dont in donts)


def _dont_in(instruction: str) -> Optional[_Dont]:
    parts = split_dont(instruction)
    return _Dont(*parts) if parts else None


def _donts_that_keep_away(instruction: str) -> list[_Dont]:
    if dont := _keep_away_in(instruction):
        return [dont]
    first, *others = _AND_KEEPS_AWAY.split(instruction)
    donts = [_dont_in(first), *map(_keep_away_in, others)]
    return [dont for dont in donts if dont] if others and all(donts) else []


def _keep_away_in(instruction: str) -> Optional[_Dont]:
    opening = _KEEPS_AWAY.match(instruction)
    if opening is None:
        return None
    # "Stay out of the pool or ice the knee" has no "do not" that the "or" could go on with.
    return _Dont(opening[0], _OR.sub(", ", instruction[opening.end() :]))


def _parts_behind(dont: _Dont) -> set[Part]:
    rest = _without_shorthand(dont.rest)
    if _OR_SOMEONE_MUST.search(rest) or _BY_DOING.search(rest):
        return {Part.step}
    rest, asides = _without_asides(rest)
    rest = _with_lists_joined(rest)
    (_, first), *parts = _parts_in(rest)
    for aside in asides:
        parts += _parts_in(_with_or_lists_joined(aside))
    found = set()
    rows = rows_in(first)[1:]
    for joint, part in parts:
        beside_the_dont, *below = rows_in(part)
        found.add(_read(joint, beside_the_dont, dont.opening, rest))
        rows += below
    return found.union(map(_read_row, rows))


def _parts_in(text: str) -> list[tuple[str, str]]:
    """Each part, with what joins it to the one before."""
    joints = list(_JOINT.finditer(text))
    starts = [0, *(joint.end() for joint in joints)]
    ends = [*(joint.start() for joint in joints), len(text)]
    signs = ["", *(joint[0] for joint in joints)]
    return [(sign, text[start:end]) for sign, start, end in zip(signs, starts, ends)]


def _read(joint: str, part: str, opening: str, rest: str) -> Part:
    says_nothing = _A_WORD.search(part) is None
    if says_nothing or split_dont(part):
        return Part.dont
    found = read_part(part.rstrip(" .,!"), opening, rest)
    if found is Part.step and _MEANS_OR.fullmatch(joint):
        return Part.unclear
    if found is Part.dont and _TURNS_AROUND.search(joint):
        return Part.unclear
    return found


def _read_row(row: str) -> Part:
    """For a row that lost its line break: it may have nothing to do with the don't above it."""
    if _A_WORD.search(row) is None or split_dont(row):
        return Part.dont
    return Part.step if gives_an_order(row) else Part.unclear


def _without_asides(text: str) -> tuple[str, list[str]]:
    """The text without its brackets, and what stands in them, but for the names of medicines."""
    asides = []
    while aside := _ASIDE.search(text):  # the innermost one first
        asides.append(aside[1].strip())
        text = text[: aside.start()] + text[aside.end() :]
    return text, [aside for aside in asides if not _ONLY_NAMES.fullmatch(aside)]


def _with_lists_joined(text: str) -> str:
    text = _NAMES_IN_A_LIST.sub(_as_one_name, text)
    return _with_or_lists_joined(_LIST_OF_RISKS.sub("falls", text))


def _as_one_name(names: re.Match[str]) -> str:
    before = names.string[: names.start()].split()
    is_half_a_name = bool(before) and before[-1][0].isupper()  # "Areas" of "Rest Areas, Farms"
    return names[0] if is_half_a_name else "alcohol"


def _with_or_lists_joined(text: str) -> str:
    # Without an "or", the search would only try every comma of a long list in vain.
    return _OR_LIST.sub(" or ", text) if _OR.search(text) else text


def _without_shorthand(text: str) -> str:
    """ "With" for "w/", "for" for "x", and a word for a blank to fill in."""
    for blank in blanks(text):
        text = text.replace(blank, "some", 1)
    text = _AND_OR.sub("or", _WITH.sub("with ", text))
    return _CROSS_BEHIND.sub("", _X_TIMES.sub(" for ", text))
