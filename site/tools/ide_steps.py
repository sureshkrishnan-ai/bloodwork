# The docs' IDE screenshots, run inside Bloodwork by tools/ide_shoot.py (globals: SHOTS = output folder, PROJECTS =
# the throw-away projects folder). Each step is independent: a failing one is reported and the rest go on.
# Pictures are grabbed from the widgets (QWidget.grab), so at QT_SCALE_FACTOR=2 they come out at 2x.
import os
import re
import traceback
from pathlib import Path

from qtpy.QtCore import QEventLoop, QPoint, Qt, QTimer
from qtpy.QtGui import QTextCursor
from qtpy.QtWidgets import (QApplication, QComboBox, QDialog, QDockWidget, QLabel, QLineEdit, QMenu, QTabWidget,
                            QWidget)

ONLY = set(filter(None, os.environ.get("SHOT_ONLY", "").split(",")))
W, H = (int(v) for v in os.environ.get("SHOT_WINDOW", "1200x760").split("x"))
HOME = str(Path.home())
done, failed = [], []


def win():
    return next(w for w in QApplication.topLevelWidgets() if type(w).__name__ == "MainWindow")


def pump(ms=300):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec_()


def plugin(n):
    return win().get_plugin(n, error=False)


def tops():
    return [w for w in QApplication.topLevelWidgets() if w.isVisible()]


def sanitize(w):
    # paths of the throw-away home read as ~ (and never a real home folder)
    for c in w.findChildren((QLabel, QLineEdit)):
        t = c.text()
        t2 = t.replace(HOME, "~")
        t2 = re.sub(r"/(zorin/)?home/[a-z_][a-z0-9_-]*", "~", t2)
        if t2 != t:
            c.setText(t2)


def shot(name, w=None):
    if ONLY and name not in ONLY:
        return
    w = w or win()
    sanitize(w); pump(500)
    img = w.grab().toImage()
    img.save(f"{SHOTS}/{name}.png")
    done.append(name)
    print("shot", name, img.width(), img.height(), flush=True)


def dock(title):
    ds = win().findChildren(QDockWidget)
    for d_ in ds:
        if d_.windowTitle().lower() == title.lower():
            return d_
    return next(d_ for d_ in ds if title.lower() in d_.windowTitle().lower())


def step(fn):
    try:
        fn()
    except Exception:  # noqa: BLE001
        failed.append(fn.__name__)
        print("STEP FAILED", fn.__name__, flush=True)
        traceback.print_exc()
    # close anything a step left open
    for t in tops():
        if isinstance(t, (QDialog, QMenu)):
            t.hide()
    pump(300)


def modal(trigger, extra, delay=1200):
    """Runs `trigger` (which opens a modal dialog) and calls extra(dialog) once it shows, then closes it."""
    before = set(id(w) for w in tops())

    def check():
        dl = [w for w in tops() if id(w) not in before and isinstance(w, QDialog)]
        if not dl:
            QTimer.singleShot(300, check); return
        dlg = dl[0]

        def go():
            try:
                extra(dlg)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            dlg.reject()
        QTimer.singleShot(delay, go)
    QTimer.singleShot(300, check)
    trigger()
    pump(300)


def open_project(name, wait=4000):
    sh.open_project(Path(PROJECTS) / name); pump(wait)


def bottom(show):
    try:
        vis = dock("Output").isVisible()
    except StopIteration:
        vis = False
    if vis != show:
        sh.toggle_group("bottom"); pump(1200)


m = win(); m.showNormal(); m.setGeometry(0, 0, W, H); pump(1500)
sh = plugin("bw_shell"); d = plugin("bw_designer")
print("docks:", [x.windowTitle() for x in m.findChildren(QDockWidget)], flush=True)


def calculator_overview():
    open_project("calculator")
    bottom(False)
    d.set_frame("desktop", False); pump(800)
    d.session.select([]); pump(600)
    shot("ide-overview")
    d.session.select(["btn_7"]); pump(800)
    shot("ide-selected")
    shot("pane-inspector", dock("Object Inspector"))
    shot("pane-designer", dock("Design"))
    shot("pane-projects", dock("Projects"))
    from bloodwork_ide.inspector_widget import InspectorWidget
    insp = win().findChild(InspectorWidget)
    insp.tabs.setCurrentIndex(1); pump(500); shot("pane-inspector-events", dock("Object Inspector"))
    insp.tabs.setCurrentIndex(0); pump(300)
    pal = plugin("bw_palette").get_widget()
    shot("pane-palette", pal)


