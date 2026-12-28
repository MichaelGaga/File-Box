"""The file work behind every tool. No user interface here, so it can be tested on its own.

Behaviour matches the original FileBox exe (FileBox.pyw), plus the 23-Dec-2026 upgrades:
  * Folder Name Appender can prefix with the folder name or custom text.
  * Duplicate Finder can match by name, or by name or content.
  * Subfolder Merger can move everything to the root, or stop at a subfolder level.
  * Every run writes an undo record, so the last run can be put back.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

# ---------------------------------------------------------------- tool list

FOLDER_NAME_APPENDER, DUPLICATE_FINDER, UNIFIED_RENAMER, PREPEND_SUBFOLDERS, SEGER, SUBFOLDER_MERGER = range(6)


@dataclass(frozen=True)
class Tool:
    key: str
    name: str
    desc: str
    help: str
    action: str
    verb: str


TOOLS = [
    Tool("folder_name_appender", "Folder Name Appender", "Add the root folder name to the start of each file name.",
         "Prefix file names with the name of their containing folder.", "Rename files", "renamed"),
    Tool("duplicate_finder", "Duplicate Finder", "Compare “beats\xa0old” and “beats\xa0new” in a beatsort folder.",
         "Compare files by name across “beats old” and “beats new”.", "Sort files", "moved"),
    Tool("unified_renamer", "Unified Renamer", "Tidy up the names of files and folders.",
         "Clean up file names throughout a folder and its subfolders.", "Start renaming", "renamed"),
    Tool("prepend_subfolders", "Prepend Subfolders", "Add “! ” to the start of each subfolder name.",
         "Put “! ” at the start of each immediate subfolder name.", "Rename folders", "renamed"),
    Tool("seger", "SEGER", "Swap “seg” (or your own text) in file names.",
         "Replace text in file names in this folder: “seg” with “s”, or your own text.", "Rename files", "renamed"),
    Tool("subfolder_merger", "Subfolder Merger", "Move files from all subfolders into one folder.",
         "Move files from all subfolders into the selected folder.", "Merge files", "moved"),
]

# The order tools are listed in on the launcher and in Chains: Unified Renamer first.
MENU_ORDER = [UNIFIED_RENAMER, FOLDER_NAME_APPENDER, DUPLICATE_FINDER, PREPEND_SUBFOLDERS, SEGER, SUBFOLDER_MERGER]

DEFAULT_STRINGS = ["G:/", "-merged", "merged"] + [f"seg{j}" for j in range(1, 10)] + ["_h264", "--", ".-.The.BronhaMan-", "[", "]"]
TIMESTAMP_PATTERN = r"-\d{2}\.\d{2}\.\d{2}\.\d{3}-\d{2}\.\d{2}\.\d{2}\.\d{3}"
THIRTEEN_DIGITS = r"\d{13}"
RULES = [
    ("remove_strings", "Remove custom text", "Remove each listed substring from names."),
    ("replace_hyphens", "Replace hyphens and underscores", "Use a single space in their place."),
    ("strip_timestamps", "Remove timestamp pairs", "Match patterns like -01.23.45.678-01.24.00.000."),
    ("strip_13", "Remove 13-digit sequences", "Strip groups of 13 consecutive digits."),
    ("rename_dirs", "Rename folders too", "Apply these rules to subfolder names."),
]
DEFAULT_RULES = {key: key != "rename_dirs" for key, _, _ in RULES}

DEFAULT_OPTIONS = {
    FOLDER_NAME_APPENDER: {"prefix_mode": "folder", "custom_text": ""},
    DUPLICATE_FINDER: {"match": "name"},
    UNIFIED_RENAMER: {"rules": dict(DEFAULT_RULES), "strings": list(DEFAULT_STRINGS)},
    PREPEND_SUBFOLDERS: {},
    SEGER: {"find": "seg", "replace": "s"},
    SUBFOLDER_MERGER: {"mode": "root", "level": 1, "clean": True},
}

BAD_CHARS = '<>:"/\\|?*'
BEATS_OLD, BEATS_NEW, TO_DELETE, RECOVERED = "beats old", "beats new", "beats to delete", "recovered beats"


def options_for(kind: int, opt: dict | None) -> dict:
    """The tool's default options with any saved ones laid over them."""
    merged = json.loads(json.dumps(DEFAULT_OPTIONS[kind]))
    for k, v in (opt or {}).items():
        if k == "rules" and isinstance(v, dict):
            merged["rules"].update({r: bool(v[r]) for r in v if r in merged["rules"]})
        elif k in merged:
            merged[k] = v
    return merged


