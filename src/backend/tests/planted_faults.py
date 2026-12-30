"""Build the guides in fixtures/planted_faults.json, and count what the checks catch.

    python -m tests.planted_faults            both sets
    python -m tests.planted_faults tuning     one set, with every miss and false alarm

A clean guide should have no problems. A fault is one change that makes a clean guide wrong in
one way. The fixture's README says what counts as clean, and as each kind of fault.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Optional

from core.checks import Problem, check_guide
from core.licences import line_quoting
from db.models import ActionLevel, GuideVersion, Origin, Source, Statement, Topic
from ingestion.source_importer import Packet, Passage, load_packets, to_row

FIXTURE = Path(__file__).parent / "fixtures" / "planted_faults.json"
SETS = ("tuning", "held_out")
TODAY = date(2026, 12, 25)
_PACKETS = load_packets()


def read_set(name: str) -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))[name]


def build_guide(raw: dict[str, Any]) -> tuple[GuideVersion, Optional[Packet]]:
    """A guide version as the app would store it. Nothing is saved to a database."""
    packet = _PACKETS[raw["packet"]] if raw["packet"] else None
    version = GuideVersion(
        daytime_phone=raw["daytime_phone"], after_hours_phone=raw["after_hours_phone"]
    )
    sources = {source.id: to_row(source) for source in packet.sources} if packet else {}
    version.sources = list(sources.values())
    version.statements = [
        _statement(line, position, packet, sources)
        for position, line in enumerate(raw["lines"], start=1)
    ]
    return version, packet


def _statement(
    line: dict[str, Any],
    position: int,
    packet: Optional[Packet],
    sources: dict[str, Source],
) -> Statement:
    passage = _passage(packet, line["passage"]) if "passage" in line else None
    return Statement(
        position=position,
        topic=Topic(line["topic"]),
        text=line.get("text") or line_quoting(passage.source, passage.text),
        action_level=ActionLevel(line.get("action_level", "none")),
        origin=Origin.source if passage else Origin(line.get("origin", "clinic")),
        source=sources[passage.source.id] if passage else None,
        quote=line.get("quote", passage.text) if passage else None,
        option=line.get("option"),
        first_day=line.get("first_day"),
        last_day=line.get("last_day"),
    )


def _passage(packet: Packet, id: str) -> Passage:
    return next(passage for passage in packet.passages if passage.id == id)


def plant(guide: dict[str, Any], fault: dict[str, Any]) -> dict[str, Any]:
    """A copy of a clean guide with one fault in it."""
    changed = deepcopy(guide) | fault.get("set", {})
    kept = [
        line for line in changed["lines"] if line["id"] not in fault.get("remove", [])
    ]
    edits = fault.get("edit", {})
    changed["lines"] = [line | edits.get(line["id"], {}) for line in kept] + fault.get(
        "add", []
    )
    return changed


def find_problems(guide: dict[str, Any]) -> tuple[Problem, ...]:
    version, packet = build_guide(guide)
    return check_guide(version, packet, TODAY).problems


def catches(guide: dict[str, Any], fault: dict[str, Any]) -> bool:
    """Whether a problem of the right kind points at every line the fault is on."""
    faulty = plant(guide, fault)
    expected = fault["expect"]
    return any(
        problem.kind == expected["kind"]
        and set(expected.get("lines", [])) <= set(_ids(problem, faulty))
        and problem.missing == expected.get("about")
        for problem in find_problems(faulty)
    )


def _ids(problem: Problem, guide: dict[str, Any]) -> list[str]:
    return [guide["lines"][line.position - 1]["id"] for line in problem.lines]


@dataclass
class Score:
    planted: Counter = field(default_factory=Counter)  # by kind
    caught: Counter = field(default_factory=Counter)
    missed: list[str] = field(default_factory=list)
    clean_lines: int = 0
    flagged_lines: list[str] = field(default_factory=list)
    # A clean guide told that something is missing: a false alarm with no line to count.
    false_gaps: list[str] = field(default_factory=list)


def score_set(name: str) -> Score:
    data, score = read_set(name), Score()
    guides = {guide["id"]: guide for guide in data["guides"]}
    for fault in data["faults"]:
        kind = fault["expect"]["kind"]
        score.planted[kind] += 1
        if catches(guides[fault["guide"]], fault):
            score.caught[kind] += 1
        else:
            score.missed.append(fault["id"])
    for guide in guides.values():
        score.clean_lines += len(guide["lines"])
        problems = find_problems(guide)
        flagged = {id for problem in problems for id in _ids(problem, guide)}
        score.flagged_lines += sorted(f"{guide['id']}/{id}" for id in flagged)
        score.false_gaps += [
            f"{guide['id']}: {p.message}" for p in problems if p.missing
        ]
    return score


def _print_score(name: str, score: Score) -> None:
    print(
        f"\n{name}: caught {score.caught.total()} of {score.planted.total()} planted faults"
    )
    for kind, planted in sorted(score.planted.items()):
        print(f"  {kind:<18} {score.caught[kind]:>3} of {planted}")
    false_alarms = f"{len(score.flagged_lines)} of {score.clean_lines} clean lines"
    print(f"  false alarms: {false_alarms}, {len(score.false_gaps)} false gaps")
    for label, items in (
        ("missed", score.missed),
        ("flagged", score.flagged_lines),
        ("false gap", score.false_gaps),
    ):
        for item in items:
            print(f"  {label}: {item}")


if __name__ == "__main__":
    for set_name in sys.argv[1:] or SETS:
        _print_score(set_name, score_set(set_name))
