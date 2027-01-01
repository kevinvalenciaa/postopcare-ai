"""Compare wording, and spot the sentences that say what not to do.

Spacing and line breaks never count, so a list can be quoted on one line.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Iterable, Optional

from core.introductions import (
    CROSSES,
    LEAD_IN,
    NOT_A_LAST_MARK,
    STEP,
    TICKS,
    read_through_introduction,
    without_listed_signs,
)
from core.short_forms import ENDS_NO_SHORT_FORM


def same_words(one: str, other: str) -> bool:
    return one.split() == other.split()


def is_word_for_word(passage: str, page: str) -> bool:
    """Whether a page holds this exact passage.

    Whole words only: "after 1" is not a passage of "after 10 days".
    """
    words = " ".join(passage.split())
    return bool(words) and f" {words} " in f" {' '.join(page.split())} "


# Stands on a row of its own where a quote leaves out part of a list.
LEFT_OUT_HERE = "…"


def quoted_parts(quote: str) -> list[str]:
    """The unbroken parts of a quote: "Call 911 if:" and "- your lips turn blue"."""
    return re.split(rf"\n{LEFT_OUT_HERE}\n", quote)


def is_quoted_from(quote: str, page: str) -> bool:
    """Whether a page holds every part of a quote word for word, in the same order."""
    rest = f" {' '.join(page.split())} "
    for part in quoted_parts(quote):
        words = f" {' '.join(part.split())} "
        before, found, after = rest.partition(words)
        if not words.strip() or not found:
            return False
        rest = f" {after}"
    return True


def mentions_any(line: str, phrases: Iterable[str]) -> bool:
    """Whether a line holds one of these words or phrases, in any case."""
    alternatives = "|".join(re.escape(phrase) for phrase in phrases)
    return re.search(rf"(?<!\w)(?:{alternatives})(?!\w)", line, re.IGNORECASE) is not None


# A question stays with its answer: "How long will I be off work? Three weeks."
# A tick or a cross opens a sentence: "✓ Walk ✗ Drive".
_SENTENCE_BREAK = re.compile(
    rf"(?<=[.!]){ENDS_NO_SHORT_FORM}[”\"’)]*\s+(?=[^a-z\s])"
    rf"{NOT_A_LAST_MARK}|\s*\n\s*|\s+•\s+|(?<![\d:])\s+(?=[{TICKS}{CROSSES}]){NOT_A_LAST_MARK}",
    re.MULTILINE,
)
_LIST_MARK = re.compile(r"^(?:[-*•]|\d{1,2}[.)])\s+")


def sentences(text: str) -> list[str]:
    """The sentences and bullets of a text, without their list marks."""
    lines = (_LIST_MARK.sub("", line.strip()) for line in text.splitlines())
    parts = _SENTENCE_BREAK.split("\n".join(lines))
    return [part for part in map(str.strip, parts) if part]


# Where one instruction ends and another can start: "Avoid baths, but showers are fine."
_INSTRUCTION_BREAK = re.compile(
    r"[;:?]|(?<!\d)\s[-–—]\s|\s[-–—]\s(?!\d)|,?\s+(?:but|instead)\b"
    r"|,\s+so\s+(?=(?:please\s+)?(?:do\s+not|don't|no|never|avoid)\s)"
    r"|,\s+(?:(?:and|then|so)\s+)?(?=you\s+(?:can|may|should|must)\b(?!'t|\s+not))",
    re.IGNORECASE,
)

# "Don't worry" and "you don't need to" do not ask the patient to avoid anything.
_REASSURANCE = (
    r"(?:worry|forget|hesitate|panic|mind|need|have\s+to|wait(?!\s+until)"
    r"|be\s+(?:able|afraid|alarmed|concerned|surprised))\b"
)
# "No stitches are used" states a fact. "No driving while you are sore" doesn't.
_STATES_A_FACT = (
    r"(?:(?!\b(?:until|if|while|when|where|that|who|which|unless|after|before|for|because|since)\b)[^.])*"
    r"\b(?:is|are|was|were)\b(?!\s+(?:allowed|permitted|recommended|safe)\b)"
)
_NO_WITHOUT_A_BAN = (
    r"(?:need|longer|more|less|later|matter|problem|one|sign|other"
    r"|(?:\w+\s+)?(?:restrictions?|limits?|limitations?))\b"
    r"|[^,.]*\b(?:needed|required|necessary|needs?\s+to)\b"
    rf"|{_STATES_A_FACT}"
)

_ABILITY = r"(?:can't|cannot|can\s+not|won't\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to)"
# "You can't drive" forbids it. "You can't feel your arm" and "you can't lift your arm" describe.
_CAN_BE_FORBIDDEN = (
    r"(?:(?:drive|shower|bathe|swim|soak|submerge|smoke|vape|fly|jog|golf|exercise|squat|kneel"
    r"|climb|travel|operate|sign|return\s+to|play|lift(?!\s+(?:your|the)\b)|run(?!\s+(?:as|out)\b)"
    r"|drink(?!\s+(?:enough|much)\b)|eat(?!\s+(?:much|enough|as|well)\b)"
    r"|have\s+(?:sex|alcohol|intercourse)|take\s+(?:an?\s+)?(?:\w+\s+)?(?:baths?|showers?)"
    r"|go\s+(?:back\s+to|swimming|in(?:to)?|to\s+(?:work|school|the\s+gym))"
    r"|get\s+(?:[\w']+\s+){1,3}wet|work(?=\s+(?:for|until)\b|\W*$))\b)"
)
_FORBIDDEN = rf"(?:you\s+)?(?:{_ABILITY}|may\s+not)\s+(?={_CAN_BE_FORBIDDEN})"
# "Nothing over 10 lb". "Nothing is wrong" states a fact.
_NOTHING = (
    r"nothing\s+(?=(?:over|above|heavier|bigger|larger|heavy|strenuous|by\s+mouth"
    r"|to\s+(?:eat|drink)|(?:more|greater)\s+than\s+\d+"
    r"|(?:inside|into|in)\s+(?:the|your)\s+(?:vagina|mouth|ears?|nose|rectum))\b)"
)
# What tells the patient not to do something, wherever a command can start.
_COMMAND = (
    rf"(?:do\s+not|don't|dont|never)\s+(?!{_REASSURANCE})|no\s+(?!{_NO_WITHOUT_A_BAN})"
    r"|under\s+no\s+circumstances\s+(?:(?:should|may|must|can)\s+you\s+)?"
    rf"|{_FORBIDDEN}|{_NOTHING}|you(?:'re|\s+are)\s+not\s+to\s+(?!blame\b)"
)
# "You should not feel pain" describes.
_HOW_IT_FEELS = (
    r"(?:feel|need|notice|have\s+(?:\w+\s+)?(?:pain|fever|bleeding|trouble|problems?))\b"
)
_YOU_SHOULD = r"you\s+(?:should|must)\s+"
# The same as advice, which can come later in a sentence. "To avoid infection" is a reason.
_ADVICE = (
    rf"(?:\b{_YOU_SHOULD}|(?<!\bto\s)\b)avoid(?:ing)?\s+"
    rf"|(?:\b{_YOU_SHOULD})?\b(?:try|need|want|have|best|important|sure)\s+to\s+avoid\s+"
    r"|\b(?:it\s+is|it's)\s+(?:also\s+)?a\s+good\s+idea\s+to\s+avoid\s+"
    rf"|(?:\b{_YOU_SHOULD})?(?:\b(?:it\s+is|it's|be|make|take)\s+)?"
    r"\b(?:try|best|important|sure|careful|care)\s+not\s+to\s+"
    rf"|(?:\b(?:you|your\s+child)\s+)?\b(?:must|should)(?:\s+(?:not|never)|n't)\s+(?!{_HOW_IT_FEELS})"
)
# These too, but some only describe ("you can't feel your arm yet"), and under a heading that
# says "Avoid", "Skip a dose" or "Stay off your feet" could be read as the opposite.
_COMMAND_TO_SKIP = r"skip\s+|none\s+(?=until|for|before)"
_LESS_CLEAR = (
    rf"\byou\s+{_ABILITY}\s+"
    r"|\byou\s+may\s+not\s+(?!be|feel|have|need|notice|want)"
    r"|\b(?:refrain\s+from|hold\s+off(?:\s+on)?)\s+"
    r"|\b(?:stay|keep)\s+(?:out\s+of|away\s+from|off(?!\s+work))\s+"
    r"|^(?=.*\b(?:not\s+(?:recommended|allowed|permitted|safe)|off\s+limits)\b)"
)
# What can come before a command, as in "For 2 days, don't drive" and "Rest and don't drive".
_COMMAND_START = (
    rf"(?:^{LEAD_IN}|[,(/]\s*(?:please\s+)?|\b(?:please|then|just|also|you|and|or|so|sure)\s+)"
)
_DONT = re.compile(
    rf"{_COMMAND_START}(?:{_COMMAND}|{_COMMAND_TO_SKIP})|{_ADVICE}|{_LESS_CLEAR}", re.IGNORECASE
)
# "Driving is not allowed for 2 days", "Any sports where you could fall are off limits"
_IS_NOT_ALLOWED = (
    r"(?:(?:(?!(?:and|or|but|is|are|if|when|whether|that|until)\b)[\w'/-]+\s+){1,4}"
    rf"|\w+ing\s+(?:(?!\b(?:is|are|if|when|until|unless)\b|{STEP})[^.,;:])+?\s"
    rf"|(?:any|all)\s+(?:(?!\b(?:is|are|if|when|until|unless)\b|{STEP})[^.,;:])+?)(?:is|are)\s+"
    r"(?:not\s+(?:allowed|permitted|recommended|safe)|off[\s-]limits)\b"
)
_OPENS_WITH_A_DONT = re.compile(
    rf"(?:to\s+be\s+safe,\s+)?{LEAD_IN}(?:{_COMMAND}|{_ADVICE}|{_IS_NOT_ALLOWED})", re.IGNORECASE
)
# Somewhere in an instruction: "If you take opioids or a sedative, or drink, do not drive".
_SAYS_A_FACT = (  # "You don't feel it" and "stitches that do not dissolve" ban nothing
    r"(?<!\byou\s)(?<!\bwe\s)(?<!\bthey\s)(?<!\bI\s)(?<!\bwho\s)(?<!\bthat\s)(?<!\bwhich\s)(?<!s\s)"
    r"(?<!\bpeople\s)(?<!\bis\s)(?<!\bare\s)(?<!\bhas\s)(?<!\bhave\s)(?<!\bwas\s)"
)
_HOLDS_A_BAN = re.compile(
    rf"(?:{_SAYS_A_FACT}|^(?:after|at|before|during|for|in|on|until)\b[^,]+\s)"
    rf"\b(?:do\s+not|don't|dont|never)\b(?!\s+{_REASSURANCE})"
    rf"|(?:^|[,;(]\s*|\b(?:and|or|so|still|days?|weeks?|months?|hours?|night|a\.m\.|p\.m\.)\s+)"
    rf"no\s+(?:more\s+(?!than\b|pain\b)|(?!{_NO_WITHOUT_A_BAN}))\w"
    r"|\b(?:do\s+not|does\s+not|don't|doesn't)\s+(?:allow|permit|want\s+you)\b"
    r"|\b(?:ask|advise|recommend|want|prefer)\s+(?:that\s+)?you\s+not\s+"
    rf"|\bnot\s+(?:allowed|permitted)\s+\w|(?<!\bcan\s)(?<!\bcould\s)(?:{_ADVICE})",
    re.IGNORECASE,
)
# "Call us if you can't stop vomiting" describes a symptom.
_SYMPTOM_LEAD_IN = re.compile(r".*\b(?:if|when|whether|that|which)\b", re.IGNORECASE)


@lru_cache(maxsize=4096)
def donts(text: str) -> tuple[str, ...]:
    """What a text says not to do: "drive for 2 days" from "Don't drive for 2 days."

    It counts whatever words say so: "do not", "never", "avoid", "no", "stay out of" and so on.
    """
    return tuple(dont for part in instructions(text) if (dont := _dont_in(part)) is not None)


def split_dont(instruction: str) -> Optional[tuple[str, str]]:
    """ "Do not " and "drive for 2 days", if a clear "don't" opens the instruction."""
    opening = _OPENS_WITH_A_DONT.match(instruction)
    return (opening[0], instruction[opening.end() :]) if opening else None


def holds_a_ban(instruction: str) -> bool:
    """Whether a "don't" stands anywhere in it, also where nothing says that it opens there."""
    return any(
        not _SYMPTOM_LEAD_IN.match(instruction[: ban.start()])
        for ban in _HOLDS_A_BAN.finditer(instruction)
    )


def instructions(text: str) -> list[str]:
    """What a text tells the patient, one thing at a time."""
    asked = (without_listed_signs(sentence) for sentence in sentences(straight_quotes(text)))
    parts = (
        re.sub(r"^\W+", "", part)
        for sentence in asked
        for part in _INSTRUCTION_BREAK.split(read_through_introduction(sentence))
    )
    return [part for part in parts if part]


def _dont_in(instruction: str) -> str | None:
    for match in _DONT.finditer(instruction):
        lead_in = instruction[: match.start()]
        is_a_command = match[0].startswith((",", "(", "/")) or not lead_in.strip()
        if is_a_command or not _SYMPTOM_LEAD_IN.match(lead_in):
            return instruction[match.end() :].strip()
    return None


# Words that fit any subject, so sharing one doesn't mean two sentences are about the same thing.
_COMMON_WORDS = frozenset(
    """
    a about after again all also an and any are as at be been before but by can check do doctor
    does each every first for from get go had has have healed hour how if in into is it its just
    like make may month more most much no not of off ok on one or our out over safe say she so
    some such surgeon surgery take than that the their them then there they thing this time to
    tell too until up us use very want we week well were what when where which while will with
    wound cut incision year you your day operation keep let try few long period without unless
    under directed times dont doesnt isnt cant wont
    """.split()
)
_ENDINGS = ("ing", "ed", "es", "s", "e")


@lru_cache(maxsize=4096)
def content_words(text: str) -> frozenset[str]:
    """The words that show what a text is about, without their endings: "drive", "driving"."""
    return word_stems(text) - _COMMON_STEMS


@lru_cache(maxsize=4096)
def word_stems(text: str) -> frozenset[str]:
    """All the words of a text, without their endings."""
    return frozenset(
        map(_stem, re.findall(r"[a-z]+", straight_quotes(text).lower().replace("'", "")))
    )


def _stem(word: str) -> str:
    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            word = word.removesuffix(ending)
            break
    # "swimming" and "swim"
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "ls" else word


_COMMON_STEMS = frozenset(_stem(word) for word in _COMMON_WORDS)


def straight_quotes(text: str) -> str:
    return text.translate({ord("’"): "'", ord("‘"): "'", ord("“"): '"', ord("”"): '"'})
