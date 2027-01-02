"""Words for what a patient may notice, such as "You feel faint" and "Your leg turns blue".

No list has every symptom. So use this to keep a row or to ask about it, never to drop one.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.one_rule import SYMPTOM
from core.something_wrong import names_something_wrong
from core.wording import straight_quotes

_NOTICES = re.compile(
    rf"\b(?:{SYMPTOM}|faint\w*|dizz\w+|numb|confus\w+|seizures?|hives|stroke|jaundice"
    r"|(?:foul|bad)[- ]smell\w*|smells?|vomits?|throws? up|pass(?:es|ed)? out|short of breath"
    r"|(?:less|more|worse|faster|slower|harder) than (?:usual|normal|before)|too (?:much|little)"
    r"|(?:hard|unable|not able|difficult\w*) (?:to|\w+ing)|worse\w*|sudden\w*"
    r"|(?:turn\w*|look\w*|gets?|getting|is|are) (?:very )?(?:blue|pale|red|white|gray|purple|black"
    r"|yellow|cold|hot|warm|hard|swollen|loose|wet|soaked|infected|stuck)"
    r"|(?:opens?|falls?|comes?|coming|falling|breaks?) (?:up|out|apart|off|open|loose)"
    r"|blurr\w+|double vision|nosebleeds?|yellowing|lumps?|bulges?|sores?|palpitations|wheez\w+"
    r"|(?:racing|pounding|irregular|fast|rapid) (?:heart\w*|pulse|breathing)|spasms?|slurred"
    r"|droop(?:s|y|ing)|(?:stiff|sore) neck|ringing in|dehydrat\w+|(?:very|too|unusually) sleepy"
    r"|(?:black|bloody|dark|cloudy) (?:stools?|urine|pee|poop)|burning (?:when|while) you"
    r"|thoughts of (?:hurting|harming|killing)|(?:can't|cannot|not) wak(?:e|ing)|see(?:ing)? double"
    r"|hearing loss|loss of (?:taste|smell|hearing|sight|vision|feeling|balance)|foot drop|shaking"
    r"|dry mouth|crackl(?:es|ing))\b",
    re.IGNORECASE,
)
_PAIN_PILLS = re.compile(r"\bpain ?(?:pills?|killers?|relievers?|medic\w+|meds)\b", re.IGNORECASE)

_IS_A_SENTENCE = re.compile(r"(?:\S+\s+){4}\S+[.!?]\W*$")  # "Black stools." isn't one
_SAYS_WHEN = re.compile(
    r"\W*(?:when|while|after|before|until)\b", re.IGNORECASE
)  # "When you cough"
_DEALS_WITH_IT = re.compile(  # "Drainage bag" and "Pain control"
    r"\b(?:bags?|cuffs?|thinners?|pumps?|patch(?:es)?|medic\w+|meds|pills?|tablets?|drops|cream"
    r"|control|care|relief|management|prevention|precautions|checks?|tests?|scale|scores?|diary"
    r"|log|chart|exercises)\W*$",
    re.IGNORECASE,
)
_WHAT_IT_IS_FOR = re.compile(r" for [^,;:.\n]+$", re.IGNORECASE)  # "Tylenol for pain"
_LOOKS_FOR_IT = re.compile(
    r"\b(?:look|watch|check|monitor|examin|inspect|screen|test|out|alert|risk)\w* (?:.+ )?for\b",
    re.IGNORECASE,
)
_ENDS_IN_AN_OPERATION = re.compile(  # "Breast" before "Lump Removal"
    r"(?P<before>.*?)(?:(?<![\w'’-])(?!\w+(?:ed|en|ful|ing)\b)[\w'’-]+\s+)?"
    r"(?:\b(?:removal|repair)\s+)?\b(?:removal|repair|surgery)\W*",
    re.IGNORECASE,
)
_NAMES_NONE_YET = re.compile(  # "Side effects", above the symptoms themselves
    r"\W*(?:\w+\s+){0,2}(?:side effects?|reactions?|problems?|complications?|symptoms?|signs?)\W*",
    re.IGNORECASE,
)


def names_a_symptom(text: str) -> bool:
    """ "Vomiting" and "Your leg turns blue", as far as the list goes."""
    plain = _PAIN_PILLS.sub("pills", straight_quotes(text))
    return names_a_sign(plain) or _NOTICES.search(plain) is not None


def only_names_a_symptom(text: str) -> bool:
    """ "Black stools" and "Blurry Vision", which don't tell the patient what to do about it."""
    says_more = _IS_A_SENTENCE.search(text) or _SAYS_WHEN.match(text)
    names_another_thing = _DEALS_WITH_IT.search(text) or names_an_operation(text)
    if says_more or names_another_thing or _NAMES_NONE_YET.fullmatch(text):
        return False
    subject = text if _LOOKS_FOR_IT.search(text) else _WHAT_IT_IS_FOR.sub("", text)
    return _names_what_to_notice(subject)


def names_an_operation(text: str) -> bool:
    """ "Breast Lump Removal", unlike "Pain after surgery" and "Redness around the repair"."""
    operation = _ENDS_IN_AN_OPERATION.fullmatch(text)
    return operation is not None and not _names_what_to_notice(operation["before"])


def _names_what_to_notice(text: str) -> bool:
    return names_a_symptom(text) or names_something_wrong(text)
