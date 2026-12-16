import json
import os
import time

from tidyfolder.cli import main
from tidyfolder.config import Config
from tidyfolder.output import format_size
from tidyfolder.stats import folder_stats


def make(folder, name, size=1, age_days=0):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    if age_days:
        t = time.time() - age_days * 86400
        os.utime(path, (t, t))
    return path


def test_counts_by_category_including_subfolders(tmp_path):
    make(tmp_path, "a.jpg", 100)
    make(tmp_path, "Images/b.png", 50)
    make(tmp_path, "docs/c.pdf", 10)
    make(tmp_path, ".hidden.jpg", 1000)
    make(tmp_path, ".git/objects.txt", 1000)
    make(tmp_path, "film.mp4.part", 1000)
    stats = folder_stats(tmp_path)
    assert (stats.files, stats.size) == (3, 160)
    assert [(c.name, c.files, c.size) for c in stats.categories] == [
        ("Images", 2, 150), ("Documents", 1, 10)]


def test_largest_and_oldest(tmp_path):
    for i in range(7):
        make(tmp_path, f"f{i}.txt", size=i + 1, age_days=i)
    stats = folder_stats(tmp_path, top=3)
    assert [p.name for p, _ in stats.largest] == ["f6.txt", "f5.txt", "f4.txt"]
    assert [p.name for p, _ in stats.oldest] == ["f6.txt", "f5.txt", "f4.txt"]


def test_uses_rules_from_config(tmp_path):
    make(tmp_path, "Screenshot 1.png")
    config = Config.from_dict({"rules": [{"folder": "Images/Screenshots", "name": "screenshot*"}]})
    assert [c.name for c in folder_stats(tmp_path, config).categories] == ["Images/Screenshots"]


def test_cli_table_and_json(tmp_path, capsys):
    make(tmp_path, "a.jpg", 2048)
    assert main([str(tmp_path), "--stats"]) == 0
    out = capsys.readouterr().out
    assert "Images" in out and "2.0 KB" in out
    assert (tmp_path / "a.jpg").exists()  # stats never moves anything

    assert main([str(tmp_path), "--stats", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["categories"] == [{"name": "Images", "files": 1, "size": 2048}]
    assert data["largest"][0]["path"] == "a.jpg"


def test_cli_empty_folder_and_json_needs_stats(tmp_path, capsys):
    assert main([str(tmp_path), "--stats"]) == 0
    assert "No files" in capsys.readouterr().out
    assert main([str(tmp_path), "--json"]) == 2


def test_format_size():
    assert format_size(0) == "0 B"
    assert format_size(1536) == "1.5 KB"
    assert format_size(5 * 1024**3) == "5.0 GB"
    assert format_size(3 * 1024**5) == "3072.0 TB"
