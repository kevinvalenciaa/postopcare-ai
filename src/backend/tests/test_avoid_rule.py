import pytest

from core.avoid_rule import Reading, is_avoid_line, read_line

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
    "Avoid chips, toast and anything with sharp edges.",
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
    "No gum, water and other clear fluids.",
    "Do not drive, splint your cough or lift.",
    "Do not ride a bike and drink juice.",
    "Avoid aspirin unless it is for your heart, which you should stay on.",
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

DONTS_WITH_A_WARNING = [
    "Do not lift anything heavy, or you may bleed.",
    "Do not drive or you can hurt someone.",
    "Do not eat after midnight, or your surgery must be canceled.",
    "Do not eat after midnight or we have to cancel your surgery.",
]
DONTS_JOINED_BY_A_SLASH = [
    "Do not lift / push / pull for 6 weeks.",
    "Do not smoke / vape.",
    "Do not eat / drink after midnight.",
    "Do not take aspirin / ibuprofen.",
]
DONTS_WITH_A_PURPOSE = [
    "Do not lift so you can heal.",
    "Do not drive so that the cut can heal.",
    "Do not smoke, so that your bones can heal.",
    "Avoid stairs, as much as you can.",
    "Do not drive, for any reason.",
]
DONTS_WITH_A_DANGER = [
    "Do not fly for 2 weeks. Cabin pressure can make the bubble expand.",
    "Do not use a heating pad. The sore skin burns in minutes.",
    "No straws. The suction can pull out the clot.",
    "Do not take extra Tylenol, because your pain pill has it too.",
    "Do not drive, to let the cut heal.",
    "Do not drive. Do not worry.",
]
# A danger has the same words as these orders: "it loosens the wrap".
ORDERS_LIKE_A_DANGER = [
    "No dust, loosen the wrap.",
    "No ladders and tampons, loosen your belt.",
    "Do not sneeze. Pop a mint.",
]
DONTS_WITHOUT_HELP = [
    "No bending and lifting without help.",
    "Do not walk, climb stairs without help.",
]
DONTS_UNTIL_WE_SAY_SO = [
    "Do not drive. Your surgeon will tell you when you can.",
    "Do not drive. We will let you know if you need to come back.",
    "Do not remove the bandage. We will change it when you come in.",
    "Do not pull on the drain. We will remove it when it drains less than 30 mL a day.",
]
# On each side of these words can stand something else.
DONTS_THAT_MAY_TURN_AROUND = [
    "Do not remove / change the bandage.",
    "Do not use a straw, rinse, spit for 24 hours.",
    "No solid food for 24 hours, then toast and soup.",
    "Nothing by mouth for 6 hours, then sips of water.",
    "Avoid baths, just take showers.",
    "Do not swim until the cut heals, it is fine to shower.",
    "Do not soak the cut. This means no baths, short showers only.",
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
    "Once no fluid has come out for 2 days, you can stop covering it.",
    "White patches in the throat are normal and are not an infection.",
    "When can I shower? Usually 5 days after surgery, unless we've told you not to.",
    "We can't refill your pills after hours.",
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
    "After 2 days you may shower, do not soak.",
    "For 2 days rest and do not drive.",
    "Do not soak the cut, pat it dry.",
    "Do not drive and take your pills with food.",
    "No baths, showers are fine.",
    "You can't drive, so have someone take you home.",
    "Avoid constipation by drinking plenty of water.",
    "No baths (showers are OK).",
    "Do not smoke (wash your hands often and stay away from people who are sick).",
    "Do not strain (avoid constipation by drinking plenty of water).",
    "Do not take baths, you may shower.",
    "LIFTING: Nothing over 10 lb. Walk every day.",
    "Do not lift more than 10 lb approx. Walk every day.",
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
    "Do not drive. Take your pain medicine.",
    "Do not eat after 10 p.m. take your pills with water.",
    "Do not park at 5 Main St. Take the elevator.",
    "We will change it.",
    "Don't remove the bandage. We will change it. Keep it dry.",
    "Don't remove the bandage. We will change it, so come in tomorrow.",
]

