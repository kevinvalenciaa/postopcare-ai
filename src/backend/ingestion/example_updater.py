"""Put the examples that ship with the app into its database, at every start.

The database refuses to change or delete a published version, an example's too. So a newer example
becomes the next version of the same guide, and its fixed address opens the newest one. Nothing
that is stored changes: not the older version, and not what people made from it.
"""

from __future__ import annotations

from typing import Any, Mapping

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import begin_change, latest_version
from db.models import Guide, GuideVersion, Source
from ingestion.example_exporter import example_from
from ingestion.example_guides import ExampleGuide, add_version, copy_pages

_ONLY_IN_THE_DATABASE = {"id", "version_id"}


def update_examples(session: Session, examples: Mapping[str, ExampleGuide]) -> None:
    """Add each example, by its surgery id, that is missing or stored in another form.

    The caller commits all of them at once. Another start waits at `begin_change` until then, and
    finds nothing left to do.
    """
    begin_change(session)
    for surgery_id, example in examples.items():
        address = EXAMPLE_ADDRESSES[surgery_id]
        stored = latest_version(session, address)
        if stored is None:
            add_version(session, _new_guide(surgery_id, address, example), example)
        elif not _is_the_same(stored, example):
            add_version(session, stored.guide, example)


def _new_guide(surgery_id: str, address: str, example: ExampleGuide) -> Guide:
    return Guide(public_id=address, surgery_id=surgery_id, operation_name=example.operation_name)


def _is_the_same(stored: GuideVersion, example: ExampleGuide) -> bool:
    """The operation's name doesn't count: the database keeps the one a guide was published with."""
    # The pages first, because the exporter only knows those that are still in the packet.
    return _has_its_pages(stored, example) and example_from(stored) == example.model_copy(
        update={"operation_name": stored.guide.operation_name}
    )


def _has_its_pages(stored: GuideVersion, example: ExampleGuide) -> bool:
    """Their text comes from the source packets, which can change without the example's file."""
    pages = copy_pages(stored.guide.surgery_id, example.pages).values()
    return list(map(_fields_of, stored.sources)) == list(map(_fields_of, pages))


def _fields_of(page: Source) -> dict[str, Any]:
    names = inspect(Source).column_attrs.keys()
    return {name: getattr(page, name) for name in names if name not in _ONLY_IN_THE_DATABASE}
