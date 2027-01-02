"""The words that show what a line is about, whatever topic it is filed under."""

from __future__ import annotations

import re
from enum import StrEnum, auto
from functools import lru_cache

from core.introductions import words_it_is_about
from core.wording import straight_quotes
from db.models import Topic


class Subject(StrEnum):
    getting_wet = auto()
    bathing = auto()
    driving = auto()
    lifting = auto()
    stairs = auto()
    strenuous = auto()
    crossing_legs = auto()
    kneeling = auto()
    moving = auto()
    desk_work = auto()
    physical_work = auto()
    work = auto()
    eating = auto()
    drinking = auto()
    alcohol = auto()
    smoking = auto()
    flying = auto()
    visit = auto()
    stitches = auto()
    sling = auto()
    stockings = auto()
    walking_aid = auto()
    company = auto()
    dental_work = auto()
    sex = auto()
    bandage = auto()
    pain = auto()
    worse_pain = auto()
    nausea = auto()
    bleeding = auto()
    fever = auto()
    infection = auto()
    breathing = auto()
    chest_pain = auto()
    leg = auto()
    blood_clot = auto()
    self_harm = auto()


TOPIC_OF: dict[Subject, Topic] = {
    Subject.getting_wet: Topic.showering,
    Subject.bathing: Topic.showering,
    Subject.driving: Topic.driving,
    Subject.lifting: Topic.lifting,
    Subject.stairs: Topic.activity,
    Subject.strenuous: Topic.activity,
    Subject.crossing_legs: Topic.activity,
    Subject.kneeling: Topic.activity,
    Subject.moving: Topic.activity,
    Subject.desk_work: Topic.work,
    Subject.physical_work: Topic.work,
    Subject.work: Topic.work,
    Subject.eating: Topic.food,
    Subject.drinking: Topic.food,
    Subject.visit: Topic.follow_up,
    Subject.pain: Topic.pain,
    Subject.worse_pain: Topic.pain,
    Subject.nausea: Topic.nausea,
    Subject.bleeding: Topic.bleeding,
    Subject.fever: Topic.infection,
    Subject.infection: Topic.infection,
    Subject.breathing: Topic.clot_signs,
    Subject.chest_pain: Topic.clot_signs,
    Subject.leg: Topic.clot_signs,
    Subject.blood_clot: Topic.clot_signs,
}


def subjects_of_topic(topic: Topic) -> frozenset[Subject]:
    return frozenset(subject for subject, its_topic in TOPIC_OF.items() if its_topic is topic)


def _near(one: str, other: str, words_between: int, *, across_commas: bool = True) -> str:
    """Two things in either order, a few words apart in one sentence."""
    # An apostrophe fits both a word and a space. "++" and "*+" keep what they read, or a row of them
    # would be read in every possible way. Only the last word may stop early: "chest 'n'tight".
    space = r"[^\w.;:!]++" if across_commas else r"[^\w.;:!,]++"
    word = rf"\w[\w'°]*+{space}"
    gap = rf"{space}(?:{word}){{0,{words_between - 1}}}(?:{word}|\w[\w'°]*['°])?"
    return rf"\b(?:{one})\b{gap}(?:{other})\b|\b(?:{other})\b{gap}(?:{one})\b"


_LEG = r"legs?|calf|calves|thighs?|ankles?"
_HURTS = (
    r"pain\w*|hurt\w*|sore\w*|ach\w+|tender\w*|cramp\w*|throb\w*|swell\w*|swollen|puffy|red|redness"
    r"|warm\w*|hot"
)
_CHEST_HURTS = r"pains?|pressure|tight\w*|hurts?|discomfort|heavy|heaviness"
_JOB = r"(?:jobs?|work)"
_PHYSICAL = r"(?:physical|manual|heavy|active|labor|lifting|standing|on your feet)"

_KEPT_DOWN = (
    r"\bkeep(?:ing)? (?:\w+ ){0,2}"
    r"(?:foods?|fluids?|liquids?|water|anything|it|them|pills?|medicines?)(?: \w+){0,3} down\b"
)
_DRAINING = r"leak\w*|drain\w*|ooz\w*|build\w*|pink|yellow|bloody|cloudy|green|thick"
# "Your calf is red" is a sign of a clot, and "the cut on your leg is red" of an infection.
_RED_LEG = (
    r"(?:^|(?<=[.;:,\n]))(?![^.;:,\n]*\b(?:cuts?|wounds?|incisions?)\b)"
    r"(?=[^.;:,\n]*\bred(?:ness)?\b)[^.;:,\n]*\b(?:calf|calves|legs?)\b[^.;:,\n]*"
)

