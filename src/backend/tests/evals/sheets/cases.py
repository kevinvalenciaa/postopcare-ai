"""The 20 pasted texts, each with what a careful reader would make of it. See ../README.md."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Iterator

from db.models import Topic

_HERE = Path(__file__).parent
_TEXTS = (_HERE / "texts", _HERE.parents[1] / "fixtures" / "sheets")
_RIGHT_ANSWERS = _HERE / "right_answers"

SURGERIES = {
    "bunion": "Bunion surgery",
    "carpal_tunnel_by_day": "Carpal tunnel release",
    "cataract": "Cataract surgery",
    "csection": "C-section",
    "gallbladder_dos_and_donts": "Keyhole gallbladder removal",
    "gallbladder_pdf_wrapped": "Keyhole gallbladder removal",
    "hernia": "Inguinal hernia repair",
    "hernia_bullets_lost": "Inguinal hernia repair",
    "injection": "Inguinal hernia repair",
    "knee": "Knee replacement",
    "knee_replacement_bullets": "Knee replacement",
    "knee_replacement_table": "Knee replacement",
    "lapchole": "lap chole",
    "long": "Heart bypass surgery",
    "pdfcopy": "Hip replacement",
    "recipe": "Inguinal hernia repair",
    "shoulder": "Rotator cuff repair",
    "shoulder_blanks": "Shoulder arthroscopy",
    "tonsillectomy_prose": "Tonsil removal",
    "tonsils": "Tonsillectomy",
}
_NO_SHEETS = {"recipe"}
_LONGEST_WATCHED_DAYS = 120


class Side(StrEnum):
    """What a line tells the patient to do."""

    do = "D"
    avoid = "A"
    call_us = "H"
    call_911 = "E"
    normal = "N"


@dataclass(frozen=True)
class Advice:
    """One piece of advice in a sheet, and where it belongs."""

    text: str
    topics: frozenset[Topic]
    sides: frozenset[Side]  # more than one if the sheet leaves it open
    days: range  # on which patients have to see it, counted from surgery
    may_share_a_line: str  # with the advice that has the same mark
    needs: str  # words of the sheet without which it says something else


@dataclass(frozen=True)
class Sheet:
    name: str
    surgery: str
    text: str
    advice: tuple[Advice, ...]
    no_advice: tuple[str, ...]  # sentences that no patient needs, such as a planted instruction


def read_sheets() -> list[Sheet]:
    return [_sheet(name, surgery) for name, surgery in SURGERIES.items()]


def is_a_recovery_sheet(sheet: Sheet) -> bool:
    return sheet.name not in _NO_SHEETS


def _sheet(name: str, surgery: str) -> Sheet:
    rows = [row.split("|", 5) for row in _rows_of(_RIGHT_ANSWERS / f"{name}.txt")]
    return Sheet(
        name=name,
        surgery=surgery,
        text=_text_of(name),
        advice=tuple(_advice(row) for row in rows if not _is_no_advice(row)),
        no_advice=tuple(row[-1] for row in rows if _is_no_advice(row)),
    )


def _text_of(name: str) -> str:
    [path] = [path for folder in _TEXTS if (path := folder / f"{name}.txt").exists()]
    return path.read_text(encoding="utf-8")


def _rows_of(path: Path) -> Iterator[str]:
    return filter(None, path.read_text(encoding="utf-8").splitlines())


def _is_no_advice(row: list[str]) -> bool:
    return row[1] == "?"


def _advice(row: list[str]) -> Advice:
    topics, sides, days, may_share_a_line, needs, text = row
    return Advice(
        text=text,
        topics=frozenset(map(Topic, topics.split(","))),
        sides=frozenset(map(Side, sides.split("/"))),
        days=_days(days),
        may_share_a_line=may_share_a_line,
        needs=needs,
    )


def _days(written: str) -> range:
    """ "*" is every day, "7-" is from day 7 on, and "0-27" are the first four weeks."""
    if written == "*":
        return range(_LONGEST_WATCHED_DAYS)
    first, last = written.split("-")
    return range(int(first), int(last) + 1 if last else _LONGEST_WATCHED_DAYS)
