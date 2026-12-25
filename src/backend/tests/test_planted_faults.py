"""The targets the checks have to meet on the guides in fixtures/planted_faults.json."""

from functools import lru_cache

import pytest

from tests.planted_faults import SETS, Score, score_set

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
