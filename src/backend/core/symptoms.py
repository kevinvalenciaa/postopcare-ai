"""Words for what a patient may notice, such as "You feel faint" and "Your leg turns blue".

No list has every symptom. So use this to keep a row or to ask about it, never to drop one.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.one_rule import SYMPTOM
from core.wording import straight_quotes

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


def names_a_symptom(text: str) -> bool:
    """ "Vomiting" and "Your leg turns blue", as far as the list goes."""
    plain = _PAIN_PILLS.sub("pills", straight_quotes(text))
    return names_a_sign(plain) or _NOTICES.search(plain) is not None
