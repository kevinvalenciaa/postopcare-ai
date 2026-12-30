"""Headings that list warning signs, such as "Warning signs" and "When to get help".

What is under one tells the patient to get in touch, even if no word on the sheet says "call".
"""

from __future__ import annotations

import re

from core.wording import straight_quotes

_MAX_HEADING_WORDS = 12

_SIGNS = r"(?:signs?|symptoms?|signals?)(?: (?:and|or|&) (?:signs?|symptoms?))?"
_ALARMING = (
    r"(?:warning|danger(?:ous)?|emergency|alarm(?:ing)?|serious|severe|urgent|worrisome|worrying"
    r"|concerning|abnormal)"
)
_LOOK_OUT = r"(?:watch(?: out| closely| carefully)?|look(?: out)?|be alert|be on the lookout) for"
_HELP = r"(?:help(?! with)|care|attention|treatment)"
_AT_ONCE = r"(?:right away|immediately|at once|now|fast|quickly|urgently)"
_YOU_SHOULD = r"(?:to|(?:should|do|must|can) (?:i|you|we)(?: need to)?|(?:i|you) (?:should|must|need to))"

_LISTS_WARNINGS = re.compile(
    "|".join(
        (
            rf"(?:.* )?{_ALARMING} (?:{_SIGNS}|problems?|flags?)(?: .+)?",
            r"(?:.* )?red[- ]flags?(?: .+)?",
            r"(?:(?:in|in case of) )?(?:an? )?(?:medical )?emergenc(?:y|ies)",
            rf"(?:.* )?{_SIGNS} of (?:.+)",  # "Signs of infection"
            rf"(?:.* )?(?:infection|clots?|bleeding|complications?) {_SIGNS}(?: .+)?",
            rf"when {_YOU_SHOULD} (?:(?:get|seek|ask for|call for|need) (?:.+ )?{_HELP}"
            r"|worry|be (?:worried|concerned|alarmed)|call|contact|phone|get in touch|reach out"
            r"|go to the hospital)(?: .+)?",
            rf"seek (?:.+ )?{_HELP}(?: .+)?",
            rf"get (?:.+ )?{_HELP}(?: {_AT_ONCE}(?: .+)?| (?:if|when)(?: .+)?)",
            rf"reasons? to (?:call|worry|seek|contact|report|get (?:.+ )?{_HELP})(?: .+)?",
            rf"(?:{_SIGNS}|problems?|things?|changes?|complications?|what)"
            rf"(?: (?:to|you (?:should|must|need to)))? (?:report|{_LOOK_OUT}|worry about)(?: .+)?",
            rf"(?:{_SIGNS}|problems?) (?:that|which) (?:need|require)s? (?:.+ )?{_HELP}",
            rf"(?:always |please )?{_LOOK_OUT}(?: (?:any|these|the following|{_SIGNS})(?: .+)?)?",
            r"(?:check|watch|look at) (?:your|the) .+ for(?: (?:any|these|the following)(?: .+)?)?",
            rf"(?:please )?report (?:any|these|the following|{_AT_ONCE})(?: .+)?",
            r"(?:do not|don't|never) ignore(?: .+)?",
            r"(?:.+ )?(?:not|isn't|aren't) normal(?: .+)?",
        )
    ),
    re.IGNORECASE,
)
_LISTS_NO_WARNINGS = re.compile(
    r"\b(?:no|not|without|aren't) (?:\w+ ){0,2}(?:signs?|symptoms?|emergency|emergencies)\b"
    r"|(?<!not )(?<!isn't )(?<!aren't )\b(?:normal|common|expected)\b"
    r"|\bof (?:\w+ )?(?:healing|recovery|improvement|progress)\b"
    r"|\b(?:prevent|avoid|reduc|manag|treating|eas(?:e|ing)\b|reliev)",
    re.IGNORECASE,
)
# "Watch for signs of infection" and "Signs of infection are pus and redness" can stand alone.
_SAYS_ENOUGH = re.compile(
    r"(?:please |always )?(?:watch|look|check|report|do|don't|never|be)\b"
    r"(?!.* (?:for|the following|these(?: \w+){0,2})$)"
    r"|.*\b(?:are|is|may|can|includes?) (?!not normal|(?:warning|danger) signs)",
    re.IGNORECASE,
)
_NUMBER_OR_MARK = re.compile(r"^\W*(?:\d+\W+)?|\s*\([^()]*\)|\W+$")

_POINTS_AHEAD = re.compile(r"[:?]\s*|\s[-–—]\s+")
_END_OF_HEADING = re.compile(rf"{_POINTS_AHEAD.pattern}|[.!]\s+|\n\s*")


def is_listed_as_a_warning(text: str) -> bool:
    """ "Warning signs: Yellow skin or eyes"."""
    start = 0
    for end in _END_OF_HEADING.finditer(text.strip()):
        heading = text.strip()[start : end.start()]
        is_opening = _POINTS_AHEAD.fullmatch(end[0]) is not None
        if _lists_warnings(heading) if is_opening else names_warnings(heading):
            return end.end() < len(text.strip())
        start = end.end()
    return False


def names_warnings(heading: str) -> bool:
    """Whether a heading needs the list below it, even without a colon."""
    return _lists_warnings(heading) and not _SAYS_ENOUGH.match(_plain(heading))


def _lists_warnings(heading: str) -> bool:
    """ "Danger signs", unlike "Normal signs of healing"."""
    plain = _plain(heading)
    if len(plain.split()) > _MAX_HEADING_WORDS:
        return False
    return bool(_LISTS_WARNINGS.fullmatch(plain)) and not _LISTS_NO_WARNINGS.search(
        plain
    )


def _plain(heading: str) -> str:
    return _NUMBER_OR_MARK.sub("", " ".join(straight_quotes(heading).split()))
