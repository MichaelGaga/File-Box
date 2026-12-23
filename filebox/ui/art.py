"""Flat icons for the 23-Dec-2026 look, drawn in code so they stay sharp at any size.

Every shape is drawn on a 100 x 100 grid and scaled to the size asked for.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from . import theme

_cache: dict = {}


def rounded_poly(points, r, radii=None) -> QPainterPath:
    """A closed path through the points with each corner rounded (radii can set each corner on its own)."""
    n = len(points)
    pts = [QPointF(*p) for p in points]
    path = QPainterPath()
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        rad = r if radii is None else radii[i]
        d1 = math.hypot(p1.x() - p0.x(), p1.y() - p0.y()) or 1
        d2 = math.hypot(p2.x() - p1.x(), p2.y() - p1.y()) or 1
        k1, k2 = min(rad, d1 / 2) / d1, min(rad, d2 / 2) / d2
        a = QPointF(p1.x() + (p0.x() - p1.x()) * k1, p1.y() + (p0.y() - p1.y()) * k1)
        b = QPointF(p1.x() + (p2.x() - p1.x()) * k2, p1.y() + (p2.y() - p1.y()) * k2)
        if i == 0:
            path.moveTo(a)
        else:
            path.lineTo(a)
        path.quadTo(p1, b)
    path.closeSubpath()
    return path


def folder_path(x, y, w, h, tab_w, tab_h, r=3.0) -> QPainterPath:
    s = tab_h * 0.9
    return rounded_poly([(x, y + h), (x, y), (x + tab_w, y), (x + tab_w + s, y + tab_h),
                         (x + w, y + tab_h), (x + w, y + h)], r)


def _fill(p: QPainter, path: QPainterPath, color: str, outline: str | None = None, width: float = 0) -> None:
    if outline:
        p.strokePath(path, QPen(QColor(outline), width * 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.fillPath(path, QColor(color))


def _rect(x, y, w, h, r=2.5) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    return path


# ---------------------------------------------------------------- the six tools, the logo and chains

def _wave(t: float) -> float:
    """0 at the start and end of a play, 1 in the middle."""
    return math.sin(math.pi * t)


def _appender(p, accent, t=0.0):
    _fill(p, folder_path(2, 12, 96, 80, 40, 11), theme.INK)
    k = 1 + 0.2 * _wave(t)  # the plus swells a little
    p.save()
    p.translate(50, 54)
    p.scale(k, k)
    p.fillRect(QRectF(-6, -20, 12, 40), QColor(theme.CREAM))
    p.fillRect(QRectF(-20, -6, 40, 12), QColor(theme.CREAM))
    p.restore()


def _duplicates(p, accent, t=0.0):
    _fill(p, _rect(2, 2, 58, 74), theme.INK)
    _fill(p, _rect(16, 14, 60, 74, 3), theme.CREAM, accent, 2)
    a = 2 * math.pi * t  # the magnifier makes a small circle, as if searching
    dx, dy = 5 * math.sin(a), 2.5 * (math.cos(a) - 1)
    p.save()
    p.translate(dx, dy)
    pen = QPen(QColor(theme.INK), 10, Qt.SolidLine, Qt.FlatCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(57, 54), 16, 16)
    pen.setWidthF(11)
    p.setPen(pen)
    p.drawLine(QPointF(68, 65), QPointF(94, 91))
    p.restore()


def _renamer(p, accent, t=0.0):
    _fill(p, _rect(2, 8, 74, 86, 3), theme.INK)
    k = _wave(t)  # the pencil dips toward the lines and the last line grows
    for y, w in ((24, 34), (40, 22), (56, 14 + 12 * k)):
        p.fillRect(QRectF(16, y, w, 7), QColor(theme.CREAM))
    p.save()
    p.translate(74 - 6 * k, 40 + 6 * k)
    p.rotate(38 + 6 * math.sin(4 * math.pi * t) * k)
    body = QPainterPath()
    body.addPolygon(QPolygonF([QPointF(-9, -40), QPointF(9, -40), QPointF(9, 26), QPointF(0, 44), QPointF(-9, 26)]))
    body.closeSubpath()
    p.strokePath(body, QPen(QColor(accent), 7, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
    p.fillPath(body, QColor(theme.CREAM))
    tip = QPainterPath()
    tip.addPolygon(QPolygonF([QPointF(-9, 26), QPointF(9, 26), QPointF(0, 44)]))
    tip.closeSubpath()
    p.strokePath(tip, QPen(QColor(accent), 3.5, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
    p.restore()


def _prepend(p, accent, t=0.0):
    _fill(p, folder_path(26, 6, 70, 64, 28, 10), theme.INK)
    _fill(p, folder_path(3, 26, 70, 70, 30, 11), theme.CREAM, accent, 3)
    up = 7 * abs(math.sin(2 * math.pi * t))  # the ! hops twice
    p.fillRect(QRectF(33, 48 - up, 10, 26), QColor(theme.INK))
    p.fillRect(QRectF(33, 80 - up * 0.6, 10, 9), QColor(theme.INK))


def _blade(tip, pivot, back, w):
    dx, dy = back[0] - tip[0], back[1] - tip[1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*tip), QPointF(pivot[0] + nx, pivot[1] + ny), QPointF(back[0] + nx * 0.8, back[1] + ny * 0.8),
                               QPointF(back[0] - nx * 0.8, back[1] - ny * 0.8), QPointF(pivot[0] - nx, pivot[1] - ny)]))
    path.closeSubpath()
    return path


def _scissors(p, accent, t=0.0):
    ang = 11 * abs(math.sin(2 * math.pi * t))  # two quick snips
    p.save()
    p.translate(52, 50)
    p.rotate(ang)
    p.translate(-52, -50)
    p.fillPath(_blade((14, 4), (52, 50), (66, 66), 13), QColor(theme.CREAM))
    p.setPen(QPen(QColor(theme.CREAM), 10))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(76, 78), 13, 13)
    p.restore()
    p.save()
    p.translate(52, 50)
    p.rotate(-ang)
    p.translate(-52, -50)
    p.strokePath(_blade((88, 4), (52, 50), (34, 68), 13), QPen(QColor(accent), 5))
    p.fillPath(_blade((88, 4), (52, 50), (34, 68), 13), QColor(theme.INK))
    p.setPen(QPen(QColor(theme.INK), 10))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(23, 79), 13, 13)
    p.restore()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(theme.CREAM))
    p.drawEllipse(QPointF(52, 50), 3.4, 3.4)


def _merger(p, accent, t=0.0):
    k = _wave(t)  # the back folders slide down into the front one
    p.save()
    p.translate(-8 * k, 8 * k)
    _fill(p, folder_path(36, 2, 60, 52, 24, 9), theme.INK)
    p.restore()
    p.save()
    p.translate(-4 * k, 4 * k)
    _fill(p, folder_path(20, 16, 64, 58, 26, 9), theme.INK, accent, 3)
    p.restore()
    _fill(p, folder_path(2, 36, 66, 62, 28, 10), theme.CREAM, accent, 3)


def _logo(p, accent, t=0.0):
    _fill(p, folder_path(14, 6, 56, 44, 22, 9), theme.ACCENTS[3])
    _fill(p, folder_path(6, 22, 70, 40, 26, 9), theme.ACCENTS[0])
    _fill(p, _rect(2, 42, 96, 54, 4), theme.CREAM)
    p.fillRect(QRectF(36, 62, 28, 8), QColor(theme.INK))


def _chain(p, accent, t=0.0):
    p.save()
    p.translate(50, 50)
    p.rotate(-45 + 9 * math.sin(2 * math.pi * t))  # the links rock back and forth
    for x, color in ((-50 + 3 * _wave(t), theme.INK), (-2 - 3 * _wave(t), theme.CREAM)):
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, -17, 52, 34), 17, 17)
        p.strokePath(path, QPen(QColor(accent), 17))
        p.strokePath(path, QPen(QColor(color), 10))
    p.restore()


DRAW = {0: _appender, 1: _duplicates, 2: _renamer, 3: _prepend, 4: _scissors, 5: _merger, "box": _logo, "chain": _chain}


def accent_for(name) -> str:
    if name == "box":
        return theme.DARK
    if name == "chain":
        return theme.CHAINS
    return theme.ACCENTS[int(name)]


def draw_icon(p: QPainter, name, size: float, t: float = 0.0) -> None:
    """Draw a tool icon at the painter's origin, at animation point t (0 to 1)."""
    p.save()
    p.scale(size / 100.0, size / 100.0)
    DRAW[name if name in ("box", "chain") else int(name)](p, accent_for(name), t)
    p.restore()


