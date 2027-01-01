import pytest

from core.avoid_rule import is_avoid_line, may_add_a_step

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

DONTS_WITH_A_REASON = [
    "Do not cut your stitches. They will be removed at your visit.",
    "Do not remove your bandage. Your surgeon wants to see it first.",
    "Do NOT drink alcohol while you take pain medicine. It's not safe.",
    "Do NOT pick at the surgical tape or glue. Over time, these will come off on their own.",
    "Do not lift more than 10 pounds for 2 weeks. The strain could make your neck bleed.",
    "Do not take a bath until your incisions have healed. This usually takes around 2 weeks.",
    "Do not put your incision under water. This means no swimming, tub baths, or hot tubs.",
    "Smoking slows healing. Do not smoke.",
    "Do not smoke, vape (use e-cigarettes), or chew tobacco for at least 4 weeks after surgery. "
    "These limit blood flow and make it hard for your body to heal well. "
    "They also make it hard to sleep well.",
    "To be safe, it’s also a good idea to avoid anything like manicures, pedicures, or tattoos. "
    "If needles or tools have bacteria on them, this could also lead to an infection.",
    "In the weeks after surgery:\n- Avoid soda and fizzy drinks. These can cause gas.\n"
    "- You may feel like you want to eat, but you may get full easily.\n"
    "- You may not feel like eating because food doesn’t taste or smell right to you.",
]

DONTS_ABOUT_SEVERAL_THINGS = [
    "Do not drive, lift or swim.",
    "Do not drive, take a bath or swim.",
    "Do not eat chips, toast or other sharp foods for 2 weeks.",
    "Do not drink coffee, tea, or soda at night.",
    "Do NOT play sports where you could get hit or fall, like football, hockey, or soccer.",
    "Avoid bending, lifting and twisting for 6 weeks.",
    "Avoid bending and lifting because it is bad for your back.",
    "Avoid smoking and being around people who are smoking.",
    "Avoid nuts, seeds and raw vegetables for 4 weeks.",
    "Avoid alcohol, Xanax and driving for 24 hours.",
    "Don't drive for 1 week, or while you're taking opioid pain medicine.",
    "Do not lift anything heavier than a full kettle (about 4 pounds).",
    "Do not drink and drive.",
    "Avoid crowds and sick people.",
    "Avoid tight clothes and belts.",
    "Avoid smoking, alcohol, and stress.",
    "Avoid beans, cabbage, onions and soda.",
    "Avoid raw, spicy and fried foods.",
    "Never mix alcohol and opioids.",
    "Do not swim until the cut is healed and dry.",
    "Do not drive until you feel alert and can brake hard.",
]

# The last word that joins them shows it, so nobody has to know what "nail polish" is.
DONTS_IN_A_LIST = [
    "Do not wear makeup, contact lenses or jewelry.",
    "Do not take fish oil, vitamin E, or herbal supplements.",
    "Do not cross your legs, bend past 90 degrees, or turn your toes in.",
    "Do not spit, use a straw or chew gum.",
    "Do not swim, rub your eye or wear makeup.",
    "Avoid perfume and hairspray.",
    "Avoid dust, smoke and pollen for 2 weeks.",
    "No golf, tennis and rough sports.",
]

# Nothing in them can be a step, whatever joins them.
DONTS_JOINED_BY_COMMAS = [
    "Avoid chewing gum, fish oil.",
    "Avoid gum, fish oil.",
    "Do not chew gum, fish oil.",
    "Avoid: gum, fish oil, popcorn.",
    "Avoid popcorn, jerky, pretzels.",
    "Avoid coffee, energy drinks & soda.",
    "Avoid hot tubs, lakes plus pools.",
    "Avoid golf/tennis/yard work.",
    "Avoid Popcorn, Fish Oil, Green Tea.",
    "Avoid caffeine (coffee, green tea).",
    "Do not take fish oil, vitamin E, melatonin.",
    "Do not go to concerts, bars.",
    "Stay away from smokers, pets, toddlers.",
    "Do not drive, push, pull.",
    "Do not smoke, chew gum, mow the lawn.",
    "Do not drive, lift your bag, climb ladders.",
    "Do not scratch the cut, use a straw or turn your toes in.",
    "Do not lift >10 lb or 10+ lb bags.",
]

