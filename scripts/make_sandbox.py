"""Create a fake messy folder to try `tidy` on safely.

Usage:
    python scripts/make_sandbox.py            # creates ./sandbox
    python scripts/make_sandbox.py my_folder  # creates ./my_folder
"""

import sys
from pathlib import Path

FILES = [
    "vacation.jpg", "Screenshot 2026-01-04.png", "meme.gif", "logo.svg",
    "resume.pdf", "notes.txt", "budget.xlsx", "slides.pptx", "README.md",
    "birthday.mp4", "lecture.mov",
    "podcast.mp3", "voice memo.m4a",
    "photos-backup.zip", "project.tar.gz",
    "homework.py", "index.html", "data.json",
    "setup.exe", "app.dmg",
    "mystery_file", "weird.xyz",
]


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "sandbox")
    target.mkdir(exist_ok=True)
    for name in FILES:
        (target / name).write_text(f"fake content of {name}\n")
    (target / "an existing subfolder").mkdir(exist_ok=True)
    print(f"Created {len(FILES)} fake files in {target.resolve()}")
    print(f"Try:  tidy {target} --dry-run")


if __name__ == "__main__":
    main()
