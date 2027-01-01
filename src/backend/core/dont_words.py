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
NEXT_CLAUSE = (
    r"\b(?:until|unless|while|when|if|before|after|that|who|where|which|because|since|so)\b"
)
NEVER_ASKED = r"(?:drive|smoke|vape|drink\s+alcohol|use\s+e-cigarettes)(?=\W*$|\s+(?:while|or)\b)"
# "So that the cut can heal", unlike "so take a cab"
SO_THAT = (
    r"so\s+(?:that\b|(?:it|you)\s+(?:don't|won't)\b"
    r"|(?:it|(?:the|your)\s+\w+)\s+(?:can\s+)?heals?\b)"
)
SAYS_WHEN_OR_WHY = (
    rf"(?:{SO_THAT}|(?:until|till)(?!\s+then\b)|unless|while|whether|because|since|in\s+case"
    r"|even|not|nor|as\s+(?:it|this|that|these|they|long|much|you)"
    r"|for\s+(?:as\s+long\s+as|now\b|good\b|example|instance|any\s+reason|your\s+safety)"
    r"|under\s+any|if\s+(?:possible|you\s+can)|at\s+any\s+time|with\s+or\s+without"
    r"|see\s+(?:below|above|page|(?:the\s+)?\w+\s+warning)|like|such\s+as|including|especially|which"
    r"|(?:but\s+)?(?:ask|check\s+with|talk\s+to)\s+(?:us|your\s+\w+)\s+first"
    r"|that\s+includes|is\s+(?:illegal|unsafe)|e\.g|i\.e)\b"
)
_CALLED_OFF = r"(?:cancel|delay|move|postpone|reschedule)\w*"
# "Or your dressing should be changed daily", unlike "or you may bleed", "or your cut may open" and
# "or your surgery must be canceled".
SOMEONE_MUST = (
    r"(?:you\s+(?:should|must)"
    r"|(?:we|it|they|(?:your|the)(?:\s+\w+){1,3})\s+(?:needs?|must|should|ha(?:s|ve)\s+to))\b"
    rf"(?!\s+(?:(?:to|have|be)\s+)*{_CALLED_OFF})"
)
DOING_SOMETHING = r"(?!(?:bring|ring|sing|swing|cling|sting|string|sling|wring)\b)\w+ing\b"
HOW_OFTEN = r"\b(?:a\s+day|daily|each|every|times|once|twice|slowly|gently)\b"
