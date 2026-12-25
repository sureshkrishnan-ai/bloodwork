"""Tools > Options: theme and fonts (persisted in Bloodwork's config folder)."""

from __future__ import annotations

from qtpy.QtGui import QFont
from qtpy.QtWidgets import (QApplication, QComboBox, QDialog, QCheckBox, QDialogButtonBox, QDoubleSpinBox, QFontComboBox,
                            QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QTabWidget,
                            QVBoxLayout, QWidget)

AI_PROVIDERS = [("Local (llama.cpp) — offline, 127.0.0.1", "local"), ("Anthropic API (cloud)", "anthropic"),
                ("OpenAI-compatible API (OpenAI, OpenRouter, Gemini, Groq, Ollama…)", "openai")]
#: name -> base URL of its OpenAI-compatible endpoint ("Custom": type your own)
OPENAI_PRESETS = [("OpenAI", "https://api.openai.com/v1"), ("OpenRouter", "https://openrouter.ai/api/v1"),
                  ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai"),
                  ("Groq", "https://api.groq.com/openai/v1"), ("DeepSeek", "https://api.deepseek.com/v1"),
                  ("Mistral", "https://api.mistral.ai/v1"), ("Ollama (this machine)", "http://127.0.0.1:11434/v1"),
                  ("Custom", "")]
CLOUD_MODELS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]

#: every IDE theme (label, id): the developer looks first (Bloodwork Dark is the default), Smooth last
from .theme import THEME_LIST as _THEME_LIST  # noqa: E402

THEMES = [(label, tid) for tid, label, _mode, _fam in _THEME_LIST]


def current_settings(CONF) -> dict:  # noqa: N803
    return {
        "theme": CONF.get("bloodwork", "ide_theme", "") or "bloodwork_dark",
        "follow": bool(CONF.get("bloodwork", "ide_theme_follow_system", False)),
        "accent": CONF.get("bloodwork", "ide_accent", "") or "",
        "reduce_motion": bool(CONF.get("bloodwork", "reduce_motion", False)),
        "form_theme": CONF.get("bloodwork", "new_form_theme", "light"),
        "ui_font": CONF.get("appearance", "app_font/family", "") or QApplication.font().family(),
        "ui_font_size": int(CONF.get("appearance", "app_font/size", 10)),
        "editor_font": CONF.get("appearance", "font/family", "Monospace"),
        "editor_font_size": int(float(CONF.get("appearance", "font/size", 9))),
        "palette_names": bool(CONF.get("bloodwork", "palette_show_names", False)),
        "palette_classic": bool(CONF.get("bloodwork", "palette_show_classic", False)),
        "problems_on_error": bool(CONF.get("bloodwork", "open_problems_on_error", True)),
    }


def apply_settings(CONF, new: dict, plugins=()) -> list[str]:  # noqa: N803
    """Persist ``new``; apply what can be applied live. Returns what needs a restart."""
    old = current_settings(CONF)
    restart = []
    if isinstance(old["editor_font"], list):
        old["editor_font"] = old["editor_font"][0]
    if bool(new.get("problems_on_error", old["problems_on_error"])) != old["problems_on_error"]:
        CONF.set("bloodwork", "open_problems_on_error", bool(new["problems_on_error"]))
    if new.get("form_theme", old["form_theme"]) != old["form_theme"]:
        CONF.set("bloodwork", "new_form_theme", new["form_theme"])
    if bool(new.get("palette_names", old["palette_names"])) != old["palette_names"]:
        CONF.set("bloodwork", "palette_show_names", bool(new["palette_names"]))
        for p in plugins:   # the Component Palette switches at once
            w = getattr(p, "widget", None)
            if getattr(p, "NAME", "") == "bw_palette" and hasattr(w, "set_show_names"):
                w.set_show_names(bool(new["palette_names"]))
    if bool(new.get("palette_classic", old["palette_classic"])) != old["palette_classic"]:
        CONF.set("bloodwork", "palette_show_classic", bool(new["palette_classic"]))
        for p in plugins:   # the Component Palette re-lists its pages at once
            w = getattr(p, "widget", None)
            if getattr(p, "NAME", "") == "bw_palette" and hasattr(w, "set_show_classic"):
                w.set_show_classic(bool(new["palette_classic"]))
    if any(new.get(k, old[k]) != old[k] for k in ("theme", "follow", "accent", "reduce_motion")):
        from .theme_switch import save_choice
        if save_choice(CONF, **{k: new.get(k, old[k]) for k in ("theme", "follow", "accent", "reduce_motion")}):
            restart.append("theme")
    if (new["editor_font"], new["editor_font_size"]) != (old["editor_font"], old["editor_font_size"]):
        from spyder.config import gui
        gui.set_font(QFont(new["editor_font"], new["editor_font_size"]), "appearance", "font")
        CONF.set("appearance", "font/size", int(new["editor_font_size"]))
        gui.FONT_CACHE.clear()
        for p in plugins:
            try:
                p.update_font()
            except Exception:
                pass
    if (new["ui_font"], new["ui_font_size"]) != (old["ui_font"], old["ui_font_size"]):
        CONF.set("appearance", "use_system_font", False)
        CONF.set("appearance", "app_font/family", new["ui_font"])
        CONF.set("appearance", "app_font/size", int(new["ui_font_size"]))
        QApplication.setFont(QFont(new["ui_font"], new["ui_font_size"]))
        restart.append("interface font (partly applied now)")
    return restart


