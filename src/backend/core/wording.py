"""Compare wording, and spot the sentences that say what not to do.

Spacing and line breaks never count, so a list can be quoted on one line.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Iterable


def same_words(one: str, other: str) -> bool:
    return one.split() == other.split()


def is_word_for_word(passage: str, page: str) -> bool:
    """Whether a page holds this exact passage.

    Whole words only: "after 1" is not a passage of "after 10 days".
    """
    words = " ".join(passage.split())
    return bool(words) and f" {words} " in f" {' '.join(page.split())} "


def mentions_any(line: str, phrases: Iterable[str]) -> bool:
    """Whether a line holds one of these words or phrases, in any case."""
    alternatives = "|".join(re.escape(phrase) for phrase in phrases)
    return re.search(rf"(?<!\w)(?:{alternatives})(?!\w)", line, re.IGNORECASE) is not None


# A question stays with its answer: "How long will I be off work? Three weeks."
_SENTENCE_BREAK = re.compile(r"(?<=[.!])[”\"’)]*\s+(?=[^a-z\s])|\s*\n\s*|\s+•\s+")
_LIST_MARK = re.compile(r"^(?:[-*•]|\d{1,2}[.)])\s+")


def sentences(text: str) -> list[str]:
    """The sentences and bullets of a text, without their list marks."""
    lines = (_LIST_MARK.sub("", line.strip()) for line in text.splitlines())
    parts = _SENTENCE_BREAK.split("\n".join(lines))
    return [part for part in map(str.strip, parts) if part]


# Where one instruction ends and another can start: "Avoid baths, but showers are fine."
_INSTRUCTION_BREAK = re.compile(r"[;:?]|\s[-–—]\s|,?\s+(?:but|instead)\b", re.IGNORECASE)

# What can come before a command, as in "For 2 days, don't drive" and "Rest and don't drive".
_COMMAND_START = r"(?:^|[,(/]\s*|\b(?:please|then|just|also|you|and|or|so|sure)\s+)"
# "Don't worry" and "you don't need to" do not ask the patient to avoid anything.
_REASSURANCE = (
    r"(?:worry|forget|hesitate|panic|mind|need|have\s+to|wait(?!\s+until)"
    r"|be\s+(?:able|afraid|alarmed|concerned|surprised))\b"
)
_NO_WITHOUT_A_BAN = (
    r"(?:need|longer|more|less|later|matter|problem|one|sign|other)\b"
    r"|[^,.]*\b(?:needed|required|necessary|needs?\s+to)\b"
)
_ABILITY = r"(?:can't|cannot|can\s+not|won't\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to)"
_DONT = re.compile(
    "|".join(
        [
            rf"{_COMMAND_START}(?:do\s+not|don't|dont|never)\s+(?!{_REASSURANCE})",
            rf"{_COMMAND_START}no\s+(?!{_NO_WITHOUT_A_BAN})",
            rf"{_COMMAND_START}skip\s+",
            r"(?:^|\b(?:and|or)\s+)none\s+(?=until|for|before)",
            r"(?<!\bto\s)\bavoid(?:ing)?\s+",  # "to avoid infection" is a reason
            r"\b(?:try|need|want|have|best|important|sure)\s+to\s+avoid\s+",
            r"\b(?:try|best|important|sure)\s+not\s+to\s+",
            r"\b(?:must|should)(?:\s+not|n't)\s+",
            rf"\byou\s+{_ABILITY}\s+",
            r"\byou\s+may\s+not\s+(?!be|feel|have|need|notice|want)",
            r"\b(?:refrain\s+from|hold\s+off(?:\s+on)?)\s+",
            r"\b(?:stay|keep)\s+(?:out\s+of|away\s+from|off(?!\s+work))\s+",
            r"^(?=.*\b(?:not\s+(?:recommended|allowed|permitted|safe)|off\s+limits)\b)",
        ]
    ),
    re.IGNORECASE,
)
# "Call us if you can't stop vomiting" describes a symptom.
_SYMPTOM_LEAD_IN = re.compile(r"\S.*\b(?:if|when|whether|that|which)\b", re.IGNORECASE)


@lru_cache(maxsize=4096)
def donts(text: str) -> tuple[str, ...]:
    """What a text says not to do: "drive for 2 days" from "Don't drive for 2 days."

    It counts whatever words say so: "do not", "never", "avoid", "no", "stay out of" and so on.
    """
    instructions = (part for sentence in sentences(text) for part in _instructions(sentence))
    return tuple(dont for part in instructions if (dont := _dont_in(part)) is not None)


def _instructions(sentence: str) -> list[str]:
    parts = _INSTRUCTION_BREAK.split(straight_quotes(sentence))
    return [part for part in (re.sub(r"^\W+", "", part) for part in parts) if part]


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
    words = re.findall(r"[a-z]+", straight_quotes(text).lower().replace("'", ""))
    return frozenset(_stem(word) for word in words if word not in _COMMON_WORDS) - _COMMON_STEMS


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
