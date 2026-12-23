"""Starts FileBox. `FileBox.exe --selftest [folder]` checks every tool on real files and draws every screen."""
from __future__ import annotations

import ctypes
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path


def make_app():
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication

    from .ui import theme
    if sys.platform == "win32":
        try:  # own taskbar icon instead of Python's
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MikesModdingWorkshop.FileBox")
        except (AttributeError, OSError):
            pass
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("FileBox")
    # Windows 11's own style hides scrollbars until you hover them. Fusion draws them like the designs, always.
    app.setStyle("Fusion")
    from PySide6.QtGui import QFontDatabase
    from . import paths
    fonts = paths.asset("fonts")
    if fonts.is_dir():
        for f in sorted(fonts.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(f))
    font = QFont("Inter")
    font.setPixelSize(15)
    app.setFont(font)
    app.setStyleSheet(theme.STYLE)
    return app


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--selftest":
        out = Path(argv[1]) if len(argv) > 1 else Path(os.environ.get("FILEBOX_SELFTEST_DIR") or tempfile.mkdtemp())
        return selftest(out)
    app = make_app()
    from .settings import Settings
    from .ui.launcher import Launcher
    win = Launcher(Settings())
    win.show()
    return app.exec()

# ---------------------------------------------------------------- self-test


def _tree(root: Path, files: list[str]) -> None:
    for f in files:
        p = root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f, encoding="utf8")


