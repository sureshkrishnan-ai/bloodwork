"""The Run console survives a program that prints faster than rich text renders (a library warning
per e-mail once froze the IDE): batched, capped, head and tail of a burst."""

import time

from qtpy.QtWidgets import QApplication


def test_flood_is_batched_and_capped():
    app = QApplication.instance() or QApplication([])  # noqa: F841
    from bloodwork_ide.plugins.runner import OutputWidget
    w = OutputWidget("bw_runner", None)
    t = time.time()
    for i in range(20000):
        w.append(f"WARN html5ever: unexpected token {i}\n", "err")
    w.flush()
    assert time.time() - t < 5
    shown = w.view.toPlainText().splitlines()
    assert len(shown) <= w.BURST_LINES + 2
    assert shown[0].endswith("token 0") and shown[-1].endswith("token 19999")
    assert any("lines not shown" in ln for ln in shown)
    assert len(w.output_text().splitlines()) == 20000           # the Problems list still sees everything
    w.clear()
    w.append("error[E0425]: cannot find value `x`\n  --> src/main.blood:3:5\n")
    w.flush()
    assert "loc:" in w.view.toHtml() and len(w.show_problems()) == 1
