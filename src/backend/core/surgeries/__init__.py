"""The one list of surgeries, and the search that finds a typed name in it.

surgeries.json holds the names and catalog.py checks them. To find one:

    find_surgery("lap chole")       Match(surgery=<Laparoscopic gallbladder removal>)
    find_surgery("hernia repair")   AskWhich(choices=(<Inguinal hernia repair>, ...))
    find_surgery("hip")             AskWhich(choices=(<Hip replacement>, <Hip fracture repair>))
    find_surgery("concussion")      NotAnOperation(name="Concussion", ...)
    find_surgery("whipple")         None
"""

from core.surgeries.catalog import NotAnOperation, Surgery, listed_surgeries, surgery_by_id
from core.surgeries.search import Answer, AskWhich, Match, find_surgery, surely_named

__all__ = [
    "Answer",
    "AskWhich",
    "Match",
    "NotAnOperation",
    "Surgery",
    "find_surgery",
    "listed_surgeries",
    "surely_named",
    "surgery_by_id",
]
