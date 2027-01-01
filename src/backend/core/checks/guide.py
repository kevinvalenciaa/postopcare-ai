"""A guide version as the rules read it: its lines in order, and what the sources say."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import cached_property
from typing import Iterable, Optional

from core.blanks import blanks
from core.checks.excerpts import excerpt
from core.checks.findings import SourcePassage
from core.checks.laid_lines import LaidLines
from core.checks.subjects import TOPIC_OF, Subject, has_another_meaning, subjects_in
from core.drafting.pieces import is_a_whole_instruction, is_made_of_whole_pieces
from core.introductions import words_it_is_about
from core.licences import Licence
from core.quantities import Quantity, quantities, sets_a_limit
from core.wording import mentions_any, same_words, sentences, straight_quotes
from db.models import ActionLevel, GuideVersion, Origin, Source, Statement, Topic
from ingestion.source_importer import Packet, Passage, SuggestedLine


@dataclass(frozen=True, eq=False)
class Line:
    statement: Statement

    @property
    def text(self) -> str:
        return self.statement.text

    @property
    def level(self) -> ActionLevel:
        return self.statement.action_level

    @property
    def is_from_source(self) -> bool:
        return self.statement.origin is Origin.source

    @property
    def has_quote(self) -> bool:
        return self.is_from_source and bool(self.statement.source and self.statement.quote)

    @property
    def is_drug_label(self) -> bool:
        source = self.statement.source
        return self.is_from_source and source is not None and source.licence == Licence.openfda

    @property
    def is_for_everyone(self) -> bool:
        """A line for patients with a drain, say, covers nothing for the rest."""
        return self.statement.option is None

    @property
    def is_from_clinic(self) -> bool:
        return self.statement.origin is Origin.clinic

    @cached_property
    def has_blank(self) -> bool:
        return bool(blanks(self.text))

    @cached_property
    def sentences(self) -> list[str]:
        return sentences(self.text)

    @cached_property
    def quantities(self) -> tuple[Quantity, ...]:
        return quantities(self.text)

    @cached_property
    def subjects(self) -> frozenset[Subject]:
        return subjects_in(self.text)

    @cached_property
    def topics(self) -> frozenset[Topic]:
        """The topic it is filed under, and every other one its words cover."""
        filed_under = self.statement.topic
        if self.level in (ActionLevel.call_911, ActionLevel.call_clinic):
            return frozenset({filed_under})  # "call us if you can't eat" isn't about what to eat
        in_words = {TOPIC_OF[subject] for subject in self.subjects if subject in TOPIC_OF}
        if has_another_meaning(filed_under, self.text):
            return frozenset(in_words)
        return frozenset({filed_under, *in_words})


class CheckedGuide:
    def __init__(self, version: GuideVersion, packet: Optional[Packet], today: date):
        self.daytime_phone = version.daytime_phone
        self.after_hours_phone = version.after_hours_phone
        self.is_drafted = version.drafting is not None
        self.sources = version.sources
        self._version = version
        self.packet = packet
        self.today = today
        in_order = sorted(version.statements, key=lambda statement: statement.position)
        self.lines = [Line(statement) for statement in in_order]

    @property
    def source_lines(self) -> list[Line]:
        return [line for line in self.lines if line.is_from_source]

    @property
    def reviewers_lines(self) -> list[Line]:
        """The lines that were written or reworded in this review."""
        changed = [edit.statement for edit in self._version.edits]
        return [
            line
            for line in self.lines
            if line.statement in changed and line.statement.origin is Origin.clinician
        ]

    @property
    def replaced_lines(self) -> list[Line]:
        """What the lines said first that were reworded or deleted in this review."""
        first = (edit.before or edit.added_as for edit in self._version.edits)
        return [
            Line(Statement(text=fields["text"], action_level=ActionLevel(fields["action_level"])))
            for fields in first
            if fields
        ]

    @cached_property
    def laid_sheets(self) -> list[LaidLines]:
        """The clinic's own sheet, if the guide was made from one, under the guide's lines."""
        # core.sheets needs the words for symptoms from core.checks, which needs this module first
        from core.sheets.ticked_answers import with_ticked_answers

        lines = [line.statement for line in self.lines]
        return [
            LaidLines(with_ticked_answers(source.text), lines, self._former_texts())
            for source in self.sources
            if source.licence == Licence.clinic
        ]

    def _former_texts(self) -> list[str]:
        """What a reviewer changed or deleted on purpose, in this version or an earlier one."""
        guide = self._version.guide
        versions = guide.versions if guide else [self._version]
        return [edit.before["text"] for each in versions for edit in each.edits if edit.before]

    def lines_read_with(self, line: Line) -> list[Line]:
        """The line itself, and every other one that all of its readers get."""
        options = {None, line.statement.option}
        return [other for other in self.lines if other.statement.option in options]

    def passages_about(self, text: str) -> tuple[SourcePassage, ...]:
        """Every passage on what a text is about, whether or not it agrees."""
        subjects, words = subjects_in(text), words_it_is_about(straight_quotes(text))
        return _limits_first(
            source_passage(passage, subjects, words)
            for passage in self._all_passages
            if mentions_any(words, passage.about) or subjects & _subjects_of(passage)
        )

    def passages_on(self, subjects: Iterable[Subject]) -> tuple[SourcePassage, ...]:
        """Every passage on some subjects, for a problem that has no line.

        Drug labels are left out: each is about its own drug, whatever else it mentions.
        """
        wanted = frozenset(subjects)
        return _limits_first(
            source_passage(passage, wanted)
            for passage in self._all_passages
            if wanted & _subjects_of(passage) and passage.source.licence != Licence.openfda
        )

    def suggested_lines(self, topic: Topic) -> tuple[SuggestedLine, ...]:
        """The packet's lines on a topic that the guide doesn't have yet."""
        if self.packet is None:
            return ()
        offered = self.packet.lines_to_offer(line.text for line in self.lines)
        return tuple(line for line in offered if line.topic is topic and line.option is None)

    def rows_for_others(self, source: Source) -> tuple[str, ...]:
        return self.packet.rows_for_others(source.url) if self.packet else ()

    def not_asked(self, source: Source) -> frozenset[str]:
        """The parts of a page whose "do not" or time isn't for a patient at home."""
        return self.packet.not_asked(source.url) if self.packet else frozenset()

    def is_a_passage(self, quote: str, source: Source) -> bool:
        """A draft's own passages are whole pieces of a page, or one instruction out of several.

        Any other is one of the packet's.
        """
        is_whole = is_made_of_whole_pieces(quote, source) or is_a_whole_instruction(quote, source)
        if self.is_drafted and is_whole:
            return True
        return any(
            passage.source.url == source.url and same_words(passage.text, quote)
            for passage in self._all_passages
        )

    @property
    def _all_passages(self) -> tuple[Passage, ...]:
        return self.packet.passages if self.packet else ()


