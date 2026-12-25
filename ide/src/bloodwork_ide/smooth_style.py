"""The Smooth themes' QSS layer (Smooth Dark / Smooth Light; tokens in theme.SMOOTH, spec TOKENS.md).

Qt has no backdrop blur: :mod:`bloodwork_ide.smooth_chrome` paints a pre-blurred wallpaper and the glass islands
(panels) in the main window itself, so here every pane background is *transparent* and inner content sits on
"wells" (slightly lighter insets). Top-level windows (dialogs, menus, tooltips) cannot be see-through without a
compositor, so they use the solid look of glass-strong.
"""

from __future__ import annotations

from .theme import SMOOTH, ZED, rgba


def _c(t) -> str:
    return f"rgba({t[0]},{t[1]},{t[2]},{t[3]:g})" if isinstance(t, tuple) else t


def smooth_qss(mode: str) -> str:
    z, s = ZED[mode], SMOOTH[mode]
    well, well_hi, divider = s["well"], s["well_hi"], s["divider"]
    rim = _c(s["rim"])
    soft = rgba(z["accent"], .22 if mode == "dark" else .13)
    focus = rgba(z["accent_text"], .60 if mode == "dark" else .45)
    sel_row = rgba(z["accent"], .26 if mode == "dark" else .14)
    return f"""
/* ---- Smooth: islands over a blurred wallpaper (smooth_chrome paints the glass) ---------------------- */
QMainWindow, QMainWindow > QWidget#qt_scrollarea_viewport {{ background: transparent; }}
QMainWindow::separator {{ background: transparent; width: 12px; height: 12px; }}
QMainWindow::separator:hover {{ background: {rgba(z['accent'], .35)}; border-radius: 3px; }}
QDockWidget, QDockWidget > QWidget {{ background: transparent; border: none; }}
QMenuBar, QMenuBar::item, QToolBar, QStatusBar, QStatusBar QLabel {{ background: transparent; border: none; }}
QMenuBar {{ min-height: 40px; }}
QMenuBar::item {{ color: {z['text']}; padding: 5px 9px; border-radius: 9px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {well_hi}; color: {z['text']}; }}
QToolBar {{ padding: 3px 8px; spacing: 4px; }}
QToolBar::separator {{ background: {divider}; width: 1px; margin: 6px 6px; }}
QToolButton {{ background: transparent; border: none; border-radius: 9px; padding: 3px; color: {z['text']}; }}
QToolButton:hover {{ background: transparent; }}
QToolButton:pressed, QToolButton:checked {{ background: {well_hi}; }}
QToolButton#bw_run_button {{ border-radius: 11px; padding: 4px 14px 4px 10px; }}
QStatusBar {{ color: {s['text2']}; min-height: 30px; }}
QStatusBar QLabel {{ color: {s['text2']}; padding: 0 4px; }}
QStatusBar::item {{ border: none; }}
/* lists and trees sit on the glass; rows are rounded wells */
QTreeView, QListView, QTableView, QTreeWidget, QListWidget, QTableWidget, QHeaderView,
QAbstractScrollArea, QScrollArea, QScrollArea > QWidget > QWidget, QStackedWidget, QSplitter, QTabWidget::pane {{
    background: transparent; border: none; }}
QTreeView, QListView, QTableView {{ alternate-background-color: transparent; selection-background-color: {sel_row};
    selection-color: {z['text']}; outline: 0; }}
QTreeView::item, QListView::item {{ border-radius: 8px; padding: 3px 2px; }}
QTreeView::item:hover, QListView::item:hover {{ background: {well_hi}; }}
QTreeView::item:selected, QListView::item:selected {{ background: {sel_row}; color: {z['text']}; }}
QTreeView::branch, QTreeView::branch:selected, QTreeView::branch:hover {{ background: transparent; }}
QHeaderView::section {{ background: transparent; color: {s['text3']}; border: none;
    border-bottom: 1px solid {divider}; padding: 4px 8px; font-weight: 600; }}
QPlainTextEdit, QTextEdit, QTextBrowser {{ background: transparent; color: {z['text']}; border: none;
    selection-background-color: {z['selection']}; }}
QLabel {{ background: transparent; }}
QTabWidget, QTabWidget > QWidget, QWidget#tab-container, BaseTabs, EditorStack, EditorSplitter, QStackedWidget,
PluginMainWidget, QSplitter {{ background: transparent; }}
QTextBrowser, QTextEdit, QListWidget#bw_problems {{ background: {well}; border: 1px solid {divider}; border-radius: 12px; }}
QPlainTextEdit {{ border: 1px solid transparent; border-radius: 12px; }}
QPlainTextEdit:focus {{ border: 1px solid {divider}; }}
/* fields: wells; focus = a ring */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit#bw_input, QDateEdit, QTimeEdit {{
    background: {well}; color: {z['text']}; border: 1px solid {rim}; border-radius: 11px; padding: 3px 10px;
    min-height: 22px; selection-background-color: {z['selection']}; }}
QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{ background: {well_hi}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPlainTextEdit#bw_input:focus {{
    border: 2px solid {focus}; padding: 2px 9px; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']};
    border-radius: 10px; padding: 4px; selection-background-color: {z['element_selected']}; }}
QCheckBox, QRadioButton {{ color: {z['text']}; background: transparent; spacing: 7px; }}
/* buttons: wells; primary = accent fill */
QPushButton {{ background: {well}; color: {z['text']}; border: 1px solid {rim}; border-radius: 11px;
    padding: 5px 16px; min-height: 20px; }}
QPushButton:hover {{ background: {well_hi}; }}
QPushButton:pressed {{ background: {well_hi}; }}
QPushButton:disabled {{ color: {z['text_disabled']}; }}
QPushButton:default, QPushButton[bw_role="accent"] {{ background: {z['accent']}; color: {z['accent_fg']};
    border: 1px solid {z['accent']}; font-weight: 600; }}
QPushButton:default:hover, QPushButton[bw_role="accent"]:hover {{ background: {z['accent_hover']}; }}
QPushButton[bw_role="chip"] {{ background: {well}; color: {s['text2']}; border: none; border-radius: 10px; }}
QPushButton[bw_role="chip"]:checked {{ background: {soft}; color: {z['accent_text']}; }}
/* tabs: text-2, the selected one on a well with an accent underline */
QTabBar {{ background: transparent; border-bottom: 1px solid transparent; }}
QTabBar::tab {{ background: transparent; color: {s['text2']}; border: none; border-radius: 9px;
    padding: 5px 12px; margin: 3px 2px; }}
QTabBar::tab:selected {{ background: {well_hi}; color: {z['text']}; border: none;
    border-bottom: 2px solid {z['accent_text']}; }}
QTabBar::tab:hover:!selected {{ background: {well}; color: {z['text']}; }}
QTabBar#bw_seg {{ background: {well}; border-radius: 11px; }}
QTabBar#bw_seg::tab, QTabBar#bw_seg::tab:first, QTabBar#bw_seg::tab:last {{ border-radius: 8px; margin: 3px;
    border: none; color: {s['text2']}; }}
QTabBar#bw_seg::tab:selected {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {rim}; }}
/* menus / tooltips: glass-strong (solid: top-level windows) */
QMenu {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']}; border-radius: 12px;
    padding: 6px; }}
QMenu::item {{ padding: 6px 28px 6px 12px; border-radius: 8px; background: transparent; }}
QMenu::item:selected {{ background: {sel_row}; color: {z['text']}; }}
QMenu::item:disabled {{ color: {z['text_disabled']}; }}
QMenu::separator {{ height: 1px; background: {z['border_variant']}; margin: 5px 8px; }}
QToolTip {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']}; border-radius: 10px;
    padding: 6px 9px; }}
QDialog {{ background: {z['panel']}; color: {z['text']}; }}
QGroupBox {{ border: 1px solid {z['border_variant']}; border-radius: 12px; margin-top: 14px; padding: 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; color: {s['text2']}; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {rgba(z['text'], .16)}; border-radius: 4px; }}
QScrollBar::handle:hover {{ background: {rgba(z['text'], .28)}; }}
QComboBox#bw_inspector_picker {{ background: {well}; border: 1px solid {rim}; border-radius: 12px; }}
QLabel#bw_selection_strip {{ background: transparent; color: {s['text3']}; border-top: 1px solid {divider}; }}
QLabel[bw_role="section"] {{ color: {s['text3']}; font-weight: 600; }}
QLabel[bw_role="muted"] {{ color: {s['text2']}; }}
QFrame[bw_role="panel_header"] {{ background: transparent; border-bottom: 1px solid {divider}; }}
"""


