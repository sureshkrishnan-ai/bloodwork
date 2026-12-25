"""Project > Project Options (Delphi's Shift+Ctrl+F11): Application (title, icon, id, main form), Version info,
Run (parameters, working folder, environment) and Targets (Desktop / Android / Web and the Android settings).

One project, several targets: the toolbar's target box picks which one Run (F9) and Build (Ctrl+F9) use.
A Blood package keeps these IDE-only settings in ``.bloodwork/settings.toml`` (paths.settings_file); the
version is the one in ``package.blood``.
"""

from __future__ import annotations

from pathlib import Path

from qtpy.QtCore import Qt
from qtpy.QtGui import QPixmap
from qtpy.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGroupBox,
                            QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSpinBox, QTabWidget,
                            QVBoxLayout, QWidget)

from . import app_settings as A
from . import targets as T
from .paths import is_blood_package


class ProjectOptionsDialog(QDialog):
    def __init__(self, parent, root: str | Path):
        super().__init__(parent)
        self.root = Path(root)
        self.blood = is_blood_package(self.root)
        self.setWindowTitle("Project Options")
        self.setObjectName("bw_project_options")
        self.cfg = T.load(self.root)
        self.app = A.load(self.root)
        outer = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("bw_options_tabs")
        outer.addWidget(self.tabs)
        self._application_page()
        self._version_page()
        self._run_page()
        page = QWidget()
        lay = QVBoxLayout(page)
        self.tabs.addTab(page, "Targets")

        box = QGroupBox("Targets")
        box.setObjectName("bw_targets_box")
        tl = QVBoxLayout(box)
        self.checks: dict[str, QCheckBox] = {}
        for tid, (label, desc) in T.TARGETS.items():
            cb = QCheckBox(label)
            cb.setObjectName(f"bw_target_{tid}")
            cb.setToolTip(desc)
            cb.setChecked(tid in self.cfg.enabled)
            if tid not in T.AVAILABLE:
                cb.setEnabled(False)
                cb.setText(f"{label}  (builds on a Mac; not run from Bloodwork yet)")
            self.checks[tid] = cb
            tl.addWidget(cb)
            note = QLabel(desc)
            note.setProperty("bw_role", "muted")
            note.setContentsMargins(24, 0, 0, 4)
            note.setWordWrap(True)
            tl.addWidget(note)
        lay.addWidget(box)

        a = self.cfg.android
        self.android_box = QGroupBox("Android")
        self.android_box.setObjectName("bw_android_box")
        form = QFormLayout(self.android_box)
        self.app_name = QLineEdit(a.app_name)
        self.app_name.setObjectName("bw_android_app_name")
        form.addRow("App name", self.app_name)
        self.package_id = QLineEdit(a.package_id)
        self.package_id.setObjectName("bw_android_package_id")
        self.package_id.setPlaceholderText("dev.bloodcell.myapp")
        form.addRow("Package id", self.package_id)
        self.min_sdk = QSpinBox()
        self.min_sdk.setObjectName("bw_android_min_sdk")
        self.min_sdk.setRange(T.MIN_SDK_LOWEST, T.TARGET_SDK)
        self.min_sdk.setValue(int(a.min_sdk))
        self.min_sdk.setToolTip(f"Lowest Android API level the app installs on ({T.MIN_SDK_LOWEST} = Android 8.0). "
                                f"Built against API {T.TARGET_SDK}.")
        form.addRow("Min SDK", self.min_sdk)
        self.orientation = QComboBox()
        self.orientation.setObjectName("bw_android_orientation")
        for k, v in T.ORIENTATIONS.items():
            self.orientation.addItem(v, k)
        self.orientation.setCurrentIndex(list(T.ORIENTATIONS).index(a.orientation)
                                         if a.orientation in T.ORIENTATIONS else 0)
        form.addRow("Orientation", self.orientation)
        self.touch = QCheckBox("Touch density (bigger touch targets)")
        self.touch.setObjectName("bw_android_touch")
        self.touch.setChecked(bool(a.touch))
        self.log_tag = QLineEdit(a.log_tag)
        self.log_tag.setObjectName("bw_android_log_tag")
        self.log_tag.setToolTip("logcat tag of the app's log (Run on Android shows it)")
        form.addRow("Log tag", self.log_tag)
        self.trim = QCheckBox("Smaller APK")
        self.trim.setObjectName("bw_android_trim")
        self.trim.setChecked(bool(getattr(a, "trim", False)))
        # Stage F1: the phone the forms are sized for.
        dev = self.cfg.device or T.Device.preset(T.DEFAULT_DEVICE)
        self.device_box = QGroupBox("Device (form size)")
        self.device_box.setObjectName("bw_device_box")
        dl = QFormLayout(self.device_box)
        self.device = QComboBox()
        self.device.setObjectName("bw_device")
        for did, (label, _, _) in T.DEVICES.items():
            self.device.addItem(label, did)
        self.device.addItem("Custom…", "custom")
        self.device.setToolTip("The phone the forms are designed for: the main form is its screen less the status "
                               "and navigation bars, pages fill the PageHost, sheets are as wide as the screen. "
                               "Changing it resizes the forms (asks first; one undo step per form).")
        dl.addRow("Device", self.device)
        self.dev_w, self.dev_h = QSpinBox(), QSpinBox()
        self.dev_top, self.dev_bottom = QSpinBox(), QSpinBox()
        for sp, name, lo, hi in ((self.dev_w, "bw_device_width", 200, 2000), (self.dev_h, "bw_device_height", 300, 3000),
                                 (self.dev_top, "bw_device_status_bar", 0, 200),
                                 (self.dev_bottom, "bw_device_nav_bar", 0, 200)):
            sp.setObjectName(name)
            sp.setRange(lo, hi)
            sp.setSuffix(" dp")
        self.dev_w.setValue(int(dev.width))
        self.dev_h.setValue(int(dev.height))
        self.dev_top.setValue(int(dev.status_bar))
        self.dev_bottom.setValue(int(dev.nav_bar))
        dl.addRow("Screen width", self.dev_w)
        dl.addRow("Screen height", self.dev_h)
        dl.addRow("Status bar", self.dev_top)
        dl.addRow("Navigation bar", self.dev_bottom)
        self.content = QLabel("")
        self.content.setObjectName("bw_device_content")
        self.content.setProperty("bw_role", "muted")
        dl.addRow("Forms get", self.content)
        i = self.device.findData(dev.id if dev.id in T.DEVICES else "custom")
        self.device.setCurrentIndex(max(0, i))
        self.device.activated.connect(self._preset)
        for sp in (self.dev_w, self.dev_h, self.dev_top, self.dev_bottom):
            sp.valueChanged.connect(self._dev_changed)
        self._dev_changed()

        sign = QLabel("Signing: a debug key (made on first build). Release signing with your own key is not in "
                      "Bloodwork yet; your keys stay with you.")
        sign.setWordWrap(True)
        sign.setProperty("bw_role", "muted")
        sign.setContentsMargins(4, 0, 4, 0)
        lay.addWidget(self.android_box)
        lay.addWidget(self.device_box)
        lay.addWidget(sign)

        self.error = QLabel("")
        self.error.setObjectName("bw_options_error")
        self.error.setStyleSheet("color: #e06c75;")
        self.error.setWordWrap(True)
        outer.addWidget(self.error)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.save)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)
        self.checks["android"].toggled.connect(self._sync)
        self._sync()
        self.setMinimumWidth(580)
        self.adjustSize()

    # ------------------------------------------------------------------ Application, Version info, Run
    def _line(self, form: QFormLayout, label: str, value: str, name: str, tip: str = "", placeholder: str = "") -> QLineEdit:
        e = QLineEdit(value)
        e.setObjectName(f"bw_app_{name}")
        e.setToolTip(tip)
        e.setPlaceholderText(placeholder)
        form.addRow(label, e)
        return e

    def _application_page(self) -> None:
        a = self.app
        page = QWidget()
        form = QFormLayout(page)
        self.app_title = self._line(form, "Title", a.title, "title", "The application's name: task bar, menus, About box",
                                    self.root.name)
        row = QHBoxLayout()
        self.app_icon = QLineEdit(a.icon)
        self.app_icon.setObjectName("bw_app_icon")
        self.app_icon.setPlaceholderText("a PNG or SVG in the project, e.g. assets/icon.png")
        self.app_icon.setToolTip("The window icon and the packages' icon")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse_icon)
        self.icon_preview = QLabel()
        self.icon_preview.setFixedSize(48, 48)
        self.icon_preview.setAlignment(Qt.AlignCenter)
        row.addWidget(self.icon_preview)
        row.addWidget(self.app_icon, 1)
        row.addWidget(browse)
        form.addRow("Icon", row)
        self.app_icon.textChanged.connect(self._show_icon)
        self._show_icon()
        self.app_id = self._line(form, "Application id", a.app_id, "app_id",
                                 "Reverse domain: the desktop file, the window's app id, the macOS bundle id, the "
                                 "Android package (when its own is empty)", T.default_package_id(self.root.name))
        self.main_form = QComboBox()
        self.main_form.setObjectName("bw_app_main_form")
        from .project import find_project
        proj = find_project(self.root)
        forms = [n for n, _ in proj.forms()] if proj else []
        self.main_form.addItems(forms)
        if proj and proj.main_form in forms:
            self.main_form.setCurrentIndex(forms.index(proj.main_form))
        self.main_form.setToolTip("The form the application opens with (Delphi's main form)")
        if self.blood:
            # A Blood program opens the form its `main` runs (`<form>_run()`): the code decides, not a setting.
            self.main_form.setEnabled(False)
            self.main_form.setToolTip("The form `main` opens with <form>_run(); change it in the code")
        form.addRow("Main form", self.main_form)
        self.app_categories = QComboBox()
        self.app_categories.setObjectName("bw_app_categories")
        self.app_categories.setEditable(True)
        self.app_categories.addItems([c + ";" for c in A.CATEGORIES])
        self.app_categories.setCurrentText(a.categories)
        self.app_categories.setToolTip("Where desktop menus list it (freedesktop categories, ; separated)")
        form.addRow("Menu category", self.app_categories)
        self.app_homepage = self._line(form, "Home page", a.homepage, "homepage", "", "https://")
        self.app_license = self._line(form, "Licence", a.license, "license", "SPDX id: MIT, Apache-2.0, GPL-3.0-only…")
        self.tabs.addTab(page, "Application")

    def _version_page(self) -> None:
        a = self.app
        page = QWidget()
        form = QFormLayout(page)
        row = QHBoxLayout()
        self.ver = []
        for label, value, name in (("Major", a.major, "major"), ("Minor", a.minor, "minor"),
                                   ("Release", a.release, "release"), ("Build", a.build, "build")):
            sp = QSpinBox()
            sp.setObjectName(f"bw_app_{name}")
            sp.setRange(0, 65535)
            sp.setValue(int(value))
            row.addWidget(QLabel(label))
            row.addWidget(sp)
            self.ver.append(sp)
        form.addRow("Version", row)
        self.auto_inc = QCheckBox("Increase the build number on every Package")
        self.auto_inc.setObjectName("bw_app_auto_increment")
        self.auto_inc.setChecked(a.auto_increment)
        form.addRow("", self.auto_inc)
        note = QLabel("Major.Minor.Release is the version in package.blood; the build number goes into the "
                      "Windows file version and the Android version code.")
        note.setWordWrap(True)
        note.setProperty("bw_role", "muted")
        form.addRow("", note)
        self.v_fields = {}
        for k, label, tip in (("company", "Company", "Publisher: the Windows installer, About box"),
                              ("product_name", "Product name", "Empty: the title"),
                              ("description", "File description", "One line: package summaries, the .exe"),
                              ("copyright", "Copyright", "e.g. © 2026 Example Ltd"),
                              ("trademarks", "Trademarks", ""),
                              ("maintainer", "Maintainer", "Name <e-mail>: the .deb and Arch packages"),
                              ("comments", "Comments", "")):
            self.v_fields[k] = self._line(form, label, getattr(a, k), k, tip)
        self.tabs.addTab(page, "Version info")

    def _run_page(self) -> None:
        import shlex
        a = self.app
        page = QWidget()
        form = QFormLayout(page)
        self.run_params = self._line(form, "Parameters", shlex.join(a.args), "params",
                                     "Command-line arguments Run (F9) passes, as you would type them", "--verbose data.db")
        self.run_dir = self._line(form, "Working folder", a.working_dir, "working_dir",
                                  "Where the app runs; relative to the project. Empty: the project folder", "e.g. . or data")
        self.run_env = QPlainTextEdit("\n".join(f"{k}={v}" for k, v in a.env.items()))
        self.run_env.setObjectName("bw_app_env")
        self.run_env.setPlaceholderText("NAME=value, one per line")
        self.run_env.setToolTip("Environment variables Run (F9) and Debug (F5) add")
        self.run_env.setFixedHeight(90)
        form.addRow("Environment", self.run_env)
        self.tabs.addTab(page, "Run")

    def _browse_icon(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Application icon", str(self.root), "Images (*.png *.svg);;All files (*)")
        if f:
            p = Path(f)
            try:
                self.app_icon.setText(str(p.relative_to(self.root)))
            except ValueError:
                self.app_icon.setText(str(p))

    def _show_icon(self, *_):
        p = Path(self.app_icon.text().strip())
        p = p if p.is_absolute() else self.root / p
        pm = QPixmap(str(p)) if self.app_icon.text().strip() and p.is_file() else QPixmap()
        self.icon_preview.setPixmap(pm.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation) if not pm.isNull() else pm)
        self.icon_preview.setText("" if not pm.isNull() else "no icon")

    def app_values(self) -> A.AppSettings:
        import shlex
        s = A.AppSettings()
        s.title, s.icon, s.app_id = self.app_title.text().strip(), self.app_icon.text().strip(), self.app_id.text().strip()
        s.categories = self.app_categories.currentText().strip() or "Utility;"
        s.homepage, s.license = self.app_homepage.text().strip(), self.app_license.text().strip() or "MIT"
        s.major, s.minor, s.release, s.build = (sp.value() for sp in self.ver)
        s.auto_increment = self.auto_inc.isChecked()
        for k, e in self.v_fields.items():
            setattr(s, k, e.text().strip())
        try:
            s.args = shlex.split(self.run_params.text())
        except ValueError:
            s.args = self.run_params.text().split()
        s.working_dir = self.run_dir.text().strip()
        s.env = {}
        for line in self.run_env.toPlainText().splitlines():
            if line.strip() and "=" in line:
                k, v = line.split("=", 1)
                s.env[k.strip()] = v.strip()
            elif line.strip():
                s.env[line.strip()] = ""
        return s

    def _sync(self, *_):
        self.android_box.setEnabled(self.checks["android"].isChecked())
        self.device_box.setEnabled(self.checks["android"].isChecked())

    def _preset(self, *_):
        did = self.device.currentData()
        if did in T.DEVICES:
            d = T.Device.preset(did)
            for sp, v in ((self.dev_w, d.width), (self.dev_h, d.height), (self.dev_top, d.status_bar),
                          (self.dev_bottom, d.nav_bar)):
                sp.blockSignals(True)
                sp.setValue(int(v))
                sp.blockSignals(False)
        self._dev_changed()

    def device_values(self) -> T.Device:
        did = self.device.currentData()
        d = T.Device(did, self.dev_w.value(), self.dev_h.value(), self.dev_top.value(), self.dev_bottom.value())
        if did in T.DEVICES and (d.width, d.height) != T.DEVICES[did][1]:
            d.id = "custom"
        return d

    def _dev_changed(self, *_):
        d = self.device_values()
        if d.id == "custom" and self.device.currentData() != "custom":
            self.device.blockSignals(True)
            self.device.setCurrentIndex(self.device.findData("custom"))
            self.device.blockSignals(False)
        cw, ch = d.content_size()
        self.content.setText(f"{cw} × {ch} dp; sheets {cw} wide")

    def values(self) -> T.TargetConfig:
        enabled = [t for t in T.AVAILABLE if self.checks[t].isChecked()]
        android = T.AndroidOptions(
            app_name=self.app_name.text().strip(), package_id=self.package_id.text().strip(),
            min_sdk=self.min_sdk.value(), orientation=self.orientation.currentData(),
            touch=self.touch.isChecked(), log_tag=self.log_tag.text().strip(),
            trim=self.trim.isChecked())
        active = self.cfg.active if self.cfg.active in enabled else (enabled[0] if enabled else "desktop")
        return T.TargetConfig(enabled, active, android, self.cfg.previews, self.device_values())

    def save(self) -> bool:
        v = self.values()
        app = self.app_values()
        if app.errors():
            self.error.setText(" ".join(app.errors()))
            return False
        if not v.enabled:
            self.error.setText("Pick at least one target.")
            return False
        errs = (v.android.errors() + v.device.errors()) if "android" in v.enabled else []
        if errs:
            self.error.setText(" ".join(errs))
            return False
        T.save(self.root, v)
        A.save(self.root, app)
        self._save_main_form()
        self.saved = v
        self.saved_app = app
        self.accept()
        return True

    def _save_main_form(self) -> None:
        """A Blood program opens the form its ``main`` runs: nothing to save."""
        return
