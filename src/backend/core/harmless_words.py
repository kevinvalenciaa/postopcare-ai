"""The words that can stand in a heading without making it ban what is below it.

A heading with any other word may do so, as "Common mistakes" does. So a word belongs here only if
no heading made of these words alone tells a patient what not to do.
"""

from __future__ import annotations

import re

from core.wording import straight_quotes

_HARMLESS_WORDS = frozenset(
    """
    a abdomen abdominal ability able about acetaminophen acl action actions activities activity
    adding additional adhesive adult advice after again age ahead aid aids air alarm ale all
    allergies almonds always am ambulance amount amounts amoxicillin an and anesthesia
    anesthesiologist ankle ankles annual antacid antacids antibiotic antibiotics anticipate
    antihistamine antinausea any anytime apixaban appendectomy appetite apple applesauce apply
    applying appointment appointments april arch are areola arm armchair armpit arms around
    arrange arranging arrival arrive arrives artery as aspirin assistance asthma at atorvastatin
    august authorization avocado awake baby back back-up bag bagel bags bake balance ball
    bananas bandage bandages bar barrier bars basic basics basin bath bathing bathrobe bathroom
    baths be beans bed bedpan bedroom bedside bedtime beef before beginning being belly
    belongings belt bench bend bending bends benefits berries beside better beverage beverages
    bill billing bills binder biopsy birth bladder bland blanket blankets bleeding blender blood
    bloodwork body bone bone-density bones book books boosts boot boots bottle bottles bouillon
    bowel bowels bowl bra brace braces brain bread breakfast breast breastbone breastfeeding
    breasts breath breathing breaths bridges bring bringing broccoli brochure broth bruise
    bruises bruising brush brushing bucket building builds bunion burping butter buy by bypass
    c-section cable calcium calf call calling calls calm calorie calories calves can cane canes
    caps capsule capsules car car-seat card cardiac cardiologist cards care caregiver cares
    caring carrots cartilage cast cat cataract catheter celebrex celecoxib cells center
    cephalexin cereal cervical cesarean chair chair-rise change changes changing chaplain
    chapter charger chart check check-up check-ups checklist checkup cheek cheese chest chicken
    child children chin choice choices choose choosing chopped circle circles circulation
    clamshells clean cleaning clear-liquid clinic clips clopidogrel closure cloth clothes
    clothing clots colace cold cold-pack collagen collar collarbone colon colonoscopy color
    comes comfort comfortable comfortably comforting coming commode common company compression
    concentrator confirm confirming congratulations constipation contact contacts containers
    continue control cooking cool cooler copay copy cord cords corn corner correctly corset
    costs cottage cotton cotton-swabs couch cough coughing coumadin count countertop cover
    coverage covered covers cpap crackers crafts cream creams crib crown crust crutch
    crutch-walking crutches ct cuff culture cup cups curtain cushion cushions custard
    cyclobenzaprine cylinder dab daily date dates day days daytime dear december deep deeply
    degrees deliver delivery dental denture dentures deodorant department departure desk details
    device devices diabetes diaper diapers diary diazepam diet dietitian different digestion
    dilaudid dinner directions disability discharge discs dish dishes disk distance do doctor
    docusate does dog doing donor door doorway dose doses down drain drainage drains dressing
    dressings drink drinking drinks drive driver driveway driving drop drop-off drops drug drugs
    drugstore dry drying duration during each ear ear-drops eardrum earliest early ears easy eat
    eating echo effect effects egg eggs ekg elbow elbows electrolyte electrolytes elevate
    elevating elevation eliquis emergency employer emptied emptying encourage end enema energy
    enjoy enoxaparin entry equipment er errands essentials evening evenings evenly every
    everyday everything exam examples exams exercise exercises exercising exhale expect expected
    extraction eye eyebrow eyedrop eyedrops eyelid eyes f fabric face face-washing fact facts
    fall family famotidine fast fasting father february feeding feeds feel feeling feels feet
    fever fever-free few fiber fiber-rich fiber-supplement fifth fill final find finding finger
    fingers finish first fish fitness five flap floaters floor floss fluid fluids flyer fmla
    focus follow follow-up following followup food foods foot for forearm forearms forehead form
    forms formula fourth fracture free freezer frequency fresh fri friday friend friendly
    friends from fruit fruits full full-liquid fusion gabapentin gallbladder gallon games
    garden-hose garment garments gas gauze gauze-pads gel gelatin gels general gentle gently get
    getting ginger girdle girl glasses glossary glove gloves glucometer glue glute glycol go
    goal goals goggles going good gown grab graft grafts grain grains gram grams grapes great
    greeting grocery groin group guidance guide guidelines gum gums gut habits hair hairline
    hallway hamstring hand handbook handheld handout hands handy happen happens happily have
    having head heal healed healing health healthcare healthy hearing heart heel heel-toe heels
    height hello help helped helper helpers helpful helping helps heparin here hernia hernias
    high high-fiber high-protein hint hints hip hips hoarse hoarseness hobbies holds home honey
    hope hose hospital hotel hotline hour hourly hours house household houses how hr hummus
    hydrated hydration hydrocodone hygiene hysterectomy i ibuprofen ice ideal ideas
    identification identify if immobilizer immunizations implant implants important improve
    improving in in-home incentive inch inches incision incisions include included includes
    indigestion indoors infant infection information inhale inhaler inhalers injection
    injections insert inside insole instructions instruments insulin insurance interpreter
    intestine intestines into intro introduction is it itch itching items jam january jaw jello
    job joint joints journal juice juices july june kale keep keflex kegel key kidney kids kit
    kitchen knee knees know knuckles lab label labels labs labwork lamp lamps lancets language
    laparoscopic laptop large latch laundry laxative laxatives layers lb lbs leaflet lean
    leaning learn learning leaving left leg leggings legs length lens lentils level levels
    levothyroxine lid lidocaine life lifestyle lift lift-chair lifting ligament ligaments light
    line linens lips liquid liquids lisinopril list listen liter liters little liver living
    location locations lodging log logs long look looking lotion lots lovenox lozenge lozenges
    lumbar lunch lung lungs m machine magazines magnesia mailbox main make mammogram manage
    management managing many march marching mashed mask massage mat may mcg meal meals mealtime
    meaning meanwhile measure measuring meat medical medicare medicated medication medications
    medicine medicines meds meet meeting melon meloxicam memory meniscus mental menu mesh
    message metamucil metformin methocarbamol mg middle might mild milestones milk milliliters
    mind minute minutes miralax mix ml mobile mobility moist moist-heat moisturizer mom mon
    monday money monitor monitoring month monthly months mood more morning mornings morphine
    most mother motion mouth move movement movies moving mri much muscle muscles music must-do
    my nail nails name names nap napkins naproxen naps narcotic narcotics nasal natural nausea
    nearby nebulizer neck need needed needs nerve nerves new newborn newborns next night
    nightlight nights nightstand nipple no-cost noise noodle noodles noon norco normal nose note
    notes notice noticing november now number number-scale numbers nurse nurses nursing
    nutrients nutrition nutritional nutritionist nuts oatmeal occupational october of office
    often oil oils ointment ointments ok okay older omeprazole on once ondansetron one operation
    opioid opioids oral orange oranges order orders organizer organs orthopedic other ounce
    ounces our out outdoors outing outpatient ovaries ovary over overnight overview oximeter
    oxycodone oxygen oz p pacemaker pack packing packs pad pads page paid pain pair pajamas
    palate palm palms pancreas pantry paperwork parent parents parking part partner partners
    parts password pasta patch patches path patient patients payment peaches peanut pears peas
    peeing pendulum pendulums per percent percocet persistent personal pet pets pharmacist
    pharmacy phase phases phone phone-charger phones phoning physical pick-up picture pieces
    pill pillbox pillow pillowcase pillows pills place places plain plan planned planning plate
    plavix please plenty plums pm pneumonia pocket points polyethylene popsicle popsicles porch
    pork portal portion portions position positions positive possible post-op post-surgery
    postop postoperative posture potassium potato potatoes pour practice pre-op preauthorization
    prednisone pregnancy prenatal preparation preparations prepare preparing prepped prescribed
    prescribing prescription prescriptions pretzels prevention print problem problems procedure
    procedures products program progress promote prop properly prostate protect protecting
    protection protects protein protein-rich protocol proudly provider providers prunes pudding
    pulse pump pumping pumps pureed purpose purse put puts putting puzzle puzzles qtips quad
    quads quart question questions quick quiet rail railings raiser ramp ramps range ranges rash
    rate rating ratings reach reacher read reading ready real reasons receive receiving recipe
    recipes recliner recommend recommendations recommended record recording records recover
    recovering recovery referral referrals refill refill-line refills refrigerator regular
    regularly rehab rehabilitation relax reliable relief relieve relieving remember reminded
    reminder reminders removal remove removing repair repairs repeat repeating repetitions
    replace replacement replacing report reports reps reputable request resources respiratory
    rest restart restarting restful resting results resume resuming retainer return returning
    review reviewing rib ribs rice ride rides right ringing rinse rinses rinsing robe roll
    rollator rolls room rooms rotator routine rug safe safely safety salad salmon salt sample
    samples sandwich sat saturday scab scabs scale scalp scar scarf scars schedule schedules
    school schooling score scores screening screenings seasoning seat seating second section
    self-care self-check semi-solid senna sensation sensations september seroma serving servings
    sessions set sets seven severity sex shake shakes shampoo shape shaving sheets sherbet
    shield shields shin shirt shirts shoe shoes shopping shorts shot shots shoulder shoulders
    shower showerhead showering showers showing shown side side-effects sign signed signs simple
    single sink sinus sinuses sit-to-stand site size skills skin skull sleep sleepiness sleeping
    sleepy sleeve slide slides sling slippers slowly small smile smoking smoothie smoothies
    smoothly snack snackable snacking snacks soak-time soap soapy social sock socks sofa soft
    softener softeners solid solids some someone soon soon-to-be sore soreness sores sounds soup
    soups source sources soy special specialist speech spices spinach spinal spine spirometer
    spleen splint splints sponge spoon sports-drinks spouse spray sprays squash squeeze
    squeezing stable stage stages stair stairs stairway standard staples start start-up starter
    starting statement stationary stay steady stent stents step steps steri-strips sternum
    steroid steroids stiffness still stitch stitches stitchline stockings stomach stool stools
    store strength strengthen strengthening stretch stretches stretching strips strong success
    such sudden suggested suggestions suitable summary sun sunday sunglasses supper supplement
    supplements supplies supply support supporting supports suppositories suppository surgeon
    surgeons surgery surgical surgical-site survey suture sutures swab swabs swallow swallowing
    sweating sweatpants swelling swing swish symptom symptoms syringe syrup tablespoon
    tablespoons tablet tablets take take-home taken takes taking talk talking tape task tasks
    tea teach team teaspoon teaspoons teeth telephone television temperature temporary tender
    tendon tendons test tests thank thanks that the their then therapist therapists therapy
    thermometer these they thigh things third this three throat through throughout thu thumb
    thumbs thursday thyroid tie tilt time time-line timeframe timeline timer times timing tips
    tired tiredness tissue tissue-healing tissues to toast today toe toenail toes tofu together
    toilet tomorrow tongue tonight tonsil tonsillectomy tonsils tooth toothbrush top topic
    topics tortillas total toward towel towels tracker tracking tramadol transport
    transportation trash travel trays treat treating treatment treatments trip trouble try
    tub-chair tube tubing tue tuesday tummy tummy-time tuna turkey tv two tylenol type types
    typical typically ultrasound under undergarments understand understanding underwear uniform
    unit units unpack up upcoming update upper upset ureter urethra urinal urinate urinating
    urine us use used useful using usual usually uterus vac vaccine vaccines valve valves
    vegetable vegetables vein veins vertebrae very vicodin video videos vision visit visiting
    visitors visits vitamin vitamins voice voiding volume vomit vomiting wake waking walk walker
    walking walks wallet want warfarin warm warmth wash washcloth washcloths washing watching
    water water-intake watery ways we wear wearing website wed wedge wedge-pillow wednesday week
    weekday weekend weekends weekly weekly-visit weeks weigh weight welcome well wellbeing
    wellness what wheelchair when where which while who whole whom why wig wiggle will window
    wipes wisdom with word words work workday worker working workplace worksheet worth wound
    wound-vac wounds wrap wraps wrist wrists xarelto year years yellow yet-to yogurt you your
    yourself youth ziplock zofran zone zone-chart zones
    """.split()
)
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*(?:'t)?")
_ENDING = re.compile(r"'(?!t\b)\w+")  # "surgeon's", "you'll"
_NAME_OF_A_SURGERY = re.compile(r"\w+(?:ectomy|plasty|scopy|otomy|ostomy)\b")


def has_only_harmless_words(heading: str) -> bool:
    plain = _NAME_OF_A_SURGERY.sub("", straight_quotes(heading).lower())
    return _HARMLESS_WORDS.issuperset(_WORD.findall(_ENDING.sub("", plain)))
