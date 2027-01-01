"""Find what may turn a "don't" around: "baths, short showers only", or a step without its comma.

"Until you can walk" and "unless we say it's fine" have the same words, but belong to the don't.
"""

from __future__ import annotations

import re

from core.dont_words import OR_ELSE
from core.introductions import STEP
from core.quantities import NUMBER

_OK = (
    r"(?:ok|okay|fine|allowed|permitted|encouraged|recommended|welcome|good|great|better|best"
    r"|alright|safe)"
)
_MAY = r"(?:can|could|may|might|should|must|will|would|needs?|ha(?:s|ve)\s+to)"
_A_POINT_IN_TIME = (
    rf"(?:tomorrow|today|tonight|then|midnight|noon|bedtime|surgery|{NUMBER}|\w+day\b"
    r"|(?:your|the)\s+(?:\w+\s+)?(?:visit|checkup|appointment|surgery|operation|morning|evening))"
)
_CONDITION = (
    r"(?:until|till?|unless|else|anything|something|everything|before|if|when|while|where|whether|what|how|than|that|who|which"
    r"|says?|tells?\s+you|long\s+as|much\s+as|soon\s+as)"
)
_REASON = r"(?:because|since|as|so|in\s+case)"
_A_FEW_WORDS = rf"(?:(?!{_A_POINT_IN_TIME})(?!(?:{_OK}|only|instead|just)\b)[\w'-]+\s+){{0,7}}?"
# "Until your surgeon says it is fine to drive" and "because it can tear"
_BELONGS_TO_IT = re.compile(
    rf"\b{_CONDITION}\s+{_A_FEW_WORDS}(?:{_MAY}|is|are|feels?|says?|'s|'re)\b"
    rf"(?:\s+(?:(?:it|this|that|you|(?:your|the)\s+\w+)(?:'s|'re|\s+(?:is|are))\s+)?(?:\w+ly\s+)?{_OK}\b(?:\s+to\s+\w+)?"
    rf"|\s+(?:you|it)\s+{_MAY}\b)?"
    rf"|\b{_CONDITION}\s+(?:it|this|that|you|they)(?:'s|'re)\s+{_OK}\b(?:\s+to\s+\w+)?"
    rf"|\b{_CONDITION}\s+(?:{_OK}|needed|possible)\b"
    rf"|\b{_CONDITION}\s+(?:you|I|we|they|your\s+\w+)\s+(?:still\s+|also\s+)?(?:{STEP}|{_MAY}\b)"
    rf"|\b{OR_ELSE}"
    rf"|\b{_REASON}\s+{_A_FEW_WORDS}(?:{_MAY}|is|are)\b"
    rf"|\b(?:not|never|isn't|aren't|for|no)\s+(?:a\s+)?{_OK}\b|\bjust\s+because\b",
    re.IGNORECASE,
)
_TRIES_TO = re.compile(r"^\W*try\s+to\b", re.IGNORECASE)  # "Do not try to drive"
_TURNS = re.compile(
    rf"\b(?:only|instead|rather|just|please|try|stick\s+(?:to|with)|in\s+favou?r\s+of|by\s+\w+ing|as\s+(?:tolerated|able|desired|needed)|(?:is|are)(?!\s+(?:not|illegal|unsafe|bad|dangerous|risky|harmful|too|often|all\s+too)\b)|{_OK}|{_MAY})\b",
    re.IGNORECASE,
)
_OPENS_A_STEP = re.compile(
    rf"(?<=\w\s)(?<!\bor\s)(?<!\bnor\s)(?<!\bcan\s)(?<!\bthat\s)(?<!\bwill\s)(?<!\bhelp\s)"
    rf"(?<!\bemergency\s)(?<!\bone\s)(?<!\bpets\s)(?<!\bbody\s){STEP}",
    re.IGNORECASE,
)


# "Aspirin, which you should stay on"
_ASKS_FOR_IT = re.compile(rf"\bwhich\s+(?:you|we)\s+(?:\w+\s+)?{_MAY}\b", re.IGNORECASE)


def may_turn_around(text: str) -> bool:
    """For the words behind a "do not ", without the parts that come after them."""
    if _ASKS_FOR_IT.search(text):
        return True
    rest = _BELONGS_TO_IT.sub(" that", _TRIES_TO.sub("", text))
    return _TURNS.search(rest) is not None or _OPENS_A_STEP.search(rest) is not None
