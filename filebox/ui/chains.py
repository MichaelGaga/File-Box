"""Chains: run several tools in a row on one folder, with one undo for the whole chain."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPlainTextEdit, QVBoxLayout, QWidget)

from .. import core
from . import art, theme, widgets as w
from .widgets import Band
from .toolwin import OptionsEditor, Worker

UNDO_KEY = "chains"


class StepDialog(QDialog):
    """Change one chain step's options."""

    def __init__(self, parent, kind: int, opt: dict):
        super().__init__(parent)
        self.setObjectName("root")
        self.setStyleSheet(f"QDialog#root {{ background: {theme.ACCENTS[kind]}; }}")
        self.setWindowTitle(f"{core.TOOLS[kind].name} step · FileBox")
        self.setWindowIcon(w.icon(str(kind)))
        self.kind = kind
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(12)
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(w.image_label(str(kind), 44))
        head.addWidget(w.label(core.TOOLS[kind].name + " step", "h2"), 1)
        lay.addLayout(head)
        lay.addWidget(w.label("These settings are used only when this step runs in the chain.", wrap=True))
        self.editor = OptionsEditor(kind, opt, show_rules=True)
        lay.addWidget(self.editor)
        self.strings = None
        if kind == core.UNIFIED_RENAMER:
            lay.addWidget(w.label("Custom text to remove (one per line)", "label"))
            self.strings = w.RuledEdit(170)
            self.strings.setPlainText("\n".join(core.options_for(kind, opt)["strings"]))
            lay.addWidget(self.strings)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(w.button("Cancel", slot=self.reject))
        row.addWidget(w.button("Save step", "primary", self.accept))
        lay.addLayout(row)
        self.setMinimumWidth(520)

    def value(self) -> dict:
        opt = self.editor.value()
        if self.strings is not None:
            opt["strings"] = self.strings.toPlainText().split("\n")
        return opt


