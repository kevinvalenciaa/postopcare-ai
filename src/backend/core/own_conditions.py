"""The condition that a line says itself, as "If you have a drain, empty it twice a day" does.

A line that is marked for some patients is left out of the copy for anyone else. So a line is
only marked by its words if they speak to nobody else: one condition at the start, then one
sentence that it clearly governs. Anything less clear stays for everyone, and a clinician can
still mark it.
"""

from __future__ import annotations

import re
from typing import Optional

from core.cases import A_VERB, starts_a_clause
from core.sheets.wording import ends_sentence, is_unfinished
from core.wording import straight_quotes
from db.models import Option

_WHEN = r"(?:if|when|whenever|while|as long as)"
_HAVE = (
    rf"{_WHEN} you(?: (?:still )?have"
    r"|(?: go home| leave|(?: are|'re)(?: going home| leaving| sent home)| were sent home) with)"
)
_TAKE = (
    rf"(?:{_WHEN} you(?: (?:still )?(?:take|use)|(?: are|'re)(?: still)? (?:taking|using|on))"
    r"|(?:if|when|while) (?:taking|using|on))"
)
_COME_OUT = r"(?:come out|be (?:taken out|removed))"
_MEDICINE = r"(?:medicines?|medications?|pills?|drugs?)"

# Only what the choice on "Fit to the patient" means, word for word. "Stitches" alone is not
# enough: that choice is about stitches to take out, and other patients have ones that dissolve.
_CONDITIONS = {
    Option.drain: (
        rf"{_HAVE} (?:(?:a|an|any|one or more) )?(?:(?:surgical|wound|bulb|jp|jackson[- ]pratt) )?"
        r"drains?(?: tubes?)?(?: in place)?"
    ),
    Option.stitches: (
        rf"{_HAVE} (?:any )?(?:(?:stitches|sutures) (?:to (?:take out|remove|{_COME_OUT})"
        rf"|(?:that|which) (?:(?:need|have) to|must) {_COME_OUT}"
        r"|(?:that|which) (?:do not|don't) dissolve)|non-?dissolving (?:stitches|sutures))"
    ),
    Option.blood_thinner: (
        rf"{_TAKE} (?:(?:a|any) )?(?:blood[- ]thinners?|blood[- ]thinning {_MEDICINE}"
        r"|(?:an )?anticoagulants?)"
    ),
    Option.opioid: (
        rf"{_TAKE} (?:(?:a|an|any) )?(?:opioids?|narcotics?)"
        rf"(?: (?:pain )?(?:{_MEDICINE}|painkillers?|relievers?))?"
    ),
    Option.acetaminophen: (
        rf"{_TAKE} (?:acetaminophen(?: \(tylenol\))?|tylenol(?: \(acetaminophen\))?)"
    ),
}
_OPENINGS = {
    option: re.compile(
        rf"\W*{condition}(?:\s*(?P<colon>:)|\s*,|\s*—|\s+[-–])\s*(?P<rest>\S.*)", re.IGNORECASE
    )
    for option, condition in _CONDITIONS.items()
}


def option_opening(text: str) -> Optional[Option]:
    """The option that a line is only for, by its first words. None if that isn't sure."""
    if "\n" in text.strip():  # a list whose end is unclear, so its last items may be for everyone
        return None
    text = " ".join(straight_quotes(text).split())
    for option, opening in _OPENINGS.items():
        found = opening.fullmatch(text)
        if found:
            is_governed = _is_one_statement(found["rest"]) and (
                found["colon"] or _advice_starts_here(found["rest"])
            )
            return option if is_governed else None
    return None


_GOES_ON_WITH_A_CONDITION = re.compile(
    r"(?:and|or|but|nor|plus|if|unless|except|not)\b|[&/+]", re.IGNORECASE
)
# "If you have a drain, keep it dry: Walk every day" is a finished rule and the row below it.
_OPENS_A_LIST_OF_ITS_OWN = re.compile(r":\s")
# "101°F", "101 ° or higher" and "over 101° for 2 days", unlike "at 8 ° No tub baths"
_DEGREES = re.compile(
    r"(?<=\d)(?:°| °(?=\s?(?:[fc]|fahrenheit|celsius|or|and)\b|\W*$))", re.IGNORECASE
)
_BETWEEN_NUMBERS = re.compile(r"(?<=\d)(?:\s?[-–]\s?|/)(?=\d)")
# "►", "|" and any other sign may be the bullet of a next row. So may "2)" and the "o" that a round
# bullet turns into.
_MAY_START_A_ROW = re.compile(
    r"[^\w\s,.!?:'\"()%&-]|_|\s-|-\s|\b\w{1,2}\)\s|(?-i:\s(?:[b-z]|[^\W\d_A-Za-z])\s)"
)
_SPEAKS_TO_OTHERS = re.compile(
    r"\b(?:otherwise|or else|every(?:one|body)|any(?:one|body) else|patients|people (?:who|with)"
    r"|others|regardless|either way|in any (?:case|event)|anyway|no matter|if not"
    r"|whether (?:or not|you (?:have|take))|with or without|without (?:it|them|one)"
    r"|(?:if|when|unless) you (?:(?:do not|don't)(?= (?:have|take|use)\b|[,.)]|$)"
    r"|(?:are not|aren't) (?:on|taking)|have no|never|also)"
    r"|(?:and|or) if you (?:have|take|are)"
    r"|(?:no|without (?:a|any|the|your)) (?:drain|stitches|blood[- ]thinner|opioid))(?!\w)",
    re.IGNORECASE,
)


