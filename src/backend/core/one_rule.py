"""Tell a text that surely holds one rule from one that may hold another.

"Don't drive for 1 week or on narcotics" holds two, and so may any text this can't follow. It
looks for what one rule is made of, because a list of what can start another is never complete.
"""

from __future__ import annotations

import re

from core.checks.medicines import names_a_medicine
from core.introductions import read_through_introduction
from core.quantities import Measure, quantities
from core.wording import straight_quotes

_BAN = re.compile(
    r"\b(?:do not|don'?t|never|no(?! more than)|not|nor|none|nothing|avoid|cannot|can't"
    r"|shouldn't|mustn't)\b",
    re.IGNORECASE,
)
_OPENS_WITH_A_BAN = re.compile(
    rf"(?:please |also )?(?:you (?:should |must |may |can |will )?)?{_BAN.pattern}",
    re.IGNORECASE,
)

# A condition, an exception or a next step, and the marks that set one apart.
_MORE_THAN_A_RULE = re.compile(
    r"[;:?!()\[\]–—+]|\s-|\.(?!\d)"
    r"|\b(?:if|when|whenever|while|unless|until|till|once|after|afterwards|before|because|since"
    r"|(?<!such )as|except|during|but|then|so|instead|otherwise|provided|plus|followed|never"
    r"|with(?! you\b| your \w+ (?:raised|elevated|up)\b))\b"
    r"|\syou (?:may|can)\b|^(?:and|or)\b|(?:\b(?:and|or)|,)$",
    re.IGNORECASE,
)
_STATE = r"(?:clean|dry|covered|raised|elevated|still|straight|loose|day|night)"
_STATES = re.compile(rf"\b{_STATE}(?:(?:, (?:and )?| and ){_STATE})+\b", re.IGNORECASE)

_JOINT = re.compile(r"\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|&)\s+", re.IGNORECASE)
_OR_AT_THE_END = re.compile(r",\s*or\s+(?!.*,)", re.IGNORECASE)
_AND = re.compile(r"\band\b|&", re.IGNORECASE)
_OR = re.compile(r"\bor\b", re.IGNORECASE)
# "Heavy lifting" and "hot tubs" name something. "Elevate your arm" doesn't, and isn't here.
_NAMES_AN_ACTIVITY = re.compile(
    r"(?:(?:any|the|a|heavy|hard|strenuous|vigorous|intense|physical|contact|hot|tub|long|deep"
    r"|swimming) )*"
    r"(?:(?!(?:any|every|no|some)?thing\b|bring\b|during\b)\w+ing|stairs|exercises?|sports?|sex"
    r"|bath(?:s|tubs?)?|tubs?|pools?|showers?|alcohol|activity|activities|machinery|travel)\b",
    re.IGNORECASE,
)

# "Don't drive in the sling" may hold for as long as the patient has one.
_IN_A_SLING = re.compile(
    r"\b(?:in|on) (?:a|the|your) (?:sling|brace|splint|cast|boot|crutches|walker)\b"
    r"|(?<!avoid )(?<!no )(?<!not )\bwearing\b",
    re.IGNORECASE,
)

SYMPTOM = (
    r"(?:fevers?|chills|pain|soreness|aches?|cramps?|headaches?|nausea|vomiting|throwing up"
    r"|diarrhea|constipation|bowel movements?|passing|gas|urin\w+|peeing|bleeding|blood|drainage"
    r"|pus|redness|swelling|bruis\w+|numbness|tingling|weakness|dizziness|trouble|coughs?"
    r"|coughing|rash|itching|hoarse\w*|hiccups)"
)
# "No bowel movement for 3 days" and "Can't keep fluids down for 24 hours" are no rules.
_NAMES_A_SYMPTOM = re.compile(
    r"(?:(?:no|not|any|new|severe|bad|constant|heavy|light|mild|some|more|less|your|worse"
    r"|worsening|increased|increasing|sudden|unusual|spreading) )*"
    rf"{SYMPTOM}\b"
    r"|(?:(?:you )?(?:can't|cannot|can not)|unable to|not able to) (?:\w+ )?"
    r"(?:pee|urinate|pass|poop|keep|swallow|breathe|move|feel|sleep|stop)\b",
    re.IGNORECASE,
)

# "Can I drive?" "Have a drain?" is a condition.
_QUESTION = re.compile(
    r"(?:when |how (?:long|soon) )?(?:can|may|should|must|do) I (?P<asked>[^?]+)\?\s*"
    r"(?:(?:yes|no)\b[,.]?\s*)?",
    re.IGNORECASE,
)
_LABEL = re.compile(r"(?P<label>[^:]+):\s*")
# "Wound care" and "Return to work". "Elevate your arm" is a rule of its own.
_SUBJECT = re.compile(
    r"\w+|(?:[\w-]+ ){1,2}(?:care|activity|activities|diet|bearing|driving|lifting|work|school"
    r"|control|showering|bathing|exercises?|sports|stairs|sex|travel|instructions|surgery)",
    re.IGNORECASE,
)

# "You may:" and "What you can do:" above a list.
_ALLOWS = re.compile(
    r"(?:(?:what|things) )?you (?:may|can|should|must|will)\b"
    r"|(?:it(?:'s| is) )?(?:ok(?:ay)?|fine|safe) to\b",
    re.IGNORECASE,
)

