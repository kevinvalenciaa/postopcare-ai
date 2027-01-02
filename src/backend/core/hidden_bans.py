"""Find a "don't" in an instruction that doesn't open with one: "Hot tubs are off limits".

No list has every way to forbid something, so any "no" or "not" counts, unless it is known to say
something else: "If it doesn't help, call us", "You may not feel hungry", "No dressing is needed".
"""

from __future__ import annotations

import re

from core.answers import MORE_ABOUT_IT, SHOULD_BE, TO_BE_AVOIDED
from core.clauses import IS_OR_HAS_TO, is_a_subject, main_sentence
from core.headings import ACTIVITY_VERBS
from core.wording import ADVICE, CAN_BE_FORBIDDEN, NO_WITHOUT_A_BAN, REASSURANCE

# "Stitches do not dissolve" and "you don't feel it" state a fact.
_BEHIND_ITS_SUBJECT = "".join(
    rf"(?<!\b{word}\s)"
    for word in "I you we they it who that which these those people is are has have was".split()
)
_TIME_IN_FRONT = r"^(?:after|at|before|during|for|in|on|until)\b[^,]+\s"
_COMMAND = re.compile(
    rf"(?:{_BEHIND_ITS_SUBJECT}(?<!s\s)|{_TIME_IN_FRONT})"
    rf"\b(?:do\s+not|don't|dont|never)\b(?!\s+{REASSURANCE})"
    rf"|(?<!\bcan\s)(?<!\bcould\s)(?:{ADVICE})"
    r"|\b(?:advise|ask|beg|need|prefer|want)\b[^.]*\byou\s+not\b",
    re.IGNORECASE,
)
# "Lift nothing heavier than 10 lb" and "take no baths"
_ORDERS_NONE = re.compile(
    rf"(?:(?:for|until|after|before)\b[^,]+,\s*)?{ACTIVITY_VERBS}(?:\s+or\s+\w+)?"
    rf"\s+(?:nothing|no\s+(?!{NO_WITHOUT_A_BAN}))",
    re.IGNORECASE,
)
# "Hot yoga has to wait", unlike "you may have to wait for your ride"
_ITS_TIME_HAS_NOT_COME = (
    r"(?<![\w'-])(?!(?:you|we|they|i)(?:'ll|'d)?\b|(?:will|may|might|would|also|still)\b)[\w'-]+"
    r"\s+(?:will\s+)?ha(?:s|ve)\s+to\s+wait"
)
_NEGATION = re.compile(
    r"\b(?:no|not|never|none|nothing|neither|nor|cannot|\w+n't|dont|off[\s-]limits"
    r"|on\s+(?:hold|pause)|too\s+(?:soon|early|many)|forbidden|prohibited"
    rf"|{_ITS_TIME_HAS_NOT_COME}|{TO_BE_AVOIDED}"
    r"|(?:is|are)\s+(?:all\s+)?out(?=\s+for\b|\W*$)"  # "until your visit" is taken out before
    r"|banned|illegal|unsafe)\b",
    re.IGNORECASE,
)

