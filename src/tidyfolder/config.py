"""Optional settings from a TOML file: categories, custom rules and default options.

The file is looked for in this order:
  1. the path given with --config
  2. the TIDY_CONFIG environment variable
  3. %APPDATA%\\tidy\\config.toml on Windows,
     $XDG_CONFIG_HOME/tidy/config.toml or ~/.config/tidy/config.toml elsewhere
Without a file, the built-in defaults are used.
"""

from __future__ import annotations

import fnmatch
import os
import re
import sys
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from tidyfolder.categories import CATEGORIES, OTHER

DEFAULT_CONFIRM_OVER = 20
# Downloads that are still in progress, and files the system keeps in every folder.
DEFAULT_IGNORE = ["*.crdownload", "*.part", "*.partial", "*.download", "*.tmp",
                  "desktop.ini", "Thumbs.db"]

TOP_LEVEL_KEYS = {"other", "ignore", "confirm_over", "include_hidden", "by_date", "recursive",
                  "categories", "rules"}
BOOL_KEYS = ("include_hidden", "by_date", "recursive")
RULE_KEYS = {"folder", "name", "extension", "larger_than", "smaller_than",
             "older_than_days", "newer_than_days"}

EXAMPLE_CONFIG = """\
# tidy configuration. Every setting is optional: delete what you don't need.
# Docs: https://github.com/Ysk-777/tidy#configuration

# Folder for files that match no category.
other = "Other"

# Ask before moving more than this many files (0 = never ask).
confirm_over = 20

# Extra name patterns to never touch (unfinished downloads are always skipped).
# With --recursive, matching folder names are skipped too, e.g. "node_modules".
ignore = ["*.lnk"]

# Also move hidden files (names starting with ".").
include_hidden = false

# Sort into Year/Month folders instead of by type (same as --by-date).
by_date = false

# Also collect files from subfolders (same as --recursive).
recursive = false

# Change a category's extensions, or add a new category.
# An extension listed here is taken out of every other category.
# An empty list removes a category.
[categories]
Ebooks = [".epub", ".mobi", ".azw3"]
Fonts = [".ttf", ".otf", ".woff", ".woff2"]

# Rules are checked first, in order. The first rule whose conditions ALL match wins.
# Conditions: name (glob, case-insensitive), extension, larger_than, smaller_than,
# older_than_days, newer_than_days. Sizes accept B, KB, MB, GB (1 MB = 1024 KB).
# "folder" may contain "/" to make subfolders.
[[rules]]
folder = "Images/Screenshots"
name = ["Screenshot*", "Screen Shot*", "Capture*"]

[[rules]]
folder = "Big files"
larger_than = "500MB"

[[rules]]
folder = "Old stuff"
older_than_days = 365
"""


class ConfigError(Exception):
    """The configuration file is missing (when asked for explicitly) or invalid."""


_SIZE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([kmgt]?i?b?)\s*$", re.IGNORECASE)
_UNITS = {"": 1, "b": 1, "k": 1024, "m": 1024**2, "g": 1024**3, "t": 1024**4}


def parse_size(value: int | str) -> int:
    """Turn 2048, "500KB", "1.5 GB" or "100MiB" into a number of bytes."""
    if isinstance(value, bool):
        raise ValueError(f"not a size: {value!r}")
    if isinstance(value, int):
        return value
    match = _SIZE_RE.match(str(value))
    if not match:
        raise ValueError(f"not a size: {value!r} (try something like \"100MB\")")
    number, unit = match.groups()
    return int(float(number) * _UNITS[unit[:1].lower()])


def _check_folder(name: object, where: str, allow_subfolders: bool) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ConfigError(f"{where}: folder name must be a non-empty string")
    parts = PurePosixPath(name).parts
    if name.startswith(("/", "\\")) or ":" in name or ".." in parts or "\\" in name:
        raise ConfigError(f"{where}: folder {name!r} must stay inside the tidied folder")
    if not allow_subfolders and len(parts) != 1:
        raise ConfigError(f"{where}: category {name!r} cannot contain '/'")
    return name


def _string_list(value: object, where: str) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    raise ConfigError(f"{where}: expected a string or a list of strings")


def _extensions(value: object, where: str) -> set[str]:
    return {e.lower() if e.startswith(".") else "." + e.lower()
            for e in _string_list(value, where)}


@dataclass
class Rule:
    folder: str
    names: list[str] = field(default_factory=list)
    extensions: set[str] = field(default_factory=set)
    larger_than: int | None = None
    smaller_than: int | None = None
    older_than_days: float | None = None
    newer_than_days: float | None = None

    @classmethod
    def from_dict(cls, data: object, where: str) -> Rule:
        if not isinstance(data, dict):
            raise ConfigError(f"{where}: expected a table")
        unknown = set(data) - RULE_KEYS
        if unknown:
            raise ConfigError(f"{where}: unknown setting {sorted(unknown)[0]!r}")
        if "folder" not in data:
            raise ConfigError(f"{where}: 'folder' is required")
        if len(data) == 1:
            raise ConfigError(f"{where}: a rule needs at least one condition")
        rule = cls(folder=_check_folder(data["folder"], where, allow_subfolders=True))
        try:
            if "name" in data:
                rule.names = [n.lower() for n in _string_list(data["name"], f"{where}.name")]
            if "extension" in data:
                rule.extensions = _extensions(data["extension"], f"{where}.extension")
            if "larger_than" in data:
                rule.larger_than = parse_size(data["larger_than"])
            if "smaller_than" in data:
                rule.smaller_than = parse_size(data["smaller_than"])
            for key in ("older_than_days", "newer_than_days"):
                if key in data:
                    value = data[key]
                    if isinstance(value, bool) or not isinstance(value, (int, float)):
                        raise ValueError(f"{key} must be a number")
                    setattr(rule, key, float(value))
        except ValueError as exc:
            raise ConfigError(f"{where}: {exc}") from exc
        return rule

    def matches(self, path: Path, stat: os.stat_result, now: float) -> bool:
        name = path.name.lower()
        if self.names and not any(fnmatch.fnmatchcase(name, p) for p in self.names):
            return False
        if self.extensions and not any(name.endswith(e) for e in self.extensions):
            return False
        if self.larger_than is not None and not stat.st_size > self.larger_than:
            return False
        if self.smaller_than is not None and not stat.st_size < self.smaller_than:
            return False
        age_days = (now - stat.st_mtime) / 86400
        if self.older_than_days is not None and not age_days > self.older_than_days:
            return False
        if self.newer_than_days is not None and not age_days < self.newer_than_days:
            return False
        return True


