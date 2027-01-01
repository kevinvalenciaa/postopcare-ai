"""The words that can stand in a heading without making it ban what is below it.

A heading with any other word may do so, as "Common mistakes" does. So a word belongs here only if
no heading made of these words alone tells a patient what not to do. Words that put something off,
give it to someone else or ask for a permission are missing: "First heal, then", "For your helper",
"Needs your surgeon's okay". So are words that hint at a risk or a limit: "Problem foods", "Hip
safety", "High in salt". Some are harmless in a phrase, such as "your first visit".
"""

from __future__ import annotations

import re

from core.wording import straight_quotes

_HARMLESS_WORDS = frozenset(
    """
    a abdomen abdominal ability able about acetaminophen acl action actions active activities
    activity adding additional address adhesive adult advice again age aid aids air alarm ale
    all almonds always am ambulance amount amounts amoxicillin an and anesthesia
    anesthesiologist ankle ankles annual antacid antacids antibiotic antibiotics antihistamine
    antinausea any anytime apixaban appendectomy appetite apple applesauce apply applying
    appointment appointments april arch are areola arm armchair armpit arms around arrange
    arranging arrival arrive arrives artery as aspirin assistance asthma at atorvastatin august
    avocado awake baby back back-up bag bagel bags bake balance ball bananas bandage bandages
    bar barrier bars basic basics basin bath bathing bathrobe bathroom baths be beans bed bedpan
    bedroom bedside bedtime beef beginning being belly belongings belt bench bend bending bends
    benefits berries beside better beverage beverages bill billing bills binder biopsy birth
    bladder bland blanket blankets bleeding blender blood bloodwork body bone bone-density bones
    book books boosts boot boots bottle bottles bouillon bowel bowels bowl bra brace braces
    brain bread breakfast breast breastbone breastfeeding breasts breath breathing breaths
    bridges bring bringing broccoli brochure broth bruise bruises bruising brush brushing bucket
    building builds bunion burping butter buy by bypass c-section cable calcium calf call
    calling calls calm calorie calories calves can cane canes caps capsule capsules car car-seat
    card cardiac cardiologist cards care cares caring carrots cartilage cast cat cataract
    catheter celebrex celecoxib cells center cephalexin cereal cervical cesarean chair
    chair-rise change changing chaplain chapter charger chart check-up check-ups checklist
    checkup cheek cheese chest chicken child children chin choice choices choose choosing
    chopped circle circles circulation clamshells class classes clean cleaning clear-liquid
    clinic clips clopidogrel closure cloth clothes clothing clots colace cold cold-pack collagen
    collar collarbone colon colonoscopy color comfort comfortable comfortably comforting commode
    common company compression concentrator confirm confirming congratulations constipation
    contact contacts containers continue control cooking cool cooler copay copy cord cords corn
    corner correctly corset costs cottage cotton cotton-swabs couch cough coughing coumadin
    count countertop cover coverage covered covering covers cpap crackers crafts cream creams
    crib crown crust crutch crutch-walking crutches ct cuff culture cup cups curtain cushion
    cushions custard cyclobenzaprine cylinder dab daily date dates day days daytime dear
    december deeply degrees deliver delivery dental denture dentures deodorant department
    departure desk details device devices diabetes diaper diapers diary diazepam diet dietitian
    digestion dilaudid dinner directions disability discharge discs dish dishes disk distance do
    doctor docusate does dog doing donor door doorway dose doses down drain drainage drains
    dressing dressings drink drinking drinks drive driver driveway driving drop drop-off drops
    drug drugs drugstore dry drying duration during each ear ear-drops eardrum early ears eat
    eating echo effect effects egg eggs ekg elbow elbows electrolyte electrolytes elevate
    elevating elevation eliquis emergency employer emptied emptying encourage end enema energy
    enjoy enoxaparin entry equipment er errands essentials evening evenings evenly every
    everyday everything exam examples exams exercise exercises exercising exhale expect expected
    extraction eye eyebrow eyedrop eyedrops eyelid eyes f fabric face face-washing fact facts
    famotidine fast fasting february feeding feeds feel feeling feels feet fever fever-free few
    fiber fiber-rich fiber-supplement fifth fill final find finding finger fingers finish fish
    fitness five flap floaters floor floss fluid fluids flyer fmla focus follow follow-up
    following followup food foods foot for forearm forearms forehead form forms formula fourth
    fracture free freezer frequency fresh fri friday friendly fruit fruits full full-liquid
    fusion gabapentin gallbladder gallon games garden-hose garment garments gas gauze gauze-pads
    gel gelatin gels general gentle gently get getting ginger girdle girl glasses glossary glove
    gloves glucometer glue glute glycol go goal goals goggles going good gown grab graft grafts
    grain grains gram grams grapes greeting grocery groin group guidance guide guidelines gum
    gums gut habits hair hairline hallway hamstring hand handbook handheld handout hands handy
    happen happens happily have having head health healthcare healthy hearing heart heel
    heel-toe heels height hello help helped helpful helping helps heparin here hernia hernias
    high-fiber high-protein hint hints hip hips hoarse hoarseness hobbies home honey hope hose
    hospital hotel hotline hour hourly hours house household houses how hr hummus hydrated
    hydration hydrocodone hygiene hysterectomy i ibuprofen idea ideal ideas identification
    identify if immobilizer immunizations implant implants important improve improving in
    in-home incentive inch inches incision incisions include included includes indigestion
    indoors infant infection information inhale inhaler inhalers injection injections insert
    inside insole instructions instruments insulin insurance interpreter intestine intestines
    into intro introduction is it itch itching item items jam january jaw jello joint joints
    journal juice juices july june kale keflex kegel key kidney kids kit kitchen knee knees know
    knuckles lab label labels labs labwork lamp lamps lancets language laparoscopic laptop latch
    laundry laxative laxatives layers lb lbs leaflet lean leaning learn learning left leg
    leggings legs length lens lentils level levels levothyroxine lid lidocaine life lifestyle
    lift lift-chair lifting ligament ligaments light like line linens lips liquid liquids
    lisinopril list listen liter liters little liver living location locations lodging log logs
    look looking lotion lots lovenox lozenge lozenges lumbar lunch lung lungs m machine
    magazines magnesia mailbox main make mammogram manage management managing many march
    marching mashed mask massage mat may mcg meal meals mealtime meaning meanwhile measure
    measuring meat medical medicare medicated medication medications medicine medicines meds
    meet meeting melon meloxicam memory meniscus mental menu mesh message metamucil metformin
    methocarbamol mg middle might mild milestones milk milliliters minute minutes miralax mix ml
    mobile mobility moist moist-heat moisturizer mon monday money month monthly months mood more
    morning mornings morphine most motion mouth move movement movies moving mri much muscle
    muscles music must-do my nail nails name names nap napkins naproxen naps narcotic narcotics
    nasal natural nausea nearby nebulizer neck nerve nerves new newborn newborns night
    nightlight nightly nights nightstand nipple no-cost noise noodle noodles noon norco normal
    nose note notes notice noticing november number number-scale numbers nurse nurses nursing
    nutrients nutrition nutritional nutritionist nuts oatmeal occupational october of office
    often oil oils ointment ointments older omeprazole on ondansetron one operation opioid
    opioids or oral orange oranges order orders organizer organs orthopedic other ounce ounces
    our outdoors outing outpatient ovaries ovary overnight overview oximeter oxycodone oxygen oz
    p pacemaker pack packing packs pad pads page paid pain pair pajamas palate palm palms
    pancreas pantry paperwork parking part parts password pasta patch patches path patient
    patients payment peaches peanut pears peas peeing pendulum pendulums per percent percocet
    persistent personal pet pets pharmacist pharmacy phase phases phone phone-charger phones
    phoning physical pick-up picture pieces pill pillbox pillow pillowcase pillows pills place
    places plain plan planned planning plate plavix please plenty plums pm pneumonia pocket
    points polyethylene popsicle popsicles porch pork portal portion portions positive possible
    post-op post-surgery postop postoperative posture potassium potato potatoes pour practice
    pre-op prednisone pregnancy prenatal preparation preparations prepare preparing prepped
    prescribed prescribing prescription prescriptions pretzels prevention print procedure
    procedures products program progress promote prop properly prostate protein protein-rich
    protocol proudly provider providers prunes pudding pulse pump pumping pumps pureed purpose
    purse puzzle puzzles qtips quad quads quantity quart quiet rail railings raiser ramp ramps
    range ranges rash rate rating ratings reach reacher read reading real reasons receive
    receiving recipe recipes recliner recommend recommendations recommended record recording
    records recover recovering recovery referral referrals refill refill-line refills
    refrigerator regular regularly rehab rehabilitation relax reliable relief relieve relieving
    remedies remedy remember reminded reminder reminders removal remove removes removing repair
    repairs repeat repeating repetitions replace replacement replacing report reports reps
    reputable request requests resources respiratory results retainer review reviewing rib ribs
    rice ride rides right ringing rinse rinses rinsing robe role roll rollator rolls room rooms
    rotator routine rug safe safely salad salmon sample samples sandwich sat saturday scab scabs
    scale scalp scar scarf scars schedule schedules school schooling score scores screening
    screenings seat seating second section self-care self-check semi-solid senna sensation
    sensations september seroma service services serving servings session sessions set sets
    seven severity sex shake shakes shampoo shape shaving sheets sherbet shield shields shin
    shirt shirts shoe shoes shopping shorts shot shots shoulder shoulders shower showerhead
    showering showers showing shown side side-effects sign signed signs simple single sink sinus
    sinuses sit-to-stand site size skills skin skull sleep sleepiness sleeping sleepy sleeve
    slide slides sling slippers slowly smile smoothie smoothies smoothly snack snackable
    snacking snacks soak-time soap soapy social sock socks sofa soft softener softeners solid
    solids some sore soreness sores sounds soup soups source sources soy specialist specialty
    speech spinach spinal spine spirometer spleen splint splints sponge spoon sports-drinks
    spray sprays squash squeeze squeezing stable stage stages stair stairs stairway standard
    staples start start-up starter starting statement stationary steady stent stents step steps
    steri-strips sternum steroid steroids stiffness stitch stitches stitchline stockings stomach
    stool stools store strength strengthen strengthening stretch stretches stretching strips
    success such suggest suggested suggestion suggestions suitable summary sun sunday sunglasses
    supper supplement supplements supplies supply support supporting supports suppositories
    suppository surgeon surgeons surgery surgical surgical-site survey suture sutures swab swabs
    swallow swallowing sweating sweatpants swelling swing swish symptom symptoms syringe syrup
    tablespoon tablespoons tablet tablets take take-home taken takes taking tape target targets
    tea teach team teaspoon teaspoons teeth telephone television temperature tender tendon
    tendons test tests thank thanks that the their therapist therapists therapy thermometer
    these they thigh things third this three throat through throughout thu thumb thumbs thursday
    thyroid tie tilt time time-line timeframe timeline timer times timing tip tips tired
    tiredness tissue tissue-healing tissues to toast today toe toenail toes tofu together toilet
    tomorrow tongue tonight tonsil tonsillectomy tonsils tooth toothbrush top tortillas total
    toward towel towels tracker tracking tramadol transport transportation trash travel trays
    treat treating treatment treatments trip tub-chair tube tubing tue tuesday tummy tummy-time
    tuna turkey tv two tylenol type types typical typically ultrasound under undergarments
    understand understanding underwear uniform unit units unpack up update upper ureter urethra
    urinal urinate urinating urine us use used useful using usual usually uterus vac vaccine
    vaccines valve valves vegetable vegetables vein veins vertebrae very vicodin video videos
    vision visit visiting visitors visits vitamin vitamins voice voiding volume vomit vomiting
    wake waking walk walker walking walks wallet want warfarin warm warmth wash washcloth
    washcloths washing water water-intake watery ways we wear wearing website wed wedge
    wedge-pillow wednesday week weekday weekend weekends weekly weekly-visit weeks weigh weight
    welcome well wellbeing wellness what wheelchair when where which while who whole whom why
    wig wiggle will window wipes wisdom with word words workday worker workplace worksheet worth
    wound wound-vac wounds wrap wraps wrist wrists xarelto year years yellow yogurt you your
    yourself youth ziplock zofran zone zone-chart zones
    """.split()
)
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*(?:'t)?")
_ENDING = re.compile(r"'(?!t\b)\w+")  # "surgeon's", "you'll"
_NAME_OF_A_SURGERY = r"\w+(?:ectomy|plasty|scopy|otomy|ostomy)\b"
AN_OPERATION = (
    rf"(?:{_NAME_OF_A_SURGERY}|surgery|operation|procedure|repair|removal|replacement|fusion"
    r"|extraction|c-section|birth|delivery)\b"
)
_GOOD_WORDS = (
    r"(?:good|best|better|great|excellent|healthy|healthiest|helpful|handy|useful|smart|ideal"
    r"|favorite|nutritious|suitable)"
)
_GOOD_THINGS = (
    r"(?:things?|foods?|drinks?|liquids?|fluids?|meals?|snacks?|choices?|options?|ideas?|habits?"
    r"|tips|ways?|sources?|exercises?|stretches|activities|supplies|tools|items|clothes|places?"
    r"|positions?)"
)
SOMETHING_GOOD = rf"{_GOOD_WORDS}(?=\s+(?:[\w-]+\s+){{0,2}}{_GOOD_THINGS}\b)"
_HARMLESS_PHRASES = re.compile(
    rf"\b(?:{_GOOD_WORDS}\s+(?:sleeping\s+|resting\s+)?positions?|{SOMETHING_GOOD}|to\s+(?:try|own)"
    r"|try(?=\s+(?:(?:some|any)\s+of\s+)?(?:these|the\s+following)\b)"
    r"|clear\s+(?:liquids?|fluids?|drinks?|soups?|broths?)"
    r"|high\s+(?:in\s+)?(?:fiber|protein|calcium|iron|vitamins?)|salt\s+water|epsom\s+salts?"
    r"|small\s+(?:meals|snacks|bites|sips|steps)|strong\s+bones|deep\s+breath(?:s|ing)"
    r"|won't\s+upset\s+your\s+stomach|how\s+long|over\s+the\s+counter|upset\s+stomach"
    r"|fall\s+prevention|changes\s+to\s+expect"
    r"|(?:bandage|dressing|diaper)\s+changes|blood\s+thinner\s+(?:injections?|shots?)"
    rf"|(?:before|after)(?=\s+(?:[\w'-]+\s+){{0,3}}{AN_OPERATION})|{_NAME_OF_A_SURGERY}"
    r"|before\s+(?:each|every|you\s+(?:leave|go\s+home|come))|after\s+(?:each|every|meals)"
    r"|(?:first|next)\s+(?:(?:few|\d+|two|three|therapy)\s+)?(?:days?|nights?|weeks?|hours?|meals?"
    r"|visits?|appointments?|sessions?|dose|steps?)"
    r"|(?:you(?:'ll)?|will|to)\s+need(?!\s+(?:help|to\s+wait|your|the|an?)\b)|need\s+to\s+know"
    r"|records\s+to\s+keep|team\s+members?"
    r"|put(?:ting)?\s+(?:in|on)\s+(?:your|the)|(?:in\s+and\s+)?out\s+of\s+(?:bed|a\s+chair)"
    r"|stay(?:ing)?\s+(?:comfortable|active|hydrated|safe|healthy|regular|strong)"
    r"|keep(?:ing)?\s+(?:your|the)\s+(?:\w+\s+){1,2}(?:clean|dry|safe|comfortable|moving|strong)"
    r"|(?:how|ways)\s+to\s+protect|healing\s+(?:well|normally)|(?:while|as|help)\s+you\s+heal"
    r"|(?:wound|for|your)\s+healing|healing\s+(?:eye|skin|wound|incision)"
    r"|(?:back\s+to|return(?:ing)?\s+to|off)\s+work|check(?!\s+(?:in\s+)?with\b)|(?<!on\s)ice)\b"
)
_PRODUCTS = (
    r"(?:foods?|drinks?|snacks?|soups?|products?|items|medicines?|medications?|drugs?|pills?"
    r"|pain\s+relievers?|brands?)"
)
_THINS_THE_BLOOD = r"(?:aspirin|ibuprofen|naproxen)"
# "Medicines with aspirin", "Aspirin products" and "Foods that change your blood"
HINTS_AT_A_LIMIT = re.compile(
    rf"\b(?:{_PRODUCTS}\s+with\s+(?!(?:food|meals|milk|water|your|the|more|plenty|fiber|protein"
    rf"|calcium|iron|vitamins?)\b)|{_PRODUCTS}\s+(?:like|such\s+as)\s+{_THINS_THE_BLOOD}"
    rf"|{_THINS_THE_BLOOD}\s+{_PRODUCTS}|take\s+(?:\w+\s+)?care\s+(?:with|when|around)"
    rf"|{_PRODUCTS}\s+(?:that|which)\s+(?!(?:(?:can|may|will)\s+)?help|won't\s+upset"
    r"|you\b|we\b|your\b|are\b))\b"
)


def has_only_harmless_words(heading: str) -> bool:
    plain = straight_quotes(heading).lower()
    return HINTS_AT_A_LIMIT.search(plain) is None and _has_only_known_words(plain)


def without_harmless_phrases(heading: str) -> str:
    """ "Common mistakes" from "Common mistakes after surgery"."""
    return _HARMLESS_PHRASES.sub("", straight_quotes(heading).lower())


def _has_only_known_words(heading: str) -> bool:
    plain = without_harmless_phrases(heading)
    return _HARMLESS_WORDS.issuperset(_WORD.findall(_ENDING.sub("", plain)))
