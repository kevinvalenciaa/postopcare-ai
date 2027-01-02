"""Two lines, or two sentences of one, that give different numbers for the same thing."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import cached_property
from itertools import combinations
from typing import Iterable, Iterator, Optional

from core.checks.findings import Amount, FillIn, Kind, Need, Problem, key_for
from core.checks.guide import CheckedGuide, Line
from core.checks.labels import without_labels
from core.checks.number_boxes import Place, boxes_for_one_answer
from core.checks.stages import (
    StageRule,
    follow_each_other,
    read_stage_rule,
    rule_each_other_out,
)
from core.checks.steps_up import only_takes_back_a_part
from core.checks.subjects import Subject, mentions, places_of, subjects_in
from core.named_stages import NamedStages, is_only_a_time, stage_since_surgery
from core.permissions import allows_an_activity
from core.quantities import DASH, Measure, Quantity, quantities, vague_lengths
from core.wording import donts
from db.models import ActionLevel, Option

_COMPARED = {
    Subject.getting_wet: "getting the cuts wet",
    Subject.bathing: "baths and swimming",
    Subject.driving: "driving",
    Subject.lifting: "lifting",
    Subject.stairs: "stairs",
    Subject.strenuous: "hard exercise",
    Subject.work: "going back to work",
    Subject.physical_work: "going back to physical work",
    Subject.alcohol: "alcohol",
    Subject.smoking: "smoking",
    Subject.flying: "flying",
    Subject.bandage: "the bandage",
    Subject.stitches: "taking out stitches",
    Subject.sling: "the sling or brace",
    Subject.sex: "sex",
    Subject.stockings: "the compression stockings",
    Subject.walking_aid: "the walker, crutches or cane",
    Subject.company: "having someone with you",
    Subject.crossing_legs: "crossing your legs",
    Subject.kneeling: "kneeling",
    Subject.visit: "the follow-up visit",
}
# "Stitches: see us in 2 weeks to have them out" is still about the stitches.
_NAMED_AFTER_A_LABEL = _COMPARED.keys() - {Subject.visit}
_BOX_FOR = {
    Measure.time: Amount.time,
    Measure.weight: Amount.pounds,
    Measure.temperature: Amount.temperature,
}
_CLAUSE_BREAK = re.compile(
    rf";|(?P<dash>\s{DASH}\s)|(?P<but>,?\s+but\s+)"
    r"|,\s+and\s+(?=(?:don't|don’t|do not|no|never|you)\b)",
    re.IGNORECASE,
)
# "For 5 weeks, then ask us" and "for 5 weeks or until your visit"
_GOES_ON = re.compile(r",|\b(?:or|if|unless|then)\b", re.IGNORECASE)
# The amount holds for some patients or moments only, so it can differ from the rule for all.
_ONLY_SOMETIMES = re.compile(
    r"^\s*(?:if|when)\b|\bif (?:you|your)\b"
    r"|\b(?:last|each|every|next) (?:\w+ )?(?:dose|pill|time)\b"
    r"|\bafter (?:taking|each|every)\b|\b(?:cover|covered with|plastic|waterproof)\b",
    re.IGNORECASE,
)
# "6 weeks after a total knee replacement, or 3 weeks after a partial one"
_GIVES_CHOICES = re.compile(r"\b(?:or|if|then|after that|depending|unless)\b", re.IGNORECASE)
# "Nothing heavier until week 4" is about the weight in another sentence.
_NAMES_THE_SAME_WEIGHT = re.compile(r"\b(?:heavier|more than (?:that|this))\b", re.IGNORECASE)
_CHANGES_IT = re.compile(r"\bchang(?:e|es|ing)\b", re.IGNORECASE)
_AT_ONCE = re.compile(r"\b(?:right away|immediately|the same day)\b", re.IGNORECASE)
# "3 days after the stitches come out" doesn't count from the surgery.
_AFTER_SOMETHING_ELSE = re.compile(
    r"^ (?:after|before) (?:the|your) "
    r"(?:stitches|staples|drain|bandage|dressing|splint|cast|sling)\b",
    re.IGNORECASE,
)
# "Until 1 week after your follow-up visit" doesn't say how long after surgery the visit is.
_COUNTS_FROM_A_VISIT = re.compile(
    r"^ (?:after|before|from) (?:the|your) "
    r"(?:(?!(?:surgery|operation|procedure|for|at)\b)[\w-]+ ){0,3}"
    r"(?:visit|appointment|check-?up|follow-?up)\b",
    re.IGNORECASE,
)
# "Don't drive for 2 weeks or until you see your surgeon". "Or" and "for" start another part.
_UP_TO_SOMETHING = re.compile(
    r"\b(?:until|till|unless|before|after|once)\b(?:(?!\b(?:or|and|for)\b)[^,.;:])*", re.IGNORECASE
)
_WHICH_VISIT = re.compile(
    r"\b(first|second|third|another|other|next|final|last|also)\b", re.IGNORECASE
)


@dataclass(frozen=True, eq=False)
class _Limit:
    """What one sentence allows: until when, and how much."""

    line: Line
    sentence: str
    clause: str
    start: int  # where the words with the amounts begin in the line
    time: Optional[Quantity] = None
    weight: Optional[Quantity] = None
    counts_from_a_visit: bool = False
    holds_only_sometimes: bool = False

    def differs_from(self, other: _Limit) -> bool:
        return self._differs_in(Measure.time, other) or self._differs_in(Measure.weight, other)

    def is_a_stage_before(self, other: _Limit) -> bool:
        """ "Nothing for 2 weeks", then "up to 10 lb for 6 weeks"."""
        if not (self.weight or self._is_a_ban) or _NAMES_THE_SAME_WEIGHT.search(self.sentence):
            return False
        if self.time is None or other.time is None or self.time.high >= other.time.high:
            return False
        if other.weight is None:
            both_name_a_stage = self.stage_rule is not None and other.stage_rule is not None
            return both_name_a_stage and self.stage_rule.begins_stricter_than(other.stage_rule)
        weight = self.weight.high if self.weight else 0
        return weight < other.weight.low

    def may_contradict(self, staged: _Limit) -> bool:
        """Also "You may drive after 5 weeks if you feel well", which can be a second start."""
        if self.stage_rule is None:
            return self.time is not None and not self._is_a_ban
        if self.holds_only_sometimes and self._is_a_ban:
            return False
        return self.stage_rule.contradicts(staged.stage_rule)

    @cached_property
    def _is_a_ban(self) -> bool:
        """Also below a dash that joins its words, as in "Week 1—No driving"."""
        rule = self.stage_rule.stage.rule if self.stage_rule else ""
        return bool(donts(self.sentence) or donts(rule))

    @cached_property
    def stage_rule(self) -> Optional[StageRule]:
        return read_stage_rule(self.clause, self.weight)

    def _differs_in(self, measure: Measure, other: _Limit) -> bool:
        own, its = self.amount(measure), other.amount(measure)
        return own is not None and its is not None and not own.overlaps(its)

    def amount(self, measure: Measure) -> Optional[Quantity]:
        return self.time if measure is Measure.time else self.weight

    def place_of(self, measure: Measure) -> Place:
        return _place(self.line, self.amount(measure), self.start)


class _Limits:
    """All limits on one subject. Each pair is compared, so what a pair needs is at hand."""

    def __init__(self, limits: Iterable[_Limit]) -> None:
        self._all = tuple(limits)
        self._by_sentence: dict[int, list[_Limit]] = {}
        for limit in self._all:
            self._by_sentence.setdefault(id(limit.sentence), []).append(limit)
        self._stages_for: dict[frozenset[Optional[Option]], NamedStages] = {}
        self._contradicted: dict[int, bool] = {}

    def __iter__(self) -> Iterator[_Limit]:
        return iter(self._all)

    def in_the_sentence_of(self, limit: _Limit) -> list[_Limit]:
        """Not those of another line that says the same."""
        return self._by_sentence[id(limit.sentence)]

    @cached_property
    def stages(self) -> NamedStages:
        return NamedStages(limit.stage_rule.stage for limit in self._all if limit.stage_rule)

    def stages_for(self, options: frozenset[Optional[Option]]) -> NamedStages:
        """Those that hold for all patients with one of the options."""
        if options not in self._stages_for:
            named = [
                each for each in self._all if each.stage_rule and not each.holds_only_sometimes
            ]
            self._stages_for[options] = NamedStages(
                limit.stage_rule.stage for limit in named if limit.line.statement.option in options
            )
        return self._stages_for[options]

    def may_contradict(self, staged: _Limit) -> bool:
        if id(staged) not in self._contradicted:
            self._contradicted[id(staged)] = any(each.may_contradict(staged) for each in self._all)
        return self._contradicted[id(staged)]


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for subject, name in _COMPARED.items():
        limits = _Limits(limit for line in guide.lines for limit in _limits_on(subject, line))
        yield from _conflict(subject, name, limits, guide)
        yield from _opposite_stages(subject, name, limits, guide)
    yield from _different_fevers(guide)


def _conflict(
    subject: Subject, name: str, limits: _Limits, guide: CheckedGuide
) -> Iterator[Problem]:
    clashing: list[_Limit] = []
    measures: set[Measure] = set()
    for one, other in combinations(limits, 2):
        if subject is Subject.visit and not _date_the_same_visit(one, other):
            continue
        if _sentences_clash(one, other, limits):
            clashing += [one, other]
            measures |= {m for m in (Measure.time, Measure.weight) if one._differs_in(m, other)}
    if not clashing:
        return
    measure = Measure.time if Measure.time in measures else Measure.weight
    found = [limit for limit in limits if limit in clashing and limit.amount(measure)]
    given = [(limit.amount(measure), limit.place_of(measure)) for limit in found]
    yield _problem(
        subject,
        f"different {'times' if measure is Measure.time else 'weights'} for {name}",
        given,
        None if _gives_choices(found) else boxes_for_one_answer([place for _, place in given]),
        guide,
    )


def _opposite_stages(
    subject: Subject, name: str, limits: _Limits, guide: CheckedGuide
) -> Iterator[Problem]:
    """Rules that can't both hold in one week, though their numbers fit together."""
    clashing = [
        limit
        for one, other in combinations(limits, 2)
        if _rule_each_other_out(one, other, limits) and not _sentences_clash(one, other, limits)
        for limit in (one, other)
    ]
    if clashing:
        given = [
            (limit.time, limit.place_of(Measure.time)) for limit in limits if limit in clashing
        ]
        difference = f"different rules for {name} at the same time"
        yield _problem(subject, difference, given, None, guide)