KEEPING_AWAY_AND_A_STEP = [
    "Keep your incisions out of the sun. Use sunscreen.",
    "Keep your incisions out of the sun and wear a hat.",
    "Keep your incisions out of the sun, or cover them.",
    "Keep your incisions out of the sun with clothing.",
    "Wash your hands often and stay away from people who are sick.",
    "Stay away from people who are sick, and wash your hands.",
    "Stay away from smoke Take your pills.",
]

STEP_IN_THE_MIDDLE = [
    "Do not smoke, drink 8 glasses of water a day, and stay away from alcohol.",
]

STEP_BESIDE_ANOTHER_SENTENCE = [
    "Do not smoke, continue your blood thinner. Stay away from alcohol.",
    "Do not remove the bandage and come in on Monday. We will change it.",
    "Do not remove the bandage. We will change it (continue your blood thinner).",
]

STEP_BEHIND_A_MARK = [
    "Stay out of the pool for 4 weeks – continue your blood thinner.",
]

# "•" starts a line of its own. Any other sign can be the bullet of a next row too.
STEP_IN_THE_NEXT_ROW = [
    "► Stay out of the pool for 4 weeks ► Drink 8 glasses of water a day",
    "‣ Stay out of the pool for 4 weeks ‣ Drink 8 glasses of water a day",
    "Stay out of the pool for 4 weeks ➔ Drink 8 glasses of water a day",
    "Stay out of the pool for 4 weeks § Drink 8 glasses of water a day",
    "o Stay out of the pool for 4 weeks o Drink 8 glasses of water a day",
    "Stay out of the pool for 4 weeks Drink 8 glasses of water a day",
]

# Whatever its verb is: no list of verbs has all of them.
STEP_BEHIND_A_DONT = [
    "Do not smoke, drink 8 glasses of water a day.",
    "Do not smoke ► Drink 8 glasses of water a day",
    "Do not smoke Drink 8 glasses of water a day",
    "Do not smoke, drink 8 glasses of water or juice a day.",
    "Do not take baths (sponge yourself instead).",
    "Baths are not allowed (showers are okay).",
    "Swimming is not allowed (walking is fine).",
    "Do not go to urgent care, go to the ER.",
    "Avoid alcohol and rest.",
]

STEP_IN_A_LIST = [
    "Do not take aspirin, Tylenol or Advil is fine.",
    "Avoid salt and drink more water.",
    "Avoid stairs, elevators and ramps are fine.",
]

