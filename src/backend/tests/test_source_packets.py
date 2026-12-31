"""The packets this repository ships."""

import re
from datetime import date

import pytest
from sqlalchemy.orm import Session

from core.licences import Licence, credit_for_line, is_overdue_for_review
from core.surgeries import surgery_by_id
from core.wording import is_word_for_word
from db.guides import start_draft
from db.models import Guide, Option, Topic
from ingestion.source_importer import (
    Packet,
    SuggestedLine,
    add_sources,
    load_packets,
    packet_for,
)

PACKETS = load_packets()
SURGERIES = ["inguinal_hernia_repair", "keyhole_gallbladder_removal", "knee_replacement"]
SUGGESTED_LINES = [
    pytest.param(line, id=f"{surgery}: {line.text[:40]}")
    for surgery, packet in PACKETS.items()
    for line in packet.suggested_lines
]

REQUIRED_TOPICS = {
    Topic.pain,
    Topic.nausea,
    Topic.bleeding,
    Topic.infection,
    Topic.food,
    Topic.activity,
    Topic.lifting,
    Topic.showering,
    Topic.driving,
    Topic.work,
    Topic.clot_signs,
    Topic.follow_up,
}
TOPICS_WITHOUT_A_LINE = {
    # Work: one source says 3 to 5 days, the other at least 1 to 2 weeks. The surgeon has to choose.
    # Lifting: the source says "heavy" and gives no pounds.
    "inguinal_hernia_repair": {Topic.work, Topic.lifting, Topic.follow_up},
    # Lifting: the same. Only the clinic knows when its own follow-up visit is.
    "keyhole_gallbladder_removal": {Topic.lifting, Topic.follow_up},
    "knee_replacement": {Topic.follow_up},
}
# Read against its passage, each of these speaks to no other patient.
FROM_DRUG_LABELS = {"acetaminophen-daily-limit": Option.acetaminophen}
LINES_FOR_SOME = {
    "inguinal_hernia_repair": FROM_DRUG_LABELS,
    # Its page also names stitches that dissolve, which this line would be wrong about.
    "keyhole_gallbladder_removal": {"stitches-out": Option.stitches, **FROM_DRUG_LABELS},
    "knee_replacement": {"ahrq-blood-thinner": Option.blood_thinner, **FROM_DRUG_LABELS},
}
REWORDED_LINES = [line for line in SUGGESTED_LINES if line.values[0].wording]

GALLBLADDER_SHEET = [
    "You may shower after 24 hours.",
    "No heavy lifting.",
    "Avoid stairs for 2 days.",
    "Take your pain medicine as prescribed. Don't drive while taking opioids.",
    "Keep the cuts dry for 2 days.",
    "Eat small meals at first.",
    "Desk work is usually fine after 1 to 2 weeks.",
    "Call us for a fever over 101°F, worse pain, pus from a cut, a swollen or painful leg, "
    "yellow skin or eyes, or if you keep throwing up.",
    "Call 911 for chest pain or trouble breathing.",
    "See us in 2 weeks.",
]
UK_TERMS = r"\b(999|111|GP|A&E|NHS|paracetamol|tummy|kg|physiotherapist)\b|°C"
UK_PHONE_NUMBERS = {"999", "111"}
LENGTH_OF_TIME = r"\b(hours?|days?|weeks?|months?)\b"
COUNTS_FROM_TODAY = r"\b(today|tonight|tomorrow|now|yet|at first|next (day|week|month))\b"


@pytest.fixture
def gallbladder() -> Packet:
    return PACKETS["keyhole_gallbladder_removal"]


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d[\d,.]*\d|\d", text)) - UK_PHONE_NUMBERS


def test_there_is_a_packet_for_each_surgery():
    assert sorted(PACKETS) == SURGERIES


@pytest.mark.parametrize("surgery", SURGERIES)
def test_packet_has_the_name_from_the_list(surgery: str):
    listed = surgery_by_id(surgery.replace("_", "-"))
    assert packet_for(listed.id).name == listed.name


@pytest.mark.parametrize("surgery_id", ["hip-replacement", None])
def test_surgery_without_a_file_has_no_packet(surgery_id: str | None):
    assert packet_for(surgery_id) is None


@pytest.mark.parametrize("surgery", SURGERIES)
def test_packet_and_drug_labels_load_into_a_draft(session: Session, surgery: str):
    draft = start_draft(session, Guide(operation_name=PACKETS[surgery].name))
    add_sources(session, draft, PACKETS[surgery])
    session.commit()

    copied = [source.url for source in draft.sources]
    assert copied == [source.url for source in PACKETS[surgery].sources]


