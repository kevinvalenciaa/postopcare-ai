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
    "Swimming is not OK.",
    "Driving is not allowed.",
    "Hot tubs are not safe.",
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

DONTS_WITH_WHAT_WE_DO = [
    "Don't remove the bandage. We will change it.",
    "We will change the bandage. Do not remove it.",
    "Do not remove your stitches. We’ll take them out in 10 days.",
    "Do not drive. Your doctor will tell you when you can start driving again.",
    "Don’t drive for 6 weeks. We’ll talk about it at your checkup.",
]

KEEPING_AWAY = [
    "Stay out of the pool for 2–3 weeks.",
    "► Stay out of the pool for 4 weeks",
    "Stay out of the pool until Dr. Lee says it’s OK.",
    "Keep your incisions out of the sun for 1 year.",
    "For 1 year, keep your incisions out of direct sunlight.",
    "Stay out of the tub, the pool and the lake until your cut has closed and we’ve checked it.",
    "Stay away from people who are sick.",
    "Stay out of the pool until your cut has closed and your surgeon says it’s OK.",
    "Do not smoke, and stay away from people who do.",
    "Do not swim. Keep your incisions out of the sun.",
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

WHAT_WE_DO_AND_A_STEP = [
    "Do not drive. We will tell you when you can and bring your sling.",
    "Do not drive. Take your pain medicine.",
    "We will change it.",
    "Don't remove the bandage. We will change it. Keep it dry.",
    "Don't remove the bandage. We will change it and you can shower then.",
    "Don't remove the bandage. We will change it, so come in tomorrow.",
    "Do not drive. We will see you in 2 weeks.",
    "Do not eat. We will tell you to drink.",
]

KEEPING_AWAY_AND_A_STEP = [
    "Keep your incisions out of the sun. Use sunscreen.",
    "Keep your incisions out of the sun and wear a hat.",
    "Keep your incisions out of the sun, or cover them.",
    "Keep your incisions out of the sun for 1 year and cover them.",
    "Keep your incisions out of the sun with clothing.",
    "Wash your hands often and stay away from people who are sick.",
    "Stay away from people who are sick, and wash your hands.",
    "Stay away from smoke Take your pills.",
    "Stay away from smoke and your dressing should be changed daily.",
    "Stay away from smoke and have your dressing changed daily.",
    "Do not smoke, and stay in bed.",
]

STEP_IN_THE_MIDDLE = [
    "Do not smoke, drink 8 glasses of water a day, and stay away from alcohol.",
    "Do not drive, raise your leg, and stay away from stairs.",
    "Do not lift, do your leg exercises 3 times a day, and stay away from stairs.",
    "Do not lie flat, prop yourself up on pillows, and stay away from spicy food.",
    "Do not take baths, clean the cut with soap each day, and keep it out of the sun.",
]

STEP_BESIDE_ANOTHER_SENTENCE = [
    "Do not smoke, continue your blood thinner. Stay away from alcohol.",
    "Do not remove the bandage and come in on Monday. We will change it.",
    "Do not remove the bandage. We will change it (continue your blood thinner).",
]

STEP_BEHIND_A_MARK = [
    "Stay out of the pool for 4 weeks (continue your blood thinner).",
    "Stay out of the pool for 4 weeks… continue your blood thinner.",
    "Stay out of the pool for 4 weeks – continue your blood thinner.",
    "Stay out of the pool for 4 weeks plus raise your leg.",
]

# "•" starts a line of its own. Any other sign can be the bullet of a next row too.
STEP_IN_THE_NEXT_ROW = [
    "► Stay out of the pool for 4 weeks ► Drink 8 glasses of water a day",
    "Do not smoke. Stay away from alcohol ◦ Raise your leg when you sit",
    "‣ Stay out of the pool for 4 weeks ‣ Drink 8 glasses of water a day",
    "» Stay away from alcohol » Raise your leg when you sit",
    "Stay out of the pool for 4 weeks ➔ Drink 8 glasses of water a day",
    "Stay out of the pool for 4 weeks § Drink 8 glasses of water a day",
    "o Stay out of the pool for 4 weeks o Drink 8 glasses of water a day",
    "Do not remove the bandage ► Raise your leg. We will change it.",
    "Do not remove the bandage. We will change it ► Raise your leg",
    "Stay out of the pool for 4 weeks Drink 8 glasses of water a day",
    "Do not remove the bandage  Raise your leg. We will change it.",
]

NOT_AWAY_FROM_ANYTHING_BAD = [
    "Stay out of bed as much as you can.",
    "Keep your arm out of the sling when you shower.",
    "Keep your medicine out of reach of children.",
    "Stay off your feet.",
]

KEEPING_AWAY_NEAR_A_SIGN = [
    "Stay out of the pool.\n✗",
    "Drive ✗\nStay out of the pool.",
    "✓ Stay out of the pool.",
]


@pytest.mark.parametrize(
    "text",
    [
        *AVOID_LINES,
        *DONTS_WITH_WHAT_WE_DO,
        *KEEPING_AWAY,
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
        *WHAT_WE_DO_AND_A_STEP,
        *KEEPING_AWAY_AND_A_STEP,
        *STEP_IN_THE_MIDDLE,
        *STEP_BESIDE_ANOTHER_SENTENCE,
        *STEP_BEHIND_A_MARK,
        *STEP_IN_THE_NEXT_ROW,
        *NOT_AWAY_FROM_ANYTHING_BAD,
        *KEEPING_AWAY_NEAR_A_SIGN,
    ],
)
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)
