"""Which days a line's own words tie it to."""

import json
from pathlib import Path

import pytest

from core.guide_days import EVERY_DAY, Days, days_in, is_timed_in_hours
from db.models import Topic
from ingestion.source_importer import load_packets

SAMPLE_SHEET = Path(__file__).parents[1] / "demo" / "sample_sheet.json"
# Lines as US clinics could word them. They were written apart from the list of known activities.
LAST_DAYS = json.loads((Path(__file__).parent / "fixtures" / "last_days.json").read_text("utf-8"))


def days_of(text: str) -> Days:
    """The days that the words give a line, whatever it is filed under."""
    return days_in(text, Topic.other)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("Keep the cuts dry for 2 days.", (0, 1)),
        ("Don’t lift more than 10 lb for 2 weeks.", (0, 13)),
        ("Don’t drive for two weeks.", (0, 13)),
        ("Rest for a week.", (0, 6)),
        ("Don’t drive for the first week.", (0, 6)),
        ("Have someone stay with you for the first 24 hours.", (0, 1)),
        ("First 24 hours: Rest and drink fluids.", (0, 1)),
        ("Don’t drive for 48 hours after surgery.", (0, 2)),
        ("Don’t lift for 4 to 6 weeks.", (0, 41)),
        ("For 2 weeks, don’t lift more than 10 lb.", (0, 13)),
        ("Do not: lift more than 10 lb for 2 weeks", (0, 13)),
        ("For the first 2 weeks, do not: drive", (0, 13)),
        ("Do not: For 2 weeks: drive", (0, 13)),
        ("Avoid stairs until 2 weeks after surgery.", (0, 13)),
        ("Can I drive? Not for 1 week.", (0, 6)),
        ("You may shower after 24 hours.", (2, None)),
        ("You may shower after the first 24 hours.", (2, None)),
        ("You may shower after 24 to 48 hours.", (3, None)),
        ("You may shower after 48 hours.", (3, None)),
        ("You may shower after 2 days.", (2, None)),
        ("After 2 days, remove the bandage.", (2, None)),
        ("After 2 days: Remove the bandage and shower.", (2, None)),
        ("Desk work is usually fine after 1 to 2 weeks.", (7, None)),
    ],
)
def test_words_with_one_time_give_days(text: str, days: tuple[int | None, int | None]):
    assert days_of(text) == days


