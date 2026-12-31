"""Check guides with known mistakes with a real model, and count what is found.

    python -m tests.evals                                  the blind set, checked as in the app
    python -m tests.evals real_guides --model gpt-6.2-sol --answers 1
    python -m tests.evals real_guides --save               also keeps the result in results/

Without --model and --answers, it uses the app's model and asks it as often as the app does.
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import partial

from core.ai_check.checker import (
    ANSWERS_PER_CHECK,
    DEFAULT_MODEL,
    PROMPT_VERSION,
    ask_about,
    confirmed_check,
    joined,
)
from core.ai_check.shown import shown_guide
from tests.evals import results
from tests.evals.cases import SET_NAMES, Case, read_cases
from tests.evals.prices import dollars_for
from tests.evals.report import Checked, record_of, report_on
from tests.evals.score import score

GUIDES_AT_A_TIME = 6


def main() -> None:
    chosen = _read_arguments()
    os.environ["OPENAI_MODEL"] = chosen.model
    check = partial(_check, answers=chosen.answers)
    with ThreadPoolExecutor(GUIDES_AT_A_TIME) as pool:
        checked = list(pool.map(check, read_cases(chosen.set)))
    print(f"{chosen.set}, {chosen.model}, answers: {chosen.answers}, {PROMPT_VERSION}\n")
    print(report_on(checked))
    if chosen.save:
        print("\nSaved in", results.save(chosen.set, _with_its_setup(checked, chosen)))


def _with_its_setup(checked: list[Checked], chosen: argparse.Namespace) -> dict:
    return {
        "command": f"python -m tests.evals {chosen.set}",
        "date": date.today().isoformat(),
        "model": chosen.model,
        "answers": chosen.answers,
        "prompt": PROMPT_VERSION,
        "guides": [record_of(guide) for guide in checked],
    }


def _read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tests.evals", description=__doc__)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("set", nargs="?", default="blind", choices=SET_NAMES)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--answers", type=int, default=ANSWERS_PER_CHECK)
    parser.add_argument("--save", action="store_true")
    return parser.parse_args()


def _check(case: Case, answers: int) -> Checked:
    """Like the app, but it fails if any answer does, and keeps what the answers cost."""
    guide = shown_guide(case.version)
    started = time.monotonic()
    with ThreadPoolExecutor(answers) as pool:
        replies = list(pool.map(ask_about, [guide] * answers))
    seconds = time.monotonic() - started
    check = joined([confirmed_check(reply, guide) for reply in replies])
    dollars = dollars_for(os.environ["OPENAI_MODEL"], replies)
    return Checked(case, score(case, check), seconds, dollars)


if __name__ == "__main__":
    main()
