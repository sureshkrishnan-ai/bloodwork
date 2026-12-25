"""The terminal (TUI) samples, built (F9 / `blood build -o .bloodwork/bin/<package>`), run in a real pseudo-terminal:
keys go in, the screen (the IDE's VT emulator) must show what the form draws. Skipped for a sample not built yet."""
import os
from pathlib import Path

import pytest

from conftest import PROJECTS


def binary(sample, pkg) -> Path:
    """The built sample: .bloodwork/bin/<package> (what Run builds), or
    $TUI_SAMPLE_BIN_DIR/<sample>."""
    other = os.environ.get("TUI_SAMPLE_BIN_DIR")
    if other:
        return Path(other) / sample
    for d in (".bloodwork",):
        if (PROJECTS / sample / d / "bin" / pkg).is_file():
            return PROJECTS / sample / d / "bin" / pkg
    return PROJECTS / sample / ".bloodwork" / "bin" / pkg


def session(sample, pkg, cols=100, rows=30):
    from bloodwork_ide.tui_capture import Session
    exe = binary(sample, pkg)
    if not exe.is_file():
        pytest.skip(f"{sample} is not built")
    s = Session([str(exe)], cols, rows, cwd=str(PROJECTS / sample))
    s.pump(1.5)
    return s


def test_gallery_pages_typing_menu_and_quit():
    s = session("tui-gallery", "tui_gallery")
    try:
        t = s.text()
        assert "Inputs │ Lists │ Data │ Charts │ Display │ Layout │ Dialogs" in t and "Your name" in t
        s.send(["Tab", "A", "d", "a"])
        assert "Ada ·" in s.text()                         # OnChange wrote the summary label
        s.send(["F10"])
        assert "Toast" in s.text() and "Confirm…" in s.text()
        s.send(["Esc", "BackTab", "Right", "Right", "Right"])
        assert "Commits per day" in s.text() and "Budget" in s.text()
        s.send(["Ctrl+P", "t", "o", "a", "s", "t", "Enter"])
        assert "A toast from the command palette" in s.text()
        s.send(["Ctrl+Q"], 0.6)
        assert not s.alive()
    finally:
        s.close()


def test_installer_walks_through_the_wizard():
    s = session("tui-installer", "tui_installer", 90, 28)
    try:
        assert "Step 1 of 9: Language" in s.text()
        s.send(["Enter"])
        assert "Step 2 of 9: Keyboard" in s.text()
        s.send(["Enter", "Enter", "Enter"])
        assert "Step 5 of 9: Profile" in s.text()
        s.send(["Enter"])
        assert "Please enter your name." in s.text()      # the profile page checks its fields
        for k in ["A", "d", "a", "Tab", "Tab", "a", "d", "a", "Tab", "x", "Tab", "x", "Enter"]:
            s.send([k], 0.12)
        assert "Step 6 of 9: SSH" in s.text()
        s.send(["Enter"])
        assert "Ready to install" in s.text() and "ada on bloodcell" in s.text()
        s.send(["Enter"])
        assert "Continue?" in s.text()                     # the confirm dialog
        s.send(["Enter", "wait:8000"])
        assert "Step 9 of 9: Done" in s.text() or "installation complete" in s.text().lower()
        s.send(["Esc"], 0.6)
        assert not s.alive()
    finally:
        s.close()


def test_mail_reads_stars_composes_and_sends():
    s = session("tui-mail", "tui_mail")
    try:
        t = s.text()
        assert "Ada Lovelace" in t and "Notes on the engine" in t and "Inbox|" not in t
        s.send(["Tab", "Down"])
        assert "Patch review" in s.text() and "restore the terminal" in s.text()
        s.send(["s"])
        assert "★" in s.text()
        s.send(["c"])
        assert "New message" in s.text() and "Send" in s.text()
        for k in ["b", "o", "b", "@", "x", "Tab", "H", "i", "Tab", "Tab", "Enter"]:
            s.send([k], 0.12)
        assert "Sent to bob@x" in s.text()
        s.send(["q"], 0.6)
        assert not s.alive()
    finally:
        s.close()


def test_sysmon_reads_proc_and_sorts():
    s = session("tui-sysmon", "tui_sysmon")
    try:
        s.pump(3.5)
        t = s.text()
        assert "processes" in t and "Memory" in t and "GB" in t and "PID" in t
        s.send(["p"], 0.5)
        assert "Paused" in s.text()
        s.send(["q"], 0.6)
        assert not s.alive()
    finally:
        s.close()


@pytest.mark.parametrize("sample,pkg", [("tui-gallery", "tui_gallery"), ("tui-installer", "tui_installer"),
                                        ("tui-mail", "tui_mail"), ("tui-sysmon", "tui_sysmon")])
def test_dump_mode_prints_the_form(sample, pkg):
    import subprocess
    exe = binary(sample, pkg)
    if not exe.is_file():
        pytest.skip("not built")
    out = subprocess.run([str(exe), "--dump", "100x30", "Tab"], capture_output=True, text=True, timeout=30,
                         cwd=str(PROJECTS / sample), env={**os.environ, "TERM": "dumb"}).stdout
    assert len(out.splitlines()) == 30 and "╭" in out
