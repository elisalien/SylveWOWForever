"""The low mana spell: runs tools/mana.lua in Aseprite, then simulates it on a small screen.

    python tools/make_mana.py

Writes Media/Mana*.png, Aseprite/Mana*.aseprite and mana.gif. The simulation copies the numbers of ManaGlow.lua:
mana goes down, the edges light up softly below LEVEL, and go dark softly once mana is back."""
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw
from make_media import ASEPRITE, OUT, ROOT
from make_preview import font, sliced, text, tile, tint

W, H, FPS, SECONDS, LEVEL = 960, 540, 10, 12, .25
STAGES, PACE = 8, .07  # the fade of ManaGlow.lua: bars in a row; seconds of one bar (a guess: the game does not tell)
NAMES = ("Mist", "Wisps", "SparkA", "SparkB", "SparkC", "Sigil")


def strip(art, length, offset, ends):
    """a picture repeated along an edge; `ends` fades both ends so that nothing collides in the corners"""
    x = (np.arange(length) + int(offset)) % art.shape[1]
    out = art[:, x].astype(float)
    if ends:
        out[..., 3] *= np.clip(np.minimum(np.arange(length), np.arange(length)[::-1]) / ends, 0, 1)
    return out


def over(base, art, x, y, alpha=1.0):
    h, w = art.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    a = art[y0 - y:y1 - y, x0 - x:x1 - x]
    k = a[..., 3:] / 255 * alpha
    base[y0:y1, x0:x1] = base[y0:y1, x0:x1] * (1 - k) + a[..., :3] * k


def edges(base, art, offset, alpha=1.0, ends=0):
    a, b = strip(art, W, offset, ends), strip(art, H, offset + 90, ends)
    over(base, a, 0, H - 128, alpha)
    over(base, a[::-1, ::-1], 0, 0, alpha)
    over(base, np.rot90(b, -1), 0, 0, alpha)
    over(base, np.rot90(b, 1), W - 128, 0, alpha)


def spell(base, art, t):
    turn = lambda period, phase=0.0: .5 + .5 * math.sin((t / period + phase) * math.tau)
    breath = .72 + .28 * turn(3.2)
    edges(base, art["Mist"], t * 5, breath)
    sigil = np.asarray(Image.fromarray(art["Sigil"]).rotate(-t * 4, Image.BICUBIC))
    for x in (0, W):
        for y in (0, H):
            over(base, sigil, x - 128, y - 128, breath * .9)
    edges(base, art["Wisps"], -t * 14, breath, 120)
    for k, n in enumerate(("SparkA", "SparkB", "SparkC")):
        edges(base, art[n], t * (4 + 3 * k), turn(2.4, k / 3))


def landscape():
    k = np.linspace(0, 1, H)[:, None, None]
    return np.broadcast_to(np.array([74, 88, 92.]) - k * np.array([26, 28, 46.]), (H, W, 3)).copy()


def interface(panel, bar, slot, mana):
    """drawn after the spell: HealKit's glow lives in the lowest layer of the game, under every bar"""
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    x, y = 375, 236
    d.rectangle([x, y, x + 210, y + 66], fill=(6, 10, 26))
    text(d, (x + 12, y + 2), "Soigneur", (255, 255, 255), 15)
    for yy, c, full, lab in ((y + 24, (60, 190, 70), .92, "2 760 / 3 000"), (y + 43, (60, 110, 230), mana, "%d %%" % round(mana * 100))):
        d.rectangle([x + 10, yy, x + 200, yy + 16], fill=(12, 12, 14))
        tile(im, tint(bar, c), x + 10, yy, x + 10 + int(190 * full), yy + 16)
        text(d, (x + 105, yy + 8), lab, (255, 255, 255), 14, False, "mm", True)
    sliced(im, panel, x - 13, y - 16, x + 223, y + 79, 32, center=False)
    for i in range(12):
        bx = 230 + i * 42
        d.rectangle([bx, 486, bx + 36, 522], fill=((92, 48, 44), (44, 72, 104), (52, 90, 56), (100, 86, 48))[i % 4])
        sliced(im, slot, bx - 3, 483, bx + 39, 525, 16, center=False)
    return np.asarray(im)


def main():
    done = subprocess.run([ASEPRITE, "-b", "--script-param", "root=" + os.path.abspath(ROOT), "--script", os.path.join(ROOT, "tools", "mana.lua")],
                          capture_output=True, text=True, timeout=120)
    if "mana ok" not in done.stdout:
        raise SystemExit("Aseprite: " + done.stdout + done.stderr)
    load = lambda n: Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
    art = {n: np.asarray(load("Mana" + n)) for n in NAMES}
    parts = load("Panel_feerie"), load("Bar"), load("Slot_feerie")
    shots = []
    fade = [0.0] * STAGES
    for f in range(FPS * SECONDS):
        t = f / FPS
        mana = .42 - .10 * t if t < 2 else max(.03, .22 - .022 * (t - 2)) if t < 9.4 else min(.42, .03 + .35 * (t - 9.4))
        base = landscape()
        for _ in range(20):
            value = float(mana <= LEVEL)
            for i in range(STAGES):
                value = fade[i] = fade[i] + (value - fade[i]) * (1 - math.exp(-1 / FPS / 20 / PACE))
        if fade[-1] > .002:
            lit = base.copy()
            spell(lit, art, t)
            base += (lit - base) * fade[-1]
        over(base, interface(*parts, mana), 0, 0)
        shots.append(Image.fromarray(base.clip(0, 255).astype(np.uint8)))
    if len(sys.argv) > 1:
        shots[60].save(sys.argv[1])
    pal = shots[60].quantize(256, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    shots = [s.quantize(palette=pal, dither=Image.Dither.NONE) for s in shots]
    shots[0].save(os.path.join(ROOT, "mana.gif"), save_all=True, append_images=shots[1:], duration=1000 // FPS, loop=0, optimize=False)


if __name__ == "__main__":
    main()
