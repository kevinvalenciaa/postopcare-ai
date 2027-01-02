"""What a page adds around its text: dates, phone numbers, addresses, form and page numbers."""

from __future__ import annotations

import re

MAX_ROWS_OF_A_BREAK = 8  # between two pages, empty rows too

PHONE = r"\(?\b\d{3}\)?[-. ]\s?\d{3}[-. ]\d{4}\b"
_MONTH_NAME = (
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
)
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
DATE = (
    rf"(?:{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}|\d{{1,2}} {_MONTH} \d{{4}}|{_MONTH} \d{{4}}"
    r"|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d\d-\d\d|\d{1,2}/\d{4})"
    r"(?:,? (?:at )?\d{1,2}:\d\d(?::\d\d)?(?: ?[ap]\.?m\b\.?)?)?"
)
ADDRESS = (
    r"(?:\d+(?-i: [A-Z][\w.]*(?: [A-Z][\w.]*)*)"  # unlike "2 days. You may drive"
    r" (?:st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive|ln|lane|way|hwy|highway|pkwy"
    r"|parkway)\b.*|\b[A-Z]{2} \d{5}\b|(?:https?://|www\.)\S+|\S+@\S+)"
)
_HAS_A_PHONE = re.compile(PHONE)
_HAS_A_DATE = re.compile(DATE, re.IGNORECASE)
_TAKES_A_NUMBER = re.compile(
    r"\b(?:than|(?<!turn )over|under|above|below|for|least|most|about|every|to|after|past|by"
    r"|(?<!every )(?<!each )(?<!a )(?:day|week))$",
    re.IGNORECASE,
)
# No sentence ends here, unlike "What to watch for" and "In the first week".
_WAITS_FOR_A_NUMBER = re.compile(
    r"\b(?:(?:after|until|till|before|on|by|from|since|to|through|in|than|past|starting)"
    rf"\s+(?:day|week|{_MONTH_NAME})|is\s+{_MONTH_NAME}|(?:more|less|heavier|lighter|longer|over)\s+than|up\s+to"
    r"|at\s+(?:least|most)|(?:may|can)\b.*\bafter)$",
    re.IGNORECASE,
)
_IS_A_NOTICE = re.compile(
    r"\W*(?:please\s+turn\s+over|(?:please\s+)?turn\s+(?:the\s+)?(?:page|sheet)(?:\s+over)?"
    r"|(?:please\s+)?(?:see|go\s+to|read)\s+(?:the\s+)?(?:next|other|reverse|back)(?:\s+(?:page|side))?"
    r"|(?:more\s+|continue[sd]?\s+)on\s+(?:the\s+)?(?:next|other|reverse|back)(?:\s+(?:page|side))?"
    r"|\(over\)|p\.?t\.?o\.?|next\s+page)\W*",
    re.IGNORECASE,
)
_TAKES_A_DATE = re.compile(
    r"\b(?:until|before|after|on|since|by|from|to|through"
    r"|(?:visit|appointment|surgery|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: is)?,?)$",
    re.IGNORECASE,
)
_TAKES_A_PHONE = re.compile(
    r"\b(?:call|(?<!to )contact|phone)\b(?:[^.]* (?:and|or|at)|(?: the| our| us)?)$", re.IGNORECASE
)
_GOES_ON_AFTER_A_DATE = re.compile(
    r"(?:and|or|at|if|unless|when|to|for|but|with|then|by|in|on)\b|[^a-z]|$"
)
_CONNECTS = frozenset("a and at for in of the".split())
_MAX_WORDS_OF_A_NAME = 10


def is_a_name(text: str) -> bool:
    """ "Harbor Joint Institute", or nothing."""
    words = re.findall(r"[^\W\d_][\w'’-]*", text)
    if words and all(word.lower() in _CONNECTS for word in words):  # "For 6"
        return False
    return len(words) <= _MAX_WORDS_OF_A_NAME and all(
        word[0].isupper() or word in _CONNECTS for word in words
    )


def names_a_date(row: str) -> bool:
    return _HAS_A_DATE.search(row) is not None


def names_a_phone(row: str) -> bool:
    return _HAS_A_PHONE.search(row) is not None


def takes_a_number(text: str) -> bool:
    """ "Do not lift more than"."""
    return _TAKES_A_NUMBER.search(text.rstrip()) is not None


def waits_for_a_number(text: str) -> bool:
    """ "You may drive after week", which surely isn't over."""
    return _WAITS_FOR_A_NUMBER.search(text.rstrip()) is not None


def is_a_notice(row: str) -> bool:
    """ "Please turn over", which only tells how to read the paper."""
    return _IS_A_NOTICE.fullmatch(row) is not None


def asks_for(above: str, row: str, below: str) -> bool:
    """Whether a date or a phone number belongs to "Do not drive until" or "Call us at"."""
    if names_a_date(row):
        return bool(_TAKES_A_DATE.search(above) and _GOES_ON_AFTER_A_DATE.match(below))
    return names_a_phone(row) and _TAKES_A_PHONE.search(above) is not None
