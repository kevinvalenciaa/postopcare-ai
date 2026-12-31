"""Which rows of a sheet are advice for sure. Any other row may be a reason to get help."""

from __future__ import annotations

import pytest

from core.checks.sure_advice import is_surely_advice

ADVICE = [
    "Do not drink alcohol for 48 hours",
    "No tub baths for 2 weeks after surgery",
    "Never drive while you take opioids",
    "Avoid heavy lifting",
    "Walk every day",
    "Take Tylenol for pain",
    "Eat before you take pain pills",
    "Cough and breathe deeply every hour",
    "Have someone drive you home",
    "Change your bandage every day",
    "You may shower after 2 days",
    "At night, wear the splint",
    "The splint should stay dry",
    "Diet: low fat for 2 weeks, then regular.",
    "Your follow-up is on day 10",
    "Some swelling is normal",
    "Your stitches will dissolve",
    "Stitches come out in 2 weeks.",
    "Your staples will be taken out in 10 to 14 days",
    "The stitches come out at your first visit",
    "Clear or pink fluid may leak from your leg for the first few days.",
    "Know your blood pressure",
    "After 12 weeks, exercise for 30 minutes on most days.",
    "Desk work: OK after 1 week.",
    "Desk work is fine after 2 weeks",
    "Light lifting: OK after 2 weeks",
    "Pump your foot 10 times an hour.",
    "Pump your ankles up and down every hour while you are awake",
    "If you have a drain, empty it twice a day",
]
MAY_BE_A_SIGN = [
    "Pus",
    "Yellow skin or eyes",
    "You feel faint",
    "You can't pass urine",
    "Your leg turns blue",
    "No urine for 8 hours",
    "No feeling in your foot",
    "Do not pass gas",
    "Have chills",
    "Get dizzy when you stand",
    "Cough with blood",
    "Change in your vision",
    "Stop making sense",
    "Pain: worse than before",
    "If the pain gets worse",
    "Stitches come out",
    "Your stitches come out early",
    "Stitches come out in 2 places",
    "Stitches come out before 2 weeks",
    "Stitches come out within 2 days",
    "Stitches come out after you cough",
    "Stitches come out in 1 week with pus",
    "Bleeding that may go on for the first few days",
    "Bleeding may start in the first week",
    "Pus may leak for the first few days, but call us",
    "Desk work: numb fingers after 1 week",
    "Walking is not OK after 1 week",
    "Exercise for 5 minutes leaves you short of breath",
    "Exercise for 10 minutes makes you dizzy",
    "Exercise for 5 minutes, then your chest feels tight",
    "Pump your foot and it turns blue",
    "Numb hands while driving: OK after 1 week",
    "Trouble walking is fine after 1 week",
    "Pump your ankles without any feeling",
    "Some trouble breathing may start for the first few days",
    "Slight confusion may show for the first 2 days",
    "Mild chest pressure may start for the first week",
    "Some fluid may get into your lungs for the first few days",
    "Clear fluid may leak from your ear for the first few days",
]
UNCLEAR = ["Small meals", "Plenty of fluids", "Loose cotton underwear"]


@pytest.mark.parametrize("text", ADVICE)
def test_advice_is_told_by_its_words(text: str):
    assert is_surely_advice(text)


@pytest.mark.parametrize("text", MAY_BE_A_SIGN + UNCLEAR)
def test_anything_else_may_be_a_sign(text: str):
    assert not is_surely_advice(text)
