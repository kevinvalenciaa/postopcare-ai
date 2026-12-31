"""Tell a "don't" that fills an instruction from one that may go on to a step.

"Do not drive, lift or swim" is one don't. "Do not smoke, drink 8 glasses of water a day" is not,
and no list of verbs has every step that a sheet can ask for. So this lists what can go on with a
don't. Anything else behind a comma or an "and" may be a step.
"""

from __future__ import annotations

import re

from core.blanks import blanks
from core.headings import ACTIVITY_VERBS
from core.introductions import CROSSES, LEAD_IN, STEP
from core.next_rows import ENDS_OR_GOES_ON, may_go_on_in_the_next_row
from core.quantities import NUMBER
from core.reasons import only_says_why
from core.wording import split_dont

# Things to stay away from. None of these words is something to do, unlike "rest" and "exercise".
_QUALITY = (
    r"(?:hard|heavy|strenuous|vigorous|intense|contact|high-impact|raw|fizzy|carbonated|fried|spicy"
    r"|fatty|greasy|sugary|sweet|salty|salted|crunchy|sharp|hot|cold|alcoholic|tub|swimming|baby"
    r"|dental|legal|sleeping|laundry|grocery|gym|step|sick|tight|bright|loud|steam|ice(?=\s+cream\b))"
)
_THING = (
    r"(?:alcohol|beer|wine|liquor|caffeine|coffee|tea|sodas?|nuts|seeds|popcorn|chips|toast|garlic"
    r"|vegetables|fruits?|dairy|foods?|drinks|beverages|tobacco|nicotine|cigarettes|e-cigarettes"
    r"|drugs|pills|aspirin|ibuprofen|naproxen|sports|exercises?|activit(?:y|ies)|housework|class|skins"
    r"|weights|stairs|ladders|chairs|stools|machines|tools|baths|showers|(?:bath)?tubs?|pools?"
    r"|lakes?|rivers?|oceans?|saunas?|sunlight|sex|intercourse|tampons|creams?|lotions?|powders?"
    r"|ointments?|makeup|jewelry|children|kids|toddlers|pets|bags|baskets|groceries|furniture"
    r"|people|crowds|stress|noise|lights|screens|clothes|clothing|belts|waistbands|straws|opioids"
    r"|milk|cheese|cream|chocolate|onions|beans|cabbage|rooms|laundry)"
)
_THINGS = (
    rf"(?:(?:{_QUALITY}\s+)+{_THING}|(?!exercise\b|weights\b){_THING})(?:\s+{_THING})*"
    rf"{ENDS_OR_GOES_ON}|{_QUALITY}(?=\W*$)"  # "Spicy" in "raw, spicy and fried foods"
)
# A capital can also begin a step that lost its full stop: "Do not smoke, Hydrate". So a name
# counts only in brackets, or where a list of medicines goes on: "alcohol, Xanax and driving".
_NAME = rf"(?!{STEP}|{_THING}\b|\w+ing\b)(?-i:[A-Z][\w-]+(?:\s+[A-Z][\w-]*)*)"
_MEDICINE = rf"(?:(?-i:{_THING})|{_NAME})"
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
# "Your pool", unlike "your dressing should be changed daily" and "walking is fine".
_NEXT_CLAUSE = (
    r"\b(?:until|unless|while|when|if|before|after|that|who|where|which|because|since|so)\b"
)
_SAYS_MORE = (
    r"\b(?:should|must|may|can|could|will|needs?|has|have|is|are|was|were|helps?|\w+n't"
    r"|(?<!not\s)(?:ok|okay|fine|safe|allowed|encouraged|recommended))\b"
)
_WITH_NO_MORE_SAID = rf"(?!(?:(?!{_NEXT_CLAUSE}).)*{_SAYS_MORE})"
_ONE_OF_THEM = (
    r"(?:an?|the|any|anything|other|your|some|these|those|similar|more\s+than|another)\b"
    rf"{_WITH_NO_MORE_SAID}"
)
_NEVER_ASKED = r"(?:drive|smoke|vape|drink\s+alcohol|use\s+e-cigarettes)(?=\W*$|\s+(?:while|or)\b)"
_LENGTH_OR_AMOUNT = (
    r"(?:(?:for|about|around|usually|up\s+to|at\s+(?:least|most)|the\s+first)\s+)*"
    rf"{NUMBER}(?:\s*[a-z]+)?{ENDS_OR_GOES_ON}"
)
# "For the rest of your life". It has to end there: "for the first week sleep on your back".
_TIME_IN_WORDS = (
    r"for\s+(?:life|(?:(?:the|your|an?|at\s+least|another|several|few|first|next|whole|entire"
    r"|rest\s+of)\s+)+(?:day|night|week|month|year|life)s?)"
    r"(?:\s+after\s+(?:your\s+)?(?:surgery|operation))?"
    r"(?=\W*$)"
)
_SAYS_WHEN_OR_WHY = (
    r"(?:(?:until|till)(?!\s+then\b)|unless|while|whether|because|since|in\s+case|even|not|nor"
    r"|as\s+(?:it|this|that|these|they|long|you)|so\s+(?:that\s+)?(?:it|you)\s+(?:don't|won't)"
    r"|for\s+(?:as\s+long\s+as|now\b|good\b|example|instance)|at\s+any\s+time|with\s+or\s+without"
    r"|see\s+(?:below|above|page|(?:the\s+)?\w+\s+warning)|like|such\s+as|including|especially|which|that\s+includes|is\s+(?:illegal|unsafe))\b"
)
# "Or your dressing should be changed daily", unlike "or your cut may open".
_SOMEONE_MUST = (
    r"(?:you\s+(?:can|may|should|must)"
    r"|(?:we|it|they|(?:your|the)(?:\s+\w+){1,3})\s+(?:needs?|must|should|ha(?:s|ve)\s+to))\b"
)
_ONE_WORD_MORE = r"(?:\w+ly|mg)(?=\W*$)"
_GOES_ON = re.compile(
    rf"(?:or\s+)?(?:{_THINGS}|{_ONE_OF_THEM}|{_NEVER_ASKED}|{_LENGTH_OR_AMOUNT}"
    rf"|{_TIME_IN_WORDS}|{_SAYS_WHEN_OR_WHY}|{_ONE_WORD_MORE})|or\s+(?!{_SOMEONE_MUST})",
    re.IGNORECASE,
)
_OR_SOMEONE_MUST = re.compile(rf"\bor\s+{_SOMEONE_MUST}", re.IGNORECASE)

