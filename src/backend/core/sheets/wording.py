"""How the words of a sheet hang together: what opens a list, what is a heading, and which
sentences can stand on their own.

When unsure, these lean towards keeping words together. A repeated heading is clumsy. A list item
without its "Do not" says the opposite of the sheet.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

from core.action_words import asks_for_help
from core.answers import is_an_answer, is_only_a_yes, rules_something_out, says_ok_to_a_group
from core.blanks import blanks
from core.cases import is_surely_advice_for_a_case
from core.checks.subjects import subjects_in
from core.commands import starts_with_a_command
from core.heading_words import ASKS_FOR_HELP
from core.introductions import (
    CROSSES,
    NULL_SIGNS,
    TICKS,
    read_through_introduction,
    without_null_sign,
)
from core.list_headings import side_of_items_below
from core.quantities import (
    DOSE_UNIT,
    ORDINAL_WORD,
    WORD_NUMBER,
    Measure,
    quantities,
    sets_a_limit,
    vague_lengths,
)
from core.sides import Side, side_of_heading
from core.warning_headings import names_warnings
from core.wording import donts, straight_quotes

_MAX_HEADING_WORDS = 9
_MAX_LABEL_WORDS = 3

# Sentences

_SENTENCE_END = re.compile(r"[.!?][)\"'”’]*$")
_ABBREVIATION = re.compile(
    r"\b(?:dr|mr|mrs|ms|st|no|vs|approx|appt|ext|tel|e\.g|i\.e|a\.m|p\.m)\.$", re.IGNORECASE
)
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])([)\"”’]*)\s+(?=[^a-z\s])")
_LEANS_BACK = re.compile(
    r"\W*(?:\d|(?:then|after (?:that|this)|afterwards?|until then|this|that|these|those|it|its|it's"
    r"|they|them|none|nothing|but|however|and|or|nor|so|otherwise|instead|except|unless|not|only|just|even"
    r"|especially|also|both|either|(?:if|when|once) (?:so|not|it|they|this|that|these)"
    r"|do(?:ing)? (?:this|so|it))\b)",
    re.IGNORECASE,
)


def ends_sentence(text: str) -> bool:
    return bool(_SENTENCE_END.search(text)) and not _ABBREVIATION.search(text)


def split_sentences(text: str) -> list[str]:
    """The sentences that can stand alone. One that leans on the sentence before stays with it.

    So "Keep it dry for 2 days. Then you may shower." is one part.
    """
    parts: list[str] = []
    for sentence in _SENTENCE_BREAK.sub(r"\1\n", text).split("\n"):
        if parts and _stays_with(parts[-1], sentence):
            parts[-1] = f"{parts[-1]} {sentence}"
        else:
            parts.append(sentence)
    return parts


def _stays_with(before: str, sentence: str) -> bool:
    is_an_answer = "?" in before and "?" not in sentence
    return bool(
        not ends_sentence(before)
        or is_an_answer
        or _LEANS_BACK.match(sentence)
        or _is_a_label(before)
        or _has_a_list_in_it(before)
    )


def _is_a_label(sentence: str) -> bool:
    """ "1. DIET. Start with clear liquids." """
    label = sentence.rstrip(".")
    return label.isupper() and (is_heading(label) or opens_a_list(label))


def _has_a_list_in_it(text: str) -> bool:
    """ "Avoid: Heavy lifting. Driving." The words before the colon go with every part."""
    label, colon, rest = text.partition(": ")
    needs_the_rest = says_what_to_do(label) or _CUT_SHORT.search(label) is not None
    return bool(colon and rest) and needs_the_rest and _points_ahead(f"{label}:")


# Rows cut off by a line break

_UNFINISHED = re.compile(
    r"(?:[,;/&(–—+-]|\b(?:a|an|the|your|our|their|his|her|its|this|and|or|nor|but|of|to|for|from|in"
    r"|on|at|by|with|without|than|as|about|until|after|before|between|over|under|per|into|onto"
    r"|near|past|during|unless|if|when"
    r"|while|because|that|which|who|not|don't|never|avoid|is|are|be|may|can|will|should|must|every"
    r"|each|any|more|less|least|most|dr\.|no\.))$",
    re.IGNORECASE,
)


_STARTS_MID_SENTENCE = re.compile(r"[a-z(&]|\d{1,2}(?:[,;]| (?:or|and|to)\b)")


def starts_mid_sentence(text: str) -> bool:
    """ "put cream on it", and "5, or pain" below "drainage after day"."""
    return _STARTS_MID_SENTENCE.match(text) is not None


_GOES_WITH_A_NUMBER = re.compile(
    r"(?:(?:hours?|hrs?|(?:day|night|week|month)(?:s|(?! \d))|wks?|minutes?|mins?|pounds?|lbs?"
    r"|kg|mg|mcg|ml|degrees?|percent|times?|tablets?|pills?|capsules?|drops?|cups?|glasses|oz"
    r"|ounces?|inch(?:es)?|feet|steps?|stairs|pillows?|(?:or|to|and) \d+)\b|[-–—] ?\d|[°%])",
)


def splits_an_amount(above: str, below: str) -> bool:
    """ "10" above "pounds", and above "or 15"."""
    ends_with_a_number = above.rstrip()[-1:].isdigit()
    return ends_with_a_number and _GOES_WITH_A_NUMBER.match(below.lstrip()) is not None


def is_unfinished(text: str) -> bool:
    if is_an_answer(text):
        return False
    if text.lower() == "you":
        return True
    last_word = text.rsplit(maxsplit=1)[-1]
    return _UNFINISHED.search(straight_quotes(last_word)) is not None


_NEEDS_A_NAME = re.compile(r"\b(?:see|call|ask|tell|visit|contact|at|to|from)$", re.IGNORECASE)


def may_go_on(cell: str) -> bool:
    """ "Drive until you see", which only a name can end, and whatever is surely unfinished."""
    return bool(cell) and (is_unfinished(cell) or _NEEDS_A_NAME.search(cell) is not None)


# Words that open a list

_POINTS_AHEAD = re.compile(
    r"\b(?:the following(?! (?:\w+ )?(?:day|morning|week|month)s?\b)|as follows"
    r"|(?:listed|list|steps) below"
    r"|any of (?:these|the below)|(?:these|other|some|the) (?:things|activities|signs|symptoms"
    r"|problems|foods|items|steps|rules|limits|medicines|medications))\W*$"
    r"|\bthese \w+ (?:signs|symptoms|problems)\W*$"
    r"|\bdo not do (?:any of )?these\W*$|\bany of the following\b",
    re.IGNORECASE,
)
_CUT_SHORT = re.compile(
    r"(?:\b(?:if|when|for|to|not|don't|dont|never|avoid|avoiding|no|with|have|has|experience|notice"
    r"|develop|include|includes|including|like|such as|you may|you can|you should|you must"
    r"|you cannot|you can't|unless|while|during|until)|:|^stop)$",
    re.IGNORECASE,
)
_GROUP = r"(?:activities|goals?|exercises?|milestones)"
_PART_OF_RECOVERY = r"(?:weeks?|months?|days?|phase|stage) \d"
_HEADING_THAT_COUNTS = re.compile(
    r"(?:when|who|where|how|what|why) .+"
    r"|(?:\w+ )?things .+"
    r"|(?:\w+ )?(?:warning|danger|red flag|emergency)(?: signs?| symptoms?|s)?(?: .+)?"
    r"|(?:emergenc(?:y|ies)|red flags|signs? (?:of|and) .+|symptoms? .+)"
    r"|(?:\w+ ){0,3}(?:restrictions?|limits?|limitations?|precautions?|don'?ts|dont's)"
    r"|(?:(?:usually|often|what is|what's|this is|it is|it's) )?(?:not )?"
    r"(?:normal|common|expected)(?: .+)?"
    r"|(?:not )?(?:allowed|permitted|recommended|safe|ok|okay)(?: to do)?|off limits|forbidden"
    r"|(?:(?:you )?(?:do|should|may|can) not|(?:you )?(?:don't|can't|cannot|shouldn't)) do|not yet"
    rf"|{ASKS_FOR_HELP}(?!.*\b(?:if|for|when)\b)"
    r"(?!.*\d{3}[-. ]\d{4}).*"
    r"|(?:if|once|while|before|until|for (?:patients|people|those)|patients) .+"
    rf"|{_GROUP} (?:for|from|by|after|in) {_PART_OF_RECOVERY}.*|{_PART_OF_RECOVERY}.* {_GROUP}",
    re.IGNORECASE,
)
_WORDS_ABOUT_TIME = re.compile(
    rf"\b(?:{WORD_NUMBER}|{ORDINAL_WORD}|the|your|next|last|days?|weeks?|months?|hours?|hrs?"
    r"|after|before|until|of|at|home"
    r"|to|and|for|in|during|from|surgery|operation|procedure|same|through|week|post-?op|on"
    r"|onwards?|forward|later)\b|[\W\d]",
    re.IGNORECASE,
)
_HOW_MUCH_OR_HOW_OFTEN = rf"(?:{DOSE_UNIT}|times?|x|once|twice|daily|nightly|every|each|per)"
_GIVES_A_DOSE = re.compile(rf"(?<![a-z]){_HOW_MUCH_OR_HOW_OFTEN}(?![a-z])", re.IGNORECASE)
_WORDS_ABOUT_DOSES = re.compile(
    rf"(?<![a-z])(?:{_HOW_MUCH_OR_HOW_OFTEN}|{WORD_NUMBER}|up|to|at|most|no|more|than"
    r"|max(?:imum)?|of|an?|the|or|and|in|as|needed|minutes?|hours?|hrs?|days?|nights?|weeks?"
    r"|morning|evening|bedtime)(?![a-z])|[\W\d]",
    re.IGNORECASE,
)


def _points_ahead(text: str) -> bool:
    """Whether a text says that a list follows, as "Do not:" and "Avoid the following" do."""
    if text.endswith(":"):
        return not is_section_name(text) and not is_title(text)
    return _POINTS_AHEAD.search(text) is not None


_REFERS_TO_A_LIST = re.compile(
    r"\b(?:(?:any|one|all|none) of (?:these|the above)|the above|these (?:signs|symptoms|problems))\b"
    r"(?!(?: \w+){0,2}: ?\S)",  # "any of these: chest pain" has its list right there
    re.IGNORECASE,
)


def refers_to_a_list(text: str) -> bool:
    """ "If you have any of these, call us." It needs the list, which can come first."""
    return _REFERS_TO_A_LIST.search(text) is not None


@lru_cache(maxsize=4096)
def opens_a_list(text: str) -> bool:
    """Whether what follows needs these words: "Do not:", "Call 911 if", "AVOID", "First week"."""
    if is_an_answer(text):
        return False
    if says_ok_to_a_group(text) and not ends_sentence(text):
        return True
    text = straight_quotes(_last_sentence(text))
    if _points_ahead(text) or text.endswith("?") or is_only_a_sign(text) or is_only_a_yes(text):
        return True
    text = without_null_sign(text)
    if ends_sentence(text):
        return False
    if side_of_items_below(text) is Side.dont:
        return True
    if len(text.split()) > _MAX_HEADING_WORDS or is_surely_advice_for_a_case(text):
        return False
    if names_warnings(text):  # before the titles: "Danger signs after surgery" isn't one
        return True
    if is_section_name(text) or is_title(text):
        return False
    return bool(
        _CUT_SHORT.search(text) or _HEADING_THAT_COUNTS.fullmatch(text) or only_gives_a_time(text)
    )


def is_only_a_cross(text: str) -> bool:
    """A "✗" on its own is the heading of what comes below it, as "Do not:" is."""
    return len(text) == 1 and text in CROSSES


def is_only_a_sign(text: str) -> bool:
    return is_only_a_cross(text) or text in list(NULL_SIGNS)


def only_gives_a_time(text: str) -> bool:
    """ "First 24 hours" and "After 2 weeks:", unlike "After 2 weeks you may:"."""
    return gives_a_time(text) and not _WORDS_ABOUT_TIME.sub("", text)


def only_gives_a_dose(text: str) -> bool:
    """ "2 pills every 6 hours" and "Twice a day", unlike "3 meals a day"."""
    return _GIVES_A_DOSE.search(text) is not None and not _WORDS_ABOUT_DOSES.sub("", text)


@lru_cache(maxsize=4096)
def gives_a_time(text: str) -> bool:
    return any(quantity.measure is Measure.time for quantity in quantities(text)) or bool(
        vague_lengths(text)
    )


def _last_sentence(text: str) -> str:
    return _SENTENCE_BREAK.sub(r"\1\n", text).split("\n")[-1]


_BAN = re.compile(
    r"\b(?:not|don'?ts?|dont's|never|avoid\w*|no|stop|cannot|can't|shouldn't|mustn't|without"
    rf"|restrictions?|limits?|limitations?|precautions?|forbidden)\b|^[{CROSSES}]$",
    re.IGNORECASE,
)
_OWN_BAN = re.compile(r"(?:do not|don't|never|no)\b", re.IGNORECASE)


@lru_cache(maxsize=4096)
def is_a_ban(text: str) -> bool:
    return _BAN.search(straight_quotes(text)) is not None or side_of_items_below(text) is Side.dont


@lru_cache(maxsize=4096)
def has_its_own_ban(text: str) -> bool:
    """ "No driving" under the heading "Avoid" is clear, and "Avoid: No driving" isn't."""
    return _OWN_BAN.match(straight_quotes(text)) is not None


