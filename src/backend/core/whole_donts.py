"""Tell a "don't" that fills an instruction from one that goes on to a step.

"Do not drive, lift or swim" is one don't. "Do not smoke, drink 8 glasses of water a day" is not.
core/dont_parts.py reads each part behind a comma, an "and" or a bracket. This finds the parts.
"""

from __future__ import annotations

import re
from itertools import takewhile
from typing import Callable, Iterator, NamedTuple, Optional, Sequence

from core.blanks import blanks
from core.dont_parts import MAY_BE_GOOD, Part, read_part
from core.dont_words import SO_THAT, THING
from core.introductions import CROSSES, LEAD_IN, STEP
from core.known_steps import is_a_known_step, is_always_good, may_give_something
from core.names_to_avoid import is_often_done, is_often_had
from core.next_rows import rows_in
from core.quantities import NUMBER
from core.turning_words import may_turn_around
from core.wording import split_dont

# "Advil, Motrin", but only in brackets: a capital can also begin a step that lost its full stop.
_NAME = rf"(?!{STEP}|{THING}\b|\w+ing\b)(?-i:[A-Z][\w-]+(?:\s+[A-Z][\w-]*)*)"
_MEDICINE = rf"(?:(?-i:{THING})|{_NAME})"
_ONLY_NAMES = re.compile(
    rf"{_MEDICINE}(?:(?:,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+){_MEDICINE})*", re.IGNORECASE
)
_ONLY_A_COMMA = re.compile(r"\s*,\s*")
_HAS_AN_OR = re.compile(r"\bor\b", re.IGNORECASE)
_BEFORE_AN_OR = re.compile(r"(?<=\w)\s+(?=or\b)", re.IGNORECASE)
_AN_OR = re.compile(r"^or\s+", re.IGNORECASE)
_OR_OTHERS = re.compile(r"or\s+(?:any|other)", re.IGNORECASE)
# "Chips, toast and anything with sharp edges"
_SUMS_THEM_UP = re.compile(r"\band\s+(?:anything|other|all\s+other|similar)\b", re.IGNORECASE)
_MANY = 3  # so many short things in brackets are examples
_WORDS_OF_AN_EXAMPLE = 4
_AND_ANYTHING = re.compile(r",?\s*and\s+(?:any|other|all\s+other|similar)", re.IGNORECASE)
_GIVES_EXAMPLES = re.compile(
    r"\b(?:such\s+as|like|including|for\s+example|e\.g|i\.e|that\s+means)\b", re.IGNORECASE
)
# "No alcohol tonight, drink juice or tea" is no list of three.
_ENDS_WITH_A_TIME = re.compile(
    rf"\b(?:(?:for|until|till|after|before|during)\s+(?:(?!\b(?:that|you|we|it)\b)[\w'-]+\s*){{1,6}}|today|tonight|tomorrow|{NUMBER}\s+\w+)$",
    re.IGNORECASE,
)

# "Avoid constipation by drinking plenty of water", unlike "do not hurt your back by lifting"
_BY_DOING = re.compile(
    r"\bby\s+(?:drinking\s+(?:plenty|lots|enough|water)|eating\s+(?:plenty|lots|enough|more|high-fiber"
    r"|fiber|fruit|vegetables)|taking\s+(?:your|a\s+stool)|walking|resting)\b",
    re.IGNORECASE,
)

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
_EAT_OR_DRINK = re.compile(r"\b(eat|drink|food)\s*/\s*(?=(?:eat|drinks?)\b)", re.IGNORECASE)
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

_Joined = tuple[str, str]  # a part with what joins it to the one before
_Reader = Callable[[str, str, str, str], Part]


class _Dont(NamedTuple):
    opening: str  # "Do not ", or all of "Stay out of the pool"
    rest: str


def read_dont(instruction: str) -> Optional[set[Part]]:
    """What a "don't" and the parts behind it say. None if the instruction opens with no "don't"."""
    dont = _dont_in(instruction)
    return _parts_of(dont) if dont else None


def read_keep_away(instruction: str) -> Optional[set[Part]]:
    """The same for "stay out of the sun", and "do not smoke, and stay away from people who do"."""
    donts = _donts_that_keep_away(instruction)
    return set().union(*map(_parts_of, donts)) if donts else None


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


def _parts_of(dont: _Dont) -> set[Part]:
    rest = _without_shorthand(dont.rest)
    if _BY_DOING.search(rest):
        return {Part.dont, Part.step}
    rest, asides = _without_asides(rest)
    parts = _parts_in(rest)
    found = {Part.dont}.union(*(_read_together(dont.opening, each) for each in _each_dont(parts)))
    for aside in asides:
        found |= _read_aside(_parts_in(aside), dont.opening, rest)
    return found


def _each_dont(parts: Sequence[_Joined]) -> Iterator[list[_Joined]]:
    """The parts of "no smoking, and no candles, gas stoves or fires" from one "no" to the next."""
    starts = [index for index, (_, part) in enumerate(parts) if index == 0 or split_dont(part)]
    for start, end in zip(starts, [*starts[1:], len(parts)]):
        yield list(parts[start:end])


