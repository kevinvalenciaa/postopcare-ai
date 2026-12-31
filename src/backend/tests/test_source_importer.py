import json
from copy import deepcopy
from pathlib import Path
from typing import Callable

import pytest
from sqlalchemy.orm import Session

from core.licences import Licence
from db.guides import start_draft
from db.models import Guide, Topic
from ingestion.source_importer import BadPacket, Packet, add_sources, read_packet

GOOD_PACKET = {
    "sources": [
        {
            "id": "nhs-toe",
            "publisher": "NHS website",
            "title": "Toe surgery",
            "url": "https://www.nhs.uk/tests-and-treatments/toe-surgery/",
            "licence": "Open Government Licence v3.0, NHS website terms",
            "fetched_on": "2026-12-25",
            "last_reviewed_on": "2025-01-31",
            "review_due_on": "2028-01-31",
            "text": ["Don’t", "- do not run for 10 days", "- do not have a bath"],
        },
        {
            "id": "ahrq-toe",
            "publisher": "AHRQ",
            "title": "Your toe",
            "url": "https://www.ahrq.gov/toe.pdf",
            "licence": "AHRQ notice: free non-commercial reuse in the US",
            "fetched_on": "2026-12-25",
            "last_reviewed_on": None,
            "review_due_on": None,
            "text": ["Rest your toe.", "Most people can run after 14 days."],
        },
    ],
    "passages": [
        {
            "id": "nhs-run",
            "source": "nhs-toe",
            "topics": ["activity"],
            "about": ["run", "running"],
            "text": "do not run for 10 days",
        },
        {
            "id": "ahrq-run",
            "source": "ahrq-toe",
            "topics": ["activity", "work"],
            "about": ["run", "running"],
            "text": "Most people can run after 14 days.",
        },
        {
            "id": "ahrq-rest",
            "source": "ahrq-toe",
            "topics": ["pain"],
            "about": ["rest"],
            "text": "Rest your toe.",
        },
    ],
    "disagreements": [
        {
            "question": "When can they run?",
            "topic": "activity",
            "passages": ["nhs-run", "ahrq-run"],
        }
    ],
    "suggested_lines": [
        {
            "topic": "activity",
            "passage": "nhs-run",
            "wording": "Don’t run for 10 days.",
            "covered_by": [["run", "running"], ["days", "weeks"]],
        },
        {"topic": "pain", "passage": "ahrq-rest", "wording": None, "covered_by": [["rest"]]},
    ],
}

LABEL = {
    "licence": "CC0 1.0, openFDA",
    "url": "https://api.fda.gov/drug/label.json?search=set_id:1",
    "text": ["Active ingredient (in each caplet) Aspirin 325 mg", "Rest your toe."],
}

ReadChanged = Callable[[Callable[[dict], object]], Packet]


@pytest.fixture
def read_changed(tmp_path: Path) -> ReadChanged:
    """Read the good packet after a change to it."""

    def read(change: Callable[[dict], object]) -> Packet:
        raw = deepcopy(GOOD_PACKET)
        change(raw)
        path = tmp_path / "toe_surgery.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        return read_packet(path)

    return read


@pytest.fixture
def packet(read_changed: ReadChanged) -> Packet:
    return read_changed(lambda raw: None)


# Reading a packet


def test_lines_of_a_page_are_joined(packet: Packet):
    assert packet.sources[1].text == "Rest your toe.\nMost people can run after 14 days."


def test_line_with_wording_shows_the_wording(packet: Packet):
    assert packet.suggested_lines[0].text == "Don’t run for 10 days."


def test_line_without_wording_shows_its_passage(packet: Packet):
    assert packet.suggested_lines[1].text == "Rest your toe."


# Refusing a bad packet


@pytest.mark.parametrize(
    "licence",
    ["CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-SA 4.0", "CC BY-NC-ND 4.0", "All rights reserved", ""],
)
def test_licence_that_is_not_allowed_is_refused(read_changed: ReadChanged, licence: str):
    with pytest.raises(BadPacket, match=r"sources\.0\.licence"):
        read_changed(lambda raw: raw["sources"][0].update(licence=licence))


def test_source_without_a_licence_is_refused(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match=r"sources\.0\.licence\s+Field required"):
        read_changed(lambda raw: raw["sources"][0].pop("licence"))


def test_licence_of_another_site_is_refused(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match="does not cover https://www.nhs.uk"):
        read_changed(lambda raw: raw["sources"][0].update(licence=Licence.niddk))


@pytest.mark.parametrize(
    "text", ["do not run for 12 days", "do not run for 1", "run for 10 days if you can"]
)
def test_passage_that_is_not_on_its_page_is_refused(read_changed: ReadChanged, text: str):
    with pytest.raises(BadPacket, match="not word for word on “Toe surgery”"):
        read_changed(lambda raw: raw["passages"][0].update(text=text))


def test_rewording_ahrq_text_is_refused(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match="must be quoted word for word"):
        read_changed(lambda raw: raw["suggested_lines"][1].update(wording="Rest your sore toe."))


def use_label(raw: dict, **line) -> None:
    """Turn the second source into a drug label with one passage, quoted by one line."""
    raw["sources"][1].update(LABEL)
    raw["passages"] = [passage for passage in raw["passages"] if passage["id"] != "ahrq-run"]
    raw["disagreements"] = []
    raw["suggested_lines"][1].update(line)


