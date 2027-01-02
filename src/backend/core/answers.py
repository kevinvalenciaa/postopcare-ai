"""Read a short answer: "Driving a car: No", "Can I drive? Not until your visit." and "Yes"."""

from __future__ import annotations

import re

from core.headings import ACTIVITIES, ACTIVITY_VERBS, TIME_WORDS
from core.often_banned import ACTIVITY, is_often_banned

# "As driving is not allowed", unlike "foods such as nuts" and "pools as well as hot tubs"
_AS = r"(?<!\bsuch\s)(?<!\bwell\s)as(?!\s+well\b)"
OPENS_A_CLAUSE = rf"if|when(?:ever)?|because(?!\s+of\b)|since|{_AS}|where|unless"
GIVES_A_REASON = rf"{OPENS_A_CLAUSE}|while"
# "Once the drain is out", unlike "two pills at once" and "more than once a day"
ONCE = r"(?<!\bat\s)(?<!\bthan\s)once"
_OK = r"(?:allowed|fine|ok|okay|safe|permitted|recommended)"
_NOT_OK = rf"\s+not\s+(?:yet\s+)?{_OK}(?:\s+yet)?"
# "Should be", "are to be" and "is best", unlike "does not need to be"
SHOULD_BE = (
    r"(?<!\bnot\s)(?<!n['’]t\s)(?<!\blonger\s)"
    r"(?:(?:should|must|ought\s+to|(?:is|are|has|have|needs?)\s+to)"
    r"(?:\s+(?:also|always|\w+ly))?\s+be(?:\s+\w+ly)?|(?:is|are|would\s+be)\s+(?:best|better))"
)
TO_BE_AVOIDED = rf"{SHOULD_BE}\s+avoided\b"
_BANNED = r"(?:strictly\s+)?(?:off[\s-]limits|forbidden|prohibited)"
_NO = (
    rf"(?:nope|no|never|avoid|{_BANNED}|unsafe|too\s+(?:soon|early)"
    rf"|not(?:\s+(?:(?:right\s+)?now|(?:yet\s+)?{_OK}(?:\s+yet)?|yet))?)"
)
_LATER = r"later(?:\s+on)?"  # no "no" to whatever it is about: "Follow-up: later"
_WAIT = (
    r"(?:wait|skip|hold\s+off)"  # "Wait 2 weeks" on its own is clearer than "Avoid: Wait 2 weeks"
)
_YES = r"(?:yes|ok|okay|sure|fine|allowed|permitted|safe|go\s+ahead)"
_BETWEEN = r"(?:\s*[:?=]\s*|\s+[-–—]\s+|\s*(?:—|--)\s*|(?<=[^\W\d])–(?=[^\W\d])|\s*\()"
_NO_BEHIND_A_SPACE = rf"(?:\s+(?:no|never|not\s+(?:yet|(?:right\s+)?now))|{_NOT_OK})"
_BAN_BEHIND_A_SPACE = rf"(?:{_NO_BEHIND_A_SPACE}|\s+{_BANNED})"
_HAS_TO_WAIT = r"\s+(?:(?:will\s+)?ha(?:s|ve)\s+to|must|needs?\s+to)\s+wait"
_ASKS = r"(?:(?:can|may|should)\s+(?:i|we)\s+)?"
_ACTIVITY = rf"(?:(?:heavy|hard|hot|contact|tub|your|the)\s+)*{ACTIVITIES}"
_ITEM = (
    rf"(?:(?:{ACTIVITY_VERBS}|{_ACTIVITY})\b[^:;.?!=(\n]*?"
    rf"|(?:[\w'-]+\s+){{1,3}}{ACTIVITIES})"
)
_UNTIL = r"\s+(?:for|until|before|during|while|x|\d)\b[^:;.?!\n]*"
_TIME_OR_CASE = (
    rf"\s+(?:for\s+{TIME_WORDS}"
    r"|(?:until|before|during|while|if|when|unless|because|since)\b[^:;.?!\n]*)"
)
_ANSWERED_NO = re.compile(
    rf"(?P<before>(?:^|(?<=:\s))){_ASKS}(?P<item>{_ITEM})(?:{_BETWEEN}"
    rf"(?:{_NO}(?:,?\s+not)?(?P<rest>{_UNTIL})?|{_WAIT}|(?P<later>{_LATER}))|{_BAN_BEHIND_A_SPACE})"
    r"(?=\W*$)",
    re.IGNORECASE,
)
# "Driving during the first week", unlike "exercise with care and driving"
MORE_ABOUT_IT = (
    r"(?:after|as\s+well\s+as|at|because\s+of|before|during|for|in(?!\s+case\b)|on|such\s+as"
    r"|while(?=\s+(?:you|taking|on)\b)|with|without)"
    r"(?:\s+(?!(?:and|or|but|so)\b)[\w'-]+){1,3}"
)
_ONE_OF_THEM = rf"(?:{_ACTIVITY}|{ACTIVITY})"
# Only right behind an activity, unlike "Driving is allowed and swimming is not OK"
_IS_A_NO = re.compile(
    rf"(?P<before>^|(?<=:\s))(?P<item>{_ONE_OF_THEM}(?:\s+{MORE_ABOUT_IT})?)"
    rf"(?:\s+(?:is|are){_BAN_BEHIND_A_SPACE}|{_HAS_TO_WAIT}|\s+{TO_BE_AVOIDED})(?P<rest>{_UNTIL})?(?=\W*$)",
    re.IGNORECASE,
)
# "Alcohol and nuts are", because "no alcohol and nuts are" would state a fact
_SUBJECT_AND_IS = re.compile(
    rf"(?!{ACTIVITY_VERBS}\b){_ONE_OF_THEM}\b"
    r"(?:(?!\b(?:is|are|after|because|before|for|if|since|so|once|that|unless|until|when|where"
    r"|which|while|who)\b).)*\b(?:is|are)",
    re.IGNORECASE,
)
# "Stay home because driving is not allowed", unlike "Driving if you feel dizzy is not safe"
_STEP_WITH_A_REASON = re.compile(
    r"(?:.*:\s)?(?!(?:the|an?|any|all|your|this|these|those)\b)"  # "The gym" is no order
    rf"(?!(?:hot\s+)?(?:{ACTIVITIES}|{ACTIVITY}|\w+ing)\b)[\w'-]+\b[^:;.?!]*"
    rf"\s(?:{GIVES_A_REASON})\s[^:;.?!]*\s(?:is|are)(?:{_NOT_OK}|\s+{_BANNED})\W*",
    re.IGNORECASE,
)
# "Driving has to wait" from "Driving has to wait, so take a taxi"
_RULED_OUT = re.compile(
    rf"(?:.*:\s)?{_ITEM}"
    rf"(?:\s+(?:is|are)(?:{_NOT_OK}|\s+{_BANNED})|{_HAS_TO_WAIT}|\s+{TO_BE_AVOIDED})\b",
    re.IGNORECASE,
)
_LATER_ROW = re.compile(rf"(?:.*:\s)?(?P<item>[^:?=(]*\w){_BETWEEN}{_LATER}\W*", re.IGNORECASE)
_IT_IS_NOT_OK_TO = re.compile(rf"(?:.*:\s)?it\s+is{_NOT_OK}\s+to\s+\w.*", re.IGNORECASE)
_IS_NOT_OK = re.compile(rf"\b(?:is|are){_NOT_OK}\b", re.IGNORECASE)
_ISNT = re.compile(rf"\b(is|are)n['’]t(?=\s+{_OK}\b)", re.IGNORECASE)
# "Chew gum isn't safe", unlike "Use a walker if walking isn't safe"
_ONE_THING_ISNT = re.compile(
    r"(?:.*:\s)?(?:(?!(?:if|when|while|unless|until|because|since|as|so|that|where|whenever"
    r"|wherever|whether|whilst|though|although|once|provided|how|what|which|in\s+case)\b)"
    r"[\w'’/-]+\s+)+(?:is|are)n['’]t\b",
    re.IGNORECASE,
)
_NAMES_A_GROUP = (
    rf"(?:activit(?:y|ies)|exercises?|diet|foods?|movements?|not\s+yet|{TIME_WORDS}"
    r"|(?:[\w'-]+\s+){0,3}(?:precautions?|restrictions?|limits|limitations?|rules?|guidelines?"
    r"|instructions?|warnings?|reminders?|surgery|recovery|care))"
)
_ANSWER_ROW = re.compile(
    rf"(?!{_NAMES_A_GROUP}\s*:)[^:?=(]*\w\W*?{_BETWEEN}"
    rf"(?:{_NO}(?>{_UNTIL})?|{_LATER}|{_WAIT}|{_YES})\W*"
    rf"|{_ITEM}(?:{_BAN_BEHIND_A_SPACE}|\s+(?:yes|ok|okay))|{_ACTIVITY}{_HAS_TO_WAIT}\W*",
    re.IGNORECASE,
)
_SAYS_OK = re.compile(
    rf"(?:[^:?=(]*\w{_BETWEEN}|{_ITEM}\s+(?:(?:is|are)\s+)?)?{_YES}\b", re.IGNORECASE
)
_KIND_OF_GROUP = (  # "Light activity" and "Normal diet"
    r"(?:[\w'-]+\s+){0,3}(?:activit(?:y|ies)|exercises?|diet|foods?|movements?)"
)
_SAYS_OK_TO_ITS_OWN = re.compile(
    rf"(?!{_NAMES_A_GROUP}\s*:|{_KIND_OF_GROUP}{_BETWEEN})[^:?=(]*\w{_BETWEEN}{_YES}\b",
    re.IGNORECASE,
)
_SAYS_OK_TO_A_GROUP = re.compile(rf"{_KIND_OF_GROUP}{_BETWEEN}{_YES}\b", re.IGNORECASE)
_ONLY_SAYS_OK = re.compile(rf"\W*(?>{TIME_WORDS})?\W*{_YES}\b", re.IGNORECASE)
_LONGEST_END = 100  # characters
# Or there are fewer than three words, and the answer may start further in front.
_MAY_END_WITH_AN_ANSWER = re.compile(
    rf"(?:{_NO}(?>{_UNTIL})?|{_LATER}|{_WAIT}|{_YES})(?:\s+yet)?\W*$|^\w*\W*\w*\W*$",
    re.IGNORECASE,
)
_ENDS_WITH_A_NO = re.compile(
    rf"(?:.*:\s)?(?P<label>[^:?=(]*\w)"
    rf"(?:{_BETWEEN}(?:{_NO}|{_WAIT})|{_NO_BEHIND_A_SPACE}|{_NOT_OK}{_TIME_OR_CASE})"
    r"[).]?",
    re.IGNORECASE,
)
_LOST_ITS_COLUMNS = re.compile(r".*\w\s+(?:yes|no|ok)\s+(?:yes|no|ok)\W*", re.IGNORECASE)
# "Drain: No" and "Allergies: No" forbid nothing.
_ASKED_ON_A_FORM = frozenset(
    """
    allergies allergy any appointment brace cast catheter crutches diabetes diabetic drain drains
    dressing follow-up followup for interpreter known latex limit limits need needed pregnant
    problems refill refills required restriction restrictions smoker sling splint staples stitches
    tests walker weight you your
    """.split()
)
_ANSWER_IN_FRONT = re.compile(r"(?:^|(?<=[:.]\s))(yes|no):\s", re.IGNORECASE | re.MULTILINE)
_POINTS_BACK = re.compile(r"(?:it|this|that)(?:['’]s|\s+is(?:n['’]t)?)\b", re.IGNORECASE)
_YES_ALONE = re.compile(r"yes\W*", re.IGNORECASE)


