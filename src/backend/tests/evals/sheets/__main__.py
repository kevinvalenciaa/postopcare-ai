"""Sort 20 made-up texts three times each with a real model, and compare every line with what a
careful reader would make of them.

    python -m tests.evals.sheets          counts the answers in kept/ again, without a key
    python -m tests.evals.sheets --ask    asks the model for new answers first
    python -m tests.evals.sheets --save   also keeps the result in results/

Each new answer replaces the kept one. All 60 together cost about 4 cents.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from core.sheets.sorter import PROMPT_VERSION
from tests.evals import results
from tests.evals.sheets.answers import Answers, ask_about, keep, kept_for
from tests.evals.sheets.cases import Sheet, read_sheets
from tests.evals.sheets.pasted import draft_of, empty_database
from tests.evals.sheets.report import Pasted, record_of, report_on
from tests.evals.sheets.score import score

PASTES = 3
_REQUESTS_AT_A_TIME = 6


def main() -> None:
    chosen = _read_arguments()
    sheets = read_sheets()
    if chosen.ask:
        _ask_again(sheets)
    pasted = _paste(sheets)
    print(report_on(pasted))
    if chosen.save:
        print("\nSaved in", results.save("sheets", _with_its_setup(pasted)))


def _read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tests.evals.sheets", description=__doc__)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("--ask", action="store_true")
    parser.add_argument("--save", action="store_true")
    return parser.parse_args()


def _ask_again(sheets: list[Sheet]) -> None:
    with ThreadPoolExecutor(_REQUESTS_AT_A_TIME) as pool:
        asked = {
            sheet: [pool.submit(ask_about, sheet) for _ in range(PASTES)] for sheet in sheets
        }
        for sheet, pastes in asked.items():
            keep(sheet, date.today(), [paste.result() for paste in pastes])


def _paste(sheets: list[Sheet]) -> list[Pasted]:
    with empty_database() as session:
        pasted = []
        for sheet in sheets:
            answers = kept_for(sheet)
            drafts = [draft_of(session, sheet, paste.sorted.reply) for paste in answers.pastes]
            scores = [score(sheet, draft) for draft in drafts]
            pasted.append(Pasted(sheet, answers, drafts, scores))
        return pasted


def _with_its_setup(pasted: list[Pasted]) -> dict:
    [model] = {paste.sorted.reply.model for each in pasted for paste in each.answers.pastes}
    [day] = {each.answers.day for each in pasted}
    return {
        "command": "python -m tests.evals.sheets --ask",
        "date": day.isoformat(),
        "model": model,
        "prompt": PROMPT_VERSION,
        "pastes": PASTES,
        "sheets": [record_of(each) for each in pasted],
    }


if __name__ == "__main__":
    main()