@dataclass
class Config:
    categories: dict[str, set[str]] = field(
        default_factory=lambda: {name: set(exts) for name, exts in CATEGORIES.items()})
    other: str = OTHER
    ignore: list[str] = field(default_factory=lambda: list(DEFAULT_IGNORE))
    rules: list[Rule] = field(default_factory=list)
    confirm_over: int = DEFAULT_CONFIRM_OVER
    include_hidden: bool = False
    by_date: bool = False
    recursive: bool = False
    source: Path | None = None  # the file this came from, if any

    def __post_init__(self) -> None:
        self._reindex()

    def _reindex(self) -> None:
        self._ext_map = {ext: name for name, exts in self.categories.items() for ext in exts}

    def category_for(self, path: Path) -> str:
        return self._ext_map.get(path.suffix.lower(), self.other)

    def is_ignored(self, name: str) -> bool:
        lowered = name.lower()
        return any(fnmatch.fnmatchcase(lowered, p.lower()) for p in self.ignore)

    def folder_for(self, path: Path, stat: os.stat_result | None = None,
                   now: float | None = None, by_date: bool | None = None) -> str:
        """The folder (relative, '/'-separated) that a file belongs in.

        Rules come first; then the year/month folder (by date) or the type category.
        """
        by_date = self.by_date if by_date is None else by_date
        if self.rules or by_date:
            stat = stat or path.stat()
        if self.rules:
            now = time.time() if now is None else now
            for rule in self.rules:
                if rule.matches(path, stat, now):
                    return rule.folder
        if by_date:
            modified = time.localtime(stat.st_mtime)
            return f"{modified.tm_year:04d}/{modified.tm_mon:02d}"
        return self.category_for(path)

    def is_managed_folder(self, name: str, by_date: bool | None = None) -> bool:
        """Whether a top-level folder is one that tidy itself sorts files into."""
        by_date = self.by_date if by_date is None else by_date
        lowered = name.lower()
        if by_date and len(name) == 4 and name.isdigit():
            return True
        names = set(self.categories) | {self.other}
        names |= {PurePosixPath(rule.folder).parts[0] for rule in self.rules}
        return lowered in {n.lower() for n in names}

    @classmethod
    def from_dict(cls, data: dict, source: Path | None = None) -> Config:
        where = str(source) if source else "config"
        unknown = set(data) - TOP_LEVEL_KEYS
        if unknown:
            raise ConfigError(f"{where}: unknown setting {sorted(unknown)[0]!r}")
        config = cls(source=source)

        categories = data.get("categories", {})
        if not isinstance(categories, dict):
            raise ConfigError(f"{where}: [categories] must be a table")
        for name, exts in categories.items():
            _check_folder(name, f"{where} [categories]", allow_subfolders=False)
            wanted = _extensions(exts, f"{where} [categories].{name}") if exts else set()
            for other_exts in config.categories.values():
                other_exts -= wanted
            config.categories[name] = wanted
        config.categories = {n: e for n, e in config.categories.items() if e}

        if "other" in data:
            config.other = _check_folder(data["other"], f"{where} other", allow_subfolders=False)
        if "ignore" in data:
            config.ignore += _string_list(data["ignore"], f"{where} ignore")
        if "confirm_over" in data:
            value = data["confirm_over"]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ConfigError(f"{where}: confirm_over must be a whole number, 0 or more")
            config.confirm_over = value
        for key in BOOL_KEYS:
            if key in data:
                if not isinstance(data[key], bool):
                    raise ConfigError(f"{where}: {key} must be true or false")
                setattr(config, key, data[key])

        rules = data.get("rules", [])
        if not isinstance(rules, list):
            raise ConfigError(f"{where}: rules must be written as [[rules]] tables")
        config.rules = [Rule.from_dict(r, f"{where} rule {i + 1}") for i, r in enumerate(rules)]
        config._reindex()
        return config


def default_config_path() -> Path:
    if os.environ.get("TIDY_CONFIG"):
        return Path(os.environ["TIDY_CONFIG"]).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "tidy" / "config.toml"


def load_config(path: Path | None = None) -> Config:
    """Load the config file. A path given explicitly must exist; the default one may not."""
    explicit = path is not None
    path = Path(path).expanduser() if explicit else default_config_path()
    if not path.exists():
        if explicit:
            raise ConfigError(f"Config file not found: {path}")
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"Could not read {path}: {exc}") from exc
    return Config.from_dict(data, source=path)


def write_example_config(path: Path | None = None) -> Path:
    path = Path(path).expanduser() if path else default_config_path()
    if path.exists():
        raise ConfigError(f"{path} already exists; not overwriting it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(EXAMPLE_CONFIG, encoding="utf-8")
    return path