_TURNS_ELSEWHERE = re.compile(
    r"\b(?:but|yet|however|though|although|except|instead|also|as well|in addition|besides)\b",
    re.IGNORECASE,
)
_ADDITION = re.compile(r"(?:\b(?:and|then|plus|while)\b|[&(])\s*", re.IGNORECASE)
# "Take it easy" is about no drain and no medicine.
_ABOUT_THE_SAME = re.compile(
    r"(?:(?:do not|don't|never) )?(?!(?:take|make) it\b)[a-z]+(?: (?:down|on|at))? "
    r"(?:it|them|how much|the (?:amount|bulb|drain|fluid))\b|(?:clean|dry)\W*$"
    r"|\d[\d:]* ?[ap]\.?m\b|you take\b",
    re.IGNORECASE,
)


def _without_signs_in_amounts(text: str) -> str:
    """ "2 to 3 times" and "101 degrees F", where a sign doesn't start a row."""
    return _DEGREES.sub(" degrees ", _BETWEEN_NUMBERS.sub(" to ", text))


def _is_one_statement(rest: str) -> bool:
    """Whether nothing in it can be meant for the patients that the condition leaves out."""
    has_another_sentence = any(map(ends_sentence, rest.split()[:-1]))
    return any(map(str.isalpha, rest)) and not (
        has_another_sentence
        or _OPENS_A_LIST_OF_ITS_OWN.search(rest)
        or _GOES_ON_WITH_A_CONDITION.match(rest)
        or _MAY_START_A_ROW.search(_without_signs_in_amounts(rest))
        or _SPEAKS_TO_OTHERS.search(rest)
        or _TURNS_ELSEWHERE.search(rest)
        or _adds_something_else(rest)
        or _starts_again_after_a_comma(rest)
        or _starts_again_with_a_capital(rest)
    )


def _adds_something_else(rest: str) -> bool:
    """Whether an "and" may start advice for everyone, as in "empty it and walk every day".

    No list has every verb, so what follows has to be clearly about the same thing.
    """
    return any(
        not _ABOUT_THE_SAME.match(rest, addition.end()) for addition in _ADDITION.finditer(rest)
    )


_ANY_CLAUSE = re.compile(rf"(?!(?:and|or|but|so)\b)\w.*?\s{A_VERB}", re.IGNORECASE)
_THING_OR = re.compile(r"(?:splint|ice|cover|help|shower)(?: \w+)? (?:or|and)\b", re.IGNORECASE)


def _starts_again_after_a_comma(rest: str) -> bool:
    """As in "empty it daily, walk every day", or "drink alcohol or smoke, call us"."""
    later = map(str.strip, rest.split(",")[1:])
    return any(starts_a_clause(part) or _ANY_CLAUSE.match(part) for part in later)


_NEXT_CAPITAL = re.compile(r"\b[a-z\d][\w%)']* (?P<next>[A-Z][a-z]|[A-Z]{2})")
_HAS_ITS_PARTICLE = re.compile(r"\b(?:it|them) (?:in|on|off|up|down|out)$")  # "sleep with it on"
_TAKES_A_NAME = re.compile(r"\b(?:ask|call|contact|see|swallow|take|taking|tell|use|using)$")


def _starts_again_with_a_capital(rest: str) -> bool:
    """As in "pin it up Eat more fiber", where the next row was read as the rest of this one."""
    return any(
        _starts_a_row(rest, capital.start("next")) for capital in _NEXT_CAPITAL.finditer(rest)
    )


def _starts_a_row(rest: str, start: int) -> bool:
    """Whether the word there is no name, as in "call Dr. Lee", and not in capitals to stand out."""
    before, word = rest[:start].rstrip(), rest[start:]
    goes_on = is_unfinished(before) or _TAKES_A_NAME.search(before) is not None
    is_a_name = goes_on and not (starts_a_clause(word) or _HAS_ITS_PARTICLE.search(before))
    stands_out = word[1].isupper() and not starts_a_clause(word)
    return not (is_a_name or stands_out)


def _advice_starts_here(rest: str) -> bool:
    """In "If you have a drain, a cast or both, keep it dry", the condition goes on."""
    first = rest.removeprefix("then ")
    return starts_a_clause(first) and not _THING_OR.match(first)


_THINGS = {
    Option.drain: r"drains?",
    Option.stitches: r"(?:stitches|sutures|staples)",
    Option.blood_thinner: r"(?:blood[- ]thinn(?:ers?|ing)|anticoagulants?)",
    Option.opioid: r"(?:opioids?|narcotics?)",
    Option.acetaminophen: r"(?:acetaminophen|tylenol)",
}
_NAMES_WHOM = (
    r"\b(?:(?:if|when|whenever|while|as long as|unless|until|once|after)"
    r"|(?:patients?|people|those|anyone) (?:who|with|on)|with (?:a|an|any|your)|taking)\b"
    r"[^.,;:\n]*?\b"
)
_CONDITION_ABOUT = {
    option: re.compile(_NAMES_WHOM + thing + r"\b", re.IGNORECASE)
    for option, thing in _THINGS.items()
}


def says_whom_it_is_for(text: str, option: Option) -> bool:
    """Whether a marked line needs no condition in front, because its own words have one.

    They can have it anywhere: "Don't drive while you take opioids." It has to be the same one:
    "If you take ibuprofen, ..." doesn't say that a line is only for patients who take an opioid.
    """
    return _CONDITION_ABOUT[option].search(straight_quotes(text)) is not None


def names_what_it_is_about(text: str, option: Option) -> bool:
    """Whether a text is about the stitches, say, that a marked line is for."""
    return re.search(rf"\b{_THINGS[option]}\b", text, re.IGNORECASE) is not None