class ChainsWindow(QWidget):
    def __init__(self, settings, start_folder: str = "", on_change=None):
        super().__init__()
        self.settings = settings
        self.on_change = on_change or (lambda: None)
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#root {{ background: {theme.CHAINS}; }}")
        self.setWindowTitle("Chains · FileBox")
        self.setWindowIcon(w.icon("chain"))
        self.setAcceptDrops(True)
        self.busy = False
        self.job = ""
        self.stop = threading.Event()
        self.worker = Worker()
        self.worker.line.connect(lambda t: self.log.add(t))
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.build()
        self.folder.set_folder(start_folder or settings.data.get("chains_folder", ""))
        self.refresh_list()
        self.select(0)
        self.refresh_undo()
        self.resize(1040, 1060)
        self.setMinimumSize(800, 640)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.folder.browse)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.run_click)
        QShortcut(QKeySequence("Escape"), self, activated=self.close)
        steps = [(self.list_card, "Pick or make a chain", "Your saved chains are on the left. Press New chain to start one."),
                 (self.steps_card, "Build the steps", "Add tools with the buttons under the steps. Use the arrows to "
                  "change the order, and Edit to set each step's options."),
                 (self.folder, "Choose a folder", "The whole chain runs on this folder, one step after another."),
                 (self.run_btn, "Preview, then run", "Preview shows what each step changes. Undo last run puts the "
                  "whole chain back.")]
        self.guide = w.Guide(self, settings, "chains", steps)
        self.guide.start_if_new()

    # ------------------------------------------------------------ layout
    def build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.band = Band(theme.CHAINS, "chain", "Chains", lambda: self.guide.start())
        outer.addWidget(self.band)
        root = QVBoxLayout()
        root.setContentsMargins(38, 26, 38, 22)
        root.setSpacing(0)
        outer.addLayout(root, 1)
        root.addWidget(w.label("Run several tools in a row on one folder. One undo puts the whole chain back."))
        root.addSpacing(22)

        body = QHBoxLayout()
        body.setSpacing(32)
        self.list_card = QWidget()
        self.list_card.setFixedWidth(260)
        lc = QVBoxLayout(self.list_card)
        lc.setContentsMargins(0, 0, 0, 0)
        lc.setSpacing(10)
        lc.addWidget(w.label("Saved chains", "h2"))
        self.list = QListWidget()
        self.list.setAccessibleName("Saved chains")
        self.list.currentRowChanged.connect(self.load_chain)
        lc.addWidget(self.list, 1)
        new_btn = w.button("New chain", slot=self.new_chain)
        new_btn.setIcon(art.line_icon("plus", 14))
        lc.addWidget(new_btn)
        lc.addWidget(w.button("Delete this chain", "danger", self.delete_chain), 0, Qt.AlignLeft)
        body.addWidget(self.list_card)

        right = QVBoxLayout()
        right.setSpacing(8)
        right.addWidget(w.label("Chain name", "label"))
        self.name = QLineEdit()
        self.name.setAccessibleName("Chain name")
        self.name.textEdited.connect(self.rename)
        right.addWidget(self.name)
        right.addSpacing(10)
        self.folder = w.FolderPicker(self.settings, "Folder")
        self.folder.changed.connect(lambda f: self.settings.data.__setitem__("chains_folder", f.strip()))
        right.addWidget(self.folder)
        right.addSpacing(12)

        self.steps_card = QWidget()
        sc = QVBoxLayout(self.steps_card)
        sc.setContentsMargins(0, 0, 0, 0)
        sc.setSpacing(8)
        sc.addWidget(w.label("Steps", "h2"))
        self.steps_box = QVBoxLayout()
        self.steps_box.setSpacing(6)
        sc.addLayout(self.steps_box)
        sc.addSpacing(6)
        sc.addWidget(w.label("Add a step", "label"))
        grid = QGridLayout()
        grid.setSpacing(8)
        for n, k in enumerate(core.MENU_ORDER):
            t = core.TOOLS[k]
            b = w.button(t.name, "addstep", lambda _=False, k=k: self.add_step(k), f"Add {t.name} as the last step")
            b.setIcon(QIcon(art.tile_pixmap(k, 26)))
            b.setIconSize(QSize(26, 26))
            grid.addWidget(b, n // 3, n % 3)
        sc.addLayout(grid)
        right.addWidget(self.steps_card)
        right.addSpacing(12)

        head_row = QHBoxLayout()
        head_row.addWidget(w.label("Activity", "h2"))
        head_row.addStretch(1)
        head_row.addWidget(w.label("Preview shows what each step changes", "small"), 0, Qt.AlignBottom)
        right.addLayout(head_row)
        self.log = w.LogView(140)
        right.addWidget(self.log, 1)
        body.addLayout(right, 1)
        root.addLayout(body, 1)
        root.addSpacing(24)

        self.status = w.StatusBar()
        root.addWidget(self.status)
        root.addSpacing(18)
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(w.button("Clear log", "link", self.clear_log))
        row.addStretch(1)
        self.undo_btn = w.button("Undo last run", slot=self.undo_click)
        row.addWidget(self.undo_btn)
        self.preview_btn = w.button("Preview chain", slot=lambda: self.begin("preview"))
        row.addWidget(self.preview_btn)
        row.addWidget(w.button("Close", slot=self.close))
        self.run_btn = w.button("Run chain", "primary", self.run_click, tip="Ctrl+Enter")
        row.addWidget(self.run_btn)
        root.addLayout(row)

    # ------------------------------------------------------------ chain list
    @property
    def chains(self) -> list:
        return self.settings.data["chains"]

    def current(self) -> dict | None:
        i = self.list.currentRow()
        return self.chains[i] if 0 <= i < len(self.chains) else None

    def save(self) -> None:
        self.settings.save()
        self.on_change()

    def refresh_list(self) -> None:
        row = self.list.currentRow()
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.chains:
            n = len(c["steps"])
            self.list.addItem(QListWidgetItem(f"{c['name'] or 'Untitled chain'}\n{n} step{'' if n == 1 else 's'}"))
        self.list.blockSignals(False)
        if self.chains:
            self.list.setCurrentRow(min(max(row, 0), len(self.chains) - 1))

    def select(self, index: int) -> None:
        if 0 <= index < len(self.chains):
            self.list.setCurrentRow(index)
        self.load_chain(self.list.currentRow())

    def load_chain(self, _row: int) -> None:
        c = self.current()
        self.name.setText(c["name"] if c else "")
        self.name.setEnabled(c is not None)
        self.draw_steps()

    def new_chain(self) -> None:
        self.chains.append({"name": "New chain", "steps": []})
        self.save()
        self.refresh_list()
        self.list.setCurrentRow(len(self.chains) - 1)
        self.name.setFocus()
        self.name.selectAll()

    def delete_chain(self) -> None:
        c = self.current()
        if c is None or self.busy:
            return
        if QMessageBox.question(self, "FileBox", f"Delete the chain “{c['name']}”? Your files aren't touched.") != QMessageBox.Yes:
            return
        self.chains.remove(c)
        self.save()
        self.refresh_list()
        self.load_chain(self.list.currentRow())
        self.status.set("Chain deleted", "")

    def rename(self, text: str) -> None:
        c = self.current()
        if c is not None:
            c["name"] = text
            self.save()
            item = self.list.currentItem()
            n = len(c["steps"])
            item.setText(f"{text or 'Untitled chain'}\n{n} step{'' if n == 1 else 's'}")

    # ------------------------------------------------------------ steps
    def draw_steps(self) -> None:
        while self.steps_box.count():
            item = self.steps_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        c = self.current()
        steps = c["steps"] if c else []
        if not steps:
            self.steps_box.addWidget(w.label("No steps yet. Add a tool below." if c else "Make a chain to add steps."))
        for i, step in enumerate(steps):
            row = w.frame("stepRow")
            row.setAttribute(Qt.WA_StyledBackground, True)
            row.setMinimumHeight(58)
            lay = QHBoxLayout(row)
            lay.setContentsMargins(10, 6, 10, 6)
            lay.setSpacing(12)
            num = w.label(str(i + 1))
            num.setFixedSize(28, 28)
            num.setAlignment(Qt.AlignCenter)
            num.setStyleSheet(f"background:{theme.INK};color:{theme.CREAM};font-size:14px;font-weight:700;")
            lay.addWidget(num)
            lay.addWidget(w.tile_label(step["tool"], 36))
            text = QVBoxLayout()
            text.setSpacing(0)
            name = w.label(core.TOOLS[step["tool"]].name)
            name.setStyleSheet("font-size:15px;font-weight:700;")
            text.addWidget(name)
            text.addWidget(w.label(core.describe_options(step["tool"], step.get("options")), "small"))
            lay.addLayout(text, 1)
            for label_, tip, fn in (("Edit", f"Change step {i + 1}'s options", lambda _=False, i=i: self.edit_step(i)),
                                    ("↑", f"Move step {i + 1} up", lambda _=False, i=i: self.move_step(i, -1)),
                                    ("↓", f"Move step {i + 1} down", lambda _=False, i=i: self.move_step(i, 1)),
                                    ("✕", f"Remove step {i + 1}", lambda _=False, i=i: self.remove_step(i))):
                b = w.button(label_, "small", fn, tip)
                b.setAccessibleName(tip)
                b.setFixedHeight(36)
                if label_ != "Edit":
                    b.setFixedWidth(40)
                    b.setStyleSheet("font-size:17px;padding:0;")
                lay.addWidget(b)
            self.steps_box.addWidget(row)

    def add_step(self, kind: int) -> None:
        c = self.current()
        if c is None:
            self.new_chain()
            c = self.current()
        opt = self.settings.tool_options(kind)
        opt.pop("last_folder", None)
        c["steps"].append({"tool": kind, "options": opt})
        self.save()
        self.refresh_list()
        self.draw_steps()

    def edit_step(self, i: int) -> None:
        step = self.current()["steps"][i]
        dlg = StepDialog(self, step["tool"], step.get("options") or {})
        if dlg.exec() == QDialog.Accepted:
            step["options"] = dlg.value()
            self.save()
            self.draw_steps()

    def move_step(self, i: int, d: int) -> None:
        steps = self.current()["steps"]
        j = i + d
        if 0 <= j < len(steps):
            steps[i], steps[j] = steps[j], steps[i]
            self.save()
            self.draw_steps()

    def remove_step(self, i: int) -> None:
        self.current()["steps"].pop(i)
        self.save()
        self.refresh_list()
        self.draw_steps()

    # ------------------------------------------------------------ running
    def clear_log(self) -> None:
        if not self.busy:
            self.log.clear()
            self.status.set("Ready", "", 0)

    def on_progress(self, i: int, n: int) -> None:
        self.status.set(f"{'Previewing' if self.job == 'preview' else 'Running'} step {min(i + 1, n)} / {n}", "busy",
                        int(i * 100 / n) if n else 100)

    def lock(self, on: bool) -> None:
        self.busy = on
        for b in (self.preview_btn, self.undo_btn, self.folder.browse_btn):
            b.setEnabled(not on)
        self.steps_card.setEnabled(not on)
        self.list_card.setEnabled(not on)
        self.run_btn.setText("Cancel" if on else "Run chain")
        self.band.icon.set_looping(on)
        if not on:
            self.refresh_undo()

    def begin(self, job: str) -> None:
        if self.busy:
            return
        folder = self.folder.folder()
        c = self.current()
        if job != "undo":
            if not os.path.isdir(folder):
                self.status.set("Select an existing folder first.", "warn")
                return
            if not c or not c["steps"]:
                self.status.set("Add at least one step first.", "warn")
                return
            self.settings.remember_folder(os.path.normpath(folder))
            self.folder.refresh_recent()
        self.job = job
        self.stop.clear()
        self.log.clear()
        self.lock(True)
        self.status.set("Starting…", "busy", 0)
        if job == "undo":
            path = self.settings.undo_path(UNDO_KEY)
            self.worker.start(lambda: core.undo(path, self.worker.line.emit))
        else:
            steps = json.loads(json.dumps(c["steps"]))
            self.worker.start(lambda: core.run_chain(steps, Path(folder), job == "preview", self.stop,
                                                     self.worker.line.emit, self.worker.progress.emit))

    def run_click(self) -> None:
        if self.busy:
            self.stop.set()
            self.status.set("Stopping after the current item…", "warn")
        else:
            self.begin("run")

    def undo_click(self) -> None:
        if core.load_journal(self.settings.undo_path(UNDO_KEY)):
            self.begin("undo")

    def on_done(self, result) -> None:
        if self.job == "undo":
            self.status.set("Undo   " + result, "done", 100)
        else:
            if self.job == "run" and result.journal:
                c = self.current()
                core.save_journal(self.settings.undo_path(UNDO_KEY), c["name"] if c else "Chain",
                                  Path(self.folder.folder()), result.journal)
            tone = "warn" if result.summary.startswith("Stopped") else "done"
            self.status.set(("Preview   " if self.job == "preview" else "Result   ") + result.summary, tone, 100)
        self.lock(False)

    def on_failed(self, message: str) -> None:
        self.status.set(message, "error")
        self.lock(False)

    def refresh_undo(self) -> None:
        data = core.load_journal(self.settings.undo_path(UNDO_KEY))
        self.undo_btn.setEnabled(bool(data) and not self.busy)
        self.undo_btn.setToolTip(f"Puts back the last run of “{data['label']}”" if data else "Run a chain first")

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
        self.settings.save()
        e.accept()
