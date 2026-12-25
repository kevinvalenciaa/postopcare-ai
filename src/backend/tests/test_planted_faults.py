"""The targets the checks have to meet on the guides in fixtures/planted_faults.json."""

import re
from copy import deepcopy
from functools import lru_cache
from typing import Any

import pytest

from core.checks import Kind
from tests.planted_faults import SETS, Score, find_problems, plant, read_set, score_set

LOWEST_SHARE_CAUGHT = 0.95
HIGHEST_SHARE_OF_CLEAN_LINES_FLAGGED = 0.10


@lru_cache
def score(name: str) -> Score:
    return score_set(name)


@pytest.mark.parametrize("name", SETS)
@pytest.mark.parametrize("kind", ["changed_number", "dropped_dont"])
def test_every_change_of_meaning_is_caught(name: str, kind: str):
    assert score(name).caught[kind] == score(name).planted[kind]


@pytest.mark.parametrize("name", SETS)
def test_nearly_every_fault_is_caught(name: str):
    share = score(name).caught.total() / score(name).planted.total()
    assert share >= LOWEST_SHARE_CAUGHT, score(name).missed


@pytest.mark.parametrize("name", SETS)
def test_few_clean_lines_are_flagged(name: str):
    share = len(score(name).flagged_lines) / score(name).clean_lines
    assert share <= HIGHEST_SHARE_OF_CLEAN_LINES_FLAGGED, score(name).flagged_lines


# "Don't drive", "Call us if you have pain" and "Watch for a fever", up to the first item.
_INTRODUCTION = re.compile(
    r"^(?:(?:do not|don.t|avoid|no|never)|(?:call|get|go)\b[^.:\n]*\bif you have"
    r"|(?:call|watch)\b[^.:\n]*\bfor)(?= \w)",
    re.IGNORECASE | re.MULTILINE,
)


def with_colons(guide: dict[str, Any]) -> dict[str, Any]:
    """The guide as a clinic writes it in lists: "Don't: drive"."""
    changed = deepcopy(guide)
    for line in changed["lines"]:
        if "text" in line:
            line["text"] = _INTRODUCTION.sub(r"\g<0>:", line["text"])
    return changed


def problem_keys(guide: dict[str, Any]) -> set[str]:
    """Without the texts that must match their source word for word: a colon does change those."""
    return {p.key for p in find_problems(guide) if p.kind is not Kind.source_rights}


@pytest.mark.parametrize("name", SETS)
def test_colon_after_an_introduction_changes_no_problem(name: str):
    data = read_set(name)
    guides = {guide["id"]: guide for guide in data["guides"]}
    faulty = [plant(guides[fault["guide"]], fault) for fault in data["faults"]]
    changed = [
        guide["id"]
        for guide in [*guides.values(), *faulty]
        if problem_keys(with_colons(guide)) != problem_keys(guide)
    ]
    assert not changed
