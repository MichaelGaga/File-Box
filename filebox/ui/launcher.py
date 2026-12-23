"""The FileBox launcher: search, folder for all tools, tabs, tool cards and chains."""
from __future__ import annotations

import os

from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from .. import __version__, core, paths, updater
from . import art, theme, widgets as w
from .chains import ChainsWindow
from .toolwin import ToolWindow, Worker


class Launcher(QWidget):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.setObjectName("launcher")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#launcher {{ background: {theme.DARK}; }}")
        self.setWindowTitle("FileBox")
        self.setWindowIcon(QIcon(str(paths.asset("icon.ico"))))  # the original FileBox logo, same as the exe
        self.setAcceptDrops(True)
        self.tab = "all"
        self.windows: dict = {}
        self.chains_win = None
        self.build()
        self.resize(1000, 880)
        self.setMinimumWidth(860)  # height follows the content, so the cards never squash
        for keys in ("Ctrl+K", "Ctrl+F"):
            QShortcut(QKeySequence(keys), self, activated=lambda: (self.search.setFocus(), self.search.selectAll()))
        QShortcut(QKeySequence("Escape"), self, activated=lambda: self.search.clear())
        steps = [(self.searchbox, "Find a tool", "Type part of a tool’s name here. Ctrl K jumps straight to this box."),
                 (self.folder_panel, "Set the folder once", "Pick a folder here and every tool opens on it. "
                  "Your recent folders sit underneath."),
                 (self.tabs_box, "Stars and chains", "Starred keeps your favourite tools. Chains runs several tools "
                  "in a row on one folder."),
                 (self.body, "Open a tool", "Press Open on any card. Each tool shows its own short guide the first time.")]
        self.guide = w.Guide(self, settings, "launcher", steps, theme.CREAM, anchor=self.guide_spot)
        self.refresh()
        self.guide.start_if_new()
        self.release = None
        self.updating = False
        if paths.frozen() and os.environ.get("FILEBOX_NO_UPDATE_CHECK") != "1":
            QTimer.singleShot(2500, lambda: self.check_updates(quiet=True))

    def build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 22, 32, 26)
        root.setSpacing(0)
        head = QHBoxLayout()
        head.setSpacing(18)
        head.addWidget(w.image_label("box", 66), 0, Qt.AlignVCenter)
        title = w.label("FileBox")
        title.setStyleSheet("font-family:'Barlow Condensed';font-size:66px;font-weight:600;")
        head.addWidget(title, 0, Qt.AlignVCenter)
        head.addStretch(1)
        self.update_btn = w.button("Check for updates", "band", lambda: self.check_updates(quiet=False),
                                   f"You have FileBox {__version__}. Looks for a newer one on GitHub.")
        head.addWidget(self.update_btn, 0, Qt.AlignVCenter)
        head.addWidget(w.button("Show guide", "band", lambda: self.guide.start(),
                                "Walks you through the launcher step by step"), 0, Qt.AlignVCenter)
        head.addSpacing(10)
        self.searchbox = w.frame("searchbox")
        self.searchbox.setFixedWidth(360)
        sb = QHBoxLayout(self.searchbox)
        sb.setContentsMargins(2, 0, 2, 8)
        sb.setSpacing(12)
        glass = QLabel()
        glass.setPixmap(art.line_pixmap("search", 22, theme.CREAM))
        glass.setFixedSize(22, 22)
        sb.addWidget(glass, 0, Qt.AlignVCenter)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search tools")
        self.search.setAccessibleName("Search tools")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(lambda _: self.refresh())
        sb.addWidget(self.search, 1, Qt.AlignVCenter)
        kbd = w.label("Ctrl K", "kbd")
        kbd.setMinimumWidth(kbd.sizeHint().width() + 4)
        kbd.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        sb.addWidget(kbd, 0, Qt.AlignVCenter)
        head.addWidget(self.searchbox, 0, Qt.AlignVCenter)
        root.addLayout(head)
        root.addSpacing(4)

        self.update_bar = w.frame("updateBar")
        self.update_bar.setAttribute(Qt.WA_StyledBackground, True)
        ub = QHBoxLayout(self.update_bar)
        ub.setContentsMargins(16, 8, 10, 8)
        ub.setSpacing(12)
        self.update_msg = w.label("", wrap=True)
        self.update_msg.setStyleSheet("font-weight:700;")
        ub.addWidget(self.update_msg, 1)
        self.update_later = w.button("Later", "link", self.hide_update_bar)
        ub.addWidget(self.update_later)
        self.update_go = w.button("Update now", "primary", self.update_now)
        ub.addWidget(self.update_go)
        self.update_bar.hide()
        root.addWidget(self.update_bar)
        root.addSpacing(18)

        self.folder_panel = QWidget()
        fp = QVBoxLayout(self.folder_panel)
        fp.setContentsMargins(0, 0, 0, 0)
        fp.setSpacing(0)
        self.folder = w.FolderPicker(self.settings, "Folder for all tools")
        self.folder.set_folder(self.settings.data.get("folder_all", ""))
        self.folder.changed.connect(self.folder_changed)
        fp.addWidget(self.folder)
        root.addWidget(self.folder_panel)
        root.addSpacing(18)

        tabs_row = QHBoxLayout()
        self.tabs_box = QWidget()
        tb = QHBoxLayout(self.tabs_box)
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(46)
        self.tab_btns = {}
        for key in ("all", "stars", "chains"):
            b = w.button("", "tab", slot=lambda _=False, k=key: self.set_tab(k))
            b.setCheckable(True)
            self.tab_btns[key] = b
            tb.addWidget(b)
        tabs_row.addWidget(self.tabs_box)
        tabs_row.addStretch(1)
        self.view_box = QWidget()
        vb = QHBoxLayout(self.view_box)
        vb.setContentsMargins(0, 0, 0, 0)
        vb.setSpacing(10)
        self.grid_btn = w.button("", "view", lambda: self.set_view("grid"), "Grid view")
        self.list_btn = w.button("", "view", lambda: self.set_view("list"), "List view")
        for b, name in ((self.grid_btn, "Grid view"), (self.list_btn, "List view")):
            b.setCheckable(True)
            b.setFixedSize(38, 38)
            b.setIconSize(QSize(22, 22))
            b.setAccessibleName(name)
            vb.addWidget(b)
        tabs_row.addWidget(self.view_box)
        root.addLayout(tabs_row)
        root.addSpacing(20)

        self.body = QWidget()
        self.body_lay = QGridLayout(self.body)
        self.body_lay.setContentsMargins(0, 0, 0, 0)
        self.body_lay.setHorizontalSpacing(18)
        self.body_lay.setVerticalSpacing(18)
        root.addWidget(self.body, 1)

    # ------------------------------------------------------------ state
    def folder_changed(self, folder: str) -> None:
        self.settings.data["folder_all"] = folder.strip()
        self.settings.save()

    def set_tab(self, key: str) -> None:
        self.tab = key
        self.refresh()

    def set_view(self, view: str) -> None:
        self.settings.data["view"] = view
        self.settings.save()
        self.refresh()

    def toggle_star(self, i: int) -> None:
        stars = self.settings.data["stars"]
        if i in stars:
            stars.remove(i)
        else:
            stars.append(i)
        self.settings.save()
        self.refresh()

    # ------------------------------------------------------------ drawing
    def clear_body(self) -> None:
        while self.body_lay.count():
            item = self.body_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for r in range(self.body_lay.rowCount()):
            self.body_lay.setRowStretch(r, 0)
        for c in range(self.body_lay.columnCount()):
            self.body_lay.setColumnStretch(c, 0)

    def refresh(self) -> None:
        stars = self.settings.data["stars"]
        counts = {"all": len(core.TOOLS), "stars": len(stars), "chains": len(self.settings.data["chains"])}
        names = {"all": "All tools", "stars": "Starred", "chains": "Chains"}
        for key, b in self.tab_btns.items():
            b.setText(f"{names[key]}  {counts[key]}")
            b.setChecked(key == self.tab)
        view = self.settings.data.get("view", "grid")
        self.grid_btn.setChecked(view == "grid")
        self.list_btn.setChecked(view == "list")
        self.grid_btn.setIcon(art.line_icon("grid", 22, theme.INK if view == "grid" else theme.CREAM))
        self.list_btn.setIcon(art.line_icon("list", 22, theme.INK if view == "list" else theme.CREAM))
        self.view_box.setVisible(self.tab != "chains")
        self.clear_body()
        if self.tab == "chains":
            self.draw_chains()
            return
        words = self.search.text().lower().split()
        showing = [i for i in core.MENU_ORDER for t in (core.TOOLS[i],)
                   if (self.tab == "all" or i in stars) and all(x in (t.name + " " + t.desc).lower() for x in words)]
        if not showing:
            self.draw_empty(bool(words))
            return
        for n, i in enumerate(showing):
            if view == "grid":
                self.body_lay.addWidget(self.tool_card(i, ("left", "center", "right")[n % 3]), n // 3, n % 3)
            else:
                self.body_lay.addWidget(self.tool_row(i), n, 0)
        rows = (len(showing) + 2) // 3 if view == "grid" else len(showing)
        self.body_lay.setRowStretch(rows, 1)
        if view == "grid":
            for c in range(3):
                self.body_lay.setColumnStretch(c, 1)

    def star_button(self, i: int, size: int):
        on = i in self.settings.data["stars"]
        b = w.button("", "icon", lambda: self.toggle_star(i), ("Unstar " if on else "Star ") + core.TOOLS[i].name)
        b.setAccessibleName(("Unstar " if on else "Star ") + core.TOOLS[i].name)
        b.setIcon(art.line_icon("star", size, theme.INK, on))
        b.setIconSize(QSize(size, size))
        b.setFixedSize(size + 16, size + 16)
        return b

    def open_button(self, slot, text: str = "Open"):
        b = w.button(text, "open", slot)
        b.setIcon(art.line_icon("arrow", 16, theme.INK))
        b.setIconSize(QSize(16, 16))
        b.setLayoutDirection(Qt.RightToLeft)
        return b

    def tool_card(self, i: int, tab: str = "left"):
        t = core.TOOLS[i]
        card = w.TabCard(theme.ACCENTS[i], t.name, tab)
        card.setMinimumSize(250, 262)
        top = QHBoxLayout()
        top.addWidget(w.AnimIcon(i, 100, hover_on=card, on_click=lambda: self.open_tool(i), tip=f"Open {t.name}"),
                      0, Qt.AlignTop)
        top.addStretch(1)
        top.addWidget(self.star_button(i, 28), 0, Qt.AlignTop)
        card.body.addLayout(top)
        card.body.addStretch(1)
        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        desc = w.label(t.desc, wrap=True)
        desc.setStyleSheet("font-size:16px;")
        bottom.addWidget(desc, 1, Qt.AlignBottom)
        bottom.addWidget(self.open_button(lambda: self.open_tool(i)), 0, Qt.AlignBottom)
        card.body.addLayout(bottom)
        return card

    def tool_row(self, i: int):
        t = core.TOOLS[i]
        row = w.ClickRow()
        row.setToolTip(f"Open {t.name}")
        row.clicked.connect(lambda: self.open_tool(i))
        row.setAttribute(Qt.WA_StyledBackground, True)
        row.setStyleSheet(f"QFrame#cardBody {{ background: {theme.ACCENTS[i]}; }}")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(16)
        lay.addWidget(w.AnimIcon(i, 46, hover_on=row))
        text = QVBoxLayout()
        text.setSpacing(0)
        name = w.label(t.name)
        name.setStyleSheet("font-family:'Barlow Condensed';font-size:26px;font-weight:600;")
        text.addWidget(name)
        text.addWidget(w.label(t.desc))
        lay.addLayout(text, 1)
        lay.addWidget(self.star_button(i, 24))
        lay.addWidget(self.open_button(lambda: self.open_tool(i)))
        return row

    def draw_empty(self, searching: bool) -> None:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(8)
        mark = QLabel()
        mark.setPixmap(art.line_pixmap("search" if searching else "star", 44, theme.CREAM))
        lay.addWidget(mark, 0, Qt.AlignHCenter)
        lay.addWidget(w.label("No matching tools" if searching else "No starred tools yet", "empty"), 0, Qt.AlignHCenter)
        lay.addWidget(w.label("Try another name or clear the search." if searching
                              else "Select the star on a tool to keep it here.", "grey"), 0, Qt.AlignHCenter)
        lay.addSpacing(8)
        b = w.button("Clear search" if searching else "Browse tools",
                     slot=(lambda: self.search.clear()) if searching else (lambda: self.set_tab("all")))
        b.setFixedWidth(160)
        lay.addWidget(b, 0, Qt.AlignHCenter)
        self.body_lay.addWidget(box, 0, 0, 1, 3)
        self.body_lay.setRowStretch(0, 1)

    def draw_chains(self) -> None:
        chains = self.settings.data["chains"]
        for n, chain in enumerate(chains):
            card = w.TabCard(theme.CHAINS, chain["name"] or "Untitled chain", ("left", "center", "right")[n % 3])
            card.setMinimumSize(250, 262)
            icons = QHBoxLayout()
            icons.setSpacing(6)
            for step in chain["steps"]:
                icons.addWidget(w.tile_label(step["tool"], 40))
            if not chain["steps"]:
                icons.addWidget(w.AnimIcon("chain", 60, hover_on=card, on_click=lambda _=False, k=n: self.open_chains(k),
                                           tip="Open this chain"))
            icons.addStretch(1)
            card.body.addLayout(icons)
            card.body.addSpacing(6)
            n_steps = len(chain["steps"])
            text = "  →  ".join(core.TOOLS[s_["tool"]].name for s_ in chain["steps"]) or "No steps yet"
            steps_lbl = w.label(text, wrap=True)
            steps_lbl.setStyleSheet("font-size:15px;font-weight:600;")
            card.body.addWidget(steps_lbl)
            card.body.addStretch(1)
            bottom = QHBoxLayout()
            bottom.addWidget(w.label(f"{n_steps} step{'' if n_steps == 1 else 's'}"), 1, Qt.AlignBottom)
            bottom.addWidget(self.open_button(lambda _=False, k=n: self.open_chains(k)), 0, Qt.AlignBottom)
            card.body.addLayout(bottom)
            self.body_lay.addWidget(card, n // 3, n % 3)
        pos = len(chains)
        new = w.TabCard(theme.CREAM, "New chain", ("left", "center", "right")[pos % 3], dashed=True)
        new.setMinimumSize(250, 262)
        new.body.addStretch(1)
        nb = w.button("+  Make a chain", "newchain", lambda: self.open_chains(-1))
        new.body.addWidget(nb, 0, Qt.AlignCenter)
        hint = w.label("Run several tools in a row on one folder.", "grey", wrap=True)
        hint.setAlignment(Qt.AlignCenter)
        new.body.addWidget(hint)
        new.body.addStretch(1)
        self.body_lay.addWidget(new, pos // 3, pos % 3)
        for c in range(3):
            self.body_lay.setColumnStretch(c, 1)
        self.body_lay.setRowStretch(pos // 3 + 1, 1)

    # ------------------------------------------------------------ opening windows
    def start_folder(self) -> str:
        return self.settings.data.get("folder_all", "")

    def open_tool(self, i: int):
        win = self.windows.get(i)
        if win is None or not win.isVisible():
            win = ToolWindow(i, self.settings, self.start_folder())
            self.windows[i] = win
        win.show()
        win.raise_()
        win.activateWindow()
        return win

    def open_chains(self, index: int = 0):
        if self.chains_win is None or not self.chains_win.isVisible():
            self.chains_win = ChainsWindow(self.settings, self.start_folder(), on_change=self.refresh)
        if index < 0:
            self.chains_win.new_chain()
        else:
            self.chains_win.select(index)
        self.chains_win.show()
        self.chains_win.raise_()
        self.chains_win.activateWindow()
        return self.chains_win

    def dragEnterEvent(self, e):
        if w.dropped_folder(e):
            e.acceptProposedAction()

    def dropEvent(self, e):
        f = w.dropped_folder(e)
        if f:
            self.folder.use(f)

    def guide_spot(self, size):
        """The guide sits in the open space of the tabs row, between the tabs and the view buttons."""
        from PySide6.QtCore import QPoint
        left = self.tabs_box.mapTo(self, self.tabs_box.rect().topRight()).x() + 40
        right = self.view_box.mapTo(self, self.view_box.rect().topLeft()).x() - 40
        top = self.tabs_box.mapTo(self, self.tabs_box.rect().topLeft()).y() - 8
        x = left + max(0, (right - left - size.width()) // 2)
        x = min(x, self.width() - size.width() - 28)
        return QPoint(x, top)

    # ------------------------------------------------------------ updates
    def show_update_bar(self, text: str, go: str = "", later: str = "Later") -> None:
        self.update_msg.setText(text)
        self.update_go.setVisible(bool(go))
        self.update_go.setText(go)
        self.update_later.setText(later)
        self.update_later.setEnabled(True)
        self.update_go.setEnabled(True)
        self.update_bar.show()

    def hide_update_bar(self) -> None:
        if not self.updating:
            self.update_bar.hide()

    def check_updates(self, quiet: bool) -> None:
        if self.updating:
            return
        if not quiet:
            self.show_update_bar("Looking for a newer FileBox…", later="Close")
        self.update_btn.setEnabled(False)
        worker = Worker()
        worker.done.connect(lambda rel: self.on_checked(rel, quiet))
        worker.failed.connect(lambda _m: self.on_checked(None, quiet))
        self._check_worker = worker
        worker.start(updater.check)

    def on_checked(self, rel, quiet: bool) -> None:
        self.update_btn.setEnabled(True)
        self.release = rel
        if rel and updater.is_newer(rel.version):
            self.show_update_bar(f"FileBox {rel.version} is ready. You have {__version__}.", "Update now")
        elif quiet:
            return
        elif rel:
            self.show_update_bar(f"You have the newest FileBox ({__version__}).", later="Close")
        else:
            self.show_update_bar("Couldn't reach GitHub just now. Check your internet and try again.", later="Close")

    def update_now(self) -> None:
        rel = self.release
        if rel is None or self.updating:
            return
        busy = [x for x in list(self.windows.values()) + [self.chains_win] if x is not None and x.isVisible() and x.busy]
        if busy:
            self.show_update_bar("Let the running tool finish first, then press Update now.", "Update now")
            return
        if not paths.frozen():  # running from source: nothing to swap, show the release instead
            QDesktopServices.openUrl(QUrl(rel.page))
            return
        self.updating = True
        self.update_go.setEnabled(False)
        self.update_later.setEnabled(False)
        self.update_msg.setText(f"Downloading FileBox {rel.version}…  0%")
        worker = Worker()
        worker.progress.connect(lambda pct, _n: self.update_msg.setText(f"Downloading FileBox {rel.version}…  {pct}%"))
        worker.done.connect(self.on_downloaded)
        worker.failed.connect(self.on_update_failed)
        self._update_worker = worker
        worker.start(lambda: updater.prepare(rel, lambda pct: worker.progress.emit(pct, 100)))

    def on_downloaded(self, script) -> None:
        self.update_msg.setText("Installing the update. FileBox will open again in a moment…")
        try:
            updater.launch(script)
        except OSError as exc:
            self.on_update_failed(f"Couldn't start the update. {exc}")
            return
        self.updating = False
        QTimer.singleShot(600, lambda: (self.close(), QApplication.instance().quit()))

    def on_update_failed(self, message: str) -> None:
        self.updating = False
        self.show_update_bar(f"The update didn't finish. {message}", "Try again")

    def closeEvent(self, e):
        busy = [x for x in list(self.windows.values()) + [self.chains_win] if x is not None and x.isVisible() and x.busy]
        if busy:
            QMessageBox.warning(self, "FileBox", "Wait for the task to finish or cancel it first.")
            e.ignore()
            return
        for x in list(self.windows.values()) + [self.chains_win]:
            if x is not None:
                x.close()
        e.accept()