DONTS_WITH_A_SHORT_FORM = [
    "Never have St. John's wort.",
    "Do not take St. John’s wort or ginkgo.",
    "Do not drive before you see Dr. Miller.",
    "Do not lift more than approx. 10 lb.",
    "Do not eat after 12 a.m. on the day of surgery.",
    "Do not eat or drink after 10 p.m. the night before.",
    "Avoid blood thinners, e.g. aspirin.",
    "Avoid blood thinners, i.e. aspirin.",
    "Do not compare ibuprofen vs. aspirin.",
]

# "Do not bend, raise your arm" can mean both. Under "Avoid" it is still a don't.
DONTS_THAT_MAY_ADD_A_STEP = [
    "Do not drive, raise your leg, and stay away from stairs.",
    "Do not lie flat, propping yourself up on pillows.",
    "Do not drive, massage the scar.",
    "Avoid stress, support groups.",
    "Avoid salt and more fiber.",
    "Avoid salty cheese, soft cheese.",
    "No driving, stairs and short walks.",
    "Avoid lifting, walking 3 times a day.",
    "Avoid running, swim.",
    "Do not smoke, prepare meals.",
    "Do not smoke, disinfect the counter.",
    "Do not drive & wear glasses.",
    "Avoid alcohol, nap.",
    "Do not lift, take ibuprofen.",
]