def _rule_each_other_out(one: _Limit, other: _Limit, limits: _Limits) -> bool:
    if one.holds_only_sometimes or other.holds_only_sometimes:
        return False
    if one.stage_rule is None or other.stage_rule is None:
        return False
    options = {one.line.statement.option, other.line.statement.option} - {None}
    have_the_same_readers = len(options) < 2
    return have_the_same_readers and rule_each_other_out(
        one.stage_rule, other.stage_rule, limits.stages
    )


def _sentences_clash(one: _Limit, other: _Limit, limits: _Limits) -> bool:
    if one.holds_only_sometimes or other.holds_only_sometimes:
        return False
    if _are_for_different_stages(one, other, limits):
        return False
    if one.sentence is other.sentence and one.line is other.line:
        return _clauses_clash(one, other)
    if one.is_a_stage_before(other) or other.is_a_stage_before(one):
        return False
    return all(
        a.differs_from(b)
        for a in limits.in_the_sentence_of(one)
        for b in limits.in_the_sentence_of(other)
    )


def _are_for_different_stages(one: _Limit, other: _Limit, limits: _Limits) -> bool:
    if one.stage_rule is None or other.stage_rule is None:
        return False
    if limits.may_contradict(one) or limits.may_contradict(other):
        return False
    # Patients who read both lines read these too.
    options = frozenset({None, one.line.statement.option, other.line.statement.option})
    return follow_each_other(one.stage_rule, other.stage_rule, limits.stages_for(options))


