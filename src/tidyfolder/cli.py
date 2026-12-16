"""Command-line entry point: `tidy FOLDER [--dry-run] [--undo]`."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from tidyfolder import __version__, history
from tidyfolder.organizer import apply_moves, plan_moves


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Sort the files in a folder into category subfolders (Images, Documents, ...).",
    )
    parser.add_argument("folder", type=Path, help="the folder to tidy, e.g. ~/Downloads")
    parser.add_argument("-n", "--dry-run", action="store_true",
                        help="show what would be moved without moving anything")
    parser.add_argument("-u", "--undo", action="store_true",
                        help="put back the files moved by the last run in FOLDER")
    parser.add_argument("--include-hidden", action="store_true",
                        help="also move hidden files (names starting with '.')")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _summary(moves) -> str:
    counts = Counter(move.destination.parent.name for move in moves)
    return ", ".join(f"{name}: {n}" for name, n in sorted(counts.items()))


def run_undo(folder: Path, dry_run: bool) -> int:
    plan = history.plan_undo(folder)
    if plan.time is None:
        print("Nothing to undo.")
        return 0
    for path in plan.missing:
        print(f"skipped (no longer there): {path.relative_to(folder)}")
    for move in plan.moves:
        print(f"{move.source.relative_to(folder)}  ->  {move.destination.relative_to(folder)}")
    if dry_run:
        print(f"\nDry run: {len(plan.moves)} file(s) from the run of {plan.time} "
              "would be put back. Nothing was changed.")
        return 0
    history.apply_undo(folder, plan)
    print(f"\nPut back {len(plan.moves)} file(s) from the run of {plan.time}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    folder = args.folder.expanduser()

    if not folder.is_dir():
        print(f"tidy: Not a folder: {folder}", file=sys.stderr)
        return 2

    try:
        if args.undo:
            return run_undo(folder, args.dry_run)
    except history.HistoryError as exc:
        print(f"tidy: {exc}", file=sys.stderr)
        return 1

    moves = plan_moves(folder, include_hidden=args.include_hidden)
    if not moves:
        print("Nothing to tidy.")
        return 0

    for move in moves:
        print(f"{move.source.name}  ->  {move.destination.relative_to(folder)}")

    if args.dry_run:
        print(f"\nDry run: {len(moves)} file(s) would be moved ({_summary(moves)}). "
              "Nothing was changed.")
        return 0

    with history.recording(folder) as done:
        apply_moves(moves, done)
    print(f"\nMoved {len(moves)} file(s) ({_summary(moves)}). Undo with: tidy --undo {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
