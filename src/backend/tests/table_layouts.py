"""Try every layout that copying a two-column table can give, and list the lines that go wrong.

    python -m tests.table_layouts

A draft to work from, not a test: each layout is sorted once without the model's help and once
with the stand-in model's answer. No real model is called.
"""

import itertools
from core.sheets.assembly import assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortReply
from core.sheets.sorter import _numbered
from core.avoid_rule import is_avoid_line
from tests.fake_openai import _sorted_by_layout

HEADS = [
    ("✓ DO", "✗ DON'T"),
    ("✓ DO'S", "✗ DON'TS"),
    ("DO", "DON'T"),
    ("Do", "Do not"),
    ("OK", "NOT OK"),
    ("✓ OK to do", "✗ NOT OK"),
    ("Allowed", "Not allowed"),
    ("✅ Allowed", "❌ Not allowed"),
    ("✓", "✗"),
    ("✔️ YES", "✖️ NO"),
    ("You may:", "You may not:"),
    ("Safe", "Not safe"),
    ("DO ✓", "DON'T ✗"),
    ("What to do", "What not to do"),
    ("Things you can do", "Things to avoid"),
]
OK = ["Walk every day", "Shower after 3 days", "Eat soft foods"]
NO = ["Drive until you see your surgeon", "Kneel", "Take a tub bath"]


def stacked_rows(h, a, b):
    return [*h, *itertools.chain(*zip(a, b))]


def stacked_columns(h, a, b):
    return [h[0], *a, h[1], *b]


def heads_then_columns(h, a, b):
    return [*h, *a, *b]


def side(sep):
    def layout(h, a, b):
        return [sep.join(p) for p in [h, *zip(a, b)]]

    layout.__name__ = {"\t": "tab", "    ": "4 spaces", " ": "1 space"}[sep]
    return layout


def aligned(h, a, b):
    return [f"{x:<38}{y}" for x, y in [h, *zip(a, b)]]


def reverse(f):
    def layout(h, a, b):
        return f(h[::-1], b, a)

    layout.__name__ = "reversed " + f.__name__
    return layout


LAYOUTS = [
    stacked_rows,
    stacked_columns,
    heads_then_columns,
    side("\t"),
    side("    "),
    side(" "),
    aligned,
]
LAYOUTS += [reverse(f) for f in LAYOUTS]
MARKS = {
    "none": ("", ""),
    "both": ("✓ ", "✗ "),
    "emoji": ("✅ ", "❌ "),
    "bullets": ("• ", "• "),
    "ticks": ("✓ ", "✓ "),
    "crosses only": ("", "✗ "),
}


def lines_of(text):
    pieces = split_into_pieces(text)
    for reply in (
        SortReply(lines=[], left_out=[]),
        SortReply(**_sorted_by_layout("\n".join(map(_numbered, pieces)))),
    ):
        yield assemble(pieces, reply)


def faults(sheet, heads):
    """Lines that say the opposite of the table, or guess."""
    bad = []
    strip = lambda s: s.strip("✓✗✅❌✔✖\ufe0f :")
    ok_head, no_head = map(strip, heads)
    for line in sheet.lines:
        t = line.text
        no, ok = [i for i in NO if i in t], [i for i in OK if i in t]
        has_no = (no_head and no_head in t) or any(c in t for c in "✗❌✖")
        t = t.replace("DON'T DO", "DON'T").replace("Do not Do", "Do not")  # one heading
        has_ok = bool(ok_head) and ok_head in t.replace(no_head, "") if no_head else False
        if no and not ok and (not has_no or (has_ok and not has_no)):
            bad.append(("DON'T WITHOUT ITS BAN", t))
        if no and not ok and has_ok and "\n" not in t:
            bad.append(("DON'T UNDER OK", t))
        if ok and not no and has_no and "\n" not in t:
            bad.append(("DO UNDER BAN", t))
        if ok and no and not (has_no and "\n" in t):
            bad.append(("MIXED", t))
        if no and not ok and "\n" not in t and not is_avoid_line(t):
            bad.append(("shown under Do", t))
        if ok and not no and is_avoid_line(t):
            bad.append(("shown under Avoid", t))
    return bad


if __name__ == "__main__":
    total = wrong = split = 0
    kinds = {}
    for h, layout, (m, (a, b)) in itertools.product(HEADS, LAYOUTS, MARKS.items()):
        text = "\n".join(layout(h, [a + x for x in OK], [b + x for x in NO]))
        total += 1
        found = []
        for sheet in lines_of(text):
            found += faults(sheet, h)
            words = " ".join([*(l.text for l in sheet.lines), *sheet.left_out])
            missing = [w for w in OK + NO if w not in words]
            if missing:
                found.append(("LOST", str(missing)))
        clean = len(sheet.lines) == 6
        split += clean and not found
        if found:
            wrong += 1
            for k, t in found:
                kinds.setdefault(k, []).append((layout.__name__, h, m, t))
    print(total, "tables,", wrong, "wrong,", split, "sorted into six right lines")
    for k, v in kinds.items():
        print(f"\n{k}: {len(v)}")
        for each in v[:: max(1, len(v) // 8)][:8]:
            print("   ", each)