# A capital can begin a step that lost its full stop, or stand in a title.
ALLOWED_BESIDE_WHAT_TO_AVOID = [
    "Avoid bending (walking is okay).",
    "Avoid lifting, walking is fine.",
    "Avoid lifting, walking OK",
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
    "Do not cut your stitches. They will be removed at your visit, so come in on Monday.",
    "Do not take baths. It can help to raise your leg.",
    "Do not take baths. It can cause bleeding, so raise your leg.",
    "Do not take baths. It is best to sponge yourself.",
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
    "Do not smoke, or chew tobacco, for 4 weeks.",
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
]
# A line with a don't in it isn't under "Do" without a question either.
BANS_IN_OTHER_WORDS = [
    "Do not, and we can't say this often enough, put your finger in your belly button.",
    "We don't allow smoking anywhere on campus.",
    "It's 2 a.m. and the socket is throbbing: still no aspirin, it makes you bleed.",
    "Gallbladder out on Monday, chili on Saturday? Please don't.",
    "During thunderstorms do not recharge the implant; the charger isn't surge protected.",
    "Corneal graft patients must never use leftover drops.",
    "Aspirin and ginger tea: we ask you not to have them.",
    "Contact sports, PE and recess are off limits for 6 weeks.",
    "Work, school and sports are all on hold until Dr. Nguyen sees you.",
    "Work and school are on hold until your visit.",
    "Work is out until your visit.",
    "Hot tubs, saunas & steam rooms are out for at least 6 weeks.",
    "Nicotine patches, gum and vapes are not OK either.",
    "Neither driving nor drinking is safe while you take Norco.",
    "Ice should never touch bare skin.",
    "If you feel dizzy do not drive or climb stairs.",
    "Aspirin: None for 1 week.",
]
# Unlike "You can't feel your toes", which describes
BANS_THAT_SAY_YOU_CANT = [
    "You can't wear makeup for a week.",
    "You cannot use a hot tub for 6 weeks.",
    "You can't have anything to eat after midnight.",
    "You cannot pick up your toddler.",
    "You can't put weight on that leg.",
]
DONTS_THAT_OPEN_LIKE_AN_ORDER = [
    "Make sure you don't drive.",
    "Make sure that you do not lift anything heavy.",
    "Be sure you don't bend at the waist.",
    "Remember not to drive.",
    "Try to not cough hard.",
]
DONTS_ABOUT_ONE_THING = [
    "Wear no jewelry.",
    "Use no lotion on the cut for 2 weeks.",
    "You cannot lift your baby for 6 weeks.",
    "Please skip hot tubs until your visit.",
    "Skip the gym for 2 weeks.",
]
BANS_WITH_MORE_WORDS_IN_THE_MIDDLE = [
    "Foods such as nuts are not allowed.",
    "Drinks such as soda are off limits.",
    "Medicines such as ibuprofen are not recommended.",
    "Diet: foods such as nuts are not allowed",
    "The gym when you have a drain is off limits.",
]
# Only the reason says what isn't OK.
STEPS_WITH_A_BAN_AS_THEIR_REASON = [
    "Use a walker if walking is not safe.",
    "Stay home because driving is not allowed.",
    "Take a taxi while driving is off limits.",
    "Take a taxi as driving is not allowed.",
]
STEPS_THAT_REASSURE = [
    "Remember not to hesitate to call us.",
    "Be sure not to forget your pills.",
    "Try not to worry about the swelling.",
]
# The patient would miss the "don't" under Do, and the step under Avoid.
DONTS_AND_STEPS_IN_ONE = [
    "Do not smoke, drink 8 glasses of water a day.",
    "No heavy lifting, light chores OK.",
    "Do not go to urgent care, go to the ER.",
    "Do not: lift a child, and ask a neighbor to help.",
    "Lift nothing heavier than a gallon of milk.",
    "Eat or drink nothing after midnight.",
    "Take no baths until day 10.",
]
STEPS_WITH_A_CLEAR_NO = [
    "Rest often, and do not lift a child.",
    "When you shower, use warm water, not hot.",
    "Use pads, not tampons, for the first 6 weeks.",
    "To pick up something light, bend your knees, not your back.",
    "Do not soak the cut. Use a washcloth.",
    "Take no more than 8 pills a day.",
]
DONTS_WITH_WHAT_COULD_HAPPEN = [
    "Do not lift more than 10 lb. You could get a hernia.",
    "Do not get your cast wet. A wet cast can fall apart.",
    "Do not walk barefoot. You could hurt your toes.",
    "Do not put a pillow under your knee. Your knee may get stiff.",
    "Do not bear weight on your foot. The bone has not healed yet.",
    "Do not use your arm to push yourself up. Your breastbone is still healing.",
    "No driving for 24 hours. You will be sleepy.",
    "Do not pick at the glue. It will peel off in about 2 weeks.",
]
# In a line of its own, such a reason would stand under Do, apart from its don't.
DONTS_JOINED_TO_AN_UNKNOWN_REASON = [
    "Do not drive while you wear the sling, because you need both hands on the wheel.",
    "Do not rub your eye, because you could move the lens.",
    "No driving for 24 hours, because you had sedation.",
]
# These have words of a danger, or of the reasons above, and allow or ask for something.
STEPS_WITH_WORDS_OF_A_DANGER = [
    "Do not remove the splint. You can loosen the wrap.",
    "Do not take the sling off. You can loosen it to eat.",
    "Do not crush the pill. You can tear it in half.",
    "Do not scratch. You can rub around the cut.",
    "Do not get up. Your partner can rub your feet.",
    "Do not use heat. Cold packs can bring down swelling.",
    "Do not touch the cut. Gel can kill germs on your hands.",
    "Do not stop the antibiotic. It will clear the infection.",
    "Do not drive. You could get a ride from a friend.",
    "Do not get up. You could fall without your walker.",
    "Do not take ibuprofen. It can cause bleeding, so restart your blood thinner on day 3.",
    "Do not get the bandage wet. Otherwise loosen the splint.",
    "Do not drive. You will be sleepy and need a ride.",
]
REASONS_IN_OTHER_WORDS = [
    "Do not wear your garment wrinkled: folds press a groove in the fat.",
    "Do not drive in the brace. The car is automatic.",
    "No driving for six months after a seizure, state law.",
]
# No list has every way to ask for something, so the page asks about these.
STEPS_IN_OTHER_WORDS = [
    "Avoid sun on the scar, or use SPF 30 when you go out.",
    "Do not get out of bed without help, press the call button or wake your family.",
    "For pain take acetaminophen, do not take ibuprofen.",
    "No shower for 2 days, then shower every day.",
    "No baths (showers are fine, but no tubs).",
    "Do not drive. We will tell you when you can and bring your sling.",
    "Don't remove the bandage. We will change it and you can shower then.",
    "Do not drive. We will see you in 2 weeks.",
    "Do not eat. We will tell you to drink.",
    "Keep your incisions out of the sun for 1 year and cover them.",
    "Stay away from smoke and your dressing should be changed daily.",
    "Stay away from smoke and have your dressing changed daily.",
    "Do not smoke, and stay in bed.",
    "Do not lift, do your leg exercises 3 times a day, and stay away from stairs.",
    "Do not lie flat, prop yourself up on pillows, and stay away from spicy food.",
    "Do not take baths, clean the cut with soap each day, and keep it out of the sun.",
    "Stay out of the pool for 4 weeks (continue your blood thinner).",
    "Stay out of the pool for 4 weeks… continue your blood thinner.",
    "Stay out of the pool for 4 weeks plus raise your leg.",
    "Do not smoke. Stay away from alcohol ◦ Raise your leg when you sit",
    "» Stay away from alcohol » Raise your leg when you sit",
    "Do not remove the bandage ► Raise your leg. We will change it.",
    "Do not remove the bandage. We will change it ► Raise your leg",
    "Do not remove the bandage  Raise your leg. We will change it.",
    "Do not smoke, sip water or juice.",
    "Do not lie flat and prop yourself up on pillows.",
    "Do not drive for 2 weeks, after that drive slowly.",
    "Do not take baths (sponge yourself).",
    "Do not take aspirin, for pain swallow acetaminophen.",
    "Do not remove the bandage and come in on Monday.",
    "Do not smoke and your dressing should be changed daily.",
    "Avoid alcohol, bring your sling.",
    "No heavy lifting, activity as tolerated.",
    "Do not lie flat, wear your sling or call us.",
    "Avoid salt and hydrate.",
    "Avoid sugar and salt, squeeze a ball.",
    "Avoid stairs and use the handrail every time.",
    "Avoid lifting, showering can start tomorrow.",
    "Avoid lifting, walking won't hurt.",
    "Avoid lifting, walk 3 times a day.",
    "Do not drive. Your nurse will check the drain after you empty it twice a day.",
    "Do not cut your stitches. They need to be rinsed twice a day.",
    "Do not pull at the bandage. It should be changed tomorrow.",
    "Do not pull at the bandage. It can be removed after 2 days.",
    "Do not remove the bandage. Your surgeon wants you to rinse it daily.",
    "Do not do anything with a risk of falls, hits and use your walker.",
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
        *DONTS_THAT_MAY_TURN_AROUND,
        *DONTS_WITH_A_WARNING,
        *DONTS_JOINED_BY_A_SLASH,
        *DONTS_WITH_A_PURPOSE,
        *DONTS_WITHOUT_HELP,
        *DONTS_WITH_A_DANGER,
        *DONTS_UNTIL_WE_SAY_SO,
        *DONTS_ABOUT_MEDICINES,
        *OFF_LIMITS,
        *KEEPING_AWAY,
        *DONTS_AFTER_AN_INTRODUCTION,
        *DONTS_WITHOUT_A_COMMAND,
        *DONTS_AFTER_A_TIME,
        *DONTS_UNDER_A_HEADING,
        *DONTS_FOR_A_TIME_IN_WORDS,
        *DONTS_WITH_A_LIST_OF_RISKS,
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
        *STEP_BEHIND_A_MARK,
        *STEP_IN_THE_NEXT_ROW,
        *STEP_BEHIND_A_DONT,
        *ALLOWED_BESIDE_WHAT_TO_AVOID,
        *STEP_IN_A_LIST,
        *STEP_IN_A_REASON,
        *REASONS_WITHOUT_A_DONT,
        *NOT_AWAY_FROM_ANYTHING_BAD,
        *KEEPING_AWAY_NEAR_A_SIGN,
        *STEP_BESIDE_A_RISK,
    ],
)
def test_any_other_line_is_not_an_avoid_line(text: str):
    assert not is_avoid_line(text)


