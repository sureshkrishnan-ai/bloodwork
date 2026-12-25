"""Painting a terminal character grid with Qt (the terminal designer's canvas, the terminal pane's
screen and PNG screenshots of terminal apps).

A grid is a list of lines; a line is a list of runs ``[text, fg, bg, flags]`` (colours ``#rrggbb`` or
None = the default; flags: 1 bold, 2 italic, 4 underline, 8 reverse, 16 dim, 32 strike), the format
of :func:`bloodwork.tui.design_host.grid_of`.
"""

from __future__ import annotations

import unicodedata

from qtpy.QtCore import QPointF, QRectF, Qt
from qtpy.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter

DEFAULT_FG = "#e0e0e0"
DEFAULT_BG = "#121212"
#: Block / box characters drawn as shapes, so they join without gaps between cells
_BLOCKS = {"█": (0, 0, 8, 8), "▀": (0, 0, 8, 4), "▄": (0, 4, 8, 4), "▌": (0, 0, 4, 8), "▐": (4, 0, 4, 8),
           "▁": (0, 7, 8, 1), "▂": (0, 6, 8, 2), "▃": (0, 5, 8, 3), "▅": (0, 3, 8, 5), "▆": (0, 2, 8, 6),
           "▇": (0, 1, 8, 7), "▔": (0, 0, 8, 1), "▕": (7, 0, 1, 8), "▏": (0, 0, 1, 8),
           "▎": (0, 0, 2, 8), "▍": (0, 0, 3, 8), "▋": (0, 0, 5, 8), "▊": (0, 0, 6, 8), "▉": (0, 0, 7, 8)}


def _box_table() -> dict:
    """Box-drawing characters as (left, right, up, down) arms: 1 light, 2 heavy, 3 double."""
    L, H, D = 1, 2, 3
    t = {"─": (L, L, 0, 0), "│": (0, 0, L, L), "┌": (0, L, 0, L), "┐": (L, 0, 0, L), "└": (0, L, L, 0),
         "┘": (L, 0, L, 0), "├": (0, L, L, L), "┤": (L, 0, L, L), "┬": (L, L, 0, L), "┴": (L, L, L, 0),
         "┼": (L, L, L, L), "╭": (0, L, 0, L), "╮": (L, 0, 0, L), "╯": (L, 0, L, 0), "╰": (0, L, L, 0),
         "━": (H, H, 0, 0), "┃": (0, 0, H, H), "┏": (0, H, 0, H), "┓": (H, 0, 0, H), "┗": (0, H, H, 0),
         "┛": (H, 0, H, 0), "┣": (0, H, H, H), "┫": (H, 0, H, H), "┳": (H, H, 0, H), "┻": (H, H, H, 0),
         "╋": (H, H, H, H), "═": (D, D, 0, 0), "║": (0, 0, D, D), "╔": (0, D, 0, D), "╗": (D, 0, 0, D),
         "╚": (0, D, D, 0), "╝": (D, 0, D, 0), "╠": (0, D, D, D), "╣": (D, 0, D, D), "╦": (D, D, 0, D),
         "╩": (D, D, D, 0), "╬": (D, D, D, D), "╴": (L, 0, 0, 0), "╶": (0, L, 0, 0), "╵": (0, 0, L, 0),
         "╷": (0, 0, 0, L), "╸": (H, 0, 0, 0), "╺": (0, H, 0, 0), "╹": (0, 0, H, 0), "╻": (0, 0, 0, H)}
    return t


_BOX = _box_table()
_ROUND = {"╭": (1, 1), "╮": (-1, 1), "╯": (-1, -1), "╰": (1, -1)}


def mono_font(size: float = 11.0) -> QFont:
    f = QFont()
    for fam in ("DejaVu Sans Mono", "JetBrains Mono", "Liberation Mono", "Noto Sans Mono", "Monospace"):
        f.setFamily(fam)
        if QFont(fam).exactMatch() or fam == "Monospace":
            break
    f.setStyleHint(QFont.Monospace)
    f.setFixedPitch(True)
    f.setPointSizeF(size)
    return f


def cell_size(font: QFont) -> tuple[float, float]:
    fm = QFontMetricsF(font)
    w = fm.horizontalAdvance("M") if hasattr(fm, "horizontalAdvance") else fm.width("M")
    return float(w), float(round(fm.height()))


def char_width(ch: str) -> int:
    if not ch:
        return 0
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


