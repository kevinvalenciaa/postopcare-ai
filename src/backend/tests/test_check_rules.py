"""Each rule on one or two lines. The guides around them are left incomplete on purpose."""

from typing import Any, Optional

import pytest

from core.checks import Amount, Kind, Need, NumberBox
from core.checks.warning_signs import SIGNS
from db.models import ActionLevel
from tests.planted_faults import find_problems

GALLBLADDER = "keyhole_gallbladder_removal"
KNEE = "knee_replacement"
SHOWER_AFTER_48_HOURS = "surgery-shower"
NO_BATH_FOR_2_WEEKS = "keyhole-bath"
WAIT_TO_DRIVE = "drive"  # 6 weeks after a total knee replacement, 3 after a partial one
AHRQ_LIFTING = "ahrq-lifting"  # may not be reworded


def line(text: str, **fields: Any) -> dict[str, Any]:
    return {"topic": "other", "text": text, "origin": "clinician"} | fields


def quoting(passage: str, text: str, **fields: Any) -> dict[str, Any]:
    return {"topic": "other", "text": text, "passage": passage} | fields


def kinds(*lines: dict[str, Any], packet: Optional[str] = None) -> list[Kind]:
    """The kinds of problem on the lines, without what the guide lacks."""
    return [problem.kind for problem in problems(*lines, packet=packet)]


def problems(*lines: dict[str, Any], packet: Optional[str] = None):
    guide = {
        "packet": packet,
        "daytime_phone": "555-0100",
        "after_hours_phone": "555-0199",
        "lines": list(lines),
    }
    return [problem for problem in find_problems(guide) if problem.missing is None]


def missing(*lines: dict[str, Any], **phones: str) -> set[str]:
    guide = {"packet": None, "daytime_phone": "1", "after_hours_phone": "1", "lines": list(lines)}
    return {problem.key for problem in find_problems(guide | phones) if problem.missing}


# Numbers have to match the source


@pytest.mark.parametrize(
    ("passage", "text"),
    [
        (SHOWER_AFTER_48_HOURS, "You can shower 2 days after surgery."),
        (NO_BATH_FOR_2_WEEKS, "Don’t take a bath for the first 14 days after surgery."),
        ("back-to-work", "You may be able to go back to work 7 to 14 days after surgery."),
    ],
)
def test_same_time_in_another_unit_is_not_a_change(passage: str, text: str):
    assert kinds(quoting(passage, text), packet=GALLBLADDER) == []


@pytest.mark.parametrize(
    ("packet", "passage", "text"),
    [
        (GALLBLADDER, SHOWER_AFTER_48_HOURS, "You can shower 24 hours after surgery."),
        (GALLBLADDER, NO_BATH_FOR_2_WEEKS, "Don’t take a bath for the first week after surgery."),
        (GALLBLADDER, SHOWER_AFTER_48_HOURS, "You can shower after surgery."),
        (KNEE, WAIT_TO_DRIVE, "Wait up to 6 weeks to drive after a total knee replacement."),
        (
            KNEE,
            WAIT_TO_DRIVE,
            "Wait at least 3 weeks after a total knee replacement to drive, "
            "or 6 weeks after a partial one.",
        ),
    ],
    ids=["other number", "other unit", "no number", "opposite bound", "swapped"],
)
def test_changed_number_is_a_problem(packet: str, passage: str, text: str):
    assert kinds(quoting(passage, text), packet=packet) == [Kind.changed_number]


# So does every "do not"


def test_dropped_dont_is_a_problem():
    opposite = quoting(
        NO_BATH_FOR_2_WEEKS, "You can take a bath in the first 2 weeks after surgery."
    )
    assert kinds(opposite, packet=GALLBLADDER) == [Kind.dropped_dont]


def test_added_dont_is_a_problem():
    added = quoting("keyhole-move", "Don’t move around much.")
    assert Kind.dropped_dont in kinds(added, packet=GALLBLADDER)


@pytest.mark.parametrize(
    "text",
    [
        "Avoid baths for the first 2 weeks after surgery.",
        "No baths for the first 2 weeks after surgery.",
        "Wait 2 weeks after surgery before you take a bath.",
    ],
)
def test_dont_in_other_words_is_kept(text: str):
    assert kinds(quoting(NO_BATH_FOR_2_WEEKS, text), packet=GALLBLADDER) == []


def test_one_dropped_dont_of_two_is_a_problem():
    one_left = quoting(
        "ahrq-sports",
        "Any high-impact sports or activities where you could fall or get hit are off limits for "
        "good (permanently). - Do play sports where you could get hit or fall, like football, "
        "basketball, hockey, or soccer.",
    )
    assert kinds(one_left, packet=KNEE) == [Kind.dropped_dont]


def test_unless_we_told_you_not_to_is_kept():
    text = "You can shower 2 days after surgery, unless we told you not to."
    assert kinds(quoting(SHOWER_AFTER_48_HOURS, text), packet=GALLBLADDER) == []


def test_dropped_not_that_bans_nothing_is_a_problem():
    turned_around = quoting("stitches-dissolve", "Some stitches dissolve and need to be removed.")
    assert kinds(turned_around, packet=GALLBLADDER) == [Kind.dropped_dont]


# Quotes, licences and medicines


def test_quote_that_is_only_part_of_a_passage_is_a_problem():
    cut = quoting("keyhole-smoke", "Don’t smoke.", quote="do not smoke")
    assert kinds(cut, packet=GALLBLADDER) == [Kind.quote]


def test_quote_from_no_passage_is_a_problem():
    invented = quoting("keyhole-smoke", "Don’t smoke.", quote="do not smoke for a year")
    assert kinds(invented, packet=GALLBLADDER) == [Kind.quote]


