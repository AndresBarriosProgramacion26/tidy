"""Remember what each run moved, so that the last run can be undone.

The history lives in a small JSON file inside the tidied folder, so it travels with
the folder. Paths are stored relative to that folder.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tidyfolder.organizer import Move

HISTORY_FILE = ".tidy-history.json"
MAX_RUNS = 50


class HistoryError(Exception):
    """The history file exists but cannot be read."""


def _history_path(folder: Path) -> Path:
    return Path(folder) / HISTORY_FILE


def load_runs(folder: Path) -> list[dict]:
    path = _history_path(folder)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        runs = data["runs"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HistoryError(f"Could not read {path}: {exc}") from exc
    return runs


def save_runs(folder: Path, runs: list[dict]) -> None:
    path = _history_path(folder)
    if not runs:
        path.unlink(missing_ok=True)
        return
    tmp = path.with_name(path.name + ".new")
    tmp.write_text(json.dumps({"runs": runs[-MAX_RUNS:]}, indent=1), encoding="utf-8")
    tmp.replace(path)


@contextmanager
def recording(folder: Path) -> Iterator[list[Move]]:
    """Collect finished moves and save them as one run when the block ends, even on error."""
    folder = Path(folder)
    done: list[Move] = []
    try:
        yield done
    finally:
        if done:
            try:
                runs = load_runs(folder)
            except HistoryError:
                runs = []  # a broken history file is replaced rather than blocking tidying
            runs.append(
                {
                    "time": datetime.now().isoformat(timespec="seconds"),
                    "moves": [
                        [m.source.relative_to(folder).as_posix(),
                         m.destination.relative_to(folder).as_posix()]
                        for m in done
                    ],
                }
            )
            save_runs(folder, runs)


@dataclass
class UndoPlan:
    time: str | None = None
    moves: list[Move] = field(default_factory=list)
    missing: list[Path] = field(default_factory=list)  # files that are no longer there


def plan_undo(folder: Path) -> UndoPlan:
    """Work out how to put back the files of the last run. Touches nothing."""
    from tidyfolder.organizer import Move, unique_destination

    folder = Path(folder)
    runs = load_runs(folder)
    if not runs:
        return UndoPlan()
    last = runs[-1]
    plan = UndoPlan(time=last.get("time"))
    taken: set[Path] = set()
    for source_rel, dest_rel in reversed(last["moves"]):
        current = folder / dest_rel
        if not current.is_file():
            plan.missing.append(current)
            continue
        target = unique_destination(folder / source_rel, taken)
        taken.add(target)
        plan.moves.append(Move(current, target))
    return plan


def apply_undo(folder: Path, plan: UndoPlan) -> None:
    """Move the files back, remove folders that are now empty, and forget the run."""
    from tidyfolder.organizer import apply_moves

    folder = Path(folder).resolve()
    apply_moves(plan.moves)
    emptied = {m.source.parent.resolve() for m in plan.moves}
    for directory in sorted(emptied, key=lambda p: len(p.parts), reverse=True):
        while directory != folder and folder in directory.parents:
            try:
                directory.rmdir()  # only succeeds when empty
            except OSError:
                break
            directory = directory.parent
    runs = load_runs(folder)
    save_runs(folder, runs[:-1])