def smooth_dock_tabs_qss(mode: str) -> str:
    """The main window's pane tabs (Design | Code, Output | Debug ...): rounded, the current one on a well."""
    z, s = ZED[mode], SMOOTH[mode]
    return f"""
QTabBar {{ background: transparent; }}
QTabBar::tab, QTabBar::tab:first, QTabBar::tab:last, QTabBar::tab:!selected, QTabBar::tab:last:!selected,
QTabBar::tab:next-selected, QTabBar::tab:previous-selected {{ background: transparent; color: {s['text2']};
    border: none; border-radius: 9px; margin: 4px 2px; padding: 5px 14px; }}
QTabBar::tab:selected {{ background: {s['well_hi']}; color: {z['text']}; border: none;
    border-bottom: 2px solid {z['accent_text']}; border-radius: 9px; }}
QTabBar::tab:!selected:hover, QTabBar::tab:last:!selected:hover, QTabBar::tab:next-selected:hover,
QTabBar::tab:previous-selected:hover {{ background: {s['well']}; color: {z['text']}; }}
"""


def palette_qss(z: dict) -> str:
    """The Component Palette's own sheet under Smooth (tabs on wells with an accent bar, 11 px tiles)."""
    from .theme import active_theme, theme_mode
    s = SMOOTH[theme_mode(active_theme())]
    soft = rgba(z["accent"], .20)
    return (f"QToolButton#bloodwork_palette_tab {{ border-radius: 9px; padding: 4px 10px; margin: 1px;"
            f" border: none; border-bottom: 2px solid transparent; color: {s['text2']}; }}"
            f"QToolButton#bloodwork_palette_tab:checked {{ background: {s['well_hi']}; color: {z['text']};"
            f" border-bottom: 2px solid {z['accent_text']}; }}"
            f"QToolButton#bloodwork_palette_tab:hover {{ background: {s['well']}; }}"
            f"QWidget#bloodwork_palette_rule {{ background: {s['divider']}; }}"
            f"QListView#bloodwork_palette_page::item {{ border-radius: 11px; border: 1px solid transparent; }}"
            f"QListView#bloodwork_palette_page::item:hover {{ background: transparent; }}"
            f"QListView#bloodwork_palette_page::item:selected {{ background: {soft};"
            f" border: 1px solid {rgba(z['accent_text'], .55)}; color: {z['text']}; }}"
            f"QToolButton#bloodwork_palette_pointer:checked, QToolButton#bloodwork_palette_captions:checked"
            f" {{ background: {soft}; border: 1px solid {rgba(z['accent_text'], .55)}; border-radius: 9px; }}")
