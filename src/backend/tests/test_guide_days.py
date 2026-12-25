"""Which days a line's own words tie it to."""

import json
from pathlib import Path

import pytest

from core.guide_days import EVERY_DAY, days_in
from ingestion.source_importer import load_packets

SAMPLE_SHEET = Path(__file__).parents[1] / "demo" / "sample_sheet.json"


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("Keep the cuts dry for 2 days.", (0, 1)),
        ("Don’t lift more than 10 lb for 2 weeks.", (0, 13)),
        ("Don’t drive for two weeks.", (0, 13)),
        ("Rest for a week.", (0, 6)),
        ("Don’t drive for the first week.", (0, 6)),
        ("Have someone stay with you for the first 24 hours.", (0, 1)),
        ("First 24 hours: Rest and drink fluids.", (0, 1)),
        ("Don’t drive for 48 hours after surgery.", (0, 2)),
        ("Don’t lift for 4 to 6 weeks.", (0, 41)),
        ("For 2 weeks, don’t lift more than 10 lb.", (0, 13)),
        ("Do not: lift more than 10 lb for 2 weeks", (0, 13)),
        ("FIRST 2 WEEKS: Do not: drive", (0, 13)),
        ("Avoid stairs until 2 weeks after surgery.", (0, 13)),
        ("You may shower after 24 hours.", (1, None)),
        ("You may shower after the first 24 hours.", (1, None)),
        ("You may shower after 48 hours.", (2, None)),
        ("After 2 days, remove the bandage and shower.", (2, None)),
        ("Desk work is usually fine after 1 to 2 weeks.", (7, None)),
    ],
)
def test_words_with_one_time_give_days(text: str, days: tuple[int | None, int | None]):
    assert days_in(text) == days


@pytest.mark.parametrize(
    "text",
    [
        "Eat small meals at first.",
        "Rest for a few days.",
        "Don’t lift for 2 weeks. Don’t drive for 1 week.",
        "Shower after 24 hours, but don’t take a bath for 2 weeks.",
    ],
    ids=["at first", "no number", "two times", "two times in a sentence"],
)
def test_no_time_or_two_times_give_every_day(text: str):
    assert days_in(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Keep it dry for 2 days. Then you may shower.",
        "No driving for 2 days, and never while taking opioids.",
        "Don’t scrub, and keep the cut dry for 2 days. Take opioids only with food.",
    ],
)
def test_a_rule_without_a_time_never_ends_with_the_one_beside_it(text: str):
    assert days_in(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Shower after 2 days, but never scrub the incision.",
        "Shower after 2 days and pat the cuts dry.",
        "Shower after 2 days, but baths are not allowed.",
        "Keep the cuts dry, and shower after 2 days.",
        "Don’t scrub; shower after 2 days.",
        "Don’t shower until after 2 days.",
        "After 2 days, remove the bandage, but never the paper strips.",
    ],
)
def test_a_rule_without_a_time_never_starts_with_the_one_beside_it(text: str):
    assert days_in(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Rest for at least 2 days.",
        "Don’t take a bath for 2 weeks or until the cuts heal.",
        "Don’t carry groceries for the first 3 months after surgery.",
        "Keep it dry for 2 days after the drain comes out.",
        "Don’t drive for 24 hours after taking opioids.",
        "If you have a drain, empty it for 2 days.",
        "Remove the bandage 2 days after surgery.",
        "Walk for 10 minutes 3 times a day.",
    ],
)
def test_a_time_that_leaves_doubt_gives_every_day(text: str):
    assert days_in(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Call us if you still throw up after 24 hours.",
        "Call 911 if you faint after 2 days.",
        "Come back to see us after 2 weeks.",
    ],
)
def test_warnings_and_visits_show_from_the_start(text: str):
    assert days_in(text) == EVERY_DAY


@pytest.mark.parametrize(
    ("text", "days"),
    [
        pytest.param(line["text"], (line.get("first_day"), line.get("last_day")), id=line["text"])
        for line in json.loads(SAMPLE_SHEET.read_text(encoding="utf-8"))["lines"]
    ],
)
def test_agrees_with_the_sample_sheet(text: str, days: tuple[int | None, int | None]):
    assert days_in(text) == days


@pytest.mark.parametrize(
    ("text", "days"),
    [
        pytest.param(line.text, (line.first_day, line.last_day), id=line.text[:40])
        for packet in load_packets().values()
        for line in packet.suggested_lines
    ],
)
def test_agrees_with_the_source_packets(text: str, days: tuple[int | None, int | None]):
    assert days_in(text) == days
