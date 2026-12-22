"""Draws what Bars.lua, Windows.lua and Tooltips.lua put on the screen, with the same pictures, cuts and places,
at one pixel for one pixel: en-jeu.png and en-jeu.gif. It is a drawing, not a screenshot of the game."""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from make_preview import sliced, text, tint, fade, flip, spell

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1120, 700


def load(name):
    return Image.open(os.path.join(ROOT, "Media", name + ".png")).convert("RGBA")


def wide(im, w, y0=0, y1=None):
    out = Image.new("RGBA", (w, (y1 or im.height) - y0))
    for x in range(0, w, im.width):
        out.paste(im.crop((0, y0, im.width, y1 or im.height)), (x, 0))
    return out


def cell(im, f):
    x, y = f % 4 * 256, f // 4 * 128
    return im.crop((x, y, x + 256, y + 128))


def put(dst, im, x, y):
    dst.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def arabesque(dst, x, y, w, h, face=False):
    """the same places as Arabesque.lua: a corner in each corner, a bud on three sides, the moon on top"""
    corner, bud = load("DecorCorner"), load("DecorBud")
    for right in (0, 1):
        for low in (0, 1):
            if face and not right and not low:
                continue
            art = corner.transpose(Image.FLIP_LEFT_RIGHT) if right else corner
            art = art.transpose(Image.FLIP_TOP_BOTTOM) if low else art
            put(dst, art, x + (w - 58 if right else -6), y + (h - 58 if low else -6))
    left = bud.transpose(Image.ROTATE_90).transpose(Image.FLIP_TOP_BOTTOM)
    put(dst, bud.transpose(Image.FLIP_TOP_BOTTOM), x + w // 2 - 32, y + h - 17)
    put(dst, left, x - 15, y + h // 2 - 32)
    put(dst, left.transpose(Image.FLIP_LEFT_RIGHT), x + w - 17, y + h // 2 - 32)
    put(dst, load("DecorMoon"), x + w // 2 - 64, y - 29)


def window(dst, d, x, y, w, h, name, f, paper=False, face=True):
    base, body = Image.new("RGBA", (w, h)), load("Body_feerie")
    for i in range(0, w, 256):
        for j in range(20, h, 256):
            base.paste(body, (i, j))
    if not paper:
        put(base, fade(wide(load("Firs_feerie"), w - 8), .7), 4, h - 84)
    put(base, wide(load("Title_feerie"), w + 512, 0, 23).crop((486, 0, 486 + w, 23)), 0, 0)
    put(dst, base, x, y)
    if paper:
        d.rectangle((x + 8, y + 58, x + w - 9, y + h - 32), fill=(214, 190, 146, 255))
    sliced(dst, load("Line_feerie"), x - 5, y - 5, x + w + 5, y + h + 5, 16, center=False)
    if face:
        d.ellipse((x - 2, y - 4, x + 52, y + 50), fill=(74, 58, 92, 255))
        put(dst, load("Ring_feerie"), x + 25 - 40, y + 23 - 40)
    arabesque(dst, x - 5, y - 5, w + 10, h + 10, face)
    text(d, (x + w // 2 + 14, y + 4), name, (171, 215, 255), 14, True, "ma")


def button(dst, d, x, y, w, s, state="up"):
    sliced(dst, load("Button_%s_feerie" % state), x, y, x + w, y + 21, 14, 9)
    text(d, (x + w // 2, y + 3), s, (171, 215, 255) if state != "off" else (130, 130, 140), 13, False, "ma")


def tip(dst, d, x, y, w, rows, color):
    h = 14 + 19 * len(rows)
    veil = Image.new("RGBA", (w - 6, h - 6), (8, 13, 36, 242))
    dst.alpha_composite(veil, (x + 3, y + 3))
    sliced(dst, tint(load("Tip"), color), x - 2, y - 2, x + w + 2, y + h + 2, 14, center=False)
    for i, (s, c) in enumerate(rows):
        text(d, (x + 10, y + 8 + 19 * i), s, c, 14)


def scene(f):
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line((0, y, W, y), fill=(int(70 + 20 * k), int(92 + 6 * k), int(104 - 44 * k), 255))
    # the bars: the place of the moon circle, of the volutes and of the frames comes from Bars.lua
    side, pitch, left = 46, 48, (W - 48 * 12) // 2
    low = H - 2 - side
    seal = load("ManaSigil").resize((302, 302), Image.LANCZOS).rotate(f * .4, Image.BICUBIC)
    put(im, fade(seal, .42), W // 2 - 151, low + side - 151)
    fx, art = cell(load("TrailFx_feerie"), f), load("Trail_feerie")
    for t in (fx, art):
        put(im, t, left - 256, H - 128 - 1)
        put(im, flip(t), left + 12 * pitch, H - 128 - 1)
    for row in range(2):
        for i in range(12):
            x, y = left + i * pitch + 1, low - row * (pitch + 2)
            put(im, spell(i + row * 5).resize((side, side), Image.LANCZOS).convert("RGBA"), x, y)
            sliced(im, load("Slot_feerie"), x - 1, y - 1, x + side + 1, y + side + 1, 16, center=False)
            text(d, (x + side - 6, y + 4), "1234567890)="[i], (230, 230, 230), 13, False, "ra", True)
    window(im, d, 40, 140, 400, 330, "Personnage", f)
    for i, (a, b) in enumerate((("Force", 42), ("Agilité", 57), ("Endurance", 88), ("Intelligence", 120), ("Esprit", 96))):
        text(d, (66, 206 + 24 * i), a, (171, 215, 255), 14)
        text(d, (410, 206 + 24 * i), str(b), (255, 255, 255), 14, False, "ra")
    for i, (s, k) in enumerate((("Normal", "up"), ("Survol", "over"), ("Pressé", "down"), ("Désactivé", "off"))):
        button(im, d, 62 + 90 * i, 344, 86, s, k)
    window(im, d, 500, 140, 310, 330, "Quête", f, True)
    text(d, (520, 206), "Un service à rendre", (56, 28, 12), 18, True, shadow=False)
    for i, s in enumerate(("Le parchemin reste clair,", "le texte foncé reste lisible.")):
        text(d, (520, 236 + 21 * i), s, (56, 28, 12), 14, shadow=False)
    button(im, d, 506, 443, 100, "Accepter")
    button(im, d, 704, 443, 100, "Refuser")
    green, white = (30, 255, 0), (255, 255, 255)
    for y, s, c, b in ((140, "Bâton du vieux chêne", (190, 90, 255), (163, 53, 238)), (250, "Ceinture de mousse", green, green),
                       (360, "Objet commun", white, (168, 204, 255))):
        tip(im, d, 860, y, 220, [(s, c), ("Arme à deux mains", white), ("+12 Intelligence", white), ("Équipé : soins +18", green)], b)
    return im.convert("RGB")


if __name__ == "__main__":
    frames = [scene(f) for f in range(32)]
    frames[6].save(os.path.join(ROOT, "en-jeu.png"))
    small = [f.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    small[0].save(os.path.join(ROOT, "en-jeu.gif"), save_all=True, append_images=small[1:], duration=200, loop=0)