_SAYS_WHAT_TO_DO = re.compile(
    r"\byou (?:may|can|should|must|will|might)\b|\bok(?:ay)? to\b|\b(?:normal|allowed|safe)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=4096)
def says_what_to_do(introduction: str) -> bool:
    """Whether it is enough on its own. "Exercise:" isn't, in a list of things to avoid."""
    return bool(
        is_a_ban(introduction)
        or sends_for_help(introduction)
        or _SAYS_WHAT_TO_DO.search(introduction)
    )


def allows_a_list(introduction: str) -> bool:
    """ "OK to do" and "After 2 weeks you may:", unlike "You may not:"."""
    return bool(_SAYS_WHAT_TO_DO.search(introduction)) and not is_a_ban(introduction)


# "Do not:" can't go on with "You may shower", so the list has ended there.
_NEW_RULE = re.compile(
    r"(?:you(?:'ll)? (?:may|can(?!'t|not| not)|should|will|must|might|need)"
    r"|call|please|we|do not|don't|never|always|follow|continue|resume|drink plenty|make sure"
    r"|be sure|it is|it's|ok to|okay to|there (?:is|are|may)"
    r"|(?:your|some|most|many) (?:\w+ ){1,3}(?:is|are|may|will|can|should))\b"
    r"|.* (?:is|are) (?:encouraged|fine|ok|okay|allowed|good|important|normal)\b",
    re.IGNORECASE,
)
_CONDITION = re.compile(r"(?:if|when)\b", re.IGNORECASE)


def starts_a_new_rule(text: str, opener: str) -> bool:
    text = straight_quotes(text)
    return bool(_NEW_RULE.match(text)) or (is_a_ban(opener) and bool(_CONDITION.match(text)))


@lru_cache(maxsize=4096)
def sends_for_help(text: str) -> bool:
    return asks_for_help(text)


# Headings

_SECTION_WORDS = frozenset(
    """
    activity activities diet food foods eating drinking nutrition meals fluids medicine medicines
    medication medications meds pain control management relief comfort wound wounds incision
    incisions cut cuts care caring dressing dressings bandage bandages stitches staples hygiene
    follow-up followup follow up appointment appointments visit visits questions contact
    information info instructions discharge home recovery surgery surgical post-op postop
    postoperative procedure operation general daily routine about your you the a an and or of for
    after to at in on with other important notes note bowel bowels constipation nausea vomiting
    anesthesia ice swelling therapy physical equipment sleep sleeping rest resting do
    """.split()
)
_CAN_BE_BANNED = frozenset(
    """
    driving lifting exercise exercises sports sex bathing bath baths shower showers showering
    washing swimming work school returning return stairs travel flying alcohol smoking walking
    """.split()
)
_TROUBLES = frozenset(
    """
    bleeding bruising constipation emergencies emergency infection itching nausea numbness pain
    swelling vomiting
    """.split()
)
_CAN_BE_ADVICE = frozenset("daily do ice rest resting return sleep sleeping".split())
_DOS_AND_DONTS = re.compile(r"do'?s (?:and|&) don'?ts", re.IGNORECASE)
_TITLE = re.compile(
    r"\b(?:instructions|discharge|surgery|procedure|center|clinic|hospital|medical group"
    r"|associates|\w+(?:ectomy|plasty|scopy|otomy))\b|\b(?:repair|replacement|removal)$",
    re.IGNORECASE,
)


def is_section_name(text: str) -> bool:
    """Whether a text only names a subject, as "Wound care" does. "Driving" can also be an item."""
    return _is_made_of(text, _SECTION_WORDS)


_NAMES_A_SUBJECT = (_SECTION_WORDS | _CAN_BE_BANNED | _TROUBLES) - _CAN_BE_ADVICE
_WHAT_TO_EXPECT = re.compile(r"what(?:'s| is| to) (?:normal|common|expect(?:ed)?)\b", re.IGNORECASE)
_IN_A_CERTAIN_WEEK = re.compile(
    r"\b(?:in|of) (?:the|your) (?:first|second|third|fourth) (?:day|week|month)s?\b", re.IGNORECASE
)


def only_names_a_subject(text: str) -> bool:
    """ "Driving." and "EMERGENCIES", unlike "No driving" and "Clear liquids only"."""
    name = straight_quotes(text).rstrip(" .:")
    if _is_made_of(_WHAT_TO_EXPECT.sub("recovery", name), _NAMES_A_SUBJECT):
        return True
    return name.isupper() and (
        names_warnings(name) or not reads_like_advice(_IN_A_CERTAIN_WEEK.sub("", name))
    )


def is_heading(text: str) -> bool:
    if (
        _has_a_sign_behind_it(text)
        or ends_sentence(text)
        or is_unfinished(text)
        or len(text.split()) > _MAX_HEADING_WORDS
    ):
        return False
    if _is_made_of(text, _SECTION_WORDS | _CAN_BE_BANNED) or is_title(text):
        return True
    return is_set_like_a_heading(text) and not _gives_advice(text)


def _has_a_sign_behind_it(text: str) -> bool:
    """ "Driving ✗" says no to driving, and "DON'T ✗" is a heading."""
    return text[-1:] in tuple(TICKS + CROSSES) and side_of_heading(text) is None


def may_be_page_header(repeated: str) -> bool:
    """Whether a row that comes back can be a name, and not advice, a subject or an opening."""
    is_subject = _is_made_of(repeated, _SECTION_WORDS | _CAN_BE_BANNED)
    return not (is_subject or opens_a_list(repeated) or reads_like_advice(repeated))


@lru_cache(maxsize=4096)
def is_label(text: str, following: str) -> bool:
    """ "Drain" above "Empty it twice a day.", and "Driving" above "No driving for 2 weeks." """
    is_short = len(text.split()) <= _MAX_LABEL_WORDS and text[0].isupper()
    is_name = is_short and not (ends_sentence(text) or is_unfinished(text) or _gives_advice(text))
    is_about_it = needs_its_heading(following) or subjects_in(text) & subjects_in(following)
    return is_name and ends_sentence(following) and bool(is_about_it)


def _is_made_of(text: str, known: frozenset[str]) -> bool:
    plain = straight_quotes(text).lower().strip(" :")
    words = re.findall(r"[a-z][a-z'-]*|\d+", plain)
    return bool(_DOS_AND_DONTS.fullmatch(plain)) or bool(words) and known.issuperset(words)


def is_title(text: str) -> bool:
    """The sheet's own title, or the clinic's name."""
    return (
        bool(_TITLE.search(text))
        and not _gives_advice(text)
        and not _CUT_SHORT.search(text.rstrip(":"))
    )


def is_written_like(text: str, item: str) -> bool:
    """Whether a text can be one more item of a list: "Swimming" after "Drive", not "Wound care"."""
    has_same_style = (text.isupper(), ends_sentence(text)) == (item.isupper(), ends_sentence(item))
    is_new_heading = is_set_like_a_heading(text) and not is_set_like_a_heading(item)
    return has_same_style and not (is_new_heading or is_section_name(text) or is_title(text))


def is_set_like_a_heading(text: str) -> bool:
    long_words = [word for word in re.findall(r"[^\W\d_][\w'’-]*", text) if len(word) > 3]
    is_title_case = len(long_words) > 1 and all(word[0].isupper() for word in long_words)
    return text.isupper() or is_title_case


# Advice

_SPEAKS_TO_THE_PATIENT = re.compile(
    r"\byou(?:'ll|'re)?\b.*\b(?:may|can|can't|cannot|should|will|must|might|need|have|are|feel)\b"
    r"|\b(?:normal|common|expected|important)\b",
    re.IGNORECASE,
)


_LEAVES_NOTHING_ELSE = re.compile(r"(?<!\buse) only\W*$", re.IGNORECASE)  # "Clear liquids only"
_PART_BREAK = re.compile(r"(?<=[.:!?])\s+")


def reads_like_a_sentence(text: str) -> bool:
    return ends_sentence(text) or has_its_own_ban(text) or bool(_SPEAKS_TO_THE_PATIENT.search(text))


def reads_like_advice(text: str) -> bool:
    return bool(donts(text)) or any(map(_reads_like_advice, _PART_BREAK.split(text)))


def is_a_sentence_of_advice(text: str) -> bool:
    return ends_sentence(text) and reads_like_advice(text)


def _reads_like_advice(text: str) -> bool:
    is_about_recovery = bool(subjects_in(text)) and not is_heading(text)
    says_no = rules_something_out(text)
    return _gives_advice(text) or is_about_recovery or says_no or bool(blanks(text))


def is_a_command(text: str) -> bool:
    """ "Keep the bandage dry", unlike "Limit these"."""
    return starts_with_a_command(text) and not is_a_ban(text)


def _gives_advice(text: str) -> bool:
    text = straight_quotes(text)
    return bool(
        donts(text)
        or sets_a_limit(text)
        or sends_for_help(text)
        or _LEAVES_NOTHING_ELSE.search(text)
        or starts_with_a_command(text)
        or _SPEAKS_TO_THE_PATIENT.search(text)
    )


_ANSWER = re.compile(
    r"\W*(?:none|nothing|not\b|no\W*$|no,|yes|ok\b|okay|after|before|until|for|in|as|only|once"
    r"|\d|(?:up to|at least|about) \d)",
    re.IGNORECASE,
)
_POINTS_BACK = re.compile(r"\b(?:it|them)\b", re.IGNORECASE)
_MAX_WORDS_WITHOUT_A_VERB = 4


def needs_its_heading(text: str) -> bool:
    """ "None for 2 weeks" and "Clear liquids" don't say what they are about."""
    first = split_sentences(text)[0]
    is_bare = len(first.split()) <= _MAX_WORDS_WITHOUT_A_VERB and not reads_like_advice(first)
    return is_bare or _ANSWER.match(first) is not None or points_back(first)


def points_back(text: str) -> bool:
    """ "Empty it twice a day", but not "If it hurts" or "Clean the drain and empty it"."""
    match = _POINTS_BACK.search(text)
    return match is not None and not subjects_in(text[: match.start()])


_NEXT_STEP = re.compile(
    r"\W*(?:then|after (?:that|this)|afterwards?|until then|otherwise|but|however|unless|except|or"
    r"|if (?:so|not))\b",
    re.IGNORECASE,
)


def is_next_step(text: str) -> bool:
    """ "Then you may shower" says something else without the step before it."""
    return _NEXT_STEP.match(text) is not None


_ASKS_OR_NAMES = re.compile(r"(?:when|who|where|how|what|why|things|signs?)\b", re.IGNORECASE)


def stands_alone(heading: str) -> bool:
    """Whether a heading is advice by itself: "Call 911", but not "Avoid" or "When to call us"."""
    return bool(
        _gives_advice(heading)
        and not _CUT_SHORT.search(heading)
        and not _ASKS_OR_NAMES.match(heading)
        and not heading.endswith("?")
    )


def joined(introduction: str, text: str) -> str:
    """The checks and the patient page look for a colon after an introduction."""
    has_a_mark = introduction[-1] in f":;,–—-.?!{TICKS}{CROSSES}{NULL_SIGNS}"
    return f"{introduction}{'' if has_a_mark else ':'} {text}"


def introduction_of(text: str) -> Optional[str]:
    """ "Do not:" in "Do not: drive", or None if the rest may not be one item of a list.

    "Avoid ibuprofen: take acetaminophen" must not look like a list of things to avoid.
    """
    before, _, item = text.rpartition(": ")
    is_a_whole_list = "\n" in text
    if is_a_whole_list or not (before and item):
        return None
    introduction = f"{before}:"
    nearest = straight_quotes(introduction).rpartition(": ")[2]
    is_unclear_ban = is_a_ban(nearest) and nearest in read_through_introduction(f"{nearest} {item}")
    return None if is_unclear_ban else introduction
