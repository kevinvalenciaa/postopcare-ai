"""Run the rules once for each state of a guide, and keep what they found.

A click on the review page needs their findings three times: for the guide that the page shows, for
the guide after the change, and when the page loads again. Only the change makes a new state.

What an older state had must never be shown. So the rules don't get the guide. They get a copy of
its rows, and the key is made of that copy. A rule that reads anything else about the guide fails,
instead of finding something that the key doesn't cover. The answers to the problems aren't in the
copy, because no rule reads them: core/review/state.py applies them to the findings each time.

What is kept has no rows in it either, only the place of each. The rows are filled in from the guide
at hand, so nobody can change a kept result, and it is never about another guide's lines.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from dataclasses import dataclass, fields, is_dataclass, replace
from datetime import date
from threading import Lock
from typing import Any, Callable, NoReturn, Optional

from core.checks.findings import Findings
from core.checks.rules import check_guide as run_the_rules
from db.guides import columns_of
from db.models import GuideVersion
from ingestion.source_importer import Packet

Check = Callable[[GuideVersion, Optional[Packet], date], Findings]

# Enough for eight people at once: each needs the state before a change, and the one after it. The
# findings on the longest sheet take 2 MB, those on a usual one 0.05 MB.
MOST_KEPT = 16


class RowCopy:
    """All columns of a row as they were read, and the copies of the rows it leads to."""

    def __init__(self, row: Any, **related: Any) -> None:
        values = {name: getattr(row, name) for name in columns_of(row)} | related
        # Related copies take part with their own digest, so this one covers all that it leads to.
        vars(self).update(values, digest=hashlib.sha256(repr(values).encode()).hexdigest())

    def __repr__(self) -> str:
        return self.digest

    def __setattr__(self, name: str, _value: Any) -> NoReturn:
        raise AttributeError(f"a copy of a row can’t be changed: {name}")


@dataclass(frozen=True)
class RowPlace:
    """Which row of a guide a kept finding is about."""

    index: int


class GuideAsRead:
    """A guide's rows, and the copy of them that the rules get."""

    def __init__(self, version: GuideVersion) -> None:
        sources = {source: RowCopy(source) for source in version.sources}
        lines = {
            line: RowCopy(line, source=sources[line.source] if line.source else None)
            for line in version.statements
        }
        self._rows = [*sources, *lines]
        self._places = {
            copy: RowPlace(index)
            for index, copy in enumerate([*sources.values(), *lines.values()])
        }
        edits = [RowCopy(each, statement=lines.get(each.statement)) for each in version.edits]
        self.copy = RowCopy(
            version,
            sources=tuple(sources.values()),
            statements=tuple(lines.values()),
            edits=tuple(edits),
            guide=RowCopy(version.guide, versions=tuple(map(_with_edits, version.guide.versions))),
        )

    def with_places(self, findings: Findings) -> Findings:
        """The findings about the copy, without it."""
        return _swapped(findings, RowCopy, self._places.__getitem__)

    def with_rows(self, findings: Findings) -> Findings:
        """Kept findings, about this guide's own rows."""
        return _swapped(findings, RowPlace, lambda place: self._rows[place.index])


def _with_edits(version: GuideVersion) -> RowCopy:
    return RowCopy(version, edits=tuple(map(RowCopy, version.edits)))


def _swapped(value: Any, kind: type, swap: Callable[[Any], Any]) -> Any:
    """The same value, with something else for everything of one kind in it."""
    if isinstance(value, kind):
        return swap(value)
    if isinstance(value, tuple):
        return tuple(_swapped(each, kind, swap) for each in value)
    if is_dataclass(value):
        parts = {each.name: getattr(value, each.name) for each in fields(value)}
        return replace(value, **{name: _swapped(part, kind, swap) for name, part in parts.items()})
    return value


class KeptChecks:
    """The findings for the states that were asked for last. Any number of threads may ask."""

    def __init__(self, check: Check, most: int) -> None:
        self._check, self._most = check, most
        self._lock = Lock()
        # The packet stays beside its findings: as long as it is there, no other can have its id.
        self._kept: OrderedDict[tuple, tuple[Optional[Packet], Findings]] = OrderedDict()

    def check(self, version: GuideVersion, packet: Optional[Packet], today: date) -> Findings:
        guide = GuideAsRead(version)
        key = (guide.copy.digest, id(packet), today)
        found = self._look_up(key)
        if found is None:
            found = guide.with_places(self._check(guide.copy, packet, today))
            self._keep(key, packet, found)
        return guide.with_rows(found)

    def _look_up(self, key: tuple) -> Optional[Findings]:
        with self._lock:
            if key not in self._kept:
                return None
            self._kept.move_to_end(key)
            _packet, found = self._kept[key]
            return found

    def _keep(self, key: tuple, packet: Optional[Packet], found: Findings) -> None:
        with self._lock:
            self._kept[key] = packet, found
            while len(self._kept) > self._most:
                self._kept.popitem(last=False)


check_guide = KeptChecks(run_the_rules, MOST_KEPT).check
