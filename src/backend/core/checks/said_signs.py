"""The warning signs that a text names, one by one, and whether another text says each of them.

"Pain that is severe or doesn't get better" is two signs, so "call us if your pain is severe" says
only one of them. A line may be broader than a sign, never narrower: "pain in your leg" covers
cramping pain there, and "severe pain" doesn't cover pain that lasts. Neither does "a fever over
101 °F" cover any fever.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Iterator, NamedTuple, Optional

from core.checks.warning_signs import LOWEST_FEVER
from core.drafting.same_meaning import share_of_words
from core.quantities import Bound, Measure, quantities
from core.wording import content_words, sentences, straight_quotes


def _patterns(rows: str) -> dict[str, re.Pattern[str]]:
    names_and_words = (row.split(":", 1) for row in rows.strip().splitlines())
    return {
        name.strip(): re.compile(rf"\b(?:{words.strip()})(?!\w)", re.IGNORECASE)
        for name, words in names_and_words
    }


_SYMPTOMS = _patterns(r"""
    coughing up blood: cough\w* up\b(?: .*?\bblood\b)?|cough\w* .*?\bblood\b
    pain: pain\w*|hurt\w*|sore\w*|ach(?:e|es|ing)|tender\w*|cramp\w*|throb\w*|burn\w*
    swelling: swell\w*|swollen
    redness: red|redness|redder
    fever: fevers?|temp(?:erature)?|(?:^|you |you're )feel(?:ing)? hot
    warmth: warm\w*|hot(?:ter)?
    pus: pus
    ooze: ooz\w*|drainage|draining|discharge|fluid|leak\w*
    bleeding: bleed\w*|blood\w*|nosebleeds?
    chills: chills|shiver\w*|cold
    nausea: nausea\w*|nauseous|feel(?:ing|s)? sick|sick to your stomach|queasy
    vomiting: vomit\w*|(?:can't|cannot|can not) keep (?:\w+ ){1,2}down|thr[eo]w(?:ing|s)? up|being sick
    breathing: breath\w*|gasping|choking
    cough: cough\w*
    heartbeat: heart(?! (?:surg|doctor|nurse|clinic|team|operation))\w*|beat\w*|pulse|palpitations
    urinating: urin\w+|pee|peeing
    bloating: bloat\w*
    diarrhea: diarrh\w+|loose stools
    color: discolou?r\w*|colou?r|blue|pale
    numbness: numb\w*|tingl\w+|pins and needles
    fainting: faint\w*|pass(?:es|ed|ing)? out|dizz\w+|light-?headed\w*
    headache: headaches?
    eyesight: vision|floaters|(?:can't|cannot) see
    yellow: yellow\w*|jaundice
    bruise: bruis\w+
    bulge: bulg\w*|lumps?
    anything else: (?:other|any(?: other)?)\s+(?:\w+\s+){0,2}?(?:problems?|symptoms?|concerns?)(?! (?:of|with|in|from|when|\w+ing)\b)|(?:any|some)thing(?:'s| is| feels| seems)?(?: \w+)? wrong|(?:in|for|have) an(?:y|other)? (?:[\w-]+ )?emergency(?! (?:room|department))
""")
# "A fever or pain in your leg" is no fever in the leg.
_IN_NO_PLACE = frozenset({"fever", "chills", "nausea", "vomiting", "bloating", "diarrhea"}) | {
    "breathing",
    "bruise",
    "cough",
    "coughing up blood",
    "fainting",
    "heartbeat",
    "urinating",
    "anything else",
}
_PLACES = _patterns(r"""
    wound: wounds?|cuts?|incisions?|stitches|bandages?|dressings?|area(?! of)
    hernia: hernias?
    groin: groin|scrotum|testicles?|between your legs
    leg: legs?|calf|calves|thighs?|ankles?|foot|feet
    calf: calf|calves
    thigh: thighs?
    foot: ankles?|foot|feet
    belly: belly|abdom\w+|tummy|stomach
    chest: chests?
    shoulder: shoulders?|neck
    back: upper back|(?:your|lower) back
    knee: knees?
    hip: hips?
    arm: arms?|hands?|fingers?
    face: face|lips?|tongue|mouth|throat
    nose: nosebleeds?|nose
    eyes: eyes?
    genitals: vagina\w*|penis|sanitary (?:towels?|pads?)
    bottom: bottom|rectum
    stool: (?<!no )(?<!t )(?<!to )(?:stools?|poop?s?)|(?<=in your )bowel movements?
    gums: gums?
    ears: ears?
    breasts: breasts?(?!.?feed)|nipples?
""")
_KINDS = _patterns(r"""
    lasting: (?:doesn't|does not|don't|not|won't|isn't|aren't) (?:\w+ ){0,2}?(?:better|improv\w*|away|stop\w*)|still|keeps?(?! (?:\w+ ){1,2}down)|lasts?|continu\w+|persist\w*|ongoing|more than [\d ]+|\d+ hours after
    despite medicine: pain (?:medic\w+|pills?|killers?)|painkillers?|(?:medic\w+|pills) (?:do|does|is|are|will)(?:n't| not) (?:help|work|control)\w*|not (?:controlled|helped|relieved) by your \w+
    smelly: smell\w*(?: bad)?
    severe: sever\w+|(?:very )?bad|unbearable|intense|extreme
    heavy: lots|a lot|soak\w*|heav(?:y|ily)|more than (?:just )?a few
    little: a few
    worse: wors\w+(?: instead of better)?|increas\w+|more|bigger|larger
    sudden: sudden\w*
    unusual: unusual|strange
    fast: rac(?:es|ing)|fast
    slow: slow\w*
    skipping: skip\w*
    stuck: (?:used to )?go(?:es)? back(?: inside)?|no longer
""")
# One sort of a symptom. A line on "throbbing pain" doesn't say pain, nor "you feel hot" a fever.
_SORTS = {
    "pain": _patterns(r"""
    throbbing: throb\w*
    cramping: cramp\w*
    burning: burn\w*(?! when you)
    tender: tender\w*
"""),
    "fever": _patterns(r"""
    felt: feel(?:ing)? hot
"""),
}
_IS_NEW = re.compile(r"\bnew\b", re.IGNORECASE)

# "Swollen, warm or red – redness may be harder to see on brown skin"
_NOTE = re.compile(r"\s[–—-]\s.*$|\s*\([^)]*\)|,? even if\b.*$", re.DOTALL)
_ONLY_INFORMS = re.compile(
    r"\b(?:can|may) be (?:an? )?(?:signs?|harder|(?:more )?difficult)\b|\busually goes away\b",
    re.IGNORECASE,
)
_ASKS = re.compile(r"\b(?:if|when|call|tell|get)\b", re.IGNORECASE)
# "Symptoms of a blocked bowel, such as nausea"
_NAMES_ITS_EXAMPLES = re.compile(r"^.*\b(?:signs|symptoms) of\b[^,;]*,? such as\b", re.IGNORECASE)
# "If you take ibuprofen, stop and call us if you vomit blood" says nothing to the others.
_IS_FOR_SOME = re.compile(
    r"\W*(?:if|when|while) you(?:'re| are)? (?:tak(?:e|ing)|us(?:e|ing)|on)\b", re.IGNORECASE
)
_WHILE_DOING_IT = re.compile(  # "burning when you urinate"
    r"\bwhen you (?!have\b|feel\b|notice\b|get\b|see\b|are\b).*$", re.IGNORECASE
)
_JOINT = re.compile(
    r"\s*(?:(?P<adds>\b(?:(?P<relative>(?<!something )that|which)(?:'s|’s)?|and|but|because)(?!\w))|[,;:]"
    r"|\b(?:and/or|or(?! both\b)|if)\b)\s*",
    re.IGNORECASE,
)
_NAMES_NO_SIGN = content_words(
    "call phone contact right away immediately emergency room clinic hospital doctor nurse help"
    " medical care seek appointment urgent ask know feel look appear seem become usual usually"
    " normal problems trouble difficulty difficult signs symptoms warning people sometimes"
    " something still going goes coming comes gets getting starts please near surface skin able"
    " higher lower control enough new spots flecks streaks above below over under though expected"
    " notice office team surgeon surgery gp nhs night nights weekends"
)
# "Ask for an urgent appointment", "press on it for 10 minutes"
_TELLS_WHAT_TO_DO = re.compile(
    r"(?:please |so |then )*(?:call|phone|contact|tell|ask|go|get help|give us|see (?:a|your)|have"
    r" someone|do not|don't|take|keep|press|look|use)\b",
    re.IGNORECASE,
)
# "You vomit blood or have pain that doesn't get better": only the pain doesn't.
_HAS_ITS_OWN_VERB = re.compile(
    r"(?:you(?:'re| are)? )?(?:have|feel|get|notice|see)\b", re.IGNORECASE
)
_STREAKS = re.compile(r"\b(?:flecks?|streaks?)(?: of blood)?\b", re.IGNORECASE)
_LOSSES = frozenset({"bleeding", "vomiting", "diarrhea"})
_TOO_MUCH = frozenset({"severe", "heavy", "lasting"})
_A_FEVER = re.compile(r"\bfevers?\b", re.IGNORECASE)
_ROUNDING = 0.1  # °F. 38 °C is 100.4 °F
_ENOUGH = 0.5
_NEARLY_ALL = 0.7


@dataclass(frozen=True)
class Sign:
    text: str  # its words, as they stand
    symptoms: frozenset[str]
    places: frozenset[str]  # empty: anywhere
    kinds: frozenset[str]  # "severe" or "lasting". Empty: any
    lowest: Optional[float] = None  # the temperature a fever starts at, in °F. None: any
    is_any_fever: bool = False  # "a fever", also if the text says elsewhere what counts as one

    def covers(self, other: Sign) -> bool:
        """A line that asks for more than the other sign has, such as "severe", is narrower."""
        return (
            _is_the_same_symptom(self.symptoms, other.symptoms)
            and (not self.places or bool(self.places & other.places))
            and self._kinds_asked_for <= other._kinds_it_has
            and self._starts_as_low_as(other)
        )

    def _starts_as_low_as(self, other: Sign) -> bool:
        if self.lowest is None or (self.is_any_fever and other.lowest is None):
            return True
        return self.lowest <= (other.lowest or LOWEST_FEVER) + _ROUNDING

    @property
    def _kinds_asked_for(self) -> frozenset[str]:
        is_despite_medicine = "despite medicine" in self.kinds
        return self._kinds_of_a_loss - ({"lasting"} if is_despite_medicine else set())

    @property
    def _kinds_it_has(self) -> frozenset[str]:
        """Pain that medicine doesn't help is pain that lasts."""
        is_despite_medicine = "despite medicine" in self.kinds
        return self._kinds_of_a_loss | ({"lasting"} if is_despite_medicine else set())

    @property
    def _kinds_of_a_loss(self) -> frozenset[str]:
        """ "You keep throwing up" and "severe vomiting" are one sign. Lasting pain can be mild."""
        is_a_loss = self.symptoms <= _LOSSES and bool(self.kinds & _TOO_MUCH)
        return self.kinds - _TOO_MUCH | {"too much"} if is_a_loss else self.kinds


class _Part(NamedTuple):
    """What stands between two joints of a sentence."""

    words: Sign  # names no symptom if it only says more: "severe" in "severe or lasting pain"
    adds: bool  # it stands after "that" or "and", so it says more about what is before it
    is_relative: bool  # after "that", which starts no sign of its own


def signs_below(opening: str, text: str) -> list[Sign]:
    """The signs of a list's item. "If you still have:" above the list makes each a lasting one."""
    kinds = _words_in(opening).kinds
    return [replace(sign, kinds=sign.kinds | kinds) for sign in signs_in(text)]


def says(line: str, sign: Sign) -> bool:
    if any(each.covers(sign) for each in signs_in(line)):
        return True
    has_a_name = sign.symptoms <= _SYMPTOMS.keys()
    return not has_a_name and share_of_words(sign.text, line) >= _NEARLY_ALL


@lru_cache(maxsize=4096)
def signs_in(text: str) -> tuple[Sign, ...]:
    found = (
        _with_its_temperature(sign, sentence, text)
        for sentence in sentences(text)
        for sign in _signs_without_notes(sentence)
    )
    by_meaning: dict[Sign, Sign] = {}
    for sign in found:
        by_meaning.setdefault(replace(sign, text=""), sign)
    return tuple(by_meaning.values())


def _signs_without_notes(sentence: str) -> list[Sign]:
    plain = " ".join(_NOTE.sub("", sentence).split())
    if _only_informs(plain) or is_for_some(plain):
        return []
    return _signs_in_a_sentence(_NAMES_ITS_EXAMPLES.sub("", plain))


def is_for_some(sentence: str) -> bool:
    return _IS_FOR_SOME.match(straight_quotes(sentence)) is not None


def _with_its_temperature(sign: Sign, sentence: str, text: str) -> Sign:
    """The number can be in a note, "a fever (over 101 °F)", or in a sentence of its own."""
    if sign.symptoms != {"fever"} or "felt" in sign.kinds:
        return sign
    in_the_sentence = _lowest_temperature(sentence)
    return replace(
        sign,
        lowest=in_the_sentence or _lowest_temperature(text),
        is_any_fever=in_the_sentence is None and _A_FEVER.search(sentence) is not None,
    )


def _lowest_temperature(text: str) -> Optional[float]:
    degrees = (each for each in quantities(text) if each.measure is Measure.temperature)
    return min((each.low for each in degrees if each.bound is not Bound.at_most), default=None)


def _only_informs(sentence: str) -> bool:
    return _ONLY_INFORMS.search(sentence) is not None and _ASKS.search(sentence) is None


def _is_the_same_symptom(said: frozenset[str], asked: frozenset[str]) -> bool:
    if asked <= _SYMPTOMS.keys():
        return said == asked
    return len(said & asked) >= _ENOUGH * len(asked)


def _signs_in_a_sentence(sentence: str) -> list[Sign]:
    signs: list[Sign] = []
    latest: list[Sign] = []  # what "or doesn't get better" says more about
    waiting: list[Sign] = []  # "severe" in "severe or lasting pain"
    for part in _parts(sentence):
        words = part.words
        is_about_the_latest = bool(latest) and not waiting and _says_more(part, latest)
        if words.symptoms and not is_about_the_latest:
            latest = [words, *(_instead(words, each, sentence) for each in waiting)]
            signs, waiting = signs + latest, []
        elif not signs or _comes_before_its_symptom(words, sentence):
            waiting.append(words)
        elif part.adds:
            changed = _last_without_a_kind(signs, latest) or latest
            latest = [_and(sign, words, sentence) for sign in changed]
            signs = [sign for sign in signs if sign not in changed] + latest
        else:
            latest = [replace(_instead(sign, words, ""), text=words.text) for sign in latest]
            signs = signs + latest
    return _while_doing_it(sentence, _with_places(signs))


def _says_more(part: _Part, latest: list[Sign]) -> bool:
    """ "Pain that hurts", or "bleeding that ruins your shirt": no new symptom that we know."""
    symptoms = part.words.symptoms
    names_nothing_new = part.is_relative and not symptoms & _SYMPTOMS.keys()
    return part.adds and (names_nothing_new or any(symptoms <= each.symptoms for each in latest))


def _comes_before_its_symptom(words: Sign, sentence: str) -> bool:
    """ "Severe" in "redness or severe or sudden pain", unlike "worse" in "pain that gets worse"."""
    is_one_word = " " not in words.text
    return is_one_word and re.search(rf"\b{re.escape(words.text)},? or\b", sentence) is not None


def _parts(sentence: str) -> Iterator[_Part]:
    start, adds, is_relative = 0, False, False
    for joint in [*_JOINT.finditer(sentence), None]:
        end = joint.start() if joint else len(sentence)
        words = _words_in(sentence[start:end])
        if _is_about_a_sign(words):
            yield _Part(words, adds, is_relative)
        if joint:
            start = joint.end()
            adds, is_relative = joint["adds"] is not None, joint["relative"] is not None


def _is_about_a_sign(words: Sign) -> bool:
    if _TELLS_WHAT_TO_DO.match(words.text) and not words.symptoms & _SYMPTOMS.keys():
        return False
    return bool(words.symptoms or words.places or words.kinds or _IS_NEW.search(words.text))


def _words_in(text: str) -> Sign:
    plain = straight_quotes(text)
    rest, kinds = _taken_out(_KINDS, _STREAKS.sub(" ", plain))
    _, symptoms = _taken_out(_SYMPTOMS, rest)
    if "pus" in symptoms:
        symptoms -= {"ooze"}  # "pus is oozing"
    without_places, places = _taken_out(_PLACES, rest)
    unknown = content_words(without_places) - _NAMES_NO_SIGN
    sorts = (_taken_out(_SORTS.get(symptom, {}), rest)[1] for symptom in symptoms)
    return Sign(text.strip(" ."), symptoms or unknown, places, kinds.union(*sorts))


def _taken_out(patterns: dict[str, re.Pattern[str]], text: str) -> tuple[str, frozenset[str]]:
    found = set()
    for name, words in patterns.items():
        text, count = words.subn(" ", text)
        if count:
            found.add(name)
    return text, frozenset(found)


def _last_without_a_kind(signs: list[Sign], latest: list[Sign]) -> list[Sign]:
    """What "that gets worse" is about in "swelling in your belly, or pain in your leg that"."""
    found: list[Sign] = []
    for sign in reversed(signs):
        is_earlier = sign not in latest
        is_elsewhere = is_earlier and sign.places and sign.places != signs[-1].places
        is_in_another_clause = is_earlier and any(map(_has_its_own_verb, found))
        if sign.kinds or is_elsewhere or is_in_another_clause:
            break
        found.append(sign)
    return found[::-1]


def _has_its_own_verb(sign: Sign) -> bool:
    return _HAS_ITS_OWN_VERB.match(straight_quotes(sign.text)) is not None


def _and(sign: Sign, more: Sign, sentence: str) -> Sign:
    """ "Pain that is severe"."""
    return replace(
        sign,
        text=_from_to(sign.text, more.text, sentence) or sign.text,
        places=sign.places | more.places,
        kinds=sign.kinds | more.kinds,
    )


def _instead(sign: Sign, other: Sign, sentence: str) -> Sign:
    """ "Severe pain" for "severe" in "severe or lasting pain"."""
    has_its_own_kinds = other.kinds or _IS_NEW.search(other.text)
    return replace(
        sign,
        text=_from_to(other.text, sign.text, sentence) or sign.text,
        places=other.places or sign.places,
        kinds=other.kinds if has_its_own_kinds else sign.kinds,
    )


def _from_to(first: str, last: str, sentence: str) -> str:
    start, end = sentence.find(first), sentence.find(last)
    has_both_in_order = 0 <= start < end
    return sentence[start : end + len(last)] if has_both_in_order else ""


def _with_places(signs: list[Sign]) -> list[Sign]:
    """ "Pain or swelling in your leg" is pain in the leg too."""
    placed = [
        replace(sign, places=sign.places or _place_beside(index, signs))
        for index, sign in enumerate(signs)
    ]
    return [
        replace(sign, places=frozenset()) if sign.symptoms & _IN_NO_PLACE else sign
        for sign in placed
    ]


def _place_beside(index: int, signs: list[Sign]) -> frozenset[str]:
    after_then_before = [*signs[index + 1 :], *reversed(signs[:index])]
    return next((sign.places for sign in after_then_before if sign.places), frozenset())


def _while_doing_it(sentence: str, signs: list[Sign]) -> list[Sign]:
    condition = _WHILE_DOING_IT.search(straight_quotes(sentence))
    doing = _words_in(condition[0]).symptoms & _SYMPTOMS.keys() if condition else frozenset()
    return [replace(sign, symptoms=sign.symptoms | doing) for sign in signs]
