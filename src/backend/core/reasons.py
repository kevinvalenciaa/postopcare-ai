"""What can stand beside a "don't" and ask for nothing: why, and what the clinic does.

"Do not cut your stitches. They will be removed at your visit." As with the don'ts, any wording
that isn't listed here may ask for something.
"""

from __future__ import annotations

import re

from core.introductions import STEP
from core.known_steps import opens_like_an_order
from core.names_to_avoid import is_often_done
from core.next_rows import may_go_on_in_the_next_row
from core.quantities import NUMBER

_ADVERB = r"(?:(?:also|often|usually|normally|only|still|just|even|really|very|then)\s+)*"
_MAY = rf"(?:(?:can|could|may|might|will|would|should)\s+)?{_ADVERB}"
_IT = r"(?:it|this|that|these|those|they|both|doing\s+(?:so|this|that))"
_WHAT = rf"(?:{_IT}|(?:(?:the|your|too\s+much)\s+)?(?!(?:you|we)\b)[\w-]+)"

_SOMETHING_BAD = (
    r"(?:bleed(?:ing)?|infections?|pain|swelling|bruis(?:es|ing)|scar(?:s|ring)|gas|cramps"
    r"|(?:blood\s+)?clots?|nausea|vomiting|dizziness|constipation|diarrhea|injur(?:y|ies)|damage"
    r"|problems|complications|irritation|falls)"
)
# "It can make you sleepy", unlike "Ice makes it feel better"
_WORSE = (
    r"(?:bleed|swell|hurt|itch|worse|hard(?:er)?|drowsy|sleepy|dizzy|sick|tired|weak(?:er)?|open|slip"
    r"|tear|fall|cough|throw\s+up|less\s+alert)"
)
_HARMS = (
    rf"(?:causes?|makes?\s+(?:it|them|you|(?:your|the)\s+\w+)\s+(?:very\s+|more\s+)?{_WORSE}"
    rf"|(?:leads?|results?)\s+(?:to|in)|(?:starts?|triggers?)\s+(?={_SOMETHING_BAD}\b)"
    r"|(?:slows?(?:\s+(?:down|or\s+stop))?|stops?)\s+(?:your\s+|the\s+)?(?:healing|recovery|breathing)"
    r"|(?:limits?|reduces?|lowers?)\s+(?:your\s+|the\s+)?(?:blood\s+flow|oxygen)"
    rf"|(?:raises?|increases?)\s+(?:your\s+|the\s+)?(?:risk|chance|(?:blood\s+)?pressure|{_SOMETHING_BAD})"
    r"|(?:delays?|damages?|harms?|hurts?|irritates?|infects?|tears?|loosens?|breaks?|injures?"
    r"|weakens?|thins?|dislocates?|reopens?|opens?|pulls?\s+on|puts?\s+(?:stress|strain|pressure)\s+on)"
    r"\s+(?:it|them|you|your|the)"
    r"|keeps?\s+(?:you\s+(?:up|awake)"
    r"|(?:it|them|(?:your|the)\s+\w+)\s+from\s+(?:healing|closing)))\b"
)
_TAKES_TIME = (
    r"(?:takes?\s+(?:your\s+body\s+)?|is\s+)"
    rf"{_ADVERB}(?:longer|around|about|up\s+to|a\s+few|{NUMBER})\b"
)
_IS_BAD = (
    r"(?:(?:is|are|'s|'re)\s+(?:(?:very|also|too|still)\s+)*"
    r"(?:not\s+(?:safe|allowed|ok|okay|good|healthy|legal)|unsafe|dangerous|harmful|risky|illegal"
    r"|bad\s+for|hard\s+on|off\s+limits)|(?:isn't|aren't)\s+(?:safe|allowed|ok|okay|good))\b"
)
# Unlike "Your sling comes off for exercises"
_COMES_OFF = (
    r"(?:(?:fall|come|peel|wear)s?\s+(?:off|out)"
    r"\s+(?:on\s+(?:its|their)\s+own|by\s+(?:itself|themselves))|dissolves?|goe?s?\s+away)\b"
)
# "Should be changed" and "can be removed" may ask the patient to do it.
_WILL_BE_DONE = rf"will\s+{_ADVERB}be\s+(?:removed|taken\s+(?:off|out)|changed|replaced|checked)\b"
_SAYS_WHY = rf"(?:{_MAY}(?:{_HARMS}|{_COMES_OFF})|{_WILL_BE_DONE}|{_ADVERB}{_IS_BAD})"

