"""Building blocks shared by every FileBox window."""
from __future__ import annotations

import html
import os
import sys
from pathlib import Path

from PySide6.QtCore import (QEasingCurve, QEvent, QObject, QPoint, QRect, QRectF, QSize, Qt, QTimer, QUrl, QVariantAnimation,
                            Signal)
from PySide6.QtGui import (QColor, QDesktopServices, QFont, QIcon, QPainter, QPen, QPixmap, QTextBlockFormat,
                           QTextCursor)
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QProgressBar, QTextEdit, QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from .. import paths
from . import art, theme


def pixmap(name: str, size: int) -> QPixmap:
    """The flat icon for a tool (0-5), "box" for the FileBox logo or "chain" for Chains."""
    return art.tool_pixmap(name if name in ("box", "chain") else int(name), size)


def icon(name: str) -> QIcon:
    return art.window_icon(name if name in ("box", "chain") else int(name))


def image_label(name: str, size: int) -> QLabel:
    lab = QLabel()
    lab.setPixmap(pixmap(name, size))
    lab.setFixedSize(size, size)
    return lab


class AnimIcon(QWidget):
    """A tool icon that plays a short, subtle move: once on hover, or over and over while the tool runs."""

    def __init__(self, name, size: int, hover_on: QWidget | None = None, on_click=None, tip: str = ""):
        super().__init__()
        self.name, self.size_ = name, size
        self.on_click = on_click
        self.setFixedSize(size, size)
        if on_click is None:
            self.setAttribute(Qt.WA_TransparentForMouseEvents)
        else:
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip(tip)
        self.t = 0.0
        self.looping = False
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(900)
        self.anim.setEasingCurve(QEasingCurve.InOutSine)
        self.anim.valueChanged.connect(self._step)
        self.anim.finished.connect(self._finished)
        if hover_on is not None:
            hover_on.installEventFilter(self)

    def _step(self, v) -> None:
        self.t = float(v)
        self.update()

    def _finished(self) -> None:
        if self.looping:
            self.anim.start()
        else:
            self.t = 0.0
            self.update()

    def play(self) -> None:
        if self.anim.state() != QVariantAnimation.Running:
            self.anim.start()

    def set_looping(self, on: bool) -> None:
        self.looping = on
        if on:
            self.play()

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Enter:
            self.play()
        return False

    def mousePressEvent(self, e):
        e.accept() if self.on_click else e.ignore()

    def mouseReleaseEvent(self, e):
        if self.on_click and e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.on_click()
        e.accept() if self.on_click else e.ignore()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        art.draw_icon(p, self.name, self.size_, self.t)


def tile_label(name, size: int) -> QLabel:
    lab = QLabel()
    lab.setPixmap(art.tile_pixmap(name, size))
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
    return frame("rule")


