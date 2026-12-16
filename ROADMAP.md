# Roadmap

Each item is tracked as a [GitHub issue](https://github.com/Ysk-777/tidy/issues), grouped
into milestones, and lands as its own small commit with tests.

## v0.1 — first working version ✅
- [x] Sort files into Images, Documents, Videos, Audio, Archives, Code, Installers, Other
- [x] `--dry-run` preview that changes nothing
- [x] Name clashes get a number instead of overwriting (`photo (1).jpg`)
- [x] Leave subfolders and hidden files alone
- [x] Tests and GitHub Actions on Linux, macOS and Windows
- [x] Sandbox script to try it safely

## v0.2 — safety ✅
- [x] `tidy --undo`: every move is recorded, and the last run can be reversed (#1)
- [x] Ask for confirmation before moving more than 20 files, `--yes` to skip (#2)
- [x] Coloured, readable output (#3)

## v0.3 — your own rules ✅
- [x] Config file (`~/.config/tidy/config.toml`) to rename or add categories (#4)
- [x] Custom rules by name pattern, extension, size and age (#5)
- [x] `--by-date` mode: sort into `2026/12/` folders (#6)
- [x] `--recursive` to tidy subfolders too (#7)

## v1.0 — release
- [x] `--watch` mode that tidies new files as they arrive (#8)
- [x] CHANGELOG (#9)
- [x] Demo GIF in the README (#11)
- [x] Release workflow with PyPI trusted publishing (#10)
- [ ] First release on PyPI (`pip install tidy-folder`) (#10)

## Ideas for later
- [ ] Find duplicate files (same content) and offer to keep only one
- [ ] `tidy stats`: show what a folder is made of before tidying
- [ ] Start `--watch` automatically at login (systemd, launchd, Windows Task Scheduler)
- [ ] Undo more than one run back (`--undo 3`)
- [ ] Translations of the messages