def read_answer(sentence: str) -> str:
    """ "Driving a car: No", "Driving isn't OK" and "Can I drive? Not yet." as "no ..."."""
    if _ONE_THING_ISNT.match(sentence):
        sentence = _without_contraction(sentence)
    if _STEP_WITH_A_REASON.fullmatch(sentence):
        return sentence
    return _ANSWERED_NO.sub(_as_no, _IS_A_NO.sub(_as_a_dont, sentence))


def _as_no(answer: re.Match[str]) -> str:
    """ "no Driving" for "Driving: later", but "Eat: later" can also say when to start."""
    only_starts_later = answer["later"] and not is_often_banned(answer["item"])
    if only_starts_later or _SUBJECT_AND_IS.fullmatch(answer["item"]):
        return answer[0]
    return f"{answer['before']}no {answer['item']}{answer['rest'] or ''}"


def _as_a_dont(answer: re.Match[str]) -> str:
    """ "no driving", since a capital behind "no" would look like the start of another row."""
    item = answer["item"]
    return f"{answer['before']}no {item[0].lower()}{item[1:]}{answer['rest'] or ''}"


def _without_contraction(sentence: str) -> str:
    """ "Chew gum isn't safe" as "Chew gum is not safe"."""
    return _ISNT.sub(r"\1 not", sentence)