OFF_LIMITS = [
    "Contact sports are off limits.",
    "High-impact sports are off limits.",
    "Any high-impact sports or activities where you could fall or get hit are off limits for good "
    "(permanently).",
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
    "No baths (showers are fine, but no tubs).",
    "Do not smoke (wash your hands often and stay away from people who are sick).",
    "Do not strain (avoid constipation by drinking plenty of water).",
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
    "Do not eat after 10 p.m. take your pills with water.",
    "Do not park at 5 Main St. Take the elevator.",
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

# Whatever its verb is: no list of verbs has all of them.
STEP_BEHIND_A_DONT = [
    "Do not smoke, drink 8 glasses of water a day.",
    "Do not smoke ► Drink 8 glasses of water a day",
    "Do not smoke Drink 8 glasses of water a day",
    "Do not smoke, sip water or juice.",
    "Do not smoke, drink 8 glasses of water or juice a day.",
    "Do not lie flat and prop yourself up on pillows.",
    "Do not drive for 2 weeks, after that drive slowly.",
    "Do not take baths (sponge yourself instead).",
    "Do not take baths (sponge yourself).",
    "Baths are not allowed (showers are okay).",
    "Swimming is not allowed (walking is fine).",
    "Do not take aspirin, for pain swallow acetaminophen.",
    "Do not go to urgent care, go to the ER.",
    "Do not remove the bandage and come in on Monday.",
    "Do not smoke and your dressing should be changed daily.",
    "Avoid alcohol and rest.",
    "Avoid alcohol, bring your sling.",
    "No heavy lifting, activity as tolerated.",
]

STEP_IN_A_LIST = [
    "Do not lie flat, wear your sling or call us.",
    "Do not take aspirin, Tylenol or Advil is fine.",
    "Avoid salt and hydrate.",
    "Avoid salt and drink more water.",
    "Avoid stairs, elevators and ramps are fine.",
    "Avoid sugar and salt, squeeze a ball.",
    "Avoid stairs and use the handrail every time.",
]

# A capital can begin a step that lost its full stop, or stand in a title.
ALLOWED_BESIDE_WHAT_TO_AVOID = [
    "Avoid bending (walking is okay).",
    "Avoid lifting, walking is fine.",
    "Avoid lifting, walking OK",
    "Avoid lifting, showering can start tomorrow.",
    "Avoid lifting, walking won't hurt.",
    "Avoid lifting, walk 3 times a day.",
    "Do not run, swim instead.",
    "Do not drive, call us if you have chest pain or trouble breathing.",
]

CAPITAL_THAT_IS_NO_NAME = [
    "Do not smoke, Hydrate.",
    "Avoid alcohol, and Hydrate.",
    "No Caffeine and Hydrate.",
    "Do not smoke, and Come in on Monday.",
]

STEP_BEHIND_AN_OR = [
    "Stay out of the pool for 4 weeks or ice the knee.",
    "Do not smoke or we need to see you on Monday.",
    "Do not take baths or your dressing should be changed daily.",
]

DONTS_ABOUT_MEDICINES = [
    "Do not take more than directed (see overdose warning).",
    "Do not take ibuprofen (Advil, Motrin) or naproxen (Aleve).",
    "Do not take Advil, Motrin and Aleve for 7 days.",
    "Avoid alcohol, Xanax and driving for 24 hours.",
]

STEP_IN_A_REASON = [
    "Do not drive. Your nurse will check the drain after you empty it twice a day.",
    "Do not cut your stitches. They will be removed at your visit, so come in on Monday.",
    "Do not cut your stitches. They need to be rinsed twice a day.",
    "Do not pull at the bandage. It should be changed tomorrow.",
    "Do not pull at the bandage. It can be removed after 2 days.",
    "Do not take baths. It can help to raise your leg.",
    "Do not take baths. It can cause bleeding, so raise your leg.",
    "Do not take baths. It is best to sponge yourself.",
    "Do not remove the bandage. Your surgeon wants you to rinse it daily.",
    "Do not smoke. Use gum. It can make you very drowsy.",
    "Avoid caffeine. It will keep you up.\n"
    "- Only drink a little coffee, tea or soda during the day.\n"
    "- Do not drink coffee, tea, or soda at night.",
]

# "Ice makes it feel better" and "your goal is 30 minutes" ask for something in other words.
STEP_THAT_READS_LIKE_A_REASON = [
    "Do not scratch. If your foot turns blue, we need to check it.",
    "Do not scratch. If you use lotion, the itching will go away.",
    "Do not pull off the tape. If you soak it in warm water, it will come off.",
    "Do not get the bandage wet. The bandage comes off after 2 days.",
    "Do not lift your arm. Your sling comes off for exercises.",
    "Do not stay in bed all day. Your goal is 30 minutes of walking.",
    "Do not use a heating pad. Ice makes it feel better.",
    "Do not lie flat. You will feel less pain with your head raised.",
    "Do not take off the stockings. They keep your blood from clotting.",
]

REASONS_WITHOUT_A_DONT = [
    "It can make you very drowsy.",
    "They will be removed at your visit.",
    "Your surgeon wants to see it first.",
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
DONTS_FOR_A_TIME_IN_WORDS = [
    "Don’t go back to high-impact sports, for the rest of your life.",
    "Do not smoke, or drink alcohol, for the rest of the day.",
    "Do not swim, for the first few weeks after surgery.",
    "Do not swim, for at least a week.",
    "Do not play contact sports, for life.",
]
DONTS_WITH_A_LIST_OF_RISKS = [
    "Do not do anything with a risk of falls and hits.",
    "Avoid any sport with a risk of falls, hits and tackles.",
]
STEP_BESIDE_A_TIME_IN_WORDS = [
    "Do not drive, for the rest of the day drink plenty of water.",
    "Do not drive, for the first week after surgery sleep on your back.",
    "Do not swim, for a week, and rest your arm.",
]
STEP_BESIDE_A_RISK = [
    "Do not do anything with a risk of falls and rest often.",
    "Do not do anything with a risk of falls, hits and use your walker.",
]
DONTS_THAT_SAY_NOT_OK = [
    "It is not OK to swim.",
    "It's not okay to drive yet.",
    "It is still not OK for you to lift your child.",
    "It is not OK to run.",
    "It is not OK to have sex.",
    "It is not OK to get the cut wet.",
    "It is not OK to go swimming.",
    "Driving is not OK yet.",
    "Contact sports are still not OK yet.",
]
DONTS_BEHIND_A_DASH = [
    "Weeks 1 to 5—Please do not drive.",
    "Driving—please, no driving for 2 weeks.",
    "Day 1 - Kindly avoid alcohol.",
    "Weeks 1 to 5—Do not drive.",
    "Weeks 1 to 5–no driving.",
    "Weeks 1 to 5--Do not drive.",
    "Weeks 1 to 5-Do not drive.",
    "Lifting—do not lift more than 10 pounds.",
    "Driving—not for 2 weeks.",
    "No driving—no lifting.",
]
# Here the condition or the reason belongs to what is ruled out.
DONTS_WITH_A_CONDITION_OR_REASON = [
    "Driving if you feel dizzy is not safe.",
    "Driving when taking opioids is not safe.",
    "Swimming until your cut has healed is not allowed.",
    "Smoking is not allowed because it slows healing.",
    "Do not drive because it is not safe.",
]
STEP_BECAUSE_OF_A_DONT = [
    "Stay home because driving is not allowed.",
    "Wear the brace since bending is not OK.",
    "Use the elevator, as stairs are not safe.",
    "Use a cane, as standing alone is not safe.",
    "Have someone with you because being alone is not safe.",
    "You should wear the boot because running isn't allowed.",
]
STEP_IF_SOMETHING_IS_RULED_OUT = [
    "Use a walker if walking is not safe.",
    "For the first 2 weeks, use a cane if walking is not safe.",
    "Take a bath when showers are not allowed.",
    "Take a taxi while driving is off limits.",
    "Ask for help if you can't stand.",
    "Rest when lifting isn't possible.",
    "Rest whenever walking is not safe.",
]
# No list has every symptom, so what isn't surely an activity bans nothing.
NOT_OK_BUT_NOTHING_TO_AVOID = [
    "It is not OK to be in pain.",
    "It is not OK to have a high fever.",
    "It is not OK to have a lot of pain.",
    "It is not OK to run a fever.",
    "It is not OK to get more and more short of breath.",
    "It is not OK to go a week without a bowel movement.",
    "It is not OK to cough up blood.",
    "It is not OK to feel dizzy for days.",
    "Pain with walking is not OK yet.",
]
# "Shower—do not bathe" can ask for the shower.
DONT_BEHIND_WHAT_MAY_BE_A_STEP = [
    "Rest—please do not drive.",
    "Shower—do not bathe.",
    "Rest—do not drive.",
    "Do not drive—take a taxi.",
]


# The review page asks staff to start a line with "Please" if patients should do all of it.
DONTS_SAID_POLITELY = [
    "Please, no driving.",
    "Please, do not drive.",
    "Please avoid alcohol.",
    "Please, for 2 weeks, do not drive.",
    "For 2 weeks, please, no driving.",
    "Please also do not smoke.",
    "Also, please don't smoke.",
    "So please never smoke.",
    "Please, please do not drive.",
    "Please just don't lift anything.",
    "Kindly do not drive.",
    "Kindly avoid alcohol.",
    "Please remember not to drive.",
    "Please note: no driving for 2 weeks.",
    "Please note that you must not drive.",
    "Please be sure to stay away from alcohol.",
    "Do not drive, please.",
    "Please stay away from alcohol.",
    "Please, stay out of the pool.",
    "Kindly keep the cut out of water.",
    "Stay out of the pool, please.",
]

DONTS_IN_OTHER_WORDS = [
    "Skip hot tubs.",
    "Skip the gym and contact sports for 2 weeks.",
    "Skip alcohol until your visit.",
    "Stop aspirin.",
    "Stop taking ibuprofen for 7 days.",
    "Stop smoking.",
    "Quit smoking.",
    "Give up alcohol for 2 weeks.",
    "Stay off the stairs.",
    "Put off flying for 6 weeks.",
    "Refrain from smoking.",
    "Refrain from driving because it is not safe.",
    "Abstain from sex for 6 weeks.",
    "Steer clear of alcohol.",
    "Hold off on driving.",
    "Hold off on running and the gym for a while.",
    "Hold off on vacuuming, mopping and yard work until your back is strong enough.",
    "Stay off the stairs because they are not safe.",
    "Hold off on your exercises until your visit.",
    "Refrain from smoking or drinking alcohol for 1 or 2 weeks.",
    "Wait to drive.",
    "Wait to drive or lift until your visit.",
    "Do not drive, and skip hot tubs.",
    "Please skip hot tubs.",
    "Please stop aspirin.",
    "Please refrain from smoking.",
    "Please, hold off on driving.",
    "Kindly wait to drive.",
    "Skip hot tubs, please.",
]

# Under "Avoid", "Skip your exercises" could be read as "do your exercises".
ORDERS_TO_LEAVE_SOMETHING_GOOD = [
    "Skip your exercises if you have pain.",
    "Skip your water pill for 2 days.",
    "Skip breakfast on the day of your visit.",
    "Please skip a dose if you feel sick.",
    "Stop your blood thinner.",
    "Please stop the antibiotic.",
    "Stay off your left leg.",
    "Stay off work for 2 weeks.",
    "Put off your visit.",
]

ORDERS_ABOUT_WHEN_TO_STOP = [
    "Stop aspirin on day 10.",
    "Stop ibuprofen 7 days before surgery.",
    "Stop taking aspirin after 7 days.",
    "Stop driving if you feel dizzy.",
    "Quit smoking before your wound heals.",
    "Stop and rest if you feel dizzy.",
    "Stop if it hurts.",
]

WAITING_FOR_SOMETHING = [
    "Wait 2 weeks.",
    "Wait 2 weeks to drive.",
    "If you have a drain, wait 5 days to shower, and patients with none can shower now.",
    "Please wait for us to call.",
    "Wait for someone to drive you home.",
    "Wait to hear from us.",
    "Wait to put in the next drop.",
    "Hold off until we call.",
]

STEP_BESIDE_A_DONT_IN_OTHER_WORDS = [
    "Skip hot tubs and drink plenty of water.",
    "Refrain from smoking, and walk every day.",
    "Wait to drive, and take a taxi.",
    "Stop aspirin, take acetaminophen.",
    "Stop aspirin for 7 days, then restart it.",
    "Stop smoking or call the quit line.",
    "Stop driving and pull over while you feel dizzy.",
    "Hold off on driving and walk more.",
    "Please do not drive, and please walk every day.",
    "Please rest, and do not drive.",
    "Please walk every day.",
    "Please note: walk every day.",
    "Please shower: no baths.",
    "Kindly rest.",
]


@pytest.mark.parametrize(
    "text",
    [
        *AVOID_LINES,
        *DONTS_WITH_WHAT_WE_DO,
        *DONTS_WITH_A_REASON,
        *DONTS_ABOUT_SEVERAL_THINGS,
        *DONTS_IN_A_LIST,
        *DONTS_JOINED_BY_COMMAS,
        *DONTS_WITH_A_SHORT_FORM,
        *DONTS_THAT_MAY_ADD_A_STEP,
        *DONTS_ABOUT_MEDICINES,
        *OFF_LIMITS,
        *KEEPING_AWAY,
        *DONTS_AFTER_AN_INTRODUCTION,
        *DONTS_WITHOUT_A_COMMAND,
        *DONTS_AFTER_A_TIME,
        *DONTS_UNDER_A_HEADING,
        *DONTS_FOR_A_TIME_IN_WORDS,
        *DONTS_WITH_A_LIST_OF_RISKS,
        *DONTS_THAT_SAY_NOT_OK,
        *DONTS_BEHIND_A_DASH,
        *DONTS_WITH_A_CONDITION_OR_REASON,
        *DONTS_SAID_POLITELY,
        *DONTS_IN_OTHER_WORDS,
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
        *STEP_BEHIND_A_DONT,
        *ALLOWED_BESIDE_WHAT_TO_AVOID,
        *CAPITAL_THAT_IS_NO_NAME,
        *STEP_BEHIND_AN_OR,
        *STEP_IN_A_LIST,
        *STEP_IN_A_REASON,
        *STEP_THAT_READS_LIKE_A_REASON,
        *REASONS_WITHOUT_A_DONT,
        *NOT_AWAY_FROM_ANYTHING_BAD,
        *KEEPING_AWAY_NEAR_A_SIGN,
        *STEP_BESIDE_A_TIME_IN_WORDS,
        *STEP_BESIDE_A_RISK,
        *STEP_BECAUSE_OF_A_DONT,
        *STEP_IF_SOMETHING_IS_RULED_OUT,
        *NOT_OK_BUT_NOTHING_TO_AVOID,
        *DONT_BEHIND_WHAT_MAY_BE_A_STEP,
        *ORDERS_TO_LEAVE_SOMETHING_GOOD,
        *ORDERS_ABOUT_WHEN_TO_STOP,
        *WAITING_FOR_SOMETHING,
        *STEP_BESIDE_A_DONT_IN_OTHER_WORDS,
    ],
)
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)


@pytest.mark.parametrize("text", DONTS_THAT_MAY_ADD_A_STEP)
def test_dont_that_may_add_a_step_is_an_unsure_one(text: str):
    assert may_add_a_step(text)


@pytest.mark.parametrize(
    "text",
    [
        *AVOID_LINES,
        *DONTS_ABOUT_SEVERAL_THINGS,
        *DONTS_IN_A_LIST,
        *DONTS_JOINED_BY_COMMAS,
        *DONTS_WITH_A_SHORT_FORM,
        *DONTS_WITH_A_REASON,
        *DONTS_AFTER_AN_INTRODUCTION,
        *DONTS_SAID_POLITELY,
        *DONTS_IN_OTHER_WORDS,
    ],
)
def test_plain_dont_is_no_unsure_one(text: str):
    assert not may_add_a_step(text)


def test_reads_a_very_long_list_in_no_time():
    assert is_avoid_line("Do not drive" + ", lift your bag" * 100)
