"""Shared helpers for the docs pictures: lossless saving and the 2x (HiDPI) list in assets/hidpi.json."""
from __future__ import annotations

import io
import json
from pathlib import Path


def save_lossless(img, stem: Path) -> Path:
    """Saves a PIL image as <stem>.webp (lossless) or <stem>.png, whichever is smaller; returns the path."""
    from PIL import Image
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")
    if img.mode == "RGBA" and img.getextrema()[3][0] == 255:
        img = img.convert("RGB")                      # opaque: drop the alpha channel
    w = io.BytesIO()
    img.save(w, "WEBP", lossless=True, quality=100, method=6)
    p = io.BytesIO()
    img.save(p, "PNG", optimize=True)
    # a palette PNG is lossless too when the picture has at most 256 colours
    if len(img.getcolors(256) or []) > 0:
        q = io.BytesIO()
        img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(q, "PNG", optimize=True)
        if len(q.getvalue()) < len(p.getvalue()):
            p = q
    stem = Path(stem)
    for ext in (".webp", ".png"):
        stem.with_suffix(ext).unlink(missing_ok=True)
    if len(w.getvalue()) <= len(p.getvalue()):
        out = stem.with_suffix(".webp"); out.write_bytes(w.getvalue())
    else:
        out = stem.with_suffix(".png"); out.write_bytes(p.getvalue())
    return out


def set_hidpi(site: Path, entries: dict, prefix: str | None = None) -> None:
    """Merges {path: [logical_w, logical_h]} into site/assets/hidpi.json (entries under `prefix` are replaced)."""
    f = Path(site) / "assets" / "hidpi.json"
    data = json.loads(f.read_text()) if f.exists() else {}
    if prefix:
        data = {k: v for k, v in data.items() if not k.startswith(prefix)}
    data.update(entries)
    f.write_text(json.dumps(dict(sorted(data.items())), indent=1) + "\n")