_GOES_BACK = r"(?:return|(?:go|get|come) back)"
# "Return to your office" is about the patient's work.
CARE = (
    r"(?:(?!work\b|school\b)[\w'-]+ ){0,3}"
    r"(?:clinic|(?<!your )office(?! (?:work|jobs?)\b)|hospital|surgeon|doctor|physician|nurse"
    r"|(?:medical|health|surgery|surgical|spine) center|\w+ology|orthop\w+)"
)

# "Take only sponge baths" rules out showers and baths. "Take sponge baths" is about neither.
_ONLY = ("only ", "only a ", "only take ", "only take a ")
ONLY_SPONGE_BATHS = r"(?:\bonly (?:take )?(?:a )?sponge baths?\b|\bsponge baths? only\b)"
_OTHER_SPONGE_BATHS = rf"{''.join(rf'(?<!{only})' for only in _ONLY)}\bsponge baths?\b(?! only\b)"

# Uses of a word that say nothing about the subject. "Have someone drive you home" doesn't say
# when the patient may drive.
_OTHER_MEANINGS: dict[Subject, str] = {
    Subject.worse_pain: "|".join(
        [
            _near(_LEG, _HURTS, 6, across_commas=False),
            _near(r"chest", _CHEST_HURTS, 4, across_commas=False),
        ]
    ),
    Subject.driving: (
        r"\b(?:drives?|driving) (?:you|yourself|your(?! (?:own )?(?:car|truck|van|vehicle)\b))\b"
        r"|\b(?:someone|somebody|friend|relative|family member|adult)(?: else)?"
        r" (?:\w+ ){0,2}(?:to )?drives?\b"
    ),
    Subject.work: (
        r"\b(?:they|it|pills?|medicines?|medications?|drugs?|this|that|which)"
        r"(?: (?:do|does|is|are|may|will))?(?: not|n't)?(?: stops?)? work(?:s|ing)?\b"
        r"|\b(?:blood|dental|lab|paper|yard|house) ?work\b"
        r"|\bwork(?:s|ing)? (?:with|on|best|well|up|your way)\b|\bwork ?days?\b"
    ),
    Subject.lifting: (
        r"\blift(?:ing)? (?:your|the|a|one|both) (?:\w+ )?"
        r"(?:legs?|arms?|heads?|foot|feet|knees?|hips?|chin)\b"
        rf"|\b{_JOB}\b[^.;]{{0,30}}\b(?:heavy )?lifting\b"
        r"|\bpick(?:ing)? up (?:\w+ ){0,3}"
        r"(?:prescriptions?|medicines?|medications?|meds|pills|refills?)\b"
        r"|\bcarry(?:ing)? (?:\w+ ){0,2}(?:phone|list|card|papers)\b"
        r"|\blift(?:ing)? (?:\w+ ){0,2}(?:bandage|dressing|tape|corners?|edges?)\b"
        r"|\b(?:los(?:e|es|ing)|gain(?:s|ing)?|weighs?) (?:\w+ ){0,3}\d+ ?(?:pounds?|lbs?)\b"
    ),
    Subject.eating: (
        r"\b(?:with|without|after|before|between) (?:food|meals?|eating)\b"
        rf"|{_KEPT_DOWN}"
    ),
    Subject.drinking: rf"{_KEPT_DOWN}|{_near('fluids?|liquids?', _DRAINING, 6)}",
    Subject.infection: _RED_LEG,
    Subject.fever: r"\b(?:room|water|warm|cool) temperature\b|\btemperature of the water\b",
    Subject.strenuous: (
        r"\brun(?:s|ning)? (?:out|low|(?:a|the) \w+|(?:cool|warm) water)\b|\bwater run\b"
    ),
    Subject.moving: (
        r"\bwalk-?in\b|\b(?:the|your) rest\b|\brest of\b|\brest (?:it|them|your \w+) on\b"
    ),
    Subject.visit: (
        r"\bvisit (?:the|an|your nearest) (?:emergency|er)\b"
        r"|\btherapy (?:visit|appointment)s?\b|\bvisit (?:our|the) (?:website|portal)\b"
        r"|\b(?!you )\w+ (?:may|might|can|could|will) come back\b"
        r"|\b(?:you (?:may|can)|(?:may|can) I|people|patients|(?:ok(?:ay)?|fine|safe|able) to)"
        rf" {_GOES_BACK} to (?:the|an) office\b"
    ),
    Subject.getting_wet: (
        r"\bwash(?:ing)? (?:your |the )?(?:hands?|clothes|sheets)\b"
        r"|\b(?:except|off)(?: only)? to wash\b"
    ),
    Subject.bathing: _OTHER_SPONGE_BATHS,
}

