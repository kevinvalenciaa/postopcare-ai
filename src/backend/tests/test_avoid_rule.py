import pytest

from core.avoid_rule import is_avoid_line

AVOID_LINES = [
    "Don't lift more than 10 lb for 2 weeks.",
    "Don’t drive until you can brake hard without pain.",
    "Do not drink alcohol",
    "do not take more than 6 caplets in 24 hours, unless directed by a doctor",
    "Never drive while taking opioids.",
    "Avoid stairs for 2 days.",
    "No heavy lifting.",
    "Please don't soak the cuts.",
    "For 2 weeks, don't lift more than 10 lb.",
    "- Don't smoke.",
    "Don't drive. Don't drink alcohol.",
    "Avoid baths.\nAvoid pools.",
    "Do NOT sit in water. And do not go into a pool until your doctor says it’s OK.",
    "You should not drive for 2 days.",
    "No driving while you are taking opioids.",
    "Don't drive until Dr. Lee says it's safe.",
    "Don't put the cuts under water, such as in a bath or pool, until they heal or we say it's safe.",
]

DONTS_WITHOUT_A_COMMAND = [
    "You can't drive for 1 week.",
    "You cannot take a bath for 2 weeks.",
    "Can't swim for 4 weeks.",
    "You may not drive for 24 hours.",
    "You won't be able to drive for 2 weeks.",
    "Nothing over 10 lb for 2 weeks.",
    "Nothing heavier than a gallon of milk.",
    "Driving is not allowed for 24 hours.",
    "You are not to lift anything over 10 lb.",
    "Absolutely no driving for 24 hours.",
    "It is important not to lift for 2 weeks.",
    "✗ Drive",
    "❌ Smoking",
    "⛔️ Take a bath",
    "✗ No swimming",
    "✗ Drive ✗ Lift over 10 lb",
    "Drive ✗",
    "Drive. ✗",
    "- Drive ❌️",
    "Drive ✗\nSwim ✗",
    "Do not drive ✗",
    "First 2 weeks: ✗ Drive",
    "First 2 weeks: Drive ✗",
]

DONTS_AFTER_A_TIME = [
    "For 24 hours do not drive, drink alcohol or sign papers.",
    "For the first 6 weeks do not twist on your new knee.",
    "Until your 6-week visit you may not golf, run or jump.",
    "After surgery never smoke.",
    "While taking narcotics do not drive.",
    "If you are on oxycodone do not drink alcohol.",
    "Do not eat, drink or smoke after midnight.",
]

DONTS_UNDER_A_HEADING = [
    "LIFTING: Nothing over 10 lb",
    "LIFTING - Nothing over 10 lb",
    "LIFTING. Nothing over 10 lb.",
    "3. DRIVING. Do not drive for 2 weeks.",
    "Wound care: Do not use peroxide.",
    "IMPORTANT: Do not drive.",
    "Driving and pain pills: never drive after taking oxycodone.",
    "Driving: not for 2 weeks",
    "BATHS, POOLS, HOT TUBS: None until 2 weeks after surgery.",
    "SEXUAL ACTIVITY: None x 2 weeks.",
    "SMOKING: Don't.",
    "Activity restrictions: LIFTING: Nothing over 20 lb",
    "DAYS 2 TO 10: AVOID: gripping hard",
    "Days 2-10: No gripping.",
    "First 24 hours: Do not drive.",
    "Week 1: DRIVING: Do not drive.",
]

OTHER_LINES = [
    "Eat small meals at first.",
    "Take your pain medicine as prescribed. Don't drive while taking opioids.",
    "Don't drive while taking opioids. Take your pain medicine as prescribed.",
    "Avoid baths, but showers are fine.",
    "Avoid baths; take showers.",
    "Avoid baths - take showers.",
    "Avoid ibuprofen: take acetaminophen.",
    "Don't take a bath. Shower instead.",
    "Don't take a bath. And take your medicine.",
    "Don't worry if you feel tired.",
    "Don't forget to take your medicine.",
    "Don't hesitate to call us.",
    "No dressing is needed.",
    "No follow-up visit needed.",
    "Nobody should smoke near you.",
    "You don't need to change the dressing.",
    "Normal meals are fine.",
    "Don't wait to call us.",
    "No restrictions.",
    "No driving. take your pain medicine.",
    "If you can't sleep, take your pain medicine.",
    "Skip a dose if you feel sick.",
    "You can't feel your arm for the first day.",
    "You should not feel pain when you walk.",
    "",
]