def test_rewording_a_source_that_forbids_it_is_a_problem():
    reworded = quoting(AHRQ_LIFTING, "Do NOT lift anything that makes you strain.")
    found = problems(reworded, packet=GALLBLADDER)
    assert (Kind.source_rights, (Need.exact_words,)) in [(p.kind, p.needs) for p in found]


@pytest.mark.parametrize(
    "text",
    [
        "Take ibuprofen to help with any pain.",
        "Take 2 tablets to help with any pain.",
        "Take your medicine every 6 hours to help with any pain.",
    ],
    ids=["name", "dose", "schedule"],
)
def test_medicine_in_reworded_text_is_a_problem(text: str):
    assert Kind.medicine in kinds(quoting("keyhole-painkillers", text), packet=GALLBLADDER)


def test_line_the_clinician_wrote_is_not_compared_with_a_source():
    own = line("You may shower 24 hours after surgery.", topic="showering")
    assert kinds(own, packet=GALLBLADDER) == []


# The clinic's own lines


def test_clinic_line_no_source_covers_is_a_problem():
    herbal = line("Don’t take herbal tea for 3 days.", origin="clinic")
    assert kinds(herbal, packet=GALLBLADDER) == [Kind.no_source]


def test_clinic_line_with_another_limit_than_the_source_is_not_unsourced():
    shower = line("You may shower after 24 hours.", topic="showering", origin="clinic")
    assert kinds(shower, packet=GALLBLADDER) == []


def test_body_part_alone_is_not_a_source():
    binder = line("Wear an elastic belly binder.", origin="clinic")
    assert kinds(binder, packet=GALLBLADDER) == [Kind.no_source]


@pytest.mark.parametrize(
    "text", ["See us 2 weeks after surgery.", "See Dr. Lee 2 weeks after surgery."]
)
def test_follow_up_visit_needs_no_source(text: str):
    visit = line(text, topic="follow_up", origin="clinic")
    assert kinds(visit, packet=GALLBLADDER) == []


# Items stored with their list's introduction


def test_ban_after_an_introduction_needs_an_end():
    [problem] = problems(line("Do not: drive"))
    assert (problem.kind, problem.needs) == (Kind.vague, (Need.end,))


def test_ban_after_an_introduction_is_kept_from_its_source():
    kept = quoting(NO_BATH_FOR_2_WEEKS, "Do not: take a bath for the first 2 weeks after surgery")
    assert kinds(kept, packet=GALLBLADDER) == []


def test_ban_after_an_introduction_that_its_source_lacks_is_a_problem():
    added = quoting("keyhole-move", "Avoid: moving around")
    assert Kind.dropped_dont in kinds(added, packet=GALLBLADDER)


def test_ban_after_an_introduction_needs_a_source():
    tea = line("Avoid: herbal tea", origin="clinic")
    assert kinds(tea, packet=GALLBLADDER) == [Kind.no_source]


def test_item_with_another_time_after_an_introduction_is_a_contradiction():
    drive = line("You may drive 2 days after surgery.")
    assert kinds(line("Avoid: driving for 1 week"), drive) == [Kind.contradiction]


def test_heading_is_not_what_its_item_is_about():
    assert "missing:activity" in missing(line("Activity restrictions: no driving for 1 week"))


@pytest.mark.parametrize(
    ("text", "level", "sign"),
    [
        ("Call 911 if you have: chest pain", "call_911", "chest_pain"),
        ("Call us if your leg: is swollen", "call_clinic", "leg"),
        ("Call us if your pain: gets worse", "call_clinic", "worse_pain"),
    ],
)
def test_sign_after_an_introduction_is_covered(text: str, level: str, sign: str):
    lacking = " ".join(missing(line(text, action_level=level)))
    assert sign not in lacking


# Blanks nobody filled in


@pytest.mark.parametrize(
    "text",
    [
        "See Dr. ____ on ____",
        "Take ___ tablets",
        "Your visit is on [date]",
        "Do not drive for ___ days",
        "No heavy lifting (nothing over ___ lb)",
        "No stairs for [number of days]",
    ],
)
def test_line_with_blanks_is_one_problem(text: str):
    [problem] = problems(line(text, origin="clinic"), packet=GALLBLADDER)
    assert (problem.kind, problem.needs) == (Kind.blank, (Need.blank,))


def test_blank_for_the_fever_is_not_also_a_missing_temperature():
    fever = line("Call us for a fever over ____.", action_level="call_clinic")
    assert kinds(fever) == [Kind.blank]


def test_blank_for_the_time_is_not_also_an_unstated_day():
    assert kinds(line("Keep the cuts dry for ___ days.", last_day=3)) == [Kind.blank]


def test_blank_does_not_hide_the_wrong_action():
    weak = line("Call us at ____ if you have chest pain.", action_level="call_clinic")
    assert set(kinds(weak)) == {Kind.blank, Kind.warning_level}


# What is OK and what isn't, in one line


@pytest.mark.parametrize(
    "table",
    [
        "DO DON'T\nRest Lift a child",
        "DO\nDON'T\nRest\nLift a child",
        "First 2 weeks: DO DON'T\nFirst 2 weeks: Rest Lift a child",
        "Not allowed / Allowed\nLift a child / Rest",
        "✓ ✗\nRest Lift a child",
        "✓ YES\nRest\n✗ NO\nLift a child",
        "DO DON’T Rest Lift a child",
        "First 2 weeks: OK / Not OK Rest / Lift a child",
        "What to do What to avoid Rest Lift a child",
    ],
)
def test_table_without_its_columns_is_a_problem(table: str):
    [problem] = problems(line(table, origin="clinic"))
    assert (problem.kind, problem.needs) == (Kind.mixed_sides, (Need.one_side,))
    assert problem.message.startswith("This table lost its columns")


