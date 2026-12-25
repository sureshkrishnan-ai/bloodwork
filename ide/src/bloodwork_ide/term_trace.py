"""A terminal trace for diagnosing typing problems on one machine: while ``~/.cache/bloodwork/terminal-trace`` exists,
the IDE's terminals append keys, input-method events, focus changes, resizes, bytes sent and output (timestamped)
to ``~/.cache/bloodwork/terminal-trace.log`` (cut at 8 MB). Delete the flag file to stop it."""

from __future__ import annotations

import time
from pathlib import Path

_DIR = Path.home() / ".cache" / "bloodwork"
FLAG = _DIR / "terminal-trace"
LOG = _DIR / "terminal-trace.log"
_on: bool | None = None
_checked = 0.0


def enabled() -> bool:
    global _on, _checked
    now = time.monotonic()
    if _on is None or now - _checked > 2:
        _on, _checked = FLAG.exists(), now
    return _on


def log(kind: str, data) -> None:
    if not enabled():
        return
    try:
        if LOG.exists() and LOG.stat().st_size > 8 << 20:
            return
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"{time.time():.3f} {kind} {data!r}\n")
    except OSError:
        pass
