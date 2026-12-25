"""Smooth themes' chrome: the blurred wallpaper backdrop, glass islands with soft shadows, hover/press motion and
the status pill (spec: TOKENS.md §3, §7, §8).

Qt cannot blur what is behind a window, so the main window paints a generated, pre-blurred wallpaper itself and
draws every pane (dock), the menu bar, the toolbar and the status bar as a rounded translucent "island" with a
two-layer shadow on top of it. The panes' own backgrounds are transparent (smooth_style.py), so the glass shows
through. Everything is painted into one cached pixmap that is rebuilt only when the layout changes.

Motion (all off with "Reduce motion": values jump, only a short fade stays):
  * TileHover: palette tiles fade their hover well in (90 ms) and flash an accent ripple on press (360 ms);
  * ButtonFader: buttons fade a hover sheen in / out and flash on press;
  * Pill: build results slide up as a pill at the bottom centre, stay 4 s and slide away.
"""

from __future__ import annotations

import random

from qtpy.QtCore import QEasingCurve, QEvent, QObject, QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from qtpy.QtGui import (QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                        QRadialGradient)
from qtpy.QtWidgets import (QAbstractButton, QDockWidget, QMainWindow, QStyle, QStyledItemDelegate,
                            QTabBar, QToolBar, QWidget)

from . import theme as zt

R_ISLAND = 22
R_STATUS = 16
GAP = 12
EDGE = 14


def _qc(t, alpha_scale: float = 1.0) -> QColor:
    if isinstance(t, str):
        return QColor(t)
    c = QColor(t[0], t[1], t[2])
    c.setAlphaF(max(0.0, min(1.0, t[3] * alpha_scale)))
    return c


# ------------------------------------------------------------------------- wallpaper
_WALL: dict = {}


