"""The words that a piece of advice starts with, as "Keep the bandage dry" does."""

from __future__ import annotations

import re

from core.wording import straight_quotes

_COMMANDS = """
    allow always apply ask avoid bend bring change check clean continue cough cover do don't drink
    drive eat elevate empty encourage expect finish follow gently get give go have help hold ice
    keep leave let lie lift limit make move never no offer pat place plan please put raise remove
    replace rest return schedule see shower sit sleep slowly splint stand start stay stop take tell
    try turn use wait walk wash watch wear write
""".split()
_COMMAND = re.compile(  # "HELP WITH COSTS" names a subject
    rf"\W*(?!help\s+with\b)(?:{'|'.join(_COMMANDS)})\s+\w", re.IGNORECASE
)


def starts_with_a_command(text: str) -> bool:
    return _COMMAND.match(straight_quotes(text)) is not None