@pytest.mark.parametrize(
    "table",
    [
        "Activity\tYes\tNo\nLift a child\t\t✓",
        "Activity\tWeeks 1 to 2\tWeeks 3 to 6\nLift a child\tNo\tYes",
    ],
)
def test_table_that_kept_its_columns_asks_for_a_line_for_each_row(table: str):
    [problem] = problems(line(table, origin="clinic"))
    assert (problem.kind, problem.needs) == (Kind.mixed_sides, (Need.one_side,))
    assert problem.message.startswith("Patients can’t read this table as it is. Write a line")


@pytest.mark.parametrize("text", ["✓ Walk ✗ Smoke", "✅ Walk\n❌ Smoke"])
def test_line_with_a_tick_and_a_cross_is_a_problem(text: str):
    [problem] = problems(line(text, origin="clinic"))
    assert problem.kind is Kind.mixed_sides
    assert problem.message.startswith("This line has both a ✓ and a ✗")


@pytest.mark.parametrize("text", ["Avoid lifting, walking 3 times a day.", "Do not smoke, nap."])
def test_dont_that_may_add_a_step_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("It isn’t clear whether all of this line says what not to do")
    assert "Join a reason to its don’t with “because”." in problem.message


@pytest.mark.parametrize("text", ["Cannot pee", "Bleeding won't stop", "Not able to drink"])
def test_symptom_below_a_reason_to_call_is_no_unclear_dont(text: str):
    found = problems(line(text, action_level=ActionLevel.call_clinic))
    assert Kind.mixed_sides not in [each.kind for each in found]


@pytest.mark.parametrize("text", ["Avoid gum, fish oil.", "Do not smoke or nap."])
def test_dont_that_adds_no_step_is_not_unclear(text: str):
    assert Kind.mixed_sides not in [each.kind for each in problems(line(text))]


@pytest.mark.parametrize(
    "text",
    [
        "Do not:\nSmoke\nTake your pills with food",
        "Do not:\nSmoke\nCall us with questions.",
        "Do not: smoke. Kneel.",
        "Do not: smoke; take a bath",
    ],
)
def test_list_of_donts_without_a_clear_end_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("It isn’t clear where this list of don’ts ends")


@pytest.mark.parametrize(
    "text",
    [
        "Do not",
        "Never take",
        "Avoid the",
        "Keep it dry. Do not",
        "Do not kneel or",
        "Do not kneel for 6",
        "Do not kneel until your",
        "Do not\nOakwood Surgical Center\nput cream on it.",
        "Do not take Advil or\nCall us with questions.\nMotrin.",
    ],
)
def test_dont_that_stops_in_the_middle_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("This line has a “don’t” that stops in the middle")


@pytest.mark.parametrize(
    "text",
    [
        "Do not kneel",
        "Do not kneel.",
        "Do not kneel for 6 weeks",
        "Do not:\nKneel\nSmoke",
        "Do not\nKneel\nSmoke",
        "Do not kneel\n\nRest today.",
        "Can I kneel? No",
        "Call us if the bleeding does not stop",
    ],
)
def test_dont_with_its_end_does_not_stop_in_the_middle(text: str):
    messages = [problem.message for problem in problems(line(text))]
    assert not any("stops in the middle" in message for message in messages)


@pytest.mark.parametrize(
    "text",
    [
        "Walk ✗ Smoke",
        "Smoke ✗ Kneel ✗",
        "✗ Smoke. Kneel.",
        "✗ Smoke. Stay out of the pool.",
    ],
)
def test_cross_that_may_belong_to_other_words_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("It isn’t clear what the ✗ in this line crosses out")


@pytest.mark.parametrize("text", ["Smoke û", "Walk \uf0fd Smoke"])
def test_cross_from_word_that_was_not_read_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("Word draws a letter in this line as a ✓ or a ✗")


@pytest.mark.parametrize(
    "text", ["Ø smoking", "Walk daily, Ø smoking", "Smoking ø", "∅ smoking", "Øsmoking"]
)
def test_sign_that_can_mean_no_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message == "“Ø” can mean “no”. Write out what is OK and what isn’t."


@pytest.mark.parametrize(
    "text",
    [
        "Driving: 2 weeks",
        "Golf: 3 months",
        "Heavy lifting – 6 weeks",
        "Swimming (about 4 weeks)",
        "Return to work: 2 to 3 weeks",
        "Your activities: Driving: 2 weeks",
        "Driving: 2 weeks after surgery",
    ],
)
def test_activity_with_only_a_time_is_a_problem(text: str):
    [problem] = [each for each in problems(line(text)) if each.kind is Kind.mixed_sides]
    assert problem.message.startswith("This line gives an activity and a time, but not whether")


@pytest.mark.parametrize(
    "text",
    [
        "Do not: Driving: 2 weeks",
        "When you can go back to your activities: Driving: 2 weeks",
        "Driving: after 2 weeks",
        "Off work: 2 weeks",
        "Walking: 2 weeks",
        "Exercise: 30 minutes",
        "Sling: 6 weeks",
        "Antibiotics: 10 days",
    ],
)
def test_time_that_can_only_mean_one_thing_is_not_mixed(text: str):
    assert Kind.mixed_sides not in kinds(line(text))


def test_crosses_can_mark_the_signs_of_an_emergency():
    signs = line(
        "Call 911 if you have:\n✗ Chest pain\n✗ Trouble breathing", action_level="call_911"
    )
    assert Kind.mixed_sides not in kinds(signs)