def is_an_answer(row: str) -> bool:
    """Whether a row holds its own answer, unlike "Activity: No" above a list."""
    may_be_one = _MAY_END_WITH_AN_ANSWER.search(row[-_LONGEST_END:]) is not None
    return may_be_one and _ANSWER_ROW.fullmatch(row) is not None


def says_ok(row: str) -> bool:
    """ "Work: OK after 1 week", "Driving is OK after 2 weeks" and "OK after 2 weeks:"."""
    return _SAYS_OK.match(row) is not None


def only_says_ok(row: str) -> bool:
    """ "OK after 2 weeks:" and "After 2 weeks: OK", which need the rows below them."""
    return _ONLY_SAYS_OK.match(row) is not None


def says_ok_to_a_group(row: str) -> bool:
    """ "Activity - OK after 2 weeks", which can head a list of activities."""
    return _SAYS_OK_TO_A_GROUP.match(row) is not None


def says_ok_to_its_own(row: str) -> bool:
    """Unlike "Activity: OK after 2 weeks", whose time may be meant for a "Lifting: Yes" too."""
    return _SAYS_OK_TO_ITS_OWN.match(row) is not None


def has_an_answer(row: str) -> bool:
    """ "Driving: No" or "No: Driving"."""
    return is_an_answer(row) or starts_with_an_answer(row)