@pytest.mark.parametrize("surgery", SURGERIES)
def test_every_surgery_gets_both_drug_labels(surgery: str):
    sources = PACKETS[surgery].sources
    labels = [source.id for source in sources if source.licence is Licence.openfda]
    assert labels == ["label-acetaminophen", "label-ibuprofen"]


@pytest.mark.parametrize("surgery", SURGERIES)
def test_every_passage_is_word_for_word_on_its_page(surgery: str):
    changed = [
        passage.id
        for passage in PACKETS[surgery].passages
        if not is_word_for_word(passage.text, passage.source.text)
    ]
    assert changed == []


@pytest.mark.parametrize("label", ["label-acetaminophen", "label-ibuprofen"])
def test_each_point_on_a_drug_label_starts_a_line(label: str, gallbladder: Packet):
    page = next(source for source in gallbladder.sources if source.id == label)
    passages = [passage for passage in gallbladder.passages if passage.source is page]
    text = "\n".join([page.text, *(passage.text for passage in passages)])
    assert text.count("•") == text.count("\n•")


def test_page_used_by_several_surgeries_is_the_same_in_each():
    pages = {source for packet in PACKETS.values() for source in packet.sources}
    urls = [page.url for page in pages]
    assert len(urls) == len(set(urls))


def test_laparoscopy_page_is_overdue_on_25_december_2026(session: Session, gallbladder: Packet):
    draft = start_draft(session, Guide(operation_name=gallbladder.name))
    add_sources(session, draft, gallbladder)
    overdue = [
        page.title for page in draft.sources if is_overdue_for_review(page, date(2026, 12, 25))
    ]
    assert overdue == ["Laparoscopy (keyhole surgery)"]


@pytest.mark.parametrize(
    ("surgery", "question", "answers"),
    [
        (
            "keyhole_gallbladder_removal",
            "When can they first shower?",
            ["first 24 hours", "48 hours after surgery"],
        ),
        (
            "inguinal_hernia_repair",
            "When can they go back to work?",
            ["within 3 to 5 days", "at least 1 to 2 weeks"],
        ),
        ("knee_replacement", "When can they drive?", ["at least 6 weeks", "4 to 8 weeks"]),
    ],
)
def test_known_disagreements_are_included(surgery: str, question: str, answers: list[str]):
    found = {item.question: item.passages for item in PACKETS[surgery].disagreements}[question]
    assert all(answer in passage.text for answer, passage in zip(answers, found, strict=True))


def test_rows_only_about_hips_are_not_for_knee_patients():
    [booklet] = [each for each in PACKETS["knee_replacement"].sources if each.id == "ahrq-knee"]
    about_hips = [row for row in booklet.text.splitlines() if "hip" in row.lower()]
    assert booklet.for_others == tuple(row for row in about_hips if "knee" not in row.lower())


# Suggested lines


def test_sheet_is_offered_only_the_gallbladder_lines_it_lacks(gallbladder: Packet):
    offered = [(line.option, line.text) for line in gallbladder.lines_to_offer(GALLBLADDER_SHEET)]
    assert offered[:-1] == [
        (None, "Have someone stay with you for the first 24 hours after surgery."),
        (None, "Get exercise a few times a day. Walking is good."),
        (
            None,
            "Don’t put the cuts under water, such as in a bath or pool, "
            "until they have completely healed or we say it’s safe.",
        ),
        (
            None,
            "After surgery, you may feel more tired than normal, have shoulder pain, "
            "or have bruises around the cuts.",
        ),
        (None, "Don’t drive until you can brake hard without any pain or discomfort."),
        (Option.stitches, "Your stitches need to come out at a follow-up visit."),
        (None, "Call us right away if there is bleeding around your cuts."),
        (
            Option.acetaminophen,
            "Acetaminophen 500 mg caplets: “do not take more than 6 caplets in 24 hours, "
            "unless directed by a doctor”",
        ),
    ]
    option, text = offered[-1]
    assert option is None
    assert text.startswith(
        "Ibuprofen 200 mg caplets: “Stomach bleeding warning: This product contains an NSAID"
    )


def test_braking_line_is_not_offered_once_the_sheet_mentions_braking(gallbladder: Packet):
    sheet = [*GALLBLADDER_SHEET, "You can drive once you can brake without pain."]
    before, after = gallbladder.lines_to_offer(GALLBLADDER_SHEET), gallbladder.lines_to_offer(sheet)
    assert [line.passage.id for line in before if line not in after] == ["drive-when-you-can-brake"]


