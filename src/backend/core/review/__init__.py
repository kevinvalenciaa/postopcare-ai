"""What a reviewer does to a draft before it is approved.

    changes.py      edits its lines, and keeps what each one said before
    decisions.py    keeps a problem as it is, or skips a suggested line
    kept_checks.py  runs the rules once for each state of a draft
    state.py        works out what is left to do, from the draft as it is now

Every function flushes at most. The caller holds the write lock (db.guides.begin_change), so
what it read is still true when it commits.
"""