@pytest.mark.parametrize(
    "text",
    [
        "DON'T: Lift a child",
        "Smoke ✗",
        "⛔ Call us first",
        "✗ Stop smoking",
        "Do not:\nSmoke\nKneel",
        "Do not: drive for 6 weeks. We will talk about it at your visit.",
        "DON'T DO\nLift a child",
        "✗ Lift a child",
        "OK to do:\n✓ Rest\n✓ Walk",
        "OK to do: rest. Not OK: lift a child.",
        "You can walk, but do not lift a child.",
        "You can avoid a clot by walking.",
        "Do's and don'ts: walk, but do not lift a child.",
        "Ask for Dr. Østergaard or Dr. Bjørn Ødegaard.",
        "Do NOT drink alcohol while you take pain medicine. It’s not safe.",
        "Off work: usually at least 1 to 2 weeks. Ask your surgeon how long you need.",
    ],
)
def test_line_that_says_which_side_it_is_on_is_not_mixed(text: str):
    assert Kind.mixed_sides not in kinds(line(text))


# Phone numbers


@pytest.mark.parametrize(
    "number",
    [
        "555-0142",
        "555.0142",
        "402-555-0142",
        "(402) 555-0142",
        "402 555 0142",
        "4025550142",
        "1-402-555-0142",
        "+14025550142",
        "(402) 5550142",
        "402 - 555 - 0142",
        "555 0142",
        "5550142",
        "(402) 555-0142 ext. 3",
        "1-800-GO-NURSE",
        "1-800-Go-Nurse",
        "1 800 GO NURSE",
        "(800) GO-NURSE",
        "800-GO-NURSE",
        "1-800-466-NURSE",
        "402-555-CARE",
        "555-CARE",
    ],
)
def test_number_that_is_not_the_clinics_is_a_problem(number: str):
    [problem] = problems(line(f"Call our office at {number}"))
    assert (problem.kind, problem.needs) == (Kind.other_number, (Need.number_to_call,))


@pytest.mark.parametrize(
    ("text", "number"),
    [
        ("Nurse line: 402-GO-NURSE", "402-GO-NURSE"),
        ("Nurse line: 402-Go-Nurse", "402-Go-Nurse"),
        ("Nurse line: (402) Go-Nurse", "(402) Go-Nurse"),
        ("Nurse line: 800 GO NURSE", "800 GO NURSE"),
        ("NURSE LINE: 402 GO NURSE, DAY OR NIGHT", "402 GO NURSE"),
        ("Nurse line: 555-CARE", "555-CARE"),
        ("Nurse line: 555 0142", "555 0142"),
        ("Front desk: 402-MY-KNEES", "402-MY-KNEES"),
        ("Prescriptions: 555 0142", "555 0142"),
        ("Billing: 555 0142", "555 0142"),
        ("Cast room: 402-MY-KNEES, open all day", "402-MY-KNEES"),
        ("Physical therapy: 555 0142", "555 0142"),
        ("Switchboard: 402-MY-KNEES", "402-MY-KNEES"),
        ("Operator: 555 0142", "555 0142"),
        ("Clinic line: 402-MY-KNEES", "402-MY-KNEES"),
        ("Case manager: 402-MY-KNEES", "402-MY-KNEES"),
        ("Dr. Lee's team (weekdays): 555 0142", "555 0142"),
        ("Lakeshore Orthopedics: 402-My-Knees", "402-My-Knees"),
        ("Office 402-MY-KNEES", "402-MY-KNEES"),
        ("Our front desk 555 0142", "555 0142"),
        ("Fax or phone: 402-GO-NURSE", "402-GO-NURSE"),
        ("Fax 555-0111, nurse line: 402-GO-NURSE", "402-GO-NURSE"),
        ("Fax the form, office: 402-GO-NURSE", "402-GO-NURSE"),
        ("Help line (day or night): 402-MY-KNEES", "402-MY-KNEES"),
        ("Our nurse line is 402-GO-NURSE.", "402-GO-NURSE"),
        ("Nurse line: 555-0100 or 402-GO-NURSE", "402-GO-NURSE"),
        ("Office: 402-GO-NURSE", "402-GO-NURSE"),
        ("Office: 800 GO NURSE", "800 GO NURSE"),
        ("Phone number: 402 GO NURSE", "402 GO NURSE"),
        ("After hours: 555 0142", "555 0142"),
        ("Questions? 402-GO-NURSE", "402-GO-NURSE"),
        ("Reach us at 402-GO-NURSE.", "402-GO-NURSE"),
        ("Phone us at 555-Care.", "555-Care"),
        ("Call 800 GO NURSE at night.", "800 GO NURSE"),
    ],
)
def test_number_behind_a_label_is_a_problem(text: str, number: str):
    [problem] = problems(line(text))
    assert f"gives {number}, which" in problem.message


def test_other_number_is_named_with_its_line():
    [problem] = problems(line("Walk."), line("Rest a lot. Call our office at 555-0142."))
    assert problem.message == (
        "“Call our office at 555-0142.” gives 555-0142, "
        "which isn’t the daytime or the after-hours number."
    )
    assert [each.text for each in problem.lines] == ["Rest a lot. Call our office at 555-0142."]


def test_other_number_in_two_lines_is_one_problem():
    [problem] = problems(line("Call 555-0142."), line("Questions? Call (402) 555-0142."))
    assert len(problem.lines) == 2


def test_letters_and_digits_of_one_number_are_one_problem():
    [problem] = problems(line("Call 1-800-GO-NURSE."), line("Nurse line: 1-800-466-8773"))
    assert len(problem.lines) == 2


def test_letters_past_the_seventh_do_not_count():
    [problem] = problems(line("Call 1-800-CONTACTS."), line("Call 1-800-266-8228."))
    assert len(problem.lines) == 2


@pytest.mark.parametrize(
    "in_digits", ["555-2273", "(402) 555-2273", "555-227-3422"], ids=["local", "full", "long"]
)
def test_letters_to_spare_are_the_same_number_with_and_without_them(in_digits: str):
    [problem] = problems(line("Call 555-CARDIAC."), line(f"Call {in_digits}."))
    assert len(problem.lines) == 2


