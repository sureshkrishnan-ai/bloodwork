"""Bloodwork branding: assets, app icon and the live splash screen (its loading bar live)."""

from __future__ import annotations

from pathlib import Path

from qtpy.QtCore import QRectF, Qt
from qtpy.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap
from qtpy.QtWidgets import QApplication, QSplashScreen

ASSETS = Path(__file__).with_name("assets")
APP_NAME = "Bloodwork"


def asset(name: str) -> str:
    return str(ASSETS / name)


def app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 32, 48, 64, 128, 256):
        p = ASSETS / f"bloodwork-{size}.png"
        if p.exists():
            icon.addFile(str(p))
    return icon


#: The splash art (1536x1024, drawn by ``tools/make_bloodwork_art.py``); the live bar and status line go on it.
SPLASH_IMAGE = "splash-bloodwork.png"
SPLASH_LOGICAL = (768, 512)
#: Measured in the 1536x1024 image: the bar's pill track (orange fill on a dark track) and the
#: status line (cap top 905, baseline ~920, left 93, colour #d0e0f7).
SPLASH_GEOMETRY = {"bar": (91, 870, 579, 885), "text_left": 93, "text_top": 903, "text_h": 22,
                   "track": "#4a1a22", "fill": ("#c8102e", "#ff4d5e"), "text": "#f0d0d4"}

_LIVE_SPLASH = None


def startup_trace(label: str) -> None:
    """Diagnostics: append ``<seconds> <label>`` to $BLOODWORK_TRACE (seconds since $BLOODWORK_TRACE_T0, an
    epoch time the caller sets just before launching, else since this module loaded)."""
    import os
    import time
    path = os.environ.get("BLOODWORK_TRACE")
    if not path:
        return
    try:
        t0 = float(os.environ.get("BLOODWORK_TRACE_T0") or _T_LOADED)
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{time.time() - t0:8.3f} {label}\n")
    except (OSError, ValueError):
        pass


_T_LOADED = __import__("time").time()


def splash_step(message: str, progress: float | None = None) -> None:
    """Report a real start-up step (palette load, project open, ...) on the live splash, if shown."""
    sp = _LIVE_SPLASH
    try:
        if sp is not None and sp.isVisible():
            if progress is not None:
                sp._progress = max(sp._progress, min(0.99, progress))
            sp.showMessage(message)
    except RuntimeError:   # deleted C++ object
        pass


