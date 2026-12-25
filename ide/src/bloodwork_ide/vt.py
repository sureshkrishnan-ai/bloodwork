"""A small VT / xterm screen model for the IDE's terminal pane (pure Python, no Qt).

It understands what full-screen terminal apps and shells write: cursor movement, erase, insert /
delete, scroll regions, SGR colours (16, 256 and true colour) and attributes, the alternate screen,
auto-wrap, tabs, and the private modes for mouse reporting (1000 / 1002 / 1003 with SGR 1006
coordinates), bracketed paste (2004) and focus events (1004). Queries (cursor position, device
attributes, mode reports) are answered through ``reply``. Everything else (OSC titles, DCS, APC)
is parsed and ignored.

``feed(text)`` updates the screen; ``lines()`` returns the visible grid as runs ``[text, fg, bg,
flags]`` (the format of :mod:`bloodwork_ide.tui_cells`); :func:`key_bytes` and :func:`mouse_bytes`
encode input for the program.
"""

from __future__ import annotations

import unicodedata

BOLD, ITALIC, UNDERLINE, REVERSE, DIM, STRIKE = 1, 2, 4, 8, 16, 32
ANSI = ["#000000", "#cd3131", "#0dbc79", "#e5e510", "#2472c8", "#bc3fbc", "#11a8cd", "#e5e5e5",
        "#666666", "#f14c4c", "#23d18b", "#f5f543", "#3b8eea", "#d670d6", "#29b8db", "#ffffff"]


def _xterm256(n: int) -> str:
    if n < 16:
        return ANSI[n]
    if n < 232:
        n -= 16
        steps = (0, 95, 135, 175, 215, 255)
        return f"#{steps[n // 36]:02x}{steps[(n // 6) % 6]:02x}{steps[n % 6]:02x}"
    v = 8 + (n - 232) * 10
    return f"#{v:02x}{v:02x}{v:02x}"


def char_width(ch: str) -> int:
    if not ch or unicodedata.combining(ch):
        return 0
    o = ord(ch)
    if o < 32 or 0x7F <= o < 0xA0:
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


class _Buffer:
    def __init__(self, cols: int, rows: int):
        self.cols, self.rows = cols, rows
        self.cells = [self.blank_row() for _ in range(rows)]

    def blank_row(self, fg=None, bg=None) -> list:
        return [[" ", fg, bg, 0] for _ in range(self.cols)]


