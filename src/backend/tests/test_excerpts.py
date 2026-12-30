"""The part of a long passage that a reviewer sees first."""

from core.checks.excerpts import SHORT_ENOUGH, excerpt

LONG_ROW = "Rest when you feel tired. " * 12


def about_driving(row: str) -> bool:
    return "drive" in row


def test_short_passage_comes_whole():
    passage = "Rest.\nDon’t drive for 2 weeks."
    assert len(passage) <= SHORT_ENOUGH
    assert excerpt(passage, about_driving) == (passage,)


def test_long_passage_gives_the_rows_on_the_subject():
    passage = f"{LONG_ROW}\nDon’t drive for 2 weeks.\n{LONG_ROW}"
    assert excerpt(passage, about_driving) == ("Don’t drive for 2 weeks.",)


def test_row_keeps_the_words_that_introduce_it():
    passage = f"{LONG_ROW}\nDo not:\nlift\ndrive\n{LONG_ROW}"
    assert excerpt(passage, about_driving) == ("Do not:", "drive")


def test_neighbouring_rows_stay_together():
    passage = f"{LONG_ROW}\nDo not:\ndrive a car\ndrive a truck\n{LONG_ROW}"
    assert excerpt(passage, about_driving) == ("Do not:\ndrive a car\ndrive a truck",)


def test_long_passage_without_the_subject_comes_whole():
    assert excerpt(LONG_ROW, about_driving) == (LONG_ROW,)
