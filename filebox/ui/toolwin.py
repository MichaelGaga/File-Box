"""One window per tool: folder, options, before/after example, activity log, run and undo."""
from __future__ import annotations

import os
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QMessageBox, QPlainTextEdit, QStackedWidget, QVBoxLayout,
                               QWidget)

from .. import core
from . import theme, widgets as w
from .widgets import Band

EXAMPLES = {
    core.FOLDER_NAME_APPENDER: ("Folder name prefix", "Before", "After", "Drums / Kick.wav", None,
                                "Files already starting with the prefix are skipped."),
    core.DUPLICATE_FINDER: ("Where files go", "In beats old", "Move to", "Matching name", "beats old / beats to delete",
                            "Other files from “beats old” move to “beats new / recovered beats”."),
    core.PREPEND_SUBFOLDERS: ("Subfolder prefix", "Before", "After", "Drum loops", "! Drum loops",
                              "Files and folders already starting with “! ” stay unchanged."),
    core.SEGER: ("Text to replace", "Before", "After", "Vocal_seg1.wav", "Vocal_s1.wav",
                 "If a name is taken, a number is added to keep both files."),
    core.SUBFOLDER_MERGER: ("Where files end up", "Before", "After", "Drums / Kicks / 808 / Hard / Kick.wav", None, None),
}


class Worker(QObject):
    """Runs file work off the screen's thread and reports back."""
    line = Signal(str)
    progress = Signal(int, int)
    done = Signal(object)
    failed = Signal(str)

    def start(self, fn) -> None:
        def run():
            try:
                self.done.emit(fn())
            except ValueError as exc:
                self.failed.emit(str(exc))
            except Exception as exc:  # report anything else instead of crashing the window
                self.failed.emit(f"Something went wrong: {exc}")
        threading.Thread(target=run, daemon=True).start()


class OptionsEditor(QWidget):
    """The option controls for one tool. Used in the tool's window and when editing a chain step."""
    changed = Signal()

    def __init__(self, kind: int, opt: dict, show_rules: bool = False):
        super().__init__()
        self.kind = kind
        self.opt = core.options_for(kind, opt)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        if kind == core.FOLDER_NAME_APPENDER:
            lay.addWidget(w.label("Prefix with"))
            self.mode = w.Segmented([("folder", "Folder name"), ("custom", "Custom text")], self.opt["prefix_mode"])
            self.mode.changed.connect(self._update)
            lay.addWidget(self.mode)
            self.custom = w.QLineEdit(self.opt["custom_text"])
            self.custom.setPlaceholderText("Type the text to add, e.g. Beat pack")
            self.custom.setAccessibleName("Custom text")
            self.custom.textChanged.connect(self._update)
            lay.addWidget(self.custom)
        elif kind == core.DUPLICATE_FINDER:
            lay.addWidget(w.label("Match by"))
            self.match = w.Segmented([("name", "Name"), ("content", "Name or content")], self.opt["match"])
            self.match.changed.connect(self._update)
            lay.addWidget(self.match)
            self.match_text = w.label("", "small", wrap=True)
            lay.addWidget(self.match_text)
        elif kind == core.SUBFOLDER_MERGER:
            lay.addWidget(w.label("Folder mode"))
            self.mode = w.Segmented([("root", "Everything in root"), ("level", "Subfolders by level")], self.opt["mode"])
            self.mode.changed.connect(self._update)
            lay.addWidget(self.mode)
            self.level_box = QWidget()
            lb = QVBoxLayout(self.level_box)
            lb.setContentsMargins(0, 4, 0, 0)
            lb.setSpacing(8)
            lb.addWidget(w.label("Unpack up to"))
            self.level = w.Segmented([(1, "Level 1"), (2, "Level 2"), (3, "Level 3")], int(self.opt["level"]))
            self.level.changed.connect(self._update)
            lb.addWidget(self.level)
            self.level_text = w.label("", "small", wrap=True)
            lb.addWidget(self.level_text)
            lay.addWidget(self.level_box)
            self.clean = w.Switch("Remove empty folders after moving", bool(self.opt["clean"]))
            self.clean.toggled.connect(self._update)
            self.clean_holder = self.clean  # placed by the window at the bottom of its card
            if show_rules:
                lay.addWidget(self.clean)
        elif kind == core.UNIFIED_RENAMER and show_rules:
            self.switches = {}
            lay.setSpacing(0)
            for key, title, sub in core.RULES:
                lay.addWidget(w.hline())
                lay.addSpacing(4)
                s = w.Switch(title, self.opt["rules"][key], sub)
                s.toggled.connect(self._update)
                self.switches[key] = s
                lay.addWidget(s)
                lay.addSpacing(4)
        elif kind == core.SEGER:
            row = QHBoxLayout()
            row.setSpacing(16)
            for key, title, hint in (("find", "Find", "seg"), ("replace", "Replace with", "nothing")):
                col = QVBoxLayout()
                col.setSpacing(6)
                col.addWidget(w.label(title))
                box = w.QLineEdit(self.opt[key])
                box.setPlaceholderText(hint)
                box.setAccessibleName(title)
                box.textChanged.connect(self._update)
                setattr(self, key + "_box", box)
                col.addWidget(box)
                row.addLayout(col, 1)
            lay.addLayout(row)
            lay.addWidget(w.label("Matches exact letters, so “seg” won't change “Seg”.", "small", wrap=True))
        elif kind == core.PREPEND_SUBFOLDERS:
            lay.addWidget(w.label("This tool has no options."))
        self._update(emit=False)

    def _update(self, *_, emit: bool = True) -> None:
        if self.kind == core.FOLDER_NAME_APPENDER:
            self.opt["prefix_mode"] = self.mode.value()
            self.opt["custom_text"] = self.custom.text()
            self.custom.setVisible(self.opt["prefix_mode"] == "custom")
        elif self.kind == core.DUPLICATE_FINDER:
            self.opt["match"] = self.match.value()
            self.match_text.setText("Also catches the same file saved under another name, like “Trap beat 140 (copy).wav”. "
                                    "Takes longer on big folders." if self.opt["match"] == "content"
                                    else "Files match when their names are the same.")
        elif self.kind == core.SUBFOLDER_MERGER:
            self.opt["mode"] = self.mode.value()
            self.opt["level"] = int(self.level.value())
            self.opt["clean"] = self.clean.isChecked()
            self.level_box.setVisible(self.opt["mode"] == "level")
            words = {1: "one folder", 2: "two folders", 3: "three folders"}[self.opt["level"]]
            self.level_text.setText(f"Files stop {words} below the root folder. Anything deeper moves up to that folder.")
        elif self.kind == core.SEGER:
            self.opt["find"] = self.find_box.text()
            self.opt["replace"] = self.replace_box.text()
        elif self.kind == core.UNIFIED_RENAMER and hasattr(self, "switches"):
            self.opt["rules"] = {k: s.isChecked() for k, s in self.switches.items()}
        if emit:
            self.changed.emit()

    def value(self) -> dict:
        return dict(self.opt)


