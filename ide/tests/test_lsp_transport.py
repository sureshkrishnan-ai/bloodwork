"""The byte-exact LSP transport reader (bloodwork_ide.lsp_transport): messages split across chunks,
several messages in one chunk, multi-byte UTF-8 bodies, and a junk header that must not stop it."""
import json
import queue

from bloodwork_ide.lsp_transport import _ExactReader


class _Spawn:
    def __init__(self, chunks):
        self._read_queue = queue.Queue()
        for c in chunks:
            self._read_queue.put(c)
        self._buf = b""


def _msg(obj):
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


def test_reader_cuts_messages_exactly():
    a = _msg({"id": 1, "result": {"label": "பெயர் 氏名 name: x"}})
    b = _msg({"id": 2, "result": [1, 2, 3]})
    c = (b"2026-10-17T18:28:46 ERROR FetchBuildDataError: error: unexpected token\n  --> a.blood:20:5\n"
         + _msg({"id": 3, "result": "ok"}))   # server stderr that got into the stream
    data = a + b + c
    chunks = [data[i:i + 7] for i in range(0, len(data), 7)]   # split mid-header and mid-character
    r = _ExactReader(_Spawn(chunks + [None]))
    got = [json.loads(r.read_message())["id"] for _ in range(3)]
    assert got == [1, 2, 3]


def test_transport_args_use_bw_reader():
    from spyder.plugins.completion.providers.languageserver import client as lsp_client
    from bloodwork_ide import spyder_patches
    spyder_patches._patch_lsp()
    prop = lsp_client.LSPClient.transport_args
    fake = type("C", (), {"folder": "/tmp", "server_host": "127.0.0.1", "server_port": 0, "zmq_out_port": 1,
                          "zmq_in_port": 2, "stdio": True, "server_args": ["rust-analyzer"],
                          "server_log_file": None})()
    args = prop.fget(fake)
    assert "bloodwork_ide.lsp_transport" in args and not any(str(a).endswith("transport/main.py") for a in args)


def test_server_stderr_goes_to_its_own_file(tmp_path, monkeypatch):
    import subprocess
    from pexpect import popen_spawn
    from bloodwork_ide import lsp_transport
    monkeypatch.setenv("SPYDER_CONFDIR", str(tmp_path))
    saved = popen_spawn.subprocess
    try:
        lsp_transport._patch_stderr()
        sp = popen_spawn.PopenSpawn(["sh", "-c", "echo out; echo err >&2"])
        out = sp.read()
        sp.proc.wait()
    finally:
        popen_spawn.subprocess = saved
    assert b"out" in out and b"err" not in out
    logs = list((tmp_path / "lsp_logs").glob("server_stderr_*.log"))
    assert logs and b"err" in logs[0].read_bytes()
