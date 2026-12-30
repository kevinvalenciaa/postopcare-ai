"""Draft a guide from a surgery's published pages, for a clinic without a sheet of its own.

    pieces.py       cuts the pages into numbered pieces, and quotes them
    reply.py        what the model answers: numbers, labels and a wording, never a quote
    drafter.py      asks the model
    fixed_lines.py  what the model may not decide: limits, core warning signs and medicines
    faults.py       why a line of the model is dropped
    urgency.py      whom a passage tells the patient to call, and how soon
    same_meaning.py which British and American words mean the same
    assembly.py     puts the passages in, drops the lines that fail and orders the rest
    record.py       what a guide keeps about how it was drafted

Nothing here comes from what the model knows. A line it writes stands on an exact passage, and
says no number, "don't" or medicine that the passage doesn't.
"""