def palette_pages():
    # each page of the palette as the classic pane (search, page tabs, icon grid) in the IDE's theme
    from bloodwork_ide.spyder_patches import current_theme
    from bloodwork_ide.theme import ZED
    from bloodwork_ide.tool_palette import ToolPalette
    z = ZED[current_theme()]
    for kind in ("forms", "tui"):
        tp = ToolPalette(text_colour=z["text"], accent=z["accent"], theme=z)
        tp.setWindowFlags(Qt.Tool)
        bg = z.get("panel") or z.get("bg") or "#1c1c1e"
        tp.setStyleSheet((tp.styleSheet() or "") + f" QWidget#bloodwork_tool_palette {{ background: {bg}; }}")
        tp.setAttribute(Qt.WA_StyledBackground, True)
        tp.set_kind(kind)
        tp.resize(300, 340); tp.show(); pump(600)
        for name in tp.page_names():
            tp.select_page(name); pump(500)
            tp.resize(300, max(200, tp.sizeHint().height())); pump(300)
            shot("palette-" + ("tui" if kind == "tui" else name.lower()), tp)
        tp.close()


def menus():
    bar = win().menuBar()
    for a in bar.actions():
        mn = a.menu()
        if mn is None or not a.isVisible():
            continue
        t = a.text().replace("&", "").lower()
        mn.popup(win().mapToGlobal(QPoint(100, 60))); pump(700)
        shot("menu-" + t, mn)
        for sub in mn.actions():
            if sub.menu() is not None:
                sm = sub.menu(); sm.popup(win().mapToGlobal(QPoint(300, 120))); pump(700)
                shot("menu-" + t + "-" + sub.text().replace("&", "").lower().replace(" ", "-").replace("…", ""), sm)
                sm.hide()
        mn.hide(); pump(200)
    box = sh.target_box
    box.showPopup(); pump(700); shot("target-list", box.view().window()); box.hidePopup()


def dialogs():
    def tabs_of(dlg):
        tw = dlg.findChild(QTabWidget)
        for i in range(tw.count()):
            tw.setCurrentIndex(i); pump(500)
            shot("dlg-project-options-" + tw.tabText(i).lower().replace(" ", "-").replace("&", ""), dlg)
    modal(sh.actions["project_options"].trigger, tabs_of); pump(5000)

    def cp(dlg):
        dlg.resize(620, 420); pump(300)
        dlg.findChild(QLineEdit).setText("run"); pump(600)
        shot("dlg-command-palette", dlg)
    modal(sh.command_palette, cp); pump(2500)

    def forms(dlg):
        dlg.resize(620, 420); pump(300); shot("dlg-forms", dlg)
    modal(sh.forms_list, forms); pump(2500)

    def settings(dlg):
        dlg.resize(640, 720); pump(300); shot("dlg-settings-general", dlg)
    modal(sh.settings, settings); pump(2500)

    def about(dlg):
        shot("dlg-about", dlg)
    modal(lambda: sh.about(0), about); pump(2500)

    def newp(dlg):
        dlg.resize(1040, 720); pump(400)
        dlg.cats.setCurrentRow(0); dlg.select_tile("forms"); dlg.name.setText(""); pump(500)
        shot("dlg-new-project", dlg)
        dlg.select_tile("code"); pump(500); shot("dlg-new-project-code", dlg)
        dlg.select_tile("tui"); pump(500); shot("dlg-new-project-tui", dlg)
        for r in range(dlg.cats.count()):
            if "sample" in dlg.cats.item(r).text().lower():
                dlg.cats.setCurrentRow(r)
        pump(500)
        for i in range(dlg.list.count()):
            t = dlg.list.item(i).data(0x0100 + 1)
            if str(getattr(t, "make", "")).endswith("/calculator"):
                dlg.list.setCurrentRow(i)
        pump(500); shot("dlg-new-project-samples", dlg)
    modal(sh.actions["new_project"].trigger, newp); pump(3000)


def designer_modes():
    s = d.session; w = d.get_widget()
    d.set_frame("desktop", False); pump(1200)
    w.canvas.overlay.set_tab_mode(True); pump(1000); shot("designer-taborder", dock("Design"))
    w.canvas.overlay.set_tab_mode(False); pump(500)

    def taborder(dlg):
        shot("dlg-tab-order", dlg)
    modal(lambda: d.tab_order_dialog(s), taborder); pump(2500)
    shot("designer-toolbar", dock("Design"))
    d.set_frame("360x800", False); pump(1500); d.session.select([]); pump(500)
    shot("designer-phone", dock("Design"))
    d.set_frame("360x800", True); pump(1500)
    shot("designer-phone-landscape", dock("Design"))
    d.set_frame("desktop", False); pump(1500)


