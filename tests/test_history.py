import json
import os

import pytest

from tidyfolder import history
from tidyfolder.cli import main
from tidyfolder.organizer import apply_moves, plan_moves


def tidy(folder):
    with history.recording(folder) as done:
        apply_moves(plan_moves(folder), done)


def test_undo_puts_files_back_and_removes_empty_folders(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    (tmp_path / "b.pdf").write_text("b")
    tidy(tmp_path)
    assert (tmp_path / "Images" / "a.jpg").exists()

    history.apply_undo(tmp_path, history.plan_undo(tmp_path))

    assert (tmp_path / "a.jpg").read_text() == "a"
    assert (tmp_path / "b.pdf").read_text() == "b"
    assert not (tmp_path / "Images").exists()
    assert not (tmp_path / history.HISTORY_FILE).exists()


def test_undo_only_reverses_the_last_run(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    tidy(tmp_path)
    (tmp_path / "b.jpg").write_text("b")
    tidy(tmp_path)

    history.apply_undo(tmp_path, history.plan_undo(tmp_path))

    assert (tmp_path / "b.jpg").exists()
    assert (tmp_path / "Images" / "a.jpg").exists()
    assert len(history.load_runs(tmp_path)) == 1


def test_undo_keeps_folders_that_still_hold_other_files(tmp_path):
    (tmp_path / "Images").mkdir()
    (tmp_path / "Images" / "old.jpg").write_text("old")
    (tmp_path / "a.jpg").write_text("a")
    tidy(tmp_path)
    history.apply_undo(tmp_path, history.plan_undo(tmp_path))
    assert (tmp_path / "Images" / "old.jpg").exists()


def test_undo_skips_files_that_were_moved_away(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    tidy(tmp_path)
    (tmp_path / "Images" / "a.jpg").unlink()
    plan = history.plan_undo(tmp_path)
    assert plan.moves == []
    assert plan.missing == [tmp_path / "Images" / "a.jpg"]


def test_undo_never_overwrites(tmp_path):
    (tmp_path / "a.jpg").write_text("tidied")
    tidy(tmp_path)
    (tmp_path / "a.jpg").write_text("new file with the same name")
    history.apply_undo(tmp_path, history.plan_undo(tmp_path))
    assert (tmp_path / "a.jpg").read_text() == "new file with the same name"
    assert (tmp_path / "a (1).jpg").read_text() == "tidied"


def test_history_file_is_never_moved(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    tidy(tmp_path)
    (tmp_path / "b.jpg").write_text("b")
    names = [m.source.name for m in plan_moves(tmp_path, include_hidden=True)]
    assert names == ["b.jpg"]


def test_history_is_recorded_even_if_a_move_fails(tmp_path, monkeypatch):
    (tmp_path / "a.jpg").write_text("a")
    (tmp_path / "b.jpg").write_text("b")
    moves = plan_moves(tmp_path)
    calls = []

    def flaky_move(src, dst):
        if calls:
            raise OSError("disk full")
        calls.append(src)
        os.rename(src, dst)

    monkeypatch.setattr("tidyfolder.organizer.shutil.move", flaky_move)
    with pytest.raises(OSError):
        with history.recording(tmp_path) as done:
            apply_moves(moves, done)
    runs = history.load_runs(tmp_path)
    assert runs[0]["moves"] == [["a.jpg", "Images/a.jpg"]]


def test_broken_history_file_is_reported(tmp_path, capsys):
    (tmp_path / history.HISTORY_FILE).write_text("not json")
    assert main([str(tmp_path), "--undo"]) == 1
    assert "Could not read" in capsys.readouterr().err


def test_cli_undo(tmp_path, capsys):
    (tmp_path / "a.jpg").write_text("a")
    assert main([str(tmp_path)]) == 0
    assert main([str(tmp_path), "--undo", "--dry-run"]) == 0
    assert (tmp_path / "Images" / "a.jpg").exists()
    assert main([str(tmp_path), "--undo"]) == 0
    assert (tmp_path / "a.jpg").exists()
    assert main([str(tmp_path), "--undo"]) == 0
    assert "Nothing to undo" in capsys.readouterr().out


def test_history_file_format(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    tidy(tmp_path)
    data = json.loads((tmp_path / history.HISTORY_FILE).read_text())
    assert data["runs"][0]["moves"] == [["a.jpg", "Images/a.jpg"]]