class Screen:
    """The terminal state (see the module docs)."""

    def __init__(self, cols: int = 100, rows: int = 30, reply=None, scrollback: int = 2000):
        self.cols, self.rows = max(2, cols), max(2, rows)
        self.reply = reply or (lambda data: None)
        self.max_scrollback = scrollback
        self.main = _Buffer(self.cols, self.rows)
        self.alt = _Buffer(self.cols, self.rows)
        self.buf = self.main
        self.scrollback: list = []
        self.title = ""
        self.reset_state()
        self._state = "ground"
        self._params = ""
        self._inter = ""
        self._osc = ""
        self.dirty = True

    def reset_state(self) -> None:
        self.x = self.y = 0
        self.fg = self.bg = None
        self.flags = 0
        self.wrap_pending = False
        self.top, self.bottom = 0, self.rows - 1
        self.cursor_visible = True
        self.mouse = 0            # 1000 / 1002 / 1003
        self.mouse_sgr = False
        self.bracketed_paste = False
        self.focus_events = False
        self.sync = False         # 2026: the program is drawing a frame; show the last whole one
        self.app_cursor = False
        self.autowrap = True
        self.saved = (0, 0, None, None, 0)

    # -- size --------------------------------------------------------------------------------
    def resize(self, cols: int, rows: int) -> None:
        cols, rows = max(2, cols), max(2, rows)
        for b in (self.main, self.alt):
            for r in b.cells:
                if len(r) < cols:
                    r.extend([" ", None, None, 0] for _ in range(cols - len(r)))
                else:
                    del r[cols:]
            if rows < len(b.cells):
                extra = len(b.cells) - rows
                if b is self.main:
                    # keep the cursor's line visible: push lines above into the scrollback
                    shift = min(extra, max(0, self.y - rows + 1)) if self.buf is self.main else extra
                    self.scrollback += b.cells[:shift]
                    del b.cells[:shift]
                    del b.cells[rows:]
                else:
                    del b.cells[rows:]
            while len(b.cells) < rows:
                b.cells.append([[" ", None, None, 0] for _ in range(cols)])
            b.cols, b.rows = cols, rows
        self.cols, self.rows = cols, rows
        self.top, self.bottom = 0, rows - 1
        self.x = min(self.x, cols - 1)
        self.y = min(self.y, rows - 1)
        self.dirty = True

    # -- output ----------------------------------------------------------------------------------
    def feed(self, text: str) -> None:
        for ch in text:
            st = self._state
            if st == "ground":
                o = ord(ch)
                if o >= 32 and o != 0x7F:
                    self._put(ch)
                elif ch == "\x1b":
                    self._state = "esc"
                    self._inter = ""
                else:
                    self._control(ch)
            elif st == "esc":
                self._esc(ch)
            elif st == "csi":
                o = ord(ch)
                if 0x30 <= o <= 0x3F:
                    self._params += ch
                elif 0x20 <= o <= 0x2F:
                    self._inter += ch
                elif 0x40 <= o <= 0x7E:
                    self._state = "ground"
                    try:
                        self._csi(ch)
                    except (ValueError, IndexError):
                        pass
                elif ch == "\x1b":
                    self._state = "esc"
                else:
                    self._control(ch)
            elif st == "osc":
                if ch == "\x07":
                    self._end_osc()
                elif ch == "\x1b":
                    self._state = "osc_esc"
                else:
                    self._osc += ch
            elif st == "osc_esc":
                self._end_osc() if ch == "\\" else None
                self._state = "ground" if ch == "\\" else "osc"
            elif st == "string":          # DCS / APC / PM / SOS: until ST
                if ch == "\x1b":
                    self._state = "string_esc"
                elif ch == "\x07":
                    self._state = "ground"
            elif st == "string_esc":
                self._state = "ground" if ch == "\\" else "string"
            elif st == "charset":
                self._state = "ground"
        self.dirty = True

    def _end_osc(self) -> None:
        code, _, arg = self._osc.partition(";")
        if code in ("0", "2"):
            self.title = arg
        self._osc = ""
        self._state = "ground"

    def _esc(self, ch: str) -> None:
        self._state = "ground"
        if ch == "[":
            self._state = "csi"
            self._params = ""
            self._inter = ""
        elif ch == "]":
            self._state = "osc"
            self._osc = ""
        elif ch in "P_^X":
            self._state = "string"
        elif ch in "()*+":
            self._state = "charset"
        elif ch == "7":
            self.saved = (self.x, self.y, self.fg, self.bg, self.flags)
        elif ch == "8":
            self.x, self.y, self.fg, self.bg, self.flags = self.saved
        elif ch == "D":
            self._index()
        elif ch == "E":
            self.x = 0
            self._index()
        elif ch == "M":
            self._reverse_index()
        elif ch == "c":
            self.buf = self.main
            self.main = _Buffer(self.cols, self.rows)
            self.alt = _Buffer(self.cols, self.rows)
            self.buf = self.main
            self.reset_state()
        elif ch in "=>":
            pass

    def _control(self, ch: str) -> None:
        if ch == "\r":
            self.x = 0
            self.wrap_pending = False
        elif ch in "\n\x0b\x0c":
            self._index()
        elif ch == "\x08":
            if self.x > 0:
                self.x -= 1
            self.wrap_pending = False
        elif ch == "\t":
            self.x = min(self.cols - 1, (self.x // 8 + 1) * 8)
        elif ch == "\x07":
            pass

    def _index(self) -> None:
        self.wrap_pending = False
        if self.y == self.bottom:
            self._scroll_up(1)
        elif self.y < self.rows - 1:
            self.y += 1

    def _reverse_index(self) -> None:
        if self.y == self.top:
            self._scroll_down(1)
        elif self.y > 0:
            self.y -= 1

    def _scroll_up(self, n: int) -> None:
        cells = self.buf.cells
        for _ in range(n):
            gone = cells.pop(self.top)
            if self.buf is self.main and self.top == 0:
                self.scrollback.append(gone)
                if len(self.scrollback) > self.max_scrollback:
                    del self.scrollback[0]
            cells.insert(self.bottom, self.buf.blank_row(None, self.bg))

    def _scroll_down(self, n: int) -> None:
        cells = self.buf.cells
        for _ in range(n):
            del cells[self.bottom]
            cells.insert(self.top, self.buf.blank_row(None, self.bg))

    def _put(self, ch: str) -> None:
        w = char_width(ch)
        if w == 0:
            return
        if self.wrap_pending and self.autowrap:
            self.x = 0
            self._index()
        self.wrap_pending = False
        if w == 2 and self.x == self.cols - 1:
            self.x = 0
            self._index()
        row = self.buf.cells[self.y]
        row[self.x] = [ch, self.fg, self.bg, self.flags]
        if w == 2 and self.x + 1 < self.cols:
            row[self.x + 1] = ["", self.fg, self.bg, self.flags]
        self.x += w
        if self.x >= self.cols:
            self.x = self.cols - 1
            self.wrap_pending = True

    # -- CSI ---------------------------------------------------------------------------------------
    def _nums(self, default: int = 0) -> list:
        p = self._params.lstrip("?>=<")
        if not p:
            return [default]
        return [int(x) if x.isdigit() else default for x in p.replace(":", ";").split(";")]

    def _csi(self, final: str) -> None:
        priv = self._params[:1] if self._params[:1] in "?>=<" else ""
        if self._inter == "$" and final == "p":           # DECRQM: 2026 known (1 set, 2 reset), others not
            mode = self._nums()[0]
            state = (1 if self.sync else 2) if priv == "?" and mode == 2026 else 0
            self.reply(f"\x1b[{priv}{mode};{state}$y")
            return
        if self._inter:
            return
        n = self._nums(1)
        a = n[0] if n[0] else 1
        cells = self.buf.cells
        if final in "Hf":
            y = n[0] if n[0] else 1
            x = n[1] if len(n) > 1 and n[1] else 1
            self.y, self.x = min(self.rows, y) - 1, min(self.cols, x) - 1
            self.wrap_pending = False
        elif final == "A":
            self.y = max(self.top if self.y >= self.top else 0, self.y - a)
            self.wrap_pending = False
        elif final == "B":
            self.y = min(self.bottom if self.y <= self.bottom else self.rows - 1, self.y + a)
            self.wrap_pending = False
        elif final == "C":
            self.x = min(self.cols - 1, self.x + a)
            self.wrap_pending = False
        elif final == "D":
            self.x = max(0, self.x - a)
            self.wrap_pending = False
        elif final == "E":
            self.x, self.y = 0, min(self.rows - 1, self.y + a)
        elif final == "F":
            self.x, self.y = 0, max(0, self.y - a)
        elif final == "G" or final == "`":
            self.x = min(self.cols, a) - 1
            self.wrap_pending = False
        elif final == "d":
            self.y = min(self.rows, a) - 1
            self.wrap_pending = False
        elif final == "J":
            mode = self._nums(0)[0]
            blank = lambda: [" ", None, self.bg, 0]  # noqa: E731
            if mode == 0:
                self._erase_line(0)
                for r in range(self.y + 1, self.rows):
                    cells[r] = [blank() for _ in range(self.cols)]
            elif mode == 1:
                self._erase_line(1)
                for r in range(0, self.y):
                    cells[r] = [blank() for _ in range(self.cols)]
            elif mode in (2, 3):
                for r in range(self.rows):
                    cells[r] = [blank() for _ in range(self.cols)]
                if mode == 3:
                    self.scrollback.clear()
        elif final == "K":
            self._erase_line(self._nums(0)[0])
        elif final == "X":
            row = cells[self.y]
            for i in range(self.x, min(self.cols, self.x + a)):
                row[i] = [" ", None, self.bg, 0]
        elif final == "P":
            row = cells[self.y]
            del row[self.x:self.x + a]
            row.extend([" ", None, self.bg, 0] for _ in range(self.cols - len(row)))
        elif final == "@":
            row = cells[self.y]
            for _ in range(a):
                row.insert(self.x, [" ", None, self.bg, 0])
            del row[self.cols:]
        elif final == "L":
            if self.top <= self.y <= self.bottom:
                for _ in range(a):
                    del cells[self.bottom]
                    cells.insert(self.y, self.buf.blank_row(None, self.bg))
        elif final == "M":
            if self.top <= self.y <= self.bottom:
                for _ in range(a):
                    del cells[self.y]
                    cells.insert(self.bottom, self.buf.blank_row(None, self.bg))
        elif final == "S":
            self._scroll_up(a)
        elif final == "T" and not priv:
            self._scroll_down(a)
        elif final == "m" and not priv:
            self._sgr(self._nums(0))
        elif final == "r" and not priv:
            t = n[0] if n[0] else 1
            b = n[1] if len(n) > 1 and n[1] else self.rows
            if t < b:
                self.top, self.bottom = t - 1, min(self.rows, b) - 1
                self.x = self.y = 0
        elif final in "hl":
            on = final == "h"
            for mode in self._nums(0):
                self._mode(priv, mode, on)
        elif final == "n":
            if self._nums(0)[0] == 6:
                self.reply(f"\x1b[{self.y + 1};{self.x + 1}R")
            elif self._nums(0)[0] == 5:
                self.reply("\x1b[0n")
        elif final == "c":
            if priv == ">":
                self.reply("\x1b[>0;10;1c")
            elif not priv:
                self.reply("\x1b[?62;22c")
        elif final == "s" and not priv:
            self.saved = (self.x, self.y, self.fg, self.bg, self.flags)
        elif final == "u" and not priv:
            self.x, self.y, self.fg, self.bg, self.flags = self.saved
        elif final == "t":
            pass

    def _erase_line(self, mode: int) -> None:
        row = self.buf.cells[self.y]
        rng = range(self.x, self.cols) if mode == 0 else range(0, self.x + 1) if mode == 1 else range(self.cols)
        for i in rng:
            if i < self.cols:
                row[i] = [" ", None, self.bg, 0]
        self.wrap_pending = False

    def _mode(self, priv: str, mode: int, on: bool) -> None:
        if priv != "?":
            return
        if mode in (1049, 1047, 47):
            if on and self.buf is not self.alt:
                if mode == 1049:
                    self.saved = (self.x, self.y, self.fg, self.bg, self.flags)
                self.alt = _Buffer(self.cols, self.rows)
                self.buf = self.alt
            elif not on and self.buf is self.alt:
                self.buf = self.main
                if mode == 1049:
                    self.x, self.y, self.fg, self.bg, self.flags = self.saved
        elif mode == 25:
            self.cursor_visible = on
        elif mode in (1000, 1002, 1003):
            self.mouse = mode if on else 0
        elif mode == 1006:
            self.mouse_sgr = on
        elif mode == 2004:
            self.bracketed_paste = on
        elif mode == 1004:
            self.focus_events = on
        elif mode == 2026:
            self.sync = on
        elif mode == 1:
            self.app_cursor = on
        elif mode == 7:
            self.autowrap = on

    def _sgr(self, ps: list) -> None:
        i = 0
        while i < len(ps):
            p = ps[i]
            if p == 0:
                self.fg = self.bg = None
                self.flags = 0
            elif p == 1:
                self.flags |= BOLD
            elif p == 2:
                self.flags |= DIM
            elif p == 3:
                self.flags |= ITALIC
            elif p in (4, 21):
                self.flags |= UNDERLINE
            elif p == 7:
                self.flags |= REVERSE
            elif p == 9:
                self.flags |= STRIKE
            elif p == 22:
                self.flags &= ~(BOLD | DIM)
            elif p == 23:
                self.flags &= ~ITALIC
            elif p == 24:
                self.flags &= ~UNDERLINE
            elif p == 27:
                self.flags &= ~REVERSE
            elif p == 29:
                self.flags &= ~STRIKE
            elif 30 <= p <= 37:
                self.fg = ANSI[p - 30]
            elif p == 39:
                self.fg = None
            elif 40 <= p <= 47:
                self.bg = ANSI[p - 40]
            elif p == 49:
                self.bg = None
            elif 90 <= p <= 97:
                self.fg = ANSI[p - 90 + 8]
            elif 100 <= p <= 107:
                self.bg = ANSI[p - 100 + 8]
            elif p in (38, 48) and i + 1 < len(ps):
                if ps[i + 1] == 5 and i + 2 < len(ps):
                    c = _xterm256(ps[i + 2] % 256)
                    i += 2
                elif ps[i + 1] == 2 and i + 4 < len(ps):
                    c = f"#{ps[i + 2] % 256:02x}{ps[i + 3] % 256:02x}{ps[i + 4] % 256:02x}"
                    i += 4
                else:
                    c = None
                    i += 1
                if p == 38:
                    self.fg = c
                else:
                    self.bg = c
            i += 1

    # -- reading ----------------------------------------------------------------------------------
    def text(self) -> str:
        return "\n".join("".join(c[0] for c in row).rstrip() for row in self.buf.cells)

    def lines(self, scroll: int = 0) -> list:
        """The visible grid as runs (``scroll`` lines back into the main screen's scrollback)."""
        rows = self.buf.cells
        if scroll and self.buf is self.main and self.scrollback:
            back = self.scrollback[-scroll:] if scroll <= len(self.scrollback) else self.scrollback
            rows = (back + rows)[: self.rows]
        out = []
        for row in rows:
            runs: list = []
            for ch, fg, bg, fl in row[: self.cols]:
                if ch == "":
                    continue
                if runs and runs[-1][1] == fg and runs[-1][2] == bg and runs[-1][3] == fl:
                    runs[-1][0] += ch
                else:
                    runs.append([ch, fg, bg, fl])
            out.append(runs)
        return out


# ----------------------------------------------------------------------------- input encoding
_KEYS = {"up": "A", "down": "B", "right": "C", "left": "D", "home": "H", "end": "F"}
_TILDE = {"insert": 2, "delete": 3, "pageup": 5, "pagedown": 6, "f5": 15, "f6": 17, "f7": 18, "f8": 19,
          "f9": 20, "f10": 21, "f11": 23, "f12": 24}
_SS3 = {"f1": "P", "f2": "Q", "f3": "R", "f4": "S"}


def key_bytes(key: str, text: str = "", shift: bool = False, ctrl: bool = False, alt: bool = False,
              app_cursor: bool = False) -> bytes:
    """Bytes a terminal sends for a key (``key``: a name like "up", "f5", "enter", or "" with ``text``)."""
    mod = 1 + (1 if shift else 0) + (2 if alt else 0) + (4 if ctrl else 0)
    if key in _KEYS:
        c = _KEYS[key]
        if mod > 1:
            return f"\x1b[1;{mod}{c}".encode()
        return (f"\x1bO{c}" if app_cursor and key in ("up", "down", "right", "left") else f"\x1b[{c}").encode()
    if key in _TILDE:
        n = _TILDE[key]
        return (f"\x1b[{n};{mod}~" if mod > 1 else f"\x1b[{n}~").encode()
    if key in _SS3:
        c = _SS3[key]
        return (f"\x1b[1;{mod}{c}" if mod > 1 else f"\x1bO{c}").encode()
    if key == "enter":
        return b"\x1b\r" if alt else b"\r"
    if key == "backspace":
        return b"\x08" if ctrl else (b"\x1b\x7f" if alt else b"\x7f")
    if key == "tab":
        return b"\x1b[Z" if shift else b"\t"
    if key == "escape":
        return b"\x1b"
    if key == "space" and ctrl:
        return b"\x00"
    if text:
        if ctrl and len(text) == 1:
            o = ord(text.upper())
            if 64 <= o <= 95:
                return (b"\x1b" if alt else b"") + bytes([o - 64])
        data = text.encode("utf-8")
        return b"\x1b" + data if alt else data
    return b""


def mouse_bytes(screen: Screen, kind: str, button: int, x: int, y: int, shift=False, alt=False, ctrl=False) -> bytes:
    """A mouse report (``kind``: press, release, move, wheel_up, wheel_down; ``button`` 0 left, 1 middle,
    2 right) for the program's mouse mode, or b"" when it did not ask for one."""
    if not screen.mouse:
        return b""
    if kind == "move" and screen.mouse == 1000:
        return b""
    if kind == "move" and screen.mouse == 1002 and button < 0:
        return b""
    mods = (4 if shift else 0) + (8 if alt else 0) + (16 if ctrl else 0)
    if kind == "wheel_up":
        b = 64
    elif kind == "wheel_down":
        b = 65
    elif kind == "move":
        b = 32 + (button if button >= 0 else 3)
    else:
        b = button
    b += mods
    x, y = max(0, x) + 1, max(0, y) + 1
    if screen.mouse_sgr:
        end = "m" if kind == "release" else "M"
        return f"\x1b[<{b};{x};{y}{end}".encode()
    if kind == "release":
        b = 3 + mods
    return b"\x1b[M" + bytes([min(255, 32 + b), min(255, 32 + x), min(255, 32 + y)])


__all__ = ["Screen", "key_bytes", "mouse_bytes", "char_width", "ANSI"]
