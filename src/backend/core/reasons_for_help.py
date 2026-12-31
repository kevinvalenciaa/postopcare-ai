"""Whether a sentence gives a reason to get help: "if your cut opens", unlike "if you need a refill".

Each part of a condition counts on its own, because "if you have questions or a new rash" gives a
reason too. A part is a reason unless it is surely none: a warning that isn't on "Get help" can
hurt someone.
"""

from __future__ import annotations

import re
from itertools import takewhile

from core.one_rule import SYMPTOM

AT_ONCE = (
    r"(?:right away|immediately|at once|straight away|promptly|urgently|without delay|help fast"
    r"|as soon as possible|(?<!from )now|the same day)"
)
_AT_ONCE = re.compile(
    rf"\b(?:{AT_ONCE}|(?:do not|don't) (?:wait|delay|hesitate|put off))\b", re.IGNORECASE
)

_CONDITION = re.compile(
    r"\b(?:if|whenever|should you|at the first|in case(?: of)?|in the event of"
    r"|(?:when|once|as soon as|any ?time)(?= you (?:feel|have|notice|see|faint)\b))\b",
    re.IGNORECASE,
)
_ASKS_WHETHER = re.compile(
    r"\b(?:ask(?! for\b| to be\b)(?: \w+){0,6}|find out|to see|check) if\b", re.IGNORECASE
)

# "If you have a cough, a rash or hives, call us": the condition ends before "call us".
_ENDS_A_LIST = re.compile(r"\s*(?:[\w'-]+ ){0,3}(?:and|or)\b", re.IGNORECASE)
_JOINT = re.compile(
    r"(?:\s*(?:[,;]|\b(?:and/or|and|or|but|because|since|that|then)\b)\s*)+(?:(?:if|when)\b\s*)?",
    re.IGNORECASE,
)
_SAYS_WHAT_TO_DO = re.compile(
    r"(?:(?:please|then|just|also) )*(?:call|phone|ring|dial|contact|notify|tell|text|message|page"
    r"|email|talk|speak|check|ask|go to|come (?:back|in|see|to)|let|reach|visit|send|give|leave"
    r"|bring|we|our)\b",
    re.IGNORECASE,
)

_NAMES_A_SYMPTOM = re.compile(
    rf"\b(?:{SYMPTOM}|falls?|problems?|hives|side effects?|\w+ reactions?)\b"
    r"(?! (?:medic\w+|pills?|pump|patch|drops|relievers?|thinners?|pressure|sugar|tests?))",
    re.IGNORECASE,
)

# What the patient may want to talk about, and the few words that can stand before it. "Your cut
# opens before your appointment" is about the cut.
_HAS_OR_CHANGES = (
    r"(?:you|still|do|have|need|want|wish|would|like|may|might|can|can't|cannot|not|don't|to|will"
    r"|are|be|late|for|keep|make|miss|change|cancel|move|schedule|get|run|out|of|about|with|any"
    r"|some|an?|the|your|our|more|other|further|additional|another|new|next|first|follow-?up)"
)
_TOPIC = re.compile(
    rf"(?:{_HAS_OR_CHANGES} )*(?:[\w-]+ )?(?:questions?|concerns?|comments?|refills?|appointments?"
    r"|reschedule|paperwork|insurance)\b",
    re.IGNORECASE,
)
_ABOUT = re.compile(r"\b(?:about|regarding|with|on|for)\b", re.IGNORECASE)
_IS_CONCERNED_ABOUT_HEALTH = re.compile(
    rf"\bconcerns? (?:about|with|over|regarding) .*?\b(?:{SYMPTOM}|side effects?|reactions?"
    r"|heal\w*|infect\w+|(?:cuts?|incisions?|wounds?|scars?|stitches|staples|skin|drain)"
    r"(?! care\b))\b",
    re.IGNORECASE,
)