# On a sheet, "DO NOT" can stand below "FIRST 2 WEEKS" as a heading of its own.
@pytest.mark.parametrize(
    "text",
    [
        "First 6 weeks: DO NOT: smoke",
        "FIRST 2 WEEKS: Do not: drive",
        "For 2 weeks: Never: smoke",
        "For 2 weeks: Things to avoid: driving",
        "First 2 weeks: NOT OK: driving",
        "First 24 hours: You should not: drive",
        "Until 2 weeks after surgery: DO NOT: smoke",
        "For 2 weeks: Diet: Do not drink alcohol",
        "Activity: For 2 weeks: Do not: drive",
        "First 2 weeks DO NOT: smoke",
        "First 2 weeks: DO NOT… smoke",
        "After 2 weeks: Diet: Drink plenty of water",
        "After 2 weeks: Wound care: Keep the bandage dry",
    ],
)
def test_line_below_a_heading_of_its_own_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    ["After 2 weeks: You may: drive", "After 2 weeks: Wound care: Take off the bandage"],
)
def test_permission_or_removal_below_a_heading_of_its_own_still_waits(text: str):
    assert days_of(text) == (14, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may: Drive after 1 week", 7),
        ("You may: Go back to the gym after 6 weeks", 42),
        ("You can: Return to desk work after 1 week", 7),
        ("OK to: Shower after 2 days", 2),
        ("What you can do: Shower after 2 days", 2),
        ("You may do the following: drive after 1 week", 7),
        ("You may resume: Driving after 1 week", 7),
        ("ACTIVITY: You may: drive after 1 week", 7),
        ("After 1 week you may: drive", 7),
        ("Driving: after 1 week", 7),
        ("Return to work: after 2 weeks", 14),
        ("When can I drive? After 1 week.", 7),
    ],
)
def test_item_of_a_list_waits_for_its_time(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "You may, once your drain is out: shower after 2 days",
        "You may (with help): shower after 2 days",
        "You may not: drive after 1 week",
        "You should: Avoid stairs after 2 days",
        "No driving: after 1 week",
        "You may: drive after 1 week if you are off pain pills",
        "You may: shower after 2 days, but do not scrub the cut",
    ],
)
def test_item_with_more_to_say_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may take the bandage off after 5 days.", 5),
        ("Take off your sling after 3 weeks.", 21),
        ("Take the dressing off after 48 hours.", 3),
        ("You may take the stairs after 2 days.", 2),
        ("You may take part in sports after 6 weeks.", 42),
    ],
)
def test_taking_something_off_is_about_no_medicine(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may restart your blood thinner after 5 days.", 5),
        ("You may: Restart your blood thinner after 5 days", 5),
        ("After 5 days, restart your blood thinner.", 5),
        ("Resume aspirin after 1 week.", 7),
        ("You may resume: Aspirin after 1 week", 7),
        ("You may start taking ibuprofen after 3 days.", 3),
        ("Start a stool softener after 1 day.", 1),
        ("You can go back to your usual medicines after 2 days.", 2),
    ],
)
def test_medicine_to_start_or_go_back_to_waits_for_its_day(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may drive 1 week after surgery.", 7),
        ("You can go back to work 2 weeks after your operation.", 14),
        ("It’s OK to shower 2 days after the procedure.", 2),
        ("OK to fly 10 days after surgery.", 10),
        ("It is fine to swim 3 weeks after surgery.", 21),
        ("It is safe to climb stairs 3 days after surgery.", 3),
        ("You may: Drive 1 week after surgery", 7),
        ("You may take a bath 2 to 3 weeks after surgery.", 14),
        ("You may drive or go back to work 1 week after surgery.", 7),
    ],
)
def test_permission_counted_from_surgery_waits(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("Start physical therapy 1 week after surgery.", 7),
        ("You should begin walking 1 day after surgery.", 1),
        ("Resume your normal diet 1 day after surgery.", 1),
        ("Return to work 2 weeks after surgery.", 14),
        ("Go back to desk work 1 week after surgery.", 7),
        ("Restart your blood thinner 5 days after surgery.", 5),
    ],
)
def test_start_counted_from_surgery_waits(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "Remove the bandage 2 days after surgery.",
        "Take off your bandage 2 days after surgery.",
        "Take the bandage off 2 days after surgery.",
        "You should remove the bandage 2 days after surgery.",
        "Remove the bandage 2 days after surgery to help it heal.",
    ],
)
def test_removal_counted_from_surgery_waits(text: str):
    assert days_of(text) == (2, None)


@pytest.mark.parametrize(
    "text",
    [
        "You may shower 48 hours after surgery.",
        "You may: Shower 48 hours after surgery",
        "48 hours after surgery, you may shower.",
        "Start walking 48 hours after surgery.",
        "Take off the outer bandage 48 hours after surgery.",
    ],
)
def test_hours_counted_from_surgery_wait_as_long_as_after_those_hours(text: str):
    assert days_of(text) == days_of("You may shower after 48 hours.") == (3, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("When can I drive? 1 week after surgery.", 7),
        ("When can I go back to work? 2 weeks after surgery.", 14),
        ("How soon can I shower? 2 days after surgery.", 2),
    ],
)
def test_answer_to_when_can_i_waits(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "2 weeks after surgery, you may swim.",
        "2 weeks after surgery you may swim.",
        "2 weeks after surgery: you may swim",
        "2 weeks after surgery, you may: swim",
        "2 weeks after surgery, start swimming.",
    ],
)
def test_time_from_surgery_can_come_first(text: str):
    assert days_of(text) == (14, None)


