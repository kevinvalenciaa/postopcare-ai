"""Tell whether a rule is surely about an activity that can have a last day, such as driving.

"Continue Brilinta for 4 weeks" must never disappear, and no list of medicines is ever complete.
So this lists the activities, and every other word that a rule about one can have. A rule with any
word that isn't here may be about something else.
"""

from __future__ import annotations

import re

from core.one_rule import without_labels
from core.quantities import NUMBER


def _any_of(words: str) -> str:
    return rf"(?:{'|'.join(words.split())})"


# Words that a rule about an activity can have. They say nothing about an activity themselves.
_DESCRIBES = _any_of(
    "an? any the your my all both either every each other own new of left right"
    " heavy light hard strenuous vigorous intense physical contact high low impact"
    " big small long short full deep hot warm cold cool tight loose clean dry wet soft firm"
    " tub sponge swimming steam normal regular usual solid liquid clear bland greasy spicy fried"
    " fatty low-fat crunchy raw legal important major sexual desk office power elastic compression"
    " surgical outer air"
)
_BODY = _any_of(
    "legs? arms? hands? foot feet knees? hips? heads? shoulders? elbows? wrists? fingers? toes?"
    " eyes? nose neck chest waist back stomach belly ankles? heart sides? body skin area hair"
    " voice cuts? incisions? wounds? scars? stitches staples"
)
_THINGS = _any_of(
    "bandages? dressings? gauze slings? braces? splints? casts? boots? binders? immobilizers?"
    " collars? bra crutches walkers? canes? stockings socks heels ice packs? pillows? shield"
    " straws? makeup lenses stove"
)
_LOADS = _any_of(
    "weights? objects? loads? things items gallon jug milk grocery groceries bags? baskets? box"
    " boxes suitcases? backpack purse furniture pots pans child children kids? baby toddler"
)
_FRAMES_A_RULE = _any_of(
    "do don't not no none nothing never nor avoid can't cannot shouldn't mustn't won't limits?"
    " limited you i may can could should must will be is are able ok okay fine safe allowed please"
    " also only just wait go going usually plan"
)
# "Activity restrictions:", "Don'ts:", "When can I drive?"
_INTRODUCES_A_RULE = _any_of(
    "dos don'ts wound cut home care restrictions? instructions when yes"
)
_SAYS_HOW = _any_of(
    "and or for to in into on onto at from by up down over under above below past between around"
    " behind out off with w than more less most least much too heavier lighter higher lower that"
    " weighs? anything something everything raised elevated straight bent flat still covered"
    " crossed upright place outside degrees bed chairs? recliner car truck motorcycle plane wheel"
    " floor lawn water lakes? ocean class plenty glass bottle meals? someone somebody adult friend"
    " relative family member responsible else"
)
_SAYS_HOW_OFTEN = _any_of(
    "minutes? hours? days? nights? daily times? once twice several few stretch periods?"
)
_OTHER_WORD = (
    rf"(?:it(?:'s| is)(?= )|{NUMBER}|{_DESCRIBES}|{_BODY}|{_THINGS}|{_LOADS}|{_FRAMES_A_RULE}"
    rf"|{_INTRODUCES_A_RULE}|{_SAYS_HOW}|{_SAYS_HOW_OFTEN})"
)

