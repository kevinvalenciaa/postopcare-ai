"""Read the list of surgeries in surgeries.json.

surgeries       operations. Give a name here only if it can't mean another operation.
unclear_names   what clinics also type, and the listed operations it could mean. The search asks.
not_operations  what is treated without an operation.
same_words      words that mean the same in every name, so a name is listed once, not per spelling.
not_misspellings  real words that look like a misspelt one in the list, such as "colpectomy".

Leave out the side ("right"), capitals, word order, plurals and a final "surgery": names.py and
search.py see to those. When unsure whether two names are the same operation, use unclear_names.
Plain names are what US hospitals and MedlinePlus call the surgery when they talk to patients.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Optional, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

SURGERIES_FILE = Path(__file__).with_name("surgeries.json")

Name = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]
Names = tuple[Name, ...]
SurgeryId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=80)]


class _Entry(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Surgery(_Entry):
    id: SurgeryId  # guides are linked to it, so never change or reuse one
    name: Name
    medical_names: Annotated[Names, Field(min_length=1)]  # the first one goes to PubMed
    other_names: Names = ()
    short_forms: Names = ()
    specialty: Name
    # Where it is done. "Knee" adds nothing to "TKR right knee", and asks which one if it is alone.
    body_parts: Annotated[Names, Field(min_length=1)]

    @property
    def all_names(self) -> Names:
        return (self.name, *self.medical_names, *self.other_names, *self.short_forms)


class UnclearNames(_Entry):
    names: Annotated[Names, Field(min_length=1)]
    could_be: Annotated[tuple[SurgeryId, ...], Field(min_length=1)]


class NotAnOperation(_Entry):
    name: Name
    other_names: Names = ()

    @property
    def all_names(self) -> Names:
        return (self.name, *self.other_names)


class Catalog(_Entry):
    surgeries: tuple[Surgery, ...]
    unclear_names: tuple[UnclearNames, ...]
    not_operations: tuple[NotAnOperation, ...]
    same_words: dict[Name, Name]
    not_misspellings: Names

    @model_validator(mode="after")
    def _ids_are_unique_and_known(self) -> Self:
        ids = [surgery.id for surgery in self.surgeries]
        if len(set(ids)) < len(ids):
            raise ValueError("an id is used twice")
        unknown = {id for each in self.unclear_names for id in each.could_be} - set(ids)
        if unknown:
            raise ValueError(f"no surgery has the id {', '.join(sorted(unknown))}")
        return self


@lru_cache
def load_catalog() -> Catalog:
    return Catalog.model_validate_json(SURGERIES_FILE.read_text(encoding="utf-8"))


def listed_surgeries() -> tuple[Surgery, ...]:
    return load_catalog().surgeries


def surgery_by_id(id: Optional[str]) -> Optional[Surgery]:
    return next((surgery for surgery in listed_surgeries() if surgery.id == id), None)
