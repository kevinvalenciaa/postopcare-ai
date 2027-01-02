"""Read a list item together with the introduction in front of it: "Do not: lift more than 10 lb".

Clinics write an introduction with a colon, then a list, and each item is stored with it. Any
other colon is left alone: in "Avoid ibuprofen: take acetaminophen", each half says its own thing.
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.answers import read_answer
from core.heading_words import AFTER_A_BAN, ASKS_FOR_HELP, BANS_ITEMS, TIME_TAIL
from core.headings import ACTIVITIES, TIME_WORDS, read_without_heading

# What a patient is asked to do, unless "you", "to" or "the" comes first: "while you rest".
STEP = (
    r"(?<!\byou\s)(?<!\byour\s)(?<!\bto\s)(?<!\bthe\s)(?<!\ba\s)(?<!\bwe\s)(?<!\bbed\s)"
    r"(?<!\byou\sstill\s)(?<!\bafter\s)(?<!\bbefore\s)(?<!\bduring\s)(?<!\bfor\s)(?<!\bat\s)(?<!not\s)(?<!n't\s)"
    r"\b(?:take|call|keep|remove|apply|wear|ask|pat|rest|stay|elevate|start|resume|place|hold"
    r"|walk|eat|let|use|stop|try|change|sit|lie|sleep|put|wash|shower|arrange|have\s+(?:someone|a)"
    r"|drink\s+(?:plenty|lots|water|fluids)|you\s+(?:may|should|must))\b(?!\s+not\b)"
)
_DRUGS_TAKEN = r"(?:(?!(?:that|which|who|and|or|but|you)\b)[\w-]+\s+){1,4}?"
# What can come before a "don't" and leave it one: "For 2 weeks, don't lift". Without a comma,
# only a time or a medicine can. "If your cuts do not hurt" bans nothing.
LEAD_IN = (
    r"(?:(?:and|also),?\s+)?"
    r"(?:(?:for|until|unless|while|when|if|after|before|during|because|since|even\s+(?:if|though)"
    r"|as\s+long\s+as|at|in|on|from)\b"
    r"(?=[^,]{0,200},)"  # most have no comma, so don't look any further
    rf"(?:(?!{STEP})[^,]){{0,200}},\s*"
    rf"|(?:for|until|after|before|during)\s+{TIME_WORDS}"
    rf"|(?:while|when|if)\s+(?:you\s+are\s+|you're\s+)?(?:taking|on|using)\s+{_DRUGS_TAKEN})?"
    r"(?:for\s+your\s+(?:own\s+)?safety,?\s+)?(?:(?:please|kindly|absolutely|strictly)\s+)?"
)
# "(?>" keeps the whole time. No ban of a heading starts with one of its words, so trying a shorter
# time only takes longer. "Surgery is not allowed", in a sentence, does start with one.
_LEAD_IN_OF_A_HEADING = LEAD_IN.replace(TIME_WORDS, f"(?>{TIME_WORDS})")
_START = r"(?:^|(?<=[:.]\s))"
_COLON = r"\s*:\s*(?:[-*•]\s+)?(?=\S)"
# It names nothing itself, or only a verb: "Do not:", "Things to avoid:", "Do not take:".
_DONT = re.compile(
    rf"""{_START}
    (?=[^:]*:)  # most sentences have no colon, so don't look any further
    (?:(?:for|after|before|during)\b[^:;.?!]*?\s+)?{_LEAD_IN_OF_A_HEADING}
    (?:{BANS_ITEMS}|no)
    (?P<verb>\s+(?:take|taking|use|using|wear|wearing|apply|applying))?
    {AFTER_A_BAN}
    {_COLON}
    (?:(?:do\s+not|don't|no|never|avoid)\s+)?  # the item may say it again
    """,
    re.IGNORECASE | re.VERBOSE,
)

_ENDS_AN_INTRODUCTION = ":;,.?!()"
_ENOUGH_WORDS = 60  # at the start and at the end

_RESTRICTIONS = (
    rf"{_START}(?:[\w/&'-]+\s+){{0,3}}(?:restrictions?|precautions?|limitations?|limits?)"
    rf"(?:\s+{TIME_TAIL})?{_COLON}"
)
_ALLOWS_IT = (
    r"(?:(?!\b(?:until|while|unless)\b).)*"
    r"\b(?:ok|okay|fine|allowed|may|can|is|are|only|after|once|when|limit\w*|max(?:imum)?|up\s+to"
    r"|at\s+most|or\s+less|less\s+than|under|below|as\s+tolerated|no|not|none"
    r"|slowly|gently|carefully|with\s+(?:help|care))\b"
)
_HARD_ACTIVITY = (
    rf"(?!{_ALLOWS_IT})(?:any\s+)?(?:(?:heavy|strenuous|vigorous|hard|intense|contact)\s+"
    r"(?:lifting|exercises?|activit(?:y|ies)|sports?|work|workouts?|housework|objects?|things)\b"
    r"|(?:lifting|driving|swimming|bathing|soaking|running|jogging|biking|cycling|climbing"
    r"|kneeling|squatting|bending|twisting|pushing|pulling|flying|smoking|sports|alcohol)\b)(?!\s*:)"
)
# "Activity restrictions: lifting more than 10 lb" only names something hard, so it's a "don't".
_RESTRICTED = re.compile(rf"{_RESTRICTIONS}(?={_HARD_ACTIVITY})", re.IGNORECASE)
# Any other item speaks for itself: "Activity restrictions: walk every day", "For 2 weeks: rest".
_HEADING = re.compile(rf"{_RESTRICTIONS}|{_START}{TIME_TAIL}{_COLON}", re.IGNORECASE)

# A crossed-out item, as in "✗ Drive". Some sheets mark a warning with one: "⛔ Call us first".
CROSSES = "✗✘✕✖❌🚫⛔"
TICKS = "✓✔✅☑"
# Word draws these letters as ticks and crosses, and a pasted sheet has only the letters.
WORD_TICKS = "üþ\uf0fc\uf0fe"
WORD_CROSSES = "ûý\uf0fb\uf0fd"
# Many clinicians write "no" with one: "Ø driving", or "Ødriving". "Østergaard" is a name.
NULL_SIGNS = "Øø∅"
_NULL_SIGN = re.compile(rf"∅|(?<!\w)[Øø](?:(?!\w)|(?={ACTIVITIES}\b))", re.IGNORECASE)
_NULL_SIGN_IN_FRONT = re.compile(r"^(?:∅\s*|[Øø](?:\s+|$))")
_ANY_MARK = rf"[{TICKS}{CROSSES}]\ufe0f?"
# "Drive. ✗" is one sentence: the mark says something about the words before it.
NOT_A_LAST_MARK = rf"(?!{_ANY_MARK}\s*$)"
_CROSS_BEHIND = re.compile(
    rf"^(?=[^{CROSSES}]*[{CROSSES}])"  # most sentences have none, so don't look any further
    r"(?P<before>(?:.*:\s+)?(?:(?:[-*•]|\d{1,2}[.)])\s+)?)"
    rf"(?P<item>(?=[^{TICKS}{CROSSES}]*\w)[^{TICKS}{CROSSES}]*?)"
    rf"\s*(?P<cross>[{CROSSES}])\ufe0f?\W*$"
)
_CROSS = rf"(?:^|(?<=:\s))[{CROSSES}]\ufe0f?\s*"
_SPEAKS_FOR_ITSELF = (
    r"(?:(?:please\s+)?(?:do\s+not|don't|dont|never|no|not|none|nothing|avoid|stop|quit|cannot|can't)"
    rf"|you|if|when|{ASKS_FOR_HELP}|warning|caution)\b"
)
_RULE_OF_ITS_OWN = re.compile(_SPEAKS_FOR_ITSELF, re.IGNORECASE)
_CROSS_ONLY = re.compile(rf"{_CROSS}(?={_SPEAKS_FOR_ITSELF})", re.IGNORECASE)
_CROSSED_OUT = re.compile(rf"{_CROSS}(?=\w)")

_BEFORE_ITEMS = re.compile(rf"(?:{_DONT.pattern})|(?:{_RESTRICTIONS})", re.IGNORECASE | re.VERBOSE)
_ANY_ACTIVITY = re.compile(r"\b(?:activit(?:y|ies)|exercises?)\b", re.IGNORECASE)

# "Call 911 if you have: chest pain", "Call us if your leg: is swollen", "Watch for: a fever".
_THE_FOLLOWING = r"(?:any\s+of\s+)?(?:the\s+following|these|signs|symptoms)(?:\s+\w+){0,2}"
_SIGNS = re.compile(
    r"\b(?:"
    r"(?:if|when)(?:\s+(?:you|your\s+\w+(?:\s+\w+)?))?"
    r"(?:\s+(?:are|is|have|has|had|notice|see|feel|get|develop|start))?"
    rf"(?:\s+(?:any\s+)?{_THE_FOLLOWING})?"
    r"|(?:call|phone|contact|tell|watch|look)\b[^:;.?!]*\b(?:for|of|about)(?:\s+any)?"
    rf"(?:\s+{_THE_FOLLOWING})?"
    r")\s*:",
    re.IGNORECASE,
)


@lru_cache(maxsize=4096)
def read_through_introduction(sentence: str) -> str:
    """ "Do not: drive", "✗ Drive" and "Drive ✗" as "do not drive"."""
    sentence = _CROSS_BEHIND.sub(r"\g<before>\g<cross> \g<item>", sentence)
    sentence = _CROSSED_OUT.sub("do not ", _CROSS_ONLY.sub("", sentence))
    sentence = _DONT.sub(r"do not\g<verb> ", sentence)
    sentence = read_answer(sentence)
    return read_without_heading(_HEADING.sub("", _RESTRICTED.sub("do not ", sentence)))


def introduces_donts(text: str) -> bool:
    """Whether a text is only an introduction, as "Do not:" and "Things to avoid" are."""
    introduction = f"{_without_its_middle(text).rstrip(' :')}: "
    match = _DONT.search(f"{introduction}x")
    return match is not None and match.end() == len(introduction)


def _without_its_middle(text: str) -> str:
    """ "For 2 weeks after you come home ... avoid", since all of a long text would take minutes.

    An introduction starts behind the last full stop or colon. The signs of the middle stay,
    because it can't go on behind them.
    """
    words = text.split()
    if len(words) <= 2 * _ENOUGH_WORDS:
        return text
    before, end = words[:-_ENOUGH_WORDS], words[-_ENOUGH_WORDS:]
    first = max((at for at, word in enumerate(before, start=1) if word[-1] in ".:"), default=0)
    start, middle = before[first:][:_ENOUGH_WORDS], "".join(before[first:][_ENOUGH_WORDS:])
    signs = "".join(sign for sign in _ENDS_AN_INTRODUCTION if sign in middle)
    return " ".join([*start, f"{signs}…", *end])


def speaks_for_itself(item: str) -> bool:
    """ "Call us first" and "No driving" mean the same under any heading. "Drive" doesn't."""
    return _RULE_OF_ITS_OWN.match(item) is not None


def crosses_out_something(sentence: str) -> bool:
    """Whether it has a "✗" that isn't only a warning, as in "⛔ Call us first"."""
    return any(mark in _CROSS_ONLY.sub("", sentence) for mark in CROSSES)


def has_a_null_sign(text: str) -> bool:
    return _NULL_SIGN.search(text) is not None


def starts_with_a_null_sign(text: str) -> bool:
    return _NULL_SIGN_IN_FRONT.match(text) is not None


def without_null_sign(item: str) -> str:
    """ "driving" from "Ø driving"."""
    return _NULL_SIGN_IN_FRONT.sub("", item)


def without_listed_signs(sentence: str) -> str:
    """ "Call us if you have:" without the signs, such as "no urine", which ask for nothing."""
    signs = _SIGNS.search(sentence)
    return sentence[: signs.end()] if signs else sentence


@lru_cache(maxsize=4096)
def words_it_is_about(text: str) -> str:
    """The text without what an introduction adds, at the same length so that positions hold.

    "Call us if your leg: is swollen" loses its colon, which would keep the leg and the swelling
    apart. "Activity restrictions: no driving" is about driving, not about activity.
    """
    text = _SIGNS.sub(lambda signs: f"{signs[0][:-1]} ", text)
    return _BEFORE_ITEMS.sub(
        lambda introduction: _ANY_ACTIVITY.sub(lambda word: "_" * len(word[0]), introduction[0]),
        text,
    )
