"""The condition that a line says itself, and lines whose opening only looks like one."""

import pytest

from core.own_conditions import option_opening, says_whom_it_is_for
from db.models import Option

OPENINGS = {
    Option.drain: [
        "If you have a drain: Empty it twice a day.",
        "If you have a drain, empty it twice a day.",
        "If you have a drain, empty it twice a day",
        "IF YOU HAVE A DRAIN: EMPTY IT TWICE A DAY",
        "• If you have a drain, empty it twice a day.",
        "If you have drains, write down how much each one collects.",
        "If you have a surgical drain, keep the bulb squeezed flat.",
        "If you have a JP drain, measure the fluid at 8 a.m. and 8 p.m.",
        "If you go home with a drain, a nurse will show you how to empty it.",
        "If you're going home with a drain, we'll teach you how to care for it.",
        "If you still have a drain, don’t take a bath.",
        "While you have a drain, do not shower.",
        "If you have a drain – keep it below your waist.",
        "If you have a drain: no baths or pools",
        "If you have a drain, call us if the fluid smells bad or turns green.",
        "If you have a drain, empty and measure it twice a day.",
        "If you have a drain, empty it twice a day and write down the amount.",
        "If you have a drain, keep it clean and dry.",
        "If you have a drain, empty it 2 - 3 times a day.",
        "If you have a drain, empty it 2–3 times a day.",
        "If you have a drain, call us if your temperature is 101°F or higher.",
        "If you have a drain, call us if your temperature is 101 °F or higher.",
        "If you have a drain, call us if your temperature is 101 ° F or higher.",
        "If you have a drain, call us if your temperature is 101 ° or higher.",
        "If you have a drain, call us if your temperature is over 101° for 2 days.",
        "If you have a drain, empty it twice a day, and write down how much comes out.",
        "If you have a drain in place, pin it to your shirt.",
        "If you have a drain, then empty it every morning.",
        "If you have a drain, have someone help you empty it.",
        "If you have a drain, your nurse will take it out at your first visit.",
        "If  you  have a drain,  empty it.",
    ],
    Option.stitches: [
        "If you have stitches to take out, see us 10 days after surgery.",
        "If you have stitches to remove: Come back after 2 weeks.",
        "If you have stitches that need to be removed, we will take them out at your first visit.",
        "If you have stitches that need to come out, call us for a visit.",
        "If you have sutures that must be removed, keep them dry.",
        "If you have stitches that don’t dissolve, don’t pull on them.",
    ],
    Option.blood_thinner: [
        "If you take a blood thinner, ask us when to start it again.",
        "If you take a blood thinner: Call us before you take ibuprofen.",
        "If you take blood thinners, you may bruise more easily.",
        "If you are on a blood thinner, call us right away if you hit your head.",
        "If you're taking a blood-thinning medicine, tell your dentist.",
        "While you take blood thinners, use a soft toothbrush.",
        "While on blood thinners, avoid contact sports.",
        "If you take a blood thinner, call Dr. Lee before you take Advil.",
        "If you take a blood thinner, see us on Monday.",
        "If you take a blood thinner, do NOT take ibuprofen.",
        "If you take a blood thinner, call us if you fall, hit your head, or can't stop a nosebleed.",
    ],
    Option.opioid: [
        "If you take an opioid, don't drive.",
        "If you take opioids, do not drive or drink alcohol.",
        "If you take opioid pain medicine: Use a stool softener.",
        "While taking narcotic pain medicine, do not drive.",
        "When you take narcotics, eat something first.",
        "If you take opioids, do not drive, even if you feel fine.",
    ],
    Option.acetaminophen: [
        "If you take acetaminophen, don’t take more than 3,000 mg a day.",
        "If you take Tylenol, do not take more than 3,000 mg in 24 hours.",
        "If you take acetaminophen (Tylenol), check your cold medicine for it too.",
    ],
}

