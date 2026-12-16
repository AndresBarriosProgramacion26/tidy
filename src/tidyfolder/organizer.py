"""Plan and apply moves that sort a folder's files into category subfolders."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from tidyfolder.config import Config
from tidyfolder.history import HISTORY_FILE


@dataclass(frozen=True)
class Move:
    source: Path
    destination: Path


def unique_destination(dest: Path, taken: set[Path]) -> Path:
    """Return dest, or 'name (1).ext', 'name (2).ext'... if it already exists or is planned."""
    if not dest.exists() and dest not in taken:
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists() and candidate not in taken:
            return candidate
        counter += 1


def plan_moves(folder: Path, config: Config | None = None, include_hidden: bool = False,
               now: float | None = None) -> list[Move]:
    """Work out where every file directly inside `folder` should go. Touches nothing.

    Subfolders are left alone, and so are ignored files, and hidden files unless
    include_hidden is True (here or in the config).
    """
    config = config or Config()
    include_hidden = include_hidden or config.include_hidden
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    moves: list[Move] = []
    taken: set[Path] = set()
    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.is_symlink() or entry.name == HISTORY_FILE:
            continue
        if entry.name.startswith(".") and not include_hidden:
            continue
        if config.is_ignored(entry.name):
            continue
        target = PurePosixPath(config.folder_for(entry, now=now))
        dest = unique_destination(folder.joinpath(*target.parts, entry.name), taken)
        taken.add(dest)
        moves.append(Move(entry, dest))
    return moves


def apply_moves(moves: list[Move], done: list[Move] | None = None) -> None:
    """Carry out the planned moves, creating folders as needed.

    Each finished move is appended to `done`, so a caller can record what happened
    even if a later move fails.
    """
    for move in moves:
        move.destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(move.source), str(move.destination))
        if done is not None:
            done.append(move)