def describe_options(kind: int, opt: dict | None) -> str:
    """One short line on a tool's options, for chain steps."""
    o = options_for(kind, opt)
    if kind == FOLDER_NAME_APPENDER:
        return "Custom text: " + o["custom_text"] if o["prefix_mode"] == "custom" else "Folder name"
    if kind == DUPLICATE_FINDER:
        return "Name or content" if o["match"] == "content" else "Match by name"
    if kind == UNIFIED_RENAMER:
        return f"{sum(1 for v in o['rules'].values() if v)} rules on"
    if kind == SUBFOLDER_MERGER:
        text = "Everything in root" if o["mode"] == "root" else f"Level {o['level']}"
        return text + (", empty folders removed" if o["clean"] else "")
    if kind == SEGER:
        return f"“{o['find'] or 'seg'}” to “{o['replace']}”"
    return "Default settings"

# ---------------------------------------------------------------- renaming rules


def normalize_spaces(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip()


def strip_bad_chars(name: str) -> str:
    """Drop the characters Windows doesn't allow in a name."""
    return "".join(c for c in name if c not in BAD_CHARS)


def tidy_file_name(old: str, new: str) -> str:
    """No space left before the file type, and never a name that is only the file type."""
    ext = os.path.splitext(old)[1]
    if not ext or not new.endswith(ext):
        return new
    return (new[:-len(ext)].strip() or "unnamed") + ext


def apply_transforms(basename, remove_strings, strings_list, replace_hyphens_underscores, strip_timestamps, strip_13_digits):
    new = basename
    if remove_strings:
        for s in strings_list:
            if s:
                new = new.replace(s, "")
    if strip_timestamps:
        new = re.sub(TIMESTAMP_PATTERN, "", new)
    if strip_13_digits:
        new = re.sub(THIRTEEN_DIGITS, "", new)
    if replace_hyphens_underscores:
        new = re.sub(r"[-_]+", " ", new)
    return normalize_spaces(new)

# ---------------------------------------------------------------- what each tool would change


def scan_files_under_root(root: Path) -> list[Path]:
    """Every file in a subfolder of root (not root's own files)."""
    return [Path(folder) / name for folder, _, names in os.walk(str(root)) if Path(folder) != root for name in names]


def file_hash(path: Path, cache: dict) -> str:
    if path not in cache:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        cache[path] = h.hexdigest()
    return cache[path]


def entries(kind: int, root: Path, opt: dict, stop: threading.Event) -> Iterator[tuple[Path, Path]]:
    """Yield (current path, wanted path) for everything the tool would change."""
    opt = options_for(kind, opt)
    if kind == DUPLICATE_FINDER:
        old, new = root / BEATS_OLD, root / BEATS_NEW
        if not (old.is_dir() and new.is_dir()):
            raise ValueError("Select a beatsort folder containing both “beats old” and “beats new”.")
        matches, by_size, cache = set(), {}, {}
        for base, _, files in os.walk(new):
            if stop.is_set():
                return
            matches.update(files)
            if opt["match"] == "content":
                for name in files:
                    p = Path(base) / name
                    try:
                        by_size.setdefault(p.stat().st_size, []).append(p)
                    except OSError:
                        pass
        for base, dirs, files in os.walk(old):
            if Path(base) == old:
                dirs[:] = [d for d in dirs if d.lower() != TO_DELETE]
            for name in files:
                if stop.is_set():
                    return
                src = Path(base) / name
                same = name in matches
                if not same and opt["match"] == "content":
                    try:
                        size = src.stat().st_size
                        if size in by_size:
                            digest = file_hash(src, cache)
                            same = any(file_hash(c, cache) == digest for c in by_size[size])
                    except OSError:
                        same = False
                target = (old / TO_DELETE) if same else (new / RECOVERED)
                yield src, target / name
        return
    if kind == SUBFOLDER_MERGER:
        level = 0 if opt["mode"] == "root" else max(1, int(opt["level"]))
        for src in scan_files_under_root(root):
            if stop.is_set():
                return
            parts = src.relative_to(root).parts[:-1]
            if len(parts) <= level:
                continue
            yield src, root.joinpath(*parts[:level], src.name)
        return
    if kind == UNIFIED_RENAMER:
        rules = opt["rules"]
        for is_dir in ([False, True] if rules["rename_dirs"] else [False]):
            for folder, dirs, files in os.walk(root, topdown=not is_dir):
                if stop.is_set():
                    return
                for name in (dirs if is_dir else files):
                    if stop.is_set():
                        return
                    new = apply_transforms(name, rules["remove_strings"], opt["strings"], rules["replace_hyphens"],
                                           rules["strip_timestamps"], rules["strip_13"])
                    if new and not is_dir:
                        new = tidy_file_name(name, new)
                    if not new or new == name:
                        continue
                    new = strip_bad_chars(new) or "unnamed"
                    if new in (".", ".."):
                        continue
                    yield Path(folder) / name, Path(folder) / new
        return
    # Folder Name Appender, Prepend Subfolders and SEGER work on the folder's own items.
    if kind == PREPEND_SUBFOLDERS:
        prefix = "! "
    elif opt.get("prefix_mode") == "custom" and strip_bad_chars(opt.get("custom_text", "")).strip():
        prefix = strip_bad_chars(opt["custom_text"]).strip() + " "
    else:
        prefix = (root.name or root.drive.rstrip(":/\\")) + " "
    for src in sorted(root.iterdir()):
        if stop.is_set():
            return
        if kind == PREPEND_SUBFOLDERS:
            if not src.is_dir():
                continue
        elif not src.is_file():
            continue
        if kind == SEGER:
            find = opt.get("find") or "seg"
            if find not in src.name:
                continue
            name = src.name.replace(find, opt.get("replace", "s"))
            name = tidy_file_name(src.name, strip_bad_chars(name)) or "unnamed"
            if name == src.name or name in (".", ".."):
                continue
        else:
            if src.name.startswith(prefix):
                continue
            name = prefix + src.name
        yield src, root / name

# ---------------------------------------------------------------- running a tool


@dataclass
class Result:
    summary: str
    count: int = 0
    skips: int = 0
    errors: int = 0
    removed: int = 0
    journal: list = field(default_factory=list)


def remove_empty_dirs(root: Path, log, min_depth: int = 1, journal: list | None = None) -> int:
    removed = 0
    for folder, _, _ in os.walk(str(root), topdown=False):
        p = Path(folder)
        if p == root or len(p.relative_to(root).parts) < min_depth:
            continue
        try:
            if not any(p.iterdir()):
                os.rmdir(p)
                removed += 1
                if journal is not None:
                    journal.append({"op": "rmdir", "path": str(p)})
                log("Removed empty folder: " + str(p))
        except OSError as exc:
            log(f"Error removing folder {p}: {exc}")
    return removed


def process(kind: int, root: Path, opt: dict | None, preview: bool, stop: threading.Event | None = None,
            log: Callable[[str], None] = lambda m: None,
            progress: Callable[[int, int], None] = lambda i, n: None) -> Result:
    """Preview or run one tool on root. Returns the summary line and the undo record."""
    stop = stop or threading.Event()
    root = Path(root)
    opt = options_for(kind, opt)
    if not root.is_dir():
        raise ValueError("Select an existing folder first.")
    if kind == FOLDER_NAME_APPENDER and opt["prefix_mode"] == "custom" and not strip_bad_chars(opt["custom_text"]).strip():
        raise ValueError("Type the custom text first.")
    journal: list = []
    if kind == DUPLICATE_FINDER and not preview:
        if not all((root / n).is_dir() for n in (BEATS_OLD, BEATS_NEW)):
            raise ValueError("Select a beatsort folder containing both “beats old” and “beats new”.")
        for d in (root / BEATS_OLD / TO_DELETE, root / BEATS_NEW / RECOVERED):
            if not d.exists():
                d.mkdir(parents=True)
                journal.append({"op": "mkdir", "path": str(d)})
    pairs = list(entries(kind, root, opt, stop))
    total = len(pairs)
    reserved: set = set()
    count = skips = errors = removed = 0
    for idx, (src, target) in enumerate(pairs, 1):
        if stop.is_set():
            break
        try:
            if target.exists() or target in reserved or target.is_symlink():
                if kind in (UNIFIED_RENAMER, SEGER):
                    stem, ext = os.path.splitext(target.name)
                    i = 1
                    while True:
                        suffix = f" ({i})" if kind == UNIFIED_RENAMER else f"_{i}"
                        candidate = target.with_name(stem + suffix + ext)
                        if not candidate.exists() and candidate not in reserved and not candidate.is_symlink():
                            target = candidate
                            break
                        i += 1
                else:
                    skips += 1
                    log(f"Skipped   {src.relative_to(root)}   (name already in use)")
                    continue
            if preview:
                reserved.add(target)
            else:
                if kind in (DUPLICATE_FINDER, SUBFOLDER_MERGER):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(target))
                else:
                    os.rename(src, target)
                journal.append({"op": "move", "src": str(src), "dst": str(target)})
            count += 1
            if kind != UNIFIED_RENAMER or preview:
                log(f"{src.relative_to(root)}    →    {target.relative_to(root)}")
        except OSError as exc:
            errors += 1
            log(f"Error   {src.name}   {exc}")
        finally:
            if idx % 20 == 0 or idx == total:
                progress(idx, total)
    if kind == SUBFOLDER_MERGER and not preview and opt.get("clean") and not stop.is_set():
        level = 0 if opt["mode"] == "root" else max(1, int(opt["level"]))
        removed = remove_empty_dirs(root, log, min_depth=level + 1, journal=journal)
    verb = "moved" if kind in (DUPLICATE_FINDER, SUBFOLDER_MERGER) else "renamed"
    summary = f"{count} pending change" + ("" if count == 1 else "s") if preview else f"{count} {verb}"
    if skips:
        summary += f"   ·   {skips} skipped"
    if errors:
        summary += f"   ·   {errors} failed"
    if removed:
        summary += f"   ·   {removed} empty folders removed"
    if stop.is_set():
        summary = "Stopped   ·   " + summary
    return Result(summary, count, skips, errors, removed, journal)