def test_two_numbers_stay_two_problems_when_letters_could_mean_either():
    three = [line("Call 555-CARDIAC."), line("Call 555-2273."), line("Call 555-227-3422.")]
    assert sum(len(problem.lines) for problem in problems(*three)) == 3
    assert len(problems(*three)) == 2


def test_number_with_letters_is_named_as_written():
    [problem] = problems(line("Call 1-800-GO-NURSE at night."))
    assert "gives 1-800-GO-NURSE, which" in problem.message


def test_two_other_numbers_are_two_problems():
    both = line("Pharmacy: 555-0142. Nurse line: 555-0143.")
    assert kinds(both) == [Kind.other_number, Kind.other_number]


def test_numbers_with_other_area_codes_are_two_problems():
    three = [line("Call 555-0142."), line("Call (402) 555-0142."), line("Call (712) 555-0142.")]
    assert [len(problem.lines) for problem in problems(*three)] == [2, 1]


@pytest.mark.parametrize(
    "text",
    [
        "Call us at 555-0100 or, at night, 555-0199.",
        "Call (402) 555-0100.",
        "Call 402.555.0199.",
        "Call 1-402-555-0100 ext. 12.",
        "Call 911.",
        "Call or text 988.",
        "Call Poison Control at 1-800-222-1222.",
        "Poison Control: (800) 222-1222",
        "Phone 555-0100, fax 555-0142",
        "Burn 500-1000 calories a day.",
        "Come to 300 4500 Main Street.",
        "Phone 555-0100, fax 1-800-GO-NURSE",
        "Eat a 500-calorie snack.",
        "TAKE ONE 800-MILLIGRAM TABLET.",
        "Come to SUITE 300-NORTHWEST.",
        "Nurse line: 555-0100, day or night",
        "Nurse line fax: 402-GO-NURSE",
        "Office: fax 402-GO-NURSE",
        "Weekends: 900-Noon",
        "Nurse line: 700-Midnight",
        "Call us between 900-Noon.",
        "Call us between 700-Midnight.",
        "Patient ID: 555 0142",
        "Confirmation number: 402-MY-KNEES",
        "Prescription number: 555 0142",
        "Account number: 555 0142",
        "Room number: 402-LAKESIDE",
        "Booklet: 402-MY-KNEES",
        "Monday to Friday: 800 1700",
        "Brace size: 300-Regular",
        "Rest: 300-MINUTES",
        "Fax number: 555 0142",
        "Fax number: 402-GO-NURSE",
        "Fax our office: 402-GO-NURSE",
        "Office (fax): 402-GO-NURSE",
        "Office number (fax): 402 GO NURSE",
        "CRISIS LINE: 988 ANY TIME",
        "Office: 800 MAIN STREET",
        "WEEKENDS: 800 TO NOON ONLY",
        "CALL 402 IF YOU ARE IN THE HOSPITAL",
        "Office: 300 4500 Main Street",
        "Office: 300-NORTHWEST TOWER",
        "Appointments: 200-West Building",
        "PHARMACY: 800-MILLIGRAM TABLETS",
        "Nurse line: 300 calls a day",
        "CALL US OR COME TO 800 MAIN STREET.",
    ],
)
def test_number_patients_may_call_is_not_a_problem(text: str):
    assert kinds(line(text)) == []


@pytest.mark.parametrize(
    ("number", "is_a_problem"),
    [("402.555.0142", False), ("555-0142", False), ("(712) 555-0142", True)],
)
def test_area_codes_are_compared_when_both_numbers_have_one(number: str, is_a_problem: bool):
    guide = {
        "packet": None,
        "daytime_phone": "(402) 555-0142 ext. 12",
        "after_hours_phone": "402-555-0199",
        "lines": [line(f"Call {number}.")],
    }
    found = [problem.kind for problem in find_problems(guide)]
    assert (Kind.other_number in found) is is_a_problem


@pytest.mark.parametrize(
    "text", ["CALL US AT 555-0100 IF YOU HAVE A FEVER.", "CALL 911 IF YOU CANNOT BREATHE."]
)
def test_capitals_behind_a_number_are_no_part_of_it(text: str):
    assert Kind.other_number not in kinds(line(text))


@pytest.mark.parametrize("number", ["1-800-GO-NURSE", "(800) GO-NURSE", "1-800-GO-NURSES"])
def test_clinics_own_number_can_be_written_with_letters(number: str):
    guide = {
        "packet": None,
        "daytime_phone": "1-800-466-8773",
        "after_hours_phone": "402-555-0199",
        "lines": [line(f"Call {number}.")],
    }
    assert Kind.other_number not in [problem.kind for problem in find_problems(guide)]


@pytest.mark.parametrize(
    ("text", "own"),
    [
        ("Nurse line: 402-GO-NURSE", "402-466-8773"),
        ("Nurse line: 402-GO-NURSE", "466-8773"),
        ("Nurse line: 800 GO NURSE", "1-800-466-8773"),
        ("Office: 402-Go-Nurses", "(402) 466-8773 ext. 2"),
        ("Phone us at 555-Care.", "402-555-2273"),
        ("Nurse line: 555 2273", "402-555-2273"),
    ],
)
def test_clinics_own_number_can_stand_behind_a_label(text: str, own: str):
    guide = {
        "packet": None,
        "daytime_phone": own,
        "after_hours_phone": "555-0199",
        "lines": [line(text)],
    }
    assert Kind.other_number not in [problem.kind for problem in find_problems(guide)]


