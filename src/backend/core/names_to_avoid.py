"""Tell the name of a thing from words that may ask for something: "tortilla chips", "pack a bag".

Only for what stands behind "avoid" or "do not". A word that nobody listed counts only if its form
shows that it is a name, as "burpees" and "acupuncture" do. "Nap" and "journal" are verbs too.
"""

from __future__ import annotations

import re

from core.dont_words import THING
from core.next_rows import ENDS_OR_GOES_ON

_FOODS = """
    bacon bagel bean beef berry bran bread brie broccoli burger butter cabbage cake candy
    cauliflower caviar cereal cheese chicken chili chip chocolate cob coleslaw cookie corn
    cracker curry dessert dressing egg fish fruit garlic gluten grain granola gravy green
    guacamole ham honey hotdog hummus jam jelly jerky ketchup kimchi lentil lettuce licorice
    meat mint mustard nut oatmeal olive onion pasta peanut pepper pickle pie pizza popcorn pork
    potato pretzel raisin rice salad salsa salt sauce sauerkraut sausage seed shellfish shrimp
    soup spice sprout steak stuffing sugar sushi syrup taco toast toffee tofu tomato tortilla
    turkey vegetable vinegar wheat yogurt
"""
_DRINKS = """
    ale beer beverage brandy brew champagne cider cocktail cocoa coffee cola decaf espresso
    gatorade gin juice kombucha lemonade liquor matcha milk milkshake punch rum seltzer
    smoothie soda tea vodka water whiskey wine
"""
_MEDICINES = """
    advil aleve alka-seltzer antacid antihistamine aspirin benadryl calcium capsule cream drop
    drug echinacea excedrin extract gel ginger ginkgo ginseng herb ibuprofen iron laxative
    lotion medication medicine melatonin motrin naproxen narcotic nsaid nyquil oil ointment
    opioid patch pepto-bismol peroxide pill powder relaxer remedy sedative steroid sudafed
    supplement testosterone thinner turmeric tylenol vitamin warfarin wort zinc
"""
_ACTIVITIES = """
    acupuncture aerobics argument barre baseball basketball boxing class cycling dance diving
    fishing football game golf gym hockey hunting jack judo karate massage pickleball rope
    skating skiing soccer softball sport squat surfing tennis training trip volleyball workout
    yoga
"""
_PLACES_AND_THINGS = """
    airport altitude area attic bar barn basement bath beach bed bike boat building casino
    center church club concert dust elevator escalator farm festival hairspray hall hill lake
    machine mall market ocean park party perfume place plane pollen pool restaurant restroom
    room salon sauna school sea site slope spa stadium street theater traffic trail tub
"""
_PEOPLE = """
    baby boxer cat child children coworker crowd dog friend grandchild grandchildren group
    guest infant kid neighbor people person pet relative roommate smoker staff stranger student
    teammate toddler visitor
"""
# "Leg presses" and "nasal spray", but "ride in the back seat"
_NAMES_BEHIND_A_WORD = """
    cut drink lift mix pop press ride rub shake smoke spray store track train
"""


def _any_of(*lists: str) -> str:
    return "|".join(word for words in lists for word in words.split())


_LISTED = _any_of(_FOODS, _DRINKS, _MEDICINES, _ACTIVITIES, _PLACES_AND_THINGS, _PEOPLE)
_LOOKS_LIKE_A_NAME = (
    r"(?!(?:always|afterwards|sometimes|upstairs|downstairs|indoors|outdoors)\b)"
    r"[\w'-]*(?:[^\Wsu]s|berry|ics|ity|juana|ness|therapy|tion|ture)"
)
_NO_NAME = (
    r"(?:an?|back|down|in|it|off|on|or|out|some|that|the|them|to|up|us|with|your|yourself|\w+ly)"
)
_BEFORE_IT = rf"(?:(?!{_NO_NAME}\b)[\w'.-]+\s+)"
_LIKE_A_VERB = r"(?!chocolate)\w+(?:ate|ften|hten|ify|ize)\s"  # "coordinate rides"
_ENDS = rf"(?:{ENDS_OR_GOES_ON}|(?=\s+who\b))"
_NAMES_A_THING = re.compile(
    rf"(?!{_LIKE_A_VERB})(?:{_BEFORE_IT}{{0,3}}(?:(?:{_LISTED})(?:e?s)?|{THING})"
    rf"|{_BEFORE_IT}{{1,3}}(?:{_any_of(_NAMES_BEHIND_A_WORD)})(?:e?s)?|{_LOOKS_LIKE_A_NAME}){_ENDS}",
    re.IGNORECASE,
)


def names_a_thing(text: str) -> bool:
    """For a text that doesn't start with a verb: "peanut butter", "sick people", "judo"."""
    return _NAMES_A_THING.match(text) is not None