# "Avoid bending and twisting". "Do not lie flat, propping up your head" asks for something.
_NAMES_WHAT_TO_AVOID = re.compile(r"\b(?:avoid(?:ing)?|no|from)\s+$", re.IGNORECASE)
_DOING_SOMETHING = r"(?!(?:bring|ring|sing|swing|cling|sting|string|sling|wring)\b)\w+ing\b"
_HOW_OFTEN = r"\b(?:a\s+day|daily|each|every|times|once|twice|slowly|gently|instead)\b"
_ALSO_AVOIDED = re.compile(
    rf"(?:{_QUALITY}\s+)*{_DOING_SOMETHING}{_WITH_NO_MORE_SAID}(?!.*{_HOW_OFTEN})", re.IGNORECASE
)
# In "Avoid perfume and hairspray", the "and" shows that a few words name one more thing, unless
# they may start a step or sound like good advice: "Avoid salt and hydrate", "and short walks".
_STARTS_A_STEP = (
    rf"(?:{STEP}|(?:sip|hydrate|gargle|rinse|clean|cover|wrap|raise|prop|ice|breathe|relax|support"
    r"|always|please|wait|leave|watch|alert|do|go|get|make|have|be|come|bring|see|tell|check"
    r"|follow|continue|finish|begin|move|return|switch|choose|pick|plan|schedule|protect|practice"
    r"|add|increase|limit|swish|soak|massage|squeeze|wiggle|reapply|bend|lift|roll|turn|reach"
    r"|push|pull|stretch\s+\w+|dry\s+(?:it|off|gently|well)"
    r"|drink\s+(?!(?:for|after|before|until)\b)\w+)\b)"
)
_SOUNDS_GOOD = (
    r"(?:light|short|gentle|soft(?!\s+drinks)|loose|warm|cool|clear|regular|normal|plenty|lots"
    r"|more|extra|fresh|healthy|bland)\b"
)
_ONE_MORE_THING = re.compile(
    rf"(?!{_STARTS_A_STEP}|{_SOUNDS_GOOD}|.*{_HOW_OFTEN}){_WITH_NO_MORE_SAID}"
    r"(?-i:[a-z])[\w'-]*(?:\s+(?!(?:the|your|an?|it|them)\b)[\w'-]+){0,2}?"
    rf"{ENDS_OR_GOES_ON}",
    re.IGNORECASE,
)
_ENDS_WITH_AND = re.compile(r"\band\b[^,]*$", re.IGNORECASE)
_AS_TOLERATED = re.compile(
    r"\bas\s+(?:tolerated|able|comfortable|desired|you\s+like)\b", re.IGNORECASE
)
# "Until you can turn your head and are off pain medicine"
_WAITS = re.compile(r"\b(?:until|unless|if|when|while|before)\b", re.IGNORECASE)
_ALSO_WAITS_FOR = re.compile(
    r"(?:is|are|has|have\s+(?:healed|closed|stopped|been|seen|had)|you(?:'re|'ve|\s+are|\s+have)"
    r"|it(?:'s|\s+is|\s+has)|we(?:'ve|\s+have|\s+say|\s+tell)"
    r"|your\s+(?:surgeon|doctor|nurse|insurance)\b.*\b(?:has|says|tells|that)"
    r"|can|feel\s+(?:alert|better|well|strong)|(?:healed|closed|dry)(?=\W*$))\b",
    re.IGNORECASE,
)

