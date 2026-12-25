from datetime import date

import pytest

from core.licences import (
    OPEN_GOVERNMENT_LICENCE,
    Licence,
    RewordingNotAllowed,
    covers_page,
    credit_for_line,
    credit_for_quote,
    credit_for_rewording,
    credit_to_store,
    is_overdue_for_review,
    may_reword,
)
from db.models import Source

BATHS = "do not have a bath for the first 2 weeks, or until the wound has healed"
NHS_PAGE = "https://www.nhs.uk/tests-and-treatments/laparoscopy/"


def make_source(licence: str, **changes) -> Source:
    values = {
        "publisher": "Smith J, Lee K. Knee Journal",
        "title": "Driving after surgery",
        "url": "https://doi.org/10.1000/example",
        "text": f"Don’t\n- {BATHS}\n- do not smoke",
        "fetched_on": date(2026, 12, 25),
        "last_reviewed_on": date(2024, 10, 4),
    }
    return Source(licence=licence, **values | changes)


@pytest.fixture
def nhs() -> Source:
    return make_source(Licence.nhs, publisher="NHS website", url=NHS_PAGE)


# NHS


def test_unchanged_nhs_text_is_credited_to_the_nhs(nhs: Source):
    credit = credit_for_line(nhs, text=BATHS, quote=BATHS)
    assert credit.text == "Information from the NHS website, as at 251226."


def test_unchanged_nhs_text_links_to_its_page(nhs: Source):
    assert credit_for_line(nhs, text=BATHS, quote=BATHS).link == NHS_PAGE


def test_unchanged_nhs_text_states_its_licence(nhs: Source):
    credit = credit_for_line(nhs, text=BATHS, quote=BATHS)
    assert (credit.licence_notice, credit.licence_link) == (
        "Information from the NHS website is licensed under the Open Government Licence v3.0.",
        OPEN_GOVERNMENT_LICENCE,
    )


@pytest.mark.parametrize(
    ("text", "quote"),
    [
        pytest.param("Don’t take a bath for the first 2 weeks.", BATHS, id="reworded"),
        pytest.param("do not have a bath", BATHS, id="shortened"),
        pytest.param("Don’t take a bath.", "Don’t take a bath.", id="quote not on the page"),
        pytest.param(BATHS, None, id="no quote"),
    ],
)
def test_changed_nhs_text_never_names_the_nhs(nhs: Source, text: str, quote: str | None):
    assert str(credit_for_line(nhs, text, quote)) == (
        "Contains public sector information licensed under the Open Government Licence v3.0. "
        + OPEN_GOVERNMENT_LICENCE
    )


def test_credit_stored_with_an_nhs_page_does_not_name_the_nhs(nhs: Source):
    assert "NHS" not in str(credit_to_store(nhs))


# Exact quotes only


@pytest.mark.parametrize("licence", [Licence.ahrq, Licence.openfda])
def test_exact_only_text_cannot_be_reworded(licence: Licence):
    assert not may_reword(licence)


@pytest.mark.parametrize("licence", [Licence.ahrq, Licence.openfda])
def test_exact_only_text_has_no_credit_once_changed(licence: Licence):
    with pytest.raises(RewordingNotAllowed, match="word for word"):
        credit_for_line(make_source(licence), text="No baths.", quote=BATHS)


def test_ahrq_credit_names_the_booklet():
    booklet = make_source(Licence.ahrq, publisher="AHRQ", title="Recovering, Pub. No. 1")
    assert credit_for_quote(booklet).text == "AHRQ, “Recovering, Pub. No. 1”."


def test_drug_label_credit_gives_its_name_and_date():
    label = make_source(Licence.openfda, title="ibuprofen 200 mg caplets (openFDA set 1)")
    assert credit_for_quote(label).text.startswith(
        "US drug label: ibuprofen 200 mg caplets (openFDA set 1), dated October 4, 2024."
    )


# Other licences


@pytest.mark.parametrize("licence", [Licence.cc_by_2, Licence.cc_by_3, Licence.cc_by_4])
def test_cc_by_credit_names_the_paper_and_its_licence(licence: Licence):
    credit = credit_for_quote(make_source(licence))
    assert (credit.text, credit.licence_notice) == (
        "Smith J, Lee K. Knee Journal, “Driving after surgery”.",
        f"Licensed under {licence}.",
    )


def test_cc_by_credit_says_when_changes_were_made():
    credit = credit_for_rewording(make_source(Licence.cc_by_4))
    assert credit.licence_notice == "Licensed under CC BY 4.0. Changes were made."


@pytest.mark.parametrize("licence", [Licence.niddk, Licence.medlineplus])
def test_public_domain_credit_says_when_text_was_adapted(licence: Licence):
    assert credit_for_rewording(make_source(licence)).text.startswith("Adapted from ")


@pytest.mark.parametrize("text", [BATHS, "No baths."])
def test_the_clinics_own_lines_are_credited_to_the_clinic(text: str):
    assert str(credit_for_line(make_source("clinic", url=None), text, BATHS)) == "Your clinic"


@pytest.mark.parametrize("licence", ["CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-SA 4.0", ""])
def test_unlisted_licence_has_no_credit(licence: str):
    with pytest.raises(ValueError, match="is not a valid Licence"):
        credit_for_quote(make_source(licence))


# Which pages a licence covers


@pytest.mark.parametrize(
    "licence", [licence for licence in Licence if licence is not Licence.nhs]
)
def test_nhs_page_cannot_be_claimed_under_another_licence(licence: Licence):
    assert not covers_page(licence, NHS_PAGE)


def test_medlineplus_topic_summary_is_public_domain():
    assert covers_page(Licence.medlineplus, "https://medlineplus.gov/kneereplacement.html")


def test_medlineplus_encyclopedia_is_not_public_domain():
    page = "https://medlineplus.gov/ency/patientinstructions/000170.htm"
    assert not covers_page(Licence.medlineplus, page)


# Review dates


@pytest.mark.parametrize(
    ("today", "overdue"), [(date(2026, 12, 20), False), (date(2026, 12, 21), True)]
)
def test_page_is_overdue_from_the_day_after_its_review_was_due(today: date, overdue: bool):
    page = make_source(Licence.nhs, review_due_on=date(2026, 12, 20))
    assert is_overdue_for_review(page, today) is overdue


def test_page_with_no_review_date_is_never_overdue():
    page = make_source(Licence.niddk, review_due_on=None)
    assert not is_overdue_for_review(page, date(2099, 1, 1))
