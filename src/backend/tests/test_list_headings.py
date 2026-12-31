"""A heading that may say what not to do is a don't or a problem to settle, and never a do."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.checks.findings import Kind
from tests.test_check_rules import kinds, line, problems
from tests.test_sheet_tables import lines_of

BANS = [
    "What you can't do",
    "Things you can’t do for 2 weeks:",
    "It is not safe to:",
    "Refrain from:",
    "Stay away from:",
    "Wait 6 weeks before you:",
    "Off-limits activities",
    "Restricted activities",
    "Banned for 6 weeks",
    "Contraindicated:",
    "Please don’t:",
    "Don’t do these until we see you in the office",
    "NO-NO'S AFTER SURGERY",
    "Things to stay away from",
    "Restricted Activities (First 6 Weeks)",
    "AVOID X 6 WKS:",
    "HIP PRECAUTIONS: NEVER",
    "Keep from doing the following",
    "Stay out of:",
    "Put these off for 6 weeks",
    "PUT ON HOLD FOR 6 WEEKS",
    "Not Yet: Wait Until Your Follow-Up",
]
UNCLEAR = [
    "Too soon for:",
    "Your body isn’t ready for:",
    "Save these for later:",
    "Nothing like this for 4 weeks:",
    "Red light",
    "Common mistakes",
    "COMMON MISTAKES",
    "What could hurt your healing",
    "Too soon for",
    "Leave these to someone else for now",
    "What Will Hurt Your Repair",
    "Not yet!",
    "Ask a family member to do these for you:",
    "How to undo your surgeon's hard work",
    "If you do any of these, your incision could open:",
    "Jobs for your helper, rather than you",
    "Keep these out of your routine for 6 weeks",
    "Lifting and straining restrictions after hernia repair",
    "Can raise the pressure in your eye:",
    "Things that may open your cut",
    "Take a rest from:",
    "First heal, then:",
    "Your family's tasks for 4 weeks",
    "Needs your surgeon's okay",
    "After your surgeon's okay:",
    "Call our office before:",
    "On ice for now",
    "Protect your new hip from:",
    "For your safety:",
    "While taking opioids:",
    "In good time:",
    "First 2 weeks",
    "Questions for your surgeon",
    "Take It Easy: First 2 Weeks",
]
HARMLESS = [
    "You may:",
    "Wound care",
    "At home",
    "To prevent constipation:",
    "Preventing Blood Clots",
    "Every day:",
    "Goals",
    "Don't forget to:",
    "Things you don't need to worry about",
    "No restrictions on",
    "Allowed from day 3 on:",
    "In your sling you can still:",
    "If you can't sleep:",
    "Once the numbness wears off",
    "Before you leave the hospital",
    "After your cholecystectomy",
]
HINTS_AT_A_LIMIT = [
    "Problem positions",
    "Trouble spots",
    "Hip safety",
    "Problem foods",
    "Foods high in salt:",
    "Foods that upset your stomach",
    "Medicines with aspirin:",
    "Medicines with aspirin",
    "Aspirin products:",
    "Take care with:",
    "Best avoided",
    "Best left for later",
]
NAMES_SOMETHING_GOOD = [
    "Good foods to try",
    "Best foods",
    "Healthy snacks to have at home:",
    "Try these foods:",
    "Try some of these",
    "Clear liquids include:",
    "Foods high in fiber",
    "Handy things to own",
]
in_every_list_style = pytest.mark.parametrize("mark", ["", "• ", "- "], ids=["bare", "•", "-"])


def is_a_problem(text: str) -> bool:
    return Kind.mixed_sides in kinds(line(text))


@pytest.mark.parametrize("heading", BANS)
@in_every_list_style
def test_items_below_a_ban_are_donts(heading: str, mark: str):
    lines = lines_of(f"{heading}\n{mark}Drive\n{mark}Swim in a pool")
    assert all(map(is_avoid_line, lines))
    assert "Drive" in lines[0] and "Swim in a pool" in lines[-1]


@pytest.mark.parametrize("heading", UNCLEAR)
@in_every_list_style
def test_items_below_an_unclear_heading_are_a_problem(heading: str, mark: str):
    [whole] = lines_of(f"{heading}\n{mark}Drive\n{mark}Swim in a pool")
    assert whole == f"{heading}\nDrive\nSwim in a pool"
    assert is_a_problem(whole)


def test_the_problem_names_the_heading():
    [problem] = problems(line("Red light\nDrive\nSwim"))
    assert "whether “Red light” says what to do or what not to do" in problem.message


@pytest.mark.parametrize("heading", HINTS_AT_A_LIMIT)
@in_every_list_style
def test_a_heading_that_hints_at_a_limit_is_unclear(heading: str, mark: str):
    [text] = lines_of(f"{heading}\n{mark}Crossing your legs\n{mark}Canned soup")
    assert is_a_problem(text)


@pytest.mark.parametrize("heading", NAMES_SOMETHING_GOOD)
@in_every_list_style
def test_a_heading_that_names_something_good_is_clear(heading: str, mark: str):
    lines = lines_of(f"{heading}\n{mark}Apple juice\n{mark}A shower chair")
    assert not any(map(is_a_problem, lines))


def test_a_good_word_allows_what_is_often_banned():
    assert not any(map(is_a_problem, lines_of("Good exercises:\n- Swimming\n- Cycling")))


@pytest.mark.parametrize("heading", HARMLESS)
@in_every_list_style
def test_items_below_a_harmless_heading_are_no_problem(heading: str, mark: str):
    lines = lines_of(f"{heading}\n{mark}Walk every day\n{mark}Take a shower")
    assert not any(map(is_a_problem, lines))


@in_every_list_style
def test_what_nobody_forbids_is_clear_below_any_heading(mark: str):
    lines = lines_of(f"Pearls from our nurses:\n{mark}Drink plenty of water\n{mark}Rest often")
    assert not any(map(is_a_problem, lines))


@pytest.mark.parametrize("gap", ["\n", "\n\n"], ids=["right above", "with a gap"])
@pytest.mark.parametrize("heading", ["Common mistakes", "What will hurt your repair"])
def test_a_table_below_an_unclear_heading_is_a_problem(heading: str, gap: str):
    [whole] = lines_of(f"{heading}{gap}Exercise\tHow often\nSquats\tEvery day")
    assert whole.startswith(heading) and is_a_problem(whole)


@pytest.mark.parametrize(
    "heading", ["From week 7 on", "Goals for week 6", "Week 6 goals", "Stage 3 goals"]
)
def test_a_later_time_stays_with_every_item(heading: str):
    lines = lines_of(f"{heading}\n• Drive\n• Swim in a pool")
    assert lines == [f"{heading}: Drive", f"{heading}: Swim in a pool"]


@pytest.mark.parametrize("heading", ["Week 6", "Goals", "From day 10 on:"])
def test_a_goal_or_a_later_time_allows_what_is_below_it(heading: str):
    assert not any(map(is_a_problem, lines_of(f"{heading}\n• Drive\n• Swim in a pool")))


@pytest.mark.parametrize(
    "ban", ["Avoid the following.", "Skip these for now.", "Do not eat these foods!"]
)
def test_a_ban_that_ends_a_sentence_opens_the_list_below_it(ban: str):
    lines = lines_of(f"{ban}\n• Hard pretzels\n• Hot soup")
    assert lines == [f"{ban[:-1]}: Hard pretzels", f"{ban[:-1]}: Hot soup"]
    assert all(map(is_avoid_line, lines))


def test_a_ban_that_ends_a_sentence_opens_bare_rows_too():
    lines = lines_of("Avoid these foods.\n\nHard pretzels\nHot soup")
    assert all(map(is_avoid_line, lines))


def test_a_ban_that_ends_a_sentence_counts_for_the_table_below_it():
    lines = lines_of("Do not do these for 6 weeks.\nExercise\tHow often\nSquats\tEvery day")
    assert lines == ["Do not do these for 6 weeks: Squats: Every day"]


@pytest.mark.parametrize(
    "opening",
    [
        "Some things have to wait.",
        "Hands off!",
        "Hold these until your doctor restarts them",
        "You should not drive or do these things for 2 weeks.",
    ],
)
def test_any_other_sentence_above_a_list_is_a_problem(opening: str):
    [whole] = lines_of(f"{opening}\n• Driving\n• Swimming")
    assert is_a_problem(whole)


def test_a_sentence_that_allows_what_is_below_it_is_no_problem():
    lines = lines_of("It is fine to go back to your usual activities.\n• Driving\n• Swimming")
    assert not any(map(is_a_problem, lines))


def test_a_sentence_about_the_list_above_it_opens_nothing():
    lines = lines_of("• Fever\n• Chills\nThese are not normal.\n• Drink water")
    assert "These are not normal." in "\n".join(lines)


def test_a_known_ban_above_rows_in_one_line_is_a_problem():
    assert is_a_problem("Activity restrictions\nDriving\nLifting")


@pytest.mark.parametrize("item", ["Prednisolone, 1 drop 4 times a day", "Billing, 555-0142"])
def test_a_dose_or_a_phone_number_is_clear_below_any_heading(item: str):
    assert not any(map(is_a_problem, lines_of(f"Pearls from our nurses:\n• {item}")))


def test_a_task_is_no_heading_of_the_rows_below_it():
    lines = lines_of("Massage the scar twice a day\nUse silicone sheets at night")
    assert not any(map(is_a_problem, lines))


def test_not_yet_as_an_answer_stays_with_its_question():
    assert lines_of("Can I drive?\nNot yet!\nRest often.") == [
        "Can I drive? Not yet!",
        "Rest often.",
    ]


@pytest.mark.parametrize("item", ["No driving", "Never drive", "Call us first"])
def test_an_item_that_speaks_for_itself_needs_no_clear_heading(item: str):
    assert not any(map(is_a_problem, lines_of(f"Common mistakes:\n{item}")))


@pytest.mark.parametrize("heading", ["Red light", "Too soon for", "Do not"])
def test_items_with_small_letters_are_no_wrapped_sentence(heading: str):
    assert lines_of(f"{heading}\ndrive\nswim")[0].startswith(f"{heading}\ndrive")


def test_a_wrapped_sentence_is_still_one_line():
    sheet = "Do not take a long bath or a hot\nshower until we have seen you."
    assert lines_of(sheet) == [sheet.replace("\n", " ")]


def test_an_item_after_an_empty_line_stays_below_an_unclear_heading():
    assert lines_of("Red light:\nDrive\n\nSwim") == ["Red light:\nDrive\nSwim"]


@pytest.mark.parametrize("item", ["Contact sports", "Go to the gym", "Watch TV", "Get wet"])
@pytest.mark.parametrize("sheet", ["Do not:\n• {}\n• Drive", "✗ {}\n✗ Drive"])
def test_an_activity_is_no_call_for_help(sheet: str, item: str):
    lines = lines_of(sheet.format(item))
    assert len(lines) == 2 and all(map(is_avoid_line, lines))


@pytest.mark.parametrize("title", ["LEE SURGICAL CENTER", "Discharge Instructions: Knee"])
def test_the_title_of_a_sheet_is_no_unclear_heading(title: str):
    lines = lines_of(f"{title}\nDriving\nNo driving for 2 weeks.")
    assert not any(map(is_a_problem, lines))


SYMPTOMS = [
    ("Some pain is expected. These are normal:", "Bruising"),
    ("These are normal", "A sore throat"),
    ("These are common after surgery:", "Feeling tired"),
    ("Stop and rest if you:", "Feel dizzy"),
    ("Sit down when you feel:", "Weak"),
    ("Take a break if you have any of these:", "Dizziness"),
]


@pytest.mark.parametrize(("heading", "item"), SYMPTOMS)
@in_every_list_style
def test_symptoms_below_a_heading_that_explains_them_are_no_problem(
    heading: str, item: str, mark: str
):
    assert not any(map(is_a_problem, lines_of(f"{heading}\n{mark}{item}\n{mark}Swelling")))


@pytest.mark.parametrize(
    "item",
    [
        "Mild swelling and bruising",
        "Some pain.",
        "A little soreness",
        "You feel weak, dizzy, or tired",
        "Light-headed",
        "A hoarse voice",
    ],
)
def test_harmless_symptoms_can_be_put_in_other_words(item: str):
    assert not is_a_problem(f"These are normal:\n{item}\nSwelling")


REASONS_TO_GET_HELP = """
    Chest pain|Trouble breathing|Short of breath|Coughing up blood|Throwing up blood|Fainting
    Passing out|Seizure|Severe headache|Your cut opens|Cut is open|Pus|Drainage that smells
    Fever|Chills|Shaking chills|Fast heartbeat|Racing heart|Confusion|Slurred speech
    Face drooping|Weakness on one side|Weak arm|Arm weakness|Numb leg|Numbness|Tingling
    Blurry vision|Loss of vision|Calf pain|Swollen leg|One leg is swollen|Leg swelling
    Throat swelling|Swollen throat|Swelling in your throat|Swelling of your tongue|Lip swelling
    Swelling and trouble swallowing|Tight throat|Itchy throat|Hives|Rash all over|Yellow skin
    Black stools|Blood in your urine|Can't pee|No bowel movement for 5 days|Bleeding
    Bleeding that won't stop|Swelling that gets worse|Bruising that spreads|Very dizzy
    Dizzy and can't stand|Severe pain|Pain|Pain that pills don't help|Belly pain
    Throwing up|Extreme tiredness|Too tired to wake up|Sore calf|Redness around your cut
    Not bruising|No swelling|Sudden swelling|Weak pulse