# Each of these also speaks to other patients, or may do so.
TRAPS = {
    "more than one thing": [
        "If you take a blood thinner, use herbs or take vitamins, tell us.",
        "If you have a drain, live more than an hour away, or have no ride, stay nearby.",
        "If you take a blood thinner, drink alcohol or smoke, ibuprofen can harm you.",
        "If you take a blood thinner (or aspirin), call us first.",
        "If you have a drain, if you have stitches, keep them dry.",
        "If you have a drain or a catheter, keep it dry.",
        "If you have a drain or a catheter: Keep it dry.",
        "If you have a drain, a catheter or both, keep them dry.",
        "If you have a drain, a catheter, or stitches, keep them dry.",
        "If you have a drain, splint or cast, keep it dry.",
        "If you have a drain, stitches or staples, keep the area dry.",
        "If you have a drain, or were told to rest, stay in bed.",
        "If you have a drain and stitches, keep both dry.",
        "If you have a drain/catheter: Keep it dry.",
        "If you have a drain, have a fever or feel sick, call us.",
        "If you have a drain, take opioids or live alone, ask for help.",
        "If you have stitches or staples to take out, see us in 10 days.",
        "If you take a blood thinner or aspirin, call us first.",
        "If you take a blood thinner, aspirin or ibuprofen, call us first.",
        "If you take a blood thinner, such as aspirin, call us first.",
        "If you take a blood thinner, like aspirin, call us first.",
        "If you take a blood thinner, drink alcohol or smoke, call us first.",
        "If you take opioids or sleeping pills, do not drive.",
        "If you take acetaminophen and ibuprofen, take them 3 hours apart.",
        "If you have a drain, cast or boot, keep it dry.",
        "If you take a blood thinner, have kidney disease, or are over 65, call us.",
        "If you take a blood thinner, have diabetes, call us.",
        "If you take opioids, sleeping pills, or drink alcohol, do not drive.",
        "If you take a blood thinner, any other medicine, or vitamins, tell us.",
        "If you are on a blood thinner, are over 60 or have ulcers, don't take ibuprofen.",
        "If you are on a blood thinner, over 60, or have ulcers, don't take ibuprofen.",
        "If you have a drain, you may also have stitches, keep both dry.",
        "If you have a drain - or two - keep them dry.",
        "If you have a drain: or a catheter: keep it dry.",
        "If you have a drain and it leaks, call us.",
        "If you take an opioid, a sedative or both, do not drive.",
    ],
    "another condition": [
        "Unless you have a drain, you can shower after 2 days.",
        "Unless you have a drain: Shower after 2 days.",
        "If your drain was removed, cover the spot for 2 days.",
        "If your drain is out, you may shower.",
        "Once your drain is out, you may shower.",
        "Until your drain is out, do not take a bath.",
        "If you had a drain, keep the spot covered.",
        "If you had a drain: Keep the spot covered.",
        "If you have no drain, you can shower after 2 days.",
        "If you don't have a drain, you can shower after 2 days.",
        "If you do not have a drain: Shower after 2 days.",
        "If you have a drain that was removed, cover the spot.",
        "If you have a drain put in later, we will call you.",
        "Even if you have a drain, walk every day.",
        "Whether or not you have a drain, walk every day.",
        "If you or your partner have a drain, call us.",
        "If you took a blood thinner before surgery, ask us when to restart it.",
        "If you stopped your blood thinner, ask us when to restart it.",
        "If you normally take a blood thinner, ask us when to restart it.",
        "If you don't take a blood thinner, you can take ibuprofen.",
        "If you take a blood thinner for your heart, call us first.",
        "If you do not take opioids, you can drive after 2 days.",
        "If you are no longer taking opioids, you can drive.",
        "If you stop taking opioids, you can drive.",
        "Only if you have a drain: empty it.",
        "If the patient has a drain, empty it.",
        "If you think you have a drain, call us.",
    ],
    "no clear opening": [
        "If you have questions about your drain, call us.",
        "If you have a clogged drain, call us.",
        "If you have drainage, change the bandage.",
        "If you have drain pain, call us.",
        "If you have a drain problem, call us.",
        "If you have a drain empty it twice a day.",
        "If you have a drain:",
        "If you have a drain",
        "Do you have a drain? Empty it twice a day.",
        "Empty it twice a day if you have a drain.",
        "Drain care: Empty it twice a day.",
        "Call us if you have a drain that leaks.",
        "If you have a drain, unless we told you something else, keep it dry.",
        "Do not drive while taking opioids.",
        "Take acetaminophen if you have pain.",
        "You may have a drain. Empty it twice a day.",
        "If you have a drain, which will come out later, keep it dry.",
        "If you have a drain – even a small one – keep it dry.",
        "If you have a drain: ____",
        "For 2 weeks: If you have a drain: no baths.",
    ],
    "a part for everyone": [
        "If you have a drain: see us in 1 week / no drain: 2 weeks",
        "If you have a drain, see us in 1 week, all others in 2 weeks.",
        "If you have a drain, have someone drive you, and if you have a fever or chills call us.",
        "If you have a drain, don't shower. Otherwise you can shower after 2 days.",
        "If you have a drain, don't shower; otherwise shower after 2 days.",
        "If you have a drain, wait 5 days to shower, otherwise wait 2 days.",
        "If you have a drain, empty it daily. Walk every day.",
        "If you have a drain: Empty it daily. Walk every day.",
        "If you have a drain: Empty it daily; walk every day.",
        "If you have a drain, empty it daily, and everyone should walk every day.",
        "If you have a drain, wait 5 days to shower, or 2 days if you don't.",
        "If you have a drain:\nEmpty it daily\nWalk every day",
        "If you have a drain: • Empty it daily • Walk every day",
        "If you have a drain, wait 5 days to shower (2 days without one).",
        "If you have a drain, wait 5 days to shower, if not, 2 days.",
        "If you have a drain, wait 5 days to shower, and patients with none can shower now.",
        "If you have a drain, call us if you have a fever, you can shower after 2 days.",
        "If you have a drain, empty it daily, but walk every day even without it.",
        "If you have a drain: Empty it daily, but walk every day.",
        "If you have a drain, empty it daily but walk every day.",
        "If you have a drain, empty it daily and walk every day.",
        "If you have a drain: Empty it daily and walk every day.",
        "If you have a drain, empty it daily, then walk for 10 minutes.",
        "If you have a drain, empty it daily (and walk every day).",
        "If you have a drain, empty it daily (walk every day).",
        "If you have a drain, empty it daily & walk every day.",
        "If you have a drain: Empty it daily, walk every day.",
        "If you have a drain, empty it daily, also walk every day.",
        "If you have a drain, empty it daily and dry your cut after a shower.",
        "If you have a drain, empty it daily and take it easy.",
        "If you have a drain, empty it daily and keep your cut dry until it heals.",
        "If you have a drain, keep it pinned and walk.",
        "If you take opioids, do not drive and drink plenty of water.",
        "If you take opioids, do not drive and rest.",
        "If you take opioids, do not drive, and climb stairs slowly.",
        "If you take acetaminophen, count every dose and call us if you have a fever.",
        "If you take a blood thinner, call us first, though you can always take Tylenol.",
        "If you have a drain, do not shower, with or without a cover.",
        "If you have a drain, wait 5 days to shower, 2 days without it.",
    ],
    "something else than the choice means": [
        "If you have stitches, keep them dry.",
        "If you have stitches: Keep them dry.",
        "If you have stitches that dissolve, leave them alone.",
        "If your stitches need to come out, see us in 10 days.",
        "If you have staples, we will take them out.",
        "If you take aspirin, call us first.",
        "If you take warfarin, call us first.",
        "If you take pain medicine, do not drive.",
        "If you take prescription pain medicine, do not drive.",
        "If you take Tylenol with codeine, do not drive.",
        "If you take Tylenol or Advil, take it with food.",
        "If you take a sedative, an opioid or both, do not drive.",
    ],
    "a list or a row of its own behind it": [
        "If you have a drain, keep it dry: Walk every day",
        "If you take a blood thinner, call us: No tub baths for 2 weeks after surgery",
        "If you have a drain: Do not: pull on it",
        "If you have a drain: Call us if: you have a fever",
        "If you have a drain, keep it dry Walk every day",
        "If you have a drain: Pin it up Small meals are best",
        "If you have a drain: Pin it up NO TUB BATHS",
        "If you have a drain, sleep with it on Write down your temperature",
        "If you have a drain, sleep with it on Yard work can wait",
        "If you have a drain, keep it in Milk",
        "If you take a blood thinner, call Do not take aspirin",
        "► If you have a drain, keep it dry ► No tub baths for 2 weeks ► Do not smoke",
        "If you have a drain, call us at 402-555-0100 ° No tub baths for 2 weeks",
        "If you have a drain, keep it dry/no tub baths for 2 weeks",
        "If you have a drain, keep it dry–no tub baths for 2 weeks",
    ],
}

