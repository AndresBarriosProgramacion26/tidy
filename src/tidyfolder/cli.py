"""Command-line entry point: `tidy FOLDER [--dry-run] [--undo]`."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from tidyfolder import __version__, history
from tidyfolder.organizer import apply_moves, plan_moves
from tidyfolder.output import Painter, color_wanted

CONFIRM_OVER = 20  # ask before moving more files than this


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
    parser.add_argument("-y", "--yes", action="store_true",
                        help=f"don't ask for confirmation, even for more than {CONFIRM_OVER} files")
    parser.add_argument("--include-hidden", action="store_true",
                        help="also move hidden files (names starting with '.')")
    parser.add_argument("--no-color", action="store_true", help="plain output without colours")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _summary(moves) -> str:
    counts = Counter(move.destination.parent.name for move in moves)
    return ", ".join(f"{name}: {n}" for name, n in sorted(counts.items()))


def _arrow(paint: Painter, left: str, right: str) -> str:
    return f"{left}  {paint('->', 'dim')}  {paint(right, 'green')}"


def ask_yes_no(question: str) -> bool | None:
    """Ask on the terminal. Returns None when nobody can answer (not a terminal)."""
    if not sys.stdin.isatty():
        return None
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def run_undo(folder: Path, dry_run: bool, paint: Painter) -> int:
    plan = history.plan_undo(folder)
    if plan.time is None:
        print("Nothing to undo.")
        return 0
    for path in plan.missing:
        print(paint(f"skipped (no longer there): {path.relative_to(folder)}", "yellow"))
    for move in plan.moves:
        print(_arrow(paint, str(move.source.relative_to(folder)),
                     str(move.destination.relative_to(folder))))
    if dry_run:
        print(paint(f"\nDry run: {len(plan.moves)} file(s) from the run of {plan.time} "
                    "would be put back. Nothing was changed.", "yellow"))
        return 0
    history.apply_undo(folder, plan)
    print(paint(f"\nPut back {len(plan.moves)} file(s) from the run of {plan.time}.", "bold"))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    folder = args.folder.expanduser()
    paint = Painter(color_wanted(sys.stdout, args.no_color))
    paint_err = Painter(color_wanted(sys.stderr, args.no_color))

    def fail(message: str, code: int) -> int:
        print(paint_err(f"tidy: {message}", "red"), file=sys.stderr)
        return code

    if not folder.is_dir():
        return fail(f"Not a folder: {folder}", 2)

    try:
        if args.undo:
            return run_undo(folder, args.dry_run, paint)
    except history.HistoryError as exc:
        return fail(str(exc), 1)

    moves = plan_moves(folder, include_hidden=args.include_hidden)
    if not moves:
        print("Nothing to tidy.")
        return 0

    for move in moves:
        print(_arrow(paint, move.source.name, str(move.destination.relative_to(folder))))

    if args.dry_run:
        print(paint(f"\nDry run: {len(moves)} file(s) would be moved ({_summary(moves)}). "
                    "Nothing was changed.", "yellow"))
        return 0

    if len(moves) > CONFIRM_OVER and not args.yes:
        answer = ask_yes_no(f"\nMove these {len(moves)} files?")
        if answer is None:
            return fail(f"{len(moves)} files would be moved. Run again with --yes to confirm, "
                        "or --dry-run to preview.", 1)
        if not answer:
            print("Cancelled. Nothing was changed.")
            return 1

    with history.recording(folder) as done:
        apply_moves(moves, done)
    print(paint(f"\nMoved {len(moves)} file(s) ({_summary(moves)}).", "bold")
          + paint(f" Undo with: tidy --undo {folder}", "dim"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
