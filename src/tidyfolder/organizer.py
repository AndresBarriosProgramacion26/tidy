"""Plan and apply moves that sort a folder's files into category subfolders."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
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


def _candidates(folder: Path, config: Config, include_hidden: bool, recursive: bool,
                by_date: bool, top: bool = True) -> Iterator[Path]:
    """Yield the files that may be moved, in a stable order."""
    for entry in sorted(folder.iterdir()):
        if entry.is_symlink() or entry.name == HISTORY_FILE:
            continue
        hidden = entry.name.startswith(".")
        if entry.is_dir():
            # Hidden folders (.git, ...) are never entered, nor are tidy's own folders.
            if not recursive or hidden or config.is_ignored(entry.name):
                continue
            if top and config.is_managed_folder(entry.name, by_date):
                continue
            yield from _candidates(entry, config, include_hidden, recursive, by_date, top=False)
        elif entry.is_file():
            if hidden and not include_hidden:
                continue
            if config.is_ignored(entry.name):
                continue
            yield entry


def walk_files(folder: Path, include_hidden: bool = False,
               skip_top: set[str] | None = None) -> Iterator[Path]:
    """Yield every file under `folder`, for reports such as stats and duplicates.

    Hidden folders, symlinks and tidy's history file are skipped, and so are hidden
    files unless include_hidden is True, and top-level folders named in skip_top.
    """
    skip_top = {name.lower() for name in (skip_top or set())}
    stack = [(Path(folder), True)]
    while stack:
        directory, top = stack.pop()
        for entry in sorted(directory.iterdir()):
            if entry.is_symlink() or entry.name == HISTORY_FILE:
                continue
            hidden = entry.name.startswith(".")
            if entry.is_dir():
                if not hidden and not (top and entry.name.lower() in skip_top):
                    stack.append((entry, False))
            elif entry.is_file() and (include_hidden or not hidden):
                yield entry


def plan_moves(folder: Path, config: Config | None = None, include_hidden: bool = False,
               recursive: bool | None = None, by_date: bool | None = None,
               now: float | None = None) -> list[Move]:
    """Work out where every file in `folder` should go. Touches nothing.

    Only files directly inside `folder` are considered, unless recursive is True.
    Ignored files are skipped, and hidden ones unless include_hidden is True.
    Options left as None (or False) fall back to the config.
    """
    config = config or Config()
    include_hidden = include_hidden or config.include_hidden
    recursive = config.recursive if recursive is None else recursive
    by_date = config.by_date if by_date is None else by_date
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    moves: list[Move] = []
    taken: set[Path] = set()
    for entry in _candidates(folder, config, include_hidden, recursive, by_date):
        target = PurePosixPath(config.folder_for(entry, now=now, by_date=by_date))
        dest = folder.joinpath(*target.parts, entry.name)
        if dest == entry:
            continue  # already where it belongs
        dest = unique_destination(dest, taken)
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
