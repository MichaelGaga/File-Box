"""Building blocks shared by every FileBox window."""
from __future__ import annotations

import html
import os
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from .. import paths
from . import theme

_pix_cache: dict = {}


def pixmap(name: str, size: int) -> QPixmap:
    key = (name, size)
    if key not in _pix_cache:
        pm = QPixmap(str(paths.asset("icons", name + ".png")))
        _pix_cache[key] = pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation) if not pm.isNull() else QPixmap()
    return _pix_cache[key]


def icon(name: str) -> QIcon:
    return QIcon(str(paths.asset("icons", name + ".png")))


def image_label(name: str, size: int) -> QLabel:
    lab = QLabel()
    lab.setPixmap(pixmap(name, size))
    lab.setFixedSize(size, size)
    return lab


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    lab.setWordWrap(wrap)
    return lab


def button(text: str, name: str = "", slot=None, tip: str = "") -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    if slot:
        b.clicked.connect(slot)
    if tip:
        b.setToolTip(tip)
    return b


def frame(name: str) -> QFrame:
    f = QFrame()
    f.setObjectName(name)
    return f


def hline() -> QFrame:
    return frame("line")


def open_in_explorer(folder: str) -> None:
    if sys.platform == "win32":
        os.startfile(folder)  # noqa: S606 - opens File Explorer on the folder
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


def dropped_folder(event) -> str | None:
    md = event.mimeData()
    if md.hasUrls():
        for url in md.urls():
            p = Path(url.toLocalFile())
            if p.is_dir():
                return str(p)
            if p.is_file():
                return str(p.parent)
    return None


class Switch(QAbstractButton):
    """An on/off switch with its words beside it."""

    def __init__(self, text: str, checked: bool = False, sub: str = ""):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setText(text)
        self.sub = sub
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(52 if sub else 44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.toggled.connect(self.update)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(60 + fm.horizontalAdvance(self.text()) + 20, 52 if self.sub else 44)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - 24) // 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#458eff" if self.isChecked() else "#3c485e"))
        p.drawRoundedRect(QRectF(2, y, 44, 24), 12, 12)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(25 if self.isChecked() else 5, y + 3, 18, 18))
        if self.hasFocus():
            p.setPen(QPen(QColor(theme.BLUE), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(1, y - 1, 46, 26), 13, 13)
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(theme.TEXT))
        if self.sub:
            p.drawText(QRect(60, 4, self.width() - 60, 22), Qt.AlignLeft | Qt.AlignVCenter, self.text())
            f.setBold(False)
            f.setPixelSize(12)
            p.setFont(f)
            p.setPen(QColor(theme.DIM))
            p.drawText(QRect(60, 25, self.width() - 60, 20), Qt.AlignLeft | Qt.AlignVCenter, self.sub)
        else:
            p.drawText(QRect(60, 0, self.width() - 60, self.height()), Qt.AlignLeft | Qt.AlignVCenter, self.text())


class Segmented(QFrame):
    """A row of choices where one is picked."""
    changed = Signal(object)

    def __init__(self, options: list[tuple[object, str]], value=None):
        super().__init__()
        self.setObjectName("segbox")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(3)
        self.group = QButtonGroup(self)
        self.values = []
        for i, (val, text) in enumerate(options):
            b = button(text, "seg")
            b.setCheckable(True)
            self.group.addButton(b, i)
            self.values.append(val)
            lay.addWidget(b, 1)
        self.set(value if value is not None else options[0][0])
        self.group.idClicked.connect(lambda i: self.changed.emit(self.values[i]))

    def set(self, value) -> None:
        if value in self.values:
            self.group.button(self.values.index(value)).setChecked(True)

    def value(self):
        return self.values[self.group.checkedId()]


class DropLineEdit(QLineEdit):
    """A folder box you can drop a folder onto."""
    folderDropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)

    def dragEnterEvent(self, e):
        if dropped_folder(e):
            self.setProperty("drop", True)
            self.style().polish(self)
            e.acceptProposedAction()

    def dragLeaveEvent(self, e):
        self.setProperty("drop", False)
        self.style().polish(self)

    def dropEvent(self, e):
        self.setProperty("drop", False)
        self.style().polish(self)
        folder = dropped_folder(e)
        if folder:
            self.folderDropped.emit(folder)
            e.acceptProposedAction()