@pytest.mark.parametrize(
    "text",
    [
        "Rest 2 days after surgery.",
        "Rest 24 hours after surgery.",
        "How long should I rest? 2 days after surgery.",
        "Ice 2 days after surgery.",
        "Shower 2 days after surgery.",
        "Light meals: 2 days after surgery",
        "2 days after surgery: rest",
        "You should keep your arm raised 2 days after surgery.",
        "You must wear the sling 2 weeks after surgery.",
        "You will wear a sling 2 weeks after surgery.",
        "You may use ice 2 days after surgery.",
        "You may walk in the boot 2 weeks after surgery.",
        "You may lift only light things 2 weeks after surgery.",
        "You may lift 10 pounds or less 2 weeks after surgery.",
        "Go back to bed 2 days after surgery.",
        "Take off work 2 weeks after surgery.",
        "Take the day off 2 days after surgery.",
        "Take the weight off your leg 2 weeks after surgery.",
        "Remove the sling for showers 2 weeks after surgery.",
        "Remove the stockings at night 2 weeks after surgery.",
    ],
)
def test_time_from_surgery_that_may_leave_out_for_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "You may drive about 1 week after surgery.",
        "You may drive as early as 1 week after surgery.",
        "You may drive within 2 weeks after surgery.",
        "You may drive 1 month after surgery.",
        "You may drive 1 week after surgery if you are off pain pills.",
        "You may shower 2 days after surgery, but do not scrub the cut.",
        "You may walk and drive 1 week after surgery.",
        "You may not drive 1 week after surgery.",
        "Do not drive 1 week after surgery.",
        "Take the next dose 1 day after surgery.",
        "You may take ibuprofen 2 days after surgery.",
        "Stop the antibiotic 7 days after surgery.",
        "Restart aspirin 48 hours after surgery.",
        "Return to the clinic 2 weeks after surgery.",
        "Go back to your surgeon 2 weeks after surgery.",
        "Return to have your stitches out 10 days after surgery.",
        "Come back 2 weeks after surgery.",
        "Call us 2 days after surgery.",
    ],
)
def test_time_from_surgery_with_doubt_a_ban_or_a_visit_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize("time", ["after 2 weeks", "2 weeks after surgery"])
@pytest.mark.parametrize(
    "words",
    [
        "You may still have swelling",
        "You may feel tired",
        "You can expect bruising",
        "You may have less energy",
        "You may be sore",
        "You may need help",
        "You may limp",
        "You may start to feel better",
        "You will feel better",
        "It’s OK to feel tired",
        "It is normal to have pain",
        "The swelling should go down",
        "Your knee may feel stiff",
        "Your scar will fade",
        "The strips will fall off",
        "You may: feel tired",
    ],
)
def test_what_to_expect_never_waits(words: str, time: str):
    assert days_of(f"{words} {time}.") == EVERY_DAY


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may have sex after 4 weeks.", 28),
        ("You may have a bath after 2 weeks.", 14),
        ("You may get the cut wet after 2 days.", 2),
        ("You may be more active after 2 weeks.", 14),
        ("Your bandage may come off after 2 days.", 2),
        ("Start cutting back on pain pills after 3 days.", 3),
    ],
)
def test_permission_that_only_sounds_like_what_to_expect_waits(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may go back to work or school after 1 week.", 7),
        ("You may: Go back to work or school after 1 week", 7),
        ("You may swim or take a bath after 2 weeks.", 14),
        ("You may swim, bathe, or use a hot tub after 2 weeks.", 14),
        ("It’s OK to shower or bathe after 2 days.", 2),
        ("After 2 weeks, you may swim or take a bath.", 14),
        ("You may restart aspirin or ibuprofen after 5 days.", 5),
    ],
)
def test_permission_with_or_waits(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "You may walk and drive after 1 week.",
        "You may walk now or drive after 1 week.",
        "You may take a bath today, or drive after 1 week.",
        "You may shower, or bathe after 2 weeks.",
        "You may shower or sponge bathe after 2 days.",
        "You may drive after 1 week or when you feel ready.",
        "You may take ibuprofen or Tylenol after 2 days.",
        "You may have pain or swelling after 2 days.",
        "You may not drive or swim after 2 weeks.",
        "You should drive or walk after 1 week.",
        "Return to work or school after 1 week.",
    ],
)
def test_two_things_that_may_differ_show_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may drive after at least 1 week.", 7),
        ("Remove the bandage after at least 48 hours.", 3),
        ("Restart your blood thinner after at least 5 days.", 5),
    ],
)
def test_at_least_gives_a_first_day(text: str, first: int):
    assert days_of(text) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "Don’t drive for at least 2 weeks.",
        "Don’t lift until at least 2 weeks after surgery.",
        "Wear your sling for 2 weeks or longer.",
        "Take the next dose after at least 6 hours.",
        "You may drive after about 1 week.",
        "You may drive after 1 week or more.",
    ],
)
def test_at_least_gives_no_last_day_and_about_gives_no_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(("number", "first"), [("one week", 7), ("two weeks", 14), ("a week", 7)])
def test_number_in_words_is_read_like_a_figure(number: str, first: int):
    assert days_of(f"You may drive after {number}.") == (first, None)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("You may shower after day 2.", 3),
        ("After day 1, you may shower.", 2),
        ("You may drive after day ten.", 11),
        ("You may drive after week 2.", 14),
    ],
)
def test_numbered_day_is_over_before_the_next_thing_starts(text: str, first: int):
    assert days_of(text) == (first, None)