class CellPainter:
    """Paints grids with one font (cell = advance of "M" x line height)."""

    def __init__(self, font: QFont | None = None, default_fg: str = DEFAULT_FG, default_bg: str = DEFAULT_BG):
        self.set_font(font or mono_font())
        self.default_fg, self.default_bg = default_fg, default_bg
        self._colors: dict = {}

    def set_font(self, font: QFont) -> None:
        self.font = QFont(font)
        self.bold = QFont(font)
        self.bold.setBold(True)
        self.italic = QFont(font)
        self.italic.setItalic(True)
        self.cw, self.ch = cell_size(self.font)
        fm = QFontMetricsF(self.font)
        self.ascent = fm.ascent()

    def color(self, c: str | None, default: str) -> QColor:
        key = c or default
        q = self._colors.get(key)
        if q is None:
            q = QColor(key)
            self._colors[key] = q
        return q

    def size_for(self, cols: int, rows: int) -> tuple[int, int]:
        return int(round(cols * self.cw)), int(round(rows * self.ch))

    def paint(self, p: QPainter, lines: list, x0: float = 0.0, y0: float = 0.0) -> None:
        cw, ch = self.cw, self.ch
        p.save()
        for y, line in enumerate(lines):
            col = 0
            top = y0 + y * ch
            for text, fg, bg, flags in line:
                fgc = self.color(fg, self.default_fg)
                bgc = self.color(bg, self.default_bg)
                if flags & 8:
                    fgc, bgc = bgc, fgc
                if flags & 16:
                    fgc = QColor(fgc)
                    fgc.setAlpha(150)
                width = sum(char_width(c) for c in text)
                p.fillRect(QRectF(x0 + col * cw, top, width * cw + 0.6, ch + 0.6), bgc)
                font = self.bold if flags & 1 else (self.italic if flags & 2 else self.font)
                p.setFont(font)
                p.setPen(fgc)
                for c in text:
                    w = char_width(c)
                    if w == 0:
                        continue
                    x = x0 + col * cw
                    blk = _BLOCKS.get(c)
                    if blk is not None:
                        bx, by, bw, bh = blk
                        p.fillRect(QRectF(x + bx * cw / 8, top + by * ch / 8, bw * cw / 8 + 0.4, bh * ch / 8 + 0.4), fgc)
                    elif c in _BOX:
                        self._box(p, c, x, top, fgc)
                    elif c != " ":
                        p.drawText(QRectF(x, top, w * cw + 2, ch), Qt.AlignLeft | Qt.AlignVCenter, c)
                    if flags & 4:
                        p.drawLine(int(x), int(top + ch - 2), int(x + w * cw), int(top + ch - 2))
                    if flags & 32:
                        p.drawLine(int(x), int(top + ch / 2), int(x + w * cw), int(top + ch / 2))
                    col += w
        p.restore()

    def _box(self, p: QPainter, c: str, x: float, top: float, color: QColor) -> None:
        """A box-drawing character as lines that meet the neighbouring cells exactly."""
        from qtpy.QtGui import QPainterPath, QPen
        left, right, up, down = _BOX[c]
        cw, ch = self.cw, self.ch
        cx, cy = x + cw / 2, top + ch / 2
        base = max(1.0, round(ch / 14))

        def pen(weight):
            pn = QPen(color)
            pn.setWidthF(base * (2 if weight == 2 else 1))
            pn.setCapStyle(Qt.FlatCap)
            return pn
        p.save()
        p.setRenderHint(QPainter.Antialiasing, c in _ROUND)
        if c in _ROUND:
            sx, sy = _ROUND[c]
            path = QPainterPath()
            r = min(cw, ch) / 2
            ex = x + cw if sx > 0 else x
            ey = top + ch if sy > 0 else top
            path.moveTo(ex, cy)
            path.lineTo(cx + sx * r, cy)
            path.quadTo(cx, cy, cx, cy + sy * r)
            path.lineTo(cx, ey)
            p.setPen(pen(1))
            p.drawPath(path)
            p.restore()
            return
        for weight, (x1, y1, x2, y2), horiz in (
                (left, (x, cy, cx, cy), True), (right, (cx, cy, x + cw, cy), True),
                (up, (cx, top, cx, cy), False), (down, (cx, cy, cx, top + ch), False)):
            if not weight:
                continue
            p.setPen(pen(weight))
            if weight == 3:
                off = base * 1.5
                if horiz:
                    p.drawLine(QPointF(x1, y1 - off), QPointF(x2, y2 - off))
                    p.drawLine(QPointF(x1, y1 + off), QPointF(x2, y2 + off))
                else:
                    p.drawLine(QPointF(x1 - off, y1), QPointF(x2 - off, y2))
                    p.drawLine(QPointF(x1 + off, y1), QPointF(x2 + off, y2))
            else:
                ext = base if (horiz and (up or down)) or (not horiz and (left or right)) else 0
                if horiz:
                    p.drawLine(QPointF(x1 - (ext / 2 if x1 == cx else 0), y1), QPointF(x2 + (ext / 2 if x2 == cx else 0), y2))
                else:
                    p.drawLine(QPointF(x1, y1 - (ext / 2 if y1 == cy else 0)), QPointF(x2, y2 + (ext / 2 if y2 == cy else 0)))
        p.restore()

    def image(self, lines: list, cols: int, rows: int, scale: float = 1.0) -> QImage:
        w, h = self.size_for(cols, rows)
        img = QImage(int(w * scale), int(h * scale), QImage.Format_RGB32)
        img.fill(QColor(self.default_bg))
        p = QPainter(img)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.scale(scale, scale)
        self.paint(p, lines)
        p.end()
        return img


def save_png(lines: list, cols: int, rows: int, path: str, font_size: float = 12.0, scale: float = 1.0) -> str:
    """Write a grid as a PNG (a QApplication / QGuiApplication must exist)."""
    cp = CellPainter(mono_font(font_size))
    cp.image(lines, cols, rows, scale).save(path)
    return path


__all__ = ["CellPainter", "mono_font", "cell_size", "save_png", "char_width"]