def _read_together(opening: str, parts: Sequence[_Joined]) -> set[Part]:
    (_, first), *others = parts
    opening, first = split_dont(first) or (opening, first)
    rest = first + "".join(joint + part for joint, part in others)
    what_to_leave, *rows = rows_in(first)
    listed = _count_listed(first, others)
    readers = [_read_listed] * listed + [_read] * (len(others) - listed)
    found = {Part.unclear if may_turn_around(what_to_leave) else Part.dont, *map(_read_row, rows)}
    return found.union(
        *(_read_rows(read, each, opening, rest) for read, each in zip(readers, others))
    )


def _read_aside(parts: Sequence[_Joined], opening: str, rest: str) -> set[Part]:
    has_examples = len(parts) >= _MANY or _GIVES_EXAMPLES.match(parts[0][1]) is not None
    read = _read_example if has_examples else _read
    return set().union(*(_read_rows(read, each, opening, rest) for each in parts))


def _read_rows(read: _Reader, joined: _Joined, opening: str, rest: str) -> set[Part]:
    joint, part = joined
    beside_the_dont, *below = rows_in(part)
    return {read(joint, beside_the_dont, opening, rest), *map(_read_row, below)}


def _count_listed(first: str, parts: Sequence[_Joined]) -> int:
    """How many parts behind the first one an "or" or a "such as" makes one list with it.

    "Avoid sun on the scar, or use sunscreen" is no list: that "or" can offer a choice.
    """
    commas = len(list(takewhile(lambda each: _ONLY_A_COMMA.fullmatch(each[0]), parts)))
    in_order = [first, *(part for _, part in parts[:commas])]
    if any(map(_GIVES_EXAMPLES.search, in_order)):
        return commas
    if _ENDS_WITH_A_TIME.search(first):
        return 0
    if commas < len(parts) and _AND_ANYTHING.match("".join(parts[commas])):
        return commas + 1
    with_an_or = [index for index, part in enumerate(in_order) if _HAS_AN_OR.search(part)]
    is_a_pair = with_an_or == [1] and _AN_OR.match(in_order[1]) is not None
    return with_an_or[-1] if with_an_or and not is_a_pair else 0


def _parts_in(text: str) -> list[_Joined]:
    """Each part, with what joins it to the one before."""
    joints = list(_JOINT.finditer(text))
    starts = [0, *(joint.end() for joint in joints)]
    ends = [*(joint.start() for joint in joints), len(text)]
    signs = ["", *(joint[0] for joint in joints)]
    return [(sign, text[start:end]) for sign, start, end in zip(signs, starts, ends)]


def _read(joint: str, part: str, opening: str, rest: str) -> Part:
    if _A_WORD.search(part) is None:
        return Part.dont
    if dont := split_dont(part):
        return Part.unclear if may_turn_around(dont[1]) else Part.dont
    found = read_part(part.rstrip(" .,!"), joint, opening, rest)
    is_open = (found is Part.step and _MEANS_OR.fullmatch(joint) is not None) or (
        found is Part.dont and _TURNS_AROUND.search(joint) is not None
    )
    return Part.unclear if is_open else found


def _read_listed(joint: str, part: str, opening: str, rest: str) -> Part:
    """The "or" in "drive, rub your eyes or swim" bans all of them, so nobody has to know each."""
    items = _BEFORE_AN_OR.split(part)
    is_one_of_them = any(map(_OR_OTHERS.match, items[1:])) or _SUMS_THEM_UP.search(rest) is not None
    names_something_good = is_often_had(part) and not is_one_of_them
    may_turn = any(may_turn_around(each) or MAY_BE_GOOD.search(each) for each in items)
    is_good = may_give_something(items[0]) or any(
        is_always_good(_AN_OR.sub("", item)) for item in items
    )
    is_open = names_something_good or may_turn or is_good
    return _read(joint, part, opening, rest) if is_open else Part.dont


def _read_example(joint: str, part: str, opening: str, rest: str) -> Part:
    """The same for "(chips, pretzels, crusts)", but not for "(walks, naps, stretches)"."""
    is_short = len(part.split()) <= _WORDS_OF_AN_EXAMPLE
    read = _read_listed if is_short and not is_often_done(part) else _read
    return read(joint, part, opening, rest)


def _read_row(row: str) -> Part:
    """For a row that lost its line break: it may have nothing to do with the don't above it."""
    if _A_WORD.search(row) is None or split_dont(row):
        return Part.dont
    return Part.step if is_a_known_step(row) else Part.unclear


def _without_asides(text: str) -> tuple[str, list[str]]:
    """The text without its brackets, and what stands in them, but for the names of medicines."""
    asides = []
    while aside := _ASIDE.search(text):  # the innermost one first
        asides.append(aside[1].strip())
        text = text[: aside.start()] + text[aside.end() :]
    return text, [aside for aside in asides if not _ONLY_NAMES.fullmatch(aside)]


def _without_shorthand(text: str) -> str:
    """ "With" for "w/", "for" for "x", and a word for a blank to fill in."""
    for blank in blanks(text):
        text = text.replace(blank, "some", 1)
    text = _AND_OR.sub("or", _WITH.sub("with ", _EAT_OR_DRINK.sub(r"\1 or ", text)))
    return _CROSS_BEHIND.sub("", _X_TIMES.sub(" for ", text))
