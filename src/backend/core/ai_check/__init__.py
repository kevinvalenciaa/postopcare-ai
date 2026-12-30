"""A second look by an AI model, for the mistakes that the rules in core/checks can't see.

    shown.py        what the model is shown: each line, its heading, and what it is based on
    reply.py        what the model answers: line numbers, a kind of problem and exact words
    exact_words.py  finds those words in a text, however they are spaced
    checker.py      asks the model, and drops every finding whose words aren't there
    record.py       what a version keeps about its check
    problems.py     turns the kept findings into problems to settle

The model writes nothing that anyone reads. It compares texts, and doesn't judge advice. The rules
stay the gate for approval, so a guide without this check can be approved like any other.
"""
