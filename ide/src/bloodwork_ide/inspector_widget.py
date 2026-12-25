"""Object Inspector for Bloodwork forms: driven only by the palette metadata from ``bloodcli.palette``
(every property's type, default, choices, editor and "…" shape; every event's handler signature).

Properties tab: Name, Type, Bounds (x, y, w, h), Anchors, then the control's properties by category;
bold = changed from the default; right-click resets. Events tab: one row per event with its handler;
double-click (or the → button) binds the default handler name, saves, regenerates and jumps to it;
handlers missing from the unit (.blood) show red.
"""

from __future__ import annotations

import re

from qtpy.QtCore import Qt, QTimer, Signal
from qtpy.QtGui import QBrush, QColor, QFont
from qtpy.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox, QHBoxLayout, QHeaderView,
                            QLabel, QLineEdit, QMenu, QPushButton, QSpinBox, QTabWidget, QToolButton, QTreeWidget,
                            QTreeWidgetItem, QVBoxLayout, QWidget)

from .design_model import DesignSession, plain_type
from .prop_editors import (DIALOG_SHAPES, DateTimeDialog, ShapeEditorDialog, ShortcutDialog, _Combo, component_fields,
                           pick_path, split_items, summary)


class _Spin(QSpinBox):
    def __init__(self, lo=-100000, hi=100000):
        super().__init__()
        self.setRange(lo, hi)
        self.setKeyboardTracking(False)


class _HandlerEdit(QLineEdit):
    """The Events tab's handler box: typing renames, double-click goes to the handler (as on the
    event's name), instead of only selecting the word."""
    sig_double = Signal()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        if e.button() == Qt.LeftButton:
            self.sig_double.emit()
            e.accept()
            return
        super().mouseDoubleClickEvent(e)


