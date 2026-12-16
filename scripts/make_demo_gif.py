"""Render docs/demo.gif from the real output of tidy.

The commands below really run on a temporary folder; only the terminal look is drawn.

    pip install pillow
    python scripts/make_demo_gif.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FILES = ["vacation.jpg", "resume.pdf", "birthday.mp4", "podcast.mp3",
         "Screenshot 2026-12-01.png", "homework.py", "photos.zip", "notes.txt"]
COMMANDS = ["tidy Downloads --dry-run", "tidy Downloads", "tidy Downloads --undo"]

COLS, ROWS = 100, 22
FONT_SIZE, PAD = 15, 16
BG, FG = (30, 32, 40), (220, 223, 228)
GREEN, YELLOW, DIM, PROMPT = (126, 214, 133), (240, 200, 102), (130, 135, 150), (97, 175, 239)
FONT_CANDIDATES = ["DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                   "Menlo.ttc", "consola.ttf"]


def load_font() -> ImageFont.FreeTypeFont:
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, FONT_SIZE)
        except OSError:
            continue
    sys.exit("No monospace font found; edit FONT_CANDIDATES.")


def run(command: str, cwd: Path) -> list[str]:
    args = command.split()[1:]
    env = dict(os.environ, NO_COLOR="1")
    result = subprocess.run([sys.executable, "-m", "tidyfolder", *args], cwd=cwd, env=env,
                            capture_output=True, text=True, check=True)
    return result.stdout.rstrip("\n").split("\n")


def colour_line(line: str) -> list[tuple[str, tuple[int, int, int]]]:
    """Split a line into coloured pieces, like tidy's own terminal colours."""
    if line.startswith("$ "):
        return [("$ ", PROMPT), (line[2:], FG)]
    if "  ->  " in line:
        left, right = line.split("  ->  ", 1)
        return [(left, FG), ("  ->  ", DIM), (right, GREEN)]
    if line.startswith(("with: tidy --undo", "tidy --undo")):
        return [(line, DIM)]
    if line.startswith("Dry run"):
        return [(line, YELLOW)]
    if " Undo with:" in line:
        head, tail = line.split(" Undo with:", 1)
        return [(head, FG), (" Undo with:" + tail, DIM)]
    return [(line, FG)]


class Terminal:
    def __init__(self, font: ImageFont.FreeTypeFont) -> None:
        self.font = font
        left, top, right, bottom = font.getbbox("M")
        self.cw, self.ch = font.getlength("M"), int((bottom - top) * 1.55)
        self.size = (int(self.cw * COLS) + 2 * PAD, self.ch * ROWS + 2 * PAD)
        self.lines: list[str] = []
        self.frames: list[Image.Image] = []
        self.durations: list[int] = []

    def snap(self, ms: int, cursor: bool = False) -> None:
        image = Image.new("RGB", self.size, BG)
        draw = ImageDraw.Draw(image)
        visible = self.lines[-ROWS:]
        for row, line in enumerate(visible):
            x, y = PAD, PAD + row * self.ch
            for text, colour in colour_line(line):
                draw.text((x, y), text, font=self.font, fill=colour)
                x += self.font.getlength(text)
            if cursor and row == len(visible) - 1:
                draw.rectangle([x + 2, y + 2, x + self.cw, y + self.ch - 4], fill=FG)
        self.frames.append(image)
        self.durations.append(ms)

    def type_command(self, command: str) -> None:
        self.lines.append("$ ")
        self.snap(700, cursor=True)
        for i in range(0, len(command), 2):
            self.lines[-1] = "$ " + command[: i + 2]
            self.snap(70, cursor=True)
        self.snap(400, cursor=True)

    def show_output(self, output: list[str]) -> None:
        for line in output:
            for part in textwrap.wrap(line, COLS) or [""]:
                self.lines.append(part)
                self.snap(60)
        self.durations[-1] = 2200


def main() -> None:
    term = Terminal(load_font())
    with tempfile.TemporaryDirectory() as tmp:
        downloads = Path(tmp) / "Downloads"
        downloads.mkdir()
        for name in FILES:
            (downloads / name).write_text("demo\n")
        for command in COMMANDS:
            term.type_command(command)
            term.show_output(run(command, Path(tmp)))
            term.lines.append("")
    term.snap(1500)

    out = Path(__file__).resolve().parent.parent / "docs" / "demo.gif"
    out.parent.mkdir(exist_ok=True)
    frames = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=32) for f in term.frames]
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=term.durations,
                   loop=0, optimize=True)
    print(f"Wrote {out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