def wallpaper(mode: str, w: int = 1280, h: int = 720) -> QImage:
    """The generated Smooth wallpaper (TOKENS.md §2): four soft colour fields on the base, a diagonal silk
    ribbon, blurred, plus a faint grain. Cached per mode."""
    key = (mode, w, h)
    if key in _WALL:
        return _WALL[key]
    spec = zt.SMOOTH[mode]["wallpaper"]
    # paint small and scale up: a cheap, smooth blur
    sw, sh = w // 8, h // 8
    img = QImage(sw, sh, QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(spec["base"]))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    fields = [(0.18, 0.15, 0.55, 0.60), (0.80, 0.22, 0.45, 0.50), (0.78, 0.92, 0.50, 0.55), (0.20, 0.90, 0.55, 0.55)]
    for (cx, cy, rx, ry), col in zip(fields, spec["wp"]):
        g = QRadialGradient(QPointF(0, 0), 1.0)
        c0 = QColor(col)
        c1 = QColor(col)
        c1.setAlpha(0)
        c0.setAlphaF(0.95)
        g.setColorAt(0.0, c0)
        g.setColorAt(0.55, QColor(c0.red(), c0.green(), c0.blue(), 150))
        g.setColorAt(1.0, c1)
        p.save()
        p.translate(cx * sw, cy * sh)
        p.scale(rx * sw, ry * sh)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()
    # the silk ribbon: a soft diagonal band
    path = QPainterPath(QPointF(-0.1 * sw, 0.95 * sh))
    path.cubicTo(QPointF(0.30 * sw, 0.55 * sh), QPointF(0.62 * sw, 0.80 * sh), QPointF(1.1 * sw, 0.18 * sh))
    lg = QLinearGradient(QPointF(0, sh), QPointF(sw, 0))
    for i, col in enumerate(spec["ribbon"]):
        c = QColor(col)
        c.setAlphaF(0.55)
        lg.setColorAt(i / max(1, len(spec["ribbon"]) - 1), c)
    p.setPen(QPen(QBrush(lg), max(3.0, sh * 0.09), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    p.end()
    img = img.scaled(w // 3, h // 3, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    img = img.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    # 5 % grain
    grain = QImage(64, 64, QImage.Format_ARGB32_Premultiplied)
    grain.fill(Qt.transparent)
    rnd = random.Random(7)
    for y in range(64):
        for x in range(64):
            v = rnd.randint(0, 255)
            grain.setPixelColor(x, y, QColor(v, v, v, 10))
    p = QPainter(img)
    p.fillRect(img.rect(), QBrush(grain))
    p.end()
    _WALL[key] = img
    return img


# ------------------------------------------------------------------------- islands
def paint_island(p: QPainter, r: QRectF, mode: str, radius: float, strong: bool = False) -> None:
    """Shadow, glass fill, 1 px rim and top highlight of one island."""
    s = zt.SMOOTH[mode]
    p.setPen(Qt.NoPen)
    for dx, dy, blur, spread, col in s["shadow"]:      # a soft shadow from stacked, fading rounded rects
        steps = 9
        base = r.adjusted(-spread, -spread, spread, spread).translated(dx, dy * 0.55)
        for i in range(steps, 0, -1):
            f = i / steps
            grow = blur * 0.5 * f
            c = _qc(col, (1 - f) ** 2 * 0.28)
            p.setBrush(c)
            p.drawRoundedRect(base.adjusted(-grow, -grow, grow, grow), radius + grow, radius + grow)
    glass = _qc(s["glass_strong"] if strong else s["glass"])
    p.setBrush(glass)
    p.drawRoundedRect(r, radius, radius)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_qc(s["rim"]), 1))
    p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
    top = QPainterPath()
    top.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
    p.save()
    p.setClipRect(QRectF(r.left(), r.top(), r.width(), radius * 0.6))
    p.setPen(QPen(_qc(s["rim_top"]), 1))
    p.drawPath(top)
    p.restore()


class Backdrop(QObject):
    """Paints the wallpaper and the islands behind the main window's panes (event filter on the window)."""

    def __init__(self, main: QMainWindow, mode: str):
        super().__init__(main)
        self.main, self.mode = main, mode
        self._cache: QPixmap | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._rebuild)
        self._watched: set[int] = set()
        main.setContentsMargins(EDGE, 10, EDGE, 8)
        main.installEventFilter(self)
        self.watch_children()

    def watch_children(self) -> None:
        for w in self.main.findChildren(QWidget):
            if w.parentWidget() is self.main and id(w) not in self._watched:
                self._watched.add(id(w))
                w.installEventFilter(self)
                if isinstance(w, QDockWidget):
                    self._pad_dock(w)
        sb = self.main.statusBar()
        for w in sb.findChildren(QWidget):
            if id(w) not in self._watched:
                self._watched.add(id(w))
                w.installEventFilter(self)
        self.invalidate()

    @staticmethod
    def _pad_dock(dock: QDockWidget) -> None:
        """Content inset so square children never cover the island's rounded corners."""
        w = dock.widget()
        if w is not None and not getattr(w, "_bw_smooth_pad", False):
            w._bw_smooth_pad = True
            m = w.contentsMargins()
            w.setContentsMargins(m.left() + 7, m.top() + 7, m.right() + 7, m.bottom() + 7)

    def invalidate(self) -> None:
        self._timer.start()

    def eventFilter(self, obj, e):  # noqa: N802
        t = e.type()
        if obj is self.main:
            if t == QEvent.Paint:
                self._paint(e)
                return False
            if t in (QEvent.Resize, QEvent.LayoutRequest, QEvent.ChildAdded, QEvent.Show):
                if t == QEvent.ChildAdded:
                    QTimer.singleShot(0, self.watch_children)
                self.invalidate()
        elif t in (QEvent.Move, QEvent.Resize, QEvent.Show, QEvent.Hide):
            self.invalidate()
        return False

    # ---- what is an island
    def _islands(self) -> list[tuple[QRect, float, bool]]:
        main = self.main
        out: list[tuple[QRect, float, bool]] = []
        mb = main.menuBar()
        if mb is not None and mb.isVisible():
            # the top row (ide_layout): the menus with the app mark as one island, then each corner island
            parts = [w for w in mb.findChildren(QWidget) if w.property("bw_island") and w.isVisible()]
            if parts:
                acts = [a for a in mb.actions() if a.isVisible() and a.menu() is not None]
                right = max((mb.actionGeometry(a).right() for a in acts), default=mb.width() // 3)
                g = mb.geometry()
                out.append((QRect(g.left(), g.top() + 2, right + 10, g.height() - 6), R_ISLAND * 0.7, False))
                for w in parts:
                    r = QRect(w.mapTo(main, w.rect().topLeft()), w.size())
                    out.append((r, min(R_ISLAND * 0.7, r.height() / 2), False))
            else:
                out.append((mb.geometry().adjusted(0, 0, 0, -3), R_ISLAND * 0.7, False))
        for tb in main.findChildren(QToolBar):
            if tb.parentWidget() is main and tb.isVisible() and main.toolBarArea(tb) != Qt.NoToolBarArea:
                out.append((tb.geometry().adjusted(0, 3, 0, -3), R_ISLAND * 0.6, False))
        docks = []
        for d in main.findChildren(QDockWidget):
            if d.parentWidget() is main and d.isVisible() and not d.isFloating() and d.width() > 4:
                g = d.geometry()
                if all(g != x for x in docks):
                    docks.append(g)
        bars = [tb.geometry() for tb in main.findChildren(QTabBar)
                if tb.parentWidget() is main and tb.isVisible() and tb.count() > 0]
        merged = []
        for g in docks:
            for b in bars:   # a tabbed group's tab bar belongs to its island
                if b.left() < g.right() and b.right() > g.left() and \
                        (abs(b.top() - g.bottom()) <= GAP + 2 or abs(g.top() - b.bottom()) <= GAP + 2):
                    g = g.united(b)
            merged.append(g)
        # a pane that sits inside another's rectangle (stale geometry of a hidden tab) adds nothing
        merged = [g for g in merged if not any(o != g and o.contains(g) for o in merged)]
        out += [(g, R_ISLAND, False) for g in merged]
        sb = main.statusBar()
        if sb is not None and sb.isVisible():
            left, right, centre = QRect(), QRect(), QRect()
            for w in sb.findChildren(QWidget):
                if w.parentWidget() is not sb or not w.isVisible() or w.width() <= 2:
                    continue
                g = w.geometry().translated(sb.pos())
                if w.objectName() == "bw_status_centre":      # ide_layout.StatusPill
                    centre = g
                elif g.center().x() < sb.width() / 2:
                    left = left.united(g)
                else:
                    right = right.united(g)
            for g in (left, centre, right):
                if not g.isNull():
                    g = QRect(g.left() - 12, sb.y() + 2, g.width() + 24, sb.height() - 4)
                    out.append((g, g.height() / 2, False))
        return out

    def _rebuild(self) -> None:
        main = self.main
        if main.width() < 10 or main.height() < 10:
            return
        dpr = main.devicePixelRatioF()
        pm = QPixmap(int(main.width() * dpr), int(main.height() * dpr))
        pm.setDevicePixelRatio(dpr)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        wall = wallpaper(self.mode)
        # cover the window, keep the aspect
        sc = max(main.width() / wall.width(), main.height() / wall.height())
        tw, th = wall.width() * sc, wall.height() * sc
        p.drawImage(QRectF((main.width() - tw) / 2, (main.height() - th) / 2, tw, th), wall)
        for r, radius, strong in self._islands():
            paint_island(p, QRectF(r), self.mode, radius, strong)
        p.end()
        self._cache = pm
        main.update()
        tidy(main)

    def _paint(self, e) -> None:
        if self._cache is None or self._cache.size() / max(1, self._cache.devicePixelRatio()) != self.main.size():
            self._rebuild()
            if self._cache is None:
                return
        p = QPainter(self.main)
        p.setClipRegion(e.region())
        p.drawPixmap(0, 0, self._cache)
        p.end()


# ------------------------------------------------------------------------- motion
def _dur(ms: int) -> int:
    return 0 if zt.reduce_motion() else ms


class TileHover(QStyledItemDelegate):
    """Palette tiles (QListView icon pages): the hover well fades in, a press flashes an accent ripple."""

    def __init__(self, view, mode: str):
        super().__init__(view)
        self.view, self.mode = view, mode
        self.hover: dict[int, float] = {}
        self.press: dict[int, float] = {}
        self._anims: dict[tuple[str, int], QVariantAnimation] = {}
        self._cur = -1
        view.setMouseTracking(True)
        view.viewport().installEventFilter(self)
        view.entered.connect(self._entered)
        view.pressed.connect(self._pressed)

    def _animate(self, kind: str, row: int, start: float, end: float, ms: int) -> None:
        store = self.hover if kind == "h" else self.press
        old = self._anims.pop((kind, row), None)
        if old is not None:
            start = store.get(row, start)
            old.stop()
        if _dur(ms) == 0:
            store[row] = end
            self._update(row)
            return
        a = QVariantAnimation(self)
        a.setStartValue(float(start))
        a.setEndValue(float(end))
        a.setDuration(ms)
        a.setEasingCurve(QEasingCurve.OutCubic)

        def step(v, row=row, store=store):
            store[row] = float(v)
            self._update(row)
        a.valueChanged.connect(step)
        a.finished.connect(lambda k=(kind, row): self._anims.pop(k, None))
        self._anims[(kind, row)] = a
        a.start()

    def _update(self, row: int) -> None:
        m = self.view.model()
        if m is not None and 0 <= row < m.rowCount():
            self.view.viewport().update(self.view.visualRect(m.index(row, 0)))

    def _entered(self, index) -> None:
        row = index.row()
        if row != self._cur:
            if self._cur >= 0:
                self._animate("h", self._cur, 1.0, 0.0, 140)
            self._cur = row
            self._animate("h", row, 0.0, 1.0, 90)

    def _pressed(self, index) -> None:
        self._animate("p", index.row(), 1.0, 0.0, 360)

    def eventFilter(self, obj, e):  # noqa: N802
        if e.type() == QEvent.Leave and self._cur >= 0:
            self._animate("h", self._cur, 1.0, 0.0, 140)
            self._cur = -1
        return False

    def paint(self, p, option, index):
        row = index.row()
        h, pr = self.hover.get(row, 0.0), self.press.get(row, 0.0)
        r = QRectF(option.rect).adjusted(1.5, 1.5, -1.5, -1.5)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if h > 0.001:
            c = QColor(255, 240, 244) if self.mode == "dark" else QColor(255, 255, 255)
            c.setAlphaF((0.10 if self.mode == "dark" else 0.85) * h)
            p.setBrush(c)
            p.drawRoundedRect(r, 11, 11)
        if pr > 0.001:
            c = QColor(zt.ZED[self.mode]["accent"])
            c.setAlphaF(0.28 * pr)
            p.setBrush(c)
            p.drawRoundedRect(r, 11, 11)
        p.restore()
        opt = option.__class__(option)
        opt.state &= ~QStyle.State_MouseOver
        super().paint(p, opt, index)


class _Sheen(QWidget):
    """A button's hover / press sheen (child overlay, transparent for the mouse)."""

    def __init__(self, button: QAbstractButton, mode: str):
        super().__init__(button)
        self.mode = mode
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.hover = 0.0
        self.press = 0.0
        self._a: dict[str, QVariantAnimation] = {}
        self.setGeometry(button.rect())
        self.show()

    def animate(self, kind: str, end: float, ms: int) -> None:
        old = self._a.pop(kind, None)
        if old is not None:
            old.stop()
        start = self.hover if kind == "hover" else self.press
        if kind == "press":
            start = 1.0
        if _dur(ms) == 0:
            setattr(self, kind, end)
            self.update()
            return
        a = QVariantAnimation(self)
        a.setStartValue(float(start))
        a.setEndValue(float(end))
        a.setDuration(ms)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.valueChanged.connect(lambda v, k=kind: (setattr(self, k, float(v)), self.update()))
        self._a[kind] = a
        a.start()

    def paintEvent(self, e):  # noqa: N802
        if self.hover < 0.001 and self.press < 0.001:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = min(11.0, r.height() / 2)
        if self.hover > 0.001:
            c = QColor(255, 240, 244) if self.mode == "dark" else QColor(255, 255, 255)
            c.setAlphaF((0.09 if self.mode == "dark" else 0.55) * self.hover)
            p.setBrush(c)
            p.drawRoundedRect(r, rad, rad)
        if self.press > 0.001:
            c = QColor(zt.ZED[self.mode]["accent"])
            c.setAlphaF(0.22 * self.press)
            p.setBrush(c)
            p.drawRoundedRect(r, rad, rad)


class ButtonFader(QObject):
    """Hover fade and press flash on the main window's push and tool buttons (an event filter on each button,
    not on the whole application: typing stays as fast as in the other themes)."""

    def __init__(self, main, mode: str):
        super().__init__(main)
        self.mode = mode
        self.main = main

    def hook_all(self) -> None:
        for b in self.main.findChildren(QAbstractButton):
            if not getattr(b, "_bw_fader", False) and (b.inherits("QPushButton") or b.inherits("QToolButton")):
                b._bw_fader = True
                b.installEventFilter(self)

    def _sheen(self, b: QAbstractButton) -> _Sheen:
        s = getattr(b, "_bw_sheen", None)
        if s is None:
            s = _Sheen(b, self.mode)
            b._bw_sheen = s
        return s

    def eventFilter(self, obj, e):  # noqa: N802
        t = e.type()
        if t not in (QEvent.Enter, QEvent.Leave, QEvent.MouseButtonPress, QEvent.Resize):
            return False
        if not isinstance(obj, QAbstractButton) or not obj.isEnabled() or obj.window() is obj:
            return False
        if obj.metaObject().className() not in ("QPushButton", "QToolButton") and \
                not obj.inherits("QPushButton") and not obj.inherits("QToolButton"):
            return False
        try:
            if t == QEvent.Resize:
                s = getattr(obj, "_bw_sheen", None)
                if s is not None:
                    s.setGeometry(obj.rect())
            elif t == QEvent.Enter:
                s = self._sheen(obj)
                s.setGeometry(obj.rect())
                s.raise_()
                s.animate("hover", 1.0, 90)
            elif t == QEvent.Leave:
                self._sheen(obj).animate("hover", 0.0, 140)
            elif t == QEvent.MouseButtonPress:
                self._sheen(obj).animate("press", 0.0, 360)
        except RuntimeError:
            pass
        return False


class Pill(QWidget):
    """The status pill (TOKENS.md §8): a compact glass island at the bottom centre for build results."""

    def __init__(self, main: QMainWindow, mode: str):
        super().__init__(main)
        self.main, self.mode = main, mode
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.title, self.sub, self.kind = "", "", "ok"
        self.t = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.valueChanged.connect(self._step)
        self._hold = QTimer(self)
        self._hold.setSingleShot(True)
        self._hold.timeout.connect(lambda: self._go(0.0))
        self.hide()

    def show_message(self, title: str, sub: str = "", kind: str = "ok") -> None:
        self.title, self.sub, self.kind = title, sub, kind
        fm = self.fontMetrics()
        w = max(fm.horizontalAdvance(title), fm.horizontalAdvance(sub)) + 92
        self.resize(max(260, min(560, w)), 50)
        self.show()
        self.raise_()
        self._go(1.0)
        self._hold.start(4000)

    def _go(self, end: float) -> None:
        self._anim.stop()
        ms = 80 if zt.reduce_motion() else (330 if end > 0.5 else 230)
        self._anim.setDuration(ms)
        self._anim.setStartValue(self.t)
        self._anim.setEndValue(end)
        self._anim.setEasingCurve(QEasingCurve.OutBack if end > 0.5 and not zt.reduce_motion()
                                  else QEasingCurve.OutCubic)
        self._anim.start()

    def _step(self, v) -> None:
        self.t = float(v)
        lift = 0 if zt.reduce_motion() else (1 - min(1.0, self.t)) * 24
        bottom = self.main.height() - 4          # over the status row, bottom centre (as in the mock-up)
        self.move((self.main.width() - self.width()) // 2, int(bottom - self.height() + lift))
        if self.t <= 0.001 and self._anim.endValue() == 0.0:
            self.hide()
        self.update()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, self.t)))
        z, s = zt.ZED[self.mode], zt.SMOOTH[self.mode]
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(_qc(s["rim"]), 1))
        solid = QColor(z["elevated"])
        p.setBrush(solid)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        col = QColor(z["ok"] if self.kind == "ok" else z.get("down", "#ff8c6b"))
        dot = QRectF(r.left() + 9, r.top() + 8, r.height() - 16, r.height() - 16)
        soft = QColor(col)
        soft.setAlphaF(0.18)
        p.setPen(Qt.NoPen)
        p.setBrush(soft)
        p.drawEllipse(dot)
        p.setPen(QPen(col, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        c = dot.center()
        if self.kind == "ok":
            path = QPainterPath(QPointF(c.x() - 6, c.y()))
            path.lineTo(c.x() - 2, c.y() + 4)
            path.lineTo(c.x() + 6, c.y() - 5)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        else:
            p.drawLine(QPointF(c.x() - 5, c.y() - 5), QPointF(c.x() + 5, c.y() + 5))
            p.drawLine(QPointF(c.x() + 5, c.y() - 5), QPointF(c.x() - 5, c.y() + 5))
        x = dot.right() + 12
        f = p.font()
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(z["text"]))
        p.drawText(QRectF(x, r.top() + 7, r.width() - x - 14, 18), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        f.setWeight(QFont.Normal)
        f.setPointSizeF(max(7.0, f.pointSizeF() - 1.5))
        p.setFont(f)
        p.setPen(QColor(z["text_muted"]))
        p.drawText(QRectF(x, r.top() + 25, r.width() - x - 14, 16), Qt.AlignLeft | Qt.AlignVCenter, self.sub)


# ------------------------------------------------------------------------- install
def install(main: QMainWindow) -> dict:
    """Set the Smooth chrome up on the main window (Smooth themes only). Returns the parts (for tests)."""
    if not zt.is_smooth():
        return {}
    if getattr(main, "_bw_smooth", None):
        return main._bw_smooth
    mode = zt.theme_mode(zt.active_theme())
    parts = {"backdrop": Backdrop(main, mode), "pill": Pill(main, mode), "buttons": ButtonFader(main, mode)}
    main._bw_smooth = parts

    def status_back():   # Spyder hides the status bar before the window shows; the pills live on it
        try:
            from spyder.config.manager import CONF
            if CONF.get("statusbar", "show_status_bar", True) and main.statusBar().isHidden():
                main.statusBar().show()
            for w in main.statusBar().findChildren(QWidget):   # as in the other themes: no clock / CPU / memory
                if type(w).__name__ in ("MemoryStatus", "CPUStatus", "ClockStatus"):
                    w.setVisible(False)
        except Exception:  # noqa: BLE001
            pass
    QTimer.singleShot(0, status_back)
    QTimer.singleShot(2500, status_back)
    for ms in (0, 2500, 6000):
        QTimer.singleShot(ms, lambda: tidy(main))
    return parts


def tidy(main) -> None:
    """Pane details the stylesheet cannot reach: tab bars draw no base line (a white rule on glass)."""
    parts = getattr(main, "_bw_smooth", None)
    if parts:
        parts["buttons"].hook_all()
    for tb in main.findChildren(QTabBar):
        if tb.drawBase():
            tb.setDrawBase(False)
    for w in main.findChildren(QWidget):   # the code editor's splitter paints the scheme background (opaque)
        if type(w).__name__ == "EditorSplitter" and "transparent" not in w.styleSheet():
            w.setStyleSheet("QSplitter { background: transparent; }")


def install_tile_hover(view) -> None:
    """Hover / press motion on a palette page (any QListView of tiles); Smooth themes only."""
    if not zt.is_smooth() or isinstance(view.itemDelegate(), TileHover):
        return
    view.setItemDelegate(TileHover(view, zt.theme_mode(zt.active_theme())))


def notify(main, title: str, sub: str = "", kind: str = "ok") -> bool:
    parts = getattr(main, "_bw_smooth", None)
    if not parts:
        return False
    parts["pill"].show_message(title, sub, kind)
    return True