def dark_title_bar(win: QWidget) -> None:
    """Windows 11: make the title bar dark like the designs. Does nothing elsewhere."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = int(win.winId())
        on = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), ctypes.sizeof(on))
        color = ctypes.c_int(0x00141211)  # #111214 as 0x00BBGGRR
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
    except (AttributeError, OSError):
        pass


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
    """An on/off switch with its words beside it: a black bar with a cream square when on, an outline when off."""

    def __init__(self, text: str, checked: bool = False, sub: str = ""):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setText(text)
        self.sub = sub
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(62 if sub else 44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.toggled.connect(self.update)

    def _font(self, bold: bool, px: int) -> QFont:
        f = QFont(self.font())
        f.setPixelSize(px)
        f.setWeight(QFont.Bold if bold else QFont.Normal)
        return f

    def sizeHint(self):
        from PySide6.QtGui import QFontMetrics
        w1 = QFontMetrics(self._font(True, 16)).horizontalAdvance(self.text())
        w2 = QFontMetrics(self._font(False, 14)).horizontalAdvance(self.sub) if self.sub else 0
        return QSize(60 + max(w1, w2) + 10, 62 if self.sub else 44)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - 22) / 2
        ink, cream = QColor(theme.INK), QColor(theme.CREAM)
        if self.isChecked():
            p.fillRect(QRectF(0, y, 42, 22), ink)
            p.fillRect(QRectF(23, y + 3, 16, 16), cream)
        else:
            p.setPen(QPen(ink, 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(1, y + 1, 40, 20))
            p.fillRect(QRectF(4, y + 4, 14, 14), ink)
        if self.hasFocus():
            p.setPen(QPen(ink, 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(-3 + 0.5, y - 3 + 0.5, 47, 27))
        p.setPen(ink)
        if self.sub:
            p.setFont(self._font(True, 16))
            p.drawText(QRect(58, 6, self.width() - 58, 26), Qt.AlignLeft | Qt.AlignVCenter, self.text())
            p.setFont(self._font(False, 14))
            p.drawText(QRect(58, 32, self.width() - 58, 22), Qt.AlignLeft | Qt.AlignVCenter, self.sub)
        else:
            p.setFont(self._font(True, 16))
            p.drawText(QRect(58, 0, self.width() - 58, self.height()), Qt.AlignLeft | Qt.AlignVCenter, self.text())


class Segmented(QFrame):
    """A row of choices where one is picked."""
    changed = Signal(object)

    def __init__(self, options: list[tuple[object, str]], value=None):
        super().__init__()
        self.setObjectName("segbox")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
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
        self.edit.setPlaceholderText("Choose a folder")
        self.edit.setToolTip("Type a folder, press Browse…, or drop a folder here")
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


class StatusBar(QWidget):
    """Dot, message, progress bar and percent, as in the designs."""
    MARKS = {"": "●", "busy": "●", "done": "✓", "warn": "!", "error": "✕"}

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        self.dot = QLabel("●")
        self.dot.setFixedWidth(16)
        self.dot.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.dot)
        self.msg = QLabel("Ready")
        lay.addWidget(self.msg)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setRange(0, 100)
        self.bar.setMinimumWidth(100)
        lay.addWidget(self.bar, 1)
        self.pct = QLabel("0%")
        self.pct.setStyleSheet("font-weight:700;font-size:17px;")
        self.pct.setFixedWidth(48)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self.pct)
        self.set("Ready")

    def set(self, message: str, tone: str = "", pct: int | None = None) -> None:
        self.dot.setText(self.MARKS.get(tone, "●"))
        self.dot.setStyleSheet("font-size:14px;font-weight:900;" if tone in ("", "busy") else "font-size:17px;font-weight:900;")
        self.msg.setStyleSheet("font-size:16px;font-weight:700;")
        self.msg.setText(message)
        if pct is not None:
            self.bar.setValue(pct)
            self.pct.setText(f"{pct}%")


class RuledEdit(QTextEdit):
    """Cream box with a ruled line under every 24-pixel row, like the designs' Activity and text lists."""
    ROW = 24
    INDENT = 14

    def __init__(self, min_height: int = 200):
        super().__init__()
        self.setMinimumHeight(min_height)
        self.setAcceptRichText(False)
        self.setLineWrapMode(QTextEdit.WidgetWidth)
        self.document().setDocumentMargin(0)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)  # shows as soon as there is more than fits
        self.verticalScrollBar().valueChanged.connect(self.viewport().update)

    def row_format(self) -> QTextBlockFormat:
        fmt = QTextBlockFormat()
        fmt.setLineHeight(self.ROW, 2)  # 2 = every line exactly ROW pixels tall
        fmt.setLeftMargin(self.INDENT)
        fmt.setRightMargin(self.INDENT)
        fmt.setTopMargin(0)
        fmt.setBottomMargin(0)
        return fmt

    def format_all(self) -> None:
        cur = QTextCursor(self.document())
        cur.select(QTextCursor.Document)
        cur.mergeBlockFormat(self.row_format())

    def setPlainText(self, text: str) -> None:
        super().setPlainText(text)
        self.format_all()

    def clear(self) -> None:
        super().clear()
        self.format_all()

    def paintEvent(self, e):
        p = QPainter(self.viewport())
        p.setPen(QPen(QColor(theme.RULE), 2))
        top = -self.verticalScrollBar().value()
        first = max(1, int(-top // self.ROW))
        y = top + first * self.ROW
        width, height = self.viewport().width(), self.viewport().height()
        while y <= height + self.ROW:
            p.drawLine(0, int(y - 1), width, int(y - 1))
            y += self.ROW
        p.end()
        super().paintEvent(e)


class LogView(RuledEdit):
    def __init__(self, min_height: int = 200):
        super().__init__(min_height)
        self.setReadOnly(True)
        self.format_all()

    def add(self, text: str, color: str = theme.INK) -> None:
        if text.startswith("Skipped"):
            color = theme.LOG_TONES["warn"]
        elif text.startswith("Error") or text.startswith("Couldn't"):
            color = theme.LOG_TONES["error"]
        self.append(f'<span style="color:{color};white-space:pre-wrap">{html.escape(text)}</span>')
        cur = QTextCursor(self.document().lastBlock())
        cur.mergeBlockFormat(self.row_format())


class Band(QWidget):
    """The dark strip at the top of a tool window, with the tool's tab, a guide button and the FileBox logo."""
    HEIGHT, TAB_TOP, TAB_X, SLANT = 112, 49, 20, 22

    def __init__(self, accent: str, icon_name, title: str, on_guide=None):
        super().__init__()
        self.accent = accent
        self.setFixedHeight(self.HEIGHT)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(self.TAB_X + 20, self.TAB_TOP, 38, 0)
        lay.setSpacing(16)
        self.icon = AnimIcon(icon_name, 40)
        QTimer.singleShot(450, self.icon.play)
        lay.addWidget(self.icon, 0, Qt.AlignVCenter)
        self.title = label(title, "title")
        lay.addWidget(self.title, 0, Qt.AlignVCenter)
        lay.addStretch(1)
        self.guide_btn = None
        if on_guide:
            self.guide_btn = button("Show guide", "band", on_guide, "Walks you through this window step by step")
            lay.addWidget(self.guide_btn, 0, Qt.AlignVCenter)
            lay.addSpacing(18)
        lay.addWidget(image_label("box", 36), 0, Qt.AlignVCenter)
        lay.addWidget(label("FileBox", "brand"), 0, Qt.AlignVCenter)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(theme.DARK))
        right = self.title.geometry().right() + 34
        h, t, x = self.height(), self.TAB_TOP, self.TAB_X
        path = art.rounded_poly([(x, h + 1), (x, t), (right, t), (right + self.SLANT, h + 1)], 12, [0, 12, 10, 0])
        p.fillPath(path, QColor(self.accent))


class ClickRow(QFrame):
    """A row you can click anywhere on. Buttons inside it (like the star) still do their own thing."""
    clicked = Signal()

    def __init__(self, name: str = "cardBody"):
        super().__init__()
        self.setObjectName(name)
        self.setCursor(Qt.PointingHandCursor)
        self._down = False

    def mousePressEvent(self, e):
        self._down = e.button() == Qt.LeftButton
        e.accept()

    def mouseReleaseEvent(self, e):
        if self._down and e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        self._down = False
        e.accept()


class TabCard(QFrame):
    """A launcher card shaped like a folder: a coloured tab with the name, then the body.

    tab is "left", "center" or "right", like the cards in the design.
    """
    TAB_H, SLANT, PAD = 40, 11, 18

    def __init__(self, color: str, title: str, tab: str = "left", dashed: bool = False):
        super().__init__()
        self.setObjectName("cardDashed" if dashed else "cardBody")
        self.color, self.title, self.tab, self.dashed = color, title, tab, dashed
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(self.PAD + 2, self.TAB_H + 14, self.PAD + 2, 14)
        self.body.setSpacing(6)

    def title_font(self) -> QFont:
        f = QFont("Barlow Condensed")
        f.setPixelSize(29)
        f.setWeight(QFont.DemiBold)
        return f

    def shape_path(self):
        from PySide6.QtGui import QFontMetrics
        w, h, th, sl = self.width(), self.height(), self.TAB_H, self.SLANT
        tw = QFontMetrics(self.title_font()).horizontalAdvance(self.title) + self.PAD * 2 + 4
        tw = min(tw, w - 2 * sl - 4)
        if self.tab == "left":
            pts = [(0, 0), (tw, 0), (tw + sl, th), (w, th), (w, h), (0, h)]
        elif self.tab == "right":
            pts = [(0, th), (w - tw - sl, th), (w - tw, 0), (w, 0), (w, h), (0, h)]
        else:
            x0 = (w - tw) / 2
            pts = [(0, th), (x0 - sl, th), (x0, 0), (x0 + tw, 0), (x0 + tw + sl, th), (w, th), (w, h), (0, h)]
        if self.dashed:
            pts = [(min(max(x, 1.5), w - 1.5), min(max(y, 1.5), h - 1.5)) for x, y in pts]
        return art.rounded_poly(pts, 7), tw

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path, tw = self.shape_path()
        if self.dashed:
            pen = QPen(QColor(self.color), 2.5, Qt.DashLine)
            pen.setDashPattern([4, 3])
            p.strokePath(path, pen)
        else:
            p.fillPath(path, QColor(self.color))
        p.setFont(self.title_font())
        p.setPen(QColor(theme.CREAM if self.dashed else theme.INK))
        w = self.width()
        if self.tab == "left":
            r = QRect(self.PAD, 0, tw - self.PAD, self.TAB_H)
            align = Qt.AlignLeft
        elif self.tab == "right":
            r = QRect(w - tw, 0, tw - self.PAD, self.TAB_H)
            align = Qt.AlignRight
        else:
            r = QRect(int((w - tw) / 2), 0, int(tw), self.TAB_H)
            align = Qt.AlignHCenter
        p.drawText(r.adjusted(0, 3, 0, 0), align | Qt.AlignVCenter, self.title)


class _Ring(QWidget):
    """Draws a dashed ring around the control the guide is talking about."""

    def __init__(self, parent, color: str):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.rect_ = QRect()
        self.color = color

    def paintEvent(self, _):
        if self.rect_.isNull():
            return
        p = QPainter(self)
        pen = QPen(QColor(self.color), 3, Qt.DashLine)
        p.setPen(pen)
        p.drawRect(QRectF(self.rect_).adjusted(-6, -6, 6, 6))


class Guide(QObject):
    """Step-by-step pop-up that points at each control. Shows the first time a window opens."""

    def __init__(self, window: QWidget, settings, key: str, steps: list[tuple], ring: str = theme.INK, anchor=None):
        super().__init__(window)
        self.anchor = anchor  # optional: returns where the card's top-left corner goes, given the card's size
        self.window, self.settings, self.key, self.steps, self.i = window, settings, key, steps, 0
        self.ring = _Ring(window, ring)
        self.card = frame("guide")
        self.card.setParent(window)
        self.card.setFixedWidth(360)
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(6)
        self.step_lbl = label("", wrap=True)
        self.step_lbl.setStyleSheet("font-size:13px;font-weight:700;")
        self.title = label("", wrap=True)
        self.title.setStyleSheet("font-family:'Barlow Condensed';font-size:27px;font-weight:600;")
        self.text = label("", wrap=True)
        lay.addWidget(self.step_lbl)
        lay.addWidget(self.title)
        lay.addWidget(self.text)
        lay.addSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(button("Skip guide", "link", self.finish))
        row.addStretch(1)
        self.back = button("Back", "small", self.prev)
        self.next = button("Next", "primary", self.advance)
        self.next.setStyleSheet("min-height:30px;padding:0 14px;font-size:14px;")
        row.addWidget(self.back)
        row.addWidget(self.next)
        lay.addLayout(row)
        self.never = button("Don't show guides again", "link", self.never_again,
                            "No guide pops up by itself again. Show guide still opens one.")
        self.never.setStyleSheet("font-size:13px;font-weight:600;")
        lay.addWidget(self.never, 0, Qt.AlignLeft)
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
        self.step_lbl.setText(f"STEP {self.i + 1} OF {len(self.steps)}")
        self.title.setText(title)
        self.text.setText(text)
        self.back.setVisible(self.i > 0)
        self.next.setText("Got it" if self.i == len(self.steps) - 1 else "Next")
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
        lay = self.card.layout()
        lay.activate()
        self.card.resize(self.card.width(), max(lay.heightForWidth(self.card.width()), lay.minimumSize().height()))
        if self.anchor is not None:
            self.card.move(self.anchor(self.card.size()))
        else:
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

    def never_again(self) -> None:
        self.settings.turn_guides_off()
        self.finish()

    def eventFilter(self, obj, ev):
        if obj is self.window and ev.type() in (QEvent.Resize, QEvent.Show):
            QTimer.singleShot(0, self.place)
            if ev.type() == QEvent.Show:
                dark_title_bar(self.window)
        return False
