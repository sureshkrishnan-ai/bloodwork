"""Build targets of a project: one project, one set of forms, several targets (Desktop, Android, Web).

Stored in the project's ``.bloodwork/settings.toml`` (see paths.settings_file; no ``[targets]``: Desktop only)::

    [targets]
    enabled = ["desktop", "android"]
    active = "android"            # the toolbar's target: what Run / Build do

    [targets.android]
    app_name = "Calculator"
    package_id = "dev.bloodcell.calculator"
    min_sdk = 28
    orientation = "portrait"      # portrait | landscape | auto
    log_tag = "cell"               # logcat tag Run on Android shows

    [targets.device]              # the phone the forms are sized for
    id = "411x846"                # a DEVICES id, or "custom"
    width = 411                   # screen in dp
    height = 846
    status_bar = 49               # dp at the top the app does not get (status bar / notch band)
    nav_bar = 48                  # dp at the bottom (navigation bar)

    [designer.preview]
    MainForm = "360x800"          # per form: "desktop" (no frame) or a phone frame, ":landscape" to turn it

The forms are shared: there are no per-target copies or overrides inside a form. A form reaches every screen
through its anchors; the designer previews it inside phone frames. Writes go through tomlkit, so comments and
order survive.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .paths import read_settings_text, write_settings_text

TARGETS: dict[str, tuple[str, str]] = {
    "desktop": ("Desktop", "A window on Linux: blood build, then the program."),
    "android": ("Android", "An APK for arm64 phones, installed on the connected phone."),
    "web": ("Web (browser)", "A wasm build for the browser: Run serves it on 127.0.0.1."),
    "ios": ("iOS", "Builds on a Mac with Xcode's iPhone SDK (BLOOD_IOS_SDK); not run from Bloodwork yet."),
}
#: Targets that build today.
AVAILABLE = ("desktop", "android", "web")
ORIENTATIONS = {"portrait": "Portrait", "landscape": "Landscape", "auto": "Follow the phone (auto-rotate)"}
MIN_SDK_LOWEST = 26
TARGET_SDK = 35

#: Designer preview frames: id -> (label, (width, height) in dp, or None for the desktop window).
FRAMES: dict[str, tuple[str, tuple[int, int] | None]] = {
    "desktop": ("No frame (the form)", None),
    "360x800": ("Phone 360 × 800 (small Android)", (360, 800)),
    "390x844": ("Phone 390 × 844 (iPhone 12-15)", (390, 844)),
    "412x915": ("Phone 412 × 915 (large Android)", (412, 915)),
    "411x846": ("Pixel 3 XL 411 × 846", (411, 846)),
}

#: Phones the forms of a mobile project are sized for : id -> (label, (width, height) in dp,
#: (status bar, navigation bar) in dp). The Pixel 3 XL bands were measured on a real phone (the
#: notch band 49 dp, the navigation bar 48 dp: its window is 411 x 749); the others are Android's usual
#: 24 dp status bar and 48 dp three-button navigation bar.
DEVICES: dict[str, tuple[str, tuple[int, int], tuple[int, int]]] = {
    "411x846": ("Pixel 3 XL 411 × 846", (411, 846), (49, 48)),
    "360x800": ("Phone 360 × 800 (small Android)", (360, 800), (24, 48)),
    "390x844": ("Phone 390 × 844 (iPhone 12-15)", (390, 844), (47, 34)),
    "412x915": ("Phone 412 × 915 (large Android)", (412, 915), (24, 48)),
}
DEFAULT_DEVICE = "411x846"

PACKAGE_ID = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


def default_package_id(package: str) -> str:
    tail = re.sub(r"[^a-z0-9]", "", package.lower()) or "app"
    if not tail[0].isalpha():
        tail = "app" + tail
    return f"dev.bloodcell.{tail}"


def default_app_name(package: str) -> str:
    return " ".join(w.capitalize() for w in re.split(r"[-_]+", package) if w) or package


def default_log_tag(package: str) -> str:
    return "".join(w.capitalize() for w in re.split(r"[-_]+", package) if w)[:23] or "BloodApp"


@dataclass
class AndroidOptions:
    app_name: str
    package_id: str
    min_sdk: int = MIN_SDK_LOWEST
    orientation: str = "portrait"
    touch: bool = True
    log_tag: str = "BloodApp"
    # A smaller APK (kept for settings files that name it).
    trim: bool = False
    # Android permissions the app needs besides INTERNET (`VIBRATE`, `POST_NOTIFICATIONS`…). Written to the
    # settings only when set.
    permissions: list[str] = field(default_factory=list)
    # A home-screen app (a launcher): Android offers it under Settings > Default apps > Home app, and it may
    # list the installed apps (Android 11+ package visibility). Written to the settings only when set.
    home: bool = False

    def errors(self) -> list[str]:
        out = []
        if not PACKAGE_ID.match(self.package_id):
            out.append("Package id: lowercase words separated by dots, like com.example.myapp.")
        if not self.app_name.strip():
            out.append("App name is empty.")
        if not (MIN_SDK_LOWEST <= int(self.min_sdk) <= TARGET_SDK):
            out.append(f"Min SDK must be {MIN_SDK_LOWEST}-{TARGET_SDK}.")
        if self.orientation not in ORIENTATIONS:
            out.append("Orientation: portrait, landscape or auto.")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,22}", self.log_tag or ""):
            out.append("Log tag: 1-23 letters, digits, _ . -, starting with a letter.")
        return out


@dataclass
class Device:
    """The phone a mobile project's forms are sized for ([targets.device])."""
    id: str = DEFAULT_DEVICE
    width: int = 411
    height: int = 846
    status_bar: int = 49
    nav_bar: int = 48

    @classmethod
    def preset(cls, did: str) -> "Device":
        label, (w, h), (top, bottom) = DEVICES.get(did, DEVICES[DEFAULT_DEVICE])
        return cls(did if did in DEVICES else DEFAULT_DEVICE, w, h, top, bottom)

    @property
    def label(self) -> str:
        if self.id in DEVICES and (self.width, self.height) == DEVICES[self.id][1]:
            return DEVICES[self.id][0]
        return f"Custom {self.width} × {self.height}"

    def content_size(self) -> tuple[int, int]:
        """What the app's window gets: the screen less the status and navigation bars."""
        return int(self.width), max(48, int(self.height) - int(self.status_bar) - int(self.nav_bar))

    def errors(self) -> list[str]:
        out = []
        if not (200 <= int(self.width) <= 2000 and 300 <= int(self.height) <= 3000):
            out.append("Device size: 200-2000 × 300-3000 dp.")
        if int(self.status_bar) < 0 or int(self.nav_bar) < 0 or self.content_size()[1] < 200:
            out.append("Status and navigation bars leave too little of the screen.")
        return out