_MOVING = (
    r"(?:driv(?:e|es|ing)|behind the wheel|rid(?:e|ing)|bik(?:e|ing)|cycl(?:e|ing)|hik(?:e|ing)"
    r"|danc(?:e|ing)|lift(?:ing)?|carry(?:ing)?|pick(?:ing)? up|push(?:ing)?|pull(?:ing)?"
    r"|walk(?:s|ing)?|climb(?:ing)?|stairs|run(?:ning)?|jog(?:ging)?|jump(?:ing)?|golf(?:ing)?"
    r"|ski(?:ing)?|yoga|gym|sports?|football|soccer|basketball|tennis|exercis(?:e|es|ing)"
    r"|work(?:ing)? out|workouts?|weight ?(?:lifting|training)|activity|activities"
    r"|bend(?:ing)?|twist(?:ing)?|squat(?:ting)?|kneel(?:ing)?|cross(?:ing)?"
    r"|reach(?:ing)?|stretch(?:ing)?|strain(?:ing)?"
    r"|(?:put|putting|bear|bearing) (?:any |full |all |your |much |more )*weight"
    r"|weight[- ]bearing)"
)
_RESTING = (
    r"(?:rest(?:ing)?|take it easy|naps?|sleep(?:ing)?|sit(?:ting)?|stand(?:ing)?|lie|lying"
    r"|elevat(?:e|ing)|rais(?:e|ing)|prop(?:ping)?|ic(?:e|ing)"
    r"|(?:stay|be|remain) (?:with you|alone))"
)
_BATHING = (
    r"(?:shower(?:s|ing)?|bath(?:s|e|ing|tubs?)?|tubs?|pools?|swim(?:ming)?|soak(?:ing)?"
    r"|submerg(?:e|ing)|wash(?:ing)?|saunas?)"
)
_FOOD = (
    r"(?:foods?|diet|drinks|beverages|fluids|liquids|vegetables|dairy|caffeine|coffee"
    r"|alcohol|alcoholic|beer|wine|liquor)"
)
# "Drink the liquid" and "Eat one daily" may be about a medicine.
_EATING = (
    rf"(?:(?:(?:eat|drink)(?:ing)? (?:(?:only|just|plenty|{_DESCRIBES}) )*)?{_FOOD}"
    r"|eat(?:ing)? (?:small |light )*meals|(?:not|don't|no|never|avoid|or) (?:eat|drink)(?:ing)?"
    r"|smok(?:e|ing)|vap(?:e|ing)|tobacco|cigarettes?)"
)
_LIVING = (
    r"(?:work(?:ing)?|jobs?|school|housework|chores|yard ?work|laundry|mow(?:ing)?"
    r"|vacuum(?:ing)?|garden(?:ing)?|cook(?:ing)?|machinery|machines|tools"
    r"|fly(?:ing)?|travel(?:ing)?|trips?|sun|sunlight|sex|intercourse|tampons?|douch(?:e|ing)"
    r"|(?:put )?(?:nothing|anything) in(?:to|side)? (?:your |the )?vagina"
    r"|sign(?:ing)? (?:any |legal |important )*(?:papers|documents|contracts)"
    r"|mak(?:e|ing) (?:any |legal |important |big |major )*decisions"
    r"|(?:blow|rub)(?:bing|ing)? your (?:nose|eyes?))"
)
_WEIGHT_LIMIT = rf"{NUMBER}[- ]?(?:pounds?|lbs?|kgs?|kilos?)"
# "Use" and "keep" don't say what is used or kept: "Use under the bandage" may be about a cream.
_HANDLING = (
    r"(?:(?:wear|use|apply|change|cover|touch|remove|put|put on)"
    rf" (?:(?:{_DESCRIBES}|{_BODY}) )*{_THINGS}"
    r"|(?:keep|leave|get|getting) (?!an eye on\b)"
    rf"(?:(?:{_DESCRIBES} )*(?:{_BODY}|{_THINGS}|{_LOADS})"
    r"|(?:it|them)(?= (?:clean|dry|wet|covered)\b))"
    rf"|{_THINGS} (?:(?:can|may|should|must) )?(?:stays?|remains?)"
    r"|(?:stay|call|remain) (?:home|out|off))"
)
_ACTIVITY = rf"(?:{_HANDLING}|{_WEIGHT_LIMIT}|{_MOVING}|{_RESTING}|{_BATHING}|{_EATING}|{_LIVING})"
_LEADS_TO_AN_ACTIVITY = (
    r"(?:(?:continue|keep|have|take|play|follow|use|operate|operating|stay on|return)(?: to)? "
    rf"(?:{_DESCRIBES} )*(?={_ACTIVITY}\b)"
    r"|have (?:an? )?(?:responsible )?(?=(?:someone|somebody|adult|friend|relative|family)\b))"
)

_NAMES_AN_ACTIVITY = re.compile(rf"(?<![\w']){_ACTIVITY}(?![\w'])", re.IGNORECASE)
_HAS_ONLY_KNOWN_WORDS = re.compile(
    rf"[^\w']*(?>{_LEADS_TO_AN_ACTIVITY}|(?:{_ACTIVITY}|{_OTHER_WORD})(?![\w'])[^\w']*)*+",
    re.IGNORECASE,
)
_EVERY_NEW_ONE = re.compile(
    rf"\b(?:each|every|new) (?:{_DESCRIBES} )*{_THINGS}\b", re.IGNORECASE
)
_HOW_OFTEN = re.compile(
    r"\b(?:(?:each|every) (?:other )?(?:day|night|\d+)|daily|once|twice|times)\b",
    re.IGNORECASE,
)
# "One at every meal" and "Twice daily in the shower" may be about a medicine named elsewhere.
_OPENS_LIKE_A_DOSE = re.compile(
    rf"(?!{_WEIGHT_LIMIT})(?:{NUMBER} |once\b|twice\b|daily\b|every\b|each\b)",
    re.IGNORECASE,
)


def is_about_a_known_activity(rule: str) -> bool:
    """ "Do not drive" and "Keep the bandage dry", unlike "Continue Brilinta"."""
    if _OPENS_LIKE_A_DOSE.match(without_labels(rule)):
        return False
    names_one = _NAMES_AN_ACTIVITY.search(rule) is not None
    return names_one and _HAS_ONLY_KNOWN_WORDS.fullmatch(rule) is not None


def starts_again_with_a_new_one(rule: str) -> bool:
    """ "Leave each bandage on", unlike "Put on a new bandage every day"."""
    return _EVERY_NEW_ONE.search(rule) is not None and _HOW_OFTEN.search(rule) is None