def _names(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*") if p.is_file())


SAMPLES = {
    0: ["Kick.wav", "Snare 02.wav", "Hat open.wav"],
    1: ["beats new/Trap beat 140.wav", "beats old/Trap beat 140.wav", "beats old/Loop 7.wav", "beats old/Dark keys.wav",
        "beats new/Dark keys.wav"],
    2: ["Night-Drive_seg1_h264.mp4", "Clip-01.23.45.678-01.24.00.000.mp4", "Studio session 1703275200000.wav",
        "[merged] Hook--take2.wav"],
    3: ["Drum loops/a.wav", "Vocals/b.wav", "! FX/c.wav"],
    4: ["Vocal_seg1.wav", "Vocal_seg2.wav", "Hook_seg1.wav"],
    5: ["Drums/Kicks/808/Kick.wav", "Drums/Kicks/808/Hard/Kick 2.wav", "Drums/Snares/Snare 02.wav", "Bass/Sub/Sub 808.wav",
        "FX/Risers/Riser 1.wav", "FX/Kick.wav"],
}
FOLDER_NAMES = {0: "Drums", 1: "beatsort", 2: "Clips", 3: "Samples", 4: "Vocals", 5: "Pack"}


def selftest(out: Path) -> int:
    os.environ["FILEBOX_NO_UPDATE_CHECK"] = "1"  # no network during the self-test
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="filebox-selftest-"))
    os.environ["FILEBOX_DATA_DIR"] = str(work / "data")
    lines: list[str] = []
    ok = True

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and cond
        lines.append(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))

    from . import __version__, core
    lines.append(f"FileBox {__version__} self-test, {time.strftime('%d-%b-%Y %H:%M')}")
    try:
        # 1. Every tool on real files: preview changes nothing, run changes files, undo puts them back.
        for kind, files in SAMPLES.items():
            tool = core.TOOLS[kind]
            root = work / "files" / tool.key / FOLDER_NAMES[kind]
            _tree(root, files)
            if kind == 3:
                (root / "Empty folder").mkdir()
            before = _names(root)
            prev = core.process(kind, root, {}, preview=True)
            check(f"{tool.name}: preview changes nothing", _names(root) == before, prev.summary)
            res = core.process(kind, root, {}, preview=False)
            changed = _names(root) != before or kind == 3
            check(f"{tool.name}: run", res.count > 0 and changed, res.summary)
            jp = work / "undo" / f"{tool.key}.json"
            core.save_journal(jp, tool.name, root, res.journal)
            summary = core.undo(jp)
            check(f"{tool.name}: undo puts files back", _names(root) == before, summary)
        # 2. The new options.
        root = work / "files" / "options" / "Drums"
        _tree(root, ["Kick.wav"])
        core.process(0, root, {"prefix_mode": "custom", "custom_text": "Vox"}, preview=False)
        check("Folder Name Appender: custom text", _names(root) == ["Vox Kick.wav"])
        root = work / "files" / "options" / "Pack"
        _tree(root, SAMPLES[5])
        core.process(5, root, {"mode": "level", "level": 1}, preview=False)
        check("Subfolder Merger: level 1", "Drums/Kick 2.wav" in _names(root) and "FX/Kick.wav" in _names(root),
              ", ".join(_names(root)))
        root = work / "files" / "options" / "beatsort"
        _tree(root, ["beats new/a.wav", "beats old/b.wav"])
        (root / "beats old" / "b.wav").write_text("beats new/a.wav", encoding="utf8")
        core.process(1, root, {"match": "content"}, preview=False)
        check("Duplicate Finder: match by content", "beats old/beats to delete/b.wav" in _names(root))
        # 3. A chain, then undo the whole chain.
        root = work / "files" / "chain" / "Pack"
        _tree(root, SAMPLES[5])
        before = _names(root)
        steps = [{"tool": 5, "options": {"mode": "level", "level": 1}}, {"tool": 2, "options": {}}, {"tool": 3, "options": {}}]
        res = core.run_chain(steps, root, preview=False)
        check("Chain: 3 steps run", _names(root) != before, res.summary)
        jp = work / "undo" / "chains.json"
        core.save_journal(jp, "chain", root, res.journal)
        core.undo(jp)
        check("Chain: undo puts everything back", _names(root) == before)
    except Exception:
        check("File work", False, traceback.format_exc())

    # 4. Draw every screen.
    try:
        from PySide6.QtCore import QEventLoop, QTimer
        app = make_app()
        from .settings import Settings
        from .ui.launcher import Launcher

        def pump(ms: int = 150) -> None:
            loop = QEventLoop()
            QTimer.singleShot(ms, loop.quit)
            loop.exec()

        def snap(widget, name: str) -> None:
            pump()
            widget.grab().save(str(out / f"{name}.png"))
            lines.append(f"      picture: {name}.png")

        settings = Settings()
        launcher = Launcher(settings)
        launcher.show()
        launcher.guide.start()
        launcher.guide.advance()
        snap(launcher, "01-launcher-guide")
        launcher.guide.finish()
        demo = work / "demo"
        for kind, files in SAMPLES.items():
            _tree(demo / FOLDER_NAMES[kind], files)
        launcher.folder.use(str(demo / "Pack"))
        snap(launcher, "02-launcher")
        launcher.set_view("list")
        snap(launcher, "03-launcher-list")
        launcher.set_view("grid")
        launcher.toggle_star(5)
        launcher.set_tab("chains")
        snap(launcher, "04-launcher-chains")
        launcher.set_tab("all")
        from . import updater
        launcher.on_checked(updater.Release("9.9.9", "https://github.com/x/FileBox-Setup.exe", 1), quiet=True)
        check("Update bar shows for a newer version", launcher.update_bar.isVisible() and "9.9.9" in launcher.update_msg.text())
        snap(launcher, "05-launcher-update")
        launcher.hide_update_bar()
        check("Launcher draws", True)
        for kind in SAMPLES:
            win = launcher.open_tool(kind)
            if kind == 0:
                win.guide.start()
                snap(win, "09-tool-guide")
            win.guide.finish()
            win.folder.use(str(demo / FOLDER_NAMES[kind]))
            win.preview_click()
            for _ in range(60):
                pump(100)
                if not win.busy:
                    break
            snap(win, f"1{kind}-{core.TOOLS[kind].key}")
            check(f"{core.TOOLS[kind].name} window preview", "Preview" in win.status.msg.text(), win.status.msg.text())
            win.close()
        chains = launcher.open_chains(0)
        chains.guide.start()
        chains.guide.advance()
        snap(chains, "20-chains-guide")
        chains.guide.finish()
        chains.folder.use(str(demo / "Pack"))
        chains.begin("preview")
        for _ in range(60):
            pump(100)
            if not chains.busy:
                break
        snap(chains, "21-chains")
        check("Chains window preview", "Preview" in chains.status.msg.text(), chains.status.msg.text())
        chains.close()
        launcher.close()
        app.processEvents()
    except Exception:
        check("Screens", False, traceback.format_exc())

    lines.append("ALL PASSED" if ok else "SOME CHECKS FAILED")
    (out / "selftest.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    if sys.stdout is not None:  # the windowed exe has no console
        print("\n".join(lines))
    return 0 if ok else 1
