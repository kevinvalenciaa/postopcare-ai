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
    r"|milk|cheese|cream|chocolate|onions|beans|cabbage|rooms|laundry)"
)
THINGS = (
    rf"(?:(?:{QUALITY}\s+)+{THING}|(?!exercise\b|weights\b){THING})(?:\s+{THING})*"
    rf"{ENDS_OR_GOES_ON}|{QUALITY}(?=\W*$)"  # "Spicy" in "raw, spicy and fried foods"
)
NEXT_CLAUSE = (
    r"\b(?:until|unless|while|when|if|before|after|that|who|where|which|because|since|so)\b"
)
NEVER_ASKED = r"(?:drive|smoke|vape|drink\s+alcohol|use\s+e-cigarettes)(?=\W*$|\s+(?:while|or)\b)"
SAYS_WHEN_OR_WHY = (
    r"(?:(?:until|till)(?!\s+then\b)|unless|while|whether|because|since|in\s+case|even|not|nor"
    r"|as\s+(?:it|this|that|these|they|long|you)|so\s+(?:that\s+)?(?:it|you)\s+(?:don't|won't)"
    r"|for\s+(?:as\s+long\s+as|now\b|good\b|example|instance)|at\s+any\s+time|with\s+or\s+without"
    r"|see\s+(?:below|above|page|(?:the\s+)?\w+\s+warning)|like|such\s+as|including|especially|which"
    r"|(?:but\s+)?(?:ask|check\s+with|talk\s+to)\s+(?:us|your\s+\w+)\s+first"
    r"|that\s+includes|is\s+(?:illegal|unsafe)|e\.g|i\.e)\b"
)
# "Or your dressing should be changed daily", unlike "or your cut may open".
SOMEONE_MUST = (
    r"(?:you\s+(?:can|may|should|must)"
    r"|(?:we|it|they|(?:your|the)(?:\s+\w+){1,3})\s+(?:needs?|must|should|ha(?:s|ve)\s+to))\b"
)
DOING_SOMETHING = r"(?!(?:bring|ring|sing|swing|cling|sting|string|sling|wring)\b)\w+ing\b"
HOW_OFTEN = r"\b(?:a\s+day|daily|each|every|times|once|twice|slowly|gently)\b"
