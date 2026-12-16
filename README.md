# tidy

[![tests](https://github.com/Ysk-777/tidy/actions/workflows/tests.yml/badge.svg)](https://github.com/Ysk-777/tidy/actions/workflows/tests.yml)

**tidy** is a small command-line tool that sorts a messy folder (like your Downloads) into neat category folders: Images, Documents, Videos, Audio, Archives, Code, Installers and Other.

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
- Leaves subfolders and hidden files alone
- Works on Linux, macOS and Windows

## Built with

- Python 3.11+ (standard library only, no dependencies)
- pytest for tests
- GitHub Actions for continuous testing

## How to run

```bash
git clone https://github.com/Ysk-777/tidy.git
cd tidy
python -m pip install -e ".[dev]"

tidy ~/Downloads --dry-run   # preview
tidy ~/Downloads             # actually move the files
tidy ~/Downloads --undo      # changed your mind? put them back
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
```

## Options

| Option | What it does |
| --- | --- |
| `-n`, `--dry-run` | Show the plan, move nothing |
| `-u`, `--undo` | Put back the files moved by the last run (add `--dry-run` to preview) |
| `-y`, `--yes` | Don't ask before moving more than 20 files (needed in scripts) |
| `--include-hidden` | Also move files whose names start with `.` |
| `--no-color` | Plain output without colours |
| `--version` | Print the version |

## Roadmap

Undo, a config file, custom rules and a PyPI release are next. See [ROADMAP.md](ROADMAP.md).

## License

[MIT](LICENSE) © 2026 Hounaida Achour
