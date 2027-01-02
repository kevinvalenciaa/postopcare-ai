"""Tables with a time in front of each row, below "DO" and "DON'T"."""

from __future__ import annotations

import pytest

from tests.test_sheet_tables import lines_of

HEADINGS = "\tDO\tDON'T"


@pytest.mark.parametrize(
    "first, second",
    [("Week 1", "Week 2"), ("Days 1-3", "Days 4-10"), ("First 2 days", "After 2 days")],
)
def test_every_cell_has_the_time_of_its_row(first: str, second: str):
    sheet = f"{HEADINGS}\n{first}\tWalk\tDrive\n{second}\tShower\tSwim"
    assert lines_of(sheet) == [
        f"{first}: Walk",
        f"{first}: DON'T: Drive",
        f"{second}: Shower",
        f"{second}: DON'T: Swim",
    ]


def test_an_empty_cell_adds_no_line():
    sheet = f"{HEADINGS}\nWeek 1\tWalk\t\nWeek 2\t\tSwim"
    assert lines_of(sheet) == ["Week 1: Walk", "Week 2: DON'T: Swim"]


def test_a_cell_can_go_on_below_a_page_break():
    sheet = f"{HEADINGS}\nWeek 1\tWalk\tDrive until\n\nPage 1 of 2\n\n\t\tyou see us"
    assert lines_of(sheet) == ["Week 1: Walk", "Week 1: DON'T: Drive until you see us"]


def test_the_last_time_does_not_reach_below_the_table():
    sheet = f"{HEADINGS}\nWeek 1\tWalk\tDrive\nWeek 2\tShower\tSwim\nKeep the wound dry."
    assert lines_of(sheet)[-1] == "Keep the wound dry."


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param("2 weeks\tWalk\tDrive", id="from then on, or until then"),
        pytest.param("Bathing\tShower\tTub", id="no time"),
        pytest.param("Week 1\tWalk\tDrive\n\tRest\tSwim", id="one row without a time"),
        pytest.param("Week 1\tWalk\tDrive until\nWeek 2\tRest\tSwim", id="a cell without its end"),
        pytest.param("Week 1\tWalk\tDrive until you see", id="a name that is missing"),
        pytest.param("Week 1\tWalk\tDrive\nSwimming", id="a row that lost its tabs"),
        pytest.param("Week 1\tWalk\tDrive\n\nSwimming\nWeek 2\tRest\tFly", id="a torn table"),
    ],
)
def test_a_table_in_doubt_stays_whole(rows: str):
    assert not any(line.startswith("Week 1: ") for line in lines_of(f"{HEADINGS}\n{rows}"))
