"""Words for activities, foods, medicines and the things they are done with.

A word belongs here only if it can't limit, soften or turn around the words beside it. "Less", "with
help", "stop" and "salt-free" can, and so can the name of a symptom: "gums" are here, "sore" isn't.
"""

from __future__ import annotations

import re
from typing import Iterable

_VERBS = """
bake, bowl, chew, chop, clean, climb, cook, cross, dance, dig, dust, eat, feed, fold, hang, hike,
iron, juggle, kneel, knit, mop, open, paint, pull, push, rake, read, row, sew, shop, shovel, sing,
sit, skate, ski, sleep, stack, stand, surf, sweep, text, type, vacuum, weave, whistle, wrestle,
write
"""
_NAMES = """
archery, balloon, basketball, bowling ball, chess, concert, contact lenses, crossword puzzle, drum,
elevator, escalator, football, guitar, hair dye, high heels, hockey, horse, hula hoop, jeans,
jewelry, karaoke, ladder, makeup, nail polish, paintball, perfume, piano, pickleball, piercing,
pilates, puzzle, roller coaster, soccer, swing, tanning bed, tattoo, tennis, trampoline, trombone,
trumpet, video game, violin, volleyball, yoga,
bean, beer, blue cheese, bread, candy, canned food, cheese, chocolate, curry, egg, fish, fruit,
garlic, grapefruit, green tea, gum, honey, ice cream, juice, kombucha, licorice, meat, milk, mint,
oyster, pasta, pickle, pizza, popsicle, pudding, rice, salad, salsa, seed, soft food, soup, spices,
sugar, sushi, tea, toast, tomatoes, vegetable, wine, yogurt,
acetaminophen, advil, aleve, antacid, antihistamine, decongestant, diphenhydramine, echinacea,
fish oil, ginkgo, ginseng, laxative, magnesium, melatonin, motrin, pseudoephedrine,
supplement, turmeric, tylenol, vitamin, zinc,
dishes, housework, laundry, litter box, snow, trash
"""
_THINGS = """
animal, ankle, bed, box, boxes, cart, cat, chair, clothes, couch, curtain, dog, door, grass, jar,
leaves, shelf, shelves, shirt, side, stomach, stroller, wall, window, wood
"""
_ADJECTIVES = "raw, soft, tight"
_LETTERED = r"vitamins?\s+[a-k]\d{0,2}"


def _listed(words: str) -> list[str]:
    return [word.strip() for word in words.replace("\n", " ").split(",")]


def _any_of(patterns: Iterable[str]) -> str:
    return rf"(?:{'|'.join(patterns)})"


def _in_the_singular_or_plural(name: str) -> str:
    return r"\s+".join(map(re.escape, name.split())) + "s?"


def _with_its_ing_form(verb: str) -> str:
    """ "Dance" and "dancing", "mop" and "mopping"."""
    return rf"(?:{verb}|{verb.removesuffix('e')}{verb[-1]}?ing)"


ITEM_NAMES = _any_of(
    [
        _LETTERED,
        *map(_with_its_ing_form, _listed(_VERBS)),
        *map(_in_the_singular_or_plural, _listed(_NAMES)),
    ]
)
WORDS_BESIDE_THEM = _any_of(
    [*map(_in_the_singular_or_plural, _listed(_THINGS)), *_listed(_ADJECTIVES)]
)
