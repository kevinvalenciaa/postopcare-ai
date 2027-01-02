"""Find the boxes of a form, and what they leave open, as in "☑ Driving ☐ Walking".

A tick can mean "allowed" or "not allowed", so only a ticked answer says which one it is.
"""

from __future__ import annotations

import re

from core.introductions import TICKS, WORD_CROSSES, WORD_TICKS

# "¨" is Word's empty box in a pasted sheet. Its ticks and crosses come as letters too.
_EMPTY_BOX = r"[☐□❏❑❒◻▢⬜¨\uf0a8\uf06f]\ufe0f?"
_EMPTY = rf"(?:{_EMPTY_BOX}|\[ \]|(?<!\S)\[\](?=\s*\w)|\( \))"
_TICKED_BOX = r"(?:[☑☒]\ufe0f?|\[[xX]\]|\([xX]\))"
_TICKED = rf"(?:{_TICKED_BOX}|[{TICKS}✗✘✕✖❌■◼⬛{WORD_TICKS}{WORD_CROSSES}]\ufe0f?)"
BOX = rf"(?>{_EMPTY}|{_TICKED})"  # "☑" fits twice, and only the first way is tried
SPACE = r"[^\S\n\t]*+"  # two of these can stand side by side, so each keeps what it has
NEXT_ROW = rf"{SPACE}(?:\n{SPACE})?"
ANSWER = r"(?:yes|no|n/a|not\s+(?:yet|now)|(?:not\s+)?(?:ok|okay|allowed|permitted|safe))\b"
_IN_FRONT = rf"{BOX}{SPACE}{ANSWER}"
_BEHIND = rf"{ANSWER}{SPACE}{BOX}"
ANSWERS = (
    rf"(?:{_IN_FRONT}(?:{SPACE}[,/|]?{NEXT_ROW}{_IN_FRONT})+"
    rf"|{_BEHIND}(?:{SPACE}[,/|]?{NEXT_ROW}{_BEHIND})+)"
)
ONE_ANSWER = re.compile(rf"{_IN_FRONT}|{_BEHIND}", re.IGNORECASE)
_A_TICKED_BOX = re.compile(_TICKED)
_AN_EMPTY_BOX = re.compile(_EMPTY)
_ITEM_WITH_A_BOX = re.compile(
    rf"\s*(?:(?:{_EMPTY}|{_TICKED_BOX})\s*\w.*|\w.*\w\s*(?:{_EMPTY}|{_TICKED_BOX}))\s*"
)
_EMPTY_BOX_IN_BETWEEN = re.compile(rf"\w.*{_EMPTY_BOX}.*\w")
# Typed forms have "○ Yes ● No" and "__ Yes _X_ No". Elsewhere "○" is a bullet and "__" a blank.
_TYPED_TICK = re.compile(r"[●◉⦿⬤▪]|[\[({][ ]*[xX✓✔][ ]*[\])}]|_+[ ]?[xX✓✔][ ]?_*+|[xX✓✔]_++")
_TYPED_BOX = re.compile(r"[○◯▫]|\[[ ]*\]|\([ ]*\)|\{[ ]*\}|_++")
_ANY_BOX = rf"(?>{_TYPED_TICK.pattern}|{_TYPED_BOX.pattern}|{BOX})"
_ANY_ANSWER = rf"(?:{ANSWER}|(?:y|n|later)\b)"  # "Y" and "Later" are only asked about
_ANY_IN_FRONT = rf"{_ANY_BOX}{SPACE}{_ANY_ANSWER}"
_ANY_BEHIND = rf"{_ANY_ANSWER}{SPACE}{_ANY_BOX}"
_ANY_ANSWERS = re.compile(
    rf"{_ANY_IN_FRONT}(?:{SPACE}[,/|]?{NEXT_ROW}{_ANY_IN_FRONT})+"
    rf"|(?<![^\W_]){_ANY_BEHIND}(?:{SPACE}[,/|]?{NEXT_ROW}{_ANY_BEHIND})+",
    re.IGNORECASE,
)
_YES = r"(?<![^\W_])yes(?![^\W_])"
_NO = r"(?<![^\W_])no(?![^\W_])"
_MARKS = r"(?:[^\w\n]|_|(?<![^\W_])x(?![^\W_]))*+"
_YES_AND_NO = re.compile(
    rf"(?:{_YES}(?P<marks>{_MARKS}){_NO}|{_NO}(?P<other_marks>{_MARKS}){_YES})(?P<rest>.*)",
    re.IGNORECASE,
)
_Y_AND_N = re.compile(rf"(?<![^\W_])y{_MARKS}n(?![^\W_])", re.IGNORECASE)
_ANSWERS_IN_TWO_ROWS = re.compile(  # "<x> Yes" above "< > No"
    rf"^(?![^\n]*{BOX})(?P<first>{_MARKS}(?:{_YES}{_MARKS}(?=\n{_MARKS}{_NO}{_MARKS}$)"
    rf"|{_NO}{_MARKS}(?=\n{_MARKS}{_YES}{_MARKS}$)))\n",
    re.IGNORECASE | re.MULTILINE,
)
_PUNCTUATION = re.compile(r"[\s.,;:!?'\"’”()–—-]*")


def with_plain_boxes(sheet: str) -> str:
    """ "Driving ☐ Yes ☑ No" for "Driving ○ Yes ● No" and for "Driving __ Yes _X_ No"."""
    return _ANSWERS_IN_TWO_ROWS.sub(r"\g<first> ", _ANY_ANSWERS.sub(_in_plain_boxes, sheet))


def _in_plain_boxes(answers: re.Match[str]) -> str:
    return _TYPED_BOX.sub("☐", _TYPED_TICK.sub("☑", answers[0]))


def is_ticked(answer: str) -> bool:
    return _A_TICKED_BOX.search(answer) is not None


def is_an_item_with_a_box(row: str) -> bool:
    """ "☐ Driving" and "Driving ☐"."""
    return _ITEM_WITH_A_BOX.fullmatch(row) is not None


def is_an_answer_with_a_box(row: str) -> bool:
    """ "☐ Yes", which needs the question above it."""
    return ONE_ANSWER.match(row.strip()) is not None


def ticks_only_some(text: str) -> bool:
    """ "☑ Driving ☐ Walking", in one row or in two."""
    return bool(_AN_EMPTY_BOX.search(text) and _A_TICKED_BOX.search(text))


def leaves_its_boxes_open(text: str) -> bool:
    """Whether nobody can tell what its boxes allow, as in "☑ Driving ☐ Walking" or "☐ Yes ☐ No"."""
    return ticks_only_some(text) or any(map(offers_a_choice, text.split("\n")))


def offers_a_choice(row: str) -> bool:
    """ "☐ Yes ☐ No", and "Yes <x> No" with a mark that the code doesn't know."""
    has_several = len(_AN_EMPTY_BOX.findall(row)) > 1 or len(ONE_ANSWER.findall(row)) > 1
    has_one_in_between = _EMPTY_BOX_IN_BETWEEN.search(row) is not None
    return has_several or has_one_in_between or _offers_yes_and_no(row)


def _offers_yes_and_no(row: str) -> bool:
    """ "Yes <x> No", "Yes / No" and "Y N (circle one)", unlike "Walking: Yes, no stairs"."""
    if _Y_AND_N.search(row) is not None:
        return True
    pair = _YES_AND_NO.search(row)
    if pair is None:
        return False
    has_a_mark = _PUNCTUATION.fullmatch(pair["marks"] or pair["other_marks"] or "") is None
    return has_a_mark or not any(map(str.isalnum, pair["rest"]))
