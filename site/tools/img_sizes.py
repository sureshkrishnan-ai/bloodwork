"""Writes width/height on every <img> in site/content/*.md: a 2x picture (listed in assets/hidpi.json) gets its CSS
size (pixels / 2), any other picture its pixel size. A reference to assets/x.webp whose picture is now stored as
x.png (or the other way round) is pointed at the file that exists.

    python3 site/tools/img_sizes.py        (from the checkout's root; tools/shots-all.sh runs it)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

SITE = Path(__file__).resolve().parent.parent
IMG = re.compile(r"<img\b[^>]*>")
SRC = re.compile(r'\bsrc="([^"]+)"')


def fix_src(src: str) -> str:
    p = SITE / src
    if p.exists() or not src.startswith("assets/"):
        return src
    for ext in (".png", ".webp"):
        q = p.with_suffix(ext)
        if q.exists():
            return str(Path(src).with_suffix(ext))
    return src


def main() -> None:
    hidpi = json.loads((SITE / "assets" / "hidpi.json").read_text()) if (SITE / "assets" / "hidpi.json").exists() else {}
    changed = 0
    for md in sorted((SITE / "content").glob("*.md")):
        text = md.read_text()

        def one(m: re.Match) -> str:
            tag = m.group(0)
            s = SRC.search(tag)
            if not s:
                return tag
            src = fix_src(s.group(1))
            tag = tag.replace(s.group(0), f'src="{src}"')
            if src in hidpi:
                w, h = hidpi[src]
            else:
                try:
                    with Image.open(SITE / src) as im:
                        w, h = im.size
                except OSError:
                    return tag
            tag = re.sub(r'\s(width|height)="[^"]*"', "", tag)
            return re.sub(r"<img\b", f'<img width="{w}" height="{h}"', tag, count=1)
        new = IMG.sub(one, text)
        if new != text:
            md.write_text(new)
            changed += 1
    print("img_sizes: pages changed:", changed)


if __name__ == "__main__":
    main()
