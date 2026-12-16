"""Map file extensions to category folder names."""

from pathlib import Path

CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".heic", ".tiff"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".xls", ".xlsx",
                  ".csv", ".ppt", ".pptx", ".odp", ".ods"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv", ".flv"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
    "Archives": {".zip", ".tar", ".gz", ".rar", ".7z", ".bz2", ".xz", ".iso"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".java", ".c", ".cpp", ".sh",
             ".ipynb", ".yaml", ".yml"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk"},
}

OTHER = "Other"

_EXT_TO_CATEGORY = {ext: name for name, exts in CATEGORIES.items() for ext in exts}


def category_for(path: Path) -> str:
    """Return the category name for a file, based on its extension (case-insensitive)."""
    return _EXT_TO_CATEGORY.get(path.suffix.lower(), OTHER)
