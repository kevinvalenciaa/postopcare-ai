"""One patient's copy of an approved guide: what staff said about the patient, and a code for it.

The code goes into the patient link. It is a hash, so it doesn't name what someone has or takes,
and nothing about a patient has to be saved. It counts only for the version and the list of options
that it was made for. Any other code stands for no choice at all, so a damaged or old link shows
every line.
"""

from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass
from enum import StrEnum, auto
from itertools import product
from typing import Iterable, Iterator, Optional

from db.models import Option, Statement

_CODE_BYTES = 5  # eight letters, enough that no two copies of a version share a code


class Reader(StrEnum):
    patient = auto()
    helper = auto()  # someone who helps the patient


class Applies(StrEnum):
    yes = auto()
    no = auto()
    unknown = auto()  # nobody answered, which is not a "no"


@dataclass(frozen=True)
class Choices:
    """What staff said about one patient. An option in neither set is one nobody answered."""

    applying: frozenset[Option] = frozenset()
    not_applying: frozenset[Option] = frozenset()
    reader: Reader = Reader.patient

    def applies(self, option: Option) -> Applies:
        if option in self.applying:
            return Applies.yes
        return Applies.no if option in self.not_applying else Applies.unknown


NO_CHOICES = Choices()


def lines_in_copy(lines: Iterable[Statement], choices: Choices) -> list[Statement]:
    """Leaves a line out only if staff said that it doesn't apply."""
    return [
        line
        for line in lines
        if line.option is None or choices.applies(line.option) is not Applies.no
    ]


def code_for(patient_slug: str, choices: Choices) -> Optional[str]:
    """The code for a copy of one version. None for a copy that is the guide as it is."""
    if choices == NO_CHOICES:
        return None
    answers = [f"{option}={choices.applies(option)}" for option in Option]
    named = " ".join([patient_slug, *answers, f"reader={choices.reader}"])
    digest = hashlib.sha256(named.encode()).digest()
    return base64.b32encode(digest[:_CODE_BYTES]).decode().lower()


def choices_behind(patient_slug: str, code: str) -> Optional[Choices]:
    """None if the code is for no copy of this version."""
    return next((each for each in every_choice() if code_for(patient_slug, each) == code), None)


def every_choice() -> Iterator[Choices]:
    for *answers, reader in product(*[Applies] * len(Option), Reader):
        by_option = list(zip(Option, answers))
        yield Choices(
            applying=frozenset(option for option, answer in by_option if answer is Applies.yes),
            not_applying=frozenset(option for option, answer in by_option if answer is Applies.no),
            reader=reader,
        )
