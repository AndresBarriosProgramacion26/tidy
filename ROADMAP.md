# Roadmap

Each item will become a GitHub issue, and each lands as its own small pull request with tests.

## v0.1 — first working version (done)
- [x] Sort files into Images, Documents, Videos, Audio, Archives, Code, Installers, Other
- [x] `--dry-run` preview that changes nothing
- [x] Name clashes get a number instead of overwriting (`photo (1).jpg`)
- [x] Leave subfolders and hidden files alone
- [x] Tests and GitHub Actions on Linux, macOS and Windows
- [x] Sandbox script to try it safely

## v0.2 — safety
- [ ] `tidy --undo`: record every move in a log file and reverse the last run
- [ ] Ask for confirmation before moving more than N files (`--yes` to skip)
- [ ] Coloured, readable output

## v0.3 — your own rules
- [ ] Config file (`~/.config/tidy/config.toml`) to rename or add categories
- [ ] Custom rules: by name pattern (`Screenshot*` → Screenshots), by size, by date
- [ ] `--by-date` mode: sort into `2026/12/` folders
- [ ] `--recursive` to tidy subfolders too

## v1.0 — release
- [ ] Publish on PyPI (`pip install tidy-folder`)
- [ ] Release notes and a CHANGELOG
- [ ] `--watch` mode that tidies new files as they arrive
- [ ] Demo GIF in the README
