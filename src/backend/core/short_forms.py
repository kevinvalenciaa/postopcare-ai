"""Short forms whose full stop ends no sentence, as in "Dr. Miller" and "approx. 10 lb"."""

from __future__ import annotations

_NEVER_AT_THE_END = (
    r"(?<!\b[Dd][Rr]\.)(?<!\b[Ee]xt\.)(?<!\b[Vv]s\.)(?<!\b[Ee]\.g\.)(?<!\b[Ii]\.e\.)"
    r"(?<!\bM[rs]\.)(?<!\bMrs\.)"
)
# "5 Main St. Take the elevator" are two sentences.
_SAINT = (
    r"(?-i:(?:Agnes|Anthony|Catherine|Charles|David|Elizabeth|Francis|George|James|John|Joseph|Jude"
    r"|Louis|Luke|Mark|Mary|Michael|Patrick|Paul|Peter|Thomas|Vincent)\w*)"
)
# "Nothing over 10 lb. for 2 weeks", unlike "No driving after 8 p.m. take your pills with food"
_GOES_ON = (
    r"(?-i:(?:after|and|at|before|during|each|every|for|from|if|in|on|or|the|to|unless|until|while"
    r"|with|without)\b)"
)
# "Nothing over 10 lb approx. Walk every day" are two sentences.
_BEFORE_A_NUMBER = r"(?:(?<!\b[Aa]pprox\.)|(?=\s+(?-i:[A-Z])))"
ENDS_NO_SHORT_FORM = (
    rf"{_NEVER_AT_THE_END}{_BEFORE_A_NUMBER}(?:(?<!\b[Ss][Tt]\.)|(?!\s+{_SAINT}))"
    rf"(?:(?<!\b[AaPp]\.[Mm]\.)(?<!\blb\.)(?<!\blbs\.)(?<!\boz\.)|(?!\s+{_GOES_ON}))"
)
