"""Whether a line is about a visit to the clinic, which the patient has to arrange or plan for.

"Come to our office after 2 weeks" and "Your cast is removed after 6 weeks" are. "You may go to the
office after 2 weeks" is about work, and "Take off the splint after 2 weeks" is done at home.
"""

from __future__ import annotations

import re

from core.checks.subjects import CARE, Subject, mentions
from core.help_sentences import CLINICIAN
from core.wording import straight_quotes

_ALLOWED = (
    *("may", "can", "could", "allowed to", "able to"),
    *("ok to", "okay to", "all right to", "fine to", "safe to"),
)
# "You may return to the office" is about work.
_NOT_ALLOWED = "".join(rf"(?<!{words} )" for words in _ALLOWED)
_NOT_AT_HOME = r"(?<!temperature )(?<!sugar )"  # which patients check on their own
_STARTS = (
    r"(?:^|(?<=[.!;] ))(?:please |plan to |you(?:'ll| (?:should|must|need to|have to|will)) )?"
)
_TIME_FOLLOWS = r"(?=:? (?:after |in |\d))"
# "You are due back at work" and "Bring your child back to school" are about daily life.
_BACK = rf"back\b(?! (?:to|at) (?!(?:us|have|get|see|be|let|the lab|Dr|\d+|{CARE})\b))"

_GOES_THERE = re.compile(
    rf"{_NOT_ALLOWED}\b(?:"
    r"(?:go|come|get|head|report|return|be|stop|drop|swing)(?: (?:back|in|by|over|straight))*"
    rf" (?:(?:to|at|by) )?(?:{CARE}|the lab)\b"
    r"|(?:come|stop) in\b|(?:come|stop|drop|swing) by\b|bring \w+(?: \w+)? in\b"
    rf"|bring (?:him|her|(?:your|the) (?:child|baby|son|daughter)) {_BACK}"
    rf"|bring (?:[\w'-]+ ){{1,4}}to (?:us\b|{CARE}\b)"
    rf"|(?:see|meet(?: with)?|check in with) (?:us|(?:a|our|your|the) (?:[\w'-]+ ){{0,3}}"
    rf"(?:{CLINICIAN}|GP|PCP|therapist|\w+ologist))\b)",
    re.IGNORECASE,
)
_COMES_BACK = re.compile(
    rf"{_STARTS}(?:"
    # "Return after 2 weeks to work" goes on with what the patient returns to.
    rf"return{_TIME_FOLLOWS}(?!.* to (?!(?:have|get|see|be|let)\b))"
    rf"|(?:come|(?:check|report) back){_TIME_FOLLOWS}"
    r"|(?:return|come)(?: back| again)? (?:here\b|to us\b|for (?:an?|your) )"
    rf"|come again\b|(?:be|get) seen\b"
    rf"|(?:back to )?(?:the |our )?(?:clinic|{CLINICIAN}){_TIME_FOLLOWS})"
    rf"|\b(?:due|expect you) {_BACK}",
    re.IGNORECASE,
)

_FITTED = (  # by the clinic, so that nobody takes it out at home
    r"(?:(?:stitch(?:es)?|sutures?|staples?|clips|cast|splint|drain|tube|catheter|Foley|pins?"
    r"|wires?|screws?|fixator|stent|packing|PICC line|port)(?: (?:in|on|above|below|near) your \w+)?)"
)
_OUT = r"(?:(?:taken |cut |pulled )?(?:out|off)|removed|pulled|changed|replaced)"
_IS_TAKEN_OUT = re.compile(
    rf"\b(?:have|get) (?:[\w'-]+ ){{0,2}}{_FITTED} {_OUT}\b"
    rf"|\b{_FITTED} (?:(?:will |must |can |should |need to |has to |have to |needs to |to )?"
    rf"(?:be|come)|comes|is|are|(?:will )?gets?) {_OUT}\b"
    # "Splint off" is up to the patient.
    rf"|{_STARTS}(?:(?:your|the) )?(?!splint:? off\b){_FITTED}:? {_OUT}\b"
    rf"|\b{_FITTED} (?:needs? )?(?:removal|change)\b|\bremoval of (?:\w+ ){{0,2}}{_FITTED}\b"
    r"|\bget a new (?:cast|splint)\b",
    re.IGNORECASE,
)

_CHECKED = r"(?:checked|rechecked|examined|looked at|tested|measured)"
_THE_CLINIC = rf"(?:we|us|our \w+|(?:an?|the|your) (?:\w+ ){{0,2}}{CLINICIAN})"
_DOES = (
    r"(?:checks?|looks? at|examines?|tests?|measures?|removes?|changes?|sees? you"
    r"|takes? (?:[\w'-]+ ){0,3}(?:out|off)"
    r"|(?:want|need|would like) to (?:check|look at|examine|see))"
)
_IS_DONE_THERE = re.compile(
    rf"\b{_THE_CLINIC}(?:'ll| will| can| to)? {_DOES}\b|\b(?:let us see|show us)\b"
    rf"|{_NOT_ALLOWED}\b(?:have|get) (?:your|the|an?) (?:[\w'-]+ ){{1,3}}"
    # "Get the bandage off" is up to the patient.
    rf"(?:{_CHECKED}|drawn|removed|changed|replaced|taken (?:off|out))\b"
    rf"|{_NOT_AT_HOME}\b(?:is|are|gets?|(?:will|needs? to) be) {_CHECKED}\b"
    rf"|(?:{_NOT_AT_HOME}\b(?<=\w )(?:check|exam)|\brecheck){_TIME_FOLLOWS}"
    rf"|\b(?:changed?|removed|checked|taken (?:off|out)) (?:at|in|by) (?:us\b|{CARE}\b)",
    re.IGNORECASE,
)
_NAMED_TEST = (
    r"(?:MRI|CT|echo|EKG|lab (?:work|tests?)|labs|blood draw|(?!driving\b)\w+ (?:exam|test))"
)
_TEST = re.compile(
    r"\b(?:x-?ray(?:s|ed)?|scans?|ultrasounds?|blood tests?)\b"
    rf"|{_STARTS}{_NAMED_TEST}{_TIME_FOLLOWS}"
    rf"|{_NOT_ALLOWED}\b(?:have|get|bring) (?:(?:your|an?|the) )?(?:{_NAMED_TEST}|semen sample)\b",
    re.IGNORECASE,
)

_VISITS = (_GOES_THERE, _COMES_BACK, _IS_TAKEN_OUT, _IS_DONE_THERE, _TEST)


def is_about_a_visit(text: str) -> bool:
    plain = straight_quotes(text)
    return mentions(Subject.visit, text) or any(visit.search(plain) for visit in _VISITS)
