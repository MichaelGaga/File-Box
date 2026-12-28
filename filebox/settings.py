"""Saved settings: folders, stars, view, chains, guide progress and each tool's options."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import core, paths

DEFAULT_CHAINS = [
    {"name": "Pack clean-up", "steps": [
        {"tool": core.UNIFIED_RENAMER, "options": {}},
        {"tool": core.PREPEND_SUBFOLDERS, "options": {}},
    ]},
    {"name": "Vocal tidy", "steps": [
        {"tool": core.UNIFIED_RENAMER, "options": {}},
        {"tool": core.FOLDER_NAME_APPENDER, "options": {"prefix_mode": "custom", "custom_text": "Vox"}},
    ]},
]


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or (paths.data_dir() / "settings.json")
        self.data: dict = {}
        self.load()

    # ------------------------------------------------------------ load and save
    def load(self) -> None:
        try:
            obj = json.loads(self.path.read_text(encoding="utf8"))
            self.data = obj if isinstance(obj, dict) else {}
        except (OSError, ValueError):
            self.data = {}
            self._carry_over_old_settings()
        self.data.setdefault("folder_all", "")
        self.data.setdefault("recent", [])
        self.data.setdefault("stars", [])
        self.data.setdefault("view", "grid")
        self.data.setdefault("guide_seen", [])
        self.data.setdefault("tools", {})
        self.data.setdefault("auto_save", True)
        if not isinstance(self.data.get("chains"), list):
            self.data["chains"] = json.loads(json.dumps(DEFAULT_CHAINS))
        self._drop_removed_tools()

    def _drop_removed_tools(self) -> None:
        """SEGER and Subfolder Merger (tools 4 and 5) went in 2.3: take them out of the stars and saved chains."""
        kept = range(len(core.TOOLS))
        self.data["stars"] = [i for i in self.data["stars"] if i in kept]
        for chain in self.data["chains"]:
            chain["steps"] = [s for s in chain["steps"] if s["tool"] in kept]

    def _carry_over_old_settings(self) -> None:
        """First run: bring over the old Unified Renamer list and the old launcher's stars and view."""
        try:
            old = json.loads(paths.old_renamer_settings().read_text(encoding="utf8"))
            if isinstance(old, dict):
                ren = {}
                if isinstance(old.get("strings"), list):
                    ren["strings"] = [str(s) for s in old["strings"]]
                if isinstance(old.get("options"), dict):
                    ren["rules"] = {k: bool(v) for k, v in old["options"].items()}
                if ren:
                    self.data.setdefault("tools", {})[core.TOOLS[core.UNIFIED_RENAMER].key] = ren
                if old.get("last_folder"):
                    self.data["folder_all"] = str(old["last_folder"])
        except (OSError, ValueError):
            pass
        try:
            lines = paths.old_launcher_prefs().read_text(encoding="utf8")[:4096].splitlines()
            if lines and lines[0].strip() == "list":
                self.data["view"] = "list"
            names = {t.name for t in core.TOOLS}
            self.data["stars"] = [i for i, t in enumerate(core.TOOLS) if t.name in lines[1:] and t.name in names]
        except OSError:
            pass

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf8")
        os.replace(tmp, self.path)

    # ------------------------------------------------------------ helpers
    def remember_folder(self, folder: str) -> None:
        folder = str(folder).strip()
        if not folder:
            return
        recent = [f for f in self.data["recent"] if f != folder]
        self.data["recent"] = [folder] + recent[:9]
        self.save()

    def tool_options(self, kind: int) -> dict:
        return core.options_for(kind, self.data["tools"].get(core.TOOLS[kind].key))

    def set_tool_options(self, kind: int, opt: dict) -> None:
        self.data["tools"][core.TOOLS[kind].key] = opt
        self.save()

    def guide_seen(self, key: str) -> bool:
        return bool(self.data.get("guides_off")) or key in self.data["guide_seen"]

    def turn_guides_off(self) -> None:
        """No guide pops up by itself again. Show guide still opens one."""
        self.data["guides_off"] = True
        self.save()

    def mark_guide_seen(self, key: str) -> None:
        if key not in self.data["guide_seen"]:
            self.data["guide_seen"].append(key)
            self.save()

    def undo_path(self, key: str) -> Path:
        return self.path.parent / "undo" / f"{key}.json"
