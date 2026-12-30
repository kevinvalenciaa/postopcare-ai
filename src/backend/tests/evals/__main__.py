"""Check guides with known mistakes with a real model, and count what is found.

    python -m tests.evals                                    the blind set, with the app's model
    python -m tests.evals real_drafts --model gpt-6.1-terra  another set, with another model
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from core.ai_check.checker import DEFAULT_MODEL, PROMPT_VERSION, ask_about, confirmed_check
from core.ai_check.shown import shown_guide
from core.llm_client import ModelReply
from tests.evals.cases import SET_NAMES, Case, read_cases
from tests.evals.report import Checked, report_on
from tests.evals.score import score

REQUESTS_AT_A_TIME = 6
# Dollars per million tokens sent and received, in December 2026. They change.
PRICES = {
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6.2-sol": (2.00, 10.00),
}


def main() -> None:
    chosen = _read_arguments()
    os.environ["OPENAI_MODEL"] = chosen.model
    with ThreadPoolExecutor(REQUESTS_AT_A_TIME) as pool:
        checked = list(pool.map(_check, read_cases(chosen.set)))
    print(f"{chosen.set}, {chosen.model}, {PROMPT_VERSION}\n")
    print(report_on(checked))


def _read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tests.evals", description=__doc__)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("set", nargs="?", default="blind", choices=SET_NAMES)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    return parser.parse_args()


def _check(case: Case) -> Checked:
    guide = shown_guide(case.version)
    started = time.monotonic()
    reply = ask_about(guide)
    seconds = time.monotonic() - started
    return Checked(case, score(case, confirmed_check(reply, guide)), seconds, _dollars(reply))


def _dollars(reply: ModelReply) -> Optional[float]:
    """None for a model whose price isn't in the list."""
    price = PRICES.get(os.environ["OPENAI_MODEL"])
    if price is None:
        return None
    sent, received = price
    return (reply.tokens_in * sent + reply.tokens_out * received) / 1_000_000


if __name__ == "__main__":
    main()
