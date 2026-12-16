import os
import time

from tidyfolder import history
from tidyfolder.cli import main
from tidyfolder.config import Config
from tidyfolder.organizer import apply_moves, plan_moves


def touch(path, text="x", mtime=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))


def rel(folder, moves):
    return {m.source.relative_to(folder).as_posix(): m.destination.relative_to(folder).as_posix()
            for m in moves}


def local_ts(year, month, day=15):
    return time.mktime((year, month, day, 12, 0, 0, 0, 0, -1))


def test_by_date_uses_modification_month(tmp_path):
    touch(tmp_path / "a.jpg", mtime=local_ts(2024, 3))
    touch(tmp_path / "b.pdf", mtime=local_ts(2026, 11))
    assert rel(tmp_path, plan_moves(tmp_path, by_date=True)) == {
        "a.jpg": "2024/03/a.jpg",
        "b.pdf": "2026/11/b.pdf",
    }


def test_rules_still_win_over_by_date(tmp_path):
    config = Config.from_dict({"rules": [{"folder": "Shots", "name": "screenshot*"}]})
    touch(tmp_path / "Screenshot.png", mtime=local_ts(2025, 1))
    touch(tmp_path / "x.png", mtime=local_ts(2025, 1))
    assert rel(tmp_path, plan_moves(tmp_path, config, by_date=True)) == {
        "Screenshot.png": "Shots/Screenshot.png",
        "x.png": "2025/01/x.png",
    }


def test_not_recursive_by_default(tmp_path):
    touch(tmp_path / "sub" / "a.jpg")
    assert plan_moves(tmp_path) == []


def test_recursive_collects_from_subfolders(tmp_path):
    touch(tmp_path / "sub" / "deeper" / "a.jpg")
    touch(tmp_path / "sub" / "b.pdf")
    touch(tmp_path / "c.mp3")
    assert rel(tmp_path, plan_moves(tmp_path, recursive=True)) == {
        "c.mp3": "Audio/c.mp3",
        "sub/b.pdf": "Documents/b.pdf",
        "sub/deeper/a.jpg": "Images/a.jpg",
    }


def test_recursive_skips_tidys_own_hidden_and_ignored_folders(tmp_path):
    touch(tmp_path / "Images" / "old.jpg")
    touch(tmp_path / "images-lowercase-is-not-special" / "x.jpg")
    touch(tmp_path / ".git" / "config.txt")
    touch(tmp_path / "node_modules" / "lib.js")
    config = Config.from_dict({"ignore": ["node_modules"]})
    moves = plan_moves(tmp_path, config, recursive=True, include_hidden=True)
    assert rel(tmp_path, moves) == {
        "images-lowercase-is-not-special/x.jpg": "Images/x.jpg",
    }


def test_recursive_skips_year_folders_in_date_mode(tmp_path):
    touch(tmp_path / "2025" / "01" / "a.jpg", mtime=local_ts(2025, 1))
    touch(tmp_path / "2025" / "02" / "b.jpg", mtime=local_ts(2025, 1))
    assert plan_moves(tmp_path, recursive=True, by_date=True) == []


def test_recursive_run_can_be_undone(tmp_path):
    touch(tmp_path / "sub" / "deeper" / "a.jpg", "a")
    with history.recording(tmp_path) as done:
        apply_moves(plan_moves(tmp_path, recursive=True), done)
    assert (tmp_path / "Images" / "a.jpg").exists()
    history.apply_undo(tmp_path, history.plan_undo(tmp_path))
    assert (tmp_path / "sub" / "deeper" / "a.jpg").read_text() == "a"
    assert not (tmp_path / "Images").exists()


def test_recursive_name_clashes(tmp_path):
    touch(tmp_path / "one" / "a.jpg", "1")
    touch(tmp_path / "two" / "a.jpg", "2")
    apply_moves(plan_moves(tmp_path, recursive=True))
    assert (tmp_path / "Images" / "a.jpg").read_text() == "1"
    assert (tmp_path / "Images" / "a (1).jpg").read_text() == "2"


def test_cli_flags(tmp_path, capsys):
    touch(tmp_path / "sub" / "a.jpg", mtime=local_ts(2025, 6))
    assert main([str(tmp_path), "-r", "-d"]) == 0
    assert (tmp_path / "2025" / "06" / "a.jpg").exists()
    assert "sub/a.jpg" in capsys.readouterr().out