def test_numbered_day_after_surgery_is_the_day_itself():
    assert days_of("You may shower day 2 after surgery.") == (2, None)


@pytest.mark.parametrize(
    "text",
    ["For day 1, rest.", "For days 1 to 3, keep the dressing dry.", "Walk every hour for week 1."],
)
def test_numbered_day_gives_no_last_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Do not lift more than 10 pounds for 4 more weeks.",
        "Do not drive for one more week.",
        "Do not drive for another 2 weeks.",
        "Do not drive for an additional 2 weeks.",
        "Do not drive for 2 additional weeks.",
        "Do not drive for 2 extra days.",
        "For 2 more weeks, do not drive.",
        "You may drive after 2 more weeks.",
        "After 2 weeks more, you may drive.",
    ],
)
def test_time_on_top_of_another_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


def test_more_in_front_of_a_time_can_be_about_a_weight():
    assert days_of("You may lift 10 pounds or more 2 weeks after surgery.") == (14, None)


@pytest.mark.parametrize("hours", [12, 24, 36, 48, 72])
def test_limit_in_hours_ends_before_what_comes_after_it_starts(hours: int):
    limit = days_of(f"Keep the cuts dry for {hours} hours.")
    permission = days_of(f"You may shower after {hours} hours.")
    assert limit.last + 1 == permission.first


@pytest.mark.parametrize(
    "text",
    [
        "You may shower after 24 hours.",
        "You may shower 48 hours after surgery.",
        "Don’t drive for 48 hrs.",
        "Have someone stay with you for the first 24 hours after surgery.",
    ],
)
def test_time_in_hours_is_more_exact_than_a_day(text: str):
    assert is_timed_in_hours(text)


@pytest.mark.parametrize(
    "text", ["Keep the cuts dry for 2 days.", "Walk every 2 hours for 3 days.", "Rest."]
)
def test_time_in_days_is_not_in_hours(text: str):
    assert not is_timed_in_hours(text)


# One rule, or more