def source_passage(
    passage: Passage, subjects: frozenset[Subject], words: str = ""
) -> SourcePassage:
    """A passage as the reviewer sees it: first the part about some subjects, or some words."""
    named = [phrase for phrase in passage.about if mentions_any(words, [phrase])]

    def is_about_it(row: str) -> bool:
        return bool(subjects & subjects_in(row) or named and mentions_any(row, named))

    return SourcePassage(passage.text, passage.source, excerpt(passage.text, is_about_it))


def _limits_first(passages: Iterable[SourcePassage]) -> tuple[SourcePassage, ...]:
    return tuple(sorted(passages, key=lambda passage: not sets_a_limit(passage.text)))


def quoted_passage_first(line: Line, guide: CheckedGuide) -> tuple[SourcePassage, ...]:
    """What a line quotes, then the other passages on its subject."""
    quote = line.statement.quote or ""
    quoted = SourcePassage(quote, line.statement.source, excerpt=(quote,))
    others = [
        passage
        for passage in guide.passages_about(line.text)
        if not (passage.source.url == quoted.source.url and same_words(passage.text, quoted.text))
    ]
    return (quoted, *others)


# A passage's "about" words list "leg" and "swelling" apart, so these are read from its text.
_PAIRS_OF_WORDS = {
    Subject.leg,
    Subject.breathing,
    Subject.chest_pain,
    Subject.crossing_legs,
}


def _subjects_of(passage: Passage) -> frozenset[Subject]:
    return subjects_in(". ".join(passage.about)) | (subjects_in(passage.text) & _PAIRS_OF_WORDS)
