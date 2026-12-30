"""Check guides with known mistakes with a real model, and count what is found.

    python -m tests.evals                                  the blind set, checked as in the app
    python -m tests.evals real_guides --model gpt-6.2-sol --answers 1

Without --model and --answers, it uses the app's model and asks it as often as the app does.
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Optional

from core.ai_check.checker import (
    ANSWERS_PER_CHECK,
    DEFAULT_MODEL,
    PROMPT_VERSION,
    ask_about,
    confirmed_check,
    joined,
)
from core.ai_check.shown import shown_guide
from core.llm_client import ModelReply
from tests.evals.cases import SET_NAMES, Case, read_cases
from tests.evals.report import Checked, report_on
from tests.evals.score import score

GUIDES_AT_A_TIME = 6
# Dollars per million tokens sent and received, read in December 2026. They change:
# https://developers.openai.com/api/docs/pricing
PRICES = {
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6.2-sol": (2.00, 10.00),
}


def main() -> None:
    chosen = _read_arguments()
    os.environ["OPENAI_MODEL"] = chosen.model
    check = partial(_check, answers=chosen.answers)
    with ThreadPoolExecutor(GUIDES_AT_A_TIME) as pool:
        checked = list(pool.map(check, read_cases(chosen.set)))
    print(f"{chosen.set}, {chosen.model}, answers: {chosen.answers}, {PROMPT_VERSION}\n")
    print(report_on(checked))


def _read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tests.evals", description=__doc__)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("set", nargs="?", default="blind", choices=SET_NAMES)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--answers", type=int, default=ANSWERS_PER_CHECK)
    return parser.parse_args()


def _check(case: Case, answers: int) -> Checked:
    """Like the app, but it fails if any answer does, and keeps what the answers cost."""
    guide = shown_guide(case.version)
    started = time.monotonic()
    with ThreadPoolExecutor(answers) as pool:
        replies = list(pool.map(ask_about, [guide] * answers))
    seconds = time.monotonic() - started
    check = joined([confirmed_check(reply, guide) for reply in replies])
    return Checked(case, score(case, check), seconds, _dollars(replies))


def _dollars(replies: list[ModelReply]) -> Optional[float]:
    """None for a model whose price isn't in the list."""
    price = PRICES.get(os.environ["OPENAI_MODEL"])
    if price is None:
        return None
    sent, received = price
    millionths = sum(reply.tokens_in * sent + reply.tokens_out * received for reply in replies)
    return millionths / 1_000_000


if __name__ == "__main__":
    main()
