"""What each source's terms let us do with its text, and the credit they ask for.

Only the licences listed here may be used. To add one, read the site's own terms
first. Anything marked NC, ND or SA stays out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Optional, Protocol

from core.wording import is_word_for_word, same_words

OPEN_GOVERNMENT_LICENCE = (
    "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
)


class Licence(StrEnum):
    """Stored with each source, and readable enough to show to a reviewer."""

    clinic = "clinic"
    nhs = "Open Government Licence v3.0, NHS website terms"
    ahrq = "AHRQ notice: free non-commercial reuse in the US"
    niddk = "Public domain, NIDDK"
    medlineplus = "Public domain, MedlinePlus"
    openfda = "CC0 1.0, openFDA"
    cc_by_2 = "CC BY 2.0"
    cc_by_3 = "CC BY 3.0"
    cc_by_4 = "CC BY 4.0"


class LicensedSource(Protocol):
    """The parts of a source these rules read. Stored sources and packets both have them."""

    publisher: str
    title: str
    url: Optional[str]
    licence: str
    text: str
    fetched_on: date
    last_reviewed_on: Optional[date]
    review_due_on: Optional[date]


@dataclass(frozen=True)
class Credit:
    text: str
    link: Optional[str] = None  # the page the text came from, if a patient can read it
    licence_notice: Optional[str] = None
    licence_link: Optional[str] = None

    def __str__(self) -> str:
        """The whole credit on one line, for paper."""
        parts = [self.text, self.link, self.licence_notice, self.licence_link]
        return " ".join(part for part in parts if part)


@dataclass(frozen=True)
class Note:
    """Whose words a line is, to show right below it."""

    text: str  # as the terms want it, so nothing may be added to it
    link: Optional[str]
    hint: Optional[str]  # our own words beside it, for patients who don't know the source


class RewordingNotAllowed(ValueError):
    pass


@dataclass(frozen=True)
class _Terms:
    """One licence. The credits are templates, filled in from the source as {s}."""

    quote_credit: str
    rewording_credit: Optional[str]  # None: exact quotes only
    pages: Optional[str]  # which addresses it covers. None: not a web page
    quote_notice: Optional[str] = None
    rewording_notice: Optional[str] = None
    # Shown right below a quote. None: the terms don't ask to be named with it.
    quote_note: Optional[str] = None
    quote_note_hint: Optional[str] = None
    licence_link: Optional[str] = None
    # The NHS bars naming it as the source of reworded text, and a link would name it.
    rewording_links_to_page: bool = True
    # A label's address opens raw data. Its credit gives the set ID instead.
    quote_links_to_page: bool = True
    # A label's "6 caplets" or "this product" is only right for one product and strength.
    quote_names_product: bool = False


_NAMED_PAGE = "{s.publisher}, “{s.title}”."


def _cc_by(version: str) -> _Terms:
    return _Terms(
        pages=r"https://(doi\.org|pmc\.ncbi\.nlm\.nih\.gov/articles)/.+",
        quote_credit=_NAMED_PAGE,
        rewording_credit=f"Adapted from {_NAMED_PAGE}",
        quote_notice=f"Licensed under CC BY {version}.",
        rewording_notice=f"Licensed under CC BY {version}. Changes were made.",
        quote_note="From {s.publisher}, “{s.title}”",
        licence_link=f"https://creativecommons.org/licenses/by/{version}/",
    )


_TERMS = {
    Licence.clinic: _Terms(
        pages=None,
        quote_credit="Your clinic",
        rewording_credit="Your clinic",
    ),
    # https://www.nhs.uk/our-policies/terms-and-conditions/ section 3.6
    Licence.nhs: _Terms(
        pages=r"https://www\.nhs\.uk/.+",
        quote_credit="Information from the NHS website, as at {s.fetched_on:%d%m%y}.",
        quote_notice=(
            "Information from the NHS website is licensed under the Open Government Licence v3.0."
        ),
        rewording_credit=(
            "Contains public sector information licensed under the Open Government Licence v3.0."
        ),
        quote_note="Information from the NHS website",
        # Most patients are in the US, and its pages can name UK phone numbers.
        quote_note_hint="(a UK page)",
        rewording_links_to_page=False,
        licence_link=OPEN_GOVERNMENT_LICENCE,
    ),
    # https://www.ahrq.gov/research/publications/pubcomguide/pcguide1.html
    # The notice allows reprinting. It says nothing about changing the text or naming the source.
    Licence.ahrq: _Terms(
        pages=r"https://www\.ahrq\.gov/.+",
        quote_credit=_NAMED_PAGE,
        rewording_credit=None,
    ),
    # https://www.niddk.nih.gov/copyright
    Licence.niddk: _Terms(
        pages=r"https://www\.niddk\.nih\.gov/.+",
        quote_credit=_NAMED_PAGE,
        rewording_credit=f"Adapted from {_NAMED_PAGE}",
        quote_note="From {s.publisher}",
    ),
    # https://medlineplus.gov/about/using/usingcontent/
    # Topic summaries only. The encyclopedia and drug pages on the same site are copyrighted.
    Licence.medlineplus: _Terms(
        pages=r"https://medlineplus\.gov/\w+\.html",
        quote_credit="Source: MedlinePlus, National Library of Medicine.",
        rewording_credit="Adapted from MedlinePlus, National Library of Medicine.",
        quote_note="Source: MedlinePlus, National Library of Medicine",
    ),
    # https://open.fda.gov/license/ allows changes. We don't make any: a label's limits
    # have to reach the patient exactly as the label states them.
    Licence.openfda: _Terms(
        pages=r"https://api\.fda\.gov/drug/label\.json\?.+",
        quote_credit=(
            "US drug label: {s.title}, dated {s.last_reviewed_on:%B} "
            "{s.last_reviewed_on.day}, {s.last_reviewed_on.year}. "
            "Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)."
        ),
        rewording_credit=None,
        quote_links_to_page=False,
        quote_names_product=True,
    ),
    Licence.cc_by_2: _cc_by("2.0"),
    Licence.cc_by_3: _cc_by("3.0"),
    Licence.cc_by_4: _cc_by("4.0"),
}


def covers_page(licence: str, url: str) -> bool:
    """A site's own terms cover that site only, so they can't be claimed for another."""
    pages = _terms(licence).pages
    return pages is not None and re.fullmatch(pages, url) is not None


def is_a_drug_label(source: LicensedSource) -> bool:
    return source.licence == Licence.openfda


def may_reword(licence: str) -> bool:
    return _terms(licence).rewording_credit is not None


def line_quoting(source: LicensedSource, quote: str) -> str:
    """The line a patient reads when a quote is used word for word.

    Usually the quote alone. A drug label's quote follows the product it is about:
    Acetaminophen 500 mg caplets: “do not take more than 6 caplets in 24 hours”
    """
    if _terms(source.licence).quote_names_product:
        return f"{product_on_label(source.text)}: “{quote}”"
    return quote


_ONE_ACTIVE_INGREDIENT = re.compile(
    r"^Active ingredient \(in each (?P<form>\w+)\) (?P<drug_and_strength>\w+ [\d.]+ mg)\b"
    r"(?!.*\bmg\b)",
    re.MULTILINE,
)


def product_on_label(label: str) -> str:
    """The drug, strength and form, such as "Acetaminophen 500 mg caplets", in the label's words.

    Refused if the label is for several drugs, or if we can't read it.
    """
    found = _ONE_ACTIVE_INGREDIENT.search(label)
    if found is None:
        raise ValueError(f"no single drug and strength found on the label: {label[:80]}")
    return f"{found['drug_and_strength']} {found['form']}s"


def is_unchanged(source: LicensedSource, text: str, quote: Optional[str]) -> bool:
    """Whether a line is its quote and nothing else, and the quote is on the page we stored.

    Shortening a quote counts as a change, because it can change the meaning.
    """
    if quote is None or not is_word_for_word(quote, source.text):
        return False
    return same_words(text, line_quoting(source, quote))


def credit_for_line(source: LicensedSource, text: str, quote: Optional[str]) -> Credit:
    """The credit to show with a line as the patient reads it."""
    if is_unchanged(source, text, quote):
        return credit_for_quote(source)
    return credit_for_rewording(source)


def note_below_line(source: LicensedSource, text: str, quote: Optional[str]) -> Optional[Note]:
    """Whose words a line is, for right below it. None if it is reworded or nobody asks for it.

    An unlisted licence has no note instead of an error: the patient still needs the line.
    """
    terms = _TERMS.get(source.licence)
    if terms is None or terms.quote_note is None or not is_unchanged(source, text, quote):
        return None
    is_on_the_web = re.match(r"https?://", source.url or "") is not None
    return Note(
        text=terms.quote_note.format(s=source),
        link=source.url if is_on_the_web else None,
        hint=terms.quote_note_hint,
    )


def credit_for_quote(source: LicensedSource) -> Credit:
    """The credit for the source's own words, such as a passage shown to the reviewer."""
    terms = _terms(source.licence)
    return Credit(
        text=terms.quote_credit.format(s=source),
        link=source.url if terms.quote_links_to_page else None,
        licence_notice=terms.quote_notice,
        licence_link=terms.licence_link,
    )


def credit_for_rewording(source: LicensedSource) -> Credit:
    """The credit for our wording of a source. Refused if its text must be quoted exactly."""
    terms = _terms(source.licence)
    if terms.rewording_credit is None:
        raise RewordingNotAllowed(f"“{source.title}” may only be quoted word for word")
    return Credit(
        text=terms.rewording_credit.format(s=source),
        link=source.url if terms.rewording_links_to_page else None,
        licence_notice=terms.rewording_notice,
        licence_link=terms.licence_link,
    )


def credit_to_store(source: LicensedSource) -> Credit:
    """The credit kept with a source, for a page that shows one credit per source.

    Where rewording is allowed this is the reworded credit, so that such a page can
    never name the NHS as the source of our wording.
    """
    return credit_for_rewording(source) if may_reword(source.licence) else credit_for_quote(source)


def is_overdue_for_review(source: LicensedSource, today: date) -> bool:
    """Whether a page has passed the date its publisher set for checking it again."""
    return source.review_due_on is not None and source.review_due_on < today


def _terms(licence: str) -> _Terms:
    return _TERMS[Licence(licence)]
