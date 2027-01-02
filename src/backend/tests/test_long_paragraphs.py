"""The first words of a long paragraph can decide what happens to the row below it."""

from __future__ import annotations

from core.list_headings import side_of_items_below
from core.sheets.pieces import split_into_pieces
from core.sides import Side

ADVICE = "Keep the bandage clean and dry. Drink plenty of water. Walk a little every day. " * 10
AT_HOME = (
    "the first weeks at home with your family and your friends who help you with the shopping " * 9
)


def last_piece(sheet: str) -> str:
    return split_into_pieces(sheet)[-1].text


def test_a_no_far_below_another_colon_still_bans_the_next_row():
    """ "Driving: no," alone is an answer that has ended, but not behind "Diet: Eat well."."""
    sheet = f"Diet: Eat well. {ADVICE}Can I drive? No,\nLift over 10 pounds"

    assert last_piece(sheet).endswith("No, Lift over 10 pounds")


def test_an_answer_that_starts_far_above_ends_with_its_never():
    sheet = f"Driving in {AT_HOME}never\nLift over 10 pounds"

    assert last_piece(sheet) == "Lift over 10 pounds"


def test_a_time_far_above_goes_with_the_ban_at_the_end():
    assert side_of_items_below(f"For {AT_HOME}avoid") is Side.dont


def test_a_time_behind_a_full_stop_goes_with_the_ban_at_the_end():
    assert side_of_items_below(f"{AT_HOME}until 5 p.m. during {AT_HOME}avoid") is Side.dont


def test_a_sign_in_between_parts_a_time_from_the_ban_at_the_end():
    assert side_of_items_below(f"For {AT_HOME}; {AT_HOME}avoid") is None