def starts_with_an_answer(row: str) -> bool:
    """ "No: Driving"."""
    return _ANSWER_IN_FRONT.match(row) is not None


def has_a_yes_and_a_no_in_front(text: str) -> bool:
    """ "No: Driving" above "Yes: Walking"."""
    answers = {answer[1].lower() for answer in _ANSWER_IN_FRONT.finditer(text)}
    return len(answers) > 1


def is_only_a_yes(row: str) -> bool:
    return _YES_ALONE.fullmatch(row) is not None


def rules_something_out(sentence: str) -> bool:
    """ "Pets in bed: No" and "It isn't safe to drive", unlike "Drain: No"."""
    sentence = _without_contraction(sentence)
    if _IT_IS_NOT_OK_TO.fullmatch(sentence):
        return True
    answer = _ENDS_WITH_A_NO.fullmatch(sentence)
    return answer is not None and not _is_asked_on_a_form(answer["label"])


def is_not_ok(sentence: str) -> bool:
    """ "Alcohol isn't safe with opioids", unlike "Alcohol: No"."""
    return _IS_NOT_OK.search(_without_contraction(sentence)) is not None


def may_start_later(sentence: str) -> bool:
    """ "Eat: later", unlike "Driving: later", which is a "no", and "Follow-up: later"."""
    row = _LATER_ROW.fullmatch(sentence)
    return row is not None and not (
        is_often_banned(row["item"]) or _is_asked_on_a_form(row["item"])
    )


def words_behind_a_ban(sentence: str) -> str:
    """ ", so take a taxi" from "Driving has to wait, so take a taxi"."""
    ban = _RULED_OUT.match(sentence)
    return sentence[ban.end() :] if ban else ""


def points_back(sentence: str) -> bool:
    """ "It's not safe." is about the sentence before it."""
    return _POINTS_BACK.match(sentence) is not None


def _is_asked_on_a_form(label: str) -> bool:
    return _ASKED_ON_A_FORM.issuperset(re.findall(r"[a-z]+(?:-[a-z]+)*", label.lower()))


def has_two_answers(text: str) -> bool:
    """ "Driving No Yes", from a table with a column for each time."""
    return any(map(_LOST_ITS_COLUMNS.fullmatch, text.split("\n")))
