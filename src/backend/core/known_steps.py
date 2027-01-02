"""The only forms of a step, or of something allowed, that count beside a "don't".

"Do not drive. Take your pills." belongs under Do. "Do not drink, rinse, spit" looks the same to a
list of verbs, but bans all three. So behind a "don't" only what no sheet ever bans is a step, and a
sentence of its own has to open like an order. The clinician is asked about anything else.
"""

from __future__ import annotations

import re

from core.headings import ACTIVITY_VERBS, TIME_WORDS
from core.introductions import STEP
from core.names_to_avoid import is_often_done
from core.often_banned import is_often_banned
from core.quantities import NUMBER


def _any_of(words: str) -> str:
    return "|".join(words.split())


_POLITE = r"(?:(?:please|only|then|so|also|and|just|always|instead|otherwise)\b,?\s+)*"

# "Showers are fine after 2 days", "walking OK" and "Tylenol or Advil is fine"
_NO_NAME = (
    r"(?:until|unless|if|when|while|that|because|since|before|after|it|this|they|not|no|never"
    r"|nothing|is|are|isn't|aren't)\b"
)
_A_NAME = rf"(?:(?!{_NO_NAME})[\w'/-]+\s+){{1,6}}?"
_WITH_A_LIMIT = (
    r"(?=\W*$|\s+(?:after|in|with|for|once|if|as|from|now|today|tomorrow|to|on|at|by)\b)"
)
_OK = r"(?:ok|okay|fine|allowed|permitted|encouraged|recommended|safe|alright|all\s+right)"
_GOOD = r"(?:good|great|better|best|welcome)\b(?!\s+avoided)"
_ALSO = r"(?:(?:also|always|usually)\s+)?"
_ALLOWS = (
    rf"{_A_NAME}(?:(?:is|are)\s+)?{_ALSO}{_OK}{_WITH_A_LIMIT}|{_A_NAME}(?:is|are)\s+{_ALSO}{_GOOD}"
    r"|(?:(?:it\s+is|it's)\s+)?(?:ok|okay|fine|safe|best|better|good)\s+to\s+(?!(?:not|avoid|stop)\b)\w"
)
_DOES = (
    rf"(?:{ACTIVITY_VERBS}|rest|walk|start|begin|resume|call|keep|try|ask|wear|change|let|ice"
    r"|elevate|raise|cover|rinse|clean|come|see|arrange|organi[sz]e|plan|sponge|switch|increase"
    r"|continue|ride|do|add|turn|move|cook|feed|hold|type|read|watch)\b(?!\s+(?:better|worse|well)\b)"
)
_YOU_MAY = (
    r"(?:you|your\s+(?:baby|child|daughter|partner|son)|the\s+patient|(?:most|some)\s+people)(?:'ll|\s+will)?"
    r"\s+(?:can|may|should|must|need\s+to|ha(?:ve|s)\s+to|are\s+(?:free|welcome|allowed)\s+to)"
    rf"\s+(?:(?:still|also|only|then|now|\w+ly)\s+)*{_DOES}"
)

_HELP = (
    r"(?:us|911|999|an\s+ambulance|(?:your|the|our)\s+(?:surgeon|doctor|nurse|clinic|office|team"
    r"|pharmacist))\b"
)
_MEDICINE = (
    r"(?:(?:pain|blood\s+pressure)\s+)?(?:pills?|medicines?|medications?|tablets?|antibiotics?)"
)
_WOUND = (
    r"(?:cuts?|incisions?|wounds?|bandages?|dressings?|splint|cast|stitches|skin|area|arms?|legs?"
    r"|foot|feet|hand|head|knee|sling|brace)"
)
_NEVER_BANNED = (
    rf"(?:call|phone|text|email)\s+{_HELP}|call(?=\W*$)"
    rf"|(?:tell|contact|ask)\s+{_HELP}(?!\s+first)|use\s+911"
    r"|go\s+to\s+the\s+(?:er|emergency)\b|get\s+(?:emergency\s+|medical\s+)?(?:help|care)\b"
    r"|(?:ask|have|let)\s+(?:someone|somebody|an?\s+(?:neighbor|friend))\s+\w"
    rf"|drink\s+(?:plenty|lots|enough|more(?!\s+than)|{NUMBER}\s+(?:glasses|cups))\b"
    rf"|(?:take|continue)\s+(?:your|the)\s+{_MEDICINE}"
    r"(?=\W*$|\s+(?:with\s+(?:food|water|meals)|as)\b)"
    rf"|(?:keep|leave)\s+(?:it|them|(?:your|the)\s+(?:\w+\s+)?{_WOUND})"
    r"\s+(?:clean|dry|covered|elevated|raised|up|on|in\s+place)\b"
    r"|pat\s+(?:it|them|dry|the|your)\b|rest(?:\s+(?:often|more|at\s+home|a\s+lot))?(?=\W*$)"
    r"|wash\s+your\s+hands\b|elevate\s+\w|climb\s+stairs\s+(?:slowly|one)\b"
)
_KNOWN_STEP = rf"{_POLITE}(?:{_ALLOWS}|{_YOU_MAY}|{_NEVER_BANNED})"
_IS_A_KNOWN_STEP = re.compile(_KNOWN_STEP, re.IGNORECASE)

