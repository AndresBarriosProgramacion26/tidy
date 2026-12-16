# Roadmap

tidy is a new tool, and it is still growing. Every planned item is a
[GitHub issue](https://github.com/Ysk-777/tidy/issues) with a checklist and a rough time
estimate, grouped into [milestones](https://github.com/Ysk-777/tidy/milestones).

## Done

- **v0.1** – sort by type, `--dry-run`, safe name clashes, tests on Linux, macOS and Windows
- **v0.2** – `--undo` (#1), confirmation before big runs (#2), coloured output (#3)
- **v0.3** – config file (#4), custom rules (#5), `--by-date` (#6), `--recursive` (#7)
- **v1.0** – `--watch` (#8), CHANGELOG (#9), release workflow (#10), demo GIF (#11)

## Planned

About **39 hours** of work.

### Release (about 1 hour)
| Issue | What | Estimate |
| --- | --- | --- |
| #10 | First release on PyPI (`pip install tidy-folder`) | 1 h |

### v1.1 – know your folder (about 11 hours)
| Issue | What | Estimate |
| --- | --- | --- |
| #12 | `tidy stats`: what a folder is made of | 2 h |
| #13 | Find duplicate files | 5 h |
| #14 | Undo more than one run back, and show the history | 2 h |
| #15 | Stay fast on folders with 10,000+ files | 2 h |

### v1.2 – automation (about 11.5 hours)
| Issue | What | Estimate |
| --- | --- | --- |
| #16 | Scheduled cleanups (systemd, launchd, Task Scheduler) | 4 h |
| #17 | Plugin rules | 4 h |
| #18 | Install with pipx, Homebrew and winget | 2 h |
| #19 | Type checking and test coverage in CI | 1.5 h |

### v2.0 – for everyone (about 15.5 hours)
| Issue | What | Estimate |
| --- | --- | --- |
| #20 | Desktop app (Tkinter) | 8 h |
| #21 | Translations | 3 h |
| #22 | Documentation site | 3 h |
| #23 | Contributor guide and issue templates | 1.5 h |

Ideas and bug reports are welcome: [open an issue](https://github.com/Ysk-777/tidy/issues/new).
