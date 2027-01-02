"""Tell the name of a thing that patients are often told to avoid: "tortilla chips", "sick people".

Only for what stands behind "avoid" or "do not". All of its words have to be known here, because
"slather lotion" and "ankle pumps" look like names too, and ask for something.
"""

from __future__ import annotations

import re

from core.dont_words import QUALITY, THING
from core.next_rows import ENDS_OR_GOES_ON

_FOODS = """
    bacon bagel bean beef berry bran bread brie broccoli burger butter cabbage cake candy
    cauliflower caviar cereal cheese chicken chili chip chocolate cob coleslaw cookie corn cracker
    curry dessert dressing egg fish fruit garlic gluten grain granola gravy green guacamole ham
    honey hotdog hummus jam jelly jerky ketchup kimchi lentil lettuce licorice meat mint mustard
    nut oatmeal olive onion pasta peanut pepper pickle pie pizza popcorn pork potato pretzel
    raisin rice salad salsa salt sauce sauerkraut sausage seed shellfish shrimp soup spice sprout
    steak stuffing sugar sushi syrup taco toast toffee tofu tomato tortilla turkey vegetable
    vinegar wheat yogurt
"""
_DRINKS = """
    ale beer beverage brandy brew champagne cider cocktail cocoa coffee cola decaf espresso
    gatorade gin juice kombucha lemonade liquor matcha milk milkshake punch rum seltzer smoothie
    soda tea vodka water whiskey wine
"""
_MEDICINES = """
    advil aleve alka-seltzer ambien antacid antihistamine aspirin ativan benadryl calcium capsule
    celebrex coumadin cream drop drug echinacea excedrin extract gel ginger ginkgo ginseng herb
    ibuprofen iron laxative lotion medication medicine melatonin mobic motrin naproxen narcotic
    norco nsaid nyquil oil ointment opioid oxycodone patch pepto-bismol percocet peroxide pill
    plavix powder relaxer remedy sedative steroid sudafed supplement testosterone thinner turmeric
    tylenol valium viagra vicodin vitamin warfarin wort xanax xarelto zinc
"""
_RISKS = """
    bleeding clot fall hit infection injuries injury tackle
"""
_ACTIVITIES = """
    acupuncture aerobics argument barre baseball basketball boxing class cycling dance diving
    fishing football game golf gym hockey hunting jack judo karate massage pickleball rope skating
    skiing soccer softball sport squat surfing tennis training trip volleyball workout yoga
"""
_PLACES_AND_THINGS = """
    airport altitude area attic bar barn basement bath beach bed bike boat building casino center
    church club concert dust elevator escalator farm festival hairspray hall hill lake machine
    mall market ocean park party perfume place plane pollen pool restaurant restroom room salon
    sauna school sea site slope spa stadium street theater traffic trail tub
"""
_PEOPLE = """
    baby boxer cat child children coworker crowd dog friend grandchild grandchildren group guest
    infant kid neighbor people person pet relative roommate smoker staff stranger student teammate
    toddler visitor
"""
# "Energy drinks" and "sick people", unlike "apply lotion"
_BEFORE_A_NAME = """
    air alcoholic any any-size bar big black blue bubble bulky busy canned car carbonated chewing
    citrus contact cow crowded deep-fried dried dusty electric energy fast fatty fizzy frozen
    green hair hard harsh herbal high junk large leafy long long-distance loud
    low(?=\\s+(?:chair|couch|seat|sofa|toilet)) muddy nail nasal new other peanut power processed
    public red refined rough scented smoked smoky steep strong sugary tall tanning tobacco
    uncooked unwashed video water-based whole wild young
"""
# Patients are told to have or to do these as often as not.
_OFTEN_HAD = """
    applesauce bananas? boots? brace broth cane cereal crackers crutches fiber fluids? gauze
    gelatin ice(?!\\s+cream|[\\s-]+skat) jell-?o juice lip liquids? moisturizer oatmeal pillows?
    popsicles? prunes? rice sling slippers? soups? sponge stockings? sunscreen toast vaseline
    walker water yogurt
"""
_OFTEN_DONE = """
    breath(?:s|ing)? exercises? icing naps? rest(?:ing)? showers? showering sleep(?:ing)? steps?
    stretch(?:es|ing)? walk(?:s|ing)?
"""
_MEDICINES_OFTEN_GIVEN = """
    acetaminophen paracetamol softeners? tylenol
"""


def _any_of(*lists: str) -> str:
    return "|".join(word for words in lists for word in words.split())


_LISTED = _any_of(_FOODS, _DRINKS, _MEDICINES, _RISKS, _ACTIVITIES, _PLACES_AND_THINGS, _PEOPLE)
_NAMES_A_THING = re.compile(
    rf"(?:(?:{QUALITY}|(?:{_any_of(_BEFORE_A_NAME)}|{_LISTED})s?)\s+){{0,3}}"
    rf"(?:(?:{_LISTED})(?:e?s)?(?:\s+(?:pm|[a-k]\d{{0,2}}))?|{THING})(?:{ENDS_OR_GOES_ON}|(?=\s+who\b))",
    re.IGNORECASE,
)
_IS_OFTEN_HAD = re.compile(rf"\b(?:{_any_of(_OFTEN_HAD)})\b", re.IGNORECASE)
_IS_OFTEN_DONE = re.compile(rf"\b(?:{_any_of(_OFTEN_HAD, _OFTEN_DONE)})\b", re.IGNORECASE)
_IS_OFTEN_TAKEN = re.compile(rf"\b(?:{_any_of(_MEDICINES_OFTEN_GIVEN)})\b", re.IGNORECASE)
_NAMES_A_MEDICINE = re.compile(
    rf"\b(?:{_any_of(_MEDICINES, _MEDICINES_OFTEN_GIVEN)})s?\b", re.IGNORECASE
)
# Nobody tells a patient to take these after surgery.
_NEVER_GIVEN = re.compile(
    r"\b(?:fish\s+oil|herb(?:s|al)|ginkgo|ginseng|sleeping\s+pills?|(?:st\.?\s+)?john's\s+wort)\b",
    re.IGNORECASE,
)
_IS_TOO_MUCH = re.compile(rf"\b{QUALITY}\s", re.IGNORECASE)


def names_a_thing(text: str) -> bool:
    """For a text that doesn't start with a verb: "peanut butter", "sick people", "judo"."""
    return _NAMES_A_THING.match(text) is not None


def is_often_done(text: str) -> bool:
    """ "Water" and "showers", unlike "hot showers" and "strenuous exercise"."""
    return _IS_OFTEN_DONE.search(text) is not None and _IS_TOO_MUCH.search(text) is None


def is_often_had(text: str) -> bool:
    """ "Water" alone, for a list: "no baths, showers or pools", but "no food, broth or juice"."""
    return _IS_OFTEN_HAD.search(text) is not None and _IS_TOO_MUCH.search(text) is None


def names_a_medicine(text: str) -> bool:
    """One that some patients are told to take: "ibuprofen", unlike "fish oil"."""
    return _NAMES_A_MEDICINE.search(text) is not None and _NEVER_GIVEN.search(text) is None


def is_often_taken(text: str) -> bool:
    """ "Tylenol", which many take instead of the medicine that a line bans."""
    return _IS_OFTEN_TAKEN.search(text) is not None
