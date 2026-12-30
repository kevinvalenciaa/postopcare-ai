"""How the reading level counts sentences and words."""

import pytest

from core.readability import score


@pytest.mark.parametrize(
    ("text", "sentences"),
    [
        ("Rest today. Walk tomorrow.", 2),
        ("- Walk every day\n- Drink water\n- Rest", 3),
        ("• Walk every day\n• Drink water", 2),
        ("1. Walk every day\n2. Drink water", 2),
        ("Call us if:\n- your cut is red\n- you have a fever", 3),
        ("Call for a fever over 101.5°F.", 1),
    ],
)
def test_each_sentence_and_bullet_counts_once(text: str, sentences: int):
    assert score(text).sentence_count == sentences


def test_text_without_words_has_no_grade():
    assert score("...").grade_level == 0
