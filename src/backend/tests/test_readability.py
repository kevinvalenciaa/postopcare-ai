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
        ("<ul><li>Walk every day</li><li>Drink water</li></ul>", 2),
        ("Call for a fever over 101.5°F.", 1),
    ],
)
def test_each_sentence_and_bullet_counts_once(text: str, sentences: int):
    assert score(text).sentence_count == sentences


def test_tags_are_not_words():
    assert score('<p class="note">Walk <strong>every</strong> day.</p>').word_count == 3


def test_tags_do_not_change_the_grade():
    plain, tagged = "- Walk every day\n- Drink water", "<li>Walk every day</li><li>Drink water</li>"
    assert score(tagged).grade_level == score(plain).grade_level


def test_a_less_than_sign_is_not_a_tag():
    assert score("Lift < 10 pounds and walk > 5 minutes.").word_count == 5


def test_text_without_words_has_no_grade():
    assert score("<br>").word_count == 0
