"""Spyder's LSP transport process (``spyder/.../languageserver/transport/main.py``) with a byte-exact
message reader.

Spyder reads the server's stdout with pexpect (``expect('\\r\\n\\r\\n')`` then ``read(size=N)``). With
rust-analyzer that loses message boundaries now and then: the next header then starts with the tail
of the previous body, ``parse_headers`` raises ``ValueError`` and the reading thread dies silently.
From then on the editor gets no replies at all (no completion list, no hover, no diagnostics).

This module replaces the reader with one that takes the raw bytes pexpect's PopenSpawn reader thread
queues, cuts messages by ``Content-Length`` and never stops on one bad message. It then runs Spyder's
transport ``main.py`` unchanged. The IDE starts it in place of ``main.py`` (spyder_patches._patch_lsp).
"""
import logging
import os
import runpy
import sys

logger = logging.getLogger(__name__)


class _ExactReader:
    def __init__(self, spawn):
        self.queue = spawn._read_queue
        pending = getattr(spawn, "_buf", b"")
        self.buf = bytearray(pending if isinstance(pending, (bytes, bytearray)) else b"")

    def _fill(self):
        chunk = self.queue.get()          # blocks until the server writes
        if chunk is None:
            raise EOFError("language server closed its output")
        self.buf += chunk

    def read_message(self) -> str:
        while True:
            # resynchronise on the next header if anything else got into the stream
            while (k := self.buf.find(b"Content-Length:")) < 0:
                self._fill()
            if k:
                logger.error("LSP transport: dropped %d stray bytes: %r", k, bytes(self.buf[:min(k, 200)]))
                del self.buf[:k]
            while (i := self.buf.find(b"\r\n\r\n")) < 0:
                self._fill()
            head = bytes(self.buf[:i])
            del self.buf[:i + 4]
            length = None
            for line in head.split(b"\r\n"):
                key, _, value = line.partition(b":")
                if key.strip().lower() == b"content-length":
                    try:
                        length = int(value.strip())
                    except ValueError:
                        length = None
            if length is None:
                logger.error("LSP transport: skipped a header without Content-Length: %r", head[:200])
                continue
            while len(self.buf) < length:
                self._fill()
            body = bytes(self.buf[:length])
            del self.buf[:length]
            return body.decode("utf-8", errors="replace")


def _patch_stderr() -> None:
    """pexpect's PopenSpawn starts the server with ``stderr=STDOUT``: rust-analyzer's log lines
    ("ERROR FetchBuildDataError ..." whenever the code has an error) then land inside the LSP stream
    and break it. Send the server's stderr to its own log file instead."""
    import subprocess
    from pexpect import popen_spawn

    real_popen = subprocess.Popen
    log_dir = os.path.join(os.environ.get("SPYDER_CONFDIR") or os.path.expanduser("~"), "lsp_logs")

    def popen(cmd, *args, **kwargs):
        if kwargs.get("stderr") == subprocess.STDOUT:
            try:
                os.makedirs(log_dir, exist_ok=True)
                kwargs["stderr"] = open(os.path.join(log_dir, f"server_stderr_{os.getpid()}.log"), "wb")
            except OSError:
                kwargs["stderr"] = subprocess.DEVNULL
        return real_popen(cmd, *args, **kwargs)

    popen_spawn.subprocess = type("subprocess_shim", (), {
        "Popen": staticmethod(popen), "PIPE": subprocess.PIPE, "STDOUT": subprocess.STDOUT,
        "STARTUPINFO": getattr(subprocess, "STARTUPINFO", None),
        "STARTF_USESHOWWINDOW": getattr(subprocess, "STARTF_USESHOWWINDOW", 0),
        "CREATE_NEW_PROCESS_GROUP": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)})


def _patch_reader() -> None:
    from spyder.plugins.completion.providers.languageserver.transport.common import consumer

    cls = consumer.IncomingMessageThread

    def read_posix(self):
        reader = getattr(self, "_bw_reader", None)
        if reader is None:
            reader = self._bw_reader = _ExactReader(self.expect)
        return reader.read_message()

    orig_run = cls.run

    def run(self):
        try:
            orig_run(self)
        except EOFError as exc:
            logger.info("LSP transport: %s", exc)

    cls.read_posix = read_posix
    cls.run = run


def main() -> None:
    _patch_stderr()
    _patch_reader()
    from spyder.plugins.completion.providers.languageserver import transport
    path = os.path.join(os.path.dirname(transport.__file__), "main.py")
    sys.argv[0] = path
    runpy.run_path(path, run_name="__main__")


if __name__ == "__main__":
    main()