class FolderPicker(QWidget):
    """Folder label, box (with drop), Browse button and recent folders."""
    changed = Signal(str)

    def __init__(self, settings, title: str = "Folder", dialog_title: str = "Select a folder"):
        super().__init__()
        self.settings = settings
        self.dialog_title = dialog_title
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.title = label(title, "label")
        lay.addWidget(self.title)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.edit = DropLineEdit()
        self.edit.setPlaceholderText("Choose a folder, or drop one here")
        self.edit.folderDropped.connect(self.use)
        self.edit.editingFinished.connect(lambda: self._typed())
        self.edit.textChanged.connect(lambda t: self.changed.emit(t))
        self.title.setBuddy(self.edit)
        row.addWidget(self.edit, 1)
        self.browse_btn = button("Browse…", slot=self.browse, tip="Ctrl+O")
        row.addWidget(self.browse_btn)
        lay.addLayout(row)
        self.recent_row = QHBoxLayout()
        self.recent_row.setSpacing(6)
        lay.addLayout(self.recent_row)
        self.refresh_recent()

    def folder(self) -> str:
        return self.edit.text().strip()

    def set_folder(self, folder: str) -> None:
        self.edit.setText(folder)
        self.edit.setCursorPosition(len(folder))
        self.refresh_recent()

    def use(self, folder: str) -> None:
        folder = os.path.normpath(folder)
        self.set_folder(folder)
        self.settings.remember_folder(folder)
        self.refresh_recent()
        self.changed.emit(folder)

    def _typed(self) -> None:
        f = self.folder()
        if f and os.path.isdir(f):
            self.settings.remember_folder(os.path.normpath(f))
            self.refresh_recent()

    def browse(self) -> None:
        start = self.folder() if os.path.isdir(self.folder()) else str(Path.home())
        folder = QFileDialog.getExistingDirectory(self.window(), self.dialog_title, start)
        if folder:
            self.use(folder)

    def refresh_recent(self) -> None:
        while self.recent_row.count():
            item = self.recent_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        recent = self.settings.data.get("recent", [])[:5]
        if not recent:
            return
        self.recent_row.addWidget(label("Recent", "small"))
        current = os.path.normpath(self.folder()) if self.folder() else ""
        for f in recent:
            parts = Path(f).parts
            text = os.sep.join(parts[-2:]) if len(parts) > 2 else f
            text = text if len(text) <= 30 else "…" + text[-29:]
            chip = button(text, "chip", tip=f)
            chip.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            chip.setCheckable(True)
            chip.setChecked(os.path.normpath(f) == current)
            chip.clicked.connect(lambda _=False, f=f: self.use(f))
            self.recent_row.addWidget(chip)
        self.recent_row.addStretch(1)


class StatusBar(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("panel")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)
        self.dot = QLabel()
        self.dot.setFixedSize(9, 9)
        lay.addWidget(self.dot)
        self.msg = QLabel("Ready")
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg, 1)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setRange(0, 100)
        self.bar.setFixedWidth(170)
        lay.addWidget(self.bar)
        self.pct = label("0%", "small")
        self.pct.setFixedWidth(38)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self.pct)
        self.set("Ready")

    def set(self, message: str, tone: str = "", pct: int | None = None) -> None:
        color = theme.TONES.get(tone, theme.TONES[""])
        self.dot.setStyleSheet(f"background:{color};border-radius:4px;")
        self.msg.setStyleSheet(f"color:{color};font-size:13px;font-weight:600;")
        self.msg.setText(message)
        if pct is not None:
            self.bar.setValue(pct)
            self.pct.setText(f"{pct}%")


