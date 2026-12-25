"""A restart keeps the session's environment, minus one-run diagnostics."""

from bloodwork_ide.restart import restart_env


def test_restart_drops_the_typing_profiler():
    env = restart_env(1, [], base={"BLOODWORK_TYPING_PROFILE": "1", "PATH": "/bin", "BLOODWORK_RESTART_COUNT": "2"})
    assert "BLOODWORK_TYPING_PROFILE" not in env
    assert env["PATH"] == "/bin" and env["BLOODWORK_RESTART_COUNT"] == "3"
