"""Tell whether a line is about its passage, by the words they share.

The pages are partly British, and a line is in plain US English. So "tummy" and "belly" count as
one word here, and so do "being sick" and "throwing up".
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.wording import content_words, straight_quotes

# The first word of a row stands for the others.
_SAME = """
    belly: tummy, abdomen, stomach area, stomach
    painmed: painkillers, painkiller, pain medicine, pain medicines, pain medication, pain pills
    vomit: throw up, throwing up, threw up, being sick, be sick, vomiting, vomit
    nausea: feel sick, feeling sick, sick to your stomach, nauseous, nausea, queasy
    bandage: dressing, dressings, bandage, bandages
    urinate: urinate, urinating, pee, peeing, urine
    poop: poo, stool, stools, bowel movement, bowel movements, poop, pooping
    diarrhea: diarrhoea, diarrhea, runny stools, loose stools
    smoke: smoke, smoking, vape, tobacco, cigarettes
    call: call, contact, phone, tell, let us know, get help, seek, see
    walker: walking frame, frame, walker
    cane: walking stick, walking sticks, cane, canes
    therapist: physiotherapist, physiotherapists, physical therapist, physical therapists, therapist
    therapy: physiotherapy, physical therapy, therapy
    color: discoloured, discolored, colour, color, dark, darker
    tired: tired, tiredness, worn out, fatigue
    bruise: bruise, bruises, bruising, bruised
    fever: high temperature, temperature, fever
    chills: shivery, shivering, chills, cold
    fluid: liquids, liquid, fluids, fluid, drink, drinks, water
    food: food, foods, eat, eating, diet, meal, meals
    swell: swelling, swollen, swell
    raise: elevate, elevated, raise, raised, prop, up on
    walk: walk, walking, move around, moving around, get around
    groin: scrotum, testicles, testicle, groin
    laparoscopic: keyhole, laparoscopic
"""
_WORD_FOR = {
    other.strip(): f" {first.strip()} "
    for row in _SAME.strip().splitlines()
    for first, others in [row.split(":")]
    for other in others.split(",")
}
_ANY = re.compile(
    r"\b(?:" + "|".join(sorted(map(re.escape, _WORD_FOR), key=len, reverse=True)) + r")\b"
)
# How many of a line's words have to be in its passage.
_ENOUGH = 0.4


def shared_words(line: str, passage: str) -> bool:
    """Whether enough of a line's words are in its passage."""
    return share_of_words(line, passage) >= _ENOUGH


def share_of_words(line: str, passage: str) -> float:
    own = words_of(line)
    return len(own & words_of(passage)) / len(own) if own else 1.0


@lru_cache(maxsize=4096)
def words_of(text: str) -> frozenset[str]:
    plain = straight_quotes(text).lower()
    return content_words(_ANY.sub(lambda match: _WORD_FOR[match[0]], plain))