@pytest.mark.parametrize(
    ("surgery", "line"),
    [
        ("knee_replacement", "Do NOT drive until your surgeon says it’s OK."),
        (
            "inguinal_hernia_repair",
            "Don’t drive after surgery until you’ve checked with us and your insurance company "
            "that you’re allowed to drive again.",
        ),
    ],
)
def test_driving_line_is_still_offered_once_its_blank_has_a_number(surgery: str, line: str):
    sheet = ["Don’t drive for 6 weeks after surgery."]
    assert line in [each.text for each in PACKETS[surgery].lines_to_offer(sheet)]


@pytest.mark.parametrize(
    ("surgery", "line"),
    [
        ("knee_replacement", "Don’t drive for 6 weeks, or until your surgeon says it’s OK."),
        ("inguinal_hernia_repair", "Ask your insurance company when you can drive again."),
    ],
)
def test_driving_line_is_not_offered_once_a_line_says_it(surgery: str, line: str):
    offered = PACKETS[surgery].lines_to_offer([line])
    assert not any(each.topic is Topic.driving for each in offered)


def test_limit_for_another_drug_does_not_hide_the_acetaminophen_limit(gallbladder: Packet):
    offered = gallbladder.lines_to_offer(["Ibuprofen: do not exceed 6 caplets in 24 hours."])
    assert "acetaminophen-daily-limit" in [line.passage.id for line in offered]


@pytest.mark.parametrize("surgery", SURGERIES)
def test_lines_already_added_are_not_offered_again(surgery: str):
    added = [line.text for line in PACKETS[surgery].suggested_lines]
    assert PACKETS[surgery].lines_to_offer(added) == []


@pytest.mark.parametrize("surgery", SURGERIES)
def test_every_required_topic_has_a_line_for_all_patients(surgery: str):
    for_everyone = {line.topic for line in PACKETS[surgery].suggested_lines if not line.option}
    assert REQUIRED_TOPICS - for_everyone == TOPICS_WITHOUT_A_LINE[surgery]


@pytest.mark.parametrize("surgery", SURGERIES)
def test_line_for_some_patients_does_not_hide_a_line_for_all(surgery: str):
    for_some = [line.text for line in PACKETS[surgery].suggested_lines if line.option]
    for_everyone = [line for line in PACKETS[surgery].suggested_lines if not line.option]
    offered = PACKETS[surgery].lines_to_offer(for_some)
    assert [line for line in for_everyone if line not in offered] == []


@pytest.mark.parametrize("surgery", SURGERIES)
def test_only_a_text_for_no_other_patient_is_for_some(surgery: str):
    lines = PACKETS[surgery].suggested_lines
    for_some = {line.passage.id: line.option for line in lines if line.option}
    assert for_some == LINES_FOR_SOME[surgery]


@pytest.mark.parametrize("line", SUGGESTED_LINES)
def test_line_has_a_credit(line: SuggestedLine):
    assert credit_for_line(line.passage.source, line.text, line.passage.text).text


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_wording_adds_no_number(line: SuggestedLine):
    assert numbers(line.text) <= numbers(line.passage.text)


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_wording_keeps_every_number_of_its_sentence(line: SuggestedLine):
    is_one_item_of_a_list = "\n- " in line.passage.text
    assert is_one_item_of_a_list or numbers(line.text) == numbers(line.passage.text)


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_wording_counts_time_from_the_surgery(line: SuggestedLine):
    gives_a_time = re.search(LENGTH_OF_TIME, line.text)
    assert not gives_a_time or re.search("after surgery", line.text, re.IGNORECASE)


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_wording_never_counts_from_today(line: SuggestedLine):
    assert re.search(COUNTS_FROM_TODAY, line.text, re.IGNORECASE) is None


@pytest.mark.parametrize("line", SUGGESTED_LINES)
def test_wording_is_for_us_readers(line: SuggestedLine):
    assert re.search(UK_TERMS, line.text) is None


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_wording_keeps_do_not(line: SuggestedLine):
    forbids = re.compile(r"(do not|don’t) ", re.IGNORECASE)
    assert bool(forbids.match(line.text)) is bool(forbids.match(line.passage.text))


@pytest.mark.parametrize("line", REWORDED_LINES)
def test_do_not_line_is_one_sentence(line: SuggestedLine):
    """So the whole line can go under a heading such as "Avoid"."""
    sentences = re.split(r"(?<=[.!?])\s+", line.text)
    assert not line.text.startswith("Don’t") or len(sentences) == 1
