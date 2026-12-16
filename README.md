# tidy

[![tests](https://github.com/Ysk-777/tidy/actions/workflows/tests.yml/badge.svg)](https://github.com/Ysk-777/tidy/actions/workflows/tests.yml)

**tidy** is a small command-line tool that sorts a messy folder (like your Downloads) into neat category folders: Images, Documents, Videos, Audio, Archives, Code, Installers and Other.

![tidy previewing, sorting and undoing a Downloads folder](docs/demo.gif)

```
$ tidy ~/Downloads --dry-run
resume.pdf      ->  Documents/resume.pdf
vacation.jpg    ->  Images/vacation.jpg
birthday.mp4    ->  Videos/birthday.mp4

Dry run: 3 file(s) would be moved (Documents: 1, Images: 1, Videos: 1). Nothing was changed.
```

## Who it's for

Anyone whose Downloads or Desktop folder has turned into a pile of hundreds of random files, and who wants it sorted in one command without installing a heavy app.

## Features

- Sorts files by type into category subfolders
- `--dry-run` shows exactly what would move, without touching anything
- Never overwrites: a name clash becomes `photo (1).jpg`
- `--undo` puts back everything the last run moved
- Asks before moving more than 20 files at once
- Coloured output in the terminal (respects `NO_COLOR`)
- Your own categories and rules in a config file (by name, size or age)
- Skips unfinished downloads (`.crdownload`, `.part`, ...)
- `--by-date` sorts into `2026/12` folders instead of by type
- `--recursive` also gathers files from subfolders
- `--stats` shows what a folder is made of before you tidy it
- `--watch` keeps running and tidies new downloads as soon as they finish
- Leaves subfolders and hidden files alone
- Works on Linux, macOS and Windows

## Built with

- Python 3.11+ (standard library only, no dependencies)
- pytest for tests
- ruff for linting
- GitHub Actions for continuous testing and releases to PyPI

## How to run

Once the first release is on PyPI:

```bash
pip install tidy-folder
```

Or from the source:

```bash
git clone https://github.com/Ysk-777/tidy.git
cd tidy
python -m pip install -e ".[dev]"

tidy ~/Downloads --dry-run   # preview
tidy ~/Downloads             # actually move the files
tidy ~/Downloads --undo      # changed your mind? put them back
tidy ~/Downloads --watch     # keep tidying new downloads as they arrive
```

### Try it safely first

```bash
python scripts/make_sandbox.py     # creates a fake messy ./sandbox folder
tidy sandbox --dry-run
tidy sandbox
```

### Run the tests

```bash
python -m pytest
ruff check .
```

### Re-make the demo GIF

```bash
pip install pillow
python scripts/make_demo_gif.py
```

## Options

| Option | What it does |
| --- | --- |
| `-n`, `--dry-run` | Show the plan, move nothing |
| `-u`, `--undo` | Put back the files moved by the last run (add `--dry-run` to preview) |
| `-y`, `--yes` | Don't ask before moving more than 20 files (needed in scripts) |
| `-d`, `--by-date` | Sort into Year/Month folders by modification date instead of by type |
| `-r`, `--recursive` | Also collect files from subfolders (skips hidden folders such as `.git` and tidy's own folders) |
| `-s`, `--stats` | Show files and space per category, plus the largest and oldest files; moves nothing (`--json` for scripts) |
| `-w`, `--watch` | Keep running and tidy new files as they arrive (Ctrl+C to stop) |
| `--interval SECONDS` | With `--watch`, how often to check (default 5) |
| `--include-hidden` | Also move files whose names start with `.` |
| `-c`, `--config PATH` | Use this config file |
| `--init-config` | Write an example config file to edit |
| `--no-color` | Plain output without colours |
| `--version` | Print the version |

## Configuration

tidy works without any setup. To change how it sorts, create a config file:

```bash
tidy --init-config
```

This writes a commented example to `~/.config/tidy/config.toml` (on Windows, `%APPDATA%\tidy\config.toml`). You can also point to another file with `--config PATH` or the `TIDY_CONFIG` environment variable.

```toml
other = "Other"         # folder for files that match nothing
confirm_over = 20       # ask before moving more files than this (0 = never ask)
ignore = ["*.lnk"]      # extra name patterns to never touch
by_date = false         # same as --by-date
recursive = false       # same as --recursive

[categories]            # change or add categories
Ebooks = [".epub", ".mobi"]
Installers = []         # an empty list removes a category

[[rules]]               # rules are checked first, in order
folder = "Images/Screenshots"
name = ["Screenshot*", "Capture*"]

[[rules]]
folder = "Big files"
larger_than = "500MB"

[[rules]]
folder = "Old stuff"
older_than_days = 365
```

A rule can use `name` (patterns like `Screenshot*`, case-insensitive), `extension`, `larger_than`, `smaller_than`, `older_than_days` and `newer_than_days`. All of a rule's conditions must match, and the first matching rule wins. A typo in the file gives a clear error instead of being silently ignored.

## Roadmap

tidy is actively growing: duplicate detection, scheduled cleanups, plugin rules, a desktop app and translations are planned. See [ROADMAP.md](ROADMAP.md) for the plan, and [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## Releasing

1. Move the `Unreleased` notes in `CHANGELOG.md` under a new version, and bump `version` in `pyproject.toml` and `src/tidyfolder/__init__.py`.
2. On GitHub, draft a new release with a tag like `v1.0.1`, and paste the changelog notes.
3. Publishing the release runs `.github/workflows/release.yml`: it builds the package, attaches it to the release and uploads it to PyPI.

## License

[MIT](LICENSE) © 2026 Hounaida Achour
