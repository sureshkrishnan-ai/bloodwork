"""Draws every control of the Tool Palette for the docs: assets/controls/<Type>.webp (or .png, whichever is smaller,
both lossless), each control alone at its default size with a margin, drawn by the designer's own renderer
(bloodcli.render / bloodtui.render) at 2x pixel density. Writes tools/control-sizes.json (pixel sizes) and the
pictures' logical sizes into assets/hidpi.json.

    QT_QPA_PLATFORM=offscreen <venv>/bin/python site/tools/render_controls.py      (from the checkout's root)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(SITE.parent / "ide" / "src"))
sys.path.insert(0, str(HERE))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from qtpy.QtWidgets import QApplication  # noqa: E402

from bloodwork_ide import bloodcli, bloodtui  # noqa: E402
from lossless import save_lossless, set_hidpi  # noqa: E402

DENSITY = 2.0


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841  (fonts need an application)
    out_dir = SITE / "assets" / "controls"
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes: dict[str, list[int]] = {}
    hidpi: dict[str, list[int]] = {}
    from PIL import Image
    for c in bloodcli.PALETTE["controls"]:
        t = c["type"]
        if not c.get("visual", True):
            continue
        tui = t.startswith("Tui")
        w0, h0 = (int(v) for v in (c.get("default_size") or [96, 32]))
        pad = 20 if tui else 16                 # a TUI margin is whole cells (10 x 20 px)
        form = {"name": "Shot", "size": [w0 + 2 * pad, h0 + 2 * pad],
                "children": [{"type": t, "name": (c.get("name_prefix") or "c") + "1",
                              "bounds": [pad, pad, w0, h0], "props": {}, "events": {}}]}
        if tui:
            form["kind"] = "tui"
        else:
            form["props"] = {"color": "#141414"}      # the docs' dark backdrop behind a control
        fw, fh = form["size"]
        pw, ph = int(fw * DENSITY), int(fh * DENSITY)
        with tempfile.NamedTemporaryFile(suffix=".rgba", delete=False) as tmp:
            raw = tmp.name
        try:
            (bloodtui if tui else bloodcli).render(form, raw, DENSITY)
            img = Image.frombytes("RGBA", (pw, ph), Path(raw).read_bytes()[: pw * ph * 4]).convert("RGB")
        except Exception as e:  # noqa: BLE001
            print("skip", t, e)
            continue
        finally:
            Path(raw).unlink(missing_ok=True)
        for old in (out_dir / f"{t}.webp", out_dir / f"{t}.png"):
            old.unlink(missing_ok=True)
        path = save_lossless(img, out_dir / t)
        sizes[t] = [pw, ph]
        hidpi[f"assets/controls/{path.name}"] = [fw, fh]
        print(t, path.name, pw, ph, path.stat().st_size)
    (HERE / "control-sizes.json").write_text(json.dumps(sizes))
    set_hidpi(SITE, hidpi, prefix="assets/controls/")


if __name__ == "__main__":
    main()
