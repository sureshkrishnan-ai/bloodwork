"""Bloodwork's offline AI assistant core (no Qt): its settings (Settings › AI; the Agent pane reads them), the
rules it gives a model for a Blood project, the local llama.cpp server and the OpenAI-compatible streaming
client.

Privacy: the local provider talks to 127.0.0.1 only; nothing is sent anywhere by default.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
DEFAULTS = {
    "provider": "local",                       # local | anthropic (cloud, off unless chosen)
    "server": "llama-server",                  # llama.cpp's server on PATH (Settings can name another)
    "model_path": "",                          # a GGUF model file
    "host": "127.0.0.1",
    "port": 8099,
    "gpu_layers": 99,
    "context": 8192,
    "threads": 4,
    "flash_attn": True,
    "max_tokens": 1400,
    "temperature": 0.2,
    "model": "claude-sonnet-5-5",              # cloud model (only with provider "anthropic")
}

BLOOD_SYSTEM_RULES = """You write event handlers for a Bloodwork form, in the Blood language with Bloodcell. The UI is designed in the form designer and generated; you only write handler bodies and plain Blood helper functions, never UI code.
Rules:
- A handler is `fn NAME(mut frmMain: MainForm)` (the form's type and parameter name are given in the task); controls are fields on the form: read and set them directly, e.g. `frmMain.lbl_total = "Total: ${n}"`, `frmMain.txt_name`, `frmMain.chk_done`.
- Use only the controls and fields listed below and Blood's std library; never invent functions.
- Reply with Blood code only, in one ```blood block, no explanation."""

BLOOD_CHAT_RULES = """You are Bloodwork's coding assistant (offline, local model). Bloodwork is a visual RAD IDE for the Blood language: forms are designed in the form designer with Bloodcell controls (never write UI code; the designer owns the UI); you help with event handler bodies (`fn NAME(mut frmMain: MainForm)`, controls are fields on the form) and plain Blood helpers. Reply briefly; put code in ```blood blocks."""


def rules_for(kind: str | None = "blood", chat: bool = False) -> str:
    """The model's instructions for a Blood project (``kind`` is kept for callers; every project is Blood)."""
    return BLOOD_CHAT_RULES if chat else BLOOD_SYSTEM_RULES


def settings_path() -> Path:
    base = os.environ.get("SPYDER_CONFDIR") or str(HOME / ".config" / "bloodwork")
    return Path(base) / "ai.json"


def load_settings() -> dict:
    try:
        saved = json.loads(settings_path().read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        saved = {}
    out = dict(DEFAULTS)
    out.update({k: v for k, v in saved.items() if v is not None})
    if "provider" not in saved:      # older settings (cloud-only panel): local is the default now
        out["provider"] = "local"
    return out


def save_settings(data: dict) -> None:
    p = settings_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass


# =========================================================================== local server
#: Runs llama-server as its child and stops it when the IDE process is gone (crash, kill, or an
#: os.execv restart that skips Qt's close): ``python -c WATCHDOG <ide pid> <pidfile> cmd...``.
WATCHDOG = r"""
import os, signal, subprocess, sys, time
ide, pidfile, cmd = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
p = subprocess.Popen(cmd)
def bye(*_):
    p.terminate()
    try:
        p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
    try:
        os.unlink(pidfile)
    except OSError:
        pass
    sys.exit(0)
signal.signal(signal.SIGTERM, bye)
signal.signal(signal.SIGINT, bye)
while p.poll() is None:
    try:
        os.kill(ide, 0)
        alive = os.getppid() == ide
    except OSError:
        alive = False
    if not alive:
        bye()
    time.sleep(1)
try:
    os.unlink(pidfile)
except OSError:
    pass
sys.exit(p.returncode)
"""
WATCHDOG_MARK = "bloodwork-llama-watchdog"


def stop_owned_server(pidfile: Path | None = None) -> bool:
    """Stops the server a Bloodwork IDE started (pidfile + watchdog marker), e.g. before an execv restart."""
    pidfile = pidfile or settings_path().with_name("llama-server.pid")
    try:
        pid = int(pidfile.read_text().split()[0])
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes()
    except (OSError, ValueError, IndexError):
        return False
    if WATCHDOG_MARK.encode() not in cmdline:
        return False
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return False
    for _ in range(150):
        if not Path(f"/proc/{pid}").exists():
            break
        time.sleep(0.1)
    pidfile.unlink(missing_ok=True)
    return True


class LlamaServer:
    """Starts ``llama-server`` on demand, waits for ``/health``, stops it (only the PID it started).
    ``state``: off | starting | ready | error."""

    def __init__(self, settings: dict | None = None, log_path: Path | None = None):
        self.settings = dict(settings or load_settings())
        self.proc: subprocess.Popen | None = None
        self.state = "off"
        self.error = ""
        self.log_path = log_path or settings_path().with_name("llama-server.log")
        self.pidfile = self.log_path.with_suffix(".pid")

    @property
    def base_url(self) -> str:
        return f"http://{self.settings['host']}:{int(self.settings['port'])}"

    def command(self) -> list[str]:
        s = self.settings
        cmd = [s["server"], "-m", s["model_path"], "--host", s["host"], "--port", str(int(s["port"])),
               "-ngl", str(int(s["gpu_layers"])), "-c", str(int(s["context"])), "-t", str(int(s["threads"]))]
        if s.get("flash_attn"):
            cmd += ["--flash-attn", "on"]
        return cmd

    def health(self, timeout: float = 1.5) -> bool:
        try:
            with urllib.request.urlopen(self.base_url + "/health", timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
                return r.status == 200 and ('"ok"' in body or "ok" in body.lower())
        except Exception:  # noqa: BLE001 - 503 while loading, refused before it listens
            return False

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self) -> None:
        """Spawns the server (no wait). Refuses anything but a loopback host."""
        if self.running():
            return
        s = self.settings
        if s["host"] not in ("127.0.0.1", "localhost", "::1"):
            raise RuntimeError("the local AI server only listens on 127.0.0.1")
        for key in ("server", "model_path"):
            if not Path(s[key]).is_file():
                self.state, self.error = "error", f"{key.replace('_', ' ')} not found: {s[key]}"
                raise FileNotFoundError(self.error)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        stop_owned_server(self.pidfile)        # a leftover of an earlier IDE run (restart, crash)
        import sys
        log = open(self.log_path, "ab")
        cmd = [sys.executable, "-I", "-c", WATCHDOG, str(os.getpid()), str(self.pidfile)] + self.command()
        self.proc = subprocess.Popen(cmd + ["--alias", WATCHDOG_MARK], stdout=log, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, start_new_session=True)
        log.close()
        self.pidfile.write_text(f"{self.proc.pid} {self.settings['port']}\n")
        self.state, self.error = "starting", ""

    def wait_ready(self, timeout: float = 240.0, poll: float = 0.5, cancelled=lambda: False) -> bool:
        end = time.monotonic() + timeout
        while time.monotonic() < end and not cancelled():
            if self.proc is not None and self.proc.poll() is not None:
                self.state, self.error = "error", f"llama-server exited ({self.proc.returncode}); see {self.log_path}"
                self.proc = None
                return False
            if self.health():
                self.state = "ready"
                return True
            time.sleep(poll)
        if self.state != "ready":
            self.state, self.error = "error", "llama-server did not become ready in time"
        return False

    def ensure(self, timeout: float = 240.0) -> bool:
        """Ready to answer: reuse ours, or start it. A server someone else runs on the port is used
        but never stopped by us."""
        if self.state == "ready" and (self.running() or self.health()):
            return True
        if not self.running() and self.health():
            self.state = "ready"
            return True
        self.start()
        return self.wait_ready(timeout)

    def stop(self, timeout: float = 15.0) -> None:
        p, self.proc = self.proc, None
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)      # its own session: the server and nothing else
            except (ProcessLookupError, PermissionError):
                p.terminate()
            try:
                p.wait(timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait(5)
        if p is not None:
            self.pidfile.unlink(missing_ok=True)
        else:   # one an earlier run of this IDE started (its watchdog is marked); never anyone else's
            stop_owned_server(self.pidfile)
        self.state = "off"


# =========================================================================== client
class RepetitionStop(Exception):
    pass


def repeating(text: str, window: int = 48, times: int = 3, max_period: int = 400) -> bool:
    """A degenerate loop: the reply ends with the same chunk (``window`` .. ``max_period`` chars) ``times``
    times in a row, or the last lines are one line over and over. Code repeats idioms on every line, so
    recurring snippets are not a loop; only back-to-back copies are."""
    if len(text) < window * times:
        return False
    for p in range(window, min(max_period, len(text) // times) + 1):
        tail = text[-p:]
        if tail.strip() and text[-p * times:] == tail * times:
            return True
    lines = [ln.strip() for ln in text.strip().splitlines()[-8:] if ln.strip()]
    return len(lines) >= 6 and len(set(lines)) == 1


def stream_chat(base_url: str, messages: list[dict], on_token=None, max_tokens: int = 900,
                temperature: float = 0.2, cancelled=lambda: False, timeout: float = 600) -> str:
    """POST /v1/chat/completions with stream=true; returns the whole reply (stops on a repetition
    loop or ``cancelled()``)."""
    body = {"model": "local", "messages": messages, "max_tokens": int(max_tokens),
            "temperature": temperature, "stream": True}
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    out = []
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            if cancelled():
                break
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ch = json.loads(data)["choices"][0]
            except (ValueError, KeyError, IndexError):
                continue
            tok = (ch.get("delta") or {}).get("content") or (ch.get("message") or {}).get("content") or ""
            if tok:
                out.append(tok)
                if on_token:
                    on_token(tok)
                if repeating("".join(out)):
                    break
            if ch.get("finish_reason"):
                break
    return "".join(out)


def strip_fences(text: str) -> str:
    """The code of the first fenced block (closed or cut off), else the text itself."""
    m = re.search(r"```[a-zA-Z0-9_+-]*\s*\n(.*?)(?:```|\Z)", text, flags=re.S)
    return (m.group(1) if m else text).strip("\n")


def drop_repetition(code: str) -> str:
    """Cuts a degenerate tail: from the first line repeated 3+ times in a row (keeping one)."""
    lines = code.splitlines()
    out: list[str] = []
    for ln in lines:
        if len(out) >= 2 and ln.strip() and ln == out[-1] == out[-2]:
            break
        out.append(ln)
    while len(out) >= 2 and out[-1].strip() and out[-1] == out[-2]:
        out.pop()
    return "\n".join(out)


def clean_reply(text: str) -> str:
    return drop_repetition(strip_fences(text)).strip() + "\n"


# =========================================================================== guardrails