# ---------------------------------------------------------------- undo


def save_journal(path: Path, label: str, root: Path, journal: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"label": label, "root": str(root), "ops": journal}, indent=1), encoding="utf8")
    os.replace(tmp, path)


def load_journal(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf8"))
        return data if isinstance(data, dict) and data.get("ops") else None
    except (OSError, ValueError):
        return None


def undo(journal_path: Path, log: Callable[[str], None] = lambda m: None) -> str:
    """Put back everything the last run changed, newest change first. Deletes the record after."""
    data = load_journal(journal_path)
    if not data:
        raise ValueError("There's nothing to undo yet.")
    back = failed = 0
    for op in reversed(data["ops"]):
        kind = op.get("op")
        try:
            if kind == "rmdir":
                os.makedirs(op["path"], exist_ok=True)
            elif kind == "mkdir":
                p = Path(op["path"])
                if p.is_dir() and not any(p.iterdir()):
                    p.rmdir()
            elif kind == "move":
                src, dst = Path(op["src"]), Path(op["dst"])
                if not dst.exists() and not dst.is_symlink():
                    failed += 1
                    log(f"Couldn't put back   {dst.name}   (it's no longer there)")
                    continue
                if src.exists() or src.is_symlink():
                    failed += 1
                    log(f"Couldn't put back   {dst.name}   (something else now has its old name)")
                    continue
                src.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(src))
                back += 1
                log(f"{dst.name}    →    {src.name}")
        except OSError as exc:
            failed += 1
            log(f"Error   {op}   {exc}")
    try:
        journal_path.unlink()
    except OSError:
        pass
    summary = f"{back} put back where they were"
    if failed:
        summary += f"   ·   {failed} couldn't be put back"
    return summary