# The last ones are characters of symbol fonts, as Word uses them.
SIGNS_BETWEEN_ROWS = "►➤◆»→|/▪●■◦°‣✓✗❖★☐>~#=+\\_\uf0b7\uf0a7\uf0fc"

OWN_CONDITIONS = [
    (Option.drain, "If you have a drain: Empty it twice a day."),
    (Option.drain, "Empty it twice a day if you have a drain."),
    (Option.drain, "If you have a drain or a catheter, keep it dry."),
    (Option.drain, "If your drain was removed, cover the spot."),
    (Option.drain, "Patients with a drain: empty it twice a day."),
    (Option.stitches, "If you have stitches, keep them dry."),
    (Option.blood_thinner, "While you take blood thinners, you could bleed too much."),
    (Option.opioid, "Don’t drive while taking opioids."),
    (Option.opioid, "Do not: drive while you take opioid pain pills"),
    (Option.acetaminophen, "If you take Tylenol, check your cold medicine for it too."),
]
NO_CONDITIONS = [
    (Option.drain, "Empty the drain twice a day."),
    (Option.drain, "Drain: Empty it twice a day."),
    (Option.drain, "If it falls out, call us."),
    (Option.drain, "If you see pus, call us. Empty the drain twice a day."),
    (Option.drain, "If you see pus, call us and empty the drain."),
    (Option.stitches, "Your stitches need to come out at a follow-up visit."),
    (Option.blood_thinner, "Take your blood thinner at the same time each day."),
    (Option.blood_thinner, "If you take warfarin, call us first."),
    (Option.opioid, "If you take it with food, it upsets your stomach less."),
    (Option.opioid, "If you take ibuprofen, take it with food."),
    (Option.acetaminophen, "Acetaminophen: don’t take more than 6 caplets in 24 hours."),
]


