"""Write a row of a pasted table as one line, if it can't turn into its opposite that way.

A row says it all if it gives a fact, such as a dose or an appointment, or if it starts with a time
and goes on with what to do then. "Drive<tab>2 weeks" can mean from then on or until then, and
"Lifting<tab>No" needs its heading.
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.avoid_rule import is_avoid_line
from core.checks.subjects import subjects_in
from core.harmless_words import has_only_harmless_words
from core.headings import ACTIVITIES, ACTIVITY_VERBS
from core.introductions import CROSSES, TICKS
from core.often_banned import is_often_banned, sets_a_goal
from core.quantities import Measure, quantities
from core.sheets.wording import (
    ends_sentence,
    gives_a_time,
    has_its_own_ban,
    is_a_ban,
    is_a_command,
    is_a_sentence_of_advice,
    is_section_name,
    only_gives_a_time,
    sends_for_help,
)
from core.sides import side_of_mark
from core.wording import straight_quotes

# Headings made of these words only ask when or how, so a line reads right without them.
_NEEDLESS_WORDS = frozenset(
    """
    a activities activity after again amount and appointment are at be begin can care clinic
    date day days details directions do doctor dose drink drop drops drug each eat equipment
    exercise exercises expect eye feel food for go have how i if instructions is
    it item location many may meal medication medications medicine medicines much name notes notice
    number often ok okay operation phase phone place plan purpose reach
    reason restart resume return s safe safely start starting step supplies supply surgery
    symptom symptoms take task temperature test the then this time timing to topic treatment used
    visit week weeks what when why with wound you your
    """.split()
)
# "Problem<tab>What to do", unlike "Problem foods".
_NAMES_A_PROBLEM = re.compile(r"problems?(?!\s+\w)", re.IGNORECASE)
_SAYS_WHEN = re.compile(
    r"(?:after|once|when|as soon as|starting|not (?:until|before))\s+\S"
    r"|(?:not yet|any ?time|right away)\b",
    re.IGNORECASE,
)
_NOT = re.compile(r"not\b", re.IGNORECASE)
_ANSWER = re.compile(
    r"(?:yes|no|not|none|nothing|ok|okay|wait|never|avoid|don'?t|stop|skip|pause|limit(?:ed)?"
    r"|later|too|hold(?=$|\s+(?:off|until|for))|[xyn](?!-))\b|0$",
    re.IGNORECASE,
)
_SIGN = re.compile(rf"[{TICKS}{CROSSES}Ø∅]")
_TICK = re.compile(rf"[{TICKS}]\ufe0f?")
_HOW_OFTEN = re.compile(
    r"\b(?:every|hourly|daily|nightly|twice|once (?:a|an|per)|as needed|with (?:food|meals)"
    r"|at bedtime)\b",
    re.IGNORECASE,
)
_SERVING = re.compile(
    r"\d\s*(?:cups?|g|oz|ounces?|cc|puffs?|sprays?|patch(?:es)?|capfuls?|units?|calories)\b",
    re.IGNORECASE,
)
_PHONE_NUMBER = re.compile(r"\d{3}[-. ]\d{4}\b")
_DATE = re.compile(
    r"\b\d{1,2}/\d{1,2}\b|\b(?:jan|feb|mar|apr|may|june?|july?|aug|sept?|oct|nov|dec)[a-z]*\.? \d",
    re.IGNORECASE,
)
_AFTER_SURGERY = re.compile(
    r"\d+\s+(?:day|week|month)s?\s+after\s+(?:(?:your|the)\s+)?(?:surgery|operation|procedure)$",
    re.IGNORECASE,
)
_CLOCK_TIME = re.compile(r"\b\d{1,2}(?::\d\d)?\s*[ap]\.?m\b|\b\d{1,2}:\d\d\b", re.IGNORECASE)
_VISIT = re.compile(
    r"\b(?:dr|doctor|surgeon|nurse|clinic|visits?|appointments?|check(?:-?up)?|follow-?up"
    r"|therap(?:y|ist)|x-?rays?|scans?|tests?|removal)\b",
    re.IGNORECASE,
)
_NAME_OF_A_TIME = re.compile(
    r"(?:(?:same|next|first|every|each)\s+)?(?:days?|nights?|mornings?|afternoons?|evenings?|noon"
    r"|bedtime|today|tonight|tomorrow|breakfast|lunch|dinner|(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri"
    r"|sat(?:ur)?|sun)(?:days?)?)\W*$",
    re.IGNORECASE,
)
_MOMENT_OF_THE_DAY = re.compile(
    r"(?:before|after|with)\s+(?:(?:a|your|the|each|every)\s+)?(?:shower(?:ing)?|bath|meals?|breakfast"
    r"|lunch|dinner|bed)$",
    re.IGNORECASE,
)
_MAX_WORDS_OF_A_NAME = 2
_ONLY_NUMBERS = re.compile(r"\d[\d.,]*(?:\s*(?:-|–|to|or)\s*\d+)?(?:\s*(?:\+|and up))?", re.I)
_ASKS_HOW_MANY = re.compile(
    r"\b(?:how (?:many|much)|number|amount|repetitions?|reps|sets|times|minutes)\b", re.IGNORECASE
)
_STARTS_LIKE_A_TIME = re.compile(
    r"(?:(?:the\s+)?(?:first|next|same|second|third)|(?:day|night|week|month|hour)s?\s+\d|after|from"
    r"|starting|once)\b",
    re.IGNORECASE,
)
_STARTS_WITH_A_MARK = re.compile(r"[^\w(]")
# What the first column of a table can list, if nobody would ask whether it is allowed.
_MEDICINE = re.compile(r"(?:.*\s)?(?:medicines?|medications?|drugs?|pills?)$", re.IGNORECASE)
_HAS_A_DATE = re.compile(
    r"(?:.*\s)?(?:appointments?|visits?|follow-?ups?|doctors?|tests?|exams?)$", re.IGNORECASE
)
_THING = re.compile(
    rf"{_MEDICINE.pattern}|(?:.*\s)?(?:drops|suppl(?:y|ies)|equipment|meals?|food group|zone"
    r"|problems?|symptoms?|signs?|scores?|providers?|office|locations?|services?|incisions?"
    r"|devices?|dressings?|bandages?|closures?|procedures?|class(?:es)?|sessions?|team members?"
    r"|you (?:have|notice|feel|see))$",
    re.IGNORECASE,
)
_EXERCISE = re.compile(r"(?:.*\s)?(?:exercises?|stretch(?:es)?)$", re.IGNORECASE)
_HOW_TO_DO_IT = re.compile(
    r"(?:where|with|how|hold|sets|reps|repetitions|repeat|times|purpose|helps)\b", re.IGNORECASE
)
# "Ibuprofen<tab>Bleeding" below "Medicine<tab>Why" can be why not to take it.
_CAN_SAY_ANYTHING = re.compile(r"(?:notes?|comments?|details?|why|reasons?|status)$", re.I)
# Headings with a word that could ban something elsewhere: "Foods that cause gas".
_NAMES_A_FACT = re.compile(
    r"(?:(?:possible|likely|common)\s+)?causes?$|(?:last|next)\s+(?:dose|taken|given)(?:\s+due)?$"
    r"|(?:side effects|signs|symptoms)\s+to\s+watch(?:\s+for)?$|warning signs?$|how soon$"
    r"|next time you (?:may|can) take it$",
    re.IGNORECASE,
)
_HOLD = re.compile(r"hold(?:\s+(?:for|time))?$", re.IGNORECASE)
_SECONDS = re.compile(r"\d+\s*(?:s|secs?|seconds?|min|minutes?)$|[-–—]?$", re.IGNORECASE)
_ACTIVITY = re.compile(
    rf"\b{ACTIVITIES}\b|\b(?:walk|rest)|^(?:\w+\s+)?{ACTIVITY_VERBS}\b|\b{ACTIVITY_VERBS}$",
    re.IGNORECASE,
)

# "1 week" below one of these is from then on, unlike below "When" or "How long".
_NAMES_A_START = re.compile(
    r"when\s+(?:you\s+(?:can|may)|it(?:'s|\s+is)\s+(?:safe|ok|okay|fine)\s+to)\s+(?:safely\s+)?"
    r"(?:start|begin|resume|do|return\s+to|go\s+back\s+to)\b[^?]*",
    re.IGNORECASE,
)
_MAY_NAME_AN_END = re.compile(
    r"\s*(?:until|till|for|during|within|up\s+to|first|the)\b", re.IGNORECASE
)


def bans_nothing(headings: list[str], rows: list[list[str]]) -> bool:
    """Whether the headings only name what is in their columns. "OK?" asks for a yes or a no."""
    first_heading = headings[0]
    is_a_time = gives_a_time(first_heading) or _CLOCK_TIME.match(first_heading) is not None
    is_a_row = is_a_time or not all(headings[1:])  # "Week 1<tab>Drive"
    return not is_a_row and all(
        not _may_ban(heading) or _is_held_for_seconds(heading, cells)
        for heading, *cells in zip(headings, *rows)
    )


def _is_held_for_seconds(heading: str, cells: list[str]) -> bool:
    """ "Hold" is how long to keep a stretch, and in "Ibuprofen<tab>Until day 5" it is a ban."""
    return _HOLD.match(heading) is not None and all(map(_SECONDS.match, cells)) and any(cells)


def _may_ban(heading: str) -> bool:
    if _NAMES_A_FACT.match(heading):
        return False
    is_a_name = not ("?" in heading or ends_sentence(heading) or _STARTS_WITH_A_MARK.match(heading))
    return not (is_a_name and (_is_needless(heading) or has_only_harmless_words(heading)))


def is_surely_a_row(cells: list[str]) -> bool:
    """ "Shower<tab>After 2 days" or "Ibuprofen<tab>600 mg", unlike "Activity<tab>When"."""
    if len(cells) != 2 or cells[1].endswith("?"):
        return False
    label, rest = cells
    if is_section_name(label) and is_a_sentence_of_advice(rest):
        return True
    names_something = subjects_in(label) or _says_how_much(rest) or says_when(label)
    is_a_heading = _is_needless(label)
    return _gives_an_appointment(cells) or (
        bool(names_something) and not is_a_heading and says_it_all(cells)
    )


def with_times_for_ticks(row: list[str], headings: list[str]) -> list[str]:
    """ "Ibuprofen<tab>Morning<tab><tab>Night" for a medicine with ticks below these times."""
    if not _MEDICINE.match(headings[0]):
        return row
    return [
        heading if _TICK.fullmatch(cell) and _NAME_OF_A_TIME.match(heading) else cell
        for cell, heading in zip(row, headings)
    ]


def says_it_all(row: list[str], headings: Optional[list[str]] = None) -> bool:
    """Whether a row reads right as one line, with those of its headings that it needs."""
    label, *others = row
    rest = list(filter(None, others))
    if not (label and rest) or (len(rest) < len(others) and _drops_an_empty_cell(row, headings)):
        return False
    if len(row) == 2 and (has_its_own_ban(rest[0]) or _NOT.match(rest[0])):
        return len(rest[0].split()) > 1 and is_avoid_line(f"{label}: {rest[0]}")
    if not _is_a_name(label) or any(map(_is_an_answer, rest)):
        return False
    if _gives_a_start(row, headings):
        return True
    if says_when(label) or _is_a_number_of(label, headings):
        return not _only_names_an_activity(row, headings)
    if only_gives_a_time(label):
        return False
    if len(row) == 2 and (_SAYS_WHEN.match(rest[0]) or is_a_sentence_of_advice(rest[0])):
        return True
    return _gives_a_fact(row, headings) or (
        headings is not None and (_says_what_to_do(row) or _describes_a_thing(row, headings))
    )


def line_of(row: list[str], headings: Optional[list[str]] = None) -> str:
    """ "Ibuprofen: 600 mg, Every 6 hours", or "Ibuprofen: 600 mg (Morning)"."""
    if headings is None:
        return f"{row[0].rstrip(':')}: {row[1]}"
    if _gives_a_start(row, headings):
        return f"{headings[1].rstrip(':')}: {row[0].rstrip(':')}: {row[1]}"
    label, *rest = _with_headings(row, headings)
    return f"{label.rstrip(':')}: {', '.join(rest)}"


def _gives_a_start(row: list[str], headings: Optional[list[str]]) -> bool:
    """ "Driving<tab>1 week" below "Activity<tab>When you can start"."""
    if headings is None or len(row) != 2:
        return False
    label, time = row
    names_a_start = _NAMES_A_START.fullmatch(straight_quotes(headings[1])) is not None
    is_open = only_gives_a_time(time) and not (
        _SAYS_WHEN.match(time) or _MAY_NAME_AN_END.match(time)
    )
    return names_a_start and is_open and _is_needless(headings[0]) and not says_when(label)


def _with_headings(row: list[str], headings: list[str]) -> Iterator[str]:
    label, first_heading = row[0], headings[0]
    if _is_a_number_of(label, headings):
        yield f"{first_heading} {label}"
    else:
        yield label if _is_needless(first_heading) else f"{label} ({first_heading})"
    for cell, heading in zip(row[1:], headings[1:]):
        if cell:
            yield cell if cell == heading or _is_needless(heading) else f"{cell} ({heading})"


def _is_needless(heading: str) -> bool:
    words = _NAMES_A_PROBLEM.sub("", heading).lower()
    return _NEEDLESS_WORDS.issuperset(re.findall(r"[a-z]+|\d", words))


def _drops_an_empty_cell(row: list[str], headings: Optional[list[str]]) -> bool:
    """An empty cell counts for nothing only if the headings of the others stay in the line."""
    return headings is None or any(
        _is_needless(heading) for cell, heading in zip(row[1:], headings[1:]) if not cell
    )


def _is_an_answer(cell: str) -> bool:
    return (_ANSWER.match(cell) or _SIGN.search(cell)) is not None


def _is_a_name(label: str) -> bool:
    """ "Shower" or "Week 1". "No driving<tab>After 2 weeks" says the opposite."""
    return not (is_a_ban(label) or side_of_mark(label) or ends_sentence(label))


def says_when(label: str) -> bool:
    """ "Days 1 to 3", "8 a.m.", "Next day", or "Over 101 F".

    "6 weeks<tab>Lift a child" can mean from then on or until then, so it isn't one.
    """
    has_a_name = any(
        name.match(label) for name in (_CLOCK_TIME, _DATE, _NAME_OF_A_TIME, _MOMENT_OF_THE_DAY)
    )
    is_a_time = _STARTS_LIKE_A_TIME.match(label) is not None and gives_a_time(label)
    is_a_fever = any(amount.measure is Measure.temperature for amount in quantities(label))
    return has_a_name or is_a_time or is_a_fever


def _is_a_number_of(label: str, headings: Optional[list[str]]) -> bool:
    """ "2" below "Week", or "4 to 6" below "Pain level"."""
    return headings is not None and _ONLY_NUMBERS.fullmatch(label) is not None


def _only_names_an_activity(row: list[str], headings: Optional[list[str]]) -> bool:
    """ "Week 1<tab>Driving", unless its heading stays with it: "Sponge bath (Bathing)"."""
    return any(
        _is_only_an_activity(cell, heading)
        for cell, heading in zip(row[1:], headings[1:] if headings else [""])
    )


def _is_only_an_activity(cell: str, heading: str) -> bool:
    if is_often_banned(cell):
        return not sets_a_goal(heading)
    is_one = len(cell.split()) <= _MAX_WORDS_OF_A_NAME and _ACTIVITY.search(cell) is not None
    return is_one and not _SAYS_WHEN.match(cell) and _is_needless(heading)


def _says_what_to_do(row: list[str]) -> bool:
    """ "Mild swelling<tab>Raise your leg". Two things to do may be a "do" and a "don't"."""
    label, *rest = row
    is_a_thing_to_do = _ACTIVITY.search(label) is not None or is_a_command(label)
    return not is_a_thing_to_do and all(is_a_command(cell) or sends_for_help(cell) for cell in rest)


def _gives_a_fact(row: list[str], headings: Optional[list[str]]) -> bool:
    label, *rest = row
    counts = headings is not None and any(
        _ONLY_NUMBERS.fullmatch(cell) and _ASKS_HOW_MANY.search(heading)
        for cell, heading in zip(rest, headings[1:])
    )
    is_a_count = counts and _ACTIVITY.search(label) is None or _counts_pills(row, headings)
    return any(map(_says_how_much, rest)) or is_a_count or _gives_an_appointment(row)


def _counts_pills(row: list[str], headings: Optional[list[str]]) -> bool:
    """ "Aspirin 81 mg<tab>1<tab><tab>1" below "Medicine<tab>Morning<tab>Noon<tab>Night".

    A tick is the name of its time by now.
    """
    if headings is None or not _MEDICINE.match(headings[0]):
        return False
    return all(
        _NAME_OF_A_TIME.match(heading) and (cell in ("", heading) or _ONLY_NUMBERS.fullmatch(cell))
        for cell, heading in zip(row[1:], headings[1:])
    )


def _describes_a_thing(row: list[str], headings: list[str]) -> bool:
    """ "Gauze<tab>1 box<tab>Pharmacy" below "Supply<tab>Amount<tab>Where to get it"."""
    first_heading, *others = headings
    if _HAS_A_DATE.match(first_heading):
        return True
    if _EXERCISE.match(first_heading):
        return all(map(_HOW_TO_DO_IT.match, others)) and not any(map(only_gives_a_time, row[1:]))
    says_what_it_is = not any(map(_CAN_SAY_ANYTHING.match, others))
    return (
        _THING.match(first_heading) is not None
        and says_what_it_is
        and _keeps_its_times(row, headings)
    )


def _keeps_its_times(row: list[str], headings: list[str]) -> bool:
    """ "Sling: Support the arm, 4 weeks (How long)". "Sling: 4 weeks" can be from or until then."""
    has_more_than_a_time = len(row) > 2
    return all(
        has_more_than_a_time and not _is_needless(heading)
        for cell, heading in zip(row[1:], headings[1:])
        if only_gives_a_time(cell)
    )


def _says_how_much(text: str) -> bool:
    """ "600 mg every 6 hours"."""
    says_a_serving = _HOW_OFTEN.search(text) or _SERVING.search(text)
    return says_a_serving is not None or any(
        amount.measure is Measure.dose or amount.is_rate for amount in quantities(text)
    )


def _gives_an_appointment(row: list[str]) -> bool:
    """ "Dr. Lee<tab>3/14", or a phone number. "Drive<tab>3/14" can mean from or until then."""
    label, *rest = row
    text = " ".join(rest)
    has_a_day = _DATE.search(text) or _AFTER_SURGERY.search(text)
    has_a_time = _CLOCK_TIME.search(text) or (has_a_day and _VISIT.search(label))
    is_for_a_visit = has_a_time and _ACTIVITY.search(label) is None
    return _PHONE_NUMBER.search(text) is not None or bool(is_for_a_visit)