@pytest.mark.parametrize(
    "text",
    [
        *STEP_BESIDE_ANOTHER_SENTENCE,
        *CAPITAL_THAT_IS_NO_NAME,
        *STEP_BEHIND_AN_OR,
        *STEP_THAT_READS_LIKE_A_REASON,
        *STEP_BESIDE_A_TIME_IN_WORDS,
        *STEPS_IN_OTHER_WORDS,
        *ORDERS_LIKE_A_DANGER,
        *BANS_IN_OTHER_WORDS,
        *REASONS_IN_OTHER_WORDS,
        *BANS_THAT_SAY_YOU_CANT,
        *STEPS_WITH_WORDS_OF_A_DANGER,
    ],
)
def test_dont_beside_unknown_words_is_asked_about(text: str):
    assert read_line(text) == Reading(is_avoid=True, is_sure=False)


@pytest.mark.parametrize("text", [*DONTS_THAT_MAY_ADD_A_STEP, *DONTS_THAT_MAY_TURN_AROUND])
def test_dont_that_may_add_a_step_is_an_unsure_one(text: str):
    assert not read_line(text).is_sure


@pytest.mark.parametrize(
    "text",
    [
        *AVOID_LINES,
        *DONTS_ABOUT_SEVERAL_THINGS,
        *DONTS_IN_A_LIST,
        *DONTS_JOINED_BY_COMMAS,
        *DONTS_WITH_A_SHORT_FORM,
        *DONTS_WITH_A_REASON,
        *DONTS_WITH_A_WARNING,
        *DONTS_JOINED_BY_A_SLASH,
        *DONTS_WITH_A_PURPOSE,
        *DONTS_WITHOUT_HELP,
        *DONTS_WITH_A_DANGER,
        *DONTS_UNTIL_WE_SAY_SO,
        *DONTS_AFTER_AN_INTRODUCTION,
    ],
)
def test_plain_dont_is_no_unsure_one(text: str):
    assert read_line(text).is_sure