@pytest.mark.parametrize(
    ("number", "own", "is_a_problem"),
    [
        ("555-CARDIAC", "555-2273", False),
        ("555-CARDIAC", "(402) 555-2273", False),
        ("555-CARDIAC", "555-0142", True),
        ("402-GO-NURSE", "402-466-8773", False),
        ("402-GO-NURSE", "712-466-8773", True),
    ],
)
def test_three_digits_before_the_letters_can_be_an_area_code_or_not(
    number: str, own: str, is_a_problem: bool
):
    guide = {
        "packet": None,
        "daytime_phone": own,
        "after_hours_phone": "555-0199",
        "lines": [line(f"Call {number}.")],
    }
    found = [problem.kind for problem in find_problems(guide)]
    assert (Kind.other_number in found) is is_a_problem


def test_other_number_waits_until_the_clinic_has_given_both_of_its_own():
    assert not any(
        "other_number" in key for key in missing(line("Call 555-0142."), after_hours_phone="")
    )


# Contradictions


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("You may shower after 24 hours.", "Keep the cuts dry for 2 days."),
        ("Don’t lift more than 10 pounds for 4 weeks.", "Don’t lift over 20 lb for 4 weeks."),
        ("Don’t fly for 2 weeks.", "You can fly a week after surgery."),
        ("You can climb stairs right away.", "No stairs for 3 days."),
        ("Call for a fever over 101°F.", "Call for a temperature over 100.4°F."),
        ("Change the bandage once a day.", "Change your dressing twice a day."),
        ("Don’t lift over 10 lb for 4 weeks.", "Keep grocery bags under 20 pounds for 4 weeks."),
    ],
)
def test_two_answers_to_one_question_are_a_problem(one: str, other: str):
    level = "call_clinic" if "Call" in one else "none"
    found = kinds(line(one, action_level=level), line(other, action_level=level))
    assert found == [Kind.contradiction]


def test_one_line_can_contradict_itself():
    both = line("You may shower after 24 hours, but keep the cuts dry for 2 days.")
    assert kinds(both) == [Kind.contradiction]


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("You may shower after 48 hours.", "Keep the cuts dry for 2 days."),
        ("You may shower after 24 hours.", "No baths for 2 weeks."),
        ("Don’t lift anything for 1 week.", "Lift no more than 10 lb until week 4."),
        ("Desk work is fine after 1 week.", "Physical work can start after 6 weeks."),
        ("Don’t drive for 24 hours after your last opioid pill.", "Don’t drive for 1 week."),
        ("Walk 3 times a day.", "Do your breathing exercises 10 times a day."),
        ("Stitches come out after 10 days.", "No pools until 3 days after the stitches come out."),
        ("Your first visit is 2 weeks after surgery.", "Your second visit is at 6 weeks."),
        ("Take only sponge baths for 5 days.", "Do not take a bath or swim for 4 weeks."),
    ],
    ids=[
        "same time",
        "other subject",
        "stages",
        "kinds of work",
        "after a pill",
        "how often",
        "after the stitches",
        "two visits",
        "sponge baths",
    ],
)
def test_limits_that_fit_together_are_not_a_contradiction(one: str, other: str):
    assert kinds(line(one), line(other)) == []


WALK_LESS_IN_WEEK_2 = "Week 2: walk twice a day."


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Week 1: walk 5 minutes, 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("During week 1, walk 4 times a day.", "During week 2, walk twice a day."),
        ("Week 1 - walk 4 times a day.", "Week 2 - walk twice a day."),
        ("Week 1 after surgery: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("First week: walk 4 times a day.", "Second week: walk twice a day."),
        ("Weeks 1 to 2: walk 4 times a day.", "Weeks 3 to 6: walk twice a day."),
        ("First 2 weeks: walk 4 times a day.", "Weeks 3 to 6: walk twice a day."),
        ("Days 1 to 3: walk 4 times a day.", "Day 4: walk twice a day."),
    ],
)
def test_different_weeks_can_have_different_times_a_day(one: str, other: str):
    assert kinds(line(one), line(other)) == []


def test_lines_shown_on_different_days_can_have_different_times_a_day():
    first = line("Walk 4 times a day for the first 2 weeks.", first_day=0, last_day=13)
    then = line("After 2 weeks, walk twice a day.", first_day=14)
    assert kinds(first, then) == []


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Week 2: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Weeks 1 to 3: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Weeks 1, 2 and 3: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Weeks 1 & 2: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Weeks 1 through 3: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Week 1 on: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Week 1 and later: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("From week 1, walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("After week 1: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Until week 3: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
        ("Week 1: walk 4 times a day for 3 weeks.", WALK_LESS_IN_WEEK_2),
        ("Day 8: walk 4 times a day.", WALK_LESS_IN_WEEK_2),
    ],
)
def test_times_a_day_clash_unless_the_weeks_surely_differ(one: str, other: str):
    assert kinds(line(one), line(other)) == [Kind.contradiction]


def test_as_many_minutes_do_not_make_two_things_the_same():
    nap = line("Take a nap or rest for 30 minutes twice a day.")
    walk = line("Walk for 30 minutes, 3 times a day.")
    assert kinds(nap, walk) == []


NO_BATH_FOR_4_WEEKS = "Do not take a bath or swim for 4 weeks."


@pytest.mark.parametrize(
    ("headed", "other"),
    [
        ("Bathing: You may shower after 2 days.", NO_BATH_FOR_4_WEEKS),
        ("Bathing: 2 days for showers, 4 weeks for tubs.", NO_BATH_FOR_4_WEEKS),
        ("Bathing: Wait 2 days. Then you may shower.", NO_BATH_FOR_4_WEEKS),
        ("Activity: Bathing: You may shower after 2 days.", NO_BATH_FOR_4_WEEKS),
        ("WORK: No lifting over 10 lb for 6 weeks.", "You can go back to work after 2 weeks."),
    ],
)
def test_heading_is_not_the_subject_when_its_line_names_one(headed: str, other: str):
    assert kinds(line(headed), line(other)) == []