class SettingsDialog(QDialog):
    def __init__(self, CONF, parent=None, tab: str = "General"):  # noqa: N803
        super().__init__(parent)
        self.setWindowTitle("Bloodwork Settings")
        self.setObjectName("bw_settings")
        s = current_settings(CONF)
        outer = QVBoxLayout(self)
        self.tabs = QTabWidget()
        general = QWidget()
        lay = QVBoxLayout(general)
        form = QFormLayout()
        from .theme import ACCENT_CHOICES
        self.theme = QComboBox()
        self.theme.setObjectName("bw_theme_combo")
        for label, key in THEMES:
            self.theme.addItem(label, key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(s["theme"])))
        self.follow = QCheckBox("Follow the system light/dark (same family)")
        self.follow.setChecked(s["follow"])
        self.accent = QComboBox()
        self.accent.setObjectName("bw_accent_combo")
        for label, key in ACCENT_CHOICES:
            self.accent.addItem(label + (" (Smooth: blue)" if not key else ""), key)
        self.accent.setCurrentIndex(max(0, self.accent.findData(s["accent"])))
        self.reduce_motion = QCheckBox("Reduce motion (no hover fades or sliding notifications)")
        self.reduce_motion.setChecked(s["reduce_motion"])
        self.form_theme = QComboBox()
        self.form_theme.addItem("Light", "light")
        self.form_theme.addItem("Dark", "dark")
        self.form_theme.setCurrentIndex(0 if s["form_theme"] == "light" else 1)
        self.ui_font = QFontComboBox()
        self.ui_font.setCurrentFont(QFont(s["ui_font"]))
        self.ui_size = QSpinBox()
        self.ui_size.setRange(7, 24)
        self.ui_size.setValue(s["ui_font_size"])
        self.ed_font = QFontComboBox()
        self.ed_font.setFontFilters(QFontComboBox.MonospacedFonts)
        fam = s["editor_font"][0] if isinstance(s["editor_font"], list) else s["editor_font"]
        self.ed_font.setCurrentFont(QFont(fam))
        self.ed_size = QSpinBox()
        self.ed_size.setRange(6, 40)
        self.ed_size.setValue(s["editor_font_size"])
        form.addRow("Theme", self.theme)
        form.addRow("", self.follow)
        form.addRow("Accent colour", self.accent)
        form.addRow("Motion", self.reduce_motion)
        self.form_theme.hide()   # forms take their own theme (Inspector: theme)
        form.addRow("Interface font", self.ui_font)
        form.addRow("Interface font size", self.ui_size)
        form.addRow("Editor font", self.ed_font)
        form.addRow("Editor font size", self.ed_size)
        self.palette_names = QCheckBox("Show control names next to the icons (for beginners)")
        self.palette_names.setChecked(s["palette_names"])
        form.addRow("Component Palette", self.palette_names)
        self.palette_classic = QCheckBox("Show classic controls")
        self.palette_classic.setToolTip("Lists classic controls for placing.")
        self.palette_classic.setChecked(s["palette_classic"])
        self.palette_classic.hide()     # no classic control pages in Bloodwork's palette
        self.problems_on_error = QCheckBox("Open Problems when a build fails")
        self.problems_on_error.setToolTip("The Output / Problems panel stays hidden while you work; a failed build "
                                          "opens it (View › Panels and Ctrl+Shift+U open it any time).")
        self.problems_on_error.setChecked(s["problems_on_error"])
        form.addRow("Panels", self.problems_on_error)
        lay.addLayout(form)
        note = QLabel("Editor font changes apply immediately (Ctrl+= / Ctrl+- / Ctrl+0 zoom the editor). "
                      "A theme or accent change asks to restart the IDE (View › Theme and the status bar's Theme item switch "
                      "it too); forms keep their own theme (Inspector: theme). The editor has no line-height "
                      "setting.")
        note.setWordWrap(True)
        note.setProperty("bw_role", "muted")
        lay.addWidget(note)
        lay.addStretch(1)
        self.tabs.addTab(general, "General")
        self.tabs.setCurrentIndex(0)
        outer.addWidget(self.tabs)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)
        self.resize(640, 720)

    def values(self) -> dict:
        return {"theme": self.theme.currentData(), "follow": self.follow.isChecked(),
                "accent": self.accent.currentData(), "reduce_motion": self.reduce_motion.isChecked(),
                "form_theme": self.form_theme.currentData(),
                "ui_font": self.ui_font.currentFont().family(),
                "ui_font_size": self.ui_size.value(), "editor_font": self.ed_font.currentFont().family(),
                "editor_font_size": self.ed_size.value(), "palette_names": self.palette_names.isChecked(),
                "palette_classic": self.palette_classic.isChecked(),
                "problems_on_error": self.problems_on_error.isChecked()}