@pytest.mark.parametrize(
    "text",
    [
        *DONTS_THAT_OPEN_LIKE_AN_ORDER,
        *DONTS_WITH_WHAT_COULD_HAPPEN,
        *DONTS_JOINED_TO_AN_UNKNOWN_REASON,
        *DONTS_ABOUT_ONE_THING,
        *BANS_WITH_MORE_WORDS_IN_THE_MIDDLE,
    ],
)
def test_dont_in_a_known_form_needs_no_question(text: str):
    assert read_line(text) == Reading(is_avoid=True, is_sure=True)


@pytest.mark.parametrize("text", DONTS_AND_STEPS_IN_ONE)
def test_dont_and_step_in_one_instruction_are_asked_about(text: str):
    assert read_line(text) == Reading(is_avoid=False, is_sure=False)


@pytest.mark.parametrize("text", STEPS_WITH_A_BAN_AS_THEIR_REASON)
def test_step_with_a_ban_as_its_reason_stays_a_step(text: str):
    assert not is_avoid_line(text)


@pytest.mark.parametrize("text", ["Skip the gym and rest.", "You cannot lift your arm."])
def test_words_that_only_look_like_a_dont_stay_where_they_are(text: str):
    assert not is_avoid_line(text)


def test_ban_with_a_case_in_the_middle_stays_a_dont():
    assert is_avoid_line("Golf if you feel dizzy is off limits.")


@pytest.mark.parametrize("text", STEPS_THAT_REASSURE)
def test_reassuring_words_forbid_nothing(text: str):
    assert read_line(text) == Reading(is_avoid=False, is_sure=True)


@pytest.mark.parametrize("text", STEPS_WITH_A_CLEAR_NO)
def test_step_with_a_clear_no_needs_no_question(text: str):
    assert read_line(text) == Reading(is_avoid=False, is_sure=True)


def test_reads_a_very_long_list_in_no_time():
    assert is_avoid_line("Do not drive" + ", lift your bag" * 100)
