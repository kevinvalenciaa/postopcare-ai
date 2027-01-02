"""Whether a "Yes" to a question of a form surely allows what it asks about.

"Yes" to "Driving" or "May I drive" does, and "Yes" to "Too soon for driving" bans it. No list has
every way to ban something, so a question with any unknown word isn't clear.
"""

from __future__ import annotations

import re

from core.answers import is_an_answer
from core.avoid_rule import is_avoid_line
from core.checks.medicines import names_a_medicine
from core.harmless_words import has_only_harmless_words
from core.introductions import introduces_donts
from core.list_headings import hints_at_a_limit, is_unclear, side_of_items_below
from core.often_banned import ACTIVITY
from core.one_rule import SYMPTOM
from core.sides import Side
from core.wording import straight_quotes

_BANS = re.compile(
    r"\b(?:no|not|cannot|never|avoid|stop|skip|delay|postpone|wait|hold|refrain|without|unsafe"
    r"|off.limits|off\s+(?:work|school)|fasting|free|prohibit\w*|forbid\w*|ban(?:ned)?|restrict\w*"
    r"|limit\w*|precaution\w*)\b|n['’]t\b",
    re.IGNORECASE,
)
_OK = r"\b(?:ok|okay|safe|fine|allowed|permitted|cleared|ready)\b"
_NAMES_WHAT_IS_OK = re.compile(_OK, re.IGNORECASE)
_ASKS_IF_OK = re.compile(  # "OK to", "May I", and "Is" with "allowed" at the end
    rf"^\W*(?:is|are)\s+(?=.*{_OK}\W*$)|{_OK}(?:\s+now)?\W*$"
    rf"|^\W*(?:(?:is\s+it|it\s+is|it's)\s+)?(?:{_OK}\s+(?:to|for|with)"
    r"|(?:can|may)(?:\s+(?:i|you|we))?|(?:i|you)\s+(?:can|may))(?:\s+now)?\s",
    re.IGNORECASE,
)
_WHAT_IT_ASKS_ABOUT = re.compile(
    rf"\b(?:{ACTIVITY}|(?:play|rid(?:e|ing)|using|sitting|chewing|rubbing|resum(?:e|ing)|restart"
    r"|hot|contact|heavy)(?=\s)|housework|(?:go(?:ing)?\s+|return(?:ing)?\s+|back\s+)*(?:to\s+)?work"
    r"|weight[\s-]bearing|bear(?:\s+(?:full|partial))?\s+weight|(?:more\s+than|over)(?=\s+\d)|pounds"
    r"|trucks?|blood\s+thinners?|heat|caffeine|straws?)\b",
    re.IGNORECASE,
)


# "Do you drive", "Alcohol use" and "Help with bathing" ask what the patient does or needs.
_ASKS_ABOUT_THE_PATIENT = re.compile(
    r"^\W*(?:do|does|did|have|has|had|is|are|was|were|will)\b|\b(?:able|help|uses?|history)\b"
    r"|\b(?:alcohol|smok\w*|tobacco|cigarettes?|nicotine|vap(?:e|es|ing)|marijuana|cannabis)\b"
    r"|\b(?:at|in\s+your)\s+home\b|\bbefore\b|\bdiabetes\b",
    re.IGNORECASE,
)
_A_SYMPTOM = re.compile(
    rf"\b(?!(?:pain|blood)\s+(?:medic|meds|pills?|reliever|thinner)){SYMPTOM}\b", re.IGNORECASE
)
_A_MEDICINE = re.compile(r"\b(?:medic\w+|meds|pills?|thinners?)\b", re.IGNORECASE)
_STARTS_AGAIN = re.compile(r"\W*(?:resum(?:e|ing)|restart(?:ing)?)\b", re.IGNORECASE)
# Harmless above a list of steps, but "Yes" below "Activities to change" allows nothing
_TURNS_A_FORM = re.compile(
    r"\b(?:chang\w*|remov\w*|replaced?|drop|end|finish|help\w*|ask|call|effects?|habits?|symptoms?)\b",
    re.IGNORECASE,
)
_NAMES_LIMITS = re.compile(  # "Restrictions", "Some things are not safe yet", "Avoid the following"
    r"\b(?:restrict\w*|limit(?:s|ed|ations?)?|precautions?|permission|some|certain|these|those"
    r"|following|below|items?|things?|anything|(?<!strenuous\s)(?<!heavy\s)activities"
    r"|(?:do(?:ing)?|of)\s+(?:this|it)|questionnaire|answer(?:s|ed)?|filled|history)\b",
    re.IGNORECASE,
)


def asks_if_it_is_ok(question: str) -> bool:
    """ "Driving" and "May I drive", unlike "Avoid driving" and "Do you drive"."""
    plain = straight_quotes(question)
    about = _WHAT_IT_ASKS_ABOUT.sub(" ", _ASKS_IF_OK.sub(" ", plain))
    is_known = has_only_harmless_words(about) and not _bans_something(question)
    return is_known and (_ASKS_IF_OK.search(plain) is not None or not _is_about_the_patient(plain))


def is_a_clear_answer(row: str) -> bool:
    """ "Shoveling? Yes", unlike "Any restrictions? Yes" above "Driving"."""
    return is_an_answer(row) and asks_if_it_is_ok(re.split(r"[:?=(]", row)[0])


def _is_about_the_patient(question: str) -> bool:
    """ "Alcohol use", "Pain with stairs" and "Blood thinners", unlike "Resume blood thinners"."""
    names_a_habit = _ASKS_ABOUT_THE_PATIENT.search(question) or _A_SYMPTOM.search(question)
    is_a_medicine = _A_MEDICINE.search(question) is not None or names_a_medicine(question)
    return bool(names_a_habit) or (is_a_medicine and not _STARTS_AGAIN.match(question))


def may_turn_answers(text: str) -> bool:
    """Whether a "Yes" below it could ban something, for all that its words tell."""
    plain = straight_quotes(text)
    if side_of_items_below(plain) is Side.do:
        return False
    about = _WHAT_IT_ASKS_ABOUT.sub("activity", _NAMES_WHAT_IS_OK.sub(" ", plain))
    is_known = has_only_harmless_words(about) and not (is_unclear(about) or hints_at_a_limit(plain))
    is_harmful = _TURNS_A_FORM.search(plain) or _A_SYMPTOM.search(plain) or _bans_something(plain)
    return not is_known or bool(is_harmful)


def names_limits(text: str) -> bool:
    """ "Restrictions" and "Some activities are not safe yet", unlike "Do not take baths"."""
    return may_turn_answers(text) and _NAMES_LIMITS.search(text) is not None


def _bans_something(text: str) -> bool:
    return _BANS.search(text) is not None or introduces_donts(text) or is_avoid_line(text)
