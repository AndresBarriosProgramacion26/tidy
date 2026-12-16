"""Watch mode: keep tidying a folder as new files arrive.

Uses plain polling (no extra dependencies). A file is only moved once its size and
modification time have stayed the same between two checks, so downloads that are
still being written are left alone.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from tidyfolder import history
from tidyfolder.config import Config
from tidyfolder.organizer import Move, apply_moves, plan_moves

Signature = tuple[int, int]


def _signature(path: Path) -> Signature | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return (stat.st_size, stat.st_mtime_ns)


def watch(
    folder: Path,
    config: Config,
    *,
    interval: float = 5.0,
    include_hidden: bool = False,
    recursive: bool | None = None,
    by_date: bool | None = None,
    on_moved: Callable[[list[Move]], None] = lambda moves: None,
    on_error: Callable[[OSError], None] = lambda exc: None,
    max_polls: int | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Poll `folder` every `interval` seconds and tidy files that have stopped changing.

    Each batch is recorded in the history, so `tidy --undo` reverses the latest batch.
    Runs until interrupted (or for `max_polls` checks, for tests). Returns how many
    files were moved.
    """
    folder = Path(folder)
    previous: dict[Path, Signature] = {}
    moved = 0
    polls = 0
    while True:
        moves = plan_moves(folder, config, include_hidden=include_hidden,
                           recursive=recursive, by_date=by_date)
        current: dict[Path, Signature] = {}
        ready: list[Move] = []
        for move in moves:
            signature = _signature(move.source)
            if signature is None:
                continue
            current[move.source] = signature
            if previous.get(move.source) == signature:
                ready.append(move)

        if ready:
            with history.recording(folder) as done:
                try:
                    apply_moves(ready, done)
                except OSError as exc:  # e.g. a file vanished or is locked; retry next time
                    on_error(exc)
            if done:
                on_moved(list(done))
                moved += len(done)
            for move in done:
                current.pop(move.source, None)

        previous = current
        polls += 1
        if max_polls is not None and polls >= max_polls:
            return moved
        sleep(interval)