# What is true of the patient or of the day.
_TO_ARRANGE = (
    r"to (?:arrange|cancel|change|discuss|drive|exercise|fly|get(?! up)|go|have|know|learn|leave"
    r"|lift|make|move|pick up|return|schedule|see|speak|start|stop|switch|talk|travel|try|use|work)"
)
_FACT = re.compile(
    r"(?:needed|possible|necessary)\b"
    r"|your (?:job|work) (?:involves|requires|includes)\b"
    r"|(?:you )?(?:(?:still|also|already|currently) )?(?:"
    r"(?:do not|don't) have one\b|(?:will|are going to) be late\b"
    r"|are (?:not sure|unsure) (?:whether|if|how|what|which|about)\b"
    rf"|(?:need|have|want|wish|would like|plan) {_TO_ARRANGE}\b"
    r"|(?:need|want|wish|would like|plan)\b(?! to\b)"
    r"|(?:live|smoke|drink|use|take|are taking|are on|are pregnant)\b"
    r"|feel (?:ready|well|better|able|up to|strong(?: enough|$))\b"
    r"|have (?:an? |any )?(?:\w+ )?(?:stairs|steps|pets|children|diabetes)\b"
    r"|have (?:an? |any )?(?:\w+ )?allerg(?:y|ies)(?: to\b|$)"
    r"|have (?:an? )?(?:staples|stitches|sutures|drain|catheter|cast|splint|stent)\b(?! \w))",
    re.IGNORECASE,
)
_IS_A_REASON_AFTER_ALL = re.compile(  # "you use more than one pad an hour"
    r"\b(?:more|too (?:much|many)|extra|double|worse|wrong|by (?:mistake|accident)|use up"
    r"|breath\w*|(?:hurt|harm|kill|cut) yourself"
    r"|(?:not sure|unsure) .*(?:serious|normal|infected|emergency|heal\w*|looks?|cut|wound)"
    r"|(?:use|go to) the (?:bathroom|toilet)"
    r"|change (?:the|your|an?) (?:bandage|dressing|pad|gauze))\b",
    re.IGNORECASE,
)
# Help at home is enough for these. "Tell your surgeon if you have trouble climbing stairs" isn't.
_NEEDS_A_HAND = re.compile(
    r"(?:you )?have trouble (?:putting on|getting (?:dressed|on|in|into)|dressing|reaching|bathing"
    r"|showering|climbing|lifting)\b",
    re.IGNORECASE,
)
_NAMES_THE_CLINIC = re.compile(
    r"\b(?:us|doctor|surgeon|nurse|provider|physician|team|office|clinic|hospital)\b",
    re.IGNORECASE,
)

# What can follow a fact or a topic without a reason in it: "if you have stairs or pets". Another
# word may start a reason: "if you have a drain and it turns green".
_MORE_OF_THE_SAME = frozenset(
    """
    a about alone an any at back for from have home in more my need new of on other our some still
    take taking the to use want with you your
    apnea asthma blood breastfeeding cancer condition diabetes disease glaucoma heart high kidney
    liver low lung nursing pacemaker pregnant pressure sleep
    antibiotics aspirin herbal herbs ibuprofen insulin medication medications medicine medicines
    pills products steroids supplements tablets thinner thinners vitamins
    alcohol chew drink smoke tobacco vape
    car care cat child children diet dog gym help job kids pets ride school shower stairs steps
    work
    appointment bill card copy date directions feedback form forms insurance letter note papers
    prescription records recovery refill refills results surgery time visit
    brace cane cast catheter crutches drain splint staples stitches sutures walker wheelchair
    bending cancel carrying change disability distance drive driving duty exercise far fly go hard
    heavy hours labor lift lifting like long lot night physical play reaching reschedule return
    return-to-work short-term sports standing travel way
    """.split()
)


def has_a_reason(sentence: str) -> bool:
    if _AT_ONCE.search(sentence):
        return True
    is_for_the_clinic = _NAMES_THE_CLINIC.search(sentence) is not None
    goes_on = False  # "if you have stairs or pets": what holds for the first holds for the next
    for part in _parts_of_the_condition(_ASKS_WHETHER.sub("", sentence)):
        if _is_a_topic(part):
            goes_on = bool(_ABOUT.search(part) or _is_a_fact(part))
        elif _is_a_fact(part) or (_NEEDS_A_HAND.match(part) and not is_for_the_clinic):
            goes_on = True
        elif not (goes_on and _is_more_of_the_same(part)):
            return True
    return False


def _parts_of_the_condition(sentence: str) -> list[str]:
    condition = _CONDITION.search(sentence)
    if condition is None:
        return []
    rest = sentence[condition.end() :]
    comes_first = re.search(r"\w", sentence[: condition.start()]) is None
    first, *others = _JOINT.split(_before_the_advice(rest) if comes_first else rest)
    parts = [first, *takewhile(lambda part: not _SAYS_WHAT_TO_DO.match(part), others)]
    return [part.strip(" .!?()") for part in parts]


def _before_the_advice(rest: str) -> str:
    """ "you have a cough, a rash or hives" from "you have a cough, a rash or hives, call us"."""
    rows = rest.split(":")[0].split(",")
    in_the_list = [number for number, row in enumerate(rows) if _ENDS_A_LIST.match(row)]
    return ",".join(rows[: max(in_the_list, default=0) + 1])


def _is_a_topic(part: str) -> bool:
    return _TOPIC.match(part) is not None and not _IS_CONCERNED_ABOUT_HEALTH.search(part)


def _is_a_fact(part: str) -> bool:
    return _FACT.match(part) is not None and not _IS_A_REASON_AFTER_ALL.search(part)


def _is_more_of_the_same(part: str) -> bool:
    words = re.findall(r"[a-z'-]+", part.lower())
    return _MORE_OF_THE_SAME.issuperset(words) and not _NAMES_A_SYMPTOM.search(part)
