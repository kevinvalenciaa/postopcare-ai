"""A table with something between two of its rows: a page number, the clinic's name, empty rows."""

from __future__ import annotations

import pytest

from core.checks import Kind
from core.sheets.table_breaks import with_tables_whole
from tests.test_check_rules import kinds, line
from tests.test_sheet_tables import lines_of, sort

FIRST_ROWS = "DO\tDON'T\nWalk\tDrive"
CUT_ROWS = "DO\tDON'T\nWalk\tDrive until"
LINES = ["Walk", "DON'T: Drive", "DO: Shower", "DON'T: Swim"]

BREAKS = {
    "a clinic's name": "Lakeside Surgical Center",
    "a page number": "Page 1 of 2",
    "a page number and empty rows": "\nPage 1 of 2\n",
    "all of them": "\nPage 1 of 2\nLakeside Surgical Center\n",
    "the headings again": "\nPage 1 of 2\nLakeside Surgical Center\n\nDO\tDON'T",
}
between_two_rows = pytest.mark.parametrize("page_break", BREAKS.values(), ids=BREAKS)


@between_two_rows
def test_a_table_goes_on_below_a_page_break(page_break: str):
    lines = lines_of(f"{FIRST_ROWS}\n{page_break}\nShower\tSwim")
    assert [line.removeprefix("DO: ") for line in lines] == [
        "Walk",
        "DON'T: Drive",
        "Shower",
        "DON'T: Swim",
    ]


@between_two_rows
def test_a_cell_goes_on_below_a_page_break(page_break: str):
    lines = lines_of(f"{CUT_ROWS}\n{page_break}\n\tyou see us\nShower\tSwim")
    assert lines[1] == "DON'T: Drive until you see us"


def test_a_cell_without_its_end_is_a_problem():
    assert Kind.mixed_sides in kinds(line("DON'T: Drive until"))


def test_what_the_page_adds_is_left_out():
    sheet = f"{FIRST_ROWS}\n\nPage 1 of 2\nLakeside Surgical Center\n\nShower\tSwim"
    assert sort(sheet).left_out[-2:] == ("Page 1 of 2", "Lakeside Surgical Center")


@pytest.mark.parametrize(
    "header, first, second",
    [
        ("Activity\tWhen", "Driving\tAfter 1 week", "Showering\tAfter 2 days"),
        ("Medicine\tHow much", "Ibuprofen\t600 mg every 6 hours", "Tylenol\t500 mg every 6 hours"),
    ],
)
def test_any_table_goes_on_below_the_name_of_the_clinic(header: str, first: str, second: str):
    sheet = f"{header}\n{first}\nLakeside Surgical Center\n{second}"
    assert lines_of(sheet) == [first.replace("\t", ": "), second.replace("\t", ": ")]


@pytest.mark.parametrize(
    "between",
    ["Fitness Center", "Swimming", "Do not smoke.", "Weeks 2 to 4", "WOUND CARE"],
)
def test_what_may_be_a_part_of_the_table_stays(between: str):
    rows = f"{FIRST_ROWS}\n{between}\nShower\tSwim".split("\n")
    assert with_tables_whole(rows).rows == rows


def test_a_name_that_may_end_a_cell_stays():
    rows = [*FIRST_ROWS.split("\n")[:1], "Walk\tDrive until you see", "Oak Clinic", "Shower\tSwim"]
    assert with_tables_whole(rows).rows == rows


def test_a_heading_with_a_time_starts_the_next_table():
    sheet = f"Week 1\n{FIRST_ROWS}\nWeeks 2 to 4\nDO\tDON'T\nShower\tSwim"
    assert lines_of(sheet) == [
        "Week 1: Walk",
        "Week 1: DON'T: Drive",
        "Weeks 2 to 4: Shower",
        "Weeks 2 to 4: DON'T: Swim",
    ]


def test_a_table_of_medicines_ends_the_one_above_it():
    sheet = f"{FIRST_ROWS}\n\nMedicine\tHow much\nTylenol\t500 mg every 6 hours"
    assert lines_of(sheet)[-1] == "Tylenol: 500 mg every 6 hours"


def test_a_table_with_its_columns_the_other_way_round_is_another_one():
    page_break = "\n\nHarbor Joint Institute\nPage 2 of 3\n\n"
    sheet = f"Do\tDo not\nWalk\tDrive{page_break}Do not\tDo\nPlay golf\tEat soup"
    assert lines_of(sheet)[-2:] == ["Do not: Play golf", "Eat soup"]
