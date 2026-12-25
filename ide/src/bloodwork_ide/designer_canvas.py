"""The WYSIWYG design surface for Bloodwork forms.

The form's client area is a render of the form's Bloodcell controls (or TUI controls) by the preview host
(``bloodcli.server()``), which returns RGBA pixels this canvas shows. Everything interactive is Qt, drawn on top:
window frame and caption, the menu strip of a MainMenu, grid, selection handles, rubber band, drop targets and the
component tray.

Hit testing uses the rectangles the render returns (``placed``), so containers that lay out their children and
page controls work. Renders run on a worker thread; requests are coalesced (only the latest document is rendered),
so a drag never queues up stale frames.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path

from qtpy.QtCore import QObject, QPoint, QRect, QRectF, QSize, Qt, QTimer, Signal
from qtpy.QtGui import QBrush, QColor, QCursor, QFont, QImage, QPainter, QPen, QPixmap
from qtpy.QtWidgets import QApplication, QMenu, QToolTip, QWidget

from .design_model import GRID, DesignSession, snap


_logged: set[str] = set()


def _log_once(what: str) -> None:
    """Paint-time errors repeat on every repaint: write each one once to
    ``<config dir>/designer_errors.log`` (full traceback) instead of raising into the event loop."""
    import traceback
    if what in _logged:
        return
    _logged.add(what)
    try:
        d = Path(os.environ.get("SPYDER_CONFDIR") or os.environ.get("BLOODWORK_STUDIO_CONFDIR")
                 or Path.home() / ".config" / "bloodwork")
        with open(d / "designer_errors.log", "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {what}\n{traceback.format_exc()}\n")
    except OSError:
        pass

PALETTE_MIME = "application/x-bloodwork-control-type"
TITLE_H = 30
MARGIN = 24
HANDLE = 7
TRAY_GAP = 24
# Phone frame: bezel around the screen.
PHONE_SIDE = 14
PHONE_TOP = 40
PHONE_BOTTOM = 40
PHONE_RADIUS = 34
# Plain form: a phone-sized form drawn as itself, a one-line label above it.
LABEL_H = 24
DIALOG_TITLE_H = 40       # bw_controls::form_host::DIALOG_TITLE_H

_HANDLE_CURSORS = {
    "nw": Qt.SizeFDiagCursor, "se": Qt.SizeFDiagCursor, "ne": Qt.SizeBDiagCursor,
    "sw": Qt.SizeBDiagCursor, "n": Qt.SizeVerCursor, "s": Qt.SizeVerCursor,
    "e": Qt.SizeHorCursor, "w": Qt.SizeHorCursor,
}


def colors(theme: str = "dark") -> dict:
    from .theme import ZED
    return ZED.get(theme, ZED["dark"])


_DOT_TILES: dict = {}


def paint_canvas_background(p: QPainter, rect, c: dict) -> None:
    """Graphite canvas: the theme's canvas colour with a 16 px dot grid (cached tile)."""
    key = (c.get("canvas", c["editor"]), c.get("canvas_dot", c["border_variant"]))
    tile = _DOT_TILES.get(key)
    if tile is None:
        tile = QPixmap(16, 16)
        tile.fill(QColor(key[0]))
        tp = QPainter(tile)
        tp.fillRect(0, 0, 1, 1, QColor(key[1]))
        tp.end()
        _DOT_TILES[key] = tile
    p.fillRect(rect, QBrush(tile))


def current_theme() -> str:
    try:
        from .spyder_patches import current_theme as ct
        return ct()
    except Exception:  # noqa: BLE001
        return "dark"


