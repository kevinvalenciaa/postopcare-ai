"""The words that can stand in a heading without making it ban what is below it.

A heading with any other word may do so, as "Common mistakes" does. So a word belongs here only if
no heading made of these words alone tells a patient what not to do.
"""

from __future__ import annotations

import re

from core.wording import straight_quotes

_HARMLESS_WORDS = frozenset(
    """
    a abdomen abdominal ability able about acetaminophen activities activity adding additional
    adult advice after again age ahead aid aids air alarm all allergies always am ambulance
    amount amounts an and anesthesia ankle antibiotic antibiotics anticipate antinausea any
    appendectomy appetite apple appointment appointments april are arm arms around arrange
    arrival arrive arrives artery as aspirin assistance asthma at august awake baby back back-up
    bag bags bake balance ball bananas bandage bandages barrier basic basics bath bathing
    bathrobe bathroom baths be beans bed bedroom bedside bedtime before beginning being belly
    belongings belt bend bending bends benefits beside better beverage beverages bill billing
    bills biopsy birth bladder blanket blankets bleeding blender blood body bone bones boot
    boots bottle bottles bowel bowels bowl bra brace brain bread breakfast breast breastfeeding
    breath breathing breaths bring bringing broth bruising brush brushing building bunion butter
    buy by bypass c-section calcium call calling calls calm calories can cane capsule capsules
    car card cardiac cards care caregiver cares caring cast cataract catheter cells center
    cereal cesarean chair change changes changing chart check checklist cheek chest chicken
    child children chin choice choices choose choosing circulation clean cleaning clinic closure
    cloth clothes clothing clots colace cold collar colon colonoscopy color comes comfort
    comfortable comforting coming common company compression congratulations constipation
    contact contacts containers continue control cooking cool copay copy corner costs cotton
    cough coughing count countertop cover coverage covered covers crackers cream creams crutch
    crutch-walking crutches cup cups curtain daily date dates day days daytime december deep
    dental deodorant department departure desk details device diabetes diary diet different
    digestion dinner directions discharge dish dishes disk distance do doctor docusate does
    doing door dose doses down drain drainage drains dressing dressings drink drinking drinks
    drive driver driving drop drops drug drugs drugstore dry duration during each ear earliest
    early ears easy eat eating effect effects eggs elbow elevate elevating elevation emergency
    employer emptying encourage end energy enjoy entry equipment er errands essentials evening
    evenings every everyday everything exam examples exams exercise exercises exercising expect
    expected extraction eye eyedrops eyelid eyes f fabric face fact facts fall family fast
    fasting father february feeding feeds feel feeling feels feet fever fever-free few fiber
    fiber-rich fifth fill final find finding finger fingers finish first fish fitness five
    floaters floor floss fluid fluids focus follow follow-up following followup food foods foot
    for forearm forearms form forms fourth fracture free freezer frequency fresh fri friday
    friend friendly friends from fruit fruits full fusion gabapentin gallbladder games gas gauze
    general gentle gently get getting girl glasses glossary go goal goals going good gown grain
    grains great grocery groin group guidance guide guidelines habits hair hand handout hands
    handy happen happens have having head heal healed healing health healthcare healthy heart
    heel height help helped helper helpers helpful helping helps here hernia hernias high
    high-fiber high-protein hint hints hip hoarse hoarseness hobbies holds home hope hospital
    hotel hotline hour hourly hours house household houses how hydrated hydration hydrocodone
    hygiene hysterectomy i ibuprofen ice ideal ideas identification identify if immunizations
    implant implants important improve improving in in-home incentive inch inches incision
    incisions include included includes indigestion indoors infant infection information inhaler
    injection injections insert inside instructions instruments insurance into is it itch
    itching items january jaw job joint joints juice july june keep kegel key kidney kids kit
    kitchen knee knees know lab labs language laparoscopic large laundry layers lb lbs learn
    learning leaving left leg legs length level levels lid life lifestyle lift lift-chair
    lifting light line linens lips liquid liquids list listen little liver living location
    locations lodging log logs long look looking lotion lots lozenges lunch lung lungs m machine
    main make manage management managing many march mask massage may mcg meal meals mealtime
    meaning measure measuring meat medical medicare medicated medication medications medicine
    medicines meds meet meeting memory mental menu mesh message mg middle mild milestones milk
    mind minute minutes miralax ml mobile mobility moisturizer mom mon monday money monitor
    monitoring month monthly months mood more morning mornings most mother motion mouth move
    movement moving much muscle muscles music must-do my name names nap napkins naproxen naps
    narcotic narcotics nasal natural nausea nearby neck need needed needs nerve nerves new
    newborn next night nights nightstand nipple no-cost noise noon normal nose note notes
    noticing november now number numbers nurse nurses nutrients nutrition oatmeal october of
    office often oils ointment ok okay older on once one operation opioid opioids oral order
    orders organs orthopedic other our out outdoors outing outpatient over overnight oxycodone
    oxygen oz p pack packing pad pads page paid pain pair pajamas pantry paperwork parent
    parents parking part partner partners parts password pasta patch patches path patient
    patients payment peeing per percocet personal pets pharmacist pharmacy phase phases phone
    phones phoning physical picture pieces pill pillow pillowcase pillows pills place places
    plan planned planning plate please plenty pm pneumonia pocket points portal portion portions
    position positions positive possible post-op post-surgery postop postoperative posture
    potassium potatoes practice pre-op pregnancy prenatal preparation preparations prepare
    preparing prepped prescribed prescribing prescription prescriptions pressure prevention
    problem problems procedure procedures products program progress promote prop prostate
    protecting protection protein protein-rich protocol provider providers pulse pump pumps
    purpose purse putting puzzle puzzles question questions quick quiet range ranges rash rate
    rating reach read reading ready real reasons receive receiving recipe recipes recliner
    recommend recommendations recommended record records recover recovering recovery refill
    refills refrigerator regular rehab rehabilitation relax reliable relief relieve relieving
    remember reminded reminder reminders removal repair repetitions replacement report reports
    reps reputable request resources respiratory rest restart restarting restful resting results
    resume resuming return returning rice ride rides right ringing robe rolls room rooms rotator
    routine safe safely safety salad salt sample samples sandwich sat saturday scabs scale scar
    scarf scars schedule schedules school schooling seat seating second section self-care
    self-check senna sensation sensations september serving servings sessions set seven severity
    sex shampoo shape shaving shirt shirts shoes shopping shorts shot shots shoulder shoulders
    shower showering showers showing shown side side-effects sign signs simple single sink sinus
    sit-to-stand site size skills skin sleep sleepiness sleeping sleepy sleeve sling slippers
    slowly small smile smoking smoothies snack snacking snacks soap socks soft some someone soon
    sore soreness sores sounds soup soups source sources special specialist speech spinal spine
    spirometer splint sponge spoon spouse spray stable stage stages stair stairs standard
    staples start start-up starter starting stationary status stay steady step steps stiffness
    still stitch stitches stockings stomach stool stools store strength strengthen strengthening
    stretch stretches stretching strong success such suggested suggestions suitable summary sun
    sunday supper supplement supplements supplies supply support supporting surgeon surgeons
    surgery surgical surgical-site survey suture sutures swallow swallowing sweating sweatpants
    swelling symptom symptoms syringe tablet tablets take take-home taken takes taking talk
    talking tape task tasks tea teach team teeth telephone temperature temporary tendon test
    tests thank that the their then therapist therapists therapy thermometer these they thigh
    things third this three throat through thu thumb thursday thyroid time time-line timeframe
    timeline timer times timing tips tired tiredness tissue tissues to toast today toe toes
    together toilet tomorrow tonight tonsil tonsillectomy tonsils tooth toothbrush top topic
    topics total toward towel towels tracker tracking tramadol transport transportation travel
    trays treat treating treatment treatments trip trouble try tube tubing tue tuesday tummy two
    tylenol type types typical typically ultrasound under understand understanding underwear
    uniform unit units unpack up upcoming update upper upset urinate urinating urine us use used
    useful using usual usually vaccine vaccines vegetable vegetables vein veins very video
    videos vision visit visiting visitors visits vitamin vitamins voice voiding volume vomit
    vomiting wake waking walk walker walking walks wallet want warm warmth wash washcloth
    washcloths washing watching water watery ways we wear wearing website wed wedge wednesday
    week weekday weekend weekends weekly weeks weight welcome well wellbeing wellness what
    wheelchair when where which while who whole whom why wig will window wipes wisdom with word
    words work workday worker working workplace worth wound wounds wrap wrist year years yellow
    yet-to yogurt you your yourself youth zone zones
    """.split()
)
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*(?:'t)?")
_ENDING = re.compile(r"'(?!t\b)\w+")  # "surgeon's", "you'll"


def has_only_harmless_words(heading: str) -> bool:
    plain = straight_quotes(heading).lower()
    return _HARMLESS_WORDS.issuperset(_WORD.findall(_ENDING.sub("", plain)))