@pytest.mark.parametrize(
    ("headed", "other"),
    [
        ("Driving: not for 2 weeks", "Do not drive for 1 week."),
        ("Driving: not until your visit in 2 weeks.", "Do not drive for 6 weeks."),
        ("Driving: Not for 2 weeks. Then you may drive.", "Do not drive for 1 week."),
        ("SHOWER: OK after 48 hours with the bandage on.", "Do not shower for 1 week."),
        ("Baths: 2 weeks, showers: 2 days", NO_BATH_FOR_4_WEEKS),
        ("Stitches: see us in 2 weeks to have them out.", "Your stitches come out in 10 days."),
    ],
)
def test_heading_is_the_subject_when_its_line_names_none(headed: str, other: str):
    assert Kind.contradiction in kinds(line(headed), line(other))


@pytest.mark.parametrize(
    "text",
    [
        "Shower after 3 days: ✗ Drive until you see your surgeon",
        "Do not lift for 2 weeks or until you see your surgeon.",
        "For 2 weeks, or until your follow-up visit, do not lift.",
        "Do not lift for 2 weeks or until your doctor clears you at your visit.",
        "Keep the splint on for 3 days, unless you see us sooner.",
        "Stop your blood thinner 5 days before your visit.",
    ],
)
def test_until_a_visit_gives_no_time_for_the_visit(text: str):
    visit = line("Until your 6-week visit you may not golf.")
    assert Kind.contradiction not in kinds(line(text), visit)


@pytest.mark.parametrize(
    "text",
    [
        "Do not lift until your visit in 2 weeks.",
        "Until your 2-week visit you may not lift.",
        "Do not lift until you see your surgeon at 2 weeks.",
    ],
)
def test_until_a_visit_with_its_own_time_can_contradict_another(text: str):
    visit = line("Your follow-up visit is in 6 weeks.")
    assert Kind.contradiction in kinds(line(text), visit)


def test_one_answer_goes_beside_its_heading():
    [problem] = problems(line("Driving: not for 2 weeks"), line("Do not drive for 1 week."))
    assert problem.fill_in.lines[0].parts == ("Driving: not for ", NumberBox(Amount.time))


def test_time_for_showers_under_a_heading_does_not_end_a_ban_on_baths():
    [problem] = problems(line("Bathing: You may shower after 2 days."), line("Do not take a bath."))
    assert (problem.kind, problem.needs) == (Kind.vague, (Need.end,))


# Vague words


@pytest.mark.parametrize(
    ("text", "needs"),
    [
        ("No heavy lifting for 4 weeks.", {Need.pounds}),
        ("Don’t lift more than 10 pounds.", {Need.end}),
        ("No heavy lifting.", {Need.pounds, Need.end}),
        ("Keep the bandage on for a few days.", {Need.length}),
        ("Don’t drive.", {Need.end}),
    ],
)
def test_vague_line_says_what_to_supply(text: str, needs: set[Need]):
    [problem] = problems(line(text))
    assert (problem.kind, set(problem.needs)) == (Kind.vague, needs)


@pytest.mark.parametrize(
    "text",
    [
        "You may be sore for a few days.",
        "Don’t drive until you can brake hard without pain.",
        "Don’t lift anything heavier than a gallon of milk for 4 weeks.",
        "Avoid heavy meals.",
        "Don’t smoke.",
    ],
)
def test_line_that_needs_no_number_is_not_vague(text: str):
    assert kinds(line(text)) == []


def test_fever_without_a_temperature_is_one_problem_for_the_guide():
    calls = [
        line(text, action_level="call_clinic")
        for text in ("Call us for a fever.", "Call us if you have a fever and chills.")
    ]
    [problem] = problems(*calls)
    assert (problem.needs, len(problem.lines)) == ((Need.temperature,), 2)


def test_water_temperature_does_not_say_what_a_fever_is():
    fever = line("Call us for a fever.", action_level="call_clinic")
    water = line("Wash your hands in water at 90°F.")
    assert kinds(fever, water) == [Kind.vague]


def test_limit_for_some_patients_does_not_settle_a_vague_line_for_all():
    for_all = line("No heavy lifting.")
    for_some = line("Don’t lift more than 10 pounds for 4 weeks.", option="drain")
    [problem] = problems(for_all, for_some)
    assert [statement.text for statement in problem.lines] == ["No heavy lifting."]


def test_limit_for_all_settles_a_vague_line_for_some():
    for_some = line("No heavy lifting.", option="drain")
    for_all = line("Don’t lift more than 10 pounds for 4 weeks.")
    assert kinds(for_some, for_all) == []


# Days


@pytest.mark.parametrize(
    "text",
    [
        "See us in 2 weeks.",
        "You can shower tomorrow.",
        "Rest for the next 3 days.",
        "See Dr. Lee on Tuesday.",
        "Wear the brace for another 3 weeks.",
        "Go back to work 2 weeks from today.",
        "We will see you the week after next.",
    ],
)
def test_line_that_counts_from_today_is_a_problem(text: str):
    assert kinds(line(text)) == [Kind.counts_from_today]


@pytest.mark.parametrize(
    "text",
    [
        "See us 2 weeks after surgery.",
        "See us within 2 weeks of your surgery.",
        "Bruises fade in 2 to 3 weeks.",
        "We are closed on Sunday.",
        "The numbness wears off in 8 to 12 hours.",
    ],
)
def test_line_that_is_right_on_any_day_is_not_a_problem(text: str):
    assert kinds(line(text)) == []


@pytest.mark.parametrize("days", [{"last_day": 3}, {"first_day": 2}])
def test_days_without_a_time_in_the_words_are_a_problem(days: dict[str, int]):
    assert kinds(line("Eat small meals at first.", **days)) == [Kind.unstated_days]