# The last "or" in "drive, lift or swim" makes all of it one don't. "Sip water or juice" can still
# be a step, so several words count only if none of them starts one, or if "or" or the next verb
# shows that they belong to a list.
_ITEM = (
    rf"(?=\S)(?!{_SAYS_WHEN_OR_WHY}|(?:for|after|before|if|when)\b)"
    rf"(?:(?!{_HOW_OFTEN}|\d(?!\d*\s*(?:degrees|pounds|lbs?)\b)|\bor\b)[^,])+?"
)
_NO_STEP = rf"(?!{STEP}|(?:sip|hydrate|gargle|prop|switch|choose|relax|breathe|do\s+your)\b)"
_BANNED_VERB = (
    rf"(?:{ACTIVITY_VERBS}|chew|spit|blow|rub|scratch|sneeze|sign|shave|douche|ride"
    r"|wear\s+(?:tight|contact|high|makeup|jewelry))\b"
)
_WORD = rf"(?:{_NEVER_ASKED}|{_THINGS}|[\w'-]+(?=\s*,|\s+or\b))"
_LAST_ITEM = (
    rf"(?!{_SAYS_WHEN_OR_WHY}|(?:for|after|before|if|when|at|you|it)\b)(?![^,]*{_HOW_OFTEN})"
    rf"(?!(?:(?!{_NEXT_CLAUSE}).)*\b(?:is|are)\s+(?:ok|okay|fine|safe|allowed|best|better)\b)"
)
_OR_LIST = re.compile(
    rf",\s*(?:{_ITEM}(?:,\s*{_ITEM})*(?:\s*,\s*or\s+|\s+or\s+(?={_BANNED_VERB}|{_DOING_SOMETHING}))"
    rf"|{_WORD}(?:,\s*{_WORD})*\s+or\s+"
    rf"|{_NO_STEP}{_ITEM}(?:,\s*{_NO_STEP}{_ITEM})*\s*,?\s+or\s+{_NO_STEP}){_LAST_ITEM}",
    re.IGNORECASE,
)

