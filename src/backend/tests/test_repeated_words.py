"""No text of a few repeated words may keep the server busy, since everyone else waits meanwhile.

A pattern that can read the same words in two ways takes twice as long with every repeat, so a short
text can need years. If a test fails here, the end of its traceback names the pattern. Look for two
parts of it that fit the same words. "(?>" and "++" keep the first way that fits.
"""

from __future__ import annotations

import signal
from contextlib import contextmanager
from itertools import combinations
from typing import Callable, Iterator

import pytest

from core.checks.rules import check_guide
from core.patient_details import find_patient_details
from core.review.list_readings import readings_of
from core.review.listed_items import ListedItem, all_items_of, in_no_line
from core.review.written_out import lines_written
from core.surgeries import find_surgery
from db.models import GuideVersion
from ingestion.source_importer import Packet
from tests.pasted_sheets import problems_in, sorted_guides
from tests.planted_faults import TODAY, build_guide

# A laptop reads each text in less than a second. A CI machine needs about three times as long.
MAX_SECONDS = 10
MAX_LENGTH_OF_A_NAME = 200
PIECES = [
    *("week 2 - ", "- days ", "Week 1: ", "tub bath ", "First,", "heavy/", "cream "),
    *("☐ Yes ☒ No ", "☑ Yes ", "[x] Yes "),
    *("no ", "and ", "if ", "a, ", "1. ", "• ", "(", "7", "'", "-", " ", "\t", "\n"),
]
PAIRS = ["".join(pair) for pair in combinations(PIECES, 2)]
# A pattern only tries every way if something doesn't fit, and some start behind certain words.
PLACES = [
    *("{}", "Chest {}", "{} ✗ x", "• {}x\n• Drive", "Activity:\nSwim\n{}x", "Driving {}x"),
    "Do not drive, {}x",
]
TEXTS = [
    *(place.format(piece * 300) for place in PLACES for piece in PIECES),
    *(f"{pair * 40} ✗ x" for pair in PAIRS),
    f"During, also, wait{' ' * 1000}x",
]


class TookTooLong(Exception):
    pass


@contextmanager
def time_limit(seconds: float) -> Iterator[None]:
    """Stop even in the middle of a pattern, so that a slow one fails and doesn't hang the tests."""

    def stop(*_: object) -> None:
        raise TookTooLong(f"more than {seconds} seconds")

    before = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def paste(text: str) -> None:
    find_patient_details(text)
    for guide in sorted_guides(text):
        problems_in(guide)


def type_a_line(text: str) -> None:
    guide, packet = _guide_with_a_line(text)
    check_guide(guide, packet, TODAY)


def review_a_line(text: str) -> None:
    """What the page offers for a line, and what a change of it may not lose."""
    guide, _ = _guide_with_a_line(text)
    readings_of(guide.statements[0])
    lines_written(text)
    in_no_line([ListedItem(item, option=None) for item in all_items_of(text)], guide.statements)


def _guide_with_a_line(text: str) -> tuple[GuideVersion, Packet | None]:
    """It has published sources, which the line is compared with."""
    line = {"topic": "activity", "text": text, "action_level": "none", "origin": "clinician"}
    phones = {"daytime_phone": "402-555-0100", "after_hours_phone": "402-555-0199"}
    return build_guide({"packet": "knee_replacement", **phones, "lines": [line]})


@pytest.mark.parametrize("read", [paste, type_a_line, review_a_line])
@pytest.mark.parametrize("text", TEXTS, ids=lambda text: f"{text[:25]}…{text[-9:]}")
def test_repeated_words_are_read_in_seconds(text: str, read: Callable[[str], None]):
    with time_limit(MAX_SECONDS):
        read(text)


@pytest.mark.parametrize("words", [*PIECES, *PAIRS])
def test_a_surgery_of_repeated_words_is_read_in_seconds(words: str):
    with time_limit(MAX_SECONDS):
        find_surgery((words * MAX_LENGTH_OF_A_NAME)[:MAX_LENGTH_OF_A_NAME])