_MEDICINE = re.compile(
    r"\b(?:medicines?|medications?|meds|pain ?killers?|pills?|tablets?|capsules?|caplets?|doses?"
    r"|narcotics?|opioids?|opiates?|sedat\w+|steroids?|nsaids?|anti-?inflammator\w+"
    r"|prescriptions?|antibiotics?|drops|ointments?|creams?|gels?|neosporin|bacitracin|inhalers?"
    r"|injections?|shots?|patch(?:es)?|thinners?|softeners?|laxatives?|finish)\b"
    r"|\btak(?:e|ing):? (?!it easy\b)"
    r"(?!(?:an? )?(?:\w+ )?(?:baths?|showers?|walks?|naps?|breaks?)\b)",
    re.IGNORECASE,
)
_TAKES_SOMETHING_ELSE = re.compile(
    r"\btak(?:e|ing) (?=(?:[\w-]+ ){0,4}off\b|the stairs\b|part in\b)", re.IGNORECASE
)
START = r"(?:(?:re-?)?start|begin|resume|(?:go|get) back (?:to|on)|return to)\b"
_STARTS = re.compile(
    rf"(?:(?:{_ALLOWS.pattern}):? |please )?(?:also |then )?{START}", re.IGNORECASE
)


def is_one_rule(text: str) -> bool:
    """Whether a text is surely one rule, such as "Do not: lift, push or pull"."""
    rule, is_under_a_ban = _without_introductions(text)
    rule = _STATES.sub("dry", rule).strip()
    if not rule or opens_with_a_symptom(rule) or _MORE_THAN_A_RULE.search(rule):
        return False
    opening = _OPENS_WITH_A_BAN.match(rule)
    if _BAN.search(rule, opening.end() if opening else 0):
        return False
    is_a_ban = is_under_a_ban or bool(opening)
    if is_a_ban:
        return _is_one_list(rule) and not _IN_A_SLING.search(rule)
    return _JOINT.search(rule) is None


def opens_with_a_symptom(text: str) -> bool:
    return _NAMES_A_SYMPTOM.match(text) is not None


def is_plain_list(text: str) -> bool:
    """ "Rest and drink fluids": things to do, without a ban, a condition or a next step."""
    rule = without_labels(text)
    return bool(rule) and not (_BAN.search(rule) or _MORE_THAN_A_RULE.search(rule))


def is_a_ban(text: str) -> bool:
    rule, is_under_a_ban = _without_introductions(text)
    return is_under_a_ban or _OPENS_WITH_A_BAN.match(rule) is not None


def mentions_a_medicine(text: str) -> bool:
    """A course counts from its first dose, and "no driving on narcotics" holds while they last."""
    has_dose = any(quantity.measure is Measure.dose for quantity in quantities(text))
    return has_dose or names_a_medicine(text) or _MEDICINE.search(text) is not None


def starts_something(text: str) -> bool:
    """ "You may restart your blood thinner", unlike "Take the next dose"."""
    return _STARTS.match(without_labels(text)) is not None


def without_other_takes(text: str) -> str:
    """Without the "take" of "take the bandage off", which is about no medicine."""
    return _TAKES_SOMETHING_ELSE.sub("", text)


def without_permission(text: str) -> str:
    """ "drive" from "You may: drive". "You may, once your drain is out: drive" stays whole."""
    rule = without_labels(text)
    label, allows = _LABEL.match(rule), _ALLOWS.match(rule)
    if not (label and allows):
        return rule
    rest = label["label"][allows.end() :]
    has_a_condition = _BAN.search(rest) or _MORE_THAN_A_RULE.search(rest)
    return rule if has_a_condition else rule[label.end() :]


def without_labels(text: str) -> str:
    return _without_introductions(text)[0]


def _without_introductions(text: str) -> tuple[str, bool]:
    """The rule after "Activity:", "Can I drive?" or "Do not:", and whether one of them bans it."""
    rule, is_under_a_ban = _without_question(straight_quotes(text)), False
    while (match := _LABEL.match(rule)) and _only_introduces(match["label"]):
        is_under_a_ban |= _BAN.search(match["label"]) is not None
        rule = rule[match.end() :]
    return rule, is_under_a_ban


def _without_question(text: str) -> str:
    question = _QUESTION.match(text)
    is_plain = question is not None and not _MORE_THAN_A_RULE.search(question["asked"])
    return text[question.end() :] if is_plain else text


def _only_introduces(label: str) -> bool:
    is_bare = (
        read_through_introduction(f"{label}: x") != f"{label}: x"
    )  # "Things to avoid"
    return is_bare or (_SUBJECT.fullmatch(label) is not None and not _BAN.search(label))


def _is_one_list(ban: str) -> bool:
    """Whether a ban covers all it lists: "Don't lift, push or pull", unlike "No lifting, rest"."""
    _, *others = _JOINT.split(ban)
    if not others or _OR_AT_THE_END.search(ban):
        return True
    if _AND.search(ban) or not _OR.search(ban):
        return bool(_AND.search(ban)) and all(map(_NAMES_AN_ACTIVITY.match, others))
    *middle, _ = others
    return all(
        len(other.split()) == 1 or _NAMES_AN_ACTIVITY.match(other) for other in middle
    )