_WE = r"(?:we|dr\.?\s+[\w-]+|your\s+(?:surgeon|doctor|nurse|dentist|therapist|(?:care\s+)?team))"
_TELL_YOU = (
    r"(?:tell\s+you|let\s+you\s+know)\s+(?:when|if|whether)\b"
    r"(?:\s+you\s+(?:can|may|should|need(?:\s+to)?)\b"
    r"(?:\s+(?!(?:and|or|so|then|also|plus)\b)\w+)?)?"
)
_THE_BANDAGE = r"(?:it|them|this|that|(?:the|your)\s+\w+)\b"
_TAKE_CARE_OF_IT = (
    r"(?:change|remove|replace|check|see|look\s+at|examine|talk\s+about"
    rf"|take(?:\s+(?:off|out)|(?=.*\s(?:off|out)\b)))\s+{_THE_BANDAGE}"
)
_WE_HELP = (
    rf"{_WE}(?:\s+will|'ll|\s+can)\s+(?:help\s+you|suggest|show\s+you)\b"
    r"(?=(?:(?![,;:]|\b(?:if|when|just|call|then|so)\b).)*$)[\w\s]*"
)
_WE_DO_IT = (
    rf"{_WE}(?:(?:\s+will|'ll)\s+(?:{_TELL_YOU}|{_TAKE_CARE_OF_IT}|do\s+(?:it|that)\b)"
    rf"|\s+(?:wants?|needs?|would\s+like|has|have)\s+to\s+{_TAKE_CARE_OF_IT})"
)
# "You can't steer safely in a sling"
_YOU_CANT = (
    r"you\s+(?:can't|cannot|won't\s+be\s+able\s+to)\s+\w+(?:\s+\w+)?\s+(?:safely|well|properly)\b"
)
_YOU_NEED_NOT = r"you\s+(?:do\s+not|don't)\s+(?:need|have)\s+to\b"
_DO_NOT_WORRY = (
    r"(?:do\s+not|don't)\s+(?:worry|panic|wait(?!\s+until)"
    r"|be\s+(?:afraid|alarmed|concerned|scared|surprised|worried))\b"
)
# "You may feel tired", unlike "Feel free to walk" and "You may feel better if you walk".
_YOU_FEEL = (
    r"you\s+(?:may|might|will|could)\s+(?:(?:also|still|not)\s+)*"
    r"(?:feel(?!\s+free\b)|get\s+full|notice)\b(?!.*\b(?:less|better|stronger|with|without)\b)"
)
# "If you soak it" asks for something, and "If you do" only says it again.
_LEADS_IN = (
    r"(?:together\s+(?=they\b)|(?:(?:over|in)\s+time|for\s+(?:many|most|some)\s+people(?=\s+this\b)|otherwise|usually|sometimes|also|if\s+you\s+(?:do|don't)"
    r"|if\s+(?!you|it\b|ice\b)[^,]+(?!,\s*we\b)),\s*)?"
)
# Behind the reason itself: "at your visit" and "in 1 to 2 weeks", but nothing to do.
_MAY_ASK = (
    r"[,:()&]|\.\.|\b(?:and|plus|also|then|so|by|using)\b"
    r"|(?<!\bbefore\s)(?<!\blike\s)\byou\s+(?!(?:are|come|have\s+had|had|wake)\b)\w+"
    rf"|{STEP}"
)
_HOW_OFTEN = r"\b(?:a\s+day|daily|each|every|times|once|twice)\b"
_NO_STEP = rf"(?:(?!{_MAY_ASK}).)*"
_NOTHING_ELSE = rf"(?:(?!{_MAY_ASK}|{_HOW_OFTEN}).)*"
_AND_MORE = rf"(?:(?:,|,?\s+(?:and|or))\s+(?:{_SAYS_WHY}{_NOTHING_ELSE}|{_SOMETHING_BAD}\b))*"
# "A full laundry basket is too heavy" and "For comparison, a gallon of milk weighs 8 pounds"
_IS_TOO_MUCH = (
    rf"(?:(?!{STEP}|(?:you|we|until|but|than)\b)[\w',]+\s+){{1,14}}?(?:is|are)\s+(?:all\s+)?"
    r"(?:(?:also|still|just|far)\s+)?too\s+(?:heavy|much|hot|hard|strong|rough)"
)
_NOT_EVEN = r"not\s+(?:from|to|even|until|for)\b[^,;:]*"
_HOW_MUCH_IT_IS = (
    rf"(?:for\s+comparison,\s+)?an?\s+[\w\s]+\bweighs\b[\w\s]+|you\s+have\s+an?\s+{NUMBER}[\s-]pound\s+limit\b[\w\s]*"
    r"|[\w\s]+\b(?:already|also)\s+(?:has|have|contains?)\s+(?:it|acetaminophen|tylenol)\b(?:\s+in\s+\w+)?"
    rf"|none(?:\s+at\s+all(?:\s+for\s+{NUMBER}\s+\w+)?)?"
    rf"|{_NOT_EVEN}(?:,\s*(?:and\s+)?{_NOT_EVEN})*"
)
_IS_DANGEROUS = (
    r"[\w\s]+\bcan\s+be\s+(?:dangerous|harmful|deadly)"
    r"(?:\s+when\s+you\s+(?:mix|take|combine|use)\b)?"
)
_YOU_HAVE_TO_BE_ABLE = r"you\s+(?:also\s+)?(?:need|have)\s+to\s+be\s+able\s+to\b"
_ONLY_SAYS_WHY = re.compile(
    rf"{_LEADS_IN}(?:(?:{_WHAT}(?:\s+|(?=')){_SAYS_WHY}|{_IT}\s+{_MAY}{_TAKES_TIME}){_NOTHING_ELSE}{_AND_MORE}"
    rf"|{_WE_HELP}|{_WE_DO_IT}{_NO_STEP}|(?:{_YOU_NEED_NOT}|{_DO_NOT_WORRY}|{_YOU_CANT}|{_YOU_FEEL}){_NOTHING_ELSE}"
    rf"|{_IS_TOO_MUCH}|{_HOW_MUCH_IT_IS}|(?:{_IS_DANGEROUS}|{_YOU_HAVE_TO_BE_ABLE}){_NOTHING_ELSE})\W*",
    re.IGNORECASE,
)
# "Cabin pressure can make it expand, and that can tear the graft", unlike "Loosen the wrap"
_WARNS = re.compile(
    r"(?<=\w\s)(?<!ly\s)(?:bleed|burn|choke|clot|crack|cut\s+into|damage|delay|dislocate|dislodge"
    r"|drop\s+your|expand|fail|faint|infect|irritate|kill|loosen|pop|pull\s+on|rip|rub|ruin|scald"
    r"|scrape|slow|sting|strain|swell|tear|throw\s+up|vomit|weaken)s?\b"
    r"|\b(?:dangerous|deadly|fatal|risky|too\s+\w+|unsafe|worse|wrong)\b"
    r"|\b(?:can|could|may|might|will|would|is|are|causes?|carry|leads?\s+to|starts?)\b.*"
    r"\b(?:bleeding|germs|bacteria|infections?|injur\w+|scars?|swelling|ulcers?|vomiting)\b",
    re.IGNORECASE,
)
_EASES = re.compile(
    r"\b(?:better|call|check|cure\w*|eas(?:e|es|ier|ing)|emergency|er|faster|fights?|goal|heals?|helps?"
    r"|if|instead|keeps?|less|lowers?|needs?|never|no|normal|not|nothing|only|prevents?|protects?"
    r"|reduces?|relie\w+|soothes?|speeds?|stops?|unless|until|visit|when|while|without|911"
    r"|[a-z]+n't)\b",
    re.IGNORECASE,
)
_CLAUSES = re.compile(r"[,;:()]|\b(?:and|so|then|or)\b", re.IGNORECASE)


def _only_warns(sentence: str) -> bool:
    """A statement about harm, with nothing in it that could ease it or ask for something."""
    warns = _WARNS.search(sentence) is not None and _EASES.search(sentence) is None
    clauses = map(str.strip, _CLAUSES.split(sentence))
    return warns and not is_often_done(sentence) and not any(map(opens_like_an_order, clauses))


def only_says_why(instruction: str) -> bool:
    """ "It's not safe", "We will change it" and "You may feel tired" ask for nothing."""
    if may_go_on_in_the_next_row(instruction):
        return False
    return _ONLY_SAYS_WHY.fullmatch(instruction) is not None or _only_warns(instruction)
