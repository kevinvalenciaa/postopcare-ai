"""Tell advice, such as "Do not drive", from what may be a reason to get help, such as "Pus".

No list has every sign. So this one has the words that surely are advice, and anything else may be a
sign.
"""

from __future__ import annotations

import re

from core.cases import is_a_command, tells_about_a_case
from core.checks.medicines import names_a_medicine
from core.checks.warning_signs import names_a_sign
from core.headings import is_heading
from core.list_headings import names_an_activity
from core.often_banned import is_often_banned
from core.one_rule import SYMPTOM
from core.wording import straight_quotes

# What a patient may notice.
_NOTICES = re.compile(
    rf"\b(?:{SYMPTOM}|faint\w*|dizz\w+|numb|confus\w+|seizures?|hives|stroke|jaundice"
    r"|(?:foul|bad)[- ]smell\w*|smells?|vomits?|throws? up|pass(?:es|ed)? out|short of breath"
    r"|(?:less|more|worse|faster|slower|harder) than (?:usual|normal|before)|too (?:much|little)"
    r"|(?:hard|unable|not able|difficult\w*) (?:to|\w+ing)|worse\w*|sudden\w*"
    r"|(?:turn\w*|look\w*|gets?|getting|is|are) (?:very )?(?:blue|pale|red|white|gray|purple|black"
    r"|yellow|cold|hot|warm|hard|swollen|loose|wet|soaked|infected|stuck)"
    r"|(?:opens?|falls?|comes?|coming|falling|breaks?) (?:up|out|apart|off|open|loose))\b",
    re.IGNORECASE,
)
_PAIN_PILLS = re.compile(r"\bpain ?(?:pills?|killers?|relievers?|medic\w+|meds)\b", re.IGNORECASE)
_WHAT_THE_BODY_DOES = re.compile(
    r"(?:be able|breathe|feel|get (?:better|enough|warm)|hear|heal|improve|keep (?:\w+ )?down"
    r"|know|move your|pass|pee|poop|recogni[sz]e|remember|see|sense|sleep|stay awake|stop"
    r"|swallow|think|urinate|wake)\b",
    re.IGNORECASE,
)

_FIRST_WORDS = re.compile(
    r"\W*(?:(?:please|also|always|then|just|only|slowly|gently|(?:be sure|remember|try) (?:not )?to"
    r"|make sure(?: to| that)?)\b[\s,]*)+",
    re.IGNORECASE,
)
_BAN = re.compile(
    r"\W*(?:you )?(?:do not|don't|never|(?:should|must|may) not|shouldn't) ", re.IGNORECASE
)
_AVOIDS = re.compile(
    r"\W*(?:avoid|stay away from|keep away from|no more than|limit)\b", re.IGNORECASE
)
_NONE_OF_IT = re.compile(
    r"\W*no (?P<what>.+?)(?=\W*$|[,;]| (?:for|until|till|unless|after|before|while|during|over"
    r"|heavier|more|in|on|at|with|without|this|the)\b)",
    re.IGNORECASE,
)
_NOT_YET_ALLOWED = re.compile(
    r"(?:solid |spicy |fried |fatty |hard |hot )?(?:foods?|meals|drinks?|caffeine|coffee|soda"
    r"|straws?|work|school|exercis\w+|sitting|bending|stairs|travel\w*|pushing|pulling|jewelry"
    r"|lotions?|creams?|powders?|deodorant|shav\w+|showers?|crossing)\b",
    re.IGNORECASE,
)
_ALLOWS_OR_ORDERS = re.compile(
    r"\W*(?:you (?:may|can|should|must|need to|have to|will need to)"
    r"|(?:it is |it's )?(?:ok|okay|fine|safe) to) (?P<what>.+)",
    re.IGNORECASE,
)
_TELLS_ABOUT_CARE = re.compile(
    r"\W*(?:(?:we|our \w+|(?:your|a|the) (?:\w+ )?(?:doctor|surgeon|nurse|therapist|team|office"
    r"|pharmacist))\b|(?:your |the )?(?:\w+ )?(?:follow-?\s?up|visit|appointment)s?\b)",
    re.IGNORECASE,
)
_TELLS_WHAT_TO_EXPECT = re.compile(
    r"\b(?<!not )(?:normal|common|expected|usual)(?: (?!.*\bif\b)|\W*$)"
    r"|\byou (?:may|might|will)(?: still| also)? (?:be|feel|get|have|notice|see)\b"
    r"|\b(?:will|should|may|might) (?:\w+ )?(?:go away|get better|fade|heal|improve|dissolve"
    r"|fall off|come off|ease|last|take)\b",
    re.IGNORECASE,
)
# "Clear or pink fluid may leak for the first few days", unlike "Some trouble breathing may start for
# the first few days" and "Bleeding may start in the first week"
_TELLS_HOW_IT_STARTS = re.compile(
    r"(?:(?:some|a little|mild|slight|light|clear|pink|or|and) )+"
    r"(?:fluid|drainage|swelling|bruising|soreness|itching|tiredness) (?:may|might|will)"
    r" (?:appear|come|continue|drain|last|leak|ooze|show|start|stay)"
    r"(?: from (?:your|the) (?:cuts?|wounds?|incisions?|stitches|arm|foot|hip|knee|leg|shoulder))?"
    r" for the first (?:few |\d+ )?(?:days?|weeks?)\W*",
    re.IGNORECASE,
)
_HAS_TO = re.compile(
    r"\W*(?:your|the|this|these) (?:[\w-]+ ){1,4}(?:should|must|has to|have to|needs? to|can|may) ",
    re.IGNORECASE,
)
_IN_SOME_TIME = (
    r"(?:(?:in|after) (?:about )?\d+(?:(?: to |-|–| or )\d+)? (?:days?|weeks?)|on day \d+)"
)
_AT_A_VISIT = r"at (?:your|the) (?:\w+ )?(?:visit|appointment|check-?up)"
_TELLS_WHEN_THEY_COME_OUT = re.compile(  # unlike "Stitches come out" and "in 2 places"
    r"(?:(?:your|the) )?(?:stitches|sutures|staples) (?:will )?(?:come|(?:are|be) taken) out"
    rf" (?:{_IN_SOME_TIME}|{_AT_A_VISIT})(?: after (?:your )?surgery)?\W*",
    re.IGNORECASE,
)
_ALLOWS_LATER = re.compile(  # "Desk work: OK after 1 week.", unlike "Trouble walking"
    r"(?:(?:desk|office|light|gentle|easy|heavy|normal) )*(?P<activity>\w+)(?::| is)"
    r" (?:ok|okay|fine|safe|allowed)"
    r" (?:after|from|in) \d+ (?:days?|weeks?|months?)(?: after (?:your )?surgery)?\W*",
    re.IGNORECASE,
)
# "Have chills", "Get dizzy" and "Cough up blood" start like "Have someone drive you home".
_MAY_NOT_BE_A_COMMAND = re.compile(
    r"\W*(?:have|get|change|cough|start|stop|help|stand|lose|see|turn|sleep|keep|drink|eat|walk"
    r"|rest|limit)\b(?P<rest>.*)",
    re.IGNORECASE,
)
_NAMES_A_CHANGE = re.compile(
    r"\W*(?:(?:change|cough|help|limit|rest)\s+(?:in|of|or|that|which|with)"
    r"|stop\s+(?:being|breathing|going|making|moving|passing|responding))\b",
    re.IGNORECASE,
)
# These verbs are too rare to be in the list of commands.
_RARE_ORDERS = re.compile(r"\W*(?:know your|find a hobby)\b", re.IGNORECASE)
# "Pump your feet 10 times every hour", unlike "Exercise for 5 minutes leaves you short of breath"
_ORDERS_AN_EXERCISE = re.compile(
    r"\W*(?:pump your (?:feet|foot|ankles?)|exercise for \d+ minutes)"
    r"(?:,? (?:up and down|\d+|once|twice|times|a|an|the|each|every|per|on|in|at|or|to|for|most|all"
    r"|minutes?|hours?|days?|daily|weeks?|mornings?|evenings?|nights?|while|when|you are|awake"
    r"|sitting|resting|lying down|in bed))*\W*",
    re.IGNORECASE,
)
_LABEL = re.compile(r"(?P<label>[^:.]{1,40}):\s+")


