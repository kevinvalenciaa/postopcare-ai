"""Read the licensed source packets, and copy their pages into a draft.

source_packets/README.md describes the files. A packet that breaks any rule here is
refused whole, so a bad page, passage or line never reaches a guide.
"""

from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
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

from core.licences import (
    Licence,
    covers_page,
    credit_to_store,
    is_unchanged,
    line_quoting,
    may_reword,
    product_on_label,
)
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

    @model_validator(mode="after")
    def _licence_covers_the_page(self) -> Self:
        if not covers_page(self.licence, self.url):
            raise ValueError(f"the licence “{self.licence}” does not cover {self.url}")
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
    name: Text
    other_names: tuple[Text, ...] = ()  # only those that can't mean another surgery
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

    @property
    def publishers(self) -> list[str]:
        return list(dict.fromkeys(source.publisher for source in self.sources))

    def is_for(self, operation_name: str) -> bool:
        """Whether each part of a name, such as "Total knee replacement (TKR)", is one of ours."""
        ours = {_plain(name) for name in (self.name, *self.other_names)}
        ours |= {f"{name}s" for name in ours}  # "Both knee replacements"
        parts = _parts_without_side(operation_name)
        return bool(parts) and ours.issuperset(parts)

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


@lru_cache
def load_packets() -> dict[str, Packet]:
    """Every surgery's packet by file name, such as "knee_replacement".

    Each one includes the drug labels. A surgery with no packet has no published source.
    """
    labels = [read_packet(path) for path in sorted(DRUG_LABELS_DIR.glob("*.json"))]
    return {
        path.stem: _merge(read_packet(path), labels) for path in sorted(PACKETS_DIR.glob("*.json"))
    }


def packet_for(operation_name: str) -> Optional[Packet]:
    """The packet for a surgery, by any of its names. None if we have no published source."""
    return next((each for each in load_packets().values() if each.is_for(operation_name)), None)


def is_same_name(one: str, other: str) -> bool:
    return _plain(one) == _plain(other)


# surgeryNames.ts reads a name in the same way.
_IN_BRACKETS = re.compile(r"[(\[]([^()\[\]]*)[)\]]")
_SIDE = re.compile(r"\b(?:left|right|both|bilateral)(?: sided?)?\b")


def _parts_without_side(name: str) -> list[str]:
    """ "Right total knee replacement (TKR)" as "total knee replacement" and "tkr"."""
    parts = [_IN_BRACKETS.sub(" ", name), *_IN_BRACKETS.findall(name)]
    return [part for part in (_plain(_SIDE.sub(" ", _plain(each))) for each in parts) if part]


def _plain(name: str) -> str:
    """Without capitals, commas, hyphens and extra spaces."""
    return " ".join(re.sub(r"[\s,-]+", " ", name).split()).casefold()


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
    return Source(**source.model_dump(exclude={"id"}), credit=str(credit_to_store(source)))


def _merge(packet: Packet, others: list[Packet]) -> Packet:
    packets = [packet, *others]
    return Packet(
        name=packet.name,
        other_names=packet.other_names,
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
