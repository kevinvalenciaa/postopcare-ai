"""The list of surgeries, and the search for a typed name in it."""

import pytest

from core.surgeries import AskWhich, Match, find_surgery, listed_surgeries, surely_named
from core.surgeries.catalog import Catalog, load_catalog
from core.surgeries.search import SurgerySearch
from ingestion.source_importer import load_packets, packet_for
from tests.typed_names import SETS, Outcome, best_outcome, meaning, outcome_of

TYPED_NAMES = [each for typed_names in SETS.values() for each in typed_names]
SURGERIES = listed_surgeries()
BODY_PARTS = sorted({part for surgery in SURGERIES for part in surgery.body_parts})
HERNIA_REPAIRS = [
    "inguinal-hernia-repair",
    "umbilical-hernia-repair",
    "incisional-hernia-repair",
    "hiatal-hernia-repair",
]


def found(typed: str) -> str | list[str] | None:
    return meaning(find_surgery(typed))


def sources_for(typed: str) -> str | None:
    """The name of the surgery whose published sources a sheet would be compared with."""
    answer = find_surgery(typed)
    packet = packet_for(answer.surgery.id) if isinstance(answer, Match) else None
    return packet.name if packet else None


# The list


def test_every_surgery_is_found_by_each_of_its_names():
    for surgery in SURGERIES:
        assert {found(name) for name in surgery.all_names} == {surgery.id}


def test_every_surgery_is_found_by_its_id():
    assert [found(surgery.id) for surgery in SURGERIES] == [surgery.id for surgery in SURGERIES]


OLDER_NAMES = {
    "Keyhole gallbladder removal": "keyhole-gallbladder-removal",
    "Keyhole appendix removal": "keyhole-appendix-removal",
    "Open appendix removal": "open-appendix-removal",
    "Keyhole hysterectomy": "keyhole-hysterectomy",
    "ACL repair": "acl-repair",
    "Lower back fusion": "lower-back-fusion",
    "Lower back disc removal": "lower-back-disc-removal",
    "Lower back decompression": "lower-back-decompression",
    "Neck disc removal and fusion": "neck-disc-removal-and-fusion",
    "Partial colon removal": "partial-colon-removal",
    "Prostate trimming (TURP)": "turp",
    "Kidney stone removal with a scope": "ureteroscopy",
    "Shock waves for kidney stones": "shock-wave-lithotripsy",
    "Aortic valve replacement by catheter": "aortic-valve-replacement-by-catheter",
    "Carotid artery cleaning": "carotid-endarterectomy",
}


@pytest.mark.parametrize("name", OLDER_NAMES)
def test_older_plain_name_is_still_found(name: str):
    assert found(name) == OLDER_NAMES[name]


def test_no_plain_name_is_british():
    assert [each.name for each in SURGERIES if "keyhole" in each.name.lower()] == []


@pytest.mark.parametrize(
    "name", ["concussion", "ankle fracture", "kidney stones", "wrist fracture"]
)
def test_no_treatment_without_an_operation_is_listed(name: str):
    assert find_surgery(name) not in [Match(surgery) for surgery in SURGERIES]


def small_catalog(**changes) -> Catalog:
    surgeries = [
        {
            "id": part,
            "name": f"{part} repair",
            "medical_names": [f"{part}plasty"],
            "specialty": "X",
            "body_parts": [part],
        }
        for part in ("toe", "nail")
    ]
    parts = {
        "surgeries": surgeries,
        "unclear_names": [],
        "not_operations": [],
        "same_words": {},
        "not_misspellings": [],
    }
    return Catalog.model_validate(parts | changes)


def test_name_with_two_meanings_is_refused():
    unclear = [{"names": ["repair of the toe"], "could_be": ["nail"]}]
    with pytest.raises(ValueError, match="two meanings"):
        SurgerySearch(small_catalog(unclear_names=unclear))


