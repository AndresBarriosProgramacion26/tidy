"""Command-line entry point: `tidy FOLDER [--dry-run] [--undo]`."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from tidyfolder import __version__, history
from tidyfolder.config import DEFAULT_CONFIRM_OVER, ConfigError, load_config, write_example_config
from tidyfolder.organizer import apply_moves, plan_moves
from tidyfolder.output import Painter, color_wanted, format_size
from tidyfolder.stats import folder_stats
from tidyfolder.watch import watch

CONFIRM_OVER = DEFAULT_CONFIRM_OVER  # ask before moving more files than this (configurable)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Sort the files in a folder into category subfolders (Images, Documents, ...).",
    )
    parser.add_argument("folder", type=Path, nargs="?",
                        help="the folder to tidy, e.g. ~/Downloads")
    parser.add_argument("-n", "--dry-run", action="store_true",
                        help="show what would be moved without moving anything")
    parser.add_argument("-u", "--undo", action="store_true",
                        help="put back the files moved by the last run in FOLDER")
    parser.add_argument("-y", "--yes", action="store_true",
                        help="don't ask for confirmation before moving many files")
    parser.add_argument("-d", "--by-date", action="store_true", default=None,
                        help="sort into Year/Month folders by modification date instead of by type")
    parser.add_argument("-r", "--recursive", action="store_true", default=None,
                        help="also collect files from subfolders (hidden folders and tidy's own "
                             "folders are skipped; emptied subfolders are left in place)")
    parser.add_argument("--include-hidden", action="store_true",
                        help="also move hidden files (names starting with '.')")
    parser.add_argument("--no-color", action="store_true", help="plain output without colours")
    parser.add_argument("-s", "--stats", action="store_true",
                        help="show what FOLDER is made of (files and space per category); "
                             "moves nothing")
    parser.add_argument("--json", action="store_true",
                        help="with --stats, print machine-readable JSON")
    parser.add_argument("-w", "--watch", action="store_true",
                        help="keep running and tidy new files as they arrive (Ctrl+C to stop)")
    parser.add_argument("--interval", type=float, default=5.0, metavar="SECONDS",
                        help="with --watch, how often to look for new files (default: 5)")
    parser.add_argument("-c", "--config", type=Path, metavar="PATH",
                        help="use this config file instead of the default one")
    parser.add_argument("--init-config", action="store_true",
                        help="write an example config file to edit, then exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _summary(moves, folder: Path) -> str:
    counts = Counter(move.destination.parent.relative_to(folder).as_posix() for move in moves)
    return ", ".join(f"{name}: {n}" for name, n in sorted(counts.items()))


def _arrow(paint: Painter, left: str, right: str, width: int = 0) -> str:
    return f"{left.ljust(width)}  {paint('->', 'dim')}  {paint(right, 'green')}"


def _print_moves(paint: Painter, moves, folder: Path) -> None:
    pairs = [(m.source.relative_to(folder).as_posix(), m.destination.relative_to(folder).as_posix())
             for m in moves]
    width = min(max((len(left) for left, _ in pairs), default=0), 40)
    for left, right in pairs:
        print(_arrow(paint, left, right, width))


def _when(iso_time: str) -> str:
    return iso_time.replace("T", " ")[:16]


def ask_yes_no(question: str) -> bool | None:
    """Ask on the terminal. Returns None when nobody can answer (not a terminal)."""
    if not sys.stdin.isatty():
        return None
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def confirm_big_run(moves, config, args, fail) -> int | None:
    """Ask before a big run. Returns an exit code to stop with, or None to go ahead."""
    if not config.confirm_over or len(moves) <= config.confirm_over or args.yes:
        return None
    answer = ask_yes_no(f"\nMove these {len(moves)} files?")
    if answer is None:
        return fail(f"{len(moves)} files would be moved. Run again with --yes to confirm, "
                    "or --dry-run to preview.", 1)
    if not answer:
        print("Cancelled. Nothing was changed.")
        return 1
    return None


def run_watch(folder: Path, config, args, moves, paint: Painter, fail) -> int:
    if moves:
        print(f"{len(moves)} file(s) are already waiting to be tidied.")
        refused = confirm_big_run(moves, config, args, fail)
        if refused is not None:
            return refused
    print(paint(f"Watching {folder} for new files. Press Ctrl+C to stop.", "bold"))

    moved = 0

    def on_moved(done) -> None:
        nonlocal moved
        moved += len(done)
        stamp = paint(time.strftime("[%H:%M:%S]"), "dim")
        for move in done:
            print(f"{stamp} " + _arrow(paint, move.source.relative_to(folder).as_posix(),
                                       move.destination.relative_to(folder).as_posix()),
                  flush=True)

    def on_error(exc: OSError) -> None:
        print(paint(f"tidy: {exc} (will try again)", "yellow"), file=sys.stderr, flush=True)

    try:
        watch(folder, config, interval=args.interval,
                      include_hidden=args.include_hidden, recursive=args.recursive,
                      by_date=args.by_date, on_moved=on_moved, on_error=on_error)
    except KeyboardInterrupt:
        pass
    print(paint(f"\nStopped watching. Moved {moved} file(s).", "bold")
          + (paint(f" Undo the latest batch with: tidy --undo {folder}", "dim") if moved else ""))
    return 0


def run_stats(folder: Path, config, args, paint: Painter) -> int:
    stats = folder_stats(folder, config, include_hidden=args.include_hidden)
    if args.json:
        print(json.dumps(stats.to_dict(folder), indent=2))
        return 0
    if not stats.files:
        print("No files here.")
        return 0
    width = max(len("Category"), *(len(c.name) for c in stats.categories))
    print(paint(f"{'Category'.ljust(width)}  {'Files':>7}  {'Size':>10}  {'Share':>6}", "bold"))
    for c in stats.categories:
        share = 100 * c.size / stats.size if stats.size else 0
        print(f"{c.name.ljust(width)}  {c.files:>7}  {format_size(c.size):>10}  {share:>5.0f}%")
    print(paint(f"{'Total'.ljust(width)}  {stats.files:>7}  {format_size(stats.size):>10}",
                "bold"))
    print(paint("\nLargest files", "bold"))
    for path, size in stats.largest:
        print(f"  {format_size(size):>10}  {path.relative_to(folder).as_posix()}")
    print(paint("\nOldest files", "bold"))
    for path, mtime in stats.oldest:
        print(f"  {time.strftime('%Y-%m-%d', time.localtime(mtime)):>10}  "
              f"{path.relative_to(folder).as_posix()}")
    return 0


def run_undo(folder: Path, dry_run: bool, paint: Painter) -> int:
    plan = history.plan_undo(folder)
    if plan.time is None:
        print("Nothing to undo.")
        return 0
    for path in plan.missing:
        print(paint(f"skipped (no longer there): {path.relative_to(folder)}", "yellow"))
    _print_moves(paint, plan.moves, folder)
    if dry_run:
        print(paint(f"\nDry run: {len(plan.moves)} file(s) from the run of {_when(plan.time)} "
                    "would be put back. Nothing was changed.", "yellow"))
        return 0
    history.apply_undo(folder, plan)
    print(paint(f"\nPut back {len(plan.moves)} file(s) from the run of {_when(plan.time)}.",
                "bold"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    paint = Painter(color_wanted(sys.stdout, args.no_color))
    paint_err = Painter(color_wanted(sys.stderr, args.no_color))

    def fail(message: str, code: int) -> int:
        print(paint_err(f"tidy: {message}", "red"), file=sys.stderr)
        return code

    try:
        if args.init_config:
            path = write_example_config(args.config)
            print(f"Wrote an example config to {path}. Edit it to make your own rules.")
            return 0
        config = load_config(args.config)
    except ConfigError as exc:
        return fail(str(exc), 2)

    if args.folder is None:
        parser.error("the following arguments are required: folder")
    folder = args.folder.expanduser()
    if not folder.is_dir():
        return fail(f"Not a folder: {folder}", 2)

    if args.watch and (args.undo or args.dry_run):
        return fail("--watch cannot be combined with --undo or --dry-run", 2)
    if args.json and not args.stats:
        return fail("--json only works with --stats", 2)
    if args.stats:
        return run_stats(folder, config, args, paint)
    if args.interval <= 0:
        return fail("--interval must be more than 0 seconds", 2)

    try:
        if args.undo:
            return run_undo(folder, args.dry_run, paint)
    except history.HistoryError as exc:
        return fail(str(exc), 1)

    moves = plan_moves(folder, config, include_hidden=args.include_hidden,
                       recursive=args.recursive, by_date=args.by_date)

    if args.watch:
        return run_watch(folder, config, args, moves, paint, fail)

    if not moves:
        print("Nothing to tidy.")
        return 0

    _print_moves(paint, moves, folder)

    if args.dry_run:
        print(paint(f"\nDry run: {len(moves)} file(s) would be moved ({_summary(moves, folder)}). "
                    "Nothing was changed.", "yellow"))
        return 0

    refused = confirm_big_run(moves, config, args, fail)
    if refused is not None:
        return refused

    with history.recording(folder) as done:
        apply_moves(moves, done)
    print(paint(f"\nMoved {len(moves)} file(s) ({_summary(moves, folder)}).", "bold")
          + paint(f" Undo with: tidy --undo {folder}", "dim"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