def _gives_choices(limits: list[_Limit]) -> bool:
    """Whether one sentence gives each kind of patient an amount, so that none is right for all."""
    return any(
        one.sentence is other.sentence and _GIVES_CHOICES.search(one.sentence)
        for one, other in combinations(limits, 2)
    )


def _date_the_same_visit(one: _Limit, other: _Limit) -> bool:
    count_from_the_same = one.counts_from_a_visit == other.counts_from_a_visit
    return count_from_the_same and _which_visit(one) == _which_visit(other)


def _which_visit(limit: _Limit) -> str:
    match = _WHICH_VISIT.search(limit.sentence)
    return match[0].lower() if match else ""


def _clauses_clash(one: _Limit, other: _Limit) -> bool:
    """ "You may shower after 24 hours, but keep the cuts dry for 2 days"."""
    return (
        one.clause is not other.clause
        and one.differs_from(other)
        and not _GIVES_CHOICES.search(one.sentence)
    )


def _limits_on(subject: Subject, line: Line) -> Iterator[_Limit]:
    if line.level is not ActionLevel.none:
        return
    for sentence, next_sentence in zip(line.sentences, [*line.sentences[1:], ""]):
        unlabelled = without_labels(sentence, _NAMED_AFTER_A_LABEL, next_sentence)
        if subject is Subject.visit:
            unlabelled = _UP_TO_SOMETHING.sub(_without_an_undated_visit, unlabelled)
        if not _is_about(subject, unlabelled):
            continue
        limits = []
        for clause, part in _parts_with_one_time(unlabelled):
            if not _is_about(subject, part if _is_about_several(clause) else clause):
                continue
            amounts = quantities(part)
            times = [q for q in amounts if _may_count_from_surgery(q, part)]
            time = times[0] if times else _no_wait(part)
            weight = next((q for q in amounts if q.measure is Measure.weight), None)
            if time or weight:
                start = line.text.index(sentence) + _start_of([unlabelled, clause, part])
                from_a_visit = time is not None and _counts_from_a_visit(time, part)
                limits.append(_Limit(line, sentence, clause, start, time, weight, from_a_visit))
        # "6 weeks if you had a total knee replacement, 3 weeks if partial" covers every patient.
        holds_only_sometimes = len(limits) == 1 and _ONLY_SOMETIMES.search(sentence) is not None
        for limit in limits:
            yield replace(limit, holds_only_sometimes=holds_only_sometimes)