def nonvisual():
    from bloodwork_ide.inspector_widget import InspectorWidget
    from bloodwork_ide.prop_editors import MenuEditorDialog
    s = d.session
    insp = win().findChild(InspectorWidget)
    mm = s.add_control("MainMenu", 20, 20); pm = s.add_control("PopupMenu", 60, 20); t = s.add_control("Timer", 100, 20)
    pump(800)
    s.select([mm]); pump(800)
    shot("designer-menus-components", dock("Design"))
    shot("inspector-mainmenu", dock("Object Inspector"))
    s.select([t]); pump(800)
    shot("designer-nonvisual")
    shot("inspector-timer", dock("Object Inspector"))
    insp.tabs.setCurrentIndex(1); pump(500); shot("inspector-timer-events", dock("Object Inspector"))
    insp.tabs.setCurrentIndex(0)
    s.select([pm]); pump(600); shot("inspector-popupmenu", dock("Object Inspector"))
    dlg = MenuEditorDialog(s, mm, d.get_widget()); dlg.resize(700, 420); dlg.show(); pump(700); dlg.tree.expandAll(); pump(300)
    shot("menu-editor", dlg); dlg.close()
    dlg = MenuEditorDialog(s, pm, d.get_widget()); dlg.resize(700, 360); dlg.show(); pump(700); dlg.tree.expandAll(); pump(300)
    shot("menu-editor-popup", dlg); dlg.close()
    while s.can_undo():
        s.undo()
    pump(500)


def property_editors():
    from bloodwork_ide.inspector_widget import InspectorWidget
    from bloodwork_ide.prop_editors import DateTimeDialog, ShortcutDialog
    open_project("gallery", 5000)
    shot("p-gallery")
    insp = win().findChild(InspectorWidget)

    def first(t):
        for n, _ in d.session.walk():
            if n.get("type") == t:
                return n["name"]

    def pmeta(t, prop):
        return next(p for p in d.session.palette.meta(t)["properties"] if p["name"] == prop)

    def shape(t, prop, name):
        tgt = first(t)
        if not tgt:
            print("no", t); return
        d.session.select([tgt]); pump(300)
        dlg = insp.shape_dialog(tgt, pmeta(t, prop)); dlg.resize(max(dlg.width(), 640), max(dlg.height(), 420))
        dlg.show(); pump(700)
        shot(name, dlg); dlg.close()
    for args in (("Table", "rows", "edit-table-rows"), ("Table", "columns", "edit-list-columns"),
                 ("TreeView", "items", "edit-tree-items"), ("Menu", "items", "edit-menu-items"),
                 ("TextArea", "value", "edit-text-value")):
        try:
            shape(*args)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    dlg = DateTimeDialog("dt_when.value", "date", "2026-12-24", insp); dlg.show(); pump(600); shot("edit-date", dlg); dlg.close()
    dlg = DateTimeDialog("tf.value", "time", "09:30", insp); dlg.show(); pump(600); shot("edit-time", dlg); dlg.close()
    dlg = ShortcutDialog("sc.value", "Ctrl+Shift+S", insp); dlg.show(); pump(600); shot("edit-shortcut", dlg); dlg.close()
    d.session.select([first("Table")]); pump(500); shot("inspector-table", dock("Object Inspector"))


def tui_projects():
    for p in ("tui-sysmon", "tui-gallery", "tui-mail", "tui-installer"):
        if not (Path(PROJECTS) / p).exists():
            continue
        open_project(p, 5000)
        short = p.split("-", 1)[1]
        shot("tui-" + short)
        shot("tui-" + short + "-design", dock("Design"))


