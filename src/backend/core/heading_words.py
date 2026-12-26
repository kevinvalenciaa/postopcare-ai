"""The words of a heading that say what its items are for. Every reader of headings shares them.

A heading in none of these is unclear, and never harmless: see core/list_headings.py.
"""

from __future__ import annotations

LISTED = (
    r"(?:things?|activit(?:y|ies)|exercises?|movements?|positions?|foods?|drinks?|items?"
    r"|products?|medicines?|medications?)"
)
TIME_TAIL = r"(?:for|until|after|before|during|while)\b[^:;,.?!]*"

_CANNOT = (
    r"(?:do\s+not|don't|dont|never|cannot|can't|shouldn't|mustn't"
    r"|(?:should|must|may|can)\s+not|(?:won't|will\s+not)\s+be\s+able\s+to)"
)
_ALLOWED = r"(?:allowed|permitted|recommended|encouraged|advised|cleared|safe|fine|ok|okay|a\s+good\s+idea)"
_IS_NOT = r"(?:(?:it|that|this)\s+(?:is\s+not|isn't)|it's\s+not|not)"
_YOU_ARE_NOT = r"you(?:\s+are\s+not|'re\s+not|\s+aren't)"
_COMMANDS_TO_LEAVE_IT = (
    r"(?:(?:should|must|need\s+to|try\s+to)\s+)?avoid|refrain\s+from|steer\s+clear\s+of"
    r"|(?:stay|keep)\s+away\s+from|hold\s+off(?:\s+(?:on|from))?|resist(?:\s+the\s+urge\s+to)?"
    r"|skip|postpone|put\s+off|delay|stop|quit|give\s+up"
    r"|wait\b[^:;.?!]*?\b(?:before(?:\s+you(?:\s+can)?)?|to)"
)
_NOT_TO = (
    r"(?:(?!what\b)[\w']+\s+){0,5}?not\s+to|we\s+(?:ask|advise|recommend)\s+(?:that\s+)?you\s+(?:do\s+)?not"
    r"|under\s+no\s+circumstances(?:\s+(?:should|may|can)\s+you)?"
    rf"|{_IS_NOT}\s+{_ALLOWED}\s+(?:for\s+you\s+)?to"
    r"|(?:it\s+is|it's)\s+(?:unsafe|dangerous|forbidden|too\s+(?:soon|early))\s+(?:for\s+you\s+)?to"
    rf"|{_YOU_ARE_NOT}\s+(?:(?:allowed|able|supposed)\s+to|(?:ready|cleared)\s+(?:to|for))"
)
_WHAT_NOT_TO_DO = (
    rf"(?:what|(?:other\s+)?{LISTED})\s+(?:that\s+)?"
    r"(?:(?:you\s+)?(?:should\s+|must\s+|need\s+to\s+)?(?:to\s+)?(?:avoid|skip|not\s+(?:to\s+)?do)"
    rf"|you\s+{_CANNOT})"
)
_NOT_ALLOWED = (
    rf"(?:{LISTED}\s+)?not\s+(?:{_ALLOWED}|yet)|off[\s-]limits|forbidden|prohibited|banned|unsafe"
    r"|contraindicated|discouraged|no-no'?s"
    rf"|(?:forbidden|prohibited|banned|restricted|unsafe|off[\s-]limits)\s+{LISTED}"
)
# "Do not", "Things you can't", "It is not safe to". What comes next is what not to do.
BANS_ITEMS = (
    rf"(?:(?:you\s+)?(?:{_CANNOT}|{_COMMANDS_TO_LEAVE_IT})|{_WHAT_NOT_TO_DO}|{_NOT_TO}"
    rf"|{_NOT_ALLOWED}|don'ts|do\s+nots|no\s+more"
    r"|not\s+(?:until|before)\b[^:;,.?!]*|against\s+(?:[\w']+\s+){1,2}advice)"
)
# "Do not do any of the following things for 2 weeks"
AFTER_A_BAN = (
    r"(?:\s+do(?:ing)?)?(?:\s+any\s+of)?"
    rf"(?:\s+(?:the\s+following|these|this)(?:\s+{LISTED})?)?"
    rf"(?:\s+{LISTED}\s+(?:such\s+as|like))?"
    rf"(?:\s+(?:yet|for\s+now|right\s+now|at\s+first))?(?:\s+{TIME_TAIL})?"
)

FINE = r"(?:ok|okay|fine|safe|allowed|permitted|recommended|encouraged|cleared|ready|free)"
# "What you may do", "Safe activities". As a heading of its own, it says what is fine to do.
ALLOWS_ITEMS = (
    rf"(?:do(?:'?s)?|{FINE}(?:\s+to\s+do|\s+{LISTED})?|you\s+(?:may|can)(?:\s+do)?"
    rf"|(?:what|{LISTED})\s+(?:to\s+do|(?:that\s+)?you\s+(?:may|can|should|must)(?:\s+do)?))"
)
# "Today you may", "It is safe to", "Please do these". It needs the items below it.
OPENS_WHAT_IS_FINE = (
    rf"(?:.*\b(?<!as\s)(?<!if\s)(?<!when\s)(?<!before\s)(?<!until\s)(?<!unless\s)"
    r"you\s+(?:may|can|should|must)(?:\s+do)?"
    rf"|(?:.*\b(?:it\s+is|it's|you\s+are|you're|will\s+be)\s+)?(?<!not\s){FINE}\s+to(?:\s+do)?"
    rf"|(?:please\s+)?do\s+(?:this|these|the\s+following)|feel\s+free\s+to"
    r"|we\s+(?:recommend|encourage|suggest)(?:\s+(?:that\s+)?you)?)"
)
# "Call us", "See your surgeon", "Go to the ER", unlike "Contact sports" and "Go to the gym".
_A_DOCTOR = (
    r"(?:us|me|911|dr\b|(?:your|our|the|an?)\s+(?:[\w-]+\s+)?"
    r"(?:doctor|surgeon|nurse|clinic|office|team|provider|hospital|pharmacist|therapist)s?)"
)
_A_HOSPITAL = r"(?:(?:the|your|an?)\s+)?(?:nearest|closest|local|er|ed|emergency|hospital|urgent)"
ASKS_FOR_HELP = (
    r"(?:call|ask|tell|notify|seek|get\s+(?:help|(?:medical|emergency|immediate|urgent)\s+\w+)"
    rf"|(?:contact|phone|see)\s+(?:{_A_DOCTOR}|if|when|right\s+away|immediately|at\s+once)"
    rf"|watch\s+(?:for|out|your)|go\s+to\s+{_A_HOSPITAL})\b"
)
# "To prevent constipation" and "How to avoid falls" say what the items are good for.
GIVES_A_PURPOSE = (
    r"(?:(?:how|ways?|steps?|tips?|what\s+to\s+do|things?\s+to\s+do)\s+)?(?:to|for)\s+(?:help\s+)?"
    r"(?:avoid|prevent|lower|reduce|relieve|ease|treat|manage|control|lessen|limit|stop)(?:ing)?"
    r"\s+(?!the\s+following|these|this)[\w'].*"
)