def test_choice_that_is_not_listed_is_refused():
    with pytest.raises(ValueError, match="no surgery has the id foot"):
        small_catalog(unclear_names=[{"names": ["foot repair"], "could_be": ["foot"]}])


# What clinicians type


@pytest.mark.parametrize("each", TYPED_NAMES, ids=lambda each: each["typed"])
def test_typed_name_is_never_answered_wrong(each: dict):
    assert outcome_of(each["typed"], each["means"]) is not Outcome.wrong


@pytest.mark.parametrize("each", TYPED_NAMES, ids=lambda each: each["typed"])
def test_typed_name_is_found_unless_it_is_a_known_miss(each: dict):
    expected = each.get("miss", best_outcome(each["means"]))
    assert outcome_of(each["typed"], each["means"]) == expected


@pytest.mark.parametrize(
    "typed",
    [
        "TOTAL KNEE REPLACEMENT",
        "replacement of the knee",
        "Knee, total replacement",
        "Right total knee replacement",
        "Rt TKR",
        "TKR right knee",
        "s/p T.K.R.",
        "knee replacement surgery",
        "knee-replacement procedure",
        "patient's knee replacement",
        "had her knee replaced",
    ],
)
def test_case_order_and_words_that_change_nothing_are_forgiven(typed: str):
    assert found(typed) == "knee-replacement"


@pytest.mark.parametrize(
    ("typed", "meant"),
    [
        ("galbladder removal", ["keyhole-gallbladder-removal", "open-gallbladder-removal"]),
        ("lap cholecystecomy", "keyhole-gallbladder-removal"),
        ("tonsilectomy", "tonsil-removal"),
        ("cesarian section", "c-section"),
        ("rigth knee replacment", "knee-replacement"),
        ("concusion", "not_an_operation"),
        ("heart bypas", "heart-bypass"),
    ],
)
def test_small_misspelling_is_forgiven(typed: str, meant: str | list[str]):
    assert found(typed) == meant


@pytest.mark.parametrize(
    "typed",
    [
        "tonsillotomy",
        "colostomy",
        "colpectomy",
        "cervical corpectomy",
        "urethroscopy",
        "pacemaker infection",
        "pacemaker inspection",
        "angle surgery",
        "thr repair",
    ],
)
def test_word_that_only_looks_misspelled_is_left_alone(typed: str):
    assert found(typed) is None


@pytest.mark.parametrize(
    ("typed", "choices"),
    [
        ("hernia repair", HERNIA_REPAIRS),
        ("right hernia surgery", HERNIA_REPAIRS),
        ("IHR", ["inguinal-hernia-repair", "incisional-hernia-repair"]),
        ("carpal tunnel", ["carpal-tunnel-release"]),
    ],
)
def test_unclear_name_asks_which(typed: str, choices: list[str]):
    assert found(typed) == choices


@pytest.mark.parametrize("part", BODY_PARTS)
def test_body_part_alone_asks_about_every_surgery_on_it(part: str):
    assert found(part) == [each.id for each in SURGERIES if part in each.body_parts]


@pytest.mark.parametrize("part", ["knee", "hip", "shoulder", "gallbladder", "back", "heart"])
def test_surgery_on_a_body_part_asks_the_same(part: str):
    assert found(f"{part} surgery") == found(part)


@pytest.mark.parametrize(
    ("typed", "meant"),
    [
        ("L4-L5 discectomy", "lower-back-disc-removal"),
        ("ACDF C5-6", "neck-disc-removal-and-fusion"),
        ("C5-C6 microdiscectomy", None),
    ],
)
def test_spine_level_says_which_part_of_the_back(typed: str, meant: str | None):
    assert found(typed) == meant


