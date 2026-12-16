"""`tidy --stats`: what a folder is made of, before (or after) tidying."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from tidyfolder.config import Config
from tidyfolder.organizer import walk_files


@dataclass
class CategoryStats:
    name: str
    files: int = 0
    size: int = 0


@dataclass
class FolderStats:
    files: int = 0
    size: int = 0
    categories: list[CategoryStats] = field(default_factory=list)  # biggest first
    largest: list[tuple[Path, int]] = field(default_factory=list)
    oldest: list[tuple[Path, float]] = field(default_factory=list)

    def to_dict(self, folder: Path) -> dict:
        def rel(path: Path) -> str:
            return path.relative_to(folder).as_posix()

        return {
            "files": self.files,
            "size": self.size,
            "categories": [vars(c) for c in self.categories],
            "largest": [{"path": rel(p), "size": s} for p, s in self.largest],
            "oldest": [{"path": rel(p), "modified": datetime.fromtimestamp(t).isoformat()}
                       for p, t in self.oldest],
        }


def folder_stats(folder: Path, config: Config | None = None, include_hidden: bool = False,
                 top: int = 5) -> FolderStats:
    """Count every file under `folder` by the category (or rule folder) it belongs to."""
    config = config or Config()
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")
    result = FolderStats()
    categories: dict[str, CategoryStats] = {}
    sizes: list[tuple[int, str, Path]] = []
    ages: list[tuple[float, str, Path]] = []
    for path in walk_files(folder, include_hidden or config.include_hidden):
        if config.is_ignored(path.name):
            continue
        try:
            stat = path.stat()
        except OSError:
            continue  # vanished or unreadable; a report should not fail because of it
        name = config.folder_for(path, stat, by_date=False)
        bucket = categories.setdefault(name, CategoryStats(name))
        bucket.files += 1
        bucket.size += stat.st_size
        result.files += 1
        result.size += stat.st_size
        sizes.append((stat.st_size, str(path), path))
        ages.append((stat.st_mtime, str(path), path))
    result.categories = sorted(categories.values(), key=lambda c: (-c.size, c.name))
    result.largest = [(p, s) for s, _, p in heapq.nlargest(top, sizes)]
    result.oldest = [(p, t) for t, _, p in heapq.nsmallest(top, ages)]
    return result
