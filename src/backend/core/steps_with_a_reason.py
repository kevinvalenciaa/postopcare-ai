"""Tell a step with a "don't" in its condition or reason from a "don't".

"Use a walker if walking is not safe" asks for the walker. In "Driving if you feel dizzy is not
safe", the "not safe" is about the driving. Under "Avoid", the first one would say the opposite.
A sentence counts as a step only if it surely asks for something.
"""

from __future__ import annotations

import re

from core.headings import ACTIVITIES, ACTIVITY_VERBS, TIME_WORDS

_IS_RULED_OUT = (
    r"(?:(?:(?:is|are)\s+not|(?:is|are)n['’]t)\s+"
    r"(?:allowed|ok|okay|safe|permitted|recommended|possible)|(?:is|are)\s+off[\s-]limits)\b"
)
_OPENS_A_STEP = (
    rf"(?:^|(?<=:\s))(?:(?:for|until|after|before|during)\s+{TIME_WORDS})?"
    r"(?:(?:please|just|always|also|then|you\s+(?:can|may|should|must|need\s+to|have\s+to)"
    r"|try\s+to)\s+)*+"
)
_DOES_SOMETHING = (
    rf"(?:{ACTIVITY_VERBS}|(?:ask|bring|call|change|choose|clean|continue|cover|do|elevate|get|give"
    r"|hold|ice|keep|leave|let|move|pat|place|prop|raise|rest|start|stay|support|switch|tell|try"
    r"|walk|wear|wrap)\b)"
)
# Nobody rules these out, whatever stands behind them.
_AID = (
    r"(?:walker|cane|crutch(?:es)?|wheelchair|scooter|brace|boot|splint|sling|stockings|pillows?"
    r"|(?:hand|bed)?rails?|(?:grab\s+)?bars?|bench|stool|chair|commode|elevator|taxi|cab|bus|ride"
    r"|sponge\s+baths?|ice\s+packs?|breaks?|help|support)\b"
)
_SURELY_A_STEP = (
    r"(?:(?:ask|call|phone|tell|sit\s+(?:down|up)|lie\s+down"
    r"|stay\s+(?:home|inside|indoors|seated|with|in\s+bed|at\s+home)"
    r"|(?:have|let)\s+(?:someone|somebody|others|another|family|(?:an?|your)\s+(?:adult|family"
    r"|friend|helper|nurse|partner|relative))"
    r"|(?:eat|drink|choose)\s+(?:only\s+)?(?:clear|cool|soft|water|fluids|liquids|soups?))\b"
    r"|(?:use|wear|take|get|bring|hold|keep|try|choose|sit\s+(?:in|on)|sleep\s+in|put\s+on"
    r"|switch\s+to|lean\s+on|walk\s+with)\s+"
    rf"(?:(?:an?|the|your|some|on|onto|to)\s+)*(?:(?!(?:no|not|less)\b)[\w-]+\s+)?{_AID}"
    rf"|{_DOES_SOMETHING}(?:\s+(?!(?:no|not)\b)[\w'’-]+){{0,3}}\s+"
    r"(?:slowly|gently|carefully|upright|with\s+a\s+(?:wash)?cloth)\b)"
)
_ANYTHING = r"[^:;.?!(]*?"

# "Stay off the stairs because they are not safe" and "Take nothing by mouth because ..."
_KEEPS_FROM_IT = (
    r"\b(?:no|not|none|nor|nothing|never|without|stop\w*|avoid\w*|\w+n['’]t|off|out\s+of|away)\b"
)
_JOINT = (
    r"(?:if|when(?:ever)?|while|where|unless|until|because|since|as|so|(?:al)?though|in\s+case"
    r"|once|before|after)"
)
_WHAT_TO_DO = rf"{_DOES_SOMETHING}(?:(?!{_KEEPS_FROM_IT}|\b{_JOINT}\b)[^:;.?!(])*"

_IT = r"(?:it|this|that|they|these|those)"
_QUALITIES = r"(?:(?:an?|the|your|any|heavy|hard|contact|hot|tub)\s+)*"
_IT_OR_AN_ACTIVITY = rf"(?:{_IT}|{_QUALITIES}{ACTIVITIES})"
_MORE = rf"(?:(?!(?:is|are|{_JOINT})\b)[\w'’-]+\s+){{0,4}}"
# "Since your surgery", "as usual" and "as nursing staff" can go on with the step itself. "Since
# bending is not safe" can't.
_REASON = (
    rf"(?:because\s+(?!(?:of|you|we|i|he|she)\b)[\w'’-]+\s+{_MORE}"
    rf"|(?:since|(?:even\s+|al)?though|in\s+case)\s+{_IT_OR_AN_ACTIVITY}\s+{_MORE}"
    r"|(?:since|as|(?:even\s+|al)?though|in\s+case)\s+"
    rf"(?:{_IT_OR_AN_ACTIVITY}|{_QUALITIES}\w+ing)\s+(?:(?:alone|flat|down|up|over)\s+)?)"
)
# Nor can "when a bath", unlike "when driving" and "if tired".
_CONDITION = (
    r"(?:even\s+)?(?:if|when(?:ever)?|while|unless)\s+"
    rf"(?:{_IT}|{_QUALITIES}(?!\w+ing\b){ACTIVITIES})\s+"
)
# "Rest when lifting", unlike "rest as usual".
_REST_WHILE = rf"rest\b{_ANYTHING}\b{_JOINT}\s+{_QUALITIES}{ACTIVITIES}\s+{_MORE}"
_STEP_WITH_A_REASON = re.compile(
    rf"{_OPENS_A_STEP}(?:{_SURELY_A_STEP}{_ANYTHING}\b{_JOINT}\s{_ANYTHING}\b"
    rf"|{_REST_WHILE}|{_WHAT_TO_DO}\b(?:{_REASON}|{_CONDITION})){_IS_RULED_OUT}",
    re.IGNORECASE,
)


def is_a_step_with_a_reason(sentence: str) -> bool:
    """ "Stay home because driving is not allowed" and "Use a walker if walking is not safe"."""
    return _STEP_WITH_A_REASON.search(sentence) is not None
