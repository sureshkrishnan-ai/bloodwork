"""TUI palette icons for Bloodwork: each terminal control's Lucide glyph (ISC licence), white on transparent at 64 px,
like the Visual Blood page's icons (the palette tints them to the theme). The glyph choice is Bloodwork's
(bloodwork/tools/palette-icons/tui_icons.py). Writes src/bloodwork_ide/assets/palette_tui/<Type>.png.

    python tools/make_tui_icons.py
"""
import os
import sys
from pathlib import Path

#: Lucide's SVG icons (ISC): a checkout of https://github.com/lucide-icons/lucide (its icons/ folder), or $LUCIDE_ICONS.
LUCIDE = Path(os.environ.get("LUCIDE_ICONS") or os.path.expanduser("~/src/lucide/icons"))
OUT = Path(__file__).resolve().parents[1] / "src" / "bloodwork_ide" / "assets" / "palette_tui"
MAP = {
    "TuiLabel": "type", "TuiButton": "mouse-pointer-2", "TuiEdit": "square-pen", "TuiCheckBox": "square-check",
    "TuiRadioGroup": "circle-dot", "TuiListBox": "list", "TuiTable": "table", "TuiGauge": "gauge", "TuiPanel": "square",
    "TuiTabs": "app-window", "TuiTabSheet": "file", "TuiStatusBar": "panel-bottom", "TuiMemo": "notebook-pen",
    "TuiSparkline": "activity", "TuiTimer": "timer", "TuiLineGauge": "minus", "TuiBarChart": "chart-column",
    "TuiChart": "chart-line", "TuiCanvas": "brush", "TuiScrollbar": "move", "TuiCalendar": "calendar",
    "TuiMenuBar": "menu", "TuiPopupMenu": "list-checks", "TuiConfirmDialog": "message-square-warning",
    "TuiInputDialog": "message-square-diff", "TuiTree": "git-branch", "TuiFilePicker": "folder-open",
    "TuiSplitPane": "columns-2", "TuiSpinner": "loader-circle", "TuiShortcuts": "keyboard", "TuiKeyHelp": "circle-help",
    "TuiSwitch": "power", "TuiSlider": "sliders-horizontal", "TuiComboBox": "chevrons-up-down",
    "TuiMaskedEdit": "phone", "TuiNumberEdit": "hash", "TuiDateEdit": "calendar-days", "TuiBigText": "heading-1",
    "TuiLink": "link", "TuiStatusDot": "circle", "TuiAlarmBanner": "octagon-alert", "TuiToast": "message-square",
    "TuiQrCode": "layout-grid", "TuiImage": "image", "TuiPieChart": "chart-pie", "TuiMarkdown": "file-text",
    "TuiLog": "file-terminal", "TuiDataGrid": "rows-2", "TuiScrollBox": "panel-right", "TuiCollapsible": "chevron-down",
    "TuiTerminal": "terminal", "TuiMessageList": "inbox", "TuiCommandPalette": "command",
}


def main() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import QByteArray, QRectF, Qt
    from qtpy.QtGui import QGuiApplication, QImage, QPainter
    from qtpy.QtSvg import QSvgRenderer
    _app = QGuiApplication.instance() or QGuiApplication([])
    OUT.mkdir(parents=True, exist_ok=True)
    missing = []
    for t, name in MAP.items():
        svg = LUCIDE / f"{name}.svg"
        if not svg.is_file():
            missing.append((t, name))
            continue
        src = svg.read_text().replace("currentColor", "#ffffff").replace('stroke-width="2"', 'stroke-width="2.2"')
        r = QSvgRenderer(QByteArray(src.encode()))
        img = QImage(64, 64, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        r.render(p, QRectF(4, 4, 56, 56))
        p.end()
        img.save(str(OUT / f"{t}.png"))
    print("missing:", missing)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