@pytest.mark.parametrize(
    ("typed", "meant"),
    [
        ("Hernia repair (inguinal)", "inguinal-hernia-repair"),
        ("Gallbladder removal (lap chole)", "keyhole-gallbladder-removal"),
        (
            "Gallbladder removal (cholecystectomy, right side)",
            ["keyhole-gallbladder-removal", "open-gallbladder-removal"],
        ),
        ("Hernia repair (TKR)", None),
        ("Total knee replacement (revision)", None),
        ("Total knee replacement (hip)", None),
        ("Resurfacing (hip)", None),
        ("Laminectomy (neck)", None),
        ("Concussion (mTBI)", "not_an_operation"),
    ],
)
def test_every_part_of_a_name_with_brackets_counts(typed: str, meant: str | list[str] | None):
    assert found(typed) == meant


@pytest.mark.parametrize("typed", ["", "Right", "()", "the", "surgery", "replacement", "!?"])
def test_name_that_says_too_little_finds_nothing(typed: str):
    assert find_surgery(typed) is None


@pytest.mark.parametrize(
    "typed", ["ankle fracture", "broken ankle", "wrist fx", "Colles' fracture"]
)
def test_fracture_is_no_operation(typed: str):
    assert found(typed) == "not_an_operation"


def test_misspelled_name_is_not_surely_a_surgery():
    assert (surely_named("TKR").id, surely_named("knee replacment")) == ("knee-replacement", None)


# Names that had published sources before there was one list

NAMES_WITH_SOURCES = {
    "Knee replacement": [
        "knee replacement surgery", "total knee replacement", "total knee replacement surgery",
        "TKR", "knee arthroplasty", "total knee arthroplasty", "TKA", "TOTAL KNEE ARTHROPLASTY",
        "Right total knee replacement", "Total knee replacement, left", "LEFT TKA",
        "Right-sided knee replacement", "Both knee replacements", "Total knee replacement (right)",
        "Total knee replacement (TKR)", "Bilateral total knee arthroplasty (TKA)",
        "Left total knee replacement [left TKR]", "TKR (total knee replacement)",
    ],
    "Laparoscopic gallbladder removal": [
        "keyhole gallbladder surgery", "keyhole gallbladder removal",
        "laparoscopic gallbladder surgery", "laparoscopic cholecystectomy", "lap cholecystectomy",
        "lap chole", " Lap  Chole ", "lap-chole", "Laparoscopic cholecystectomy (lap chole)",
    ],
    "Inguinal hernia repair": [
        "inguinal hernia surgery", "open inguinal hernia repair",
        "laparoscopic inguinal hernia repair", "inguinal herniorrhaphy", "inguinal hernioplasty",
        "Bilateral inguinal hernia repair",
    ],
}  # fmt: skip


@pytest.mark.parametrize("surgery", NAMES_WITH_SOURCES)
def test_sources_are_still_found_by_every_name(surgery: str):
    names = [surgery, *NAMES_WITH_SOURCES[surgery]]
    assert {name: sources_for(name) for name in names} == dict.fromkeys(names, surgery)


@pytest.mark.parametrize(
    "name",
    [
        "Hernia repair",
        "Gallbladder removal",
        "Cholecystectomy",
        "Open cholecystectomy",
        "Partial knee replacement",
        "Hip replacement",
        "Knee surgery",
        "Knee",
        "Gallbladder",
        "Right hernia repair",
        "Right partial knee replacement",
        "Total knee replacement (revision)",
        "Total knee replacement (TKR) and hip replacement",
        "Total knee replacement (lap chole)",
        "Hernia repair (TKR)",
        "Right",
        "()",
        "",
    ],
)
def test_name_that_may_mean_another_surgery_has_no_sources(name: str):
    assert sources_for(name) is None


def test_every_surgery_with_sources_is_listed():
    assert {packet.name for packet in load_packets().values()} <= {each.name for each in SURGERIES}


def test_every_unclear_name_asks():
    names = [name for unclear in load_catalog().unclear_names for name in unclear.names]
    assert all(isinstance(find_surgery(name), AskWhich) for name in names)