def _without_an_undated_visit(part: re.Match[str]) -> str:
    """Blank out "until you see your surgeon", but not "until your 6-week visit".

    The first one only says how long another limit lasts. The length stays the same, so that
    positions hold. In "3 weeks after your visit", the visit says what the time counts from.
    """
    times = [amount for amount in quantities(part.string) if amount.is_time_limit]
    has_a_time = any(part.start() <= time.end + 1 and time.start < part.end() for time in times)
    is_undated_visit = mentions(Subject.visit, part[0]) and not has_a_time
    return " " * len(part[0]) if is_undated_visit else part[0]


def _start_of(nested: list[str]) -> int:
    """Where the last text begins in the first one. Each is a part of the one before it."""
    return sum(outer.index(inner) for outer, inner in zip(nested, nested[1:]))


def _place(line: Line, amount: Quantity, start: int = 0) -> Place:
    return Place(line.statement, start + amount.start, start + amount.end, _BOX_FOR[amount.measure])


def _may_count_from_surgery(amount: Quantity, text: str) -> bool:
    return amount.is_time_limit and not _AFTER_SOMETHING_ELSE.search(text[amount.end :])


def _counts_from_a_visit(time: Quantity, text: str) -> bool:
    return _COUNTS_FROM_A_VISIT.match(text[time.end :]) is not None


def _is_about_several(clause: str) -> bool:
    return sum(mentions(subject, clause) for subject in _COMPARED) > 1


def _no_wait(text: str) -> Optional[Quantity]:
    """ "You can climb stairs right away" is a time too: none at all."""
    match = _AT_ONCE.search(text)
    return match and Quantity(Measure.time, 0, 0, match[0], *match.span())


def _is_about(subject: Subject, text: str) -> bool:
    subjects = subjects_in(text)
    if subject is Subject.work:  # a desk job counts, a physical one has its own limit
        return bool(subjects & {Subject.work, Subject.desk_work}) and (
            Subject.physical_work not in subjects
        )
    if subject is Subject.bandage:  # not "keep the bandage dry" or "change the bandage"
        return Subject.bandage in subjects and not (
            Subject.getting_wet in subjects or _CHANGES_IT.search(text)
        )
    if subject is Subject.visit:  # a visit to take out stitches can be one of two
        return Subject.visit in subjects and Subject.stitches not in subjects
    return subject in subjects


def _parts_with_one_time(sentence: str) -> list[tuple[str, str]]:
    """Each clause with its parts, split so that every time is beside its subject.

    "Don't shower for 2 days or take a bath for 2 weeks" has two parts.
    """
    return [(clause, part) for clause in _clauses_of(sentence) for part in _parts_of(clause)]


