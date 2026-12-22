"""Where FileBox keeps its settings and finds its pictures.

Installed copy (the installer drops installed.txt beside the exe): settings go in %APPDATA%\\FileBox.
Portable copy (no installed.txt): settings go in a "FileBox data" folder beside the exe, so a USB stick
carries them along. Running from source counts as installed unless FILEBOX_PORTABLE=1.
"""
import os
import sys
from pathlib import Path


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Folder holding the exe (or the source checkout when run with Python)."""
    if frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def bundle_dir() -> Path:
    """Folder holding the bundled assets (PyInstaller unpacks them to _MEIPASS)."""
    return Path(getattr(sys, "_MEIPASS", app_dir()))


def asset(*parts: str) -> Path:
    return bundle_dir().joinpath("assets", *parts)


def is_portable() -> bool:
    if os.environ.get("FILEBOX_PORTABLE") == "1":
        return True
    if not frozen():
        return False
    return not (app_dir() / "installed.txt").exists()


def data_dir() -> Path:
    override = os.environ.get("FILEBOX_DATA_DIR")
    if override:
        d = Path(override)
    elif is_portable():
        d = app_dir() / "FileBox data"
    else:
        base = os.environ.get("APPDATA") or str(Path.home() / ".config")
        d = Path(base) / "FileBox"
    d.mkdir(parents=True, exist_ok=True)
    return d


def old_renamer_settings() -> Path:
    """Where the old Unified Renamer kept its settings, so they carry over."""
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home()) / "UnifiedRenamer" / "settings.json"
    return Path.home() / ".UnifiedRenamer" / "settings.json"


def old_launcher_prefs() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return Path(base) / "FileBox" / "launcher-prefs.txt"
