"""Command-line entry point: `tidy FOLDER [--dry-run]`."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from tidyfolder import __version__
from tidyfolder.organizer import apply_moves, plan_moves


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Sort the files in a folder into category subfolders (Images, Documents, ...).",
    )
    parser.add_argument("folder", type=Path, help="the folder to tidy, e.g. ~/Downloads")
    parser.add_argument("-n", "--dry-run", action="store_true",
                        help="show what would be moved without moving anything")
    parser.add_argument("--include-hidden", action="store_true",
                        help="also move hidden files (names starting with '.')")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    folder = args.folder.expanduser()

    try:
        moves = plan_moves(folder, include_hidden=args.include_hidden)
    except NotADirectoryError as exc:
        print(f"tidy: {exc}", file=sys.stderr)
        return 2

    if not moves:
        print("Nothing to tidy.")
        return 0

    for move in moves:
        print(f"{move.source.name}  ->  {move.destination.relative_to(folder)}")

    counts = Counter(move.destination.parent.name for move in moves)
    summary = ", ".join(f"{name}: {n}" for name, n in sorted(counts.items()))

    if args.dry_run:
        print(f"\nDry run: {len(moves)} file(s) would be moved ({summary}). Nothing was changed.")
        return 0

    apply_moves(moves)
    print(f"\nMoved {len(moves)} file(s) ({summary}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
