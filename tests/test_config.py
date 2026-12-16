import os
import time

import pytest

from tidyfolder.cli import main
from tidyfolder.config import (
    EXAMPLE_CONFIG,
    Config,
    ConfigError,
    default_config_path,
    load_config,
    parse_size,
)
from tidyfolder.organizer import apply_moves, plan_moves


def write_config(tmp_path, text):
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return path


def destinations(folder, config):
    return {m.source.name: m.destination.relative_to(folder).as_posix()
            for m in plan_moves(folder, config)}


@pytest.fixture
def messy(tmp_path):
    folder = tmp_path / "messy"
    folder.mkdir()
    return folder


@pytest.mark.parametrize("text, expected", [
    (2048, 2048), ("10", 10), ("1KB", 1024), ("1.5 MB", int(1.5 * 1024**2)),
    ("2GiB", 2 * 1024**3), ("3k", 3072),
])
def test_parse_size(text, expected):
    assert parse_size(text) == expected


@pytest.mark.parametrize("bad", ["lots", "10 parsecs", True, "-5MB"])
def test_parse_size_rejects_nonsense(bad):
    with pytest.raises(ValueError):
        parse_size(bad)


def test_no_config_file_means_defaults():
    config = load_config()
    assert config.source is None
    assert config.confirm_over == 20


def test_default_path_respects_tidy_config(monkeypatch, tmp_path):
    monkeypatch.setenv("TIDY_CONFIG", str(tmp_path / "x.toml"))
    assert default_config_path() == tmp_path / "x.toml"


def test_example_config_is_valid(tmp_path):
    config = load_config(write_config(tmp_path, EXAMPLE_CONFIG))
    assert config.categories["Ebooks"] == {".epub", ".mobi", ".azw3"}
    assert [r.folder for r in config.rules] == ["Images/Screenshots", "Big files", "Old stuff"]


def test_new_category_takes_extensions_from_others(tmp_path, messy):
    config = load_config(write_config(tmp_path, '[categories]\nVectors = ["svg", ".AI"]\n'))
    (messy / "logo.svg").write_text("x")
    (messy / "photo.png").write_text("x")
    assert destinations(messy, config) == {"logo.svg": "Vectors/logo.svg",
                                           "photo.png": "Images/photo.png"}
    assert ".svg" not in config.categories["Images"]


def test_empty_list_removes_category(tmp_path, messy):
    config = load_config(write_config(tmp_path, 'other = "Misc"\n[categories]\nCode = []\n'))
    (messy / "script.py").write_text("x")
    assert destinations(messy, config) == {"script.py": "Misc/script.py"}


def test_ignore_patterns(tmp_path, messy):
    config = load_config(write_config(tmp_path, 'ignore = ["keep-*"]\n'))
    for name in ["keep-me.pdf", "movie.mp4.part", "big.iso.crdownload", "doc.pdf"]:
        (messy / name).write_text("x")
    assert list(destinations(messy, config)) == ["doc.pdf"]


def test_rules_by_name_size_and_age(tmp_path, messy):
    config = load_config(write_config(tmp_path, """
[[rules]]
folder = "Images/Screenshots"
name = "screenshot*"

[[rules]]
folder = "Big"
larger_than = "1KB"

[[rules]]
folder = "Old"
older_than_days = 30
extension = ["pdf"]
"""))
    (messy / "Screenshot 2026.png").write_text("x")
    (messy / "huge.mp4").write_bytes(b"0" * 2048)
    (messy / "old.pdf").write_text("x")
    (messy / "new.pdf").write_text("x")
    year_ago = time.time() - 365 * 86400
    os.utime(messy / "old.pdf", (year_ago, year_ago))

    assert destinations(messy, config) == {
        "Screenshot 2026.png": "Images/Screenshots/Screenshot 2026.png",
        "huge.mp4": "Big/huge.mp4",
        "new.pdf": "Documents/new.pdf",
        "old.pdf": "Old/old.pdf",
    }
    apply_moves(plan_moves(messy, config))
    assert (messy / "Images" / "Screenshots" / "Screenshot 2026.png").exists()


def test_first_matching_rule_wins(tmp_path, messy):
    config = load_config(write_config(tmp_path, """
[[rules]]
folder = "A"
extension = ".txt"
[[rules]]
folder = "B"
name = "*"
"""))
    (messy / "x.txt").write_text("x")
    (messy / "y.jpg").write_text("x")
    assert destinations(messy, config) == {"x.txt": "A/x.txt", "y.jpg": "B/y.jpg"}


@pytest.mark.parametrize("text, message", [
    ("colour = 1", "unknown setting 'colour'"),
    ("confirm_over = -1", "confirm_over"),
    ("include_hidden = 'yes'", "include_hidden"),
    ("[categories]\n'Bad/Name' = ['.x']", "cannot contain '/'"),
    ("[[rules]]\nname = 'x*'", "'folder' is required"),
    ("[[rules]]\nfolder = 'X'", "at least one condition"),
    ("[[rules]]\nfolder = '../outside'\nname = 'x'", "must stay inside"),
    ("[[rules]]\nfolder = 'X'\nlarger_than = 'huge'", "not a size"),
    ("[[rules]]\nfolder = 'X'\nsize = 1", "unknown setting 'size'"),
    ("this is not toml", "Could not read"),
])
def test_invalid_config_is_explained(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load_config(write_config(tmp_path, text))


def test_explicit_missing_config_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.toml")


def test_cli_init_config_and_use_it(tmp_path, messy, capsys):
    path = tmp_path / "my.toml"
    assert main(["--init-config", "--config", str(path)]) == 0
    assert path.read_text() == EXAMPLE_CONFIG
    assert main(["--init-config", "--config", str(path)]) == 2  # never overwrites
    (messy / "Screenshot 1.png").write_text("x")
    assert main([str(messy), "--config", str(path)]) == 0
    assert (messy / "Images" / "Screenshots" / "Screenshot 1.png").exists()


def test_cli_reports_bad_config(tmp_path, messy, capsys):
    path = write_config(tmp_path, "colour = 1")
    assert main([str(messy), "--config", str(path)]) == 2
    assert "unknown setting" in capsys.readouterr().err


def test_cli_uses_default_config_location(tmp_path, messy):
    path = default_config_path()
    path.parent.mkdir(parents=True)
    path.write_text("[categories]\nPictures = ['.jpg']\n")
    (messy / "a.jpg").write_text("x")
    assert main([str(messy)]) == 0
    assert (messy / "Pictures" / "a.jpg").exists()


def test_confirm_over_zero_never_asks(tmp_path, messy):
    path = write_config(tmp_path, "confirm_over = 0")
    for i in range(30):
        (messy / f"{i}.jpg").write_text("x")
    assert main([str(messy), "--config", str(path)]) == 0


def test_managed_folders():
    config = Config.from_dict({"rules": [{"folder": "Images/Shots", "name": "x"},
                                         {"folder": "Big", "larger_than": 1}]})
    for name in ["Images", "big", "Other", "Documents"]:
        assert config.is_managed_folder(name)
    assert not config.is_managed_folder("Shots")
    assert not config.is_managed_folder("2026")
    assert config.is_managed_folder("2026", by_date=True)


def test_bool_settings_from_config(tmp_path):
    config = load_config(write_config(tmp_path, "by_date = true\nrecursive = true\n"))
    assert config.by_date and config.recursive
    with pytest.raises(ConfigError, match="by_date must be true or false"):
        load_config(write_config(tmp_path, "by_date = 1"))