class ToolWindow(QWidget):
    def __init__(self, kind: int, settings, start_folder: str = ""):
        super().__init__()
        self.kind, self.settings, self.tool = kind, settings, core.TOOLS[kind]
        self.accent = theme.ACCENTS[kind]
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#root {{ background: {self.accent}; }}")
        self.setWindowTitle(f"{self.tool.name} · FileBox")
        self.setWindowIcon(w.icon(str(kind)))
        self.setAcceptDrops(True)
        self.stop = threading.Event()
        self.busy = False
        self.results = False
        self.worker = Worker()
        self.worker.line.connect(self.log_line)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.job = ""
        self.opt = settings.tool_options(kind)
        self.build()
        folder = start_folder or settings.data["tools"].get(self.tool.key, {}).get("last_folder", "")
        self.folder.set_folder(folder)
        self.refresh_example()
        self.refresh_undo()
        self.resize(1000 if kind == core.UNIFIED_RENAMER else 960,
                    {core.FOLDER_NAME_APPENDER: 760, core.DUPLICATE_FINDER: 790, core.UNIFIED_RENAMER: 920,
                     core.SUBFOLDER_MERGER: 900, core.SEGER: 800}.get(kind, 710))
        self.setMinimumSize(820, 620)
        for keys, fn in (("Ctrl+O", self.folder.browse), ("Ctrl+Return", self.run_click), ("Escape", self.close),
                         ("Ctrl+S", self.save_now)):
            QShortcut(QKeySequence(keys), self, activated=fn)
        steps = [(self.folder, "Choose a folder", "Press Browse…, drop a folder on the box, or tap a recent one. "
                  "A folder set on the launcher is already filled in."),
                 (self.left_card, "Pick your rules" if kind == core.UNIFIED_RENAMER else "Check what will change",
                  self.guide_text()),
                 (self.preview_btn, "Preview first", "Press Preview to see every change in Activity. Nothing moves yet."),
                 (self.run_btn, "Run it", f"Press {self.tool.action}. Changed your mind? Undo last run puts everything back.")]
        self.guide = w.Guide(self, settings, self.tool.key, steps)
        self.guide.start_if_new()

    def guide_text(self) -> str:
        return {core.FOLDER_NAME_APPENDER: "Choose the folder name or your own text. The card shows the new name.",
                core.DUPLICATE_FINDER: "Match by name, or also by content to catch copies saved under another name.",
                core.SEGER: "Type the text to find and what to put in its place. The card shows the new name.",
                core.SUBFOLDER_MERGER: "Pick everything in root, or a level to stop at. The card shows where a file lands.",
                core.UNIFIED_RENAMER: "Turn rules on or off here. Add any text to remove in the list on the right, one per line.",
                }.get(self.kind, "This card shows a before and after, so you know what will change.")

    # ------------------------------------------------------------ layout
    def build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.band = Band(self.accent, str(self.kind), self.tool.name, lambda: self.guide.start())
        outer.addWidget(self.band)
        root = QVBoxLayout()
        root.setContentsMargins(38, 26, 38, 22)
        root.setSpacing(0)
        outer.addLayout(root, 1)
        root.addWidget(w.label(self.tool.help, wrap=True))
        root.addSpacing(22)

        self.folder = w.FolderPicker(self.settings, "Folder",
                                     "Select the beatsort folder" if self.kind == core.DUPLICATE_FINDER else "Select a folder")
        self.folder.changed.connect(lambda _: self.refresh_example())
        root.addWidget(self.folder)
        root.addSpacing(20)

        cards = QHBoxLayout()
        cards.setSpacing(32)
        self.left_card = QWidget()
        left = QVBoxLayout(self.left_card)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(12)
        right_card = QWidget()
        right = QVBoxLayout(right_card)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(8)
        if self.kind == core.UNIFIED_RENAMER:
            left.addWidget(w.label("Renaming rules", "h2"))
            self.editor = OptionsEditor(self.kind, self.opt, show_rules=True)
            self.editor.changed.connect(self.options_changed)
            left.addWidget(self.editor)
            left.addStretch(1)
            self.right_title = w.label("Custom text to remove", "h2")
            self.right_hint = w.label("Enter one substring per line.")
            right.addWidget(self.right_title)
            right.addWidget(self.right_hint)
            right.addSpacing(6)
            self.stack = QStackedWidget()
            self.strings = w.RuledEdit(150)
            self.strings.setPlainText("\n".join(self.opt["strings"]))
            self.strings.setTabChangesFocus(True)
            self.strings.setAccessibleName("Custom text to remove, one per line")
            self.strings.textChanged.connect(self.options_changed)
            self.log = w.LogView(150)
            self.stack.addWidget(self.strings)
            self.stack.addWidget(self.log)
            right.addWidget(self.stack, 1)
            cards.addWidget(self.left_card, 10)
            cards.addWidget(right_card, 12)
        else:
            ex_title, lb, la, vb, va, note = EXAMPLES[self.kind]
            left.addWidget(w.label(ex_title, "h2"))
            self.editor = OptionsEditor(self.kind, self.opt)
            self.editor.changed.connect(self.options_changed)
            if self.kind != core.PREPEND_SUBFOLDERS:
                left.addWidget(self.editor)
                left.addSpacing(6)
            tiles = QGridLayout()
            tiles.setHorizontalSpacing(18)
            tiles.setVerticalSpacing(8)
            tiles.addWidget(w.label(lb), 0, 0, Qt.AlignBottom)
            tiles.addWidget(w.label(la), 0, 2, Qt.AlignBottom)
            self.before = w.label(vb, "tile", wrap=True)
            self.after = w.label(va or "", "tileAfter", wrap=True)
            arrow = w.label("→", "arrow")
            tiles.addWidget(self.before, 1, 0)
            tiles.addWidget(arrow, 1, 1, Qt.AlignVCenter)
            tiles.addWidget(self.after, 1, 2, Qt.AlignVCenter)
            wide, rest = (3, 2) if self.kind == core.SUBFOLDER_MERGER else (1, 1)  # its "before" path is long
            tiles.setColumnStretch(0, wide)
            tiles.setColumnStretch(2, rest)
            left.addLayout(tiles)
            left.addSpacing(4)
            self.note = w.label(note or "", wrap=True)
            left.addWidget(self.note)
            if self.kind == core.SUBFOLDER_MERGER:
                left.addWidget(self.editor.clean)
            left.addStretch(1)
            head_row = QHBoxLayout()
            head_row.addWidget(w.label("Activity", "h2"))
            head_row.addStretch(1)
            head_row.addWidget(w.label("Preview shows every change here", "small"), 0, Qt.AlignBottom)
            right.addLayout(head_row)
            right.addSpacing(6)
            self.log = w.LogView(150)
            right.addWidget(self.log, 1)
            cards.addWidget(self.left_card, 10)
            cards.addWidget(right_card, 11)
        root.addLayout(cards, 1)
        root.addSpacing(26)

        self.status = w.StatusBar()
        root.addWidget(self.status)
        root.addSpacing(18)

        row = QHBoxLayout()
        row.setSpacing(16)
        if self.kind == core.UNIFIED_RENAMER:
            self.auto = w.Switch("Auto-save settings", bool(self.settings.data.get("auto_save", True)))
            self.auto.setFixedWidth(230)
            self.auto.toggled.connect(self.auto_changed)
            row.addWidget(self.auto)
            row.addWidget(w.button("Save now", slot=self.save_now, tip="Ctrl+S"))
        else:
            row.addWidget(w.button("Clear log", "link", self.clear_log))
            row.addSpacing(14)
            row.addWidget(w.button("Open folder", slot=self.open_folder))
        row.addStretch(1)
        row.setSpacing(12)
        self.undo_btn = w.button("Undo last run", slot=self.undo_click)
        row.addWidget(self.undo_btn)
        self.preview_btn = w.button("Preview", slot=self.preview_click)
        row.addWidget(self.preview_btn)
        row.addWidget(w.button("Close", slot=self.close))
        self.run_btn = w.button(self.tool.action, "primary", self.run_click, tip="Ctrl+Enter")
        row.addWidget(self.run_btn)
        root.addLayout(row)

    # ------------------------------------------------------------ options and example
    def current_options(self) -> dict:
        opt = self.editor.value()
        if self.kind == core.UNIFIED_RENAMER:
            opt["strings"] = [s for s in self.strings.toPlainText().split("\n")]
        return opt

    def options_changed(self) -> None:
        self.refresh_example()
        QTimer.singleShot(0, self.fit_height)  # an option can add or remove controls
        if self.kind != core.UNIFIED_RENAMER or self.settings.data.get("auto_save", True):
            self.save_options()

    def save_options(self) -> None:
        opt = self.current_options()
        opt["last_folder"] = self.folder.folder()
        self.settings.set_tool_options(self.kind, opt)

    def refresh_example(self) -> None:
        if self.kind == core.FOLDER_NAME_APPENDER:
            o = self.editor.value()
            folder_name = Path(self.folder.folder()).name if self.folder.folder() else "Drums"
            prefix = core.strip_bad_chars(o["custom_text"]).strip() if o["prefix_mode"] == "custom" else folder_name
            self.before.setText(f"{folder_name} / Kick.wav")
            self.after.setText((prefix + " " if prefix else "") + "Kick.wav")
        elif self.kind == core.SEGER:
            o = self.editor.value()
            find = o["find"] or "seg"
            stem = "Vocal" if find[:1] in "_- ." else "Vocal_"
            self.before.setText(f"{stem}{find}1.wav")
            self.after.setText(core.strip_bad_chars(f"{stem}{o['replace']}1.wav"))
        elif self.kind == core.SUBFOLDER_MERGER:
            o = self.editor.value()
            lvl = 0 if o["mode"] == "root" else o["level"]
            self.after.setText(" / ".join(["Drums", "Kicks", "808", "Hard"][:lvl] + ["Kick.wav"]))
            self.note.setText("Files with a name already in the " + ("target" if lvl else "root") +
                              " folder stay in place.")

    def auto_changed(self, on: bool) -> None:
        self.settings.data["auto_save"] = on
        self.settings.save()

    def save_now(self) -> None:
        try:
            self.save_options()
            self.status.set("Settings saved", "done")
        except OSError as exc:
            self.status.set(f"Could not save settings. {exc}", "error")

    # ------------------------------------------------------------ actions
    def log_line(self, text: str) -> None:
        self.log.add(text)

    def on_progress(self, i: int, n: int) -> None:
        pct = int(i * 100 / n) if n else 100
        verb = "Previewing" if self.job == "preview" else "Processing"
        self.status.set(f"{verb}   {i} / {n}", "busy", pct)

    def clear_log(self) -> None:
        if self.busy:
            return
        self.log.clear()
        self.status.set("Ready", "", 0)

    def open_folder(self) -> None:
        f = self.folder.folder()
        if not os.path.isdir(f):
            self.status.set("Select an existing folder first.", "warn")
            return
        w.open_in_explorer(f)

    def show_results(self, on: bool) -> None:
        if self.kind == core.UNIFIED_RENAMER:
            self.results = on
            self.stack.setCurrentIndex(1 if on else 0)
            self.right_title.setText("Name preview" if on else "Custom text to remove")
            self.right_hint.setText("Current name  →  New name" if on else "Enter one substring per line.")
            self.preview_btn.setText("Edit list" if on else "Preview")

    def lock(self, on: bool) -> None:
        self.busy = on
        for b in (self.preview_btn, self.undo_btn, self.folder.browse_btn):
            b.setEnabled(not on)
        self.folder.edit.setReadOnly(on)
        self.editor.setEnabled(not on)
        self.run_btn.setText("Cancel" if on else self.tool.action)
        self.band.icon.set_looping(on)  # the icon keeps moving while the tool works
        if not on:
            self.refresh_undo()

    def begin(self, job: str) -> None:
        folder = self.folder.folder()
        if not os.path.isdir(folder):
            self.status.set("Select an existing folder first.", "warn")
            return
        self.settings.remember_folder(os.path.normpath(folder))
        self.folder.refresh_recent()
        if self.kind != core.UNIFIED_RENAMER or self.settings.data.get("auto_save", True):
            self.save_options()
        self.job = job
        self.stop.clear()
        self.log.clear()
        self.show_results(True)
        self.lock(True)
        self.status.set("Scanning for changes…", "busy", 0)
        opt, root = self.current_options(), Path(folder)
        if job == "undo":
            path = self.settings.undo_path(self.tool.key)
            self.worker.start(lambda: core.undo(path, self.worker.line.emit))
        else:
            self.worker.start(lambda: core.process(self.kind, root, opt, job == "preview", self.stop,
                                                   self.worker.line.emit, self.worker.progress.emit))

    def preview_click(self) -> None:
        if self.busy:
            return
        if self.kind == core.UNIFIED_RENAMER and self.results:
            self.show_results(False)
            self.status.set("Ready", "", 0)
            return
        self.begin("preview")

    def run_click(self) -> None:
        if self.busy:
            self.stop.set()
            self.status.set("Stopping after the current item…", "warn")
            return
        self.begin("run")

    def undo_click(self) -> None:
        if not self.busy and core.load_journal(self.settings.undo_path(self.tool.key)):
            self.begin("undo")

    def on_done(self, result) -> None:
        if self.job == "undo":
            self.status.set("Undo   " + result, "done", 100)
        else:
            if self.job == "run" and result.journal:
                core.save_journal(self.settings.undo_path(self.tool.key), self.tool.name, Path(self.folder.folder()),
                                  result.journal)
            tone = "warn" if result.summary.startswith("Stopped") else ("error" if result.errors else "done")
            self.status.set(("Preview   " if self.job == "preview" else "Result   ") + result.summary, tone, 100)
        self.lock(False)

    def on_failed(self, message: str) -> None:
        self.status.set(message, "error")
        self.lock(False)

    def refresh_undo(self) -> None:
        data = core.load_journal(self.settings.undo_path(self.tool.key))
        self.undo_btn.setEnabled(bool(data) and not self.busy)
        self.undo_btn.setToolTip(f"Puts back the last run on {data['root']}" if data else "Run the tool first")

    # ------------------------------------------------------------ window events
    def fit_height(self) -> None:
        """Keep the window tall enough that no control gets squashed, as far as the screen allows."""
        lay = self.layout()
        lay.activate()
        need = lay.totalHeightForWidth(self.width()) if lay.hasHeightForWidth() else lay.totalMinimumSize().height()
        low = min(need, self.screen().availableGeometry().height() - 40)  # 40 leaves room for the title bar
        if low != self.minimumHeight():
            self.setMinimumHeight(low)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, self.fit_height)  # narrower means more lines of text, so more height

    def dragEnterEvent(self, e):
        if w.dropped_folder(e):
            e.acceptProposedAction()

    def dropEvent(self, e):
        f = w.dropped_folder(e)
        if f and not self.busy:
            self.folder.use(f)

    def closeEvent(self, e):
        if self.busy:
            QMessageBox.warning(self, "FileBox", "Wait for the task to finish or cancel it first.")
            e.ignore()
            return
        try:
            if self.kind != core.UNIFIED_RENAMER or self.settings.data.get("auto_save", True):
                self.save_options()
        except OSError:
            if QMessageBox.question(self, "FileBox", "Could not save settings. Close without saving?") != QMessageBox.Yes:
                e.ignore()
                return
        e.accept()
