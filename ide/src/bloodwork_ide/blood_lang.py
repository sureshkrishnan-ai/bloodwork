"""Blood in Spyder's editor: highlighting (a Pygments lexer built on Rust's, Blood's syntax is close to it) and the
``blood lsp`` language server (hover, go to definition, symbols, folding; Blood's server has no completion yet)."""
from __future__ import annotations

from pygments.lexer import inherit
from pygments.lexers.rust import RustLexer
from pygments.token import Keyword

BLOOD_KEYWORDS = ("namespace", "needs", "fails", "provide", "test", "race", "try", "catch", "defer", "errdefer",
                  "priv", "view", "is", "assert", "service", "extern")


class BloodLexer(RustLexer):
    name = "Blood"
    aliases = ["blood"]
    filenames = ["*.blood"]
    tokens = {
        "root": [
            (r"\b(" + "|".join(BLOOD_KEYWORDS) + r")\b", Keyword),
            inherit,
        ],
    }


def highlighter_class():
    from spyder.utils import syntaxhighlighters as sh

    class BloodSH(sh.PygmentsSH):
        _lexer = BloodLexer()
    return BloodSH


def lsp_config() -> dict:
    """Spyder's "Other languages" LSP entry for Blood: ``blood lsp`` over stdio, under ``nice``."""
    import shutil
    from .bloodcli import blood_path
    import sys
    from pathlib import Path
    # blood_lsp_proxy: `blood lsp` with completion added (frmMain., ui., e., cell., std., struct fields, keywords)
    proxy = Path(__file__).with_name("blood_lsp_proxy.py")
    nice = shutil.which("nice") or ""
    cmd, args = sys.executable, f"{proxy} {blood_path()} {nice}".strip()
    return {"index": 0, "language": "Blood", "cmd": cmd, "args": args, "configurations": {},
            "host": "127.0.0.1", "port": 2088, "external": False, "stdio": True}


def apply() -> None:
    from spyder.plugins.completion import api
    if "Blood" not in api.SUPPORTED_LANGUAGES:
        api.SUPPORTED_LANGUAGES.append("Blood")
    from spyder.plugins.editor.widgets.codeeditor import codeeditor as ce
    orig = ce.CodeEditor.set_language

    def set_language(self, language, filename=None):
        orig(self, language, filename)
        if filename and str(filename).endswith(".blood"):
            self._set_highlighter(highlighter_class())
            self.comment_string = "//"
            self.supported_language = True
            self.language = "Blood"
            self.completion_widget.set_language(self.language)
    ce.CodeEditor.set_language = set_language
