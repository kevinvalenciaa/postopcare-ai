"""The command that sorts a text file with the owner's own key."""

from pathlib import Path

import pytest

from core.sheets import __main__ as command
from tests.fake_openai import FakeModel


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    def run_on(sheet: str, *options: str) -> str:
        path = tmp_path / "sheet.txt"
        path.write_text(sheet)
        monkeypatch.setattr("sys.argv", ["core.sheets", str(path), *options])
        command.main()
        return capsys.readouterr().out

    return run_on


def test_lines_and_what_stayed_out_are_printed(run, fake_model: FakeModel):
    printed = run("HOME CARE\nDo not:\n• drive for 2 weeks")
    assert "[other, none, days 0 to 13]\nDo not: drive for 2 weeks\n" in printed
    assert "Left out:\n  HOME CARE\n" in printed


def test_a_line_for_some_patients_says_so(run, fake_model: FakeModel):
    printed = run("If you have a drain, empty it twice a day.")
    assert "[other, none, only for: drain]\n" in printed


def test_sheet_with_a_date_is_not_sent(run, fake_model: FakeModel):
    with pytest.raises(SystemExit, match="Revised .March 2026."):
        run("Rest.\nRevised March 2026")
    assert fake_model.requests == []


def test_sheet_with_a_checked_date_is_sent(run, fake_model: FakeModel):
    assert "Rest." in run("Rest.\nRevised March 2026", "--not-about-a-patient")
