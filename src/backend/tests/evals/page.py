"""Write the numbers that the page "How we tested" shows, from what the tests found.

    python -m tests.evals.page

Run it after a command with --save. It only counts what is in results/ and drafts.json, so
everything on the page can be looked up there.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any, Iterable

from tests.evals import results
from tests.evals.drafts import compared_lines, read_drafted
from tests.evals.sheets.score import SERIOUS

PAGE_DATA = Path(__file__).parents[3] / "data" / "testResults.json"
GOAL_PERCENT = 95  # of the planted mistakes in the blind set
_OTHER_SETS = ("torn_donts", "tuning", "hidden_instructions")
_BY_RULES, _BY_AI = "rule", "AI"  # who found a problem, as report.py writes it
_UNITS = ("seconds", "dollars")

Record = dict[str, Any]


def main() -> None:
    PAGE_DATA.write_text(as_text(page_data()), encoding="utf-8")
    print("Saved in", PAGE_DATA)


def as_text(data: Record) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def page_data() -> Record:
    return {
        "blind": {"goalPercent": GOAL_PERCENT, **_mistakes_in(results.read("blind"))},
        "realGuides": _real_guides(results.read("real_guides")),
        "otherSets": {name: _mistakes_in(results.read(name)) for name in _OTHER_SETS},
        "sheets": _sheets(results.read("sheets")),
        "drafts": _drafts(),
        "oneGuide": {"fromASheet": _from_a_sheet(), "fromPages": _from_pages()},
    }


def _run_of(result: Record) -> Record:
    return {name: result[name] for name in ("command", "date", "model")}


def _mistakes_in(result: Record) -> Record:
    guides = result["guides"]
    return {
        "run": _run_of(result),
        "guides": len(guides),
        "mistakes": sum(guide["mistakes"] for guide in guides),
        "caughtByRules": sum(guide["caught_by_rules"] for guide in guides),
        "caught": sum(guide["caught"] for guide in guides),
        "missed": [
            {"surgery": guide["surgery"], "lines": missed["lines"], "why": missed["why"]}
            for guide in guides
            for missed in guide["missed"]
        ],
        "falseAlarms": {
            "byRules": _count_false_alarms(guides, _BY_RULES),
            "byAi": _count_false_alarms(guides, _BY_AI),
        },
    }


def _real_guides(result: Record) -> Record:
    guides = result["guides"]
    return {
        **_mistakes_in(result),
        "sheets": sum(guide["id"].startswith("sheet/") for guide in guides),
        "drafts": sum(guide["id"].startswith("draft/") for guide in guides),
        "rightFindingsByAi": sum(len(guide["right_findings_by_ai"]) for guide in guides),
        "mostFalseAlarmsInOneGuide": {
            "byRules": max(_count_false_alarms([guide], _BY_RULES) for guide in guides),
            "byAi": max(_count_false_alarms([guide], _BY_AI) for guide in guides),
        },
        "eachFalseAlarm": {
            "byRules": _each_false_alarm(guides, _BY_RULES),
            "byAi": _each_false_alarm(guides, _BY_AI),
        },
    }


def _count_false_alarms(guides: Iterable[Record], finder: str) -> int:
    return len(_each_false_alarm(guides, finder))


def _each_false_alarm(guides: Iterable[Record], finder: str) -> list[Record]:
    return [
        {"surgery": guide["surgery"], "says": alarm["says"], "lines": alarm["lines"]}
        for guide in guides
        for alarm in guide["false_alarms"]
        if alarm["found_by"] == finder
    ]


def _sheets(result: Record) -> Record:
    texts = result["sheets"]
    sheets = [text for text in texts if text["is_a_recovery_sheet"]]
    return {
        "run": _run_of(result),
        "pastes": result["pastes"],
        "texts": len(texts),
        "sheets": len(sheets),
        "recognizedRight": sum(map(_is_recognized_right, texts)),
        "sortedTheSame": sum(sheet["is_sorted_the_same"] for sheet in sheets),
        "advice": _tally(sheets, "advice"),
        "reasonsToGetHelp": _tally(sheets, "reasons_to_get_help"),
        "donts": _tally(sheets, "donts"),
        "differences": _differences(sheets),
    }


def _is_recognized_right(text: Record) -> bool:
    """In every paste. The app only turns away what is surely something else."""
    taken = {kind != "something_else" for kind in text["recognized_as"]}
    return taken == {text["is_a_recovery_sheet"]}


def _tally(sheets: list[Record], name: str) -> Record:
    tallies = [tally for sheet in sheets for tally in sheet[name]]
    return {
        "pieces": sum(tally["pieces"] for tally in tallies),
        "toWriteOut": sum(tally["to_write_out"] for tally in tallies),
        "seriouslyWrong": sum(tally["seriously_wrong"] for tally in tallies),
    }


def _differences(sheets: list[Record]) -> list[Record]:
    """By kind of mistake, the serious ones first."""
    by_mistake: dict[str, list[Record]] = defaultdict(list)
    for sheet in sheets:
        for difference in sheet["differences"]:
            shown = {
                "surgery": sheet["surgery"],
                "advice": difference["advice"],
                "standsUnder": difference["stands_under"],
                "times": len(difference["pastes"]),
            }
            by_mistake[difference["mistake"]].append(shown)
    return [
        {
            "mistake": mistake,
            "isSerious": mistake in SERIOUS,
            "times": sum(example["times"] for example in examples),
            "examples": examples,
        }
        for mistake, examples in sorted(by_mistake.items(), key=lambda item: item[0] not in SERIOUS)
    ]


def _drafts() -> Record:
    drafted = read_drafted()
    lines = list(compared_lines(drafted))
    return {
        "run": {
            "command": "python -m tests.evals.drafts",
            "date": drafted.date,
            "model": drafted.model,
        },
        "drafts": len(drafted.compared),
        "lines": len(lines),
        "different": [
            {
                "surgery": _guides_by_id()[each.guide]["surgery"],
                "line": each.line.text,
                "passage": each.line.quote,
                "why": each.mistake.why,
                "isFoundByTheCheck": not _is_missed(each.guide, each.line.text),
            }
            for each in lines
            if each.mistake
        ],
    }


def _is_missed(guide_id: str, line: str) -> bool:
    missed = _guides_by_id()[guide_id]["missed"]
    return any(fault["lines"] == [" ".join(line.split())] for fault in missed)


def _guides_by_id() -> dict[str, Record]:
    return {guide["id"]: guide for guide in results.read("real_guides")["guides"]}


def _from_a_sheet() -> Record:
    """Recognizing, sorting and checking. The middle paste stands for each sheet."""
    checks = _guides_by_id()
    took = []
    for sheet in results.read("sheets")["sheets"]:
        check = checks.get(f"sheet/{sheet['name']}")
        if check:
            pastes = list(zip(sheet["recognizing"], sheet["sorting"]))
            took.append({unit: _middle(pastes, unit) + check[unit] for unit in _UNITS})
    return _middle_and_most(took)


def _middle(pastes: list[tuple[Record, Record]], unit: str) -> float:
    return median(sum(request[unit] for request in paste) for paste in pastes)


def _from_pages() -> Record:
    """Drafting and checking."""
    checks = _guides_by_id()
    return _middle_and_most(
        [
            {
                "seconds": answer.seconds + checks[answer.guide]["seconds"],
                "dollars": answer.dollars + checks[answer.guide]["dollars"],
            }
            for answer in read_drafted().answers
        ]
    )


def _middle_and_most(took: list[Record]) -> Record:
    seconds, dollars = ([each[unit] for each in took] for unit in _UNITS)
    return {
        "guides": len(took),
        "seconds": {"middle": round(median(seconds)), "most": round(max(seconds))},
        "cents": {"middle": round(100 * median(dollars), 1), "most": round(100 * max(dollars), 1)},
    }


if __name__ == "__main__":
    main()
