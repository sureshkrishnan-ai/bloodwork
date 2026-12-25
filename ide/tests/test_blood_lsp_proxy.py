"""The editor's language server command runs blood_lsp_proxy.py as a script (not as a package module): it must
start on its own."""
import subprocess
import sys
from pathlib import Path

PROXY = Path(__file__).resolve().parents[1] / "src" / "bloodwork_ide" / "blood_lsp_proxy.py"


def test_the_proxy_starts_as_a_script():
    p = subprocess.run([sys.executable, str(PROXY), "true"], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=60)
    assert "Traceback" not in p.stderr, p.stderr
