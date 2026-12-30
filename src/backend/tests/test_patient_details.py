import pytest

from core.patient_details import DetailKind, find_patient_details, without_confirmed

DETAILS = [
    ("Patient name: Jane Roe", DetailKind.label, "Patient name: Jane Roe"),
    ("PATIENT: Jane Roe", DetailKind.label, "PATIENT: Jane Roe"),
    ("Name: Jane Roe", DetailKind.label, "Name: Jane Roe"),
    ("DOB: 4/12/1960", DetailKind.label, "DOB: 4/12/1960"),
    ("Date of birth ______", DetailKind.label, "Date of birth ______"),
    ("MRN 00123456", DetailKind.label, "MRN 00123456"),
    ("Chart no. 48213", DetailKind.record_number, "Chart no. 48213"),
    ("Account #: 884-2213", DetailKind.record_number, "Account #: 884-2213"),
    ("See 123-45-6789 on file", DetailKind.record_number, "123-45-6789"),
    ("Write to jane.roe@example.com", DetailKind.email, "jane.roe@example.com"),
    ("Your visit is on 3/14/2026", DetailKind.date, "3/14/2026"),
    ("Your visit is on 03-14-26.", DetailKind.date, "03-14-26"),
    ("Surgery 2026-03-14", DetailKind.date, "2026-03-14"),
    ("Come back March 14th", DetailKind.date, "March 14th"),
    ("Come back on 14 March 2026", DetailKind.date, "14 March 2026"),
    ("Revised March 2026", DetailKind.date, "March 2026"),
    ("See us on 3/14", DetailKind.date, "3/14"),
]

NOT_DETAILS = [
    "Call us 24/7.",
    "Take 1/2 tablet.",
    "Take 1/2 to 1 tablet every 4-6 hours.",
    "Pain that is 10/10",
    "Rate your pain from 0-10.",
    "Call (402) 555-0136 or 402.555.0137.",
    "Call 4025550136, or 1-800-555-0100.",
    "Call 911.",
    "You may drive after 2 days.",
    "Rest for the first 24-48 hours.",
    "Walk 3-4 times a day.",
    "You may march in place.",
    "Fever over 100.4",
    "Tell every nurse the name of your surgeon.",
]


@pytest.mark.parametrize(("text", "kind", "found"), DETAILS)
def test_detail_is_found(text: str, kind: DetailKind, found: str):
    [detail] = find_patient_details(text)
    assert (detail.kind, detail.text) == (kind, found)


@pytest.mark.parametrize("text", NOT_DETAILS)
def test_ordinary_number_is_not_a_detail(text: str):
    assert find_patient_details(text) == ()


def test_detail_is_shown_with_the_words_around_it():
    [detail] = find_patient_details("Rest.\nYour visit is on 3/14/2026 at noon.\nWalk.")
    assert (detail.before, detail.after) == ("Your visit is on ", " at noon.")


def test_details_come_in_the_order_of_the_sheet():
    found = find_patient_details("On 3/14/2026 write to us@example.com about MRN 12345")
    assert [detail.kind for detail in found] == ["date", "email", "label"]


def test_confirmed_detail_is_no_longer_listed():
    found = find_patient_details("Revised March 2026")
    assert without_confirmed(found, found) == ()


def test_confirmation_covers_only_the_detail_that_was_shown():
    shown = find_patient_details("Revised March 2026")
    found = find_patient_details("Revised March 2026\nYour visit is on March 14, 2026")
    assert [detail.text for detail in without_confirmed(found, shown)] == [
        "March 14, 2026"
    ]


def test_same_date_in_another_place_needs_its_own_confirmation():
    shown = find_patient_details("Revised March 2026")
    found = find_patient_details("Revised March 2026\nSurgery in March 2026")
    assert [detail.before for detail in without_confirmed(found, shown)] == [
        "Surgery in "
    ]