_JOINT = re.compile(r"\s*,(?!\d{3}\b)\s*(?:and\s+)?|\s+and\s+", re.IGNORECASE)
_ASIDE = re.compile(r"\s*[(\[]([^()\[\]]*)[)\]]")
_STARTS_ANOTHER = re.compile(
    r"[(\[]|(?<!\w)&|&(?!\w)|\.\.|…|\b(?:plus|also|by\s+\w+ing)\b"
    r"|(?<!\buntil\s)(?<!\bbefore\s)\bthen\b"
    r"|(?<!\bsay\s)(?<!\bsays\s)(?<!\bdo\s)\bso\b(?!\s+(?:that\s+)?(?:it|you)\s+(?:don't|won't)\b)",
    re.IGNORECASE,
)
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


def is_only_a_dont(instruction: str) -> bool:
    """Whether an instruction is a clear "don't", and nothing in it can be a step."""
    parts = split_dont(instruction)
    return parts is not None and not _may_hold_a_step(*parts)


def only_keeps_away(instruction: str) -> bool:
    """ "Stay out of the sun", and "do not smoke, and stay away from people who do"."""
    if _keeps_away(instruction):
        return True
    first, *others = _AND_KEEPS_AWAY.split(instruction)
    return bool(others) and is_only_a_dont(first) and all(map(_keeps_away, others))


def _keeps_away(instruction: str) -> bool:
    opening = _KEEPS_AWAY.match(instruction)
    if opening is None:
        return False
    # "Stay out of the pool or ice the knee" has no "do not" that the "or" could go on with.
    rest = _OR.sub(", ", instruction[opening.end() :])
    return not _may_hold_a_step(opening[0], rest)


def _may_hold_a_step(opening: str, rest: str) -> bool:
    rest = _without_shorthand(rest)
    added = []
    while aside := _ASIDE.search(rest):  # the innermost one first
        if not _ONLY_NAMES.fullmatch(aside[1].strip()):
            added += _JOINT.split(_with_or_lists_joined(aside[1]))
        rest = rest[: aside.start()] + rest[aside.end() :]
    rest = _LIST_OF_RISKS.sub("falls", _NAMES_IN_A_LIST.sub("alcohol", rest))
    rest = _with_or_lists_joined(rest)
    if not added and not _A_WORD.search(rest):
        return False
    if (
        _STARTS_ANOTHER.search(rest)
        or _OR_SOMEONE_MUST.search(rest)
        or may_go_on_in_the_next_row(rest)
    ):
        return True
    added += _JOINT.split(rest)[1:]
    return not all(_goes_on(part, opening, rest) for part in added if part.strip(" .,"))


def _with_or_lists_joined(text: str) -> str:
    # Without an "or", the search would only try every comma of a long list in vain.
    return _OR_LIST.sub(" or ", text) if _OR.search(text) else text


def _without_shorthand(text: str) -> str:
    """ "With" for "w/", "for" for "x", and a word for a blank to fill in."""
    for blank in blanks(text):
        text = text.replace(blank, "some", 1)
    text = _X_TIMES.sub(" for ", _WITH.sub("with ", text))
    return _CROSS_BEHIND.sub("", text)


def _goes_on(part: str, opening: str, rest: str) -> bool:
    if _AS_TOLERATED.search(part):
        return False
    return bool(
        _GOES_ON.match(part)
        or is_only_a_dont(part)
        or only_says_why(part)
        or (_NAMES_WHAT_TO_AVOID.search(opening) and _is_also_avoided(part, rest))
        or (_WAITS.search(rest) and _ALSO_WAITS_FOR.match(part))
    )


def _is_also_avoided(part: str, rest: str) -> bool:
    is_in_a_list = _ENDS_WITH_AND.search(rest) is not None
    return bool(_ALSO_AVOIDED.match(part) or (is_in_a_list and _ONE_MORE_THING.match(part)))