# What can open a sentence of its own.
_WHEN = (
    r"(?:(?:to|after|for|in|on|before|until|during|once|when|if|while|from|by|at|each|every|starting)\b"
    rf"[^,]*,\s*|(?:for|after|until|before|during)\s+{TIME_WORDS}|after\s+that\s+)?"
)
_MORE_VERBS = _any_of(
    """
    add adjust alternate avoid begin blend blot breathe bring buy care check choose clean close
    come consider contact continue cook cough cover cut dab do dry empty expect feed fill find
    finish flex follow gargle give ice increase keep lean leave limit listen log look make massage
    measure mix moisturize monitor move offer open order pack place plan prepare press prop
    protect pump raise read record reduce relax remember report rinse roll rotate schedule serve
    set sip slowly soak sponge spray spread squeeze step stretch suck support swallow switch talk
    tell trim tuck turn visit wait warm watch wear weigh wiggle wrap
    """
)
_VERB = (
    rf"(?!do\s+not\b)(?:{STEP}|see\s+(?:your|us|a|the|dr)\b|(?:{ACTIVITY_VERBS}|{_MORE_VERBS})\b)"
)
# "Ice the knee", unlike "ice can burn your skin" and "dry socket hurts"
_SAYS_WHAT_IT_DOES = (
    r"(?:can|may|might|could|will|would|should|must|is|are|was|has|helps?|makes?|causes?|hurts|opens"
    r"|burns|dries|slows|raises|feels|gets|keeps|leads|pulls|irritates|brings|takes)\b"
)
_ONLY_A_NAME = (  # "Contact sports", "Heat packs" and "Work and school are on hold"
    r"(?:contact\s+sports?\b|(?:dry|exercise|heat|ice|light|rest|sleep|work)\s+\w+s\b"
    r"|(?:(?!\b(?:if|when|while|until|that)\b)[^.;:])*\b(?:is|are)\s+(?:(?:all|both|still)\s+)?"
    r"(?:on\s+(?:hold|pause)|off[\s-]limits|forbidden|prohibited|banned|too\s+(?:soon|early))\b"
    r"|(?:(?!\b(?:if|when|while|until|that|you|we)\b)[^.;:])*\bha(?:s|ve)\s+to\s+wait\b"
    r"|[^.;:]*,[^.;:]*\band\s+\w+\s+(?:is|are)\b)"
)
_ORDER = (
    rf"{_WHEN}{_POLITE}(?!\w+(?:\s+(?!(?:if|when|until|that|you|and)\b)\w+){{0,2}}\s+{_SAYS_WHAT_IT_DOES})"
    rf"(?!{_ONLY_A_NAME}){_VERB}(?!-|\s+of\b)"
)
_DOSE = (
    rf"(?:\w+\s+)?{NUMBER}\s*(?:mg|ml|tablets?|pills?|capsules?|caplets?|drops?)\b"
    r".*\b(?:every|once|twice|times|daily|a\s+day|with|in\s+the)\b"
)
_ASKS = re.compile(
    rf"{_DOSE}|(?:ok|okay|fine|allowed|yes)\b{_WITH_A_LIMIT}"
    r"|.*\b(?:can\s+(?:also\s+)?help|is\s+(?:usually\s+)?enough)\b"
    r"|(?:most|many)\s+people\s+(?:only\s+)?need\b"
    rf"|.*,\s+so\s+(?:please\s+)?{_VERB}"
    rf"|{_WHEN}{_KNOWN_STEP}|{_ORDER}",
    re.IGNORECASE,
)
_ONLY_THIS = re.compile(r"(?!for\b)\w+(?:\s+\w+){0,2}\s+only\W*", re.IGNORECASE)  # "Showers only"

# What a list of don'ts can hold only with something bad behind it: "drink alcohol"
_GIVES = re.compile(
    rf"{_POLITE}(?:{STEP}|(?:"
    + _any_of(
        """
        apply ask bring call change chew choose clean come cover do drink eat empty feel get give
        go have hold ice keep leave let make offer opt pat phone pick put raise report serve sip
        stick substitute swap switch take tear tell try turn use walk wash wear
        """
    )
    + r")\b(?=\s+\w))",
    re.IGNORECASE,
)


_IS_ALWAYS_GOOD = re.compile(
    rf"{_POLITE}(?:"
    + _any_of(
        """
        apply blot brace button check continue cushion dab dry elevate fasten fill follow hydrate
        ice irrigate keep limit loosen massage moisturize monitor pat
        press(?=\\s+the\\s+(?:call|button)) prop reapply remember replace request rinse schedule
        sip splint sponge steady support switch tilt towel tuck wiggle
        """
    )
    + r")\b(?=\s+\w|\W*$)",
    re.IGNORECASE,
)


def is_always_good(item: str) -> bool:
    """ "Splint your cough", which makes no sense behind "do not", not even behind an "or"."""
    return _IS_ALWAYS_GOOD.match(item) is not None


def is_a_known_step(part: str) -> bool:
    """Behind a "don't": "showers are fine" and "call us", unlike "then toast" and "rinse"."""
    return _IS_A_KNOWN_STEP.match(part.strip()) is not None


def asks_for_something(sentence: str) -> bool:
    """For a sentence of its own: "Take your pills", unlike "Drive" below "Avoid these."."""
    if _ONLY_THIS.fullmatch(sentence) and is_often_done(sentence):
        return True
    return _ASKS.match(sentence) is not None and not is_often_banned(sentence)


def may_give_something(item: str) -> bool:
    """ "Offer apple juice", unlike "rub your eyes" and "drink" in "do not eat, drink or smoke"."""
    return _GIVES.match(item) is not None


def opens_like_an_order(text: str) -> bool:
    readers = (_ASKS, _GIVES, _IS_ALWAYS_GOOD)
    return any(reader.match(text) for reader in readers)
