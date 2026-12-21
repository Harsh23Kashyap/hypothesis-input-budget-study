"""Draw public/share.png (1200x630), the link-preview card: the title and the input ruler from public/data.json."""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "public", "data.json")
OUT = os.path.join(HERE, "..", "public", "share.png")
GROUND, SHEET, INK, MUTED, RUST, LATE = "#EEF3EC", "#F7FAF5", "#16241B", "#445346", "#863803", "#EADFD3"


def font(size, serif=False):
    for path in (["/System/Library/Fonts/Supplemental/Georgia.ttf"] if serif else []) + ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main():
    data = json.load(open(DATA))
    n = data["fig24"]["n"]
    pts = data["fig24"]["points"]
    ep = data["endpoint"]
    img = Image.new("RGB", (1200, 630), GROUND)
    d = ImageDraw.Draw(img)
    d.text((72, 64), "A study of Python PBT input budgets", font=font(56, serif=True), fill=INK)
    d.text((72, 140), f"{ep['found_by_cutoff']} of {n} mutations found within 100 inputs; {ep['observed_additions']} more by input 500.", font=font(28), fill=MUTED)
    L, R, T, B = 120, 1080, 230, 540
    d.rounded_rectangle((72, 200, 1128, 590), radius=16, fill=SHEET, outline="#D5DED4")
    x = lambda k: L + math.log(k) / math.log(500) * (R - L)
    y = lambda c: T + (1 - c / n) * (B - T)
    d.rectangle((x(100), T, x(500), B), fill=LATE)
    prev = (x(1), y(pts[0][1]))
    for k, c in pts[1:]:
        d.line([prev, (x(k), prev[1]), (x(k), y(c))], fill=INK, width=4)
        prev = (x(k), y(c))
    d.line([(x(100), T - 8), (x(100), B)], fill=RUST, width=4)
    d.line([(L, B), (R, B)], fill=MUTED, width=2)
    f = font(22)
    for k in (1, 20, 100, 350, 500):
        d.text((x(k) - 12, B + 12), str(k), font=f, fill=MUTED)
    d.text((x(100) - 250, T - 4), "100: the default budget", font=f, fill=RUST)
    img.save(OUT, optimize=True)
    print("wrote", os.path.relpath(OUT, os.path.join(HERE, "..")))


if __name__ == "__main__":
    main()
