"""What the checks return: problems a clinician must settle, and notes that block nothing."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import Optional

from core.licences import LicensedSource
from core.wording import straight_quotes
from db.models import ActionLevel, Statement, Topic
from ingestion.source_importer import SuggestedLine


class Kind(StrEnum):
    missing = auto()
    lost_words = auto()  # a "not", a limit or a number of the pasted sheet that is in no line
    left_out_sign = auto()  # a drafted guide's pages, or a drug label, name one that no line has
    left_out_limit = auto()  # they forbid something or give it a time, and no line says so
    blank = auto()  # "See Dr. ____ on ____"
    mixed_sides = auto()  # what is OK and what isn't in one line, as in a table without columns
    other_number = auto()  # a phone number that isn't one of the clinic's two
    warning_level = auto()  # a warning sign with the wrong action, or none
    contradiction = auto()
    changed_number = auto()
    dropped_dont = auto()
    medicine = auto()  # a medicine, dose or schedule in reworded text
    quote = auto()  # not one of the source's passages
    source_rights = auto()  # the source's terms don't allow the line as it stands
    vague = auto()
    counts_from_today = auto()
    unstated_days = auto()  # shown on days the line never mentions
    no_source = auto()
    wrong_country = auto()
    left_out_part = auto()  # a line quotes a warning sign without saying it, or an AI model says so
    # Only an AI model finds these two. It can also report a contradiction or something vague.
    other_meaning = auto()  # than the passage or the sheet that the line comes from
    wrong_heading = auto()


class Need(StrEnum):
    """What the clinician has to supply to settle a problem."""

    line = "a line about it, or a note that it isn't needed"
    phone = "the phone number"
    number_to_call = "the number patients should call"
    blank = "what goes in the blank"  # or the line can be deleted
    whole_sentence = "the whole sentence in one line"
    do_or_dont = "whether patients may do this or not"
    limit = "when or for whom this is"
    one_side = "a line for what is OK, and another for what isn't"
    pounds = "the most the patient may lift, in pounds"
    end = "when the limit ends, counted from surgery"
    length = "how long, as a number"
    temperature = "the temperature, in °F"
    one_answer = "which one is right"
    days_after_surgery = "the time, counted from surgery"
    action = "what the patient should do: call 911 or call the clinic"
    source_wording = "a line that matches its source, or your own rule"
    # Settled only by changing or deleting the line. The source's terms forbid rewording it.
    exact_words = "the source's exact words, or your own rule without the source"
    own_rule = "a choice: keep it as your own rule, edit it or delete it"
    us_term = "the US term"


class NoteKind(StrEnum):
    compared_with = auto()
    no_published_source = auto()
    source_overdue = auto()
    reading_level = auto()


@dataclass(frozen=True)
class SourcePassage:
    """A source's exact words, with the source, so the reviewer can see whose they are."""

    text: str
    source: LicensedSource
    excerpt: tuple[str, ...]  # the parts about the subject, in order. All of it if it's short


class Amount(StrEnum):
    """What a number box asks for."""

    pounds = auto()
    time = auto()
    temperature = auto()  # °F
    times_a_day = auto()


@dataclass(frozen=True)
class NumberBox:
    asks_for: Amount


@dataclass(frozen=True)
class LineToFill:
    line: Statement
    parts: tuple[str | NumberBox, ...]  # what the patient will read, in order


@dataclass(frozen=True)
class FillIn:
    """The lines a number settles. The same number goes into every box that asks for it."""

    lines: tuple[LineToFill, ...]
    choices: tuple[str, ...] = ()  # the amounts the lines give now, when they contradict


@dataclass(frozen=True)
class AiFinding:
    """The exact words that an AI model means. The rest of the problem comes from the code."""

    words: tuple[str, ...]  # in each of the problem's lines, in their order
    basis_words: Optional[str]  # in the problem's only passage: what the line is based on
    is_from_the_sheet: bool  # and not from a published page


@dataclass(frozen=True)
class LeftOut:
    """What a page forbids or gives a time. The reviewer adds it as a line, or leaves it out."""

    topic: Topic
    text: str  # the line, in the passage's own words
    passages: tuple[SourcePassage, ...]  # the line quotes the first. The others say the same.


@dataclass(frozen=True)
class Problem:
    key: str  # the same after any edit that leaves this problem as it was
    kind: Kind
    message: str
    needs: tuple[Need, ...]
    lines: tuple[Statement, ...] = ()
    missing: Optional[str] = None  # the topic, or "phone_numbers", when there is no line
    missing_level: ActionLevel = ActionLevel.none  # what the missing line tells patients to do
    passages: tuple[SourcePassage, ...] = ()
    sheet_rows: Optional[str] = None  # what the clinic's own sheet says there
    suggested_lines: tuple[SuggestedLine, ...] = ()  # sourced lines that would settle it
    left_out: tuple[LeftOut, ...] = ()  # it is settled once each of these has an answer
    fill_in: Optional[FillIn] = None  # set when a number settles it
    bare_items: tuple[str, ...] = ()  # of a table, in a line that says nothing about them
    has_open_rows: bool = False  # beside a row that says OK, to be written out as lines
    disagreement: Optional[str] = None  # the question that published sources answer differently
    ai_finding: Optional[AiFinding] = None  # empty: a rule found it
    # The exact words that a rule means, for the rules on mistakes that an AI model also reports.
    words: tuple[str, ...] = ()  # in its lines
    source_words: tuple[str, ...] = ()  # in its source


@dataclass(frozen=True)
class Note:
    kind: NoteKind
    message: str
    lines: tuple[Statement, ...] = ()


@dataclass(frozen=True)
class Findings:
    problems: tuple[Problem, ...]
    notes: tuple[Note, ...]


def key_for(kind: Kind, *subject: str) -> str:
    """A key made of what the problem is about, such as "missing:bleeding".

    Never of line numbers, ids or topics, which change when a line is moved or a guide is
    copied to a new version.
    """
    return ":".join([kind, *subject])


def words_key(text: str) -> str:
    """A short key for some wording. Capitals and punctuation don't change it."""
    words = re.findall(r"[a-z0-9.]*[a-z0-9]", straight_quotes(text).lower().replace("'", ""))
    return hashlib.sha256(" ".join(words).encode()).hexdigest()[:12]
