import pytest

from tidyfolder import cli, history
from tidyfolder.config import Config
from tidyfolder.watch import watch


class Clock:
    """Fake sleep that runs a scripted action before each poll after the first."""

    def __init__(self, actions):
        self.actions = list(actions)

    def __call__(self, seconds):
        if self.actions:
            self.actions.pop(0)()


def test_moves_files_once_they_stop_changing(tmp_path):
    growing = tmp_path / "video.mp4"
    growing.write_text("a")
    events = []

    def still_downloading():
        growing.write_text("ab")  # size changes, so not ready yet

    def new_file_arrives():
        (tmp_path / "doc.pdf").write_text("x")

    moved = watch(tmp_path, Config(), interval=0, max_polls=4,
                  sleep=Clock([still_downloading, new_file_arrives, lambda: None]),
                  on_moved=events.append)

    assert moved == 2
    assert (tmp_path / "Videos" / "video.mp4").read_text() == "ab"
    assert (tmp_path / "Documents" / "doc.pdf").exists()
    assert [m.source.name for m in events[0]] == ["video.mp4"]
    assert [m.source.name for m in events[1]] == ["doc.pdf"]


def test_each_batch_can_be_undone(tmp_path):
    (tmp_path / "a.jpg").write_text("x")
    watch(tmp_path, Config(), interval=0, max_polls=2, sleep=Clock([]))
    (tmp_path / "b.jpg").write_text("x")
    watch(tmp_path, Config(), interval=0, max_polls=2, sleep=Clock([]))
    history.apply_undo(tmp_path, history.plan_undo(tmp_path))
    assert (tmp_path / "b.jpg").exists()
    assert (tmp_path / "Images" / "a.jpg").exists()


def test_unfinished_downloads_are_ignored(tmp_path):
    (tmp_path / "big.iso.crdownload").write_text("x")
    assert watch(tmp_path, Config(), interval=0, max_polls=3, sleep=Clock([])) == 0


def test_errors_are_reported_and_retried(tmp_path, monkeypatch):
    (tmp_path / "a.jpg").write_text("x")
    errors = []
    calls = {"n": 0}
    import shutil
    real_move = shutil.move

    def locked_once(src, dst):
        calls["n"] += 1
        if calls["n"] == 1:
            raise PermissionError("file is in use")
        return real_move(src, dst)

    monkeypatch.setattr("tidyfolder.organizer.shutil.move", locked_once)
    moved = watch(tmp_path, Config(), interval=0, max_polls=3, sleep=Clock([]),
                  on_error=errors.append)
    assert len(errors) == 1
    assert moved == 1
    assert (tmp_path / "Images" / "a.jpg").exists()


def test_cli_watch_stops_cleanly_on_ctrl_c(tmp_path, monkeypatch, capsys):
    def fake_watch(folder, config, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "watch", fake_watch)
    assert cli.main([str(tmp_path), "--watch"]) == 0
    out = capsys.readouterr().out
    assert "Watching" in out and "Stopped watching" in out


@pytest.mark.parametrize("extra", [["--dry-run"], ["--undo"], ["--interval", "0"]])
def test_cli_watch_rejects_bad_combinations(tmp_path, extra):
    assert cli.main([str(tmp_path), "--watch", *extra]) == 2
