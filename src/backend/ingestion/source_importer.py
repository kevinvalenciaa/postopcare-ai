"""Read the licensed source packets, and copy their pages into a draft.

source_packets/README.md describes the files. A packet that breaks any rule here is
refused whole, so a bad page, passage or line never reaches a guide.
"""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from itertools import chain
from pathlib import Path
from typing import Annotated, Any, Iterable, Optional, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)
from sqlalchemy.orm import Session

from core.drafting.pieces import cut
from core.licences import (
    Licence,
    covers_page,
    credit_to_store,
    is_unchanged,
    line_quoting,
    may_reword,
    product_on_label,
)
from core.surgeries import Surgery, surgery_by_id
from core.wording import is_word_for_word, mentions_any
from db.models import ActionLevel, GuideVersion, Option, Source, Topic

PACKETS_DIR = Path(__file__).parent / "source_packets"
DRUG_LABELS_DIR = PACKETS_DIR / "drug_labels"


class BadPacket(ValueError):
    pass


def _join_lines(text: Any) -> Any:
    return "\n".join(text) if isinstance(text, list) else text


Text = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]
Lines = Annotated[Text, BeforeValidator(_join_lines)]
Phrases = Annotated[tuple[Text, ...], Field(min_length=1)]


class _Part(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NotAsked(_Part):
    """What says "not" or gives a time on a page, and is no rule for this patient at home.

    Whole sentences, or whole rows of a page that may only be quoted. A draft's reviewer is asked
    about every other one that no line has.
    """

    other_surgery: tuple[Text, ...] = ()
    before_surgery: tuple[Text, ...] = ()
    in_hospital: tuple[Text, ...] = ()
    no_rule: tuple[Text, ...] = ()  # it only describes, or its "not" forbids nothing

    @property
    def texts(self) -> frozenset[str]:
        return frozenset(chain(*(texts for _, texts in self)))


class PacketSource(_Part):
    """A whole page, or the pages we quote from a booklet."""

    id: Text
    publisher: Text
    title: Text
    url: Text
    licence: Licence
    fetched_on: date
    # The first of the month when the page gives only a month. None when it gives no date.
    last_reviewed_on: Optional[date]
    review_due_on: Optional[date]
    text: Lines
    # Rows that are only for patients who had another surgery, such as hip advice in a booklet on
    # hips and knees. No line may stand on them.
    for_others: tuple[Text, ...] = ()
    not_asked: NotAsked = NotAsked()

    @model_validator(mode="after")
    def _licence_covers_the_page(self) -> Self:
        if not covers_page(self.licence, self.url):
            raise ValueError(f"the licence “{self.licence}” does not cover {self.url}")
        return self

    @model_validator(mode="after")
    def _rows_for_others_are_on_the_page(self) -> Self:
        rows = self.text.splitlines()
        for row in self.for_others:
            if row not in rows:
                raise ValueError(f"not a whole row of “{self.title}”: {row}")
        return self

    @model_validator(mode="after")
    def _what_is_not_asked_is_on_the_page(self) -> Self:
        pieces = {piece.text for piece in cut(self).pieces}
        for text in self.not_asked.texts:
            if text not in pieces:
                raise ValueError(f"not a whole sentence or row of “{self.title}”: {text}")
        return self

    @model_validator(mode="after")
    def _label_names_its_product(self) -> Self:
        if self.licence is Licence.openfda:
            product_on_label(self.text)  # raises if it doesn't
        return self


class Passage(_Part):
    """What one page says about a subject, word for word."""

    id: Text
    source: PacketSource
    topics: Annotated[tuple[Topic, ...], Field(min_length=1)]
    about: Phrases  # words a US clinic would use for the same subject
    text: Lines

    @model_validator(mode="after")
    def _is_on_its_page(self) -> Self:
        if not is_word_for_word(self.text, self.source.text):
            raise ValueError(f"not word for word on “{self.source.title}”: {self.text}")
        return self


class Disagreement(_Part):
    question: Text
    topic: Topic
    passages: Annotated[tuple[Passage, ...], Field(min_length=2)]


class SuggestedLine(_Part):
    """A line the app can offer when a clinic's sheet doesn't cover it."""

    topic: Topic
    passage: Passage
    wording: Optional[Text]  # None: use the passage word for word
    covered_by: Annotated[tuple[Phrases, ...], Field(min_length=1)]
    option: Optional[Option] = None
    action_level: ActionLevel = ActionLevel.none
    first_day: Optional[int] = None
    last_day: Optional[int] = None

    @property
    def text(self) -> str:
        """What the patient would read."""
        return self.wording or line_quoting(self.passage.source, self.passage.text)

    def is_covered_by(self, sheet_line: str) -> bool:
        """Whether one line of a sheet has a phrase from every group in covered_by."""
        return all(mentions_any(sheet_line, phrases) for phrases in self.covered_by)

    @model_validator(mode="after")
    def _is_reworded_only_if_allowed(self) -> Self:
        source = self.passage.source
        is_reworded = not is_unchanged(source, self.text, self.passage.text)
        if is_reworded and not may_reword(source.licence):
            raise ValueError(f"“{source.title}” must be quoted word for word, not: {self.text}")
        return self

    @model_validator(mode="after")
    def _covers_itself(self) -> Self:
        if not self.is_covered_by(self.text):
            raise ValueError(f"covered_by does not match the line itself: {self.text}")
        return self


class Packet(_Part):
    """What one file holds."""

    sources: Annotated[tuple[PacketSource, ...], Field(min_length=1)]
    passages: Annotated[tuple[Passage, ...], Field(min_length=1)]
    disagreements: tuple[Disagreement, ...]
    suggested_lines: tuple[SuggestedLine, ...]

    @model_validator(mode="after")
    def _has_no_duplicates(self) -> Self:
        for kind, values in {
            "source id": [source.id for source in self.sources],
            "source url": [source.url for source in self.sources],
            "passage id": [passage.id for passage in self.passages],
        }.items():
            repeated = {value for value in values if values.count(value) > 1}
            if repeated:
                raise ValueError(f"{kind} used twice: {', '.join(sorted(repeated))}")
        return self

    def rows_for_others(self, url: str) -> tuple[str, ...]:
        """The rows of a page that are only for patients who had another surgery."""
        return next((source.for_others for source in self.sources if source.url == url), ())

    def not_asked(self, url: str) -> frozenset[str]:
        """The sentences and rows of a page that no reviewer is asked about."""
        return next(
            (source.not_asked.texts for source in self.sources if source.url == url), frozenset()
        )

    @property
    def publishers(self) -> list[str]:
        return list(dict.fromkeys(source.publisher for source in self.sources))

    def passages_on(self, topic: Topic) -> list[Passage]:
        """What the sources say on a topic, such as beside a limit the surgeon has to set."""
        return [passage for passage in self.passages if topic in passage.topics]

    def passages_about(self, line: str) -> list[Passage]:
        """The passages on a line's subject. They may still give a different limit, or none."""
        return [passage for passage in self.passages if mentions_any(line, passage.about)]

    def lines_to_offer(self, sheet_lines: Iterable[str]) -> list[SuggestedLine]:
        """The suggested lines that no line of the clinic's sheet covers."""
        sheet_lines = list(sheet_lines)
        return [
            suggested
            for suggested in self.suggested_lines
            if not any(suggested.is_covered_by(line) for line in sheet_lines)
        ]


class SurgeryPacket(Packet):
    """A surgery's file together with the drug labels."""

    name: Text  # the surgery's, from the list of surgeries


@lru_cache
def load_packets() -> dict[str, SurgeryPacket]:
    """Every surgery's packet by file name, such as "knee_replacement".

    A file is named after the surgery's id. A surgery with no file has no published source.
    """
    labels = [read_packet(path) for path in sorted(DRUG_LABELS_DIR.glob("*.json"))]
    return {
        path.stem: _merge(_surgery_of(path), [read_packet(path), *labels])
        for path in sorted(PACKETS_DIR.glob("*.json"))
    }


def packet_for(surgery_id: Optional[str]) -> Optional[SurgeryPacket]:
    """None if we have no published source on the surgery, or don't know which one it is."""
    return load_packets().get(surgery_id.replace("-", "_")) if surgery_id else None


def _surgery_of(path: Path) -> Surgery:
    surgery = surgery_by_id(path.stem.replace("_", "-"))
    if surgery is None:
        raise BadPacket(f"{path.name} was refused: no listed surgery has this id")
    return surgery


def read_packet(path: Path) -> Packet:
    try:
        return Packet.model_validate(_follow_ids(json.loads(path.read_text(encoding="utf-8"))))
    except (ValidationError, json.JSONDecodeError) as error:
        raise BadPacket(f"{path.name} was refused: {error}") from error


def add_sources(session: Session, draft: GuideVersion, packet: Packet) -> None:
    """Give a draft its own copy of every page in a packet."""
    draft.sources.extend(to_row(source) for source in packet.sources)
    session.flush()


def to_row(source: PacketSource) -> Source:
    """A draft's own copy of a page, not yet saved."""
    page = source.model_dump(exclude={"id", "for_others", "not_asked"})
    return Source(**page, credit=str(credit_to_store(source)))


def _merge(surgery: Surgery, packets: list[Packet]) -> SurgeryPacket:
    return SurgeryPacket(
        name=surgery.name,
        sources=[source for each in packets for source in each.sources],
        passages=[passage for each in packets for passage in each.passages],
        disagreements=[item for each in packets for item in each.disagreements],
        suggested_lines=[line for each in packets for line in each.suggested_lines],
    )


def _follow_ids(raw: dict) -> dict:
    """Put the source or passage itself wherever a file names it by id.

    An unknown id stays as it is, and the models refuse it.
    """
    sources = {source.get("id"): source for source in raw.get("sources", [])}
    linked = [_link(passage, "source", sources) for passage in raw.get("passages", [])]
    passages = {passage.get("id"): passage for passage in linked}
    return raw | {
        "passages": linked,
        "disagreements": [
            each | {"passages": [passages.get(id, id) for id in each.get("passages", [])]}
            for each in raw.get("disagreements", [])
        ],
        "suggested_lines": [
            _link(line, "passage", passages) for line in raw.get("suggested_lines", [])
        ],
    }


def _link(item: dict, key: str, targets: dict[str, dict]) -> dict:
    id = item.get(key)
    return item | {key: targets.get(id, id)}
