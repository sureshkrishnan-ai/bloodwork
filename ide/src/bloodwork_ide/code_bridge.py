"""Reading and writing the developer's form code through Spyder's editor.

When the form's ``.py`` is open in the editor, its *buffer* (possibly unsaved) is the
truth: stub sync edits the buffer as one undoable step and saves it. Otherwise the
file on disk is used.
"""

from __future__ import annotations

import os
from pathlib import Path

from qtpy.QtGui import QTextCursor


def _u16(s: str) -> int:
    """Length in UTF-16 code units (QTextDocument positions)."""
    return len(s.encode("utf-16-le")) // 2


def minimal_edit(old: str, new: str) -> tuple[int, int, str]:
    """(start, end, replacement) in *Python string indices* turning ``old`` into ``new``
    by replacing only the differing middle."""
    n = min(len(old), len(new))
    a = 0
    while a < n and old[a] == new[a]:
        a += 1
    b = 0
    while b < n - a and old[len(old) - 1 - b] == new[len(new) - 1 - b]:
        b += 1
    return a, len(old) - b, new[a:len(new) - b]


class CodeBridge:
    def __init__(self, get_editor_plugin):
        self._get_editor = get_editor_plugin

    # ------------------------------------------------------------------ locating buffers
    def _stacks(self):
        ed = self._get_editor()
        if ed is None:
            return []
        w = ed.get_widget()
        stacks = list(getattr(w, "editorstacks", []) or [])
        cur = w.get_current_editorstack() if hasattr(w, "get_current_editorstack") else None
        if cur is not None and cur not in stacks:
            stacks.insert(0, cur)
        return stacks

    def find(self, path: str | Path):
        """(editorstack, index, codeeditor) of an open file, or None."""
        target = os.path.normcase(os.path.realpath(str(path)))
        for st in self._stacks():
            for i, finfo in enumerate(getattr(st, "data", [])):
                try:
                    if os.path.normcase(os.path.realpath(finfo.filename)) == target:
                        return st, i, finfo.editor
                except Exception:
                    continue
        return None

    # ------------------------------------------------------------------ text access
    def read(self, path: str | Path) -> str | None:
        hit = self.find(path)
        if hit is not None:
            return hit[2].toPlainText()
        p = Path(path)
        return p.read_text(encoding="utf-8") if p.exists() else None

    def is_open(self, path) -> bool:
        return self.find(path) is not None

    def write(self, path: str | Path, text: str, save: bool | None = None) -> None:
        """Replace the file's text. When it is open in the editor the buffer is edited (one
        undo step); it is saved unless it already had unsaved edits of the developer's
        (``save=None``), so their work-in-progress is never written behind their back."""
        hit = self.find(path)
        if hit is None:
            Path(path).write_text(text, encoding="utf-8", newline="\n")
            return
        st, index, editor = hit
        if save is None:
            save = not editor.document().isModified()
        old = editor.toPlainText()
        if old != text:
            a, b, repl = minimal_edit(old, text)
            cur = QTextCursor(editor.document())
            cur.beginEditBlock()
            cur.setPosition(_u16(old[:a]))
            cur.setPosition(_u16(old[:b]), QTextCursor.KeepAnchor)
            cur.insertText(repl)
            cur.endEditBlock()
        if save:
            try:
                st.save(index=index, force=True)
            except TypeError:
                st.save(index)

    def save_all(self) -> None:
        ed = self._get_editor()
        if ed is not None:
            try:
                ed.save_all()
            except Exception:
                pass

    # ------------------------------------------------------------------ navigation
    def open_at(self, path: str | Path, line: int | None = None, column: int = 0) -> None:
        ed = self._get_editor()
        if ed is None:
            return
        ed.load(str(path), goto=line) if line else ed.load(str(path))
        hit = self.find(path)
        if hit is not None and line:
            editor = hit[2]
            block = editor.document().findBlockByNumber(max(0, line - 1))
            cur = editor.textCursor()
            cur.setPosition(block.position() + min(column, max(0, block.length() - 1)))
            cur.movePosition(QTextCursor.EndOfBlock)
            editor.setTextCursor(cur)
            editor.centerCursor() if hasattr(editor, "centerCursor") else None
            editor.setFocus()

    def current_file(self) -> str | None:
        ed = self._get_editor()
        try:
            return ed.get_current_filename() if ed is not None else None
        except Exception:
            return None

    def current_selection(self) -> tuple[str, str]:
        """(selected text, whole text) of the current editor."""
        ed = self._get_editor()
        try:
            editor = ed.get_current_editor()
        except Exception:
            editor = None
        if editor is None:
            return "", ""
        return editor.textCursor().selectedText().replace(" ", "\n"), editor.toPlainText()

    def cursor_range(self) -> tuple[int, int] | None:
        """(selection start, selection end) of the current editor; equal without a selection."""
        ed = self._get_editor()
        try:
            editor = ed.get_current_editor()
        except Exception:
            editor = None
        if editor is None:
            return None
        cur = editor.textCursor()
        return cur.selectionStart(), cur.selectionEnd()

    def insert_at_cursor(self, text: str, replace_selection: bool = True) -> bool:
        ed = self._get_editor()
        try:
            editor = ed.get_current_editor()
        except Exception:
            editor = None
        if editor is None:
            return False
        cur = editor.textCursor()
        cur.beginEditBlock()
        if not replace_selection:
            cur.clearSelection()
        cur.insertText(text)
        cur.endEditBlock()
        editor.setTextCursor(cur)
        editor.setFocus()
        return True