_PATTERNS: dict[Subject, str] = {
    Subject.getting_wet: (
        r"\bshower\w*|\bwash(?:es|ing)?\b|\b(?:get|gets|getting)\b[^.;]{0,30}\bwet\b"
        r"|\b(?:keep|keeping|leave|stay|stays|remain)\b[^.;]{0,40}\bdry\b"
        rf"|{ONLY_SPONGE_BATHS}"
    ),
    Subject.bathing: (
        r"\bbath(?:s|e|es|ing|tubs?)?\b|\b(?:hot )?tubs?\b|\bpools?\b|\bsw(?:im|ims|imming|am)\b"
        r"|\bsoak(?:ing)? in\b|\bunder ?water\b|\blakes?\b|\boceans?\b"
    ),
    Subject.driving: r"\bdriv(?:e|es|ing)\b|\bbehind the wheel\b",
    Subject.lifting: (
        r"\blift(?:s|ing)?\b|\bcarry(?:ing)?\b|\bpick(?:ing)? up\b|\bheavier than\b"
        r"|\b(?:heavy|light) (?:objects?|things|items|loads?|bags|boxes)\b"
        r"|\b(?:any|no)thing heavy\b"
        r"|\b\w+[ -]?(?:pounds?|lbs?)\b"  # "keep bags under 20 pounds"
    ),
    Subject.stairs: r"\bstairs?\b|\bstaircase\b|\bstairway\b",
    Subject.strenuous: (
        r"\bstrenuous\b|\bvigorous\b|\bsports?\b|\bgym\b|\bjog(?:ging)?\b|\brun(?:ning)?\b"
        r"|\bwork(?:ing)? ?outs?\b|\bweight ?lifting\b|\bhard exercise\b|\bexercis(?:e|ing) hard\b"
    ),
    Subject.crossing_legs: (
        r"\bcross(?:ing|ed)? (?:your |the )?(?:legs?|ankles?)\b|\blegs? crossed\b"
    ),
    Subject.kneeling: r"\bkneel(?:ing)?\b",
    Subject.moving: (
        r"\bwalk(?:s|ing)?\b|\bexercis(?:e|es|ing)\b|\bactive\b|\bactivit(?:y|ies)\b"
        r"|\bmov(?:e|ing) around\b|\bkeep moving\b|\bget up\b|\brest\b"
    ),
    Subject.desk_work: (
        rf"\b(?:desk|office|computer) {_JOB}\b|\b{_JOB} at a desk\b|\b(?:your|a) desk\b"
    ),
    Subject.physical_work: (rf"\b{_PHYSICAL} {_JOB}\b|\b{_JOB}\b[^.;]{{0,40}}\b{_PHYSICAL}\b"),
    Subject.work: r"\bwork\b|\bjobs?\b|\bschool\b",
    Subject.eating: (
        r"\beat(?:s|ing)?\b|\bfoods?\b|\bmeals?\b|\bdiets?\b|\bsnacks?\b|\bcrackers\b|\bsoup\b"
    ),
    Subject.drinking: (
        r"\bfluids?\b|\bliquids?\b|\bdrink(?:ing)?\b(?! alcohol)(?=[^.;]{0,30}\bwater\b)"
    ),
    Subject.alcohol: r"\balcohol\w*\b|\bbeer\b|\bwine\b|\bliquor\b",
    Subject.smoking: r"\bsmok(?:e|ing)\b|\bvap(?:e|ing)\b|\btobacco\b|\bcigarettes?\b|\bnicotine\b",
    Subject.flying: r"\bfly(?:ing)?\b|\bflights?\b|\bair travel\b|\b(?:air)?planes?\b",
    Subject.visit: (
        r"\bfollow[- ]?up\b|\bappointments?\b|\bvisits?\b|\bcheck-?ups?\b"
        r"|\bpost-?op (?:visit|check)"
        r"|\bsee (?:us|you|dr|(?:your|the) (?:surgeon|doctor))\b|\bcome back\b"
        rf"|\b{_GOES_BACK} to (?:see|(?:have|get) (?:your|the)|be seen|{CARE})\b"
    ),
    Subject.stitches: r"\bstitch(?:es)?\b|\bstaples?\b|\bsutures?\b",
    Subject.sling: r"\bslings?\b|\bbraces?\b|\bsplints?\b",
    Subject.stockings: r"\bstockings?\b|\bcompression socks?\b|\bted hose\b",
    Subject.walking_aid: r"\bwalkers?\b|\bcrutch(?:es)?\b|\bcanes?\b",
    Subject.company: r"\b(?:stay|be|is) with you\b",
    Subject.dental_work: r"\bdent(?:al|ists?)\b|\b(?:teeth|tooth) cleaning\b",
    Subject.sex: r"\bsex(?:ual)?\b|\bintercourse\b",
    Subject.bandage: r"\bbandages?\b|\bdressings?\b|\bgauze\b",
    Subject.pain: r"\bpain\w*\b|\bsore\w*\b|\bhurts?\b|\bach(?:e|es|ing)\b",
    Subject.worse_pain: _near(
        r"pain\w*|hurts?|ache",
        r"worse\w*|severe\w*|bad|extreme|intense|strong\w*|sudden\w*|increas\w*|more|new|unbearable"
        r"|uncontrolled|sharp|not|\w+n't|never|lots?|control\w*|manage\w*|reliev\w*|better|away",
        5,
    ),
    Subject.nausea: (
        r"\bnause\w+\b|\bvomit\w*\b|\bthr(?:ow|ows|owing|ew) up\b|\bsick to your stomach\b"
        r"|\b(?:feel|feeling|be|being) sick\b|\bupset stomach\b|\bqueasy\b"
        rf"|{_KEPT_DOWN}|\b(?:food|fluids|liquids) down\b"
    ),
    Subject.bleeding: (
        r"\bbleed\w*\b|\bbloody\b|\b(?:red|fresh|much) blood\b"
        r"|\bblood (?:soaks?|is|from|on|coming|leaking|through)\b"
        r"|\bsoak\w*\b[^.;]{0,30}\b(?:blood|bandages?|dressings?|pads?|gauze)\b"
        r"|\b(?:lots?|amounts?) of blood\b"
    ),
    Subject.fever: r"\bfever\w*\b|\btemp(?:erature)?s?\b",
    Subject.infection: (
        r"\binfect\w+\b|\bpus\b|\bred(?:ness|der)?\b|\bdrain(?:s|age|ing)\b|\booz\w+\b"
        r"|\b(?:yellow|green|cloudy|thick|foul\w*) (?:\w+ )?(?:fluid|liquid)\b"
        r"|\bleak\w*\b|\bdischarge\b(?! (?:papers|instructions|sheet))|\bsmell\w*\b"
    ),
    Subject.breathing: (
        r"\bshort(?:ness)? of breath\b|\bbreathless\w*\b|\bgasp\w*\b|\bcatch(?:ing)? your breath\b|"
        + _near(
            r"trouble|difficult\w*|hard|harder|problems?|struggl\w+|can't|cannot|unable|labored",
            r"breath\w*",
            3,
        )
    ),
    Subject.chest_pain: _near(r"chest", _CHEST_HURTS, 4),
    Subject.leg: _near(_LEG, _HURTS, 6),
    Subject.blood_clot: r"\bblood clots?\b|\bclots?\b",
    Subject.self_harm: (  # unlike "if you fall and think that you have hurt yourself"
        r"\bsuicid\w+\b|\bend(?:ing)? your (?:own )?life\b"
        r"|\b(?:thoughts?|ideas?|think|thinking|urges?|want|plans?|feel(?:ing)? like)"
        r" (?:(?:about|of|to) )?(?:hurt|harm|kill)(?:ing)? yourself\b"
    ),
}
_COMPILED = {subject: re.compile(pattern, re.IGNORECASE) for subject, pattern in _PATTERNS.items()}
_COMPILED_OTHER_MEANINGS = {
    subject: re.compile(pattern, re.IGNORECASE) for subject, pattern in _OTHER_MEANINGS.items()
}