ONE_RULE = [
    "Do not drive or operate machinery for 24 hours",
    "Do not drive, drink alcohol, or sign legal papers for 24 hours",
    "You should not drive for 1 week",
    "Do not lift, push or pull more than 10 pounds for 4 weeks",
    "Avoid strenuous exercise and heavy lifting for 6 weeks",
    "No lifting over 20 lbs x 4 weeks",
    "No tub baths or swimming for 2 weeks",
    "Activity: No contact sports for 6 weeks",
    "Return to work: none for 2 weeks",
    "Keep your incision clean, dry, and covered for 5 days",
    "Wear your sling for 4 weeks",
    "Take it easy for 2 days",
    "Take short walks for 2 weeks",
    "Have an adult stay with you for the first 24 hours",
    "Put ice on the area for 20 minutes every 2 hours for the first 2 days",
]
MORE_AFTER_THE_TIME = [
    " or while taking narcotic pain medicine",
    " or on narcotics",
    " and until you see us",
    ", or until your surgeon says it is safe",
    ", longer if you hurt",
    " (longer if you hurt)",
    " – never on pain pills",
    "; elevate your leg",
    ", elevate your leg",
    " and elevate your leg",
    ", then as needed",
    ", gradually returning to normal",
    " followed by light activity",
    " provided you feel well",
    " except when bathing",
    " without asking us",
    " or more",
    ". never on opioids",
]
MORE_BEFORE_THE_RULE = [
    "Elevate your leg, and ",
    "Elevate your leg; ",
    "Elevate your leg: ",
    "Do not scrub the cut, ",
    "Once the drain is out, ",
    "While you have a drain, ",
    "Before each walk, ",
]


@pytest.mark.parametrize("rule", ONE_RULE)
def test_one_rule_ends_when_its_words_say(rule: str):
    first, last = days_of(f"{rule}.")
    assert first == 0 and last is not None


@pytest.mark.parametrize("more", MORE_AFTER_THE_TIME)
@pytest.mark.parametrize("rule", ONE_RULE)
def test_anything_more_after_the_time_keeps_the_line_every_day(rule: str, more: str):
    assert days_of(f"{rule}{more}.") == EVERY_DAY


@pytest.mark.parametrize("more", MORE_BEFORE_THE_RULE)
@pytest.mark.parametrize("rule", ONE_RULE)
def test_anything_more_before_the_rule_keeps_the_line_every_day(rule: str, more: str):
    assert days_of(f"{more}{rule}.") == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Don’t drive while taking narcotics or for 1 week.",
        "Do not drive on pain medicine or for 1 week.",
        "Do not drive on pain medicine for 1 week.",
        "No alcohol with your pain pills for 1 week.",
        "Do not bathe with the drain in for 2 weeks.",
        "Do not drive in the sling for 4 weeks.",
        "Have a drain? No baths for 2 weeks.",
        "Can I bathe while I have a drain? Not for 2 weeks.",
        "Never pick at the glue or get it wet for 2 days.",
        "Do not scrub the cut and leave the bandage on for 2 days.",
        "You may: Use ice for 2 days",
        "Do not take the bandage off for 2 days.",
        "No lifting, elevate arm or leg for 2 days.",
        "Walk every hour no lifting for 2 weeks.",
        "Keep the cut clean: no baths for 2 weeks.",
        "For 2 weeks, do not lift, elevate the arm or hand.",
        "For 2 days, keep it dry and never use peroxide.",
        "First 24 hours: Rest, and never drive on opioids.",
    ],
)
def test_rule_that_may_hold_longer_than_its_time_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Take prednisone 2 tablets a day for 3 days, then 1 tablet a day.",
        "Take ibuprofen 600 mg every 6 hours for 3 days, then as needed.",
        "Take the antibiotic for 7 days.",
        "Take 1 twice a day for 5 days.",
        "Apply the ointment for 1 week.",
        "Start your blood thinner after 24 hours.",
        "Aspirin: None for 1 week.",
        "Start the antibiotic for 7 days.",
        "Take the next dose after 6 hours.",
        "Stop the antibiotic after 7 days.",
        "Take your blood thinner again after 5 days.",
        "You may take: Eliquis after 5 days",
        "Take the patch off after 3 days.",
        "Pain pills: after 2 days",
        "Do not restart your blood thinner after 5 days.",
        "Restart your blood thinner after 5 days if your cut is dry.",
        "Restart your blood thinner after 5 days off.",
        "Finish the antibiotic, then restart aspirin after 5 days.",
    ],
)
def test_medicine_shows_every_day(text: str):
    assert days_of(text) == EVERY_DAY


