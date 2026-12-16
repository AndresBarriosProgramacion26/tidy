from pathlib import Path

import pytest

from tidyfolder.categories import OTHER, category_for


@pytest.mark.parametrize(
    "name, expected",
    [
        ("photo.jpg", "Images"),
        ("PHOTO.JPG", "Images"),
        ("report.pdf", "Documents"),
        ("clip.mp4", "Videos"),
        ("song.mp3", "Audio"),
        ("backup.zip", "Archives"),
        ("script.py", "Code"),
        ("setup.exe", "Installers"),
        ("mystery.xyz", OTHER),
        ("no_extension", OTHER),
    ],
)
def test_category_for(name, expected):
    assert category_for(Path(name)) == expected
