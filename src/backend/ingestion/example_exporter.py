"""Write a guide that was drafted, settled and approved in the app to its file in demo/examples.

    python -m ingestion.example_exporter <the id in the address of its review page>

It reads the database in DATABASE_URL, and changes nothing there.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any, Optional

from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import latest_version
from db.models import GuideVersion, Statement, StatementEdit, VersionState, get_session
from ingestion.example_guides import (
    ExampleDecision,
    ExampleEdit,
    ExampleGuide,
    ExampleLine,
    ExamplePage,
    file_of,
)
from ingestion.source_importer import packet_for

PageIds = dict[int, str]  # the id in the packet, by the id of a version's own copy


def example_from(version: GuideVersion) -> ExampleGuide:
    if version.state is not VersionState.demo:
        raise ValueError("Only a guide that the demo reviewer approved can become an example")
    page_ids = _page_ids(version)
    return ExampleGuide(
        operation_name=version.guide.operation_name,
        signed_at=version.signed_at,
        model_version=version.model_version,
        prompt_version=version.prompt_version,
        drafting=version.drafting,
        ai_check=version.ai_check,
        daytime_phone=version.daytime_phone,
        after_hours_phone=version.after_hours_phone,
        pages=[
            ExamplePage(id=page_ids[source.id], left_out=source.left_out)
            for source in version.sources
        ],
        lines=[_line(statement, page_ids) for statement in version.statements],
        edits=[_edit(edit, page_ids) for edit in version.edits],
        decisions=[
            ExampleDecision.model_validate(
                {name: getattr(decision, name) for name in ExampleDecision.model_fields}
            )
            for decision in version.decisions
        ],
    )


def _page_ids(version: GuideVersion) -> PageIds:
    ids_by_url = {source.url: source.id for source in packet_for(version.guide.surgery_id).sources}
    return {source.id: ids_by_url[source.url] for source in version.sources}


def _line(statement: Statement, page_ids: PageIds) -> ExampleLine:
    names = ExampleLine.model_fields.keys() - {"page"}
    fields = {name: getattr(statement, name) for name in names}
    return ExampleLine(**fields, page=page_ids.get(statement.source_id))


def _edit(edit: StatementEdit, page_ids: PageIds) -> ExampleEdit:
    return ExampleEdit(
        line=edit.statement.position if edit.statement else None,
        before=_line_from(edit.before, page_ids),
        added_as=_line_from(edit.added_as, page_ids),
    )


def _line_from(fields: Optional[dict[str, Any]], page_ids: PageIds) -> Optional[ExampleLine]:
    if fields is None:
        return None
    others = {name: value for name, value in fields.items() if name != "source_id"}
    return ExampleLine(**others, page=page_ids.get(fields["source_id"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("guide_id")
    with get_session() as session:
        version = latest_version(session, parser.parse_args().guide_id)
        if version is None:
            sys.exit("No guide has this id.")
        if version.guide.surgery_id not in EXAMPLE_ADDRESSES:
            sys.exit("Add an address for this surgery to db/example_addresses.py first.")
        file = file_of(version.guide.surgery_id)
        file.write_text(example_from(version).model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {file}")


if __name__ == "__main__":
    main()