"""
ADVICE = """
    Drive|Heavy lifting|Have chest pain|Stop your blood thinner|Do not eat solid food|Call 911
    Call our office|Go to the emergency room|Skip your pills|Take two pills|Double your dose
    Stop taking aspirin|Hold your insulin|Fast after midnight|Remove your bandage|Pull out the drain
    Cut your stitches|Soak your cut|Swim|Take a bath|Drink alcohol|Smoke|Climb a ladder|Run|Squat
    Put ice on bare skin|Put heat on swelling|Put cream on bruising|Rub the bruises
    Sleep on your stomach|Stay in bed all day|Bend over|Return to work|Go back to the gym
    Lift your child|Fly|Have sex|Wear contact lenses|Eat nothing|Blow your nose
    Ignore dizziness|Dizzy after driving|Tired, but drive|Work when tired|Get up without help
"""


def named_in(rows: str) -> list[str]:
    return [item for row in rows.split("\n") for item in row.strip().split("|") if item]


@pytest.mark.parametrize("heading", ["These are normal:", "Stop and rest if you:"])
@pytest.mark.parametrize("item", named_in(REASONS_TO_GET_HELP) + named_in(ADVICE))
def test_anything_more_than_a_harmless_symptom_is_still_a_problem(heading: str, item: str):
    assert is_a_problem(f"{heading}\nBruising\n{item}")


@pytest.mark.parametrize("heading", [heading for heading, _ in SYMPTOMS])
@pytest.mark.parametrize("item", ["Drive", "Coughing up blood"])
def test_every_heading_about_symptoms_asks_about_the_rest(heading: str, item: str):
    assert is_a_problem(f"{heading.rstrip(':')}:\nFeel dizzy\n{item}")


@pytest.mark.parametrize(
    "heading",
    [
        "These are not normal:",
        "These are common mistakes:",
        "These are normal, but avoid:",
        "These are normal once your surgeon agrees:",
        "Stop if you:",
        "Do not rest if you:",
        "Stop driving and rest if you:",
    ],
)
def test_heading_that_only_starts_like_one_about_symptoms_is_unclear(heading: str):
    assert is_a_problem(f"{heading}\nDrive\nSquat")
