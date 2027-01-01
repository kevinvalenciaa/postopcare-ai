"""The words that core/whole_donts.py and core/dont_parts.py both read a "don't" by."""

from __future__ import annotations

from core.next_rows import ENDS_OR_GOES_ON

# Things to stay away from. None of these words is something to do, unlike "rest" and "exercise".
QUALITY = (
    r"(?:hard|heavy|strenuous|vigorous|intense|contact|high-impact|raw|fizzy|carbonated|fried|spicy"
    r"|fatty|greasy|sugary|sweet|salty|salted|crunchy|sharp|hot|cold|alcoholic|tub|swimming|baby"
    r"|dental|legal|sleeping|laundry|grocery|gym|step|sick|tight|bright|loud|steam|ice(?=\s+cream\b))"
)
THING = (
    r"(?:alcohol|beer|wine|liquor|caffeine|coffee|tea|sodas?|nuts|seeds|popcorn|chips|toast|garlic"
    r"|vegetables|fruits?|dairy|foods?|drinks|beverages|tobacco|nicotine|cigarettes|e-cigarettes"
    r"|drugs|pills|aspirin|ibuprofen|naproxen|sports|exercises?|activit(?:y|ies)|housework|class|skins"
    r"|weights|stairs|ladders|chairs|stools|machines|tools|baths|showers|(?:bath)?tubs?|pools?"
    r"|lakes?|rivers?|oceans?|saunas?|sunlight|sex|intercourse|tampons|creams?|lotions?|powders?"
    r"|ointments?|makeup|jewelry|children|kids|toddlers|pets|bags|baskets|groceries|furniture"
    r"|people|crowds|stress|noise|lights|screens|clothes|clothing|belts|waistbands|straws|opioids"
    r"|milk|cheese|chocolate|onions|beans|cabbage|rooms|laundry)"
)
THINGS = (
    rf"(?:(?:{QUALITY}\s+)+{THING}|(?!exercise\b|weights\b){THING})(?:\s+{THING})*"
    rf"{ENDS_OR_GOES_ON}|{QUALITY}(?=\W*$)"  # "Spicy" in "raw, spicy and fried foods"
)
NEVER_ASKED = r"(?:drive|smoke|vape|drink\s+alcohol|use\s+e-cigarettes)(?=\W*$|\s+(?:while|or)\b)"
# "So that the cut can heal", unlike "so take a cab"
SO_THAT = (
    r"so\s+(?:that\b|(?:it|you)\s+(?:don't|won't)\b"
    r"|(?:it|(?:the|your)\s+\w+)\s+(?:can\s+)?heals?\b)"
)
# "To let the cut heal" and "to help your body recover"
TO_LET_IT_HEAL = (
    r"(?:to|in\s+order\s+to)\s+(?:let|help|allow)\s+(?:it|you|(?:the|your)\s+\w+)"
    r"\s+(?:to\s+)?(?:heal|recover)\b"
)
SAYS_WHEN_OR_WHY = (
    rf"(?:{SO_THAT}|{TO_LET_IT_HEAL}|(?:until|till)(?!\s+then\b)|unless|while|whether|because|since|in\s+case"
    r"|even|not|nor|as\s+(?:it|this|that|these|they|long|much|you)"
    r"|for\s+(?:as\s+long\s+as|now\b|good\b|example|instance|any\s+reason|your\s+safety)"
    r"|under\s+any|if\s+(?:possible|you\s+can)|at\s+any\s+time|with\s+or\s+without"
    r"|see\s+(?:below|above|page|(?:the\s+)?\w+\s+warning)|like|such\s+as|including|especially|which"
    r"|(?:but\s+)?(?:ask|check\s+with|talk\s+to)\s+(?:us|your\s+\w+)\s+first"
    r"|that\s+(?:includes|means)|is\s+(?:illegal|unsafe)|e\.g|i\.e)\b"
)
_CALLED_OFF = r"(?:cancel|delay|move|postpone|reschedule)\w*"
_BAD = (
    r"(?:bleed|hurt|fall|fell|tear|open|break|infect|sick|pain|damage|dislocate|pop|faint|throw|vomit"
    r"|swell|slow|chok|clot|burn|scar|split|fail|rupture|injur|harm|pull\s+out|addict|become|lose|worse|trouble|problem|stuck"
    r"|another\s+(?:surgery|operation|procedure))"
)
_AN_OUTCOME = (
    r"(?:(?:may|might|can|could|will|would|must|should|have\s+to|has\s+to|needs?\s+to|need|get|be|an?"
    rf"|risk|cause)\s+)*(?:{_BAD}|{_CALLED_OFF})\w*"
)
# "Or you may bleed", "or your cut can open" and "or your surgery must be canceled"
OR_ELSE = (
    r"or\s+(?:you|we|it|they|(?:your|the)\s+(?:\w+\s+)?\w+)(?:'ll|\s+both)?"
    rf"\s+{_AN_OUTCOME}"
)
HOW_OFTEN = r"\b(?:a\s+day|daily|each|every|times|once|twice|slowly|gently)\b"