class BwSplash(QSplashScreen):
    """The Bloodwork splash (768x512 logical, the 1536x1024 art at 2x on HiDPI), borderless with
    rounded corners, centred, with a live progress bar and status line drawn exactly where the art
    had its baked-in ones. Spyder's per-plugin messages and :func:`splash_step` feed it."""

    #: Bar geometry in logical (768x512) pixels.
    BAR = QRectF(SPLASH_GEOMETRY["bar"][0] / 2, SPLASH_GEOMETRY["bar"][1] / 2,
                 (SPLASH_GEOMETRY["bar"][2] - SPLASH_GEOMETRY["bar"][0]) / 2,
                 (SPLASH_GEOMETRY["bar"][3] - SPLASH_GEOMETRY["bar"][1]) / 2)
    #: Rough number of status messages Spyder emits while starting (one per plugin).
    EXPECTED_STEPS = 46
    RADIUS = 14

    def __init__(self):
        super().__init__(self._pixmap(), Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setWindowTitle(APP_NAME)
        self._message = "Starting Bloodwork…"
        self._steps = 0
        self._progress = 0.02
        global _LIVE_SPLASH
        _LIVE_SPLASH = self

    @classmethod
    def _pixmap(cls) -> QPixmap:
        src = QPixmap(asset(SPLASH_IMAGE))
        app = QApplication.instance()
        dpr = 1.0
        try:
            scr = app.primaryScreen() if app is not None else None
            dpr = max(1.0, min(2.0, scr.devicePixelRatio())) if scr is not None else 1.0
        except Exception:  # noqa: BLE001
            pass
        w, h = SPLASH_LOGICAL
        img = src.scaled(int(w * dpr), int(h * dpr), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        out = QPixmap(img.size())
        out.fill(Qt.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, img.width(), img.height()), cls.RADIUS * dpr, cls.RADIUS * dpr)
        p.setClipPath(path)
        p.drawPixmap(0, 0, img)
        p.end()
        out.setDevicePixelRatio(dpr)
        return out

    def set_progress(self, value: float) -> None:
        self._progress = max(self._progress, min(1.0, value))
        self.repaint()

    def showMessage(self, message, alignment=None, color=None):  # noqa: N802 (Qt API)
        self._message = str(message).strip()
        self._steps += 1
        target = self._steps / self.EXPECTED_STEPS
        if "main window" in self._message.lower():
            target = max(target, 0.92)
        self._progress = max(self._progress, min(0.98, target))
        super().showMessage(self._message)
        QApplication.processEvents()

    #: True while the main window is built off screen (spyder_patches.hold_window): Spyder hides the splash
    #: before showing its window; Bloodwork keeps it up until the window appears in its final layout.
    held = False

    def hide(self):  # noqa: D102 (Qt API)
        if BwSplash.held:
            return
        super().hide()

    def release(self) -> None:
        """The main window is on screen: the splash goes."""
        BwSplash.held = False
        try:
            self.hide()
        except RuntimeError:   # deleted C++ object
            pass

    def drawContents(self, painter: QPainter):  # noqa: N802 (Qt API)
        g = SPLASH_GEOMETRY
        painter.setRenderHint(QPainter.Antialiasing, True)
        bar = self.BAR
        r = bar.height() / 2
        track = QPainterPath()
        track.addRoundedRect(bar, r, r)
        painter.fillPath(track, QColor(g["track"]))
        width = max(bar.height(), bar.width() * self._progress)
        fill_rect = QRectF(bar.x(), bar.y(), width, bar.height())
        grad = QLinearGradient(bar.x(), 0, bar.x() + bar.width() * 0.66, 0)
        grad.setColorAt(0.0, QColor(g["fill"][0]))
        grad.setColorAt(1.0, QColor(g["fill"][1]))
        fill = QPainterPath()
        fill.addRoundedRect(fill_rect, r, r)
        painter.fillPath(fill, grad)
        f = QFont(painter.font())
        f.setFamily("IBM Plex Sans")
        f.setPixelSize(11)
        f.setLetterSpacing(QFont.PercentageSpacing, 102)
        painter.setFont(f)
        painter.setPen(QColor(g["text"]))
        text_rect = QRectF(g["text_left"] / 2, g["text_top"] / 2, bar.width() + 120, g["text_h"] / 2 + 2)
        painter.drawText(text_rect, int(Qt.AlignLeft | Qt.AlignVCenter), self._message)


def mascot_pixmap(size: int) -> QPixmap:
    """The Bloodwork logo at ``size`` logical px,
    from the nearest bundled size (64/128/256/512), sharp on HiDPI."""
    app = QApplication.instance()
    dpr = 1.0
    try:
        dpr = max(1.0, app.devicePixelRatio()) if app is not None else 1.0
    except Exception:  # noqa: BLE001
        pass
    need = size * dpr
    src = next((s for s in (64, 128, 256) if s >= need), 256)
    pm = QPixmap(asset(f"bloodwork-{src}.png"))
    if pm.isNull():
        return pm
    pm = pm.scaled(int(need), int(need), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm.setDevicePixelRatio(dpr)
    return pm


def mascot_empty_state(title: str, body_html: str = "", size: int = 140):
    """An empty-state / welcome panel: the mascot, a friendly title line and muted help text."""
    from qtpy.QtWidgets import QLabel, QVBoxLayout, QWidget
    w = QWidget()
    w.setObjectName("bw_empty_state")
    lay = QVBoxLayout(w)
    lay.addStretch(1)
    pic = QLabel()
    pic.setObjectName("bw_mascot")
    pic.setPixmap(mascot_pixmap(size))
    pic.setAlignment(Qt.AlignHCenter)
    lay.addWidget(pic)
    head = QLabel(f"<div style='font-size:14pt; font-weight:600'>{title}</div>")
    head.setAlignment(Qt.AlignHCenter)
    lay.addWidget(head)
    if body_html:
        body = QLabel(body_html)
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignHCenter)
        body.setProperty("bw_role", "muted")
        body.setMaximumWidth(520)
        lay.addWidget(body, 0, Qt.AlignHCenter)
    lay.addStretch(2)
    return w