class InspectorWidget(QWidget):
    sig_goto_handler = Signal(str, str)       # control ("" = form), event
    sig_menu_editor = Signal(str)
    #: A page control's "Pages editor…" (Tabs, TuiTabs): its name.
    sig_pages_editor = Signal(str)
    sig_status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bw_inspector")
        self.session: DesignSession | None = None
        self._target: str | None = None
        self._editors: dict[str, QWidget] = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.picker = QComboBox()
        self.picker.setObjectName("bw_inspector_picker")
        self.picker.activated.connect(self._picked)
        lay.addWidget(self.picker)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("bw_inspector_tabs")   # Properties / Events as a segmented switch
        self.tabs.tabBar().setObjectName("bw_seg")
        self.tabs.tabBar().setDrawBase(False)
        self.props = QTreeWidget()
        self.props.setObjectName("bw_props")
        self.props.setHeaderHidden(True)   # mockup: name | value rows under category headers, no header
        self.props.setColumnCount(2)
        self.props.setHeaderLabels(["Property", "Value"])
        self.props.setRootIsDecorated(True)
        self.props.setIndentation(10)
        self.props.header().setSectionResizeMode(0, QHeaderView.Interactive)
        self.props.header().resizeSection(0, 140)
        self.props.itemDoubleClicked.connect(self._prop_double)
        self.props.setContextMenuPolicy(Qt.CustomContextMenu)
        self.props.customContextMenuRequested.connect(self._props_menu)
        self.events = QTreeWidget()
        self.events.setObjectName("bw_events")
        self.events.setColumnCount(2)
        self.events.setHeaderLabels(["Event", "Handler"])
        self.events.setRootIsDecorated(False)
        self.events.header().resizeSection(0, 140)
        self.events.itemDoubleClicked.connect(self._event_double)
        self.tabs.addTab(self.props, "Properties")
        self.tabs.addTab(self.events, "Events")
        # The mock-up's switch: Properties / Events / Style. Style shows the same property rows, only the look
        # categories (Appearance, Font, Colors...): a tab bar of its own drives the pages.
        from qtpy.QtWidgets import QTabBar
        self.tabs.tabBar().hide()
        self.switch = QTabBar()
        self.switch.setObjectName("bw_seg")
        self.switch.setDrawBase(False)
        self.switch.setExpanding(True)
        self.switch.setUsesScrollButtons(False)
        for t in ("Properties", "Events", "Style"):
            self.switch.addTab(t)
        self.switch.currentChanged.connect(self._switched)
        self.tabs.currentChanged.connect(self._page_changed)
        lay.addWidget(self.switch)
        lay.addWidget(self.tabs, 1)

    STYLE_CATEGORIES = ("appearance", "font", "fonts", "color", "colors", "colours", "style", "look", "theme",
                        "border", "borders")

    def _switched(self, i: int) -> None:
        self.tabs.setCurrentIndex(1 if i == 1 else 0)
        self._filter_style(i == 2)

    def _page_changed(self, i: int) -> None:
        """Someone switched the pages directly (tests, code): the switch follows."""
        want = 1 if i == 1 else (2 if self.switch.currentIndex() == 2 else 0)
        if self.switch.currentIndex() != want:
            self.switch.blockSignals(True)
            self.switch.setCurrentIndex(want)
            self.switch.blockSignals(False)
            self._filter_style(want == 2)

    def _filter_style(self, on: bool) -> None:
        """Style: only the look categories' rows."""
        for k in range(self.props.topLevelItemCount()):
            it = self.props.topLevelItem(k)
            it.setHidden(on and it.text(0).strip().lower() not in self.STYLE_CATEGORIES)

    # ------------------------------------------------------------------ session
    def set_session(self, session: DesignSession | None) -> None:
        self.session = session
        if session is not None and not getattr(session, "_inspector_hooked", False):
            session.subscribe(self._on_session)
            session._inspector_hooked = True
        self.rebuild()

    def _on_session(self, what: str) -> None:
        if self.session is None:
            return
        target = self._current_target()
        if what == "selection" or target != self._target:
            self.rebuild()
        elif what == "doc":
            # Live drags change the document on every mouse move: refresh once the event loop is free,
            # never inside the canvas's mouse handler (repolishing editors there re-delivered the move).
            if not getattr(self, "_refresh_pending", False):
                self._refresh_pending = True
                QTimer.singleShot(0, self._deferred_refresh)
        elif what == "checks":
            self._refresh_problems()

    def _deferred_refresh(self) -> None:
        self._refresh_pending = False
        if self.session is not None and self._current_target() == self._target:
            self.refresh_values()

    def _current_target(self) -> str:
        s = self.session
        return s.selection[0] if (s and s.selection) else ""

    def _picked(self, index: int) -> None:
        name = self.picker.itemData(index)
        if self.session is not None:
            self.session.select([name] if name else [])

    # ------------------------------------------------------------------ build
    def rebuild(self) -> None:
        self.props.clear()
        self.events.clear()
        self._editors = {}
        self.picker.blockSignals(True)
        self.picker.clear()
        s = self.session
        if s is None:
            self.picker.addItem("(no form)", "")
            self.picker.blockSignals(False)
            return
        self.picker.addItem(f"{s.doc.get('name', '')}: form", "")
        for n, _ in s.walk():
            self.picker.addItem(f"{n['name']}: {plain_type(n['type'])}", n["name"])
        for c, _ in s.walk_components():
            self.picker.addItem(f"{c['name']}: {plain_type(c['type'])}", c["name"])
        target = self._current_target()
        self._target = target
        i = self.picker.findData(target)
        self.picker.setCurrentIndex(max(0, i))
        self.picker.blockSignals(False)
        if target == "":
            self._build_form()
        else:
            self._build_control(target)
        self._build_events(target)
        self.props.expandAll()
        self._filter_style(self.switch.currentIndex() == 2)

    def _row(self, parent, label: str, editor: QWidget | None = None, key: str | None = None,
             tooltip: str = "") -> QTreeWidgetItem:
        it = QTreeWidgetItem([label, ""])
        if tooltip:
            it.setToolTip(0, tooltip)
        (parent.addChild(it) if parent is not None else self.props.addTopLevelItem(it))
        if editor is not None:
            self.props.setItemWidget(it, 1, editor)
            if tooltip:
                editor.setToolTip(tooltip)
        if key:
            it.setData(0, Qt.UserRole, key)
            self._editors[key] = editor
        return it

    def _category(self, name: str) -> QTreeWidgetItem:
        it = QTreeWidgetItem([name, ""])
        f = it.font(0)   # mockup .props .cat: small, upper case, spaced, muted
        f.setPixelSize(11)
        f.setCapitalization(QFont.AllUppercase)
        f.setLetterSpacing(QFont.PercentageSpacing, 107)
        it.setFont(0, f)
        try:
            from .spyder_patches import current_theme
            from .theme import ZED
            it.setForeground(0, QBrush(QColor(ZED[current_theme()]["text_muted"])))
        except Exception:  # noqa: BLE001 - outside the IDE (tests)
            pass
        it.setFirstColumnSpanned(True)
        self.props.addTopLevelItem(it)
        return it

    def _build_form(self) -> None:
        s = self.session
        name = QLineEdit(s.doc.get("name", ""))
        name.setReadOnly(True)
        name.setToolTip("The form's struct name (fixed: rename the form with Project > Forms)")
        self._row(None, "Name", name, "$name")
        pres = s.presentation if s.kind != "tui" else "Window"
        cap = QLineEdit(s.doc.get("caption", ""))
        cap.editingFinished.connect(lambda: s.set_caption(cap.text()) if cap.text() != s.doc.get("caption") else None)
        cap_label, cap_tip = {
            "Dialog": ("Title", "The dialog's title, drawn in its title bar"),
            "Page": ("Caption", "The page's caption (not drawn: design a header on the page if it needs one)"),
            "Sheet": ("Caption", "The sheet's caption (not drawn: a sheet shows only its controls)"),
        }.get(pres, ("Caption", "The window's title"))
        self._row(None, cap_label, cap, "$caption", tooltip=cap_tip)
        w, h = s.doc.get("size", [400, 300])
        sw, sh = _Spin(64, 10000), _Spin(48, 10000)
        sw.setValue(int(w))
        sh.setValue(int(h))
        sw.valueChanged.connect(lambda v: s.resize_form(v, s.doc["size"][1]))
        sh.valueChanged.connect(lambda v: s.resize_form(s.doc["size"][0], v))
        w_label, h_label, size_tip = {
            "Sheet": ("Width", "Sheet height", "A sheet is as wide as the window; its height is the form's"),
            "Dialog": ("Dialog width", "Dialog height", "The dialog's size (its title bar comes on top)"),
            "Page": ("Width", "Height", "A page fills its PageHost (or the window); anchors stretch it"),
        }.get(pres, ("Width", "Height", ""))
        self._row(None, w_label, sw, "$w", tooltip=size_tip)
        self._row(None, h_label, sh, "$h", tooltip=size_tip)
        hw = s.kind == "firmware"
        kind = QLineEdit("TUI form (.tui)" if s.kind == "tui" else
                         f"Hardware design (.hw) · {s.board.get('name', '')}" if hw else
                         "Bloodcell form (.form)")
        kind.setReadOnly(True)
        self._row(None, "Kind", kind)
        if hw:
            self._problems_row("")
        if s.kind not in ("tui", "firmware"):
            box = QComboBox()
            box.setObjectName("bw_form_presentation")
            tips = {"Window": "Its own window (desktop); on a phone the screen",
                    "Page": "Inside the current window, in its PageHost: replaces the page, Back returns",
                    "Sheet": "A bottom sheet over the current page; Back / Escape / a tap outside closes it",
                    "Dialog": "A modal dialog in the middle of the window; Back / Escape closes it"}
            for p in s.PRESENTATIONS:
                box.addItem(p, p)
                box.setItemData(box.count() - 1, tips[p], Qt.ToolTipRole)
            box.setCurrentIndex(s.PRESENTATIONS.index(pres))
            box.activated.connect(lambda i: (s.set_presentation(box.itemData(i)), self.rebuild()))
            self._row(None, "Presentation", box, "$presentation",
                      tooltip="How show(cx) presents the form: " + "; ".join(f"{k}: {v}" for k, v in tips.items()))
            rtl = QCheckBox()
            rtl.setObjectName("bw_form_rtl")
            rtl.setChecked(s.rtl)
            rtl.toggled.connect(lambda on: s.set_rtl(on))
            self._row(None, "Right to left", rtl, "$rtl",
                      tooltip="Arabic, Hebrew…: the running form mirrors its layout and anchors and aligns its text right "
                              "(the designer shows it as designed). An RTL language or [project] rtl does the same.")
            if pres == "Window" and s.kind == "forms" and hasattr(s, "window_prop"):
                self._build_window()

    def _build_window(self) -> None:
        """A Window form's window: border, buttons, state, position, limits, icon (Delphi's form properties)."""
        s = self.session
        cat = self._category("Window")
        tips = {
            "border_style": "Sizeable: a normal window; Single: fixed size, no maximize; Dialog: fixed, close only; "
                            "ToolWindow: a small palette, close only; None: no frame or title bar (splash, kiosk)",
            "window_state": "How the window first shows",
            "position": "ScreenCenter: the middle of the screen; Designed: at Left, Top; Default: where the desktop puts it",
        }
        for key, label, items in (("border_style", "Border style", s.BORDER_STYLES),
                                  ("window_state", "Window state", s.WINDOW_STATES),
                                  ("position", "Position", s.POSITIONS)):
            box = QComboBox()
            box.setObjectName(f"bw_form_{key}")
            box.addItems(list(items))
            box.setCurrentIndex(max(0, list(items).index(s.window_prop(key))))
            box.activated.connect(lambda i, key=key, items=items: (s.set_window_prop(key, items[i]), self.rebuild()))
            self._row(cat, label, box, f"$window.{key}", tooltip=tips[key])
        if s.window_prop("position") == "Designed":
            for key, label in (("left", "Left"), ("top", "Top")):
                sp = _Spin(-10000, 10000)
                sp.setValue(int(s.window_prop(key)))
                sp.valueChanged.connect(lambda v, key=key: s.set_window_prop(key, int(v)))
                self._row(cat, label, sp, f"$window.{key}", tooltip="Screen pixels")
        style = s.window_prop("border_style")
        icons = self._category("Border icons")
        for key, label, usable in (("minimize", "Minimize", style in ("Sizeable", "Single")),
                                   ("maximize", "Maximize", style == "Sizeable"),
                                   ("close", "Close", style != "None")):
            cb = QCheckBox()
            cb.setObjectName(f"bw_form_{key}")
            cb.setChecked(bool(s.window_prop(key)))
            cb.setEnabled(usable)
            cb.toggled.connect(lambda on, key=key: s.set_window_prop(key, bool(on)))
            self._row(icons, label, cb, f"$window.{key}",
                      tooltip=f"The title bar's {label.lower()} button" + ("" if usable else f" (none with {style})"))
        for key, label, tip in (("stay_on_top", "Stay on top", "Above every other window (fsStayOnTop)"),
                                ("movable", "Movable", "The user can drag the window by its title bar"),
                                ("scale_controls", "Scale controls", "The controls grow and shrink with the window "
                                                                      "(places and sizes follow it, text the smaller axis)")):
            cb = QCheckBox()
            cb.setObjectName(f"bw_form_{key}")
            cb.setChecked(bool(s.window_prop(key)))
            cb.toggled.connect(lambda on, key=key: s.set_window_prop(key, bool(on)))
            self._row(cat, label, cb, f"$window.{key}", tooltip=tip)
        lim = self._category("Constraints")
        for key, label in (("min_width", "Min width"), ("min_height", "Min height"),
                           ("max_width", "Max width"), ("max_height", "Max height")):
            sp = _Spin(0, 10000)
            sp.setSpecialValueText("none")
            sp.setValue(int(s.window_prop(key)))
            sp.valueChanged.connect(lambda v, key=key: s.set_window_prop(key, int(v)))
            self._row(lim, label, sp, f"$window.{key}", tooltip="The size the user can resize to (0: no limit)")
        icon = QLineEdit(s.window_prop("icon"))
        icon.setObjectName("bw_form_icon")
        icon.setPlaceholderText("the application's icon")
        icon.editingFinished.connect(lambda: s.set_window_prop("icon", icon.text().strip()))
        self._row(cat, "Icon", icon, "$window.icon", tooltip="A PNG in the project (e.g. assets/about.png); empty: the "
                                                            "application's icon (Project > Application)")

    def _problems_row(self, target: str) -> None:
        """A hardware design: the checks' findings for the part (or the whole design), in red: why the
        code is not generated."""
        if not hasattr(self.session, "problems"):
            return
        lab = QLabel()
        lab.setObjectName("bw_inspector_problems")
        lab.setWordWrap(True)
        self._row(None, "Problems", lab, "$problems")
        self._refresh_problems()

    def _refresh_problems(self) -> None:
        """After each render of a hardware design (``checks``): the Problems row says what is wrong now."""
        s, lab = self.session, self._editors.get("$problems")
        if lab is None or not hasattr(s, "problems"):
            return
        target = self._target or None
        own = s.problems(target)
        other = s.other_board_problems(target)
        lines = [("Error: " if d.get("level") == "error" else "Warning: ") + d["message"] for d in own]
        lines += [f"On {d['board']} (not blocking Run): {d['message']}" for d in other]
        bad = any(d.get("level") == "error" for d in own)
        lab.setText("\n".join(lines) if lines else "none")
        lab.setToolTip("\n".join(lines) if lines else "The checks found nothing here")
        lab.setStyleSheet("color: #e06c75;" if bad else "color: #d19a66;" if lines else "")

    def _build_control(self, target: str) -> None:
        s = self.session
        node = s.find(target)
        if node is None:
            return
        meta = s.palette.meta(node["type"]) if s.palette else None
        name = QLineEdit(target)
        name.editingFinished.connect(lambda: self._rename(name))
        self._row(None, "Name", name, "$name", "A Blood name (letters, digits, _): the control's field in the form struct (frmMain.<name>)")
        feature = meta.get("feature") if meta else None
        tl = QLineEdit(plain_type(node["type"]) + (f"   (feature {feature})" if feature else ""))
        tl.setReadOnly(True)
        tl.setToolTip(f"In the .form file and code: {node['type']}")
        self._row(None, "Type", tl)
        if s.kind == "firmware":
            self._problems_row(target)
        if "bounds" in node:
            b = self._category("Bounds")
            for i, lab in enumerate(("Left", "Top", "Width", "Height")):
                sp = _Spin(-10000 if i < 2 else 8, 100000)
                sp.setValue(int(node["bounds"][i]))
                sp.valueChanged.connect(lambda v, i=i: self._set_bound(i, v))
                self._row(b, lab, sp, f"$b{i}")
            aw = QWidget()
            al = QHBoxLayout(aw)
            al.setContentsMargins(0, 0, 0, 0)
            boxes = {}
            for a in ("Left", "Top", "Right", "Bottom"):
                cb = QCheckBox(a[0])
                cb.setToolTip(f"Anchor {a.lower()}: keeps the distance to the parent's {a.lower()} edge")
                cb.setChecked(a in node.get("anchors", []))
                boxes[a] = cb
                al.addWidget(cb)
            for a, cb in boxes.items():
                cb.toggled.connect(lambda _=False: s.set_anchors(self._target, [k for k, c in boxes.items()
                                                                               if c.isChecked()]))
            self._row(b, "Anchors", aw, "$anchors")
        if meta is None:
            self._row(None, "(unknown type — not in this build's palette)")
            return
        cats: dict[str, QTreeWidgetItem] = {}
        for p in meta["properties"]:
            if p["name"] == "design_open":
                continue        # read from older forms; the designer's "Show in designer" toggle replaces it
            cat = p.get("category") or "Properties"
            if cat not in cats:
                cats[cat] = self._category(cat)
            ed = self._editor_for(target, p)
            it = self._row(cats[cat], p["name"], ed, p["name"], p.get("doc", ""))
            self._mark(it, target, p["name"])
        if s.palette and s.palette.menu_role(node["type"]):
            btn = QPushButton("Menu editor…")
            btn.clicked.connect(lambda: self.sig_menu_editor.emit(target))
            self._row(None, "Items", btn)
        if s.palette and s.palette.page_type(node["type"]):
            btn = QPushButton(f"Pages editor… ({len(node.get('children') or [])})")
            btn.clicked.connect(lambda: self.sig_pages_editor.emit(target))
            self._row(None, "Pages", btn)

    def _mark(self, it: QTreeWidgetItem, target: str, prop: str) -> None:
        f = it.font(0)
        f.setBold(self.session.is_changed(target, prop))
        it.setFont(0, f)

    # ------------------------------------------------------------------ editors
    def _editor_for(self, target: str, p: dict) -> QWidget:
        s = self.session
        value = s.get_prop(target, p["name"])
        kind = p.get("type")
        name = p["name"]
        shape = (p.get("shape") or {}).get("shape")
        if shape in ("ref", "field", "choice", "icon"):
            return self._combo_editor(target, p)
        if shape in ("path", "datetime", "shortcut"):
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            le = QLineEdit(str(value if value is not None else ""))
            le.editingFinished.connect(lambda: self._set(name, le.text()) if le.text() != str(s.get_prop(target, name) or "")
                                       else None)
            dots = QToolButton()
            dots.setText("…")
            dots.setToolTip({"path": "Browse…", "datetime": "Pick…", "shortcut": "Press the keys…"}[shape])
            dots.clicked.connect(lambda: self._shape_edit(target, p))
            hl.addWidget(le, 1)
            hl.addWidget(dots)
            w._line = le
            return w
        if p.get("shape"):
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            le = QLineEdit(summary(p["shape"], str(value or "")))
            le.setReadOnly(True)
            dots = QToolButton()
            dots.setText("…")
            dots.clicked.connect(lambda: self._shape_edit(target, p))
            hl.addWidget(le, 1)
            hl.addWidget(dots)
            w._summary = le
            return w
        if kind == "bool":
            cb = QCheckBox()
            cb.setChecked(bool(value))
            cb.toggled.connect(lambda v: self._set(name, v))
            return cb
        if kind == "int":
            sp = _Spin(-2_000_000_000, 2_000_000_000)
            sp.setValue(int(value or 0))
            sp.valueChanged.connect(lambda v: self._set(name, v))
            return sp
        if kind == "float":
            sp = QDoubleSpinBox()
            sp.setRange(-1e12, 1e12)
            sp.setDecimals(3)
            sp.setKeyboardTracking(False)
            sp.setValue(float(value or 0))
            sp.valueChanged.connect(lambda v: self._set(name, v))
            return sp
        if kind == "enum":
            cb = QComboBox()
            cb.addItems(p.get("choices") or [])
            cb.setCurrentText(str(value or ""))
            cb.activated.connect(lambda i: self._set(name, cb.itemText(i)))
            return cb
        if kind == "color":
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            le = QLineEdit(str(value or ""))
            sw = QToolButton()
            sw.setText(" ")
            self._swatch(sw, str(value or ""))
            le.editingFinished.connect(lambda: self._set(name, le.text()) if le.text() != s.get_prop(target, name)
                                       else None)

            def pick():
                c0 = QColor(str(s.get_prop(target, name) or "#000000")[:7])
                c = QColorDialog.getColor(c0, self, f"{target}.{name}", QColorDialog.ShowAlphaChannel)
                if c.isValid():
                    a = c.alpha()
                    hexv = f"#{c.red():02X}{c.green():02X}{c.blue():02X}" + (f"{a:02X}" if a != 255 else "")
                    self._set(name, hexv)
            sw.clicked.connect(pick)
            hl.addWidget(sw)
            hl.addWidget(le, 1)
            w._line = le
            w._swatch = sw
            return w
        if p.get("icon_set") and s.palette:
            # An icon picker: an editable list of the set's names, filtered as you type.
            cb = QComboBox()
            cb.setEditable(True)
            cb.setInsertPolicy(QComboBox.NoInsert)
            cb.addItems([""] + s.palette.icon_names(p["icon_set"]))
            cb.setCurrentText(str(value or ""))
            comp = cb.completer()
            if comp is not None:
                comp.setFilterMode(Qt.MatchContains)
                comp.setCompletionMode(comp.PopupCompletion)
            cb.activated.connect(lambda i: self._set(name, cb.itemText(i)) if cb.itemText(i) != str(
                s.get_prop(target, name) or "") else None)
            cb.lineEdit().editingFinished.connect(lambda: self._set(name, cb.currentText().strip()) if
                                                  cb.currentText().strip() != str(s.get_prop(target, name) or "")
                                                  else None)
            return cb
        le = QLineEdit(str(value if value is not None else ""))
        if p.get("editor") == "password":
            le.setEchoMode(QLineEdit.Password)
        le.editingFinished.connect(lambda: self._set(name, le.text()) if le.text() != str(s.get_prop(target, name) or "")
                                   else None)
        return le

    def _combo_editor(self, target: str, p: dict) -> QWidget:
        """An editable combo of what the property can name: the form's controls (``ref``), the linked
        dataset's columns (``field``), a sibling list's values (``choice``) or icon names (``icon``)."""
        s = self.session
        name = p["name"]
        spec = p["shape"]
        if spec["shape"] == "icon":
            items = lambda: s.palette.icon_names(None) if s.palette else []
        else:
            items = lambda: self.candidates(target, spec)
        cb = _Combo(items, True)
        cb.setObjectName(f"bw_inspector_{spec['shape']}")
        cb.setCurrentText(str(s.get_prop(target, name) or ""))

        def commit(text):
            text = text.strip()
            if text != str(s.get_prop(target, name) or ""):
                self._set(name, text)
        cb.activated.connect(lambda i: commit(cb.itemText(i)))
        cb.lineEdit().editingFinished.connect(lambda: commit(cb.currentText()))
        return cb

    def candidates(self, target: str, spec: dict) -> list[str]:
        """What a ``ref`` / ``field`` / ``choice`` property (or table column) of ``target`` offers."""
        s = self.session
        if s is None:
            return []
        kind = spec.get("type") or spec.get("shape")
        if kind == "ref":
            types = list(spec.get("types") or [])
            prefer = list(spec.get("prefer") or [])
            names = [(n["name"], n["type"]) for n, _ in s.walk()] + [(c["name"], c["type"]) for c, _ in s.walk_components()]
            names = [(n, t) for n, t in names if n != target]
            if types:
                return [n for n, t in names if t in types]
            first = [n for n, t in names if t in prefer]
            return first + [n for n, _ in names if n not in first]
        if kind == "field":
            src = spec.get("source", "data_source")
            comp = target if src == "$self" else str(s.get_prop(target, src) or "").strip()
            if hasattr(s, "dataset_columns"):
                return s.dataset_columns(comp)
            return component_fields(s.find, s.get_prop, comp)
        if kind == "choice":
            return [it.split("=")[0].strip() for it in split_items(str(s.get_prop(target, spec.get("items", "items")) or ""))]
        return []

    def _prop_double(self, item, column: int) -> None:
        """A double-click on a property row opens its "…" editor (structured text, a picker)."""
        key = item.data(0, Qt.UserRole) if item else None
        if not key or key.startswith("$") or not self._target or self.session is None:
            return
        p = self.session.prop_meta(self._target, key)
        shape = ((p or {}).get("shape") or {}).get("shape")
        if shape in DIALOG_SHAPES or shape in ("path", "datetime", "shortcut"):
            self._shape_edit(self._target, p)
        elif shape in ("ref", "field", "choice", "icon"):
            ed = self._editors.get(key)
            if isinstance(ed, QComboBox):
                ed.showPopup()

    @staticmethod
    def _swatch(btn: QToolButton, value: str) -> None:
        col = value[:7] if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", value or "") else "transparent"
        css = f"QToolButton {{ background: {col}; border: 1px solid #888; min-width: 16px; }}"
        if btn.styleSheet() != css:  # re-styling repolishes the button, so skip it when nothing changed
            btn.setStyleSheet(css)

    def _set(self, prop: str, value) -> None:
        s = self.session
        if s is None or not self._target:
            return
        try:
            s.set_prop(self._target, prop, value)
        except (ValueError, TypeError) as exc:
            self.sig_status.emit(str(exc))
            self.refresh_values()

    def _set_bound(self, i: int, v: int) -> None:
        s = self.session
        node = s.find(self._target) if s else None
        if node is None:
            return
        b = list(node["bounds"])
        if b[i] == v:
            return
        b[i] = v
        s.set_bounds(self._target, b)

    def _rename(self, le: QLineEdit) -> None:
        s = self.session
        old = self._target
        new = le.text().strip()
        if not old or new == old:
            return
        try:
            s.rename(old, new)
        except ValueError as exc:
            self.sig_status.emit(str(exc))
            le.setText(old)

    def shape_dialog(self, target: str, p: dict) -> ShapeEditorDialog:
        """The "…" dialog of a structured property (not shown yet: tests drive it)."""
        s = self.session
        spec = p["shape"]
        icons = s.palette.icon_names(spec.get("icon_set")) if s.palette else []
        return ShapeEditorDialog(f"{target}.{p['name']}", spec, str(s.get_prop(target, p["name"]) or ""),
                                 sibling=lambda n: s.get_prop(target, n), icons=icons, parent=self,
                                 candidates=lambda col: self.candidates(target, col), base_dir=s.project_dir(),
                                 icon_names=(lambda st: s.palette.icon_names(st)) if s.palette else None)

    def apply_shape_value(self, target: str, p: dict, text: str, extra: dict) -> bool:
        """Writes a dialog's result as one undo step; nothing when it is unchanged."""
        s = self.session
        name = p["name"]
        old = str(s.get_prop(target, name) or "")
        extra = {k: v for k, v in extra.items() if s.prop_meta(target, k) and s.get_prop(target, k) != v}
        if text == old and not extra:
            return False
        with s.transaction(f"edit {target}.{name}"):
            if text != old:
                s.set_prop(target, name, text)
            for k, v in extra.items():
                s.set_prop(target, k, v)
        return True

    def _shape_edit(self, target: str, p: dict) -> None:
        s = self.session
        shape = p["shape"].get("shape")
        cur = str(s.get_prop(target, p["name"]) or "")
        title = f"{target}.{p['name']}"
        if shape == "path":
            v = pick_path(self, p["shape"].get("mode", "file"), cur, s.project_dir())
            if v is not None:
                self.apply_shape_value(target, p, v, {})
            return
        if shape == "datetime":
            dlg = DateTimeDialog(title, p["shape"].get("mode", "date"), cur, self)
            if dlg.exec_():
                self.apply_shape_value(target, p, dlg.value(), {})
            return
        if shape == "shortcut":
            dlg = ShortcutDialog(title, cur, self)
            if dlg.exec_():
                self.apply_shape_value(target, p, dlg.value(), {})
            return
        dlg = self.shape_dialog(target, p)
        if dlg.exec_():
            text, extra = dlg.value()
            self.apply_shape_value(target, p, text, extra)

    def _props_menu(self, pos) -> None:
        it = self.props.itemAt(pos)
        key = it.data(0, Qt.UserRole) if it else None
        if not key or key.startswith("$") or not self._target:
            return
        m = QMenu(self)
        m.addAction("Reset to default", lambda: self.session.set_prop(self._target, key, None, reset=True))
        m.exec_(self.props.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------------ values in place
    def refresh_values(self) -> None:
        # Not re-entered: restyling an editor (a colour swatch) can make Qt deliver the refresh posted by
        # _on_session while this one runs, which once recursed until Python's stack ran out.
        if getattr(self, "_refreshing", False):
            return
        self._refreshing = True
        try:
            self._refresh_values()
        finally:
            self._refreshing = False

    def _refresh_values(self) -> None:
        s = self.session
        if s is None:
            return
        target = self._target or ""
        if target and s.find(target) is None:
            self.rebuild()
            return
        node = s.find(target) if target else None
        for key, ed in self._editors.items():
            if ed is None:
                continue
            ed.blockSignals(True)
            try:
                if key == "$caption":
                    ed.setText(s.doc.get("caption", ""))
                elif key == "$presentation":
                    ed.setCurrentIndex(max(0, ed.findData(s.presentation)))
                elif key == "$rtl":
                    ed.setChecked(s.rtl)
                elif key in ("$w", "$h"):
                    ed.setValue(int(s.doc.get("size", [0, 0])[0 if key == "$w" else 1]))
                elif key.startswith("$b") and node and "bounds" in node:
                    ed.setValue(int(node["bounds"][int(key[2:])]))
                elif key == "$anchors" and node:
                    for cb in ed.findChildren(QCheckBox):
                        cb.blockSignals(True)
                        cb.setChecked({"L": "Left", "T": "Top", "R": "Right", "B": "Bottom"}[cb.text()]
                                      in node.get("anchors", []))
                        cb.blockSignals(False)
                elif not key.startswith("$") and node is not None:
                    self._refresh_editor(target, key, ed)
            finally:
                ed.blockSignals(False)
        it = self.props.invisibleRootItem()
        stack = [it]
        while stack:
            cur = stack.pop()
            for i in range(cur.childCount()):
                ch = cur.child(i)
                k = ch.data(0, Qt.UserRole)
                if k and not k.startswith("$") and target:
                    self._mark(ch, target, k)
                stack.append(ch)
        self._refresh_events()

    def _refresh_editor(self, target: str, prop: str, ed: QWidget) -> None:
        s = self.session
        v = s.get_prop(target, prop)
        meta = s.prop_meta(target, prop) or {}
        if hasattr(ed, "_summary"):
            ed._summary.setText(summary(meta.get("shape") or {}, str(v or "")))
        elif hasattr(ed, "_line"):
            # The line edit inside: blocking `ed` does not block it, and its textChanged would store the value
            # back into the form.
            ed._line.blockSignals(True)
            try:
                ed._line.setText(str(v or ""))
            finally:
                ed._line.blockSignals(False)
            if hasattr(ed, "_swatch"):      # colours; paths, dates and shortcuts have a line edit only
                self._swatch(ed._swatch, str(v or ""))
        elif isinstance(ed, QCheckBox):
            ed.setChecked(bool(v))
        elif isinstance(ed, QDoubleSpinBox):
            ed.setValue(float(v or 0))
        elif isinstance(ed, QSpinBox):
            ed.setValue(int(v or 0))
        elif isinstance(ed, QComboBox):
            ed.setCurrentText(str(v or ""))
        elif isinstance(ed, QLineEdit) and not ed.hasFocus():
            ed.setText(str(v if v is not None else ""))

    # ------------------------------------------------------------------ events
    def _unit_source(self) -> str:
        s = self.session
        try:
            return s.files["rs"].read_text(encoding="utf-8") if s and s.files else ""
        except OSError:
            return ""

    def _build_events(self, target: str) -> None:
        s = self.session
        bound = s.events_of(target)
        src = self._unit_source()
        for ev in s.event_list(target):
            name = ev["name"]
            handler = bound.get(name, "")
            it = QTreeWidgetItem([name, handler])
            it.setData(0, Qt.UserRole, name)
            tip = ev.get("doc", "")
            sig = ev.get("tui_signature" if s.kind == "tui" and target == "" else "signature", "")
            if sig:
                tip = (tip + "\n\n" if tip else "") + sig.replace("{handler}", handler or s.default_handler(target, name))
            it.setToolTip(0, tip)
            it.setToolTip(1, tip)
            if handler and not re.search(rf"\bfn\s+{re.escape(handler)}\s*\(", src):
                it.setForeground(1, QBrush(QColor("#e06c75")))
                it.setToolTip(1, f"{handler} is not in {s.files['rs'].name if s.files else 'the unit'} yet "
                                 "(saving adds the stub)")
            if ev.get("default"):
                f = it.font(0)
                f.setBold(True)
                it.setFont(0, f)
            self.events.addTopLevelItem(it)
            ed = _HandlerEdit(handler)
            ed.setPlaceholderText("double-click to create")
            ed.editingFinished.connect(lambda ed=ed, name=name: self._set_handler(name, ed.text().strip()))
            ed.sig_double.connect(lambda ed=ed, name=name: self._handler_double(ed, name))
            go = QToolButton()
            go.setText("→")
            go.setToolTip("Create / go to the handler")
            go.clicked.connect(lambda _=False, name=name: self.sig_goto_handler.emit(self._target or "", name))
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.addWidget(ed, 1)
            hl.addWidget(go)
            w._line = ed
            self.events.setItemWidget(it, 1, w)
        # Bound to an event this form / part has not got (a hardware design once got the window form's
        # on_create): listed in red so it can be seen and cleared (empty the box).
        known = {ev["name"] for ev in s.event_list(target)}
        for name, handler in bound.items():
            if name in known:
                continue
            it = QTreeWidgetItem([name, handler])
            it.setData(0, Qt.UserRole, name)
            it.setForeground(0, QBrush(QColor("#e06c75")))
            it.setToolTip(0, f"`{name}` is not an event here: the code ignores it. Empty the handler box to remove it.")
            self.events.addTopLevelItem(it)
            ed = _HandlerEdit(handler)
            ed.setToolTip(it.toolTip(0))
            ed.editingFinished.connect(lambda ed=ed, name=name: self._set_handler(name, ed.text().strip()))
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.addWidget(ed, 1)
            w._line = ed
            self.events.setItemWidget(it, 1, w)

    def _refresh_events(self) -> None:
        s = self.session
        target = self._target or ""
        bound = s.events_of(target)
        src = self._unit_source()
        for i in range(self.events.topLevelItemCount()):
            it = self.events.topLevelItem(i)
            name = it.data(0, Qt.UserRole)
            w = self.events.itemWidget(it, 1)
            handler = bound.get(name, "")
            if w is not None and not w._line.hasFocus():
                w._line.setText(handler)
            missing = handler and not re.search(rf"\bfn\s+{re.escape(handler)}\s*\(", src)
            if w is not None:
                w._line.setStyleSheet("color: #e06c75;" if missing else "")

    def _set_handler(self, event: str, handler: str) -> None:
        s = self.session
        target = self._target or ""
        if handler and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", handler):
            self.sig_status.emit(f"`{handler}` is not a valid function name")
            self._refresh_events()
            return
        if s.events_of(target).get(event, "") != handler:
            s.bind(target, event, handler or None)

    def _event_double(self, item: QTreeWidgetItem, column: int) -> None:
        self.sig_goto_handler.emit(self._target or "", item.data(0, Qt.UserRole))

    def _handler_double(self, ed: QLineEdit, event: str) -> None:
        """Double-click in the handler box: a typed (unsaved) name is bound first, then go to it."""
        text = ed.text().strip()
        if text and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text):
            self._set_handler(event, text)      # says why and puts the old name back
            return
        self._set_handler(event, text)
        self.sig_goto_handler.emit(self._target or "", event)