DONTS_AFTER_AN_INTRODUCTION = [
    "Do not: lift more than 10 lb",
    "Don’t: soak the cuts",
    "Avoid: driving for 1 week",
    "No: heavy lifting",
    "Never: drive while taking opioids",
    "You should not: drive",
    "Things to avoid: stairs",
    "For 2 weeks, do not: drive",
    "Activity restrictions: No lifting over 10 lb",
    "Activity restrictions: driving for 1 week",
    "Do not: drive; swim; lift a child.",
    "Do not: Lift: children",
    "Do not:\nDrive\nSwim",
    "NOT OK\nDrive\nSwim",
    "✗\nDrive\nSwim",
    "First 2 weeks: Things to avoid:\nDrive\nSwim",
    "Common mistakes: Avoid these:\nDrive\nSwim",
    "What could hurt your healing: Do not:\nDrive",
    "To prevent constipation: Avoid these:\nCheese\nIron pills",
]

OTHERS_AFTER_AN_INTRODUCTION = [
    "Do not: worry if you feel tired",
    "Avoid: baths, but showers are fine",
    "Avoid: baths. Take your medicine.",
    "Activity restrictions: walk every day",
    "Activity restrictions: take your pain medicine first",
    "Activity restrictions: driving is OK after 2 days",
    "Activity restrictions: lifting 10 lb or less",
    "Activity restrictions: none",
    "Do: walk every day",
    "Call us if you have: no bowel movement for 3 days",
    "If you can't: call us",
    "Can I drive? No: ask us first",
    "Avoid: baths; take showers.",
    "Avoid: ibuprofen: take acetaminophen",
    "Do not:\nDrive\nTake your pills with food",
    "Do not:\nDrive\nCall us with questions.",
    "NOT OK\nOK\nDrive\nWalk",
    "Take your pills without food: Avoid these:\nDrive",
    "Walk every day: Do not:\nDrive",
    "Do not:",
]


WHAT_THE_PATIENT_CANT_DO_YET = [
    "You can't feel your arm yet",
    "You can't lift your arm yet.",
    "You can't take a deep breath without pain.",
    "You can't eat much at first.",
    "You may not feel hungry.",
    "You may not need pain medicine.",
    "If you can't drive, ask a friend for a ride.",
    "If your cuts do not hurt, you can shower.",
    "If there is no bleeding take the bandage off.",
    "Nothing is wrong if you feel tired.",
]

LINES_THAT_ALSO_SAY_WHAT_TO_DO = [
    "For pain take acetaminophen, do not take ibuprofen.",
    "After 2 days you may shower, do not soak.",
    "For 2 days rest and do not drive.",
    "Do not soak the cut, pat it dry.",
    "Do not drive and take your pills with food.",
    "No baths, showers are fine.",
    "No shower for 2 days, then shower every day.",
    "You can't drive, so have someone take you home.",
    "Avoid constipation by drinking plenty of water.",
    "No baths (showers are OK).",
    "Do not take baths, you may shower.",
    "LIFTING: Nothing over 10 lb. Walk every day.",
    "Showers only: no baths.",
    "Clear liquids only: no solid food.",
    "Week 1: Rest. No driving.",
    "SHOWER: OK after 48 hours.",
    "Diet: no restrictions.",
    "✗ Drive ✓ Walk",
    "✗ Baths, but showers are fine",
    "⛔ Call us before you take ibuprofen",
    "☒ Walk every day",
]


@pytest.mark.parametrize(
    "text",
    [
        *AVOID_LINES,
        *DONTS_AFTER_AN_INTRODUCTION,
        *DONTS_WITHOUT_A_COMMAND,
        *DONTS_AFTER_A_TIME,
        *DONTS_UNDER_A_HEADING,
    ],
)
def test_line_of_only_donts_is_an_avoid_line(text: str):
    assert is_avoid_line(text)


@pytest.mark.parametrize(
    "text",
    [
        *OTHER_LINES,
        *OTHERS_AFTER_AN_INTRODUCTION,
        *WHAT_THE_PATIENT_CANT_DO_YET,
        *LINES_THAT_ALSO_SAY_WHAT_TO_DO,
    ],
)
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)
