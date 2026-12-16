# Changelog

All notable changes to tidy are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `--stats` shows the files and space per category, and the largest and oldest files, with `--json` output (#12).
- `.iso` files are sorted into Archives.

## [1.0.0] - 2026-12-16

### Added
- `--watch` keeps running and tidies new files as they arrive, waiting until downloads finish (#8).
- `--by-date` sorts into `Year/Month` folders by modification date (#6).
- `--recursive` also gathers files from subfolders, skipping hidden folders and tidy's own (#7).
- Config file (`~/.config/tidy/config.toml`, `--config`, `TIDY_CONFIG`) to change or add
  categories, rename `Other`, add ignore patterns and set default options (#4).
- Custom rules by name, extension, size and age, checked before the type categories (#5).
- `--init-config` writes a commented example config.
- `--undo` puts back the files of the last run; every run is recorded in
  `.tidy-history.json` inside the tidied folder (#1).
- Confirmation before moving more than 20 files, and `--yes` to skip it (#2).
- Coloured output on terminals, with `--no-color` and `NO_COLOR` support (#3).
- Demo GIF in the README, made from real output by `scripts/make_demo_gif.py` (#11).
- Release workflow that publishes to PyPI with trusted publishing (#10).

### Changed
- Python 3.11 or newer is required.
- Unfinished downloads (`.crdownload`, `.part`, ...) are always skipped.

## [0.1.0] - 2026-12-16

### Added
- Sort files into Images, Documents, Videos, Audio, Archives, Code, Installers and Other.
- `--dry-run` preview that changes nothing.
- Name clashes get a number instead of overwriting.
- Subfolders and hidden files are left alone.
- Tests on Linux, macOS and Windows, and a sandbox script.

[Unreleased]: https://github.com/Ysk-777/tidy/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Ysk-777/tidy/releases/tag/v1.0.0
[0.1.0]: https://github.com/Ysk-777/tidy/commit/91aba7d