# What a last day can be about


@pytest.mark.parametrize("text", LAST_DAYS["known_activity"])
def test_line_about_a_known_activity_ends(text: str):
    assert days_of(text).last is not None


@pytest.mark.parametrize("text", LAST_DAYS["something_else"])
def test_line_about_anything_else_never_ends(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Leave each bandage on for 3 days.",
        "Keep every new dressing on for 2 days.",
        "Do not get a new cast wet for 2 days.",
        "For 2 days, keep each new bandage dry.",
    ],
)
def test_line_about_every_new_dressing_never_ends(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text", ["Walk every day for 2 weeks.", "Put on a new bandage every day for 2 weeks."]
)
def test_line_about_what_to_do_every_day_ends(text: str):
    assert days_of(text) == (0, 13)


@pytest.mark.parametrize("text", ["Rest for 2 days.", "No alcohol until 2 days after surgery."])
def test_line_filed_under_medicines_never_ends(text: str):
    assert days_in(text, Topic.medicines) == EVERY_DAY


def test_line_filed_under_medicines_can_wait_for_its_day():
    text = "You may restart your blood thinner after 5 days."
    assert days_in(text, Topic.medicines) == (5, None)


@pytest.mark.parametrize(
    "text",
    [
        "Eat small meals at first.",
        "Rest for a few days.",
        "AFTER 2 WEEKS",
        "Don’t lift for 2 weeks. Don’t drive for 1 week.",
        "Shower after 24 hours, but don’t take a bath for 2 weeks.",
    ],
    ids=["at first", "no number", "no rule", "two times", "two times in a sentence"],
)
def test_no_time_or_two_times_give_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Keep it dry for 2 days. Then you may shower.",
        "No driving for 2 days, and never while taking opioids.",
        "Don’t scrub, and keep the cut dry for 2 days. Take opioids only with food.",
    ],
)
def test_a_rule_without_a_time_never_ends_with_the_one_beside_it(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Shower after 2 days, but never scrub the incision.",
        "Shower after 2 days and pat the cuts dry.",
        "Shower after 2 days, but baths are not allowed.",
        "Keep the cuts dry, and shower after 2 days.",
        "Don’t scrub; shower after 2 days.",
        "Don’t shower until after 2 days.",
        "After 2 days, remove the bandage, but never the paper strips.",
        "Shower after 2 days, but never scrub the cut.",
        "You may drive after 1 week if you are off pain pills.",
        "You may drive after 1 week, unless you take narcotics.",
    ],
)
def test_a_rule_without_a_time_never_starts_with_the_one_beside_it(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Rest for at least 2 days.",
        "Don’t take a bath for 2 weeks or until the cuts heal.",
        "Don’t carry groceries for the first 3 months after surgery.",
        "Keep it dry for 2 days after the drain comes out.",
        "Don’t drive for 24 hours after taking opioids.",
        "If you have a drain, empty it for 2 days.",
        "Walk for 10 minutes 3 times a day.",
    ],
)
def test_a_time_that_leaves_doubt_gives_every_day(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Call us if you still throw up after 24 hours.",
        "Call 911 if you faint after 2 days.",
        "Come back to see us after 2 weeks.",
        "Come back to the clinic after 2 weeks.",
        "Return to the clinic after 2 weeks.",
        "Return to the office after 2 weeks.",
        "Return to see your surgeon after 2 weeks.",
        "Go back to your surgeon after 2 weeks.",
        "Come to our office after 2 weeks.",
        "Go to the clinic after 2 weeks.",
        "Stop by your surgeon’s office after 2 weeks.",
        "Come in after 2 weeks.",
        "Bring your brace in after 2 weeks.",
        "We will check your cut after 2 weeks.",
        "Have your staples taken out after 10 days.",
        "Your stitches come out after 10 days.",
        "Have an X-ray after 6 weeks.",
        "Your cast is removed after 6 weeks.",
        "Your cast comes off after 6 weeks.",
        "Your clips come out after 10 days.",
        "The packing gets taken out after 2 days.",
        "Your stitches are taken out after 10 days.",
        "Cast off after 6 weeks.",
        "Staples: out after 2 weeks.",
        "Suture removal after 10 days.",
        "Removal of your stitches after 10 days.",
        "Have your wound checked after 1 week.",
        "Get your incision looked at after 2 weeks.",
        "Have a nurse check your wound after 1 week.",
        "Your wound will be checked after 1 week.",
        "Wound check after 1 week.",
        "Return after 2 weeks.",
        "Please return 2 weeks after surgery.",
        "Return for your stitches after 10 days.",
        "Return after 2 weeks to have your stitches out.",
        "Return to us after 2 weeks.",
        "Come for a check after 2 weeks.",
        "You should be seen after 2 weeks.",
        "See your physician after 2 weeks.",
        "Check in with your surgeon after 2 weeks.",
        "Recheck after 2 weeks.",
        "Back to clinic after 2 weeks.",
        "We want to look at your wound after 1 week.",
        "A nurse takes out your staples after 2 weeks.",
        "Your surgeon removes the pins after 4 weeks.",
        "Show us your wound after 1 week.",
        "Your bandage is taken off in our office after 2 days.",
        "Have your bandage changed after 2 days.",
        "Bring your child back after 2 weeks.",
        "Bring your child back to our office after 2 weeks.",
        "Bring your child back to Dr. Smith after 2 weeks.",
        "Bring your child back to be checked after 2 weeks.",
        "You are due back after 2 weeks.",
        "You are due back at the clinic after 2 weeks.",
        "We expect you back at 10 am after 2 weeks.",
        "Cast off after 6 weeks.",
        "Have a hearing test after 6 weeks.",
        "Bring your brace to the clinic after 2 weeks.",
        "Get lab work after 2 weeks.",
    ],
)
def test_warnings_and_visits_show_from_the_start(text: str):
    assert days_of(text) == EVERY_DAY