@dataclass
class TargetConfig:
    enabled: list[str] = field(default_factory=lambda: ["desktop"])
    active: str = "desktop"
    android: AndroidOptions | None = None
    previews: dict[str, str] = field(default_factory=dict)
    #: Set for projects with Android ; None: a desktop project.
    device: Device | None = None

    def has(self, target: str) -> bool:
        return target in self.enabled


def _package(root: Path) -> str:
    from .project import blood_package_name
    return blood_package_name(root)


def from_data(data: dict, package: str) -> TargetConfig:
    """The project's targets from its parsed settings (defaults filled in)."""
    t = data.get("targets", {}) if isinstance(data.get("targets"), dict) else {}
    enabled = [x for x in t.get("enabled", ["desktop"]) if x in AVAILABLE] or ["desktop"]
    active = t.get("active") if t.get("active") in enabled else enabled[0]
    a = t.get("android", {}) if isinstance(t.get("android"), dict) else {}
    android = AndroidOptions(
        app_name=str(a.get("app_name") or default_app_name(package)),
        package_id=str(a.get("package_id") or default_package_id(package)),
        min_sdk=int(a.get("min_sdk", MIN_SDK_LOWEST)),
        orientation=str(a.get("orientation", "portrait")),
        touch=bool(a.get("touch", True)),
        log_tag=str(a.get("log_tag") or default_log_tag(package)),
        trim=bool(a.get("trim_features", False)),
        permissions=[str(p) for p in a.get("permissions", []) if str(p).strip()] if isinstance(a.get("permissions"), list) else [],
        home=bool(a.get("home", False)),
    )
    prev = data.get("designer", {}).get("preview", {})
    previews = {k: str(v) for k, v in prev.items()} if isinstance(prev, dict) else {}
    d = t.get("device") if isinstance(t.get("device"), dict) else None
    device = None
    if d is not None or "android" in enabled:
        d = d or {}
        base = Device.preset(str(d.get("id", DEFAULT_DEVICE)))
        try:
            device = Device(str(d.get("id", base.id)), int(d.get("width", base.width)), int(d.get("height", base.height)),
                            int(d.get("status_bar", base.status_bar)), int(d.get("nav_bar", base.nav_bar)))
        except (TypeError, ValueError):
            device = base
    return TargetConfig(enabled, active, android, previews, device)