def _clauses_of(sentence: str) -> Iterator[str]:
    start = 0
    cuts = list(_CLAUSE_BREAK.finditer(sentence))
    ends = [cut.start() for cut in cuts[1:]] + [len(sentence)]
    for cut, end in zip(cuts, ends):
        before, after = sentence[start : cut.start()], sentence[cut.end() : end]
        is_beside_its_time = cut["dash"] and (
            _is_in_an_amount(cut) or _is_a_rule_and_its_time(before, after)
        )
        takes_back_a_part = (cut["dash"] or cut["but"]) and _begins_later_in_part(before, after)
        opens_an_aside = cut["dash"] and _is_a_time_behind_a_dash(sentence[end:])
        if not (is_beside_its_time or takes_back_a_part or opens_an_aside):
            yield before
            start = cut.end()
    yield sentence[start:]


def _is_in_an_amount(cut: re.Match[str]) -> bool:
    """ "Do not drive for 2 – 3 weeks"."""
    amounts = quantities(cut.string)
    return any(amount.start < cut.start() and cut.end() < amount.end for amount in amounts)


def _is_a_rule_and_its_time(before: str, after: str) -> bool:
    """ "Weeks 1 to 5 – Do not drive" and "No driving – 5 weeks, then ask us"."""
    return is_only_a_time(before) or (_opens_with_a_time(after) and not _gives_a_time(before))


def _gives_a_time(text: str) -> bool:
    return any(amount.is_time_limit for amount in quantities(text)) or bool(vague_lengths(text))


def _opens_with_a_time(text: str) -> bool:
    first_part, *_ = _GOES_ON.split(text)
    return is_only_a_time(first_part)


def _is_a_time_behind_a_dash(rest: str) -> bool:
    """ " – for 6 weeks.", behind "Wear the sling – day and night"."""
    dash = _CLAUSE_BREAK.match(rest)
    return dash is not None and dash["dash"] is not None and _opens_with_a_time(rest[dash.end() :])


def _begins_later_in_part(before: str, after: str) -> bool:
    """ "You may drive, but not on highways 5 weeks after surgery" gives driving a first day."""
    is_a_bare_permission = allows_an_activity(before) and not quantities(before)
    has_its_time_at_the_end = stage_since_surgery(after) is not None
    return is_a_bare_permission and has_its_time_at_the_end and only_takes_back_a_part(after)


def _parts_of(clause: str) -> list[str]:
    times = [quantity for quantity in quantities(clause) if quantity.is_time_limit]
    subjects = [place for subject in _COMPARED for place in places_of(subject, clause)]
    if len(times) < 2 or not subjects:
        return [clause]
    if times[0].start < min(subjects):  # "For 2 days don't shower, for 2 weeks don't swim"
        cuts = [0, *(time.start for time in times[1:]), len(clause)]
    else:
        cuts = [0, *(time.end for time in times[:-1]), len(clause)]
    return [clause[start:end] for start, end in zip(cuts, cuts[1:])]


def _different_fevers(guide: CheckedGuide) -> Iterator[Problem]:
    found = [
        (line, [q for q in line.quantities if q.measure is Measure.temperature])
        for line in guide.lines
        if line.level is not ActionLevel.normal and mentions(Subject.fever, line.text)
    ]
    found = [(line, amounts) for line, amounts in found if amounts]
    clashing = [
        (line, amounts)
        for line, amounts in found
        if any(not any(a.overlaps(b) for a in amounts for b in others) for _, others in found)
    ]
    if clashing:
        given = [(amount, _place(line, amount)) for line, amounts in clashing for amount in amounts]
        yield _problem(
            Subject.fever,
            "different temperatures for a fever",
            given,
            boxes_for_one_answer([place for _, place in given]),
            guide,
        )


def _problem(
    subject: Subject,
    difference: str,
    given: list[tuple[Quantity, Place]],
    fill_in: Optional[FillIn],
    guide: CheckedGuide,
) -> Problem:
    amounts = [amount for amount, _ in given]
    statements = tuple(dict.fromkeys(place.line for _, place in given))
    said = {(amount.low, amount.high): f"“{amount.words}”" for amount in reversed(amounts)}
    in_order = list(dict.fromkeys(said[amount.low, amount.high] for amount in amounts))
    opening = "This line gives" if len(statements) == 1 else f"{len(statements)} lines give"
    return Problem(
        key=key_for(
            Kind.contradiction, subject, *(f"{low:g}-{high:g}" for low, high in sorted(said))
        ),
        kind=Kind.contradiction,
        message=f"{opening} {difference}: {' and '.join(in_order)}.",
        needs=(Need.one_answer,),
        lines=statements,
        passages=guide.passages_on([subject]),
        fill_in=fill_in,
        words=tuple(amount.words for amount in amounts),
    )
