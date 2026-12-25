"""Restarting Bloodwork (never plain Spyder).

The IDE's "Restart", "reset to defaults" and "restart required" prompts all end in
Spyder's ``Application.restart``; :mod:`bloodwork_ide.spyder_patches` routes it here. A small
helper process waits for the old IDE to exit, then starts the Bloodwork launcher again with
the original command line (project, theme flags) and environment (config dir...).

    python -m bloodwork_ide.restart      (with BLOODWORK_RESTART_PID / BLOODWORK_ARGV set)
"""

from __future__ import annotations

import json
import os
import sys
import time


def launcher_command(argv: list[str], reset: bool = False) -> list[str]:
    """The command that starts Bloodwork with ``argv`` (the launcher's own arguments)."""
    args = [a for a in argv if a != "--reset"]
    if reset:
        args.append("--reset")
    return [sys.executable, "-m", "bloodwork_ide.launcher", *args]


def restart_argv(argv: list[str], current: str | None) -> list[str]:
    """The launcher arguments for a restart: the project open now, not the one Bloodwork was started
    with (a path on the first command line would otherwise reopen that project on every restart)."""
    head, tail = (argv[:argv.index("--")], argv[argv.index("--"):]) if "--" in argv else (argv, [])
    head = [a for a in head if a.startswith("-")]
    return ([current] if current else []) + head + tail


def restart_env(pid: int, argv: list[str], reset: bool = False, base: dict | None = None) -> dict:
    env = dict(os.environ if base is None else base)
    # diagnostics are for one run: the typing profiler kept on through restarts slows the whole IDE
    for k in ("SPYDER_ARGS", "SPYDER_PID", "SPYDER_IS_BOOTSTRAP", "SPYDER_BOOTSTRAP_ARGS", "BLOODWORK_TYPING_PROFILE"):
        env.pop(k, None)
    env["BLOODWORK_RESTART_PID"] = str(pid)
    env["BLOODWORK_RESTART_COUNT"] = str(int(env.get("BLOODWORK_RESTART_COUNT", "0") or 0) + 1)
    env["BLOODWORK_ARGV"] = json.dumps(argv + (["--reset"] if reset and "--reset" not in argv else []))
    return env


def helper_command() -> list[str]:
    return [sys.executable, "-m", "bloodwork_ide.restart"]


def detached_kwargs() -> dict:
    """Popen arguments that let a child outlive the IDE (new session / process group)."""
    import subprocess
    if sys.platform.startswith("win"):
        return {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                | getattr(subprocess, "CREATE_NO_WINDOW", 0), "close_fds": True}
    return {"start_new_session": True}


def gui_python(exe: str | None = None) -> str:
    """On Windows, prefer ``pythonw.exe`` for a GUI process (no console window)."""
    exe = exe or sys.executable
    if sys.platform.startswith("win") and os.path.basename(exe).lower() == "python.exe":
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            return w
    return exe


def spawn_restart(argv: list[str], reset: bool = False):
    import subprocess
    env = restart_env(os.getpid(), argv, reset)
    return subprocess.Popen(helper_command(), env=env, **detached_kwargs())


def _alive(pid: int) -> bool:
    if sys.platform.startswith("win"):
        # os.kill(pid, 0) would TerminateProcess on Windows: ask the kernel instead
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _exec(cmd: list[str]) -> None:
    try:   # execv skips Qt's close: stop the local AI server this IDE started (frees the GPU)
        from .ai_assist import stop_owned_server
        stop_owned_server()
    except Exception:  # noqa: BLE001
        pass
    if sys.platform.startswith("win"):
        # execv on Windows spawns a child and exits anyway; start the IDE detached instead
        import subprocess
        subprocess.Popen([gui_python(cmd[0])] + cmd[1:], **detached_kwargs())
        return
    os.execv(cmd[0], cmd)


def main() -> None:
    pid = int(os.environ.pop("BLOODWORK_RESTART_PID", "0") or 0)
    argv = json.loads(os.environ.pop("BLOODWORK_ARGV", "[]"))
    deadline = time.time() + 60
    while pid and _alive(pid) and time.time() < deadline:
        time.sleep(0.2)
    cmd = launcher_command(argv, reset="--reset" in argv)
    _exec(cmd)


if __name__ == "__main__":
    main()
