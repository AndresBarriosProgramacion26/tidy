from tidyfolder.cli import main


def test_dry_run_moves_nothing(tmp_path, capsys):
    (tmp_path / "a.jpg").write_text("x")
    assert main([str(tmp_path), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Dry run" in out
    assert (tmp_path / "a.jpg").exists()


def test_real_run_moves_files(tmp_path, capsys):
    (tmp_path / "a.jpg").write_text("x")
    assert main([str(tmp_path)]) == 0
    assert (tmp_path / "Images" / "a.jpg").exists()
    assert "Moved 1 file" in capsys.readouterr().out


def test_empty_folder(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert "Nothing to tidy" in capsys.readouterr().out


def test_missing_folder_returns_error(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 2
    assert "Not a folder" in capsys.readouterr().err
