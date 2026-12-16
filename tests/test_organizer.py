from pathlib import Path

import pytest

from tidyfolder.organizer import apply_moves, plan_moves


def make(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_text(name)


def test_plan_moves_does_not_touch_files(tmp_path):
    make(tmp_path, "a.jpg", "b.pdf")
    moves = plan_moves(tmp_path)
    assert len(moves) == 2
    assert (tmp_path / "a.jpg").exists()
    assert not (tmp_path / "Images").exists()


def test_apply_moves_sorts_files(tmp_path):
    make(tmp_path, "a.jpg", "b.pdf", "c.unknown")
    apply_moves(plan_moves(tmp_path))
    assert (tmp_path / "Images" / "a.jpg").read_text() == "a.jpg"
    assert (tmp_path / "Documents" / "b.pdf").exists()
    assert (tmp_path / "Other" / "c.unknown").exists()
    assert not (tmp_path / "a.jpg").exists()


def test_subfolders_and_hidden_files_are_left_alone(tmp_path):
    (tmp_path / "keep_me").mkdir()
    make(tmp_path, ".hidden.txt")
    assert plan_moves(tmp_path) == []
    assert len(plan_moves(tmp_path, include_hidden=True)) == 1


def test_name_clash_gets_a_number(tmp_path):
    (tmp_path / "Images").mkdir()
    (tmp_path / "Images" / "a.jpg").write_text("old")
    make(tmp_path, "a.jpg")
    apply_moves(plan_moves(tmp_path))
    assert (tmp_path / "Images" / "a.jpg").read_text() == "old"
    assert (tmp_path / "Images" / "a (1).jpg").read_text() == "a.jpg"


def test_running_twice_changes_nothing(tmp_path):
    make(tmp_path, "a.jpg")
    apply_moves(plan_moves(tmp_path))
    assert plan_moves(tmp_path) == []


def test_not_a_folder(tmp_path):
    with pytest.raises(NotADirectoryError):
        plan_moves(tmp_path / "missing")