@lru_cache(maxsize=4096)
def subjects_in(text: str) -> frozenset[Subject]:
    """What a text is about."""
    return frozenset(subject for subject in Subject if mentions(subject, text))


def has_another_meaning(topic: Topic, text: str) -> bool:
    """Whether a text only seems to be about a topic, as "drive you home" does about driving."""
    subjects = subjects_of_topic(topic)
    return not any(mentions(subject, text) for subject in subjects) and any(
        _COMPILED_OTHER_MEANINGS[subject].search(straight_quotes(text))
        for subject in subjects
        if subject in _COMPILED_OTHER_MEANINGS
    )


def mentions(subject: Subject, text: str) -> bool:
    return bool(places_of(subject, text))


def places_of(subject: Subject, text: str) -> tuple[int, ...]:
    """Where a text mentions a subject."""
    return tuple(start for start, _ in _spans_of(subject, text))


def words_on(subject: Subject, text: str) -> tuple[str, ...]:
    """The words with which a text mentions a subject."""
    return tuple(text[start:end] for start, end in _spans_of(subject, text))


@lru_cache(maxsize=16384)
def _spans_of(subject: Subject, text: str) -> tuple[tuple[int, int], ...]:
    plain = words_it_is_about(straight_quotes(text))
    if subject in _COMPILED_OTHER_MEANINGS:
        plain = _COMPILED_OTHER_MEANINGS[subject].sub(lambda match: "_" * len(match[0]), plain)
    return tuple(match.span() for match in _COMPILED[subject].finditer(plain))
