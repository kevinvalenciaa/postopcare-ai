"""Measure the search for a surgery on names that clinicians type.

fixtures/README.md describes the names. From src/backend:
    python -m tests.typed_names
"""

import json
from collections import Counter
from enum import StrEnum, auto
from pathlib import Path

from core.surgeries import Answer, AskWhich, Match, NotAnOperation, find_surgery

NAMES_FILE = Path(__file__).parent / "fixtures" / "typed_surgery_names.json"
SETS: dict[str, list[dict]] = json.loads(NAMES_FILE.read_text(encoding="utf-8"))


class Outcome(StrEnum):
    right = auto()
    asked_which = auto()  # and the surgery that was meant is one of the choices
    nothing_found = auto()
    wrong = auto()


def meaning(answer: Answer | None) -> str | list[str] | None:
    """An answer as the fixtures write it."""
    match answer:
        case Match(surgery):
            return surgery.id
        case AskWhich(choices):
            return [surgery.id for surgery in choices]
        case NotAnOperation():
            return "not_an_operation"
        case _:
            return None


def outcome_of(typed: str, means: str | list[str] | None) -> Outcome:
    found = meaning(find_surgery(typed))
    if found == means:
        return Outcome.asked_which if isinstance(means, list) else Outcome.right
    if found is None:
        return Outcome.nothing_found
    meant = means if isinstance(means, list) else [means]
    has_what_was_meant = isinstance(found, list) and set(meant) <= set(found)
    return Outcome.asked_which if has_what_was_meant else Outcome.wrong


def best_outcome(means: str | list[str] | None) -> Outcome:
    return Outcome.asked_which if isinstance(means, list) else Outcome.right


if __name__ == "__main__":
    for name, typed_names in SETS.items():
        outcomes = [
            (each, outcome_of(each["typed"], each["means"])) for each in typed_names
        ]
        counts = Counter(outcome for _, outcome in outcomes)
        print(f"{name}: " + ", ".join(f"{counts[each]} {each}" for each in Outcome))
        for each, outcome in outcomes:
            if outcome is not best_outcome(each["means"]):
                print(f"  {outcome}: {each['typed']}")