def load(root: str | Path) -> TargetConfig:
    root = Path(root)
    data = tomllib.loads(read_settings_text(root))
    return from_data(data, _package(root))


def _doc(root: Path):
    import tomlkit
    return tomlkit.parse(read_settings_text(root))


def _write(root: Path, doc) -> None:
    import tomlkit
    write_settings_text(root, tomlkit.dumps(doc))


def _table(parent, key: str):
    import tomlkit
    if key not in parent or not hasattr(parent[key], "keys"):
        parent[key] = tomlkit.table()
    return parent[key]


def save(root: str | Path, cfg: TargetConfig) -> None:
    """Writes ``[targets]`` (+ ``[targets.android]`` when Android is on or was set before)."""
    import tomlkit
    root = Path(root)
    doc = _doc(root)
    t = _table(doc, "targets")
    import json
    t["enabled"] = tomlkit.array(json.dumps([x for x in cfg.enabled if x in AVAILABLE] or ["desktop"]))
    t["active"] = cfg.active if cfg.active in cfg.enabled else cfg.enabled[0]
    if cfg.android is not None and ("android" in cfg.enabled or "android" in t):
        a = _table(t, "android")
        a["app_name"] = cfg.android.app_name
        a["package_id"] = cfg.android.package_id
        a["min_sdk"] = int(cfg.android.min_sdk)
        a["orientation"] = cfg.android.orientation
        a["touch"] = bool(cfg.android.touch)
        a["log_tag"] = cfg.android.log_tag
        if cfg.android.trim or "trim_features" in a:
            a["trim_features"] = bool(cfg.android.trim)
        if cfg.android.permissions or "permissions" in a:
            a["permissions"] = list(cfg.android.permissions)
        if cfg.android.home or "home" in a:
            a["home"] = bool(cfg.android.home)
    if cfg.device is not None and ("android" in cfg.enabled or "device" in t):
        d = _table(t, "device")
        d["id"] = cfg.device.id
        d["width"] = int(cfg.device.width)
        d["height"] = int(cfg.device.height)
        d["status_bar"] = int(cfg.device.status_bar)
        d["nav_bar"] = int(cfg.device.nav_bar)
    _write(root, doc)


def set_active(root: str | Path, target: str) -> None:
    root = Path(root)
    cfg = load(root)
    if target in cfg.enabled and target != cfg.active:
        doc = _doc(root)
        _table(doc, "targets")["active"] = target
        _write(root, doc)


def set_preview(root: str | Path, form: str, frame: str) -> None:
    """``[designer.preview] <form> = <frame>`` ("desktop" removes the entry)."""
    root = Path(root)
    doc = _doc(root)
    d = _table(doc, "designer")
    p = _table(d, "preview")
    if frame in ("", "desktop"):
        if form in p:
            del p[form]
        if not p:
            del d["preview"]
    else:
        p[form] = frame
    _write(root, doc)


def set_touch(root: str | Path, on: bool) -> None:
    root = Path(root)
    cfg = load(root)
    cfg.android.touch = bool(on)
    doc = _doc(root)
    a = _table(_table(doc, "targets"), "android")
    for k, v in (("app_name", cfg.android.app_name), ("package_id", cfg.android.package_id)):
        if k not in a:
            a[k] = v
    a["touch"] = bool(on)
    _write(root, doc)


def is_mobile(cfg: TargetConfig | None) -> bool:
    """A project with the Android target: its forms are phone-sized and shown without a frame."""
    return cfg is not None and "android" in cfg.enabled


def device_of(cfg: TargetConfig | None) -> Device | None:
    if not is_mobile(cfg):
        return None
    return cfg.device or Device.preset(DEFAULT_DEVICE)


def parse_frame(value: str | None) -> tuple[str, bool]:
    """``"412x915:landscape"`` -> ("412x915", True); unknown -> ("desktop", False)."""
    frame, _, turn = (value or "desktop").partition(":")
    if frame not in FRAMES:
        frame = "desktop"
    return frame, turn == "landscape"


def frame_value(frame: str, landscape: bool) -> str:
    return frame + (":landscape" if landscape and frame != "desktop" else "")


def frame_size(frame: str, landscape: bool) -> tuple[int, int] | None:
    s = FRAMES.get(frame, ("", None))[1]
    if s is None:
        return None
    return (s[1], s[0]) if landscape else s
