"""Stores the raw 2x IDE screenshots (PNG from ide_steps.py) as the docs' pictures: assets/shots/<name>.webp or
.png (lossless, whichever is smaller), their CSS size in assets/hidpi.json. Only names the site uses (a reference in
content/ or an existing picture) are stored; the rest are listed.

    python3 site/tools/store_shots.py <raw dir> [scale]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(HERE))
from lossless import save_lossless, set_hidpi  # noqa: E402


def main() -> None:
    raw = Path(sys.argv[1])
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    shots = SITE / "assets" / "shots"
    used = set(re.findall(r"assets/shots/([A-Za-z0-9_-]+)\.(?:webp|png)",
                          "".join(p.read_text() for p in (SITE / "content").glob("*.md"))))
    used |= {p.stem for p in shots.iterdir() if p.suffix in (".webp", ".png")}
    entries, skipped = {}, []
    for f in sorted(raw.glob("*.png")):
        if f.stem not in used:
            skipped.append(f.stem)
            continue
        img = Image.open(f)
        done = [q for q in (shots / (f.stem + ".webp"), shots / (f.stem + ".png"))
                if q.exists() and q.stat().st_mtime > f.stat().st_mtime]
        out = done[0] if done else save_lossless(img, shots / f.stem)     # already stored from this raw picture
        entries[f"assets/shots/{out.name}"] = [round(img.width / scale), round(img.height / scale)]
        print(out.name, img.size, out.stat().st_size, flush=True)
    if entries:
        set_hidpi(SITE, {**{k: v for k, v in entries.items()}})
        # a picture now stored with the other extension: drop the stale manifest key
        import json
        f = SITE / "assets" / "hidpi.json"
        data = json.loads(f.read_text())
        data = {k: v for k, v in data.items() if (SITE / k).exists()}
        f.write_text(json.dumps(dict(sorted(data.items())), indent=1) + "\n")
    print("stored", len(entries), "not used by the site:", " ".join(skipped))


if __name__ == "__main__":
    main()