# ---------------------------------------------------------------- chains


def run_chain(steps: list[dict], root: Path, preview: bool, stop: threading.Event | None = None,
              log: Callable[[str], None] = lambda m: None,
              progress: Callable[[int, int], None] = lambda i, n: None) -> Result:
    """Run each step's tool on root, in order. One undo record covers the whole chain."""
    stop = stop or threading.Event()
    if not steps:
        raise ValueError("Add at least one step first.")
    journal: list = []
    lines = []
    for n, step in enumerate(steps, 1):
        if stop.is_set():
            break
        kind = int(step["tool"])
        tool = TOOLS[kind]
        progress(n - 1, len(steps))
        log(f"Step {n}   {tool.name}   ({describe_options(kind, step.get('options'))})")
        try:
            res = process(kind, root, step.get("options"), preview, stop, log=lambda m: log("      " + m))
        except ValueError as exc:
            log(f"      Stopped here: {exc}")
            lines.append(f"step {n} stopped")
            break
        journal.extend(res.journal)
        lines.append(f"step {n}: {res.summary}")
    progress(len(steps), len(steps))
    if preview and len(steps) > 1:
        log("Later steps are previewed on today's files, so their real changes can differ after earlier steps run.")
    summary = f"{len(steps)} steps " + ("previewed" if preview else "done")
    if stop.is_set():
        summary = "Stopped   ·   " + summary
    return Result(summary, journal=journal)