def test_drug_label_line_opens_with_the_product(read_changed: ReadChanged):
    packet = read_changed(use_label)
    assert packet.suggested_lines[1].text == "Aspirin 325 mg caplets: “Rest your toe.”"


@pytest.mark.parametrize(
    "wording", ["Rest your toe.", "Aspirin 325 mg caplets: “Rest your toe.” Call us."]
)
def test_rewording_a_drug_label_is_refused(read_changed: ReadChanged, wording: str):
    with pytest.raises(BadPacket, match="must be quoted word for word"):
        read_changed(lambda raw: use_label(raw, wording=wording))


def test_drug_label_that_does_not_name_its_product_is_refused(read_changed: ReadChanged):
    def drop_product(raw: dict) -> None:
        use_label(raw)
        raw["sources"][1].update(text=["Rest your toe."])
        raw["suggested_lines"].pop(1)

    with pytest.raises(BadPacket, match="no single drug and strength"):
        read_changed(drop_product)


def test_line_must_say_whether_it_is_reworded(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match=r"wording\s+Field required"):
        read_changed(lambda raw: raw["suggested_lines"][1].pop("wording"))


def test_line_that_its_own_phrases_miss_is_refused(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match="covered_by does not match the line itself"):
        read_changed(lambda raw: raw["suggested_lines"][0].update(covered_by=[["jog"]]))


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda raw: raw["passages"][0].update(source="who"), id="source"),
        pytest.param(lambda raw: raw["suggested_lines"][0].update(passage="who"), id="passage"),
        pytest.param(
            lambda raw: raw["disagreements"][0].update(passages=["nhs-run", "who"]), id="answer"
        ),
    ],
)
def test_unknown_id_is_refused(read_changed: ReadChanged, change: Callable):
    with pytest.raises(BadPacket, match="input_value='who'"):
        read_changed(change)


@pytest.mark.parametrize(
    ("part", "field"), [("sources", "id"), ("sources", "url"), ("passages", "id")]
)
def test_repeated_value_is_refused(read_changed: ReadChanged, part: str, field: str):
    def repeat(raw: dict) -> None:
        first = raw[part][0]
        raw[part].append(first | {"id": "new", field: first[field]})

    with pytest.raises(BadPacket, match=f"{field} used twice"):
        read_changed(repeat)


@pytest.mark.parametrize("row", ["do not run for 10 days", "- do not run"])
def test_part_of_a_row_cannot_be_for_others(read_changed: ReadChanged, row: str):
    with pytest.raises(BadPacket, match="not a whole row of “Toe surgery”"):
        read_changed(lambda raw: raw["sources"][0].update(for_others=[row]))


@pytest.mark.parametrize("text", ["do not run", "do not swim for 10 days"])
def test_what_is_not_asked_has_to_be_a_whole_part_of_the_page(read_changed: ReadChanged, text: str):
    with pytest.raises(BadPacket, match="not a whole sentence or row of “Toe surgery”"):
        read_changed(lambda raw: raw["sources"][0].update(not_asked={"no_rule": [text]}))


def test_misspelt_field_is_refused(read_changed: ReadChanged):
    with pytest.raises(BadPacket, match="Extra inputs are not permitted"):
        read_changed(lambda raw: raw["suggested_lines"][0].update(optoin="stitches"))


def test_file_that_is_not_json_is_refused(tmp_path: Path):
    path = tmp_path / "broken.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(BadPacket, match="broken.json was refused"):
        read_packet(path)


# Asking a packet


def test_passages_on_a_topic(packet: Packet):
    assert [passage.id for passage in packet.passages_on(Topic.work)] == ["ahrq-run"]


def test_passages_about_a_line(packet: Packet):
    found = packet.passages_about("No running for 3 weeks.")
    assert [passage.id for passage in found] == ["nhs-run", "ahrq-run"]


@pytest.mark.parametrize(
    "sheet",
    [[], ["You may run."], ["You may run.", "See us in 10 days."]],
    ids=["empty sheet", "one group of phrases", "groups on separate lines"],
)
def test_line_the_sheet_does_not_cover_is_offered(packet: Packet, sheet: list[str]):
    assert packet.suggested_lines[0] in packet.lines_to_offer(sheet)


def test_line_the_sheet_covers_is_not_offered(packet: Packet):
    assert packet.suggested_lines[0] not in packet.lines_to_offer(["No RUNNING for 3 weeks."])


# Copying into a draft


def test_sources_are_copied_whole(session: Session, packet: Packet):
    draft = start_draft(session, Guide(operation_name="Toe surgery"))
    add_sources(session, draft, packet)
    session.commit()

    fields = ["publisher", "title", "url", "licence", "text"]
    fields += ["fetched_on", "last_reviewed_on", "review_due_on"]
    copied = [[getattr(row, field) for field in fields] for row in draft.sources]
    assert copied == [[getattr(source, field) for field in fields] for source in packet.sources]


def test_each_version_keeps_its_own_copy(session: Session, packet: Packet):
    guide = Guide(operation_name="Toe surgery")
    first, second = start_draft(session, guide), start_draft(session, guide)
    add_sources(session, first, packet)
    add_sources(session, second, packet)

    first.sources[0].text = "Changed"
    session.commit()
    assert second.sources[0].text == packet.sources[0].text
