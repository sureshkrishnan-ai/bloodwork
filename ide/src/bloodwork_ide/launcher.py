"""``bloodwork`` console script: Spyder, rebranded and configured as the Bloodwork IDE.

    bloodwork [PROJECT_DIR | FORM.form | FORM.tui | FILE.blood] [--light | --dark | --system-theme]
              [--reset-layout] [--reset] [--install-desktop] [-- extra spyder options]
    bloodwork <agent tool> …     (no IDE: index, controls, form, check, test, journal, mcp…; see agent_cli.py)

Bloodwork keeps its own configuration directory (``$XDG_CONFIG_HOME/bloodwork``), so a normal Spyder
installation and its settings are untouched.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path


def conf_dir() -> Path:
    base = os.environ.get("BLOODWORK_CONFDIR") or os.environ.get("BLOODWORK_STUDIO_CONFDIR")
    if base:
        return Path(base)
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Bloodwork"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Bloodwork"
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "bloodwork"


def migrate_conf_dir(cdir: Path) -> None:
    """Earlier builds kept their settings in ``~/.config/bloodwork-studio``: copied once into the new folder."""
    old = cdir.with_name("bloodwork-studio")
    if cdir.name != "bloodwork" or not old.is_dir() or (cdir / "config").exists():
        return
    try:      # the folder may already hold an env file (install.sh): copy around it
        shutil.copytree(old, cdir, symlinks=True, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("fontconfig-cache", "fonts.conf"))
    except OSError:
        pass


# Spyder shortcuts that clash with the Delphi / Lazarus keys Bloodwork takes over.
SHORTCUT_OVERRIDES = {
    # Delphi-like run & debug keys (Bloodwork's own actions own F9, F5, Ctrl+F5, F12, Shift+F12)
    "editor/run selection and advance": "",            # F9 -> Run project
    "editor/run selection up to line": "",             # Shift+F9
    "_/run": "",                                        # F5 -> Debug project / continue
    "_/run file in debugger": "",                      # Ctrl+F5 -> Run without debugging
    "_/debug continue": "",                            # (F5 continues while debugging)
    # F10 / F11 / Shift+F11 / Shift+F5: Bloodwork's debugger (bloodwork_ide.plugins.debug) owns them
    "_/debug current line": "",
    "_/debug step into": "",
    "_/debug step return": "",
    "_/debug stop": "",
    "_/fullscreen mode": "Ctrl+Alt+F11",
    "debugger/toggle breakpoint": "F5",                # Delphi: F5 toggles a breakpoint
    "debugger/toggle conditional breakpoint": "Ctrl+F8",
    "pylint/run file in pylint": "Alt+F8",
    "profiler/run file in profiler": "Ctrl+Alt+F10",
    "_/switch to project_explorer": "",                # Ctrl+Shift+P -> command palette
}


#: Bump to re-apply the default window layout for existing users once.
LAYOUT_VERSION = 12   # 12: the mock-up's proportions (drawer closed on every start, a 96 px palette bar, designer
#                        40 % / code 32 %, 12 px editor font: migrate_fonts); 11: the Smooth mock-up layout (palette bar, Structure/Project | Design | Code | Inspector,
#                        no bottom panel); 9/10: the RAD Studio layout; 8: no Git/Agent panes, Delphi menus; 7: the palette as a top bar


def system_prefers_dark() -> bool:
    """The desktop's light/dark preference (Windows: AppsUseLightTheme, macOS:
    AppleInterfaceStyle, Linux: GNOME/GTK colour scheme). False when unknown."""
    import subprocess
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except Exception:
            return False
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True,
                                 text=True, timeout=3).stdout
            return "dark" in out.lower()
        except Exception:
            return False
    try:
        out = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                             capture_output=True, text=True, timeout=3).stdout
        if "dark" in out:
            return True
        out = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
                             capture_output=True, text=True, timeout=3).stdout
        return "dark" in out.lower()
    except Exception:
        return False


#: Spyder font sizes (points; 96 dpi: 10 pt = 13 px, 9 pt = 12 px) after the mock-up (TOKENS.md §6): UI 13 px,
#: code 12 px (the mock-up's 12.5; Spyder takes whole points)
UI_FONT_PT = 10
EDITOR_FONT_PT = 9
#: sizes earlier builds wrote at the first start: a config that still has them was never changed by the user
SHIPPED_FONT_PT = {"font/size": (11,), "app_font/size": (10,)}


def migrate_fonts(CONF) -> list[str]:  # noqa: N803
    """Once (layout 12): the mock-up's smaller fonts for a config that still has the sizes we shipped; a size the
    user picked (Tools > Options, Preferences) stays. Returns the options changed."""
    if CONF.get("bloodwork", "fonts_v12", False):
        return []
    changed = []
    for opt, want in (("font/size", EDITOR_FONT_PT), ("app_font/size", UI_FONT_PT)):
        try:
            cur = int(float(CONF.get("appearance", opt, want)))
        except (TypeError, ValueError):
            continue
        if cur != want and cur in SHIPPED_FONT_PT[opt]:
            CONF.set("appearance", opt, want)
            changed.append(opt)
    CONF.set("bloodwork", "fonts_v12", True)
    return changed


def resolve_theme(choice: str) -> str:
    if choice == "system":
        return "dark" if system_prefers_dark() else "light"
    return "dark" if choice == "dark" else "light"


def seed_config(CONF, theme: str | None, first: bool) -> str:  # noqa: N803
    """Write Bloodwork's defaults into Spyder's config. ``theme`` is a choice from the command
    line (light/dark/system) or None for the saved one. Returns the resolved theme."""
    from . import theme as zt

    # the theme (View > Theme): an id from theme.THEME_LIST; earlier versions kept dark/light/system + a "look"
    legacy = CONF.get("bloodwork", "theme_choice2", "dark")
    theme_id = CONF.get("bloodwork", "ide_theme", "") or zt.legacy_theme_id(
        legacy, CONF.get("bloodwork", "ide_look", "graphite"))
    if theme_id not in zt.theme_ids():
        theme_id = zt.DEFAULT_THEME
    follow = bool(CONF.get("bloodwork", "ide_theme_follow_system", legacy == "system"))
    if theme in ("light", "dark"):          # --light / --dark: the same family in that mode (remembered)
        theme_id, follow = zt.paired_theme(theme_id, theme), False
    elif theme == "system":
        follow = True
    CONF.set("bloodwork", "ide_theme", theme_id)
    CONF.set("bloodwork", "ide_theme_follow_system", follow)
    shown = zt.paired_theme(theme_id, resolve_theme("system")) if follow else theme_id
    theme = zt.apply_theme(shown, CONF.get("bloodwork", "ide_accent", ""), CONF.get("bloodwork", "reduce_motion", False))
    if zt.look() == "macos" and not CONF.get("bloodwork", "ide_look_font_applied", False):
        CONF.set("appearance", "use_system_font", False)
        CONF.set("appearance", "app_font/family", zt.ui_font())
        CONF.set("bloodwork", "ide_look_font_applied", True)
    CONF.set("bloodwork", "theme_choice2", "system" if follow else theme)
    CONF.set("bloodwork", "theme", theme)

    for name, scheme in zt.EDITOR_SCHEMES.items():
        for key, value in scheme.items():
            CONF.set("appearance", f"{name}/{key}", value)
    customs = list(CONF.get("appearance", "custom_names", []))
    for name in zt.EDITOR_SCHEMES:
        if name not in customs:
            customs.append(name)
    CONF.set("appearance", "custom_names", customs)
    CONF.set("appearance", "ui_theme", theme)
    CONF.set("appearance", "selected", zt.scheme_for(theme))

    for key, value in SHORTCUT_OVERRIDES.items():
        CONF.set("shortcuts", key, value)
    CONF.set("appearance", "spyder/name", "Classic")          # built-in scheme names, neutral
    CONF.set("appearance", "spyder/dark/name", "Classic Dark")
    CONF.set("editor", "show_filename_toolbar", False)   # the tab already names the file
    visible = list(CONF.get("toolbar", "last_visible_toolbars", []) or [])
    for tb in ("file_toolbar", "bw_toolbar", "bw_palette_toolbar"):
        if tb not in visible:
            visible.append(tb)
    CONF.set("toolbar", "last_visible_toolbars", visible)
    CONF.set("editor", "automatic_completions_after_chars",
             1 if os.environ.get("BLOODWORK_LSP_STOCK") else 3)   # fewer requests while typing
    CONF.set("debugger", "pdb_stop_first_line", False)   # F5 runs to the first breakpoint
    CONF.set("debugger", "pdb_ignore_lib", True)          # don't step into Qt / the stdlib
    CONF.set("statusbar", "memory_usage/enable", False)
    # `blood lsp` for .blood files (Preferences > Completion and linting > Other languages)
    try:   # only once Spyder has written the provider's config (it has a version); else at start-up
        pc = CONF.get("completions", "provider_configuration", {}) or {}
        if "version" in (pc.get("lsp") or {}):
            from .project import find_project
            proj = find_project(os.environ.get("BLOODWORK_OPEN") or CONF.get("bloodwork", "last_project", "") or None)
            from .blood_lang import lsp_config as blood_lsp_config
            CONF.set("completions", ("provider_configuration", "lsp", "values", "blood"), blood_lsp_config())
            # Spyder's "restart Spyder?" box when a language server stops: Bloodwork shows the LSP state in the
            # status bar and restarts the language server itself
            CONF.set("completions", ("provider_configuration", "lsp", "values", "show_lsp_down_warning"), False)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: could not configure the Blood language server:", exc)
    if not CONF.get("bloodwork", "hide_dot_folders_v1", False):
        # the project tree hides internal folders (.bloodwork, .agent, .git);
        # the user can turn hidden files back on in the tree's menu (remembered)
        CONF.set("project_explorer", "show_hidden", False)
        CONF.set("bloodwork", "hide_dot_folders_v1", True)

    if not first and not CONF.get("bloodwork", "graphite_v1", False):
        # 2026-10-25: Graphite replaces One Dark and brings the bundled IBM Plex Sans (once)
        CONF.set("appearance", "use_system_font", False)
        CONF.set("appearance", "app_font/family", zt.ui_font())
    CONF.set("bloodwork", "graphite_v1", True)
    if first:
        CONF.set("appearance", "font/family", zt.mono_font())
        CONF.set("appearance", "font/size", EDITOR_FONT_PT)
        CONF.set("appearance", "use_system_font", False)
        CONF.set("appearance", "app_font/family", zt.ui_font())
        CONF.set("appearance", "app_font/size", UI_FONT_PT)
        CONF.set("bloodwork", "fonts_v12", True)
        CONF.set("update_manager", "check_updates_on_startup", False)
        CONF.set("tours", "show_tour_message", False)
        CONF.set("main", "show_dpi_message", False)
        CONF.set("main", "single_instance", False)
        CONF.set("main", "show_internal_errors", True)
        CONF.set("editor", "indent_guides", True)
        CONF.set("editor", "scroll_past_end", True)
        CONF.set("editor", "edge_line", False)
        CONF.set("statusbar", "memory_usage/enable", False)
        CONF.set("toolbar", "last_visible_toolbars", ["file_toolbar", "bw_toolbar", "bw_palette_toolbar"])
        CONF.set("bloodwork", "seeded", True)
    return theme


def fontconfig_workaround(cdir: Path) -> None:
    """Use a private fontconfig cache.

    On this machine a stale per-user fontconfig cache (~/.cache/fontconfig) makes
    *every* Qt build (Qt5 and Qt6) segfault in FcCharSetHasChar as soon as text needs
    a fallback font (emoji, CJK, symbols such as the one in Spyder's debugger pane).
    We point fontconfig at a copy of the system configuration whose cache lives in
    Bloodwork's config dir. Child processes (consoles, Run) inherit it. Opt out with
    BLOODWORK_SYSTEM_FONTCONFIG=1; `fc-cache -r` rebuilds the user cache for good.
    """
    if not sys.platform.startswith("linux"):  # fontconfig is only Qt's font backend on Linux
        return
    if os.environ.get("FONTCONFIG_FILE") or os.environ.get("BLOODWORK_SYSTEM_FONTCONFIG") \
            or os.environ.get("BLOODWORK_SYSTEM_FONTCONFIG"):
        return
    system = Path("/etc/fonts/fonts.conf")
    if not system.is_file():
        return
    import re
    text = system.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<cachedir[^>]*>.*?</cachedir>", "", text, flags=re.S)
    text = re.sub(r"<include([^>]*)>\s*conf\.d\s*</include>", r"<include\1>/etc/fonts/conf.d</include>", text)
    cache = cdir / "fontconfig-cache"
    cache.mkdir(parents=True, exist_ok=True)
    text = text.replace("</fontconfig>", f"  <cachedir>{cache}</cachedir>\n</fontconfig>")
    conf = cdir / "fonts.conf"
    if not conf.exists() or conf.read_text(encoding="utf-8") != text:
        conf.write_text(text, encoding="utf-8")
    os.environ["FONTCONFIG_FILE"] = str(conf)


def bw_plugins() -> dict:
    """Bloodwork's Spyder plugins. They are handed to Spyder by the launcher only (no global
    ``spyder.plugins`` entry points), so a plain ``spyder`` never loads them."""
    from .plugins.debug import DebugPlugin
    from .plugins.designer import FormDesignerPlugin
    from .plugins.inspector import InspectorPlugin
    from .plugins.palette import PalettePlugin
    from .plugins.runner import RunnerPlugin
    from .plugins.shell import ShellPlugin
    from .plugins.structure import StructurePlugin
    from .plugins.terminal import TerminalPlugin
    from .plugins.agent import AgentPlugin
    from .plugins.git import GitPlugin
    return {c.NAME: c for c in (FormDesignerPlugin, InspectorPlugin, PalettePlugin, RunnerPlugin,
                                ShellPlugin, TerminalPlugin, DebugPlugin, AgentPlugin, GitPlugin,
                                StructurePlugin)}


def install_desktop_file(exe: str | None = None) -> Path:
    """Write ~/.local/share/applications/bloodwork.desktop (and the icon) for menus and docks. ``exe``: the
    command it starts (default: the `bloodwork` on PATH, else the one beside this Python)."""
    from .branding import asset
    share = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    for size in (16, 32, 48, 64, 128, 256):
        icon_dir = share / f"icons/hicolor/{size}x{size}/apps"
        icon_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset(f"bloodwork-{size}.png"), icon_dir / "bloodwork.png")
    exe = exe or shutil.which("bloodwork") or str(Path(sys.executable).with_name("bloodwork"))
    desktop = share / "applications/bloodwork.desktop"
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(
        "[Desktop Entry]\nType=Application\nName=Bloodwork\nGenericName=Blood IDE\n"
        "Comment=Visual IDE for the Blood language: design forms, write Blood, run on desktop, phone and web\n"
        f"Exec=\"{exe}\" %F\nIcon=bloodwork\nTerminal=false\n"
        "Categories=Development;IDE;\nKeywords=Blood;IDE;RAD;forms;\nStartupWMClass=Bloodwork\n", encoding="utf-8")
    return desktop


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    from . import agent_cli
    if argv[:1] and argv[0] in agent_cli.COMMANDS or argv[:1] == ["--project"]:
        sys.exit(agent_cli.main(argv))
    os.environ["BLOODWORK_ARGV"] = __import__("json").dumps([a for a in argv if a != "--reset"])
    passthrough: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, passthrough = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(prog="bloodwork", description="Bloodwork: the visual IDE for Blood")
    ap.add_argument("path", nargs="?", help="project folder (with package.blood), .form / .tui or file to open")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--light", action="store_true", help="use the light theme (remembered)")
    g.add_argument("--dark", action="store_true", help="use the dark theme (remembered)")
    g.add_argument("--system-theme", action="store_true", help="follow the desktop's light/dark setting")
    ap.add_argument("--reset-layout", action="store_true", help="restore the default window layout")
    ap.add_argument("--reset", action="store_true", help="delete Bloodwork's settings and start fresh")
    ap.add_argument("--install-desktop", action="store_true", help="install a .desktop launcher and exit")
    args = ap.parse_args(argv)

    if args.install_desktop:
        if not sys.platform.startswith("linux"):
            print("--install-desktop writes a freedesktop .desktop file (Linux only)")
            return
        print("wrote", install_desktop_file())
        return

    cdir = conf_dir()
    migrate_conf_dir(cdir)
    if args.reset and cdir.exists():
        shutil.rmtree(cdir)
    cdir.mkdir(parents=True, exist_ok=True)

    fontconfig_workaround(cdir)
    os.environ["SPYDER_CONFDIR"] = str(cdir)
    os.environ.setdefault("RESOURCE_NAME", "bloodwork")    # X11 WM_CLASS instance (Spyder names its app "Spyder")
    os.environ["BLOODWORK_STUDIO"] = "1"
    os.environ["QT_API"] = "pyqt5"
    if args.path:
        os.environ["BLOODWORK_OPEN"] = str(Path(args.path).resolve())
    else:
        os.environ.pop("BLOODWORK_OPEN", None)

    sys.argv = ["bloodwork", "--new-instance", "--no-web-widgets", "--conf-dir", str(cdir)] + passthrough
    from . import spyder_patches
    spyder_patches.defer_config_saves()     # one write per .ini file when the window appears, not one per setting
    from spyder.config.manager import CONF

    theme = "light" if args.light else "dark" if args.dark else "system" if args.system_theme else None
    first = not CONF.get("bloodwork", "seeded", False)
    theme = seed_config(CONF, theme, first)
    if not first:
        migrate_fonts(CONF)
    if CONF.get("bloodwork", "layout_version", 0) < LAYOUT_VERSION:
        args.reset_layout = True
        CONF.set("bloodwork", "layout_version", LAYOUT_VERSION)
        CONF.set("bloodwork", "layout_tuned", False)
        for col in ("date_column", "size_column", "type_column"):   # mock-up project tree: names only
            CONF.set("explorer", col, False)
    if args.reset_layout:
        try:  # without a saved window state Spyder applies the default (Bloodwork) layout
            CONF.remove_option("main", "window/state")
        except Exception:
            pass

    from . import debrand
    debrand.install(CONF, bw_plugins)

    from . import spyder_patches
    spyder_patches.apply(theme)
    debrand.patch_mainwindow()

    from spyder.app.start import main as spyder_main
    spyder_main()


if __name__ == "__main__":
    main()