def names_a_symptom(text: str) -> bool:
    """ "Vomiting" and "Your leg turns blue", as far as the list goes."""
    plain = _PAIN_PILLS.sub("pills", straight_quotes(text))
    return names_a_sign(plain) or _NOTICES.search(plain) is not None


def is_surely_advice(text: str) -> bool:
    """ "Do not drink alcohol", "You may shower" and "Swelling is normal", unlike "No urine"."""
    plain = " ".join(straight_quotes(text).split())
    if tells_about_a_case(plain) or _TELLS_WHAT_TO_EXPECT.search(plain):
        return True
    if _TELLS_WHEN_THEY_COME_OUT.fullmatch(plain) or _TELLS_HOW_IT_STARTS.fullmatch(plain):
        return True
    if _allows_an_activity_later(plain):
        return True
    label = _LABEL.match(plain)
    plain = _FIRST_WORDS.sub("", plain[label.end() if label else 0 :], count=1)
    if ban := _BAN.match(plain):
        return not _is_about_the_body(plain[ban.end() :])
    if allowed := _ALLOWS_OR_ORDERS.match(plain):
        return not _is_about_the_body(allowed["what"])
    if none := _NONE_OF_IT.match(plain):
        return _can_be_banned(none["what"])
    if _is_an_order(plain) or _AVOIDS.match(plain) or _has_a_command_after_a_comma(plain):
        return True
    if names_a_symptom(plain):
        return False
    has_a_topic = label is not None and is_heading(label["label"].upper())
    return has_a_topic or _is_about_care(plain)


def _allows_an_activity_later(text: str) -> bool:
    allowed = _ALLOWS_LATER.fullmatch(text)
    return allowed is not None and names_an_activity(allowed["activity"])


def _is_about_care(text: str) -> bool:
    """ "The splint should stay dry", "Driving after 1 week" and "Tylenol every 6 hours"."""
    return bool(
        _HAS_TO.match(text)
        or _TELLS_ABOUT_CARE.match(text)
        or names_an_activity(text)
        or names_a_medicine(text)
    )


def _is_about_the_body(rest: str) -> bool:
    """ "Do not pass gas" goes on with "if you", and nobody can be told not to."""
    return _WHAT_THE_BODY_DOES.match(rest) is not None


def _can_be_banned(what: str) -> bool:
    if names_a_symptom(what):
        return False
    is_known = is_often_banned(what) or names_an_activity(what) or names_a_medicine(what)
    return is_known or _NOT_YET_ALLOWED.match(what) is not None


def _is_an_order(text: str) -> bool:
    if _RARE_ORDERS.match(text) or _ORDERS_AN_EXERCISE.fullmatch(text):
        return True
    if _NAMES_A_CHANGE.match(text):
        return False
    if unclear := _MAY_NOT_BE_A_COMMAND.match(text):
        return is_a_command(text) and not names_a_symptom(unclear["rest"])
    return is_a_command(text)


def _has_a_command_after_a_comma(text: str) -> bool:
    """ "At night, wear the splint", unlike "Chills, get dizzy"."""
    first, comma, rest = text.partition(", ")
    return bool(comma) and not names_a_symptom(first) and _is_an_order(rest)
