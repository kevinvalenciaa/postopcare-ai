"""Sort a text file with your own OpenAI key and print the lines. It stores nothing.

python -m core.sheets my_sheet.txt
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from openai import OpenAIError

from core.llm_client import UnusableReplyError, has_api_key
from core.patient_details import find_patient_details
from core.sheets.sorter import SortResult, sort_sheet


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m core.sheets", description=__doc__)
    parser.add_argument("file", type=Path, help="a recovery sheet as plain text")
    parser.add_argument(
        "--not-about-a-patient",
        action="store_true",
        help="send the sheet even though it holds dates or other details, which you have checked",
    )
    options = parser.parse_args()
    if not has_api_key():
        sys.exit("Set OPENAI_API_KEY in src/backend/.env first.")

    text = options.file.read_text(encoding="utf-8")
    details = find_patient_details(text)
    if details and not options.not_about_a_patient:
        listed = "\n".join(f"  {each.before}[{each.text}]{each.after}" for each in details)
        sys.exit(
            f"These may be about a patient:\n{listed}\n"
            "Nothing was sent. Remove them, or add --not-about-a-patient if none of them is."
        )
    started = time.monotonic()
    try:
        result = sort_sheet(text)
    except (UnusableReplyError, OpenAIError) as error:
        sys.exit(f"{type(error).__name__}: {error}")
    _print(result, seconds=time.monotonic() - started)


def _print(result: SortResult, seconds: float) -> None:
    for line in result.sheet.lines:
        first, last = line.days
        days = (
            ""
            if (first, last) == (None, None)
            else f", days {first} to {'the end' if last is None else last}"
        )
        readers = f", only for: {line.option}" if line.option else ""
        print(f"[{line.topic}, {line.action_level}{days}{readers}]\n{line.text}\n")
    print("Left out:")
    for text in result.sheet.left_out:
        print(f"  {text}")
    print(f"\n{result.model_version}, {result.prompt_version}, {seconds:.0f} seconds")


if __name__ == "__main__":
    main()