def tutorial():
    from bloodwork_ide import bloodgen
    from bloodwork_ide.inspector_widget import InspectorWidget
    tgt = Path(PROJECTS) / "tip-calc"
    if not tgt.exists():
        print(bloodgen.new_project(tgt))
    open_project("tip-calc", 4000)
    s = d.session
    s.select([]); pump(500)
    shot("tut-1-new")
    s.set_caption("Tip calculator"); s.resize_form(320, 300); pump(800)
    shot("tut-2-form")
    rows = [("Label", "lbl_bill", 16, 16, 120, 24, {"caption": "Bill"}),
            ("NumberInput", "num_bill", 16, 40, 160, 36, {"step": 5}),
            ("Label", "lbl_tip", 16, 88, 200, 24, {"caption": "Tip 15%"}),
            ("Slider", "sld_tip", 16, 112, 288, 28, {"value": 0.15, "max": 0.3}),
            ("Label", "lbl_people", 16, 152, 120, 24, {"caption": "People"}),
            ("NumberInput", "num_people", 16, 176, 160, 36, {"value": 1}),
            ("Button", "btn_clear", 208, 176, 96, 36, {"caption": "Clear"}),
            ("Label", "lbl_result", 16, 240, 288, 32, {"caption": "Each pays 0.00", "font_size": 20, "bold": True})]
    for t, nm, x, y, w_, h_, props in rows:
        n = s.add_control(t, x, y); s.rename(n, nm); s.set_bounds(nm, [x, y, w_, h_])
        for k, v in props.items():
            s.set_prop(nm, k, v)
        if nm == "sld_tip":
            s.select([nm]); pump(900); shot("tut-3-slider")
    pump(800)
    s.select(["lbl_result"]); pump(900); shot("tut-4-placed")
    for nm, ev in (("num_bill", "on_change"), ("sld_tip", "on_change"), ("num_people", "on_change"),
                   ("btn_clear", "on_click")):
        s.ensure_handler(nm, ev)
    s.select(["btn_clear"]); pump(400)
    insp = win().findChild(InspectorWidget); insp.tabs.setCurrentIndex(1); pump(400)
    shot("tut-5-events")
    insp.tabs.setCurrentIndex(0)
    d.save_form(s); pump(2500)
    ed = plugin("editor")
    ed.load(str(tgt / "main_form.blood")); pump(1500)
    d.show_editor(); pump(1500)
    shot("tut-6-code")
    try:
        d.goto_function(tgt / "main_form.blood", "update"); pump(1500)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    shot("code-editor")
    ed.load(str(tgt / "gen/main_form.gen.blood")); pump(1500); shot("code-generated")
    ed.load(str(tgt / "gen/main_form.host.gen.blood")); pump(1500); shot("code-generated-host")


def completion():
    ed = plugin("editor")
    tgt = Path(PROJECTS) / "tip-calc"
    ed.load(str(tgt / "main_form.blood")); pump(1000)
    d.show_editor(); pump(800)
    ce = ed.get_current_editor()
    lines = ce.toPlainText().splitlines()
    ln = next((i + 1 for i, l in enumerate(lines) if l.strip().startswith("fn ") and "btn_clear" in l), len(lines) - 1)
    ce.go_to_line(ln); pump(200)
    c = ce.textCursor(); c.movePosition(QTextCursor.EndOfLine); ce.setTextCursor(c)
    ce.insert_text("\n    frmMain.lbl"); pump(800)
    ce.do_completion(automatic=False); pump(int(os.environ.get("SHOT_LSP_MS", "12000")))
    shot("code-completion")
    if hasattr(ce, "hide_completion_widget"):
        ce.hide_completion_widget()
    while ce.document().isUndoAvailable():
        ce.undo()
    ce.document().setModified(False); pump(300)
    # a snippet with placeholders (my-code)
    f = Path(PROJECTS) / "my-code" / "main.blood"
    if f.exists():
        open_project("my-code", 3000)
        ed.load(str(f)); pump(1500)
        ce = ed.get_current_editor()
        lines = ce.toPlainText().splitlines()
        ln = next((i + 1 for i, l in enumerate(lines) if "ui." in l), 1)
        ce.go_to_line(ln); pump(200)
        c = ce.textCursor(); c.movePosition(QTextCursor.EndOfLine); ce.setTextCursor(c)
        ce.insert_text("\n" + " " * (len(lines[ln - 1]) - len(lines[ln - 1].lstrip()))); pump(200)
        from spyder.plugins.editor.extensions import SnippetsExtension
        ext = ce.editor_extensions.get(SnippetsExtension)
        ext.insert_snippet("ui.slider(${1:key}, ${2:value}, ${3:lo}, ${4:hi})"); pump(1200)
        shot("code-snippet")
        while ce.document().isUndoAvailable():
            ce.undo()
        ce.document().setModified(False); pump(300)


def panes_and_agent():
    open_project("tip-calc", 3500)
    d.show_designer(); pump(800)
    bottom(True)
    for t in ("Debug", "Terminal", "Find", "Output"):
        try:
            dk = dock(t); dk.show(); dk.raise_(); pump(2500 if t == "Terminal" else 1200)
            shot("pane-" + t.lower())
        except StopIteration:
            print("no dock", t)
    bottom(False)
    try:
        a = dock("Agent"); a.show(); a.raise_(); pump(2500)
        shot("agent-pane", a); shot("agent-ide")
        a.hide(); pump(500)
    except StopIteration:
        print("no Agent dock")


for fn in (calculator_overview, palette_pages, menus, dialogs, designer_modes, nonvisual, property_editors,
           tui_projects, tutorial, completion, panes_and_agent):
    if os.environ.get("SHOT_STEPS") and fn.__name__ not in os.environ["SHOT_STEPS"].split(","):
        continue
    print("== step", fn.__name__, flush=True)
    step(fn)
print("DONE shots:", len(done), "failed steps:", failed, flush=True)
