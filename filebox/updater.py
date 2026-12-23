"""Checks File-Box's Latest release on GitHub and updates FileBox in place.

Installed copy: downloads FileBox-Setup.exe, runs it silently into the same folder once FileBox has
closed, then opens FileBox again. Portable copy: downloads the new FileBox-Portable.exe beside the old
one, swaps it in once FileBox has closed, then opens it again. Settings are kept either way.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import __version__, paths

REPO = "MichaelGaga/File-Box"
API = f"https://api.github.com/repos/{REPO}/releases/tags/latest"
PAGE = f"https://github.com/{REPO}/releases/tag/latest"
SETUP, PORTABLE = "FileBox-Setup.exe", "FileBox-Portable.exe"


@dataclass
class Release:
    version: str
    url: str          # download address of the exe this copy needs
    size: int         # expected size in bytes, checked after download
    page: str = PAGE


def parse_version(text: str) -> tuple[int, ...] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def is_newer(latest: str, current: str = __version__) -> bool:
    a, b = parse_version(latest), parse_version(current)
    return bool(a and b and a > b)


def asset_name(portable: bool | None = None) -> str:
    return PORTABLE if (paths.is_portable() if portable is None else portable) else SETUP


def read_release(data: dict, portable: bool | None = None) -> Release | None:
    """Pick out the version and the right download from GitHub's answer."""
    version = parse_version(data.get("name", "")) or parse_version(data.get("body", ""))
    if not version:
        return None
    want = asset_name(portable)
    for a in data.get("assets", []):
        if a.get("name") == want and str(a.get("browser_download_url", "")).startswith("https://github.com/"):
            return Release(".".join(map(str, version)), a["browser_download_url"], int(a.get("size", 0)),
                           data.get("html_url") or PAGE)
    return None


def check(timeout: float = 8.0) -> Release | None:
    """The Latest release on GitHub, or None if it can't be reached. Raises nothing."""
    try:
        req = urllib.request.Request(API, headers={"User-Agent": "FileBox-updater",
                                                   "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https address
            return read_release(json.load(r))
    except Exception:  # offline, private repo, rate limit: just say nothing
        return None


def download(rel: Release, dest: Path, progress: Callable[[int], None] = lambda pct: None) -> Path:
    """Download the release's exe to dest, reporting 0-100. Checks the size matches GitHub's."""
    req = urllib.request.Request(rel.url, headers={"User-Agent": "FileBox-updater"})
    part = dest.with_name(dest.name + ".part")
    done = 0
    with urllib.request.urlopen(req, timeout=30) as r, open(part, "wb") as f:  # noqa: S310
        total = rel.size or int(r.headers.get("Content-Length") or 0)
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                progress(min(99, done * 100 // total))
    if rel.size and done != rel.size:
        part.unlink(missing_ok=True)
        raise OSError(f"The download was incomplete ({done} of {rel.size} bytes). Try again.")
    if dest.exists():
        dest.unlink()
    part.rename(dest)
    progress(100)
    return dest


def _program_files_dirs() -> list[str]:
    return [os.path.normcase(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432") if os.environ.get(k)]


def installer_script(setup: Path, app_folder: Path, pid: int) -> str:
    """Batch file: wait for FileBox to close, install silently into the same folder, open FileBox again."""
    folder = str(app_folder)
    scope = "/ALLUSERS" if any(os.path.normcase(folder).startswith(p) for p in _program_files_dirs()) else "/CURRENTUSER"
    return "\r\n".join([
        "@echo off",
        ":wait",
        f'tasklist /fi "PID eq {pid}" /nh | find "{pid}" >nul',
        "if not errorlevel 1 (",
        "  timeout /t 1 /nobreak >nul",
        "  goto wait",
        ")",
        f'"{setup}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART {scope} /DIR="{folder}"',
        f'start "" "{app_folder / "FileBox.exe"}"',
        f'del "{setup}"',
        'del "%~f0"',
        "",
    ])


def portable_script(new: Path, old: Path) -> str:
    """Batch file: keep trying to swap the new portable exe in (it's locked until FileBox closes), then open it."""
    return "\r\n".join([
        "@echo off",
        "set tries=0",
        ":again",
        f'move /y "{new}" "{old}" >nul 2>&1',
        "if not errorlevel 1 goto done",
        "set /a tries+=1",
        "if %tries% geq 60 goto done",
        "timeout /t 1 /nobreak >nul",
        "goto again",
        ":done",
        f'start "" "{old}"',
        'del "%~f0"',
        "",
    ])


def prepare(rel: Release, progress: Callable[[int], None] = lambda pct: None) -> Path:
    """Download the update and write the batch file that finishes it. Returns the batch file."""
    tmp = Path(tempfile.gettempdir())
    if paths.is_portable():
        old = Path(sys.executable).resolve()
        new = old.with_name(old.stem + ".new.exe")
        try:
            download(rel, new, progress)
        except PermissionError:  # the folder can't be written: download to temp, the swap moves it over
            new = download(rel, tmp / "FileBox-Portable.new.exe", progress)
        text = portable_script(new, old)
    else:
        setup = download(rel, tmp / f"FileBox-Setup-{rel.version}.exe", progress)
        text = installer_script(setup, paths.app_dir(), os.getpid())
    script = tmp / "filebox-update.cmd"
    script.write_text(text, encoding="mbcs" if sys.platform == "win32" else "utf8")
    return script


def launch(script: Path) -> None:
    """Start the batch file on its own, so it carries on after FileBox closes."""
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    subprocess.Popen(["cmd", "/c", str(script)], creationflags=flags, close_fds=True)  # noqa: S603,S607