_NOT = r"(?:\s+not|n't)"
_CANNOT = r"(?:can't|cannot|can\s+not|won't|will\s+not)"
_FEELS = (
    r"(?:burp|feel|get|have|hear|hurt|know|last|like|matter|mean|need|notice|remember|see|sleep|taste"
    r"|want(?!\s+you\b))\b"
)
_FORBIDS = r"(?:allow|ask|belong|go\s+with|let|permit|recommend|want)\b"
_HOW_IT_IS = (
    r"(?:better|common|dangerous|enough|essential|infected|needed|necessary|normal|ready|required"
    r"|serious|sure|under\s+control|unusual|working|an?\s+(?:emergency|infection|problem|sign))\b"
)
# "You can't feel your toes", unlike "you can't wear makeup"
_MAY_FAIL = (
    r"(?:always|bend|breathe|burp|catch|close|control|drink|eat|empty|feel|find|focus|fully|get|hear"
    r"|hold|keep|lift|make|move|open|pass|pee|poop|raise|reach|relax|remember|see|sleep|smell|speak"
    r"|stand|stop|straighten|swallow|take\s+(?:a\s+)?deep|talk|taste|tell|think|turn|urinate|wake"
    r"|walk)\b"
)
# "Work with your drain is not advised" and, without its clause, "Golf is on hold"
_SUBJECT_AND_BAN = re.compile(
    rf"\W*(?P<subject>\w+(?:\s+\w+)?)(?:\s+{MORE_ABOUT_IT})?\s+(?P<ban>{IS_OR_HAS_TO}\s.*)",
    re.IGNORECASE | re.DOTALL,
)
_DESCRIBES = (
    rf"(?:may|might|will|would|could|should|do|does|did|can){_NOT}\s+(?:\w+ly\s+)?{_FEELS}"
    rf"|(?:does|did|has|have|had|was|were|would|could){_NOT}\s+(?!{_FORBIDS})\w+"
    rf"|(?:is|are|'s|'re){_NOT}\s+(?:\w+ly\s+)?{_HOW_IT_IS}"
    rf"|\bwe\s+(?:{_CANNOT}|do{_NOT})\s+(?!{_FORBIDS})\w+"
    rf"|\byou\s+{_CANNOT}\s+(?:be\s+able\s+to\s+)?(?!{CAN_BE_FORBIDDEN}){_MAY_FAIL}"
    rf"|\bnot\s+(?:get|(?:being\s+)?able\s+to(?!\s+{CAN_BE_FORBIDDEN}))\b"
)
_SAYS_NOTHING_ELSE = (
    # "Some pain can't be avoided" and "aspirin no longer needs to be avoided"
    rf"(?:{_CANNOT}\s+(?:always\s+)?|no\s+longer\s+(?:has|have|needs?)\s+to\s+)be\s+avoided"
    rf"|(?:do{_NOT}|never|not\s+to|to\s+not)\s+{REASSURANCE}|no\s+(?:{NO_WITHOUT_A_BAN})"
    r"|(?:no|not)\s+(?:more|less|later|fewer)\s+than|not\s+(?:only|just|so\s+much\s+that)\b"
    r"|\(not\s+\w+\)"
    r"|nothing\s+(?:is\s+wrong|to\s+worry)"
)
_KNOWN = re.compile(rf"{_DESCRIBES}|{_SAYS_NOTHING_ELSE}", re.IGNORECASE)

_CUTS_DOWN = re.compile(rf"{SHOULD_BE}\s+(?:limited|skipped|stopped)\b", re.IGNORECASE)


def orders_none(instruction: str) -> bool:
    """ "Take no baths" looks like a step and is a don't, unlike "take no more than 8 pills"."""
    return _ORDERS_NONE.match(instruction) is not None


def bans_its_subject(instruction: str) -> bool:
    """ "Work when you have a drain is on hold", which opens like "Work on your balance"."""
    sentence = _SUBJECT_AND_BAN.fullmatch(_without_harmless_words(instruction))
    if sentence is None or not is_a_subject(sentence["subject"]):
        return False
    return _NEGATION.search(sentence["ban"]) is not None


def asks_for_less(instruction: str) -> bool:
    """ "Salt should be limited", which can read as a step and as a don't."""
    return _CUTS_DOWN.search(main_sentence(instruction)) is not None


def may_forbid_something(instruction: str) -> bool:
    """ "Ice should never touch bare skin" and "Work is on hold", unlike "It may not hurt"."""
    is_told_to = _COMMAND.search(instruction) is not None or orders_none(instruction)
    return is_told_to or _NEGATION.search(_without_harmless_words(instruction)) is not None


def _without_harmless_words(instruction: str) -> str:
    """Without "if it does not hurt", "that won't go away" and "you may not feel hungry"."""
    return main_sentence(_KNOWN.sub(" ", instruction))