class LogView(QPlainTextEdit):
    def __init__(self, min_height: int = 200):
        super().__init__()
        self.setReadOnly(True)
        self.setMinimumHeight(min_height)
        self.setLineWrapMode(QPlainTextEdit.WidgetWidth)

    def add(self, text: str, color: str = "#d5e2f5") -> None:
        if text.startswith("Skipped"):
            color = theme.TONES["warn"]
        elif text.startswith("Error") or text.startswith("Couldn't"):
            color = theme.TONES["error"]
        self.appendHtml(f'<span style="color:{color};white-space:pre-wrap">{html.escape(text)}</span>')


class _Ring(QWidget):
    """Draws a blue ring around the control the guide is talking about."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.rect_ = QRect()

    def paintEvent(self, _):
        if self.rect_.isNull():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#80bcff"), 3))
        p.drawRoundedRect(QRectF(self.rect_).adjusted(-4, -4, 4, 4), 12, 12)


class Guide(QObject):
    """Step-by-step pop-up that points at each control. Shows the first time a window opens."""

    def __init__(self, window: QWidget, settings, key: str, steps: list[tuple]):
        super().__init__(window)
        self.window, self.settings, self.key, self.steps, self.i = window, settings, key, steps, 0
        self.ring = _Ring(window)
        self.card = frame("guide")
        self.card.setParent(window)
        self.card.setFixedWidth(340)
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)
        self.step_lbl = label("", wrap=True)
        self.step_lbl.setStyleSheet("color:#aad0ff;font-size:12px;font-weight:700;")
        self.title = label("", wrap=True)
        self.title.setStyleSheet("font-size:17px;font-weight:700;")
        self.text = label("", wrap=True)
        self.text.setStyleSheet("font-size:14px;color:#d5e2f5;")
        lay.addWidget(self.step_lbl)
        lay.addWidget(self.title)
        lay.addWidget(self.text)
        row = QHBoxLayout()
        row.addWidget(button("Skip guide", "plain", self.finish))
        row.addStretch(1)
        self.back = button("Back", slot=self.prev)
        self.next = button("Next", "primary", self.advance)
        row.addWidget(self.back)
        row.addWidget(self.next)
        lay.addLayout(row)
        self.card.hide()
        self.ring.hide()
        window.installEventFilter(self)

    def start(self) -> None:
        self.i = 0
        self.show_step()

    def start_if_new(self) -> None:
        if not self.settings.guide_seen(self.key):
            QTimer.singleShot(250, lambda: None if self.settings.guide_seen(self.key) else self.start())

    def show_step(self) -> None:
        target, title, text = self.steps[self.i]
        self.step_lbl.setText(f"Step {self.i + 1} of {len(self.steps)}")
        self.title.setText(title)
        self.text.setText(text)
        self.back.setVisible(self.i > 0)
        self.next.setText("Got it" if self.i == len(self.steps) - 1 else "Next")
        self.card.adjustSize()
        self.card.show()
        self.ring.show()
        self.place()
        self.card.raise_()
        self.next.setFocus()

    def place(self) -> None:
        if not self.card.isVisible():
            return
        w = self.window
        self.ring.setGeometry(0, 0, w.width(), w.height())
        target = self.steps[self.i][0]
        if target is not None and target.isVisible():
            top_left = target.mapTo(w, QPoint(0, 0))
            self.ring.rect_ = QRect(top_left, target.size())
        else:
            self.ring.rect_ = QRect()
        self.ring.raise_()
        self.ring.update()
        self.card.adjustSize()
        self.card.move(w.width() - self.card.width() - 28, w.height() - self.card.height() - 96)
        self.card.raise_()

    def advance(self) -> None:
        if self.i >= len(self.steps) - 1:
            self.finish()
        else:
            self.i += 1
            self.show_step()

    def prev(self) -> None:
        self.i = max(0, self.i - 1)
        self.show_step()

    def finish(self) -> None:
        self.card.hide()
        self.ring.hide()
        self.settings.mark_guide_seen(self.key)

    def eventFilter(self, obj, ev):
        if obj is self.window and ev.type() in (QEvent.Resize, QEvent.Show):
            QTimer.singleShot(0, self.place)
        return False