def test_days_with_a_time_in_the_words_are_not_a_problem():
    assert kinds(line("Keep the cuts dry for 2 days.", first_day=0, last_day=1)) == []


# Terms from another country


@pytest.mark.parametrize(
    ("text", "term"),
    [
        ("Call 999 for chest pain.", "999"),
        ("Ask your GP.", "GP"),
        ("Call us for a temperature of 38 or higher.", "38"),
        ("Don’t lift more than 5 kg for 4 weeks.", "5 kg"),
    ],
)
def test_uk_term_is_a_problem(text: str, term: str):
    messages = [p.message for p in problems(line(text)) if p.kind is Kind.wrong_country]
    assert [message.split("”")[0] for message in messages] == [f"“{term}"]


# What the guide lacks


def test_empty_guide_lacks_every_required_topic_once():
    assert missing() == {
        "missing:clot_signs:chest_pain+breathing+leg",
        "missing:bleeding:bleeding",
        "missing:infection:fever+infection",
        "missing:nausea:nausea",
        "missing:pain:worse_pain",
        "missing:food",
        "missing:activity",
        "missing:lifting",
        "missing:showering",
        "missing:driving",
        "missing:work",
        "missing:follow_up",
    }


def test_one_line_covers_every_topic_in_its_words():
    both = line("You can drive and go back to work 2 weeks after surgery.", topic="other")
    assert missing() - missing(both) == {"missing:driving", "missing:work"}


@pytest.mark.parametrize(
    "text",
    [
        "Return to the clinic in 2 weeks.",
        "Return to our office in 10 days.",
        "Return to see your surgeon in 2 weeks.",
        "Go back to your surgeon after 2 weeks.",
        "Return to have your stitches out in 10 days.",
    ],
)
def test_going_back_to_the_clinic_is_a_follow_up_visit(text: str):
    assert "missing:follow_up" not in missing(line(text))


@pytest.mark.parametrize(
    ("text", "topic"),
    [
        ("Have someone drive you home.", "driving"),
        ("Do not drive to the emergency room.", "driving"),
        ("Sit in chairs with arms, so you can lift yourself out of the chair.", "lifting"),
        ("Wait 3 months before you see your dentist, even for a checkup.", "follow_up"),
        ("Pick up your prescription at the pharmacy.", "lifting"),
        ("Call us before you run out of pills.", "activity"),
        ("Clear fluid may drain from the cut.", "food"),
        ("The pills work best with food.", "work"),
        ("Pain may come back when the numbing wears off.", "follow_up"),
        ("You may return to the office after 1 week.", "follow_up"),
        ("Return to office work after 1 week.", "follow_up"),
    ],
)
def test_word_with_another_meaning_covers_no_topic(text: str, topic: str):
    assert f"missing:{topic}" in missing(line(text))


def test_warning_covers_no_advice_topic():
    warning = line("Call us if you can’t eat.", topic="nausea", action_level="call_clinic")
    assert "missing:food" in missing(warning)


def test_line_for_some_patients_does_not_cover_a_topic_for_all():
    bleeding = line(
        "Call us if you bleed.",
        topic="bleeding",
        action_level="call_clinic",
        option="blood_thinner",
    )
    assert "missing:bleeding:bleeding" in missing(bleeding)


def test_missing_phone_number_is_a_problem():
    assert "missing:phone_numbers" in missing(after_hours_phone="")


@pytest.mark.parametrize("sign", ["chest pain", "trouble breathing"])
def test_sign_of_an_emergency_needs_911(sign: str):
    assert ActionLevel.call_911 in [each.level for each in SIGNS if each.name == sign]


def test_emergency_sign_that_says_to_call_the_clinic_is_a_problem():
    weak = line("Call us if you have chest pain.", action_level="call_clinic")
    assert kinds(weak) == [Kind.warning_level]


@pytest.mark.parametrize(
    "text",
    [
        "Thoughts of suicide",
        "Feeling suicidal",
        "Call us if you think about harming yourself.",
        "Thoughts of hurting yourself or your baby",
    ],
)
@pytest.mark.parametrize("level", ["call_clinic", "normal"])
def test_thoughts_of_suicide_need_911(text: str, level: str):
    [problem] = problems(line(text, action_level=level))
    assert "doesn’t tell the patient to call 911" in problem.message


@pytest.mark.parametrize(
    "fields",
    [
        {"text": "Thoughts of suicide", "action_level": "call_911"},
        {"text": "Call 988 if you think about suicide.", "action_level": "call_clinic"},
    ],
)
def test_thoughts_of_suicide_with_911_or_the_crisis_line_are_no_problem(fields: dict[str, str]):
    assert kinds(line(**fields)) == []


def test_an_injury_is_not_taken_for_self_harm():
    fall = line("Call us if you fall and think you hurt yourself.", action_level="call_clinic")
    assert kinds(fall) == []


def test_no_guide_has_to_name_thoughts_of_suicide():
    assert not [key for key in missing() if "self_harm" in key]


def test_severe_sign_called_normal_is_a_problem():
    called_normal = line("Bleeding that soaks the bandage is normal.", action_level="normal")
    assert kinds(called_normal) == [Kind.warning_level]


def test_severe_sign_with_other_advice_is_a_problem():
    rest = line("If the pain gets worse, lie down and rest.")
    assert kinds(rest) == [Kind.warning_level]


def test_mild_sign_called_normal_is_not_a_problem():
    mild = line("A little bleeding is normal at first.", action_level="normal")
    assert kinds(mild) == []


def test_fever_line_with_no_action_is_a_problem():
    listed = line("Watch for a fever over 101°F.")
    assert kinds(listed) == [Kind.warning_level]