def handle_rects(r: QRect) -> dict[str, QRect]:
    h = HANDLE
    cx, cy = r.center().x(), r.center().y()
    pts = {"nw": (r.left(), r.top()), "n": (cx, r.top()), "ne": (r.right(), r.top()),
           "e": (r.right(), cy), "se": (r.right(), r.bottom()), "s": (cx, r.bottom()),
           "sw": (r.left(), r.bottom()), "w": (r.left(), cy)}
    return {k: QRect(x - h // 2, y - h // 2, h, h) for k, (x, y) in pts.items()}


def _claim_design_key(e) -> bool:
    from qtpy.QtCore import QEvent
    if e.type() != QEvent.ShortcutOverride:
        return False
    k, mods = e.key(), e.modifiers()
    if (k in (Qt.Key_Delete, Qt.Key_Backspace, Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down,
              Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter)
            and not mods & (Qt.ControlModifier | Qt.AltModifier)) or (
            mods & Qt.ControlModifier and k in (Qt.Key_A, Qt.Key_C, Qt.Key_X, Qt.Key_V, Qt.Key_Z, Qt.Key_Y)):
        e.accept()
        return True
    return False


# ============================================================================ preview renders
class PreviewRenderer(QObject):
    """Renders a session's document through the preview host (``bloodcli.server()``) on a worker thread.

    ``request()`` from the GUI thread; ``sig_ready(image, reply, latency_ms)`` back on the GUI
    thread. While a render runs, newer requests replace each other: only the latest is drawn next.
    """

    sig_ready = Signal(object, object, float)
    sig_failed = Signal(str)

    def __init__(self, session: DesignSession, parent=None):
        super().__init__(parent)
        self.session = session
        self._cond = threading.Condition()
        self._pending: tuple | None = None
        self._busy = False
        self._stop = False
        tmpdir = Path("/dev/shm") if Path("/dev/shm").is_dir() else Path(tempfile.gettempdir())
        fd, raw = tempfile.mkstemp(prefix="bloodwork-preview-", suffix=".rgba", dir=str(tmpdir))
        os.close(fd)
        self.raw_path = Path(raw)
        self.latencies: list[float] = []
        #: Density sent with every render: "touch" in a phone frame with Touch on.
        self.density = "standard"
        self._thread = threading.Thread(target=self._loop, daemon=True, name="bloodwork-preview")
        self._thread.start()

    def server(self):
        """The preview host this session's forms are drawn by."""
        from . import bloodcli
        return bloodcli.server()

    def request(self) -> None:
        s = self.session
        theme = None
        pdir = s.project_dir()
        job = (json.dumps(s.render_doc()), str(pdir) if pdir else None, theme, time.perf_counter(),
               self.density)
        with self._cond:
            self._pending = job
            self._cond.notify()

    def render_now(self) -> tuple[QImage, dict]:
        """Synchronous render (tests, first paint)."""
        s = self.session
        pdir = s.project_dir()
        srv = self.server()
        t0 = time.perf_counter()
        reply = srv.request("render", form=s.render_doc(), base_dir=str(pdir) if pdir else None,
                            out=str(self.raw_path), density=self.density)
        reply["$t0"] = t0
        srv.owner = id(s)
        return self._image(reply), reply

    def _image(self, reply: dict) -> QImage:
        w, h = int(reply["w"]), int(reply["h"])
        data = self.raw_path.read_bytes()
        img = QImage(data, w, h, w * 4, QImage.Format_RGBA8888)
        return img.copy()   # own the pixels (the buffer is reused)

    def _loop(self) -> None:
        from . import bloodcli
        while True:
            with self._cond:
                while self._pending is None and not self._stop:
                    self._cond.wait()
                if self._stop:
                    return
                doc_json, base, theme, t0, density = self._pending
                self._pending = None
            try:
                srv = self.server()
                reply = srv.request("render", form=json.loads(doc_json), base_dir=base,
                                    theme=theme, out=str(self.raw_path), density=density)
                srv.owner = id(self.session)
                reply["$t0"] = t0
                img = self._image(reply)
                latency = (time.perf_counter() - t0) * 1000.0
                self.latencies.append(latency)
                del self.latencies[:-500]
                self.sig_ready.emit(img, reply, latency)
            except Exception as exc:  # noqa: BLE001 - shown in the designer, never fatal
                self.sig_failed.emit(str(exc))

    def close(self) -> None:
        with self._cond:
            self._stop = True
            self._cond.notify()
        try:
            self.raw_path.unlink()
        except OSError:
            pass


# ============================================================================ overlay
class DesignOverlay(QWidget):
    """Transparent layer over the rendered client area: all interaction happens here."""

    sig_double_clicked = Signal(str)
    sig_place_finished = Signal()
    sig_context_menu = Signal(QPoint)

    def __init__(self, canvas: "FormCanvas"):
        super().__init__(canvas)
        self.canvas = canvas
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._drag = None
        self._band: QRect | None = None
        self.show_grid = True
        self.guides: list[tuple[str, int]] = []
        #: Edit Tab Order mode (Qt Designer's): numbered badges, clicks set the order. See set_tab_mode.
        self.tab_mode = False
        self._tab_clicks: dict = {}

    @property
    def session(self) -> DesignSession:
        return self.canvas.session

    def grid(self) -> tuple[int, int]:
        s = self.session
        if s.kind == "tui":
            return s.palette.tui_cell if s.palette else (10, 20)
        return GRID, GRID

    def snap_xy(self, x: int, y: int) -> tuple[int, int]:
        gx, gy = self.grid()
        return int(round(x / gx)) * gx, int(round(y / gy)) * gy

    def control_rect(self, name: str) -> QRect | None:
        try:
            if self.session.is_component(name):
                return None
            p = self.session.placed.get(name)
            if p is not None and not p.get("visible", True):
                return None
            r = self.session.abs_rect(name)
            return QRect(*[int(v) for v in r]) if r else None
        except Exception:  # noqa: BLE001 - one bad control must not break every repaint
            _log_once(f"control_rect {name}")
            return None

    def control_at(self, pos: QPoint) -> str | None:
        return self.session.control_at(pos.x(), pos.y())

    def is_hw(self) -> bool:
        """A hardware design: its parts are picked on the board picture (the render's regions)."""
        return self.session.kind == "firmware" and hasattr(self.session, "part_rects")

    def _paint_hw_selection(self, p: "QPainter", accent: QColor) -> None:
        """The selected parts' labels on the board picture, outlined (the first one filled stronger)."""
        for i, name in enumerate(self.session.selection):
            for r in self.session.part_rects(name):
                fill = QColor(accent)
                fill.setAlpha(70 if i == 0 else 40)
                p.setPen(QPen(accent, 2))
                p.setBrush(fill)
                p.drawRoundedRect(QRectF(*r).adjusted(-2, -2, 2, 2), 7, 7)

    def handle_at(self, pos: QPoint) -> tuple[str, str] | None:
        for name in self.session.selection:
            if self.session.is_page(name):      # its page control sizes it
                continue
            r = self.control_rect(name)
            if r is None:
                continue
            for key, hr in handle_rects(r).items():
                if hr.adjusted(-2, -2, 2, 2).contains(pos):
                    return name, key
        return None

    # ------------------------------------------------------------------ tab order mode
    def set_tab_mode(self, on: bool) -> None:
        """Edit Tab Order: every visual control shows its place in the tab order (``2.1`` = first in
        the container that is second on the form); clicking controls one after another gives them
        places 1, 2, 3... in their container (one undo step per click). Esc or toggling again leaves."""
        self.tab_mode = bool(on)
        self._tab_clicks = {}
        if on:
            self.canvas.set_pending_type(None)
            self.setFocus()
        self.canvas.sig_tab_mode.emit(self.tab_mode)
        self.update()

    def tab_badges(self) -> list[tuple[str, str, QRect]]:
        """(name, label, control rect) for every control in the tab order, parents first."""
        s = self.session
        out = []

        def go(parent, prefix):
            for i, name in enumerate(s.tab_order(parent)):
                label = f"{prefix}{i + 1}"
                r = self.control_rect(name)
                if r is not None:
                    out.append((name, label, r))
                go(name, label + ".")
        go(None, "")
        return out

    def _paint_tab_badges(self, p: "QPainter", accent: QColor) -> None:
        clicked = {n for names in self._tab_clicks.values() for n in names}
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(max(7.0, f.pointSizeF() - 1))
        p.setFont(f)
        fm = p.fontMetrics()
        for name, label, r in self.tab_badges():
            w = max(18, fm.horizontalAdvance(label) + 10)
            badge = QRect(r.x() + 2, r.y() + 2, w, 18)
            p.setPen(QPen(QColor("#ffffff"), 1))
            p.setBrush(QColor("#98c379") if name in clicked else accent)
            p.drawRoundedRect(QRectF(badge), 9, 9)
            p.setPen(QColor("#ffffff"))
            p.drawText(badge, int(Qt.AlignCenter), label)

    # ------------------------------------------------------------------ painting
    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        c = colors(current_theme())
        if self.show_grid and not self.tab_mode:
            gx, gy = self.grid()
            # Delphi's design grid: dots every GRID px, light on dark forms, dark on light ones
            dark = current_theme() != "light"
            dot = QColor("#ffffff" if dark else "#000000")
            dot.setAlpha(55 if dark else 70)
            tile = QPixmap(gx, gy)
            tile.fill(Qt.transparent)
            tp = QPainter(tile)
            tp.setPen(dot)
            tp.drawPoint(0, 0)
            tp.end()
            p.fillRect(self.rect(), QBrush(tile))
        p.setRenderHint(QPainter.Antialiasing, True)
        accent = QColor(c["accent"])
        for kind, v in self.guides:
            p.setPen(QPen(accent, 1, Qt.DashLine))
            if kind == "v":
                p.drawLine(v, 0, v, self.height())
            else:
                p.drawLine(0, v, self.width(), v)
        if self.is_hw():
            self._paint_hw_selection(p, accent)
        sel = self.session.selection
        for i, name in enumerate(sel):
            r = self.control_rect(name)
            if r is None:
                continue
            p.setPen(QPen(accent, 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(r).adjusted(-0.5, -0.5, 0.5, 0.5))
            primary = i == 0
            for hr in handle_rects(r).values():
                p.setPen(QPen(accent, 1))
                p.setBrush(QColor(accent) if primary else QColor("#ffffff"))
                p.drawRect(hr)
        if self._drag and self._drag[0] == "move":
            target = self._drag_target()
            if target:
                r = self.control_rect(target)
                if r is not None:
                    p.setPen(QPen(QColor("#98c379"), 2))
                    p.setBrush(Qt.NoBrush)
                    p.drawRect(QRectF(r).adjusted(1, 1, -1, -1))
        if self._band is not None:
            fill = QColor(accent)
            fill.setAlpha(40)
            p.setPen(QPen(accent, 1))
            p.setBrush(fill)
            p.drawRect(self._band.normalized())
        if self.tab_mode:
            self._paint_tab_badges(p, accent)
            p.setPen(QColor(c["text_muted"]))
            p.drawText(self.rect().adjusted(8, 4, -8, -4), int(Qt.AlignRight | Qt.AlignBottom),
                       "Edit Tab Order: click controls in order   (Esc leaves)")
        if self.canvas.pending_type:
            p.setPen(QColor(c["text_muted"]))
            p.drawText(self.rect().adjusted(8, 4, -8, -4), int(Qt.AlignRight | Qt.AlignBottom),
                       f"Click to place {self.canvas.pending_type}   (Esc cancels)")
        self._paint_menu_drop(p, c)
        p.end()

    def _paint_menu_drop(self, p: QPainter, c: dict) -> None:
        """The open menu's dropdown (and its open submenus) over the form, as the menu designer shows it."""
        panels, rows = self.canvas.menu_drop()
        if not panels:
            return
        off = self.pos()
        sel = set(self.session.selection)
        accent = QColor(c["accent"])
        for r in panels:
            r = r.translated(-off)
            p.setPen(QPen(QColor("#c8c8c8"), 1))
            p.setBrush(QColor("#ffffff"))
            p.drawRoundedRect(QRectF(r).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
        for key, r, item in rows:
            r = r.translated(-off)
            if key.startswith("+"):
                p.setPen(QPen(QColor("#a0a0a0"), 1, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(QRectF(r.adjusted(4, 2, -4, -2)), 4, 4)
                p.drawText(r, int(Qt.AlignCenter), "+ Item")
                continue
            props = item.get("props", {})
            cap = str(props.get("caption") or item["name"])
            if cap.strip() == "-":
                p.setPen(QColor("#d6d6d6"))
                p.drawLine(r.left() + 8, r.center().y(), r.right() - 8, r.center().y())
                if key in sel:
                    p.setPen(QPen(accent, 1))
                    p.setBrush(Qt.NoBrush)
                    p.drawRect(r.adjusted(2, 1, -2, -1))
                continue
            if key in sel:
                fill = QColor(accent)
                fill.setAlpha(40)
                p.setPen(QPen(accent, 1))
                p.setBrush(fill)
                p.drawRoundedRect(QRectF(r.adjusted(3, 1, -3, -1)), 4, 4)
            p.setPen(QColor("#202020"))
            p.drawText(r.adjusted(12, 0, -12, 0), int(Qt.AlignVCenter | Qt.AlignLeft), cap.replace("&", ""))
            right = str(props.get("shortcut") or "")
            if item.get("children"):
                right = "▸"
            if right:
                p.setPen(QColor("#808080"))
                p.drawText(r.adjusted(12, 0, -12, 0), int(Qt.AlignVCenter | Qt.AlignRight), right)
            if (item.get("events") or {}).get("on_click"):
                p.setPen(Qt.NoPen)
                p.setBrush(accent)
                p.drawEllipse(QRect(r.left() + 4, r.center().y() - 2, 4, 4))

    def _menu_drop_hit(self, pos: QPoint):
        """The dropdown row under ``pos`` (overlay coordinates): (key, item) or None."""
        at = pos + self.pos()
        panels, rows = self.canvas.menu_drop()
        for key, r, item in rows:
            if r.contains(at):
                return key, item
        if any(r.contains(at) for r in panels):
            return "", None
        return None

    # ------------------------------------------------------------------ mouse
    def mousePressEvent(self, e):  # noqa: N802
        self.setFocus()
        pos = e.pos()
        mods = e.modifiers()
        s = self.session
        hit = self._menu_drop_hit(pos)
        if hit is not None:
            key, _ = hit
            if key.startswith("+"):
                parent = key[1:]
                t = s.palette.menu_item_type(s.type_of(parent)) if s.palette else "MenuItem"
                new = s.add_child(parent, t, {"caption": "Item"})
                s.select([new])
            elif key:
                s.select([key])
            if e.button() == Qt.RightButton and key and not key.startswith("+"):
                self.sig_context_menu.emit(self.mapToGlobal(pos))
            self.update()
            self.canvas.update()
            return
        if e.button() == Qt.RightButton:
            hit = self.control_at(pos)
            if hit and hit not in s.selection:
                s.select([hit])
            elif not hit:
                s.select([])
            self.sig_context_menu.emit(self.mapToGlobal(pos))
            return
        if e.button() != Qt.LeftButton:
            return
        if self.tab_mode:
            hit = self.control_at(pos)
            order = {n for n, _, _ in self.tab_badges()}
            # a click on a control that is not in the tab order (inside one that is) counts for its
            # nearest ancestor that is
            while hit is not None and hit not in order:
                par = s.parent_of(hit)
                hit = par["name"] if par else None
            if hit:
                s.tab_click(hit, self._tab_clicks)
            self.update()
            return
        if self.canvas.pending_type:
            self.canvas.place(self.canvas.pending_type, pos, snap_to_grid=not (mods & Qt.AltModifier))
            if not (mods & Qt.ShiftModifier):
                self.canvas.set_pending_type(None)
                self.sig_place_finished.emit()
            self.update()
            return
        h = self.handle_at(pos)
        if h:
            name, key = h
            s.begin_live("Resize")
            self._drag = ("resize", name, key, pos, list(s.find(name)["bounds"]))
            return
        hit = self.control_at(pos)
        additive = bool(mods & (Qt.ControlModifier | Qt.ShiftModifier))
        if hit and not additive and self.canvas.page_click is not None and s.type_of(hit) == "PageHost":
            # the page drawn inside belongs to its own form: a click on one of its controls edits it there
            r = self.control_rect(hit)
            if r is not None and self.canvas.page_click(hit, pos.x() - r.x(), pos.y() - r.y()):
                return
        if hit and not additive:
            self._design_click(hit, pos)
            hit = self.control_at(pos) or hit
        if hit:
            if additive:
                s.select([hit], toggle=True)
            elif hit not in s.selection:
                s.select([hit])
            else:
                s.select([hit] + [n for n in s.selection if n != hit])
            if hit in s.selection:
                s.begin_live("Move")
                # a page of a page control never moves (G8: dragging one took it out of its tab control)
                starts = {n: list(s.find(n)["bounds"]) for n in s.selection
                          if s.find(n) is not None and "bounds" in s.find(n) and not s.is_page(n)}
                self._drag = ("move", hit, pos, starts, False)
        else:
            if not additive:
                s.select([])
            self._drag = ("band", pos, additive)
            self._band = QRect(pos, pos)
        self.update()

    def _design_click(self, name: str, pos: QPoint) -> None:
        """A click on a page control's tab switches the page (the control's own ``design_click``)."""
        r = self.control_rect(name)
        if r is None:
            return
        try:
            from . import bloodcli
            rend = self.canvas.renderer
            srv = rend.server() if isinstance(rend, PreviewRenderer) else bloodcli.server()
            if getattr(srv, "owner", None) != id(self.session):
                self.canvas.render_sync()     # the shared preview host holds another form
            reply = srv.request("design_click", name=name, x=pos.x() - r.x(), y=pos.y() - r.y())
        except Exception:  # noqa: BLE001
            return
        change = reply.get("change")
        # a control may change another one (a bottom bar switching the page control it drives)
        target = (change or {}).get("control") or name
        if change and self.session.find(target) is not None \
                and self.session.get_prop(target, change["prop"]) != change["value"]:
            self.session.set_prop(target, change["prop"], change["value"])

    def _drag_target(self) -> str | None:
        """While moving: the container the selection would drop into (None = where it is)."""
        if not self._drag or self._drag[0] != "move" or not self._drag[4]:
            return None
        s = self.session
        primary = self._drag[1]
        r = self.control_rect(primary)
        if r is None:
            return None
        c = r.center()
        target = s.container_at(c.x(), c.y(), exclude=set(s.selection))
        cur = s.parent_of(primary)
        return target if target != (cur["name"] if cur else None) else None

    def _align_guides(self, name: str, rect: list[int]) -> tuple[int, int, list]:
        """Snap the moving rect's edges to siblings' edges (within 4 px): extra dx, dy and guides."""
        s = self.session
        par = s.parent_of(name)
        sib = [n["name"] for n in (par.get("children", []) if par else s.doc.get("children", []))
               if n["name"] not in s.selection]
        ox, oy = 0, 0
        if par is not None:
            pr = s.client_origin(par["name"]) or [0, 0]
            ox, oy = pr[0], pr[1]
        x, y, w, h = rect
        best_x = best_y = None
        guides = []
        for n in sib:
            r = s.abs_rect(n)
            if not r:
                continue
            for edge in (r[0], r[0] + r[2]):
                for mine in (x + ox, x + ox + w):
                    d = edge - mine
                    if abs(d) <= 4 and (best_x is None or abs(d) < abs(best_x[0])):
                        best_x = (d, edge)
            for edge in (r[1], r[1] + r[3]):
                for mine in (y + oy, y + oy + h):
                    d = edge - mine
                    if abs(d) <= 4 and (best_y is None or abs(d) < abs(best_y[0])):
                        best_y = (d, edge)
        dx = best_x[0] if best_x else 0
        dy = best_y[0] if best_y else 0
        if best_x:
            guides.append(("v", best_x[1]))
        if best_y:
            guides.append(("h", best_y[1]))
        return dx, dy, guides

    def mouseMoveEvent(self, e):  # noqa: N802
        if getattr(self, "_in_move", False):
            return  # a move delivered while the previous one is still updating the document
        self._in_move = True
        try:
            self._mouse_move(e)
        finally:
            self._in_move = False

    def _mouse_move(self, e) -> None:
        pos = e.pos()
        no_snap = bool(e.modifiers() & Qt.AltModifier)
        s = self.session
        if self._drag is None:
            h = self.handle_at(pos)
            if h:
                self.setCursor(_HANDLE_CURSORS[h[1]])
            elif self.canvas.pending_type:
                self.setCursor(Qt.CrossCursor)
            elif self.control_at(pos):
                self.setCursor(Qt.PointingHandCursor if self.is_hw() else Qt.SizeAllCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
            return
        kind = self._drag[0]
        if kind == "move":
            _, primary, start, starts, moved = self._drag
            dx, dy = pos.x() - start.x(), pos.y() - start.y()
            if not moved and abs(dx) + abs(dy) < 3:
                return
            self._drag = ("move", primary, start, starts, True)
            if primary not in starts:
                return
            px, py = starts[primary][0], starts[primary][1]
            if not no_snap:
                sx, sy = self.snap_xy(px + dx, py + dy)
                dx, dy = sx - px, sy - py
            gdx, gdy, self.guides = (0, 0, []) if no_snap or s.kind == "tui" else \
                self._align_guides(primary, [px + dx, py + dy, starts[primary][2], starts[primary][3]])
            for n, (x, y, w, h) in starts.items():
                s.set_bounds(n, [x + dx + gdx, y + dy + gdy, w, h], live=True)
        elif kind == "resize":
            _, name, key, start, (x, y, w, h) = self._drag
            dx, dy = pos.x() - start.x(), pos.y() - start.y()
            left, top, right, bottom = x, y, x + w, y + h
            if "w" in key:
                left = x + dx
            if "e" in key:
                right = x + w + dx
            if "n" in key:
                top = y + dy
            if "s" in key:
                bottom = y + h + dy
            if not no_snap:
                gx, gy = self.grid()
                left = int(round(left / gx)) * gx if "w" in key else left
                right = int(round(right / gx)) * gx if "e" in key else right
                top = int(round(top / gy)) * gy if "n" in key else top
                bottom = int(round(bottom / gy)) * gy if "s" in key else bottom
            right, bottom = max(right, left + 8), max(bottom, top + 8)
            s.set_bounds(name, [left, top, right - left, bottom - top], live=True)
        elif kind == "band":
            self._band = QRect(self._drag[1], pos)
        self.update()

    def mouseReleaseEvent(self, e):  # noqa: N802
        if self._drag is None:
            return
        kind = self._drag[0]
        s = self.session
        if kind == "move":
            target = self._drag_target()
            moved = self._drag[4]
            self.guides = []
            s.end_live()
            if moved and self._drag[1] in self._drag[3]:     # a dragged page moved nothing
                primary = self._drag[1]
                r = self.control_rect(primary)
                if r is not None:
                    c = r.center()
                    dest = s.container_at(c.x(), c.y(), exclude=set(s.selection))
                    for n in list(s.selection):
                        if not s.is_page(n):
                            s.reparent(n, dest)
            _ = target
        elif kind == "resize":
            s.end_live()
        elif kind == "band" and self._band is not None:
            band = self._band.normalized()
            if (band.width() > 2 or band.height() > 2) and self.is_hw():
                hits = [c["name"] for c in s.doc.get("components", [])
                        if any(QRect(*r).intersects(band) for r in s.part_rects(c["name"]))]
                s.select(hits, add=self._drag[2])
            elif band.width() > 2 or band.height() > 2:
                hits = [n for n in s.placed_order if (self.control_rect(n) or QRect()).intersects(band)]
                inner = {h for h in hits if any(o != h and s.is_within(h, o) for o in hits)}
                s.select([h for h in hits if h not in inner], add=self._drag[2])
        self._drag = None
        self._band = None
        self.update()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        if e.button() == Qt.LeftButton:
            hit = self._menu_drop_hit(e.pos())
            if hit is not None:
                key, _ = hit
                if key and not key.startswith("+"):
                    self.sig_double_clicked.emit(key)     # an item's on_click handler, as on a control
                return
            self.sig_double_clicked.emit(self.control_at(e.pos()) or "")

    # ------------------------------------------------------------------ keyboard
    def event(self, e):  # noqa: N802
        if _claim_design_key(e):
            return True
        from qtpy.QtCore import QEvent
        if e.type() == QEvent.ToolTip and self.is_hw():
            tip = self.tooltip_at(e.pos())
            if tip:
                QToolTip.showText(e.globalPos(), tip, self)
            else:
                QToolTip.hideText()
                e.ignore()
            return True
        return super().event(e)

    def tooltip_at(self, pos: QPoint) -> str:
        """A hardware design: the part (type, pin, problems) or the free pin under the mouse."""
        h = self.session.hit_at(pos.x(), pos.y()) if self.is_hw() else None
        return self.session.hit_tip(h) if h else ""

    def keyPressEvent(self, e):  # noqa: N802
        key, mods = e.key(), e.modifiers()
        s = self.session
        if key == Qt.Key_Escape and self.tab_mode:
            self.set_tab_mode(False)
        elif key == Qt.Key_Escape:
            if self.canvas.pending_type:
                self.canvas.set_pending_type(None)
            elif s.selection:
                par = s.parent_of(s.selection[0])
                s.select([par["name"]] if par else [])
        elif key in (Qt.Key_Delete, Qt.Key_Backspace):
            if s.selection:
                self.canvas.sig_delete_requested.emit(list(s.selection))
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            if s.selection:
                self.sig_double_clicked.emit(s.selection[0])
        elif key in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down) and s.selection:
            gx, gy = self.grid()
            big = bool(mods & Qt.ShiftModifier) or s.kind == "tui"
            sx, sy = (gx, gy) if big else (1, 1)
            dx = {Qt.Key_Left: -sx, Qt.Key_Right: sx}.get(key, 0)
            dy = {Qt.Key_Up: -sy, Qt.Key_Down: sy}.get(key, 0)
            if mods & Qt.ControlModifier:
                with s.transaction("size"):
                    for n in s.selection:
                        node = s.find(n)
                        if node and "bounds" in node and not s.is_page(n):
                            node["bounds"][2] = max(8, node["bounds"][2] + dx)
                            node["bounds"][3] = max(8, node["bounds"][3] + dy)
            else:
                s.move_by(s.selection, dx, dy)
        elif mods & Qt.ControlModifier and key == Qt.Key_A:
            # walk() yields (node, parent) dicts: the selection holds names (a node dict here once broke
            # control_rect on every repaint after Ctrl+A).
            s.select([n["name"] for n, _ in s.walk()] + ([c["name"] for c in s.doc.get("components", [])]
                                                          if self.is_hw() else []))
        elif mods & Qt.ControlModifier and key == Qt.Key_C:
            self.canvas.copy()
        elif mods & Qt.ControlModifier and key == Qt.Key_X:
            self.canvas.cut()
        elif mods & Qt.ControlModifier and key == Qt.Key_V:
            self.canvas.paste()
        elif mods & Qt.ControlModifier and key == Qt.Key_Z:
            s.redo() if mods & Qt.ShiftModifier else s.undo()
        elif mods & Qt.ControlModifier and key == Qt.Key_Y:
            s.redo()
        else:
            super().keyPressEvent(e)
            return
        self.update()

    # ------------------------------------------------------------------ drag & drop from the palette
    def dragEnterEvent(self, e):  # noqa: N802
        if e.mimeData().hasFormat(PALETTE_MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):  # noqa: N802
        if e.mimeData().hasFormat(PALETTE_MIME):
            e.acceptProposedAction()

    def dropEvent(self, e):  # noqa: N802
        md = e.mimeData()
        if not md.hasFormat(PALETTE_MIME):
            return
        type_name = bytes(md.data(PALETTE_MIME)).decode()
        self.canvas.place(type_name, e.pos())
        self.canvas.set_pending_type(None)
        e.acceptProposedAction()
        self.setFocus()


# ============================================================================ component tray
class ComponentTray(QWidget):
    """Non-visual components under the form (Lazarus style): icon + name; click selects, Del deletes,
    double-click opens the default event (a menu: the menu editor)."""

    ITEM_W = 84
    ITEM_H = 62
    HEADER = 20
    PAD = 6

    def __init__(self, canvas: "FormCanvas"):
        super().__init__(canvas)
        self.canvas = canvas
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAcceptDrops(True)
        self._icons: dict = {}

    @property
    def session(self) -> DesignSession:
        return self.canvas.session

    def names(self) -> list[str]:
        """The components, then the controls the preview reports closed (an overlay as the app starts:
        not drawn on the page, so it is picked here and opened with its ``open`` property)."""
        s = self.session
        closed = [n for n in getattr(s, "placed_order", []) if (s.placed.get(n) or {}).get("closed")]
        return [c["name"] for c in s.doc.get("components", [])] + closed

    def preferred_height(self, width: int) -> int:
        if not self.names():          # nothing yet: a thin strip with the hint (the mock-up's form fills the pane)
            return self.HEADER + 2
        per_row = max(1, (width - 2 * self.PAD) // self.ITEM_W)
        rows = max(1, (len(self.names()) + per_row - 1) // per_row)
        return self.HEADER + rows * self.ITEM_H + self.PAD

    def item_rects(self) -> list[tuple[str, QRect]]:
        per_row = max(1, (self.width() - 2 * self.PAD) // self.ITEM_W)
        out = []
        for i, name in enumerate(self.names()):
            r, c = divmod(i, per_row)
            out.append((name, QRect(self.PAD + c * self.ITEM_W, self.HEADER + r * self.ITEM_H,
                                    self.ITEM_W - 4, self.ITEM_H - 4)))
        return out

    def item_at(self, pos: QPoint) -> str | None:
        return next((n for n, r in self.item_rects() if r.contains(pos)), None)

    def _pixmap(self, type_name: str):
        if type_name not in self._icons:
            meta = self.session.palette.meta(type_name) if self.session.palette else None
            icon = (meta or {}).get("icon")
            self._icons[type_name] = QPixmap(icon) if icon else None
        return self._icons[type_name]

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = colors(current_theme())
        frame = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(c["border"]), 1, Qt.DashLine))
        p.setBrush(QColor(c["surface"]))
        p.drawRoundedRect(frame, 6, 6)
        f = QFont(self.font())
        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(QColor(c["text_muted"]))
        names = self.names()
        hw = self.session.kind == "firmware"
        p.drawText(QRectF(8, 2, self.width() - 16, self.HEADER - 2), int(Qt.AlignLeft | Qt.AlignVCenter),
                   ("Hardware parts — click one here or its label on the board (red: a problem; hover for why)" if names else
                    "Hardware parts: drop pins, buses, sensors, motors, radios from the Hardware palette pages") if hw else
                   "Components (and closed sheets)" if any(self.session.is_closed(n) for n in names) else
                   "Components" if names else
                   "Components: timers, queries, menus and other non-visual components land here")
        bad = {d.get("component") for d in self.session.problems() if d.get("level") == "error"} if hw else set()
        sel = set(self.session.selection)
        accent = QColor(c["accent"])
        for name, r in self.item_rects():
            node = self.session.find(name) or {}
            if name in sel:
                fill = QColor(accent)
                fill.setAlpha(46)
                p.setPen(QPen(accent, 1))
                p.setBrush(fill)
                p.drawRoundedRect(QRectF(r).adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
            if name in bad:
                p.setPen(QPen(QColor("#c8432f"), 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(QRectF(r).adjusted(1, 1, -1, -1), 5, 5)
            pm = self._pixmap(node.get("type", ""))
            if pm is not None and not pm.isNull():
                p.drawPixmap(QRect(r.center().x() - 12, r.y() + 4, 24, 24), pm)
            p.setPen(QColor(c["text"]))
            p.drawText(QRect(r.x() + 2, r.y() + 30, r.width() - 4, 14), int(Qt.AlignCenter),
                       p.fontMetrics().elidedText(name, Qt.ElideRight, r.width() - 4))
            p.setPen(QColor(c["text_muted"]))
            sub = node.get("type", "") + (" · closed" if self.session.is_closed(name) else "")
            p.drawText(QRect(r.x() + 2, r.y() + 44, r.width() - 4, 13), int(Qt.AlignCenter),
                       p.fontMetrics().elidedText(sub, Qt.ElideRight, r.width() - 4))
        p.end()

    def mousePressEvent(self, e):  # noqa: N802
        self.setFocus()
        s = self.session
        hit = self.item_at(e.pos())
        if e.button() == Qt.RightButton:
            if hit and hit not in s.selection:
                s.select([hit])
            self.canvas.overlay.sig_context_menu.emit(self.mapToGlobal(e.pos()))
            return
        pending = self.canvas.pending_type
        if pending and s.palette and not s.palette.is_visual(pending):
            s.add_control(pending, 0, 0)
            self.canvas.set_pending_type(None)
            self.canvas.overlay.sig_place_finished.emit()
            return
        if hit is None:
            s.select([])
        elif e.modifiers() & (Qt.ControlModifier | Qt.ShiftModifier):
            s.select([hit], toggle=True)
        else:
            s.select([hit])
        self.update()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        hit = self.item_at(e.pos())
        if e.button() == Qt.LeftButton and hit:
            self.canvas.overlay.sig_double_clicked.emit(hit)

    def event(self, e):  # noqa: N802
        if _claim_design_key(e):
            return True
        from qtpy.QtCore import QEvent
        if e.type() == QEvent.ToolTip and self.session.kind == "firmware":
            hit = self.item_at(e.pos())
            if hit and hasattr(self.session, "hit_tip"):
                QToolTip.showText(e.globalPos(), self.session.hit_tip({"kind": "part", "component": hit}), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(e)

    def keyPressEvent(self, e):  # noqa: N802
        self.canvas.overlay.keyPressEvent(e)
        self.update()

    def dragEnterEvent(self, e):  # noqa: N802
        if e.mimeData().hasFormat(PALETTE_MIME):
            e.acceptProposedAction()

    def dropEvent(self, e):  # noqa: N802
        t = bytes(e.mimeData().data(PALETTE_MIME)).decode()
        self.session.add_control(t, 0, 0)
        e.acceptProposedAction()


# ============================================================================ the canvas
class FormCanvas(QWidget):
    """Window chrome + menu strip + rendered client image + overlay + component tray."""

    sig_pending_changed = Signal(object)
    sig_delete_requested = Signal(list)
    sig_menu_item_clicked = Signal(str)
    sig_status = Signal(str)
    #: Edit Tab Order mode switched on (True) or off.
    sig_tab_mode = Signal(bool)

    def __init__(self, session: DesignSession, parent=None, live_render: bool = True):
        super().__init__(parent)
        self.session = session
        self.pending_type: str | None = None
        self.image: QImage | None = None
        self.last_reply: dict = {}
        self.render_error: str | None = None
        self.overlay = DesignOverlay(self)
        self.tray = ComponentTray(self)
        self.renderer = self._new_renderer() if live_render else None
        if self.renderer is not None:
            self.renderer.sig_ready.connect(self._on_rendered)
            self.renderer.sig_failed.connect(self._on_render_failed)
        self._form_drag = None
        self._menu_hits: list[tuple[str, QRect]] = []
        #: Set by the designer: (page host, x, y inside it) -> True when a control of the page form it
        #: shows was hit (that form's tab is then current with the control selected).
        self.page_click = None
        #: Phone preview: (frame id, label, (screen w, h) in dp) or None for the desktop window.
        self.phone: tuple[str, str, tuple[int, int]] | None = None
        self.touch = False
        self.landscape_pref = False
        #: Stage F1: the project builds for Android (its forms are phone-sized and drawn plain, without
        #: a window frame) and the phone they are sized for (targets.Device).
        self.mobile = False
        self.device = None
        self.setMouseTracking(True)
        session.subscribe(self._on_session)
        self._layout()
        if self.renderer is not None:
            self.renderer.request()

    def _new_renderer(self):
        """Forms and TUI forms: the preview host's render."""
        return PreviewRenderer(self.session, self)

    # ------------------------------------------------------------------ geometry
    def menu_component(self) -> dict | None:
        pal = self.session.palette
        return next((c for c in self.session.doc.get("components", [])
                     if (pal.menu_role(c.get("type")) if pal else
                         ("bar" if c.get("type") == "MainMenu" else None)) == "bar"), None)

    def menu_path(self) -> list[dict]:
        """The menu bar's items from its top-level item down to the selected one (empty: none of the bar's
        items is selected, so no dropdown is open)."""
        menu = self.menu_component()
        sel = self.session.selection
        if menu is None or len(sel) != 1:
            return []
        path, name = [], sel[0]
        while name and name != menu["name"]:
            node = next((n for n, _ in self._walk_menu(menu) if n["name"] == name), None)
            if node is None:
                return []
            path.insert(0, node)
            parent = self._menu_parent(menu, name)
            if parent is None:
                return []
            name = parent["name"]
        return path

    @staticmethod
    def _walk_menu(node: dict, parent: dict | None = None):
        for ch in node.get("children", []):
            yield ch, node
            yield from FormCanvas._walk_menu(ch, ch)

    def _menu_parent(self, menu: dict, name: str) -> dict | None:
        return next((p for n, p in self._walk_menu(menu) if n["name"] == name), None)

    def menu_drop(self) -> tuple[list[QRect], list[tuple[str, QRect, dict]]]:
        """Canvas geometry of the open dropdowns: their panels, and rows as (item name, rect, item) with a
        ("+<parent>", rect, parent) row that adds an item to each panel."""
        path = self.menu_path()
        if not path:
            return [], []
        top = path[0]
        hit = next((r for n, r in getattr(self, "_menu_hits", []) if n == top["name"]), None)
        if hit is None:
            return [], []
        fm = self.fontMetrics()
        panels, rows = [], []
        x, y = hit.left(), hit.bottom() + 2
        # Open: the top-level item, then every item along the path that has its own items.
        chain = [top] + [p for p in path[1:] if p.get("children")]
        for depth, owner in enumerate(chain):
            items = owner.get("children", [])
            width = max([160] + [fm.horizontalAdvance(str((i.get("props") or {}).get("caption") or i["name"]))
                                 + fm.horizontalAdvance(str((i.get("props") or {}).get("shortcut") or "")) + 64
                                 for i in items])
            ry = y
            row_of = {}
            for it in items:
                cap = str((it.get("props") or {}).get("caption") or "")
                h = 9 if cap.strip() == "-" else 26
                r = QRect(x, ry, width, h)
                rows.append((it["name"], r, it))
                row_of[it["name"]] = r
                ry += h
            rows.append(("+" + owner["name"], QRect(x, ry + 2, width, 24), owner))
            panels.append(QRect(x - 2, y - 4, width + 4, ry - y + 32))
            nxt = chain[depth + 1] if depth + 1 < len(chain) else None
            if nxt is not None and nxt["name"] in row_of:
                x, y = x + width + 2, row_of[nxt["name"]].top()
        return panels, rows

    def menu_h(self) -> int:
        if self.menu_component() is None:
            return 0
        return self.session.palette.menu_bar_h if self.session.palette else 28

    @property
    def presentation(self) -> str:
        return self.session.presentation if self.session.kind != "tui" else "Window"

    def plain(self) -> bool:
        """Drawn as the form alone (no window frame, no phone): forms of a mobile project, and pages,
        sheets and dialogs anywhere. A phone frame chosen in the toolbar still shows."""
        return self.phone is None and self.session.kind != "tui" and (self.mobile or self.presentation != "Window")

    def client_origin(self) -> QPoint:
        if self.phone is not None:
            return QPoint(MARGIN + PHONE_SIDE, MARGIN + PHONE_TOP + self.menu_h())
        if self.plain():
            title = DIALOG_TITLE_H if self.presentation == "Dialog" else 0
            return QPoint(MARGIN + 1, MARGIN + LABEL_H + title + self.menu_h() + self.tray_above_h())
        return QPoint(MARGIN + 1, MARGIN + TITLE_H + self.menu_h())

    def tray_above(self) -> bool:
        """A hardware design's board is tall: its parts' tray goes above it, always in view."""
        return self.session.kind == "firmware" and self.phone is None

    def tray_w(self) -> int:
        return max(self.form_size()[0] + 2, 420)

    def tray_above_h(self) -> int:
        return self.tray.preferred_height(self.tray_w()) + 10 if self.tray_above() else 0

    def set_mobile(self, mobile: bool, device=None) -> None:
        self.mobile, self.device = bool(mobile), device
        self._layout()
        self.update()
        self.overlay.update()

    def plain_label(self) -> str:
        w, h = self.form_size()
        if self.session.kind == "firmware":
            b = self.session.board
            n = len(self.session.doc.get("components", []))
            errs = [d for d in self.session.problems() if d.get("level") == "error"]
            state = f"{len(errs)} error(s): {errs[0]['message']}" if errs else "no errors"
            return f"{self.session.doc.get('caption') or self.session.doc.get('name', '')}  ·  {b.get('name', '')}  ·  {n} part(s)  ·  {state}"
        p = self.presentation
        what = {"Window": "window" if not self.mobile else "screen", "Page": "page", "Sheet": "bottom sheet",
                "Dialog": "dialog"}[p]
        text = f"{self.session.doc.get('name', '')}  ·  {what}  ·  {w} × {h}"
        if self.mobile and self.device is not None:
            text += f"  ·  {self.device.label}"
            cw, ch = self.device.content_size()
            if p == "Sheet" and w != cw:
                text += f" (sheets are {cw} wide)"
            elif p == "Window" and (w, h) != (cw, ch):
                text += f" (screen {cw} × {ch})"
        return text

    def _paint_plain(self, p: "QPainter", c: dict, form_sel: bool) -> None:
        w, h = self.form_size()
        o = self.client_origin()
        mh = self.menu_h()
        accent = QColor(c["accent"])
        pres = self.presentation
        f = QFont(self.font())
        p.setFont(f)
        p.setPen(QColor(c["accent"] if form_sel else c["text_muted"]))
        p.drawText(QRect(MARGIN, MARGIN, max(w, 600), LABEL_H - 4), int(Qt.AlignVCenter | Qt.AlignLeft),
                   self.plain_label())
        top = o.y() - mh - (DIALOG_TITLE_H if pres == "Dialog" else 0)
        outline = QRectF(o.x() - 0.5, top - 0.5, w + 1, (o.y() + h) - top + 1)
        p.setPen(QPen(accent if form_sel else QColor(c["border"]), 1))
        p.setBrush(Qt.NoBrush)
        radius = 12 if pres == "Dialog" else (16 if pres == "Sheet" else 0)
        if radius:
            p.drawRoundedRect(outline, radius, radius)
        else:
            p.drawRect(outline)
        if pres == "Dialog":
            bar = QRect(o.x(), top, w, DIALOG_TITLE_H)
            p.setBrush(QColor("#f5f4ef"))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(bar), 12, 12)
            p.fillRect(QRect(bar.x(), bar.y() + 12, bar.width(), bar.height() - 12), QColor("#f5f4ef"))
            p.setPen(QColor("#e2e0d8"))
            p.drawLine(bar.bottomLeft(), bar.bottomRight())
            p.setPen(QColor("#1f1e1d"))
            fb = QFont(self.font())
            fb.setBold(True)
            p.setFont(fb)
            p.drawText(bar.adjusted(16, 0, -16, 0), int(Qt.AlignVCenter | Qt.AlignLeft), self.session.doc.get("caption", ""))
            p.setFont(self.font())

    # ------------------------------------------------------------------ phone frames
    def set_phone(self, frame: str | None, landscape: bool = False, touch: bool | None = None) -> None:
        """Shows the form inside a phone frame (``targets.FRAMES`` id), or the desktop window (None)."""
        from . import targets as T
        size = T.frame_size(frame, landscape) if frame else None
        self.phone = (frame, T.FRAMES[frame][0] + (", landscape" if landscape else ""), size) if size else None
        if touch is not None:
            self.touch = bool(touch)
        if self.renderer is not None:
            want = "touch" if (self.phone is not None and self.touch) else "standard"
            changed = self.renderer.density != want
            self.renderer.density = want
            if changed:
                self.renderer.request()
        self._layout()
        self.update()
        self.overlay.update()

    def screen_rect(self) -> QRect | None:
        """The phone screen in canvas coordinates (the form's top-left is its top-left)."""
        if self.phone is None:
            return None
        o = self.client_origin()
        sw, sh = self.phone[2]
        return QRect(o.x(), o.y() - self.menu_h(), sw, sh)

    def _paint_phone(self, p: "QPainter", c: dict) -> None:
        scr = self.screen_rect()
        body = QRectF(scr.adjusted(-PHONE_SIDE, -PHONE_TOP, PHONE_SIDE, PHONE_BOTTOM))
        p.setPen(QPen(QColor("#3a3f4b"), 2))
        p.setBrush(QColor("#1b1d23"))
        p.drawRoundedRect(body, PHONE_RADIUS, PHONE_RADIUS)
        # speaker slot and camera
        top = body.top() + PHONE_TOP / 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3a3f4b"))
        p.drawRoundedRect(QRectF(body.center().x() - 28, top - 3, 56, 6), 3, 3)
        p.drawEllipse(QRectF(body.center().x() + 40, top - 4, 8, 8))
        p.fillRect(scr, QColor("#f7f7f7" if self.session.kind != "tui" else "#1e1e1e"))

    def form_size(self) -> tuple[int, int]:
        vs = getattr(self.session, "view_size", None)
        if vs:
            return int(vs[0]), int(vs[1])   # a hardware design: the board picture's size
        w, h = self.session.doc.get("size", [400, 300])
        return int(w), int(h)

    def _layout(self) -> None:
        w, h = self.form_size()
        o = self.client_origin()
        self.overlay.setGeometry(o.x(), o.y(), w, h)
        bottom = o.y() + h
        right = o.x() + w
        if self.phone is not None:
            sw, sh = self.phone[2]
            bottom = max(bottom, o.y() - self.menu_h() + sh + PHONE_BOTTOM) + 22
            right = max(right, o.x() + sw + PHONE_SIDE)
        tray_w = self.tray_w()
        th = self.tray.preferred_height(tray_w)
        if self.tray_above():
            self.tray.setGeometry(MARGIN, MARGIN + LABEL_H, tray_w, th)
            self.setMinimumSize(QSize(max(right - MARGIN, tray_w) + 2 * MARGIN + 16, bottom + MARGIN))
        else:
            self.tray.setGeometry(MARGIN, bottom + TRAY_GAP, tray_w, th)
            self.setMinimumSize(QSize(max(right - MARGIN, tray_w) + 2 * MARGIN + 16, bottom + TRAY_GAP + th + MARGIN))
        self.resize(self.minimumSize())

    def _on_session(self, what: str) -> None:
        if what == "design" and self.renderer is not None:
            self.renderer.request()         # an overlay shown / hidden in the designer: the form is unchanged
        if what == "doc":
            self._layout()
            if self.renderer is not None:
                self.renderer.request()
        self.update()
        self.overlay.update()
        self.tray.update()

    def _on_rendered(self, img: QImage, reply: dict, latency: float) -> None:
        # G8: a background render requested before a newer (sync) render was shown is stale: its placed
        # rectangles would hit-test controls of an older document (the click lands on the wrong control).
        t0 = reply.get("$t0")
        if t0 is not None and t0 < getattr(self, "_shown_t0", float("-inf")):
            return
        if t0 is not None:
            self._shown_t0 = t0
        self.image = img
        self.last_reply = reply
        self.render_error = None
        self.session.set_placed(reply.get("placed", []))
        self.session.set_live_columns(reply.get("datasets"))
        if self.session.kind == "firmware":
            self.session._emit("checks")     # the Inspector's Problems row and the status line follow
        # closed overlays are listed in the tray: its height follows how many there are
        n = len(self.tray.names())
        size = self.form_size()
        if n != getattr(self, "_tray_n", None) or size != getattr(self, "_laid_size", None):
            self._tray_n = n
            self._laid_size = size
            self._layout()
        self.tray.update()
        warn = reply.get("warnings") or []
        ms = reply.get("ms", {})
        if hasattr(self.session, "status_text"):
            self.sig_status.emit(self.session.status_text())
        else:
            self.sig_status.emit(f"render {ms.get('total', 0):.0f} ms (round trip {latency:.0f} ms)"
                             + (f" — {len(warn)} warning(s): {warn[0]['message']}" if warn else ""))
        self.update()
        self.overlay.update()

    def _on_render_failed(self, msg: str) -> None:
        self.render_error = msg
        self.sig_status.emit("preview failed: " + msg.splitlines()[0][:200])
        self.update()

    def render_sync(self) -> None:
        """Render now on this thread (tests, screenshots)."""
        if self.renderer is None:
            self.renderer = self._new_renderer()
        img, reply = self.renderer.render_now()
        self._on_rendered(img, reply, 0.0)

    # ------------------------------------------------------------------ painting
    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = colors(current_theme())
        paint_canvas_background(p, self.rect(), c)
        w, h = self.form_size()
        mh = self.menu_h()
        form_sel = not self.session.selection
        accent = QColor(c["accent"])
        if self.phone is not None:
            self._paint_phone(p, c)
        elif self.plain():
            self._paint_plain(p, c, form_sel)
        else:
            frame = QRect(MARGIN, MARGIN, w + 2, TITLE_H + mh + h + 1)
            p.setPen(QPen(accent if form_sel else QColor("#5a5a5a"), 1))
            p.setBrush(QColor(c["panel"]))
            p.drawRect(QRectF(frame).adjusted(0.5, 0.5, -0.5, -0.5))
            # the form's window frame, as the Delphi designer shows it: title bar with the app icon and the
            # caption, minimise / maximise / close on the right
            bar = QRect(MARGIN + 1, MARGIN + 1, w, TITLE_H - 1)
            p.fillRect(bar, QColor("#3c3c3c"))
            icon_r = QRect(bar.x() + 8, bar.y() + (bar.height() - 16) // 2, 16, 16)
            p.setPen(Qt.NoPen)
            p.setBrush(accent)
            p.drawRoundedRect(QRectF(icon_r), 3, 3)
            p.setPen(QColor("#ffffff"))
            fi = QFont(self.font())
            fi.setBold(True)
            fi.setPixelSize(11)
            p.setFont(fi)
            p.drawText(icon_r, int(Qt.AlignCenter), "B")
            f = QFont(self.font())
            p.setFont(f)
            p.setPen(QColor(c["text"]))
            p.drawText(QRect(icon_r.right() + 8, bar.y(), w - 160, bar.height()), int(Qt.AlignVCenter | Qt.AlignLeft),
                       self.session.doc.get("caption", ""))
            glyph = QPen(QColor("#d8d8d8"), 1)
            cy = bar.y() + bar.height() // 2
            for i, kind in enumerate(("min", "max", "close")):
                cx = bar.right() - 112 + i * 40
                gbox = QRect(cx, bar.y(), 40, bar.height())
                if kind == "close" and form_sel:
                    p.fillRect(gbox, QColor("#c42b1c"))
                p.setPen(glyph)
                p.setBrush(Qt.NoBrush)
                if kind == "min":
                    p.drawLine(cx + 15, cy, cx + 25, cy)
                elif kind == "max":
                    p.drawRect(QRect(cx + 15, cy - 5, 10, 10))
                else:
                    p.drawLine(cx + 15, cy - 5, cx + 25, cy + 5)
                    p.drawLine(cx + 25, cy - 5, cx + 15, cy + 5)
        p.setFont(self.font())
        # menu strip (MainMenu): captions of the top-level items
        self._menu_hits = []
        if mh:
            o0 = self.client_origin()
            strip = QRect(o0.x(), o0.y() - mh, w, mh)
            p.fillRect(strip, QColor("#f3f3f3") if self.session.kind != "tui" else QColor("#1e1e1e"))
            p.setPen(QColor("#d0d0d0"))
            p.drawLine(strip.bottomLeft(), strip.bottomRight())
            x = strip.x() + 4
            menu = self.menu_component() or {}
            fm = p.fontMetrics()
            for item in menu.get("children", []):
                cap = (item.get("props", {}).get("caption") or item["name"]).replace("&", "")
                iw = fm.horizontalAdvance(cap) + 20
                r = QRect(x, strip.y() + 2, iw, mh - 4)
                if item["name"] in self.session.selection:
                    p.setPen(QPen(accent, 1))
                    p.setBrush(Qt.NoBrush)
                    p.drawRoundedRect(QRectF(r), 4, 4)
                p.setPen(QColor("#202020"))
                p.drawText(r, int(Qt.AlignCenter), cap)
                self._menu_hits.append((item["name"], r))
                x += iw + 2
            plus = QRect(x + 4, strip.y() + 4, 64, mh - 8)
            p.setPen(QPen(QColor("#a0a0a0"), 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(plus), 4, 4)
            p.drawText(plus, int(Qt.AlignCenter), "+ Menu")
            self._menu_hits.append(("+", plus))
        o = self.client_origin()
        if self.image is not None:
            p.drawImage(o, self.image)
        else:
            p.fillRect(QRect(o.x(), o.y(), w, h), QColor("#f7f7f7" if self.session.kind != "tui" else "#1e1e1e"))
        if self.phone is not None:
            self._paint_phone_overlay(p, c, o, w, h)
        elif self.plain() and self.presentation == "Sheet":
            # the sheet's grip, as the running app draws it
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#c9c6bc"))
            p.drawRoundedRect(QRectF(o.x() + w / 2 - 18, o.y() + 6, 36, 4), 2, 2)
        if self.render_error:
            p.setPen(QColor("#e06c75"))
            p.drawText(QRect(o.x() + 8, o.y() + 8, w - 16, h - 16), int(Qt.TextWordWrap),
                       "Preview failed:\n" + self.render_error[:600])
        # form resize handles
        for key, r in self.form_handle_rects().items():
            p.setPen(QPen(accent, 1))
            p.setBrush(accent if form_sel else QColor("#ffffff"))
            p.drawRect(r)
        p.setPen(QColor(c["text_muted"]))
        if self.phone is not None or self.plain():
            p.end()
            return
        p.drawText(QRect(MARGIN, o.y() + h + 4, w, 18), int(Qt.AlignLeft | Qt.AlignVCenter),
                   f"{self.session.doc.get('name', '')}  {w} × {h}"
                   + (f"  ({w // self.session.palette.tui_cell[0]} × {h // self.session.palette.tui_cell[1]} cells)"
                      if self.session.kind == "tui" and self.session.palette else ""))
        p.end()

    def _paint_phone_overlay(self, p: "QPainter", c: dict, o: QPoint, w: int, h: int) -> None:
        """Dims what lies beyond the phone screen, outlines a form smaller than it, writes the note."""
        scr = self.screen_rect()
        form = QRect(o.x(), o.y(), w, h)
        dim = QColor(0, 0, 0, 120)
        outside = form.united(scr)
        for r in (QRect(outside.left(), outside.top(), outside.width(), scr.top() - outside.top()),
                  QRect(outside.left(), scr.bottom() + 1, outside.width(), outside.bottom() - scr.bottom()),
                  QRect(scr.right() + 1, scr.top(), outside.right() - scr.right(), scr.height())):
            if r.width() > 0 and r.height() > 0:
                p.fillRect(r.intersected(form), dim)
        if w < scr.width() or h < scr.height():
            p.setPen(QPen(QColor("#a0a0a0"), 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(form).adjusted(0.5, 0.5, -0.5, -0.5))
        sw, sh = self.phone[2]
        note = f"{self.phone[1]}   form {w} × {h}"
        if (w, h) != (sw, sh):
            note += "  · anchored controls stretch to the screen"
        if self.touch:
            note += "  · Touch density"
        p.setPen(QColor(c["text_muted"]))
        y = max(scr.bottom() + PHONE_BOTTOM, form.bottom()) + 4
        p.drawText(QRect(MARGIN, y, max(sw + 2 * PHONE_SIDE, 900), 18), int(Qt.AlignLeft | Qt.AlignVCenter), note)

    def form_handle_rects(self) -> dict[str, QRect]:
        w, h = self.form_size()
        o = self.client_origin()
        right, bottom = o.x() + w, o.y() + h
        return {"e": QRect(right - 3, o.y() + h // 2 - 4, 8, 8), "s": QRect(o.x() + w // 2 - 4, bottom - 3, 8, 8),
                "se": QRect(right - 3, bottom - 3, 8, 8)}

    # ------------------------------------------------------------------ form-level mouse
    def mousePressEvent(self, e):  # noqa: N802
        for key, r in self.form_handle_rects().items():
            if r.adjusted(-3, -3, 3, 3).contains(e.pos()):
                self.session.begin_live("Form size")
                self._form_drag = (key, e.pos(), self.form_size())
                return
        for name, r in self._menu_hits:
            if r.contains(e.pos()):
                if name == "+":
                    menu = self.menu_component()
                    item = self.session.palette.menu_item_type(menu["type"]) if self.session.palette \
                        else "MenuItem"
                    new = self.session.add_child(menu["name"], item, {"caption": "Menu"})
                    self.session.select([new])
                else:
                    self.session.select([name])
                    self.sig_menu_item_clicked.emit(name)
                self.update()
                return
        if e.pos().y() < self.client_origin().y():
            self.session.select([])
        self.update()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        for name, r in self._menu_hits:
            if r.contains(e.pos()) and name != "+":
                self.overlay.sig_double_clicked.emit(name)
                return
        if e.pos().y() < self.client_origin().y():
            self.overlay.sig_double_clicked.emit("")

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._form_drag is None:
            hit = next((k for k, r in self.form_handle_rects().items() if r.adjusted(-3, -3, 3, 3).contains(e.pos())),
                       None)
            self.setCursor(_HANDLE_CURSORS[hit] if hit else Qt.ArrowCursor)
            return
        key, start, (w0, h0) = self._form_drag
        dx, dy = e.pos().x() - start.x(), e.pos().y() - start.y()
        w = w0 + dx if "e" in key else w0
        h = h0 + dy if "s" in key else h0
        gx, gy = self.overlay.grid()
        if getattr(self, "_resizing", False):
            return  # refreshing the inspector can deliver another move while we are still in resize_form
        self._resizing = True
        try:
            self.session.resize_form(max(64, int(round(w / gx)) * gx), max(48, int(round(h / gy)) * gy), live=True)
        finally:
            self._resizing = False

    def mouseReleaseEvent(self, e):  # noqa: N802
        if self._form_drag is not None:
            self._form_drag = None
            self.session.end_live()

    # ------------------------------------------------------------------ placing
    def set_pending_type(self, type_name: str | None) -> None:
        self.pending_type = type_name
        self.overlay.setCursor(Qt.CrossCursor if type_name else Qt.ArrowCursor)
        self.sig_pending_changed.emit(type_name)
        self.overlay.update()

    def place(self, type_name: str, pos: QPoint, snap_to_grid: bool = True) -> str | None:
        s = self.session
        meta = s.palette.meta(type_name) if s.palette else None
        if meta is None:
            return None
        if s.kind not in meta.get("kinds", []):
            kind = "TUI form" if s.kind == "tui" else "window form"
            self.sig_status.emit(f"{type_name} cannot go on a {kind}.")
            return None
        parent = s.container_at(pos.x(), pos.y()) if meta.get("visual", True) else None
        return s.add_control(type_name, pos.x(), pos.y(), parent=parent, snap_to_grid=snap_to_grid)

    # ------------------------------------------------------------------ clipboard
    def copy(self) -> None:
        if self.session.selection:
            QApplication.clipboard().setText(self.session.copy_text())

    def cut(self) -> None:
        self.copy()
        self.session.delete()

    def paste(self) -> None:
        text = QApplication.clipboard().text()
        s = self.session
        parent = None
        if s.selection and s.palette and s.palette.is_container(s.type_of(s.selection[0]) or ""):
            parent = s.selection[0]
        s.paste_text(text, parent=parent)

    def context_menu(self, global_pos: QPoint, handlers: dict) -> QMenu:
        """Right-click on the canvas/tray. ``handlers``: action name -> callable."""
        m = QMenu(self)
        s = self.session
        sel = s.selection
        if sel:
            ev = s.default_event(sel[0])
            if ev:
                m.addAction(f"Go to {ev} handler", handlers.get("handler"))
            m.addSeparator()
            if not s.is_component(sel[0]):
                m.addAction("Bring to front", lambda: s.bring_to_front(sel[0], True))
                m.addAction("Send to back", lambda: s.bring_to_front(sel[0], False))
                m.addSeparator()
            self._add_tab_actions(m, handlers)
            t = s.type_of(sel[0]) or ""
            pal = s.palette
            if t in ("MainMenu", "PopupMenu", "MenuItem") or \
                    (pal is not None and (pal.menu_role(t) or pal.is_menu_item(t))):
                m.addAction("Menu editor…", handlers.get("menu_editor"))
            if t in ("RestQuery", "RestConnection") and handlers.get("import_openapi"):
                a = m.addAction("Import OpenAPI…", handlers.get("import_openapi"))
                a.setObjectName("bw_import_openapi_action")
                a.setToolTip("Map fields from the service's contract (its /openapi.json or openapi.json file)")
            owner = s.parent_of(sel[0])
            owner_t = (s.type_of(owner["name"]) or "") if owner else ""
            is_pages = lambda tt: tt == "TuiTabs" or \
                (s.palette is not None and bool(s.palette.page_type(tt)))   # noqa: E731
            if is_pages(t):
                m.addAction("Add page", handlers.get("add_page"))
                m.addAction("Pages editor…", handlers.get("pages_editor"))
            elif owner and is_pages(owner_t):
                # a page (a click on a tab selects it): its page control's actions, so pages are added without
                # first finding the page control itself (Esc also selects it)
                m.addAction("Add page", lambda: handlers["add_page"](owner["name"]) if handlers.get("add_page") else None)
                m.addAction("Pages editor…", lambda: handlers["pages_editor"](owner["name"])
                            if handlers.get("pages_editor") else None)
                m.addAction(f"Select {owner['name']}", lambda: s.select([owner["name"]]))
            ov = s.overlay_of(sel[0])
            if ov:
                a = m.addAction(f"Show {ov} in designer" if ov != sel[0] else "Show in designer")
                a.setCheckable(True)
                a.setChecked(s.is_shown_in_designer(ov))
                a.setEnabled(not s.opens_at_start(ov))
                a.setToolTip("Draws the sheet open while you design it; its `open` (shown at app start) "
                             "and the form file stay as they are")
                a.triggered.connect(lambda on, ov=ov: s.set_shown_in_designer(ov, on))
                m.addSeparator()
            m.addAction("Copy", self.copy)
            m.addAction("Cut", self.cut)
            m.addAction("Delete", lambda: self.sig_delete_requested.emit(list(sel)))
        else:
            m.addAction("Paste", self.paste)
            m.addAction("Form events…", handlers.get("form_events"))
            self._add_tab_actions(m, handlers)
        m.popup(global_pos)
        return m

    def _add_tab_actions(self, m: QMenu, handlers: dict) -> None:
        if self.session.kind == "firmware":
            return
        a = m.addAction("Edit Tab Order")
        a.setObjectName("bw_tab_mode_action")
        a.setCheckable(True)
        a.setChecked(self.overlay.tab_mode)
        a.triggered.connect(lambda on: self.overlay.set_tab_mode(on))
        if handlers.get("tab_order"):
            m.addAction("Tab Order…", handlers.get("tab_order"))
        m.addSeparator()

    def closeEvent(self, e):  # noqa: N802
        if self.renderer is not None:
            self.renderer.close()
        super().closeEvent(e)