@pytest.mark.parametrize(
    ("option", "text"), [(option, text) for option, texts in OPENINGS.items() for text in texts]
)
def test_a_line_that_opens_with_one_condition_is_for_those_patients(option: Option, text: str):
    assert option_opening(text) is option


@pytest.mark.parametrize("text", [text for texts in TRAPS.values() for text in texts])
def test_a_less_clear_line_is_for_everyone(text: str):
    assert option_opening(text) is None


@pytest.mark.parametrize("sign", SIGNS_BETWEEN_ROWS)
def test_a_row_with_several_bullets_is_for_everyone(sign: str):
    rows = ["If you have a drain, keep it dry", "no tub baths for 2 weeks", "do not smoke"]
    assert option_opening(f" {sign} ".join(rows)) is None


@pytest.mark.parametrize("mark", ["2.", "2)", "(2)", "b.", "b)", "o", "ü", "Ø"])
def test_a_row_with_several_marks_is_for_everyone(mark: str):
    row = f"If you have a drain, keep it dry {mark} no tub baths for 2 weeks"
    assert option_opening(row) is None


@pytest.mark.parametrize("option", Option)
def test_every_option_has_an_opening(option: Option):
    assert OPENINGS[option]


@pytest.mark.parametrize(("option", "text"), OWN_CONDITIONS)
def test_a_text_with_its_own_condition_needs_no_other(option: Option, text: str):
    assert says_whom_it_is_for(text, option)


@pytest.mark.parametrize(
    ("option", "text"), [(option, text) for option, texts in OPENINGS.items() for text in texts]
)
def test_a_line_marked_by_its_words_says_whom_it_is_for(option: Option, text: str):
    assert says_whom_it_is_for(text, option)


@pytest.mark.parametrize(("option", "text"), NO_CONDITIONS)
def test_any_other_text_needs_a_condition_in_front(option: Option, text: str):
    assert not says_whom_it_is_for(text, option)