def _paint(draw, size: int, accent: str, dpr: float = 2.0) -> QPixmap:
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size * dpr / 100.0, size * dpr / 100.0)
    draw(p, accent)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def logo_pixmap(size: int, dpr: float = 2.0) -> QPixmap:
    """The original blue FileBox logo (the same picture as the exe's icon)."""
    from .. import paths
    key = ("logo", size)
    if key not in _cache:
        pm = QPixmap(str(paths.asset("icon.png")))
        if pm.isNull():
            _cache[key] = _paint(_logo, size, theme.DARK, dpr)
        else:
            pm = pm.scaled(int(size * dpr), int(size * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(dpr)
            _cache[key] = pm
    return _cache[key]


def tool_pixmap(name, size: int, accent: str | None = None) -> QPixmap:
    if name == "box":
        return logo_pixmap(size)
    key = (name, size, accent)
    if key not in _cache:
        if name == "box":
            acc = theme.DARK
        elif name == "chain":
            acc = accent or theme.CHAINS
        else:
            acc = accent or theme.ACCENTS[int(name)]
        _cache[key] = _paint(DRAW[name if name in ("box", "chain") else int(name)], size, acc)
    return _cache[key]


def tile_pixmap(name, size: int) -> QPixmap:
    """The tool's icon on a small square of its own colour, for step lists and chain cards."""
    key = ("tile", name, size)
    if key not in _cache:
        accent = theme.CHAINS if name == "chain" else theme.ACCENTS[int(name)]
        pm = QPixmap(size * 2, size * 2)
        pm.setDevicePixelRatio(2.0)
        pm.fill(QColor(accent))
        p = QPainter(pm)
        inner = tool_pixmap(name, round(size * 0.72), accent)
        off = (size - round(size * 0.72)) / 2
        p.drawPixmap(QPointF(off, off), inner)
        p.end()
        _cache[key] = pm
    return _cache[key]


def window_icon(name) -> QIcon:
    """Title bar icon: the logo for the launcher, a plain folder in the tool's colour for each tool."""
    if name == "box":
        return QIcon(tool_pixmap("box", 64))
    color = theme.CHAINS if name == "chain" else theme.ACCENTS[int(name)]
    return QIcon(_paint(lambda p, a: _fill(p, folder_path(4, 14, 92, 74, 38, 11, 4), color), 64, color))


# ---------------------------------------------------------------- small line icons

def _line_icon(kind: str, size: int, color: str, on: bool = False) -> QPixmap:
    key = ("line", kind, size, color, on)
    if key in _cache:
        return _cache[key]

    def draw(p, _a):
        pen = QPen(QColor(color), 8, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if kind == "star":
            pts = []
            for i in range(10):
                ang = math.radians(-90 + i * 36)
                rad = 46 if i % 2 == 0 else 19
                pts.append(QPointF(50 + rad * math.cos(ang), 54 + rad * math.sin(ang)))
            p.setPen(QPen(QColor(color), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(QColor(color) if on else Qt.NoBrush)
            p.drawPolygon(QPolygonF(pts))
        elif kind == "arrow":
            pen.setWidthF(12)
            p.setPen(pen)
            p.drawLine(QPointF(18, 82), QPointF(80, 20))
            p.drawPolyline(QPolygonF([QPointF(32, 20), QPointF(80, 20), QPointF(80, 68)]))
        elif kind == "search":
            p.drawEllipse(QPointF(42, 42), 30, 30)
            pen.setWidthF(9)
            p.setPen(pen)
            p.drawLine(QPointF(64, 64), QPointF(92, 92))
        elif kind == "grid":
            for x in (14, 56):
                for y in (14, 56):
                    p.fillRect(QRectF(x, y, 30, 30), QColor(color))
        elif kind == "list":
            for y in (20, 50, 80):
                p.fillRect(QRectF(8, y - 5, 12, 10), QColor(color))
                p.fillRect(QRectF(30, y - 4, 62, 8), QColor(color))
        elif kind == "plus":
            pen.setWidthF(12)
            p.setPen(pen)
            p.drawLine(QPointF(50, 14), QPointF(50, 86))
            p.drawLine(QPointF(14, 50), QPointF(86, 50))
    _cache[key] = _paint(draw, size, color)
    return _cache[key]


def line_icon(kind: str, size: int, color: str = "", on: bool = False) -> QIcon:
    return QIcon(_line_icon(kind, size, color or theme.INK, on))


def line_pixmap(kind: str, size: int, color: str = "", on: bool = False) -> QPixmap:
    return _line_icon(kind, size, color or theme.INK, on)


def brush(color: str) -> QBrush:
    return QBrush(QColor(color))