@pytest.mark.parametrize(
    "text",
    [
        "Return to work after 2 weeks.",
        "Return to sports after 2 weeks.",
        "Return to office work after 2 weeks.",
        "Go back to your office after 2 weeks.",
        "You may return to the office after 2 weeks.",
        "You may go to the office after 2 weeks.",
        "Go to your office after 2 weeks.",
        "You may take off the splint after 2 weeks.",
        "Take off the splint after 2 weeks.",
        "Your bandage can come off after 2 weeks.",
        "Get the bandage off after 2 weeks.",
        "Get your dressing off after 2 weeks.",
        "Check your wound after 2 weeks.",
        "Return slowly to sports after 2 weeks.",
        "Return your crutches after 2 weeks.",
        "Work: return after 2 weeks.",
        "Start physical therapy after 2 weeks.",
        "You may use hair clips after 2 weeks.",
        "You are due back at work after 2 weeks.",
        "You are due back at your job after 2 weeks.",
        "Bring your child back to school after 2 weeks.",
        "It is OK to have your sling removed after 2 weeks.",
        "It is safe to have your bandage changed after 2 weeks.",
        "You are able to go to the office after 2 weeks.",
        "Splint off after 2 weeks.",
        "Have a driving test after 2 weeks.",
    ],
)
def test_going_back_to_daily_life_is_no_visit(text: str):
    assert days_of(text) == (14, None)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        pytest.param(line["text"], (line.get("first_day"), line.get("last_day")), id=line["text"])
        for line in json.loads(SAMPLE_SHEET.read_text(encoding="utf-8"))["lines"]
    ],
)
def test_agrees_with_the_sample_sheet(text: str, days: tuple[int | None, int | None]):
    assert days_of(text) == days


@pytest.mark.parametrize(
    ("text", "days"),
    [
        pytest.param(line.text, (line.first_day, line.last_day), id=line.text[:40])
        for packet in load_packets().values()
        for line in packet.suggested_lines
    ],
)
def test_agrees_with_the_source_packets(text: str, days: tuple[int | None, int | None]):
    assert days_of(text) == days
