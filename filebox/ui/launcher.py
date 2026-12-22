"""The FileBox launcher: search, folder for all tools, tabs, tool cards and chains."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from .. import core
from . import widgets as w
from .chains import ChainsWindow
from .toolwin import ToolWindow


class Launcher(QWidget):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setWindowTitle("FileBox")
        self.setWindowIcon(w.icon("box"))
        self.setAcceptDrops(True)
        self.tab = "all"
        self.windows: dict = {}
        self.chains_win = None
        self.build()
        self.resize(1000, 900)
        self.setMinimumSize(760, 620)
        for keys in ("Ctrl+K", "Ctrl+F"):
            QShortcut(QKeySequence(keys), self, activated=lambda: (self.search.setFocus(), self.search.selectAll()))
        QShortcut(QKeySequence("Escape"), self, activated=lambda: self.search.clear())
        steps = [(self.search, "Find a tool", "Type part of a tool’s name here. Ctrl K jumps straight to this box."),
                 (self.folder_panel, "Set the folder once", "Pick a folder here and every tool opens on it. "
                  "Your recent folders sit underneath."),
                 (self.tabs_box, "Stars and chains", "Starred keeps your favourite tools. Chains runs several tools "
                  "in a row on one folder."),
                 (self.body, "Open a tool", "Press Open on any card. Each tool shows its own short guide the first time.")]
        self.guide = w.Guide(self, settings, "launcher", steps)
        self.refresh()
        self.guide.start_if_new()

    def build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 28)
        root.setSpacing(18)
        head = QHBoxLayout()
        head.setSpacing(16)
        head.addWidget(w.image_label("box", 55))
        head.addWidget(w.label("FileBox", "h1"))
        head.addStretch(1)
        head.addWidget(w.button("Show guide", slot=lambda: self.guide.start()))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search tools")
        self.search.setAccessibleName("Search tools")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(w.icon("searchoff"), QLineEdit.LeadingPosition)
        self.search.setFixedWidth(340)
        self.search.textChanged.connect(lambda _: self.refresh())
        head.addWidget(self.search)
        kbd = w.label("Ctrl K", "kbd")
        kbd.setFixedHeight(26)
        head.addWidget(kbd)
        root.addLayout(head)

        self.folder_panel = w.frame("panel")
        fp = QVBoxLayout(self.folder_panel)
        fp.setContentsMargins(18, 14, 18, 14)
        fp.setSpacing(6)
        self.folder = w.FolderPicker(self.settings, "Folder for all tools")
        self.folder.set_folder(self.settings.data.get("folder_all", ""))
        self.folder.changed.connect(self.folder_changed)
        fp.addWidget(self.folder)
        fp.addWidget(w.label("Every tool you open starts on this folder.", "small"))
        root.addWidget(self.folder_panel)

        tabs_row = QHBoxLayout()
        self.tabs_box = QWidget()
        tb = QHBoxLayout(self.tabs_box)
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(4)
        self.tab_btns = {}
        for key in ("all", "stars", "chains"):
            b = w.button("", "tab", slot=lambda _=False, k=key: self.set_tab(k))
            b.setCheckable(True)
            self.tab_btns[key] = b
            tb.addWidget(b)
        tabs_row.addWidget(self.tabs_box)
        tabs_row.addStretch(1)
        self.view_box = w.frame("segbox")
        vb = QHBoxLayout(self.view_box)
        vb.setContentsMargins(3, 3, 3, 3)
        vb.setSpacing(3)
        self.grid_btn = w.button("", "seg", lambda: self.set_view("grid"), "Grid view")
        self.list_btn = w.button("", "seg", lambda: self.set_view("list"), "List view")
        for b, name in ((self.grid_btn, "Grid view"), (self.list_btn, "List view")):
            b.setCheckable(True)
            b.setFixedWidth(42)
            b.setAccessibleName(name)
            vb.addWidget(b)
        tabs_row.addWidget(self.view_box)
        root.addLayout(tabs_row)
        root.addWidget(w.hline())

        self.body = QWidget()
        self.body_lay = QGridLayout(self.body)
        self.body_lay.setContentsMargins(0, 0, 0, 0)
        self.body_lay.setSpacing(18)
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

    def refresh(self) -> None:
        stars = self.settings.data["stars"]
        counts = {"all": len(core.TOOLS), "stars": len(stars), "chains": len(self.settings.data["chains"])}
        names = {"all": "All tools", "stars": "Starred", "chains": "Chains"}
        for key, b in self.tab_btns.items():
            b.setText(f"{names[key]}   {counts[key]}")
            b.setChecked(key == self.tab)
        view = self.settings.data.get("view", "grid")
        self.grid_btn.setChecked(view == "grid")
        self.list_btn.setChecked(view == "list")
        self.grid_btn.setIcon(w.icon("gridon" if view == "grid" else "gridoff"))
        self.list_btn.setIcon(w.icon("liston" if view == "list" else "listoff"))
        self.view_box.setVisible(self.tab != "chains")
        self.clear_body()
        if self.tab == "chains":
            self.draw_chains()
            return
        words = self.search.text().lower().split()
        showing = [i for i, t in enumerate(core.TOOLS)
                   if (self.tab == "all" or i in stars) and all(x in (t.name + " " + t.desc).lower() for x in words)]
        if not showing:
            self.draw_empty(bool(words))
            return
        for n, i in enumerate(showing):
            if view == "grid":
                self.body_lay.addWidget(self.tool_card(i), n // 3, n % 3)
            else:
                self.body_lay.addWidget(self.tool_row(i), n, 0)
        rows = (len(showing) + 2) // 3 if view == "grid" else len(showing)
        self.body_lay.setRowStretch(rows, 1)

    def star_button(self, i: int, size: int):
        on = i in self.settings.data["stars"]
        b = w.button("", "icon", lambda: self.toggle_star(i), ("Unstar " if on else "Star ") + core.TOOLS[i].name)
        b.setAccessibleName(("Unstar " if on else "Star ") + core.TOOLS[i].name)
        b.setIcon(w.icon("stargold" if on else "staroff"))
        b.setIconSize(QSize(size, size))
        b.setFixedSize(44, 44)
        return b

    def open_button(self, i: int):
        b = w.button("Open", "link", lambda: self.open_tool(i))
        b.setIcon(w.icon("arrowblue"))
        b.setLayoutDirection(Qt.RightToLeft)
        return b

    def tool_card(self, i: int):
        t = core.TOOLS[i]
        card = w.frame("card")
        card.setMinimumHeight(200)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 18, 14, 14)
        lay.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(w.image_label(str(i), 64), 0, Qt.AlignTop)
        top.addStretch(1)
        top.addWidget(self.star_button(i, 22), 0, Qt.AlignTop)
        lay.addLayout(top)
        name = w.label(t.name)
        name.setStyleSheet("font-size:17px;font-weight:700;")
        lay.addWidget(name)
        lay.addWidget(w.label(t.desc, "dim", wrap=True), 1)
        lay.addWidget(self.open_button(i), 0, Qt.AlignLeft)
        return card

    def tool_row(self, i: int):
        t = core.TOOLS[i]
        row = w.frame("card")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(16, 8, 12, 8)
        lay.setSpacing(14)
        lay.addWidget(w.image_label(str(i), 44))
        text = QVBoxLayout()
        text.setSpacing(0)
        name = w.label(t.name)
        name.setStyleSheet("font-size:15px;font-weight:700;")
        text.addWidget(name)
        text.addWidget(w.label(t.desc, "dim"))
        lay.addLayout(text, 1)
        lay.addWidget(self.star_button(i, 20))
        lay.addWidget(self.open_button(i))
        return row

    def draw_empty(self, searching: bool) -> None:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(8)
        lay.addWidget(w.image_label("searchoff" if searching else "staroff", 40), 0, Qt.AlignHCenter)
        title = w.label("No matching tools" if searching else "No starred tools yet")
        title.setStyleSheet("font-size:20px;font-weight:700;")
        lay.addWidget(title, 0, Qt.AlignHCenter)
        lay.addWidget(w.label("Try another name or clear the search." if searching
                              else "Select the star on a tool to keep it here.", "dim"), 0, Qt.AlignHCenter)
        b = w.button("Clear search" if searching else "Browse tools",
                     slot=(lambda: self.search.clear()) if searching else (lambda: self.set_tab("all")))
        b.setFixedWidth(160)
        lay.addWidget(b, 0, Qt.AlignHCenter)
        self.body_lay.addWidget(box, 0, 0, 1, 3)
        self.body_lay.setRowStretch(0, 1)

    def draw_chains(self) -> None:
        chains = self.settings.data["chains"]
        n = 0
        for n, chain in enumerate(chains):
            card = w.frame("card")
            card.setMinimumHeight(180)
            lay = QVBoxLayout(card)
            lay.setContentsMargins(20, 18, 18, 14)
            lay.setSpacing(8)
            icons = QHBoxLayout()
            icons.setSpacing(6)
            for step in chain["steps"]:
                icons.addWidget(w.image_label(str(step["tool"]), 36))
            icons.addStretch(1)
            lay.addLayout(icons)
            name = w.label(chain["name"] or "Untitled chain")
            name.setStyleSheet("font-size:17px;font-weight:700;")
            lay.addWidget(name)
            text = "  →  ".join(f"{core.TOOLS[s['tool']].name} ({core.describe_options(s['tool'], s.get('options'))})"
                                for s in chain["steps"]) or "No steps yet"
            lay.addWidget(w.label(text, "dim", wrap=True), 1)
            b = w.button("Open", "link", lambda _=False, k=n: self.open_chains(k))
            b.setIcon(w.icon("arrowblue"))
            b.setLayoutDirection(Qt.RightToLeft)
            lay.addWidget(b, 0, Qt.AlignLeft)
            self.body_lay.addWidget(card, n // 2, n % 2)
        new = w.frame("newchain")
        new.setMinimumHeight(180)
        nl = QVBoxLayout(new)
        nb = w.button("+  New chain", "link", lambda: self.open_chains(-1))
        nb.setStyleSheet("font-size:15px;")
        nl.addWidget(nb, 0, Qt.AlignCenter)
        pos = len(chains)
        self.body_lay.addWidget(new, pos // 2, pos % 2)
        self.body_lay.setRowStretch(pos // 2 + 1, 1)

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
