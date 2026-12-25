"""Bloodwork's splash (1536x1024) and app icons, drawn here (no outside artwork): a blood drop on a dark field with
the name. The splash leaves the bottom-left free: branding.py draws the live progress bar and status line there."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "src/bloodwork_ide/assets"
F = "/usr/share/fonts/opentype/inter/"
RED, DEEP, WHITE, YELLOW = (220, 31, 58), (120, 10, 24), (242, 242, 242), (255, 214, 120)


def font(name, size):
    try:
        return ImageFont.truetype(F + name, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", size)


def drop(d: ImageDraw.ImageDraw, cx, cy, r, fill):
    """A drop: a circle with a pointed top (the tangent lines meet at the tip)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    tip = (cx, cy - r * 2.15)
    d.polygon([tip, (cx - r * 0.866, cy - r * 0.5), (cx + r * 0.866, cy - r * 0.5)], fill=fill)


def splash():
    w, h = 1536, 1024
    im = Image.new("RGB", (w, h), (12, 10, 12))
    # a soft red glow behind the drop
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([980, 160, 1480, 660], fill=(110, 12, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    im = Image.blend(im, glow, 0.85)
    d = ImageDraw.Draw(im)
    # faint grid, like a form designer's
    for x in range(0, w, 32):
        for y in range(0, h, 32):
            d.point((x, y), fill=(40, 34, 38))
    # the drop: dark edge, red body, a highlight
    drop(d, 1230, 470, 150, DEEP)
    drop(d, 1222, 462, 138, RED)
    d.ellipse([1150, 400, 1190, 470], fill=(255, 120, 135))
    # name
    d.text((92, 300), "Blood", font=font("Inter-Bold.otf", 150), fill=RED)
    bw = d.textlength("Blood", font=font("Inter-Bold.otf", 150))
    d.text((92 + bw, 300), "work", font=font("Inter-Bold.otf", 150), fill=WHITE)
    d.text((98, 480), "Visual Blood IDE", font=font("Inter-Medium.otf", 54), fill=(210, 206, 208))
    d.text((98, 560), "Design forms  ·  write Blood  ·  run everywhere",
           font=font("Inter-Regular.otf", 30), fill=(150, 146, 148))
    d.rectangle([92, 650, 92 + 120, 656], fill=YELLOW)
    d.text((1290, 960), "Bloodcell", font=font("Inter-SemiBold.otf", 26), fill=(130, 126, 128))
    im.save(ASSETS / "splash-bloodwork.png")


def icon(size: int):
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([16, 16, s - 16, s - 16], radius=110, fill=(24, 20, 22, 255))
    drop(d, 256, 300, 120, RED)
    d.ellipse([200, 250, 232, 306], fill=(255, 130, 145, 255))
    im.resize((size, size), Image.LANCZOS).save(ASSETS / f"bloodwork-{size}.png")


if __name__ == "__main__":
    splash()
    for n in (16, 32, 48, 64, 128, 256):
        icon(n)
    print("ok:", ASSETS)
