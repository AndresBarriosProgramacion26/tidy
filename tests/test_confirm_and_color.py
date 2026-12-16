import io

import pytest

from tidyfolder import cli
from tidyfolder.output import Painter, color_wanted


def make_files(folder, count):
    for i in range(count):
        (folder / f"photo{i}.jpg").write_text("x")


@pytest.fixture
def terminal(monkeypatch):
    """Pretend stdin is a terminal and answer prompts with the given text."""
    def answer(text):
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True, raising=False)
        monkeypatch.setattr("builtins.input", lambda prompt: text)
    return answer


def test_small_runs_do_not_ask(tmp_path):
    make_files(tmp_path, cli.CONFIRM_OVER)
    assert cli.main([str(tmp_path)]) == 0
    assert (tmp_path / "Images" / "photo0.jpg").exists()


def test_big_run_without_terminal_needs_yes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "stdin", io.StringIO(""))
    make_files(tmp_path, cli.CONFIRM_OVER + 1)
    assert cli.main([str(tmp_path)]) == 1
    assert "--yes" in capsys.readouterr().err
    assert (tmp_path / "photo0.jpg").exists()
    assert cli.main([str(tmp_path), "--yes"]) == 0
    assert not (tmp_path / "photo0.jpg").exists()


def test_big_run_answer_yes(tmp_path, terminal):
    terminal("y")
    make_files(tmp_path, cli.CONFIRM_OVER + 1)
    assert cli.main([str(tmp_path)]) == 0
    assert not (tmp_path / "photo0.jpg").exists()


def test_big_run_answer_no(tmp_path, terminal, capsys):
    terminal("")
    make_files(tmp_path, cli.CONFIRM_OVER + 1)
    assert cli.main([str(tmp_path)]) == 1
    assert "Cancelled" in capsys.readouterr().out
    assert (tmp_path / "photo0.jpg").exists()


def test_painter():
    assert Painter(False)("hi", "red") == "hi"
    assert Painter(True)("hi", "red") == "\033[31mhi\033[0m"


class FakeTty(io.StringIO):
    def isatty(self):
        return True


def test_color_wanted(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert color_wanted(FakeTty()) is True
    assert color_wanted(io.StringIO()) is False
    assert color_wanted(FakeTty(), no_color_flag=True) is False
    monkeypatch.setenv("NO_COLOR", "1")
    assert color_wanted(FakeTty()) is False


def test_output_has_no_colour_codes_when_piped(tmp_path, capsys):
    (tmp_path / "a.jpg").write_text("x")
    cli.main([str(tmp_path), "--dry-run"])
    assert "\033[" not in capsys.readouterr().out
