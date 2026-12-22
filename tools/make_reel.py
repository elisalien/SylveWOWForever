"""Sylve: a vertical reel, 1080 x 1920, with its own music, in dist/ (not in the repository, not in the addon).

    python tools/make_reel.py            both languages
    python tools/make_reel.py fr 4.5     one picture, to look at: dist/reel-fr-4.5.png

The scene "game" is the real screen of captures/overview.mkv, without the name, the level and the places. The other scenes
show the pictures of the addon enlarged by whole numbers, with their real animations, a little faster than in the game.
"""
import math
import os
import subprocess
import sys
import wave
from functools import lru_cache
from multiprocessing import Pool

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import make_page as page
from make_ingame import cell, load, put, tip, window
from make_preview import flip

ROOT = page.ROOT
DIST, SHOTS = os.path.join(ROOT, "dist"), os.path.join(ROOT, "captures")
W, H, FPS, LONG = 1080, 1920, 30, 23.0
SILVER, SKY = (226, 236, 255), (171, 215, 255)

# plain words only: what the theme changes, and which addons it dresses
WORDS = {
    "fr": dict(what="Thème d'interface", wow="pour World of Warcraft: Forever", game="Avec FlareUI et HealKit", bars=("Barres d'action",),
               box=("Fenêtres", "et infobulles"), face=("Portraits",), addons=("Addons compatibles",), part="Aussi, en partie :",
               list=(("FlareUI", "barres, chat, minicarte, quêtes, cadres d'unité"), ("HealKit", "cadres de groupe et de raid, mana basse"),
                     ("Bartender4", "boutons des barres d'action"), ("Baganator", "sacs"), ("Mastercraft", "cadres et boutons")),
               title="Forêt", rows=(("Force", "42"), ("Agilité", "57"), ("Intelligence", "120"), ("Esprit", "96")),
               item=("Bâton du vieux chêne", "Deux mains", "+12 Intelligence")),
    "en": dict(what="Interface theme", wow="for World of Warcraft: Forever", game="With FlareUI and HealKit", bars=("Action bars",),
               box=("Windows", "and tooltips"), face=("Portraits",), addons=("Compatible addons",), part="Also, in part:",
               list=(("FlareUI", "bars, chat, minimap, quests, unit frames"), ("HealKit", "party and raid frames, low mana"),
                     ("Bartender4", "action bar buttons"), ("Baganator", "bags"), ("Mastercraft", "frames and buttons")),
               title="Forest", rows=(("Strength", "42"), ("Agility", "57"), ("Intellect", "120"), ("Spirit", "96")),
               item=("Old oak staff", "Two-hand", "+12 Intellect")),
}
OTHERS = ("Auctionator · AzerothGPS · Better Fishing Forever", "DynamicCam · FrameWorks · Immersion · Lueur", "ItemQuester Forever · OpenMap · Panorama")
# name, start, end; two scenes share the half second where one becomes the other
SCENES = [("hook", 0, 2.9), ("game", 2.4, 6.3), ("bars", 5.8, 10.0), ("box", 9.5, 13.2), ("face", 12.7, 15.4), ("addons", 14.9, 20.2),
          ("end", 19.7, LONG)]


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


# ---------------------------------------------------------------- pieces

@lru_cache(None)
def big(name, k, mirror=False, index=None):
    """a picture of the addon enlarged k times, without any blur; index: one third of an Fx picture"""
    im = load(name)
    if index is not None:
        w = im.width // 3
        im = im.crop((index * w, 0, index * w + w, im.height))
    if mirror:
        im = flip(im)
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


@lru_cache(None)
def turned(name, k, side, index=None):
    im = big(name, k, False, index)
    ops = {"tl": (), "tr": (0,), "bl": (1,), "br": (0, 1), "bottom": (1,), "left": (2, 1), "right": (2, 1, 0)}[side]
    for op in ops:
        im = im.transpose((Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM, Image.ROTATE_90)[op])
    return im


def faded(im, a):
    if a >= .995:
        return im
    out = im.copy()
    out.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, a))))
    return out


def add(dst, im, x, y, a=1.0):
    """light: the picture is added, as the blend mode ADD of the game"""
    x, y = int(round(x)), int(round(y))
    box = (max(0, x), max(0, y), min(dst.width, x + im.width), min(dst.height, y + im.height))
    if a <= .004 or box[0] >= box[2] or box[1] >= box[3]:
        return
    part = im.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
    lit = Image.composite(part.convert("RGB"), Image.new("RGB", part.size), part.getchannel("A").point(lambda v: int(v * min(1, a))))
    old = dst.crop(box)
    new = ImageChops.add(old.convert("RGB"), lit).convert("RGBA")
    if dst.mode == "RGBA":
        new.putalpha(old.getchannel("A"))
    dst.paste(new, box)


def lay(dst, im, x, y, a=1.0):
    x, y = int(round(x)), int(round(y))
    if a <= .004 or x >= dst.width or y >= dst.height or x + im.width <= 0 or y + im.height <= 0:
        return
    put(dst, faded(im, a), x, y)


def climb(t, i):
    """ns.climb: three lights one after the other, here 1.5 times faster"""
    q = (t * 1.5 + 1.2) % 8 - i * 1.5
    return 0 if q < 0 or q > 3.6 else ease(q / 1.8 if q < 1.8 else (3.6 - q) / 1.8)


def ornament(dst, name, k, side, x, y, t, a=1.0):
    lay(dst, turned(name, k, side), x, y, a)
    for i in range(3):
        add(dst, turned(name + "Fx", k, side, i), x, y, climb(t, i) * a)


@lru_cache(None)
def smoke(i, k, mirror):
    im = cell(load("TrailFx_feerie"), i % 32)
    return (flip(im) if mirror else im).resize((256 * k, 128 * k), Image.BICUBIC)


def volute(dst, x, y, k, t, mirror=False, a=1.0):
    f = t * 7
    i, part = int(f), f % 1
    lay(dst, smoke(i, k, mirror), x, y, (1 - part) * a)
    lay(dst, smoke(i + 1, k, mirror), x, y, part * a)
    lay(dst, big("Trail_feerie", k, mirror), x, y, a)


@lru_cache(None)
def face(size, head=True):
    return ImageFont.truetype(os.path.join(ROOT, "Fonts", "SylveText-%s.ttf" % ("SemiBold" if head else "Medium")), size)


@lru_cache(64)
def words(s, size, color, head=True, glow=True):
    f = face(size, head)
    x0, y0, x1, y1 = f.getbbox(s)
    pad = 40
    im = Image.new("RGBA", (x1 - x0 + pad * 2, size * 2 + pad), color + (0,))
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).text((pad - x0, pad // 2), s, font=f, fill=255)
    if glow:
        soft = mask.filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, int(v * .8)))
        im = Image.composite(Image.new("RGBA", im.size, (60, 130, 230, 255)), im, soft)
        im.putalpha(soft)
        dark = Image.new("RGBA", im.size, (4, 8, 26, 0))
        dark.putalpha(mask.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.5))))
        im = Image.alpha_composite(im, dark)
    ink = Image.new("RGBA", im.size, color + (0,))
    ink.putalpha(mask)
    return Image.alpha_composite(im, ink)


def write(dst, s, y, size, color=SILVER, a=1.0, x=W // 2, head=True, glow=True, anchor="m"):
    im = words(s, size, color, head, glow)
    lay(dst, im, x - (im.width // 2 if anchor == "m" else im.width - 40 if anchor == "r" else 40), y - 20, a)


def lines(dst, rows, y, size, t, out=99, color=SILVER):
    """the lines come one after the other and rise a little"""
    for i, s in enumerate(rows):
        a = ramp(t, .25 + .28 * i, .85 + .28 * i) * (1 - ramp(t, out, out + .4))
        write(dst, s, y + i * int(size * 1.28) + 26 * (1 - a), size, color, a)


# ---------------------------------------------------------------- the night

@lru_cache(None)
def sky():
    y = np.linspace(0, 1, H)[:, None, None]
    low, mid, top = np.array((28, 56, 118)), np.array((16, 30, 74)), np.array((6, 10, 30))
    im = np.where(y < .55, top + (mid - top) * (y / .55), mid + (low - mid) * ((y - .55) / .45)) * np.ones((1, W, 1))
    body = Image.new("RGB", (1536, 2048))
    for x in range(0, 1536, 768):
        for v in range(0, 2048, 768):
            body.paste(load("Body_feerie").convert("RGB").resize((768, 768), Image.BICUBIC), (x, v))
    haze = np.array(body.crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(26)), float)
    im = im + (haze - haze.mean((0, 1))) * .75
    noise = np.random.default_rng(3).normal(0, 1.1, (H, W, 1))  # no stripes in the gradient once compressed
    return Image.fromarray(np.clip(im + noise, 0, 255).astype(np.uint8)).convert("RGBA")


@lru_cache(None)
def spark(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1] / r
    d = np.hypot(x, y)
    a = np.clip(np.exp(-d * d * 60) + .34 * np.exp(-d * d * 7) * np.clip(1 - d, 0, 1), 0, 1)
    im = np.zeros((2 * r + 1, 2 * r + 1, 4), np.uint8)
    im[..., :3] = np.array((120, 196, 255)) + (np.array((255, 255, 255)) - (120, 196, 255)) * np.exp(-d * d * 40)[..., None]
    im[..., 3] = a * 255
    return Image.fromarray(im)


@lru_cache(None)
def wide(name, k, soft=False):
    im = load(name)
    out = Image.new("RGBA", (im.width * (W // (im.width * k) + 3), im.height))
    for x in range(0, out.width, im.width):
        out.paste(im, (x, 0))
    return out.resize((out.width * k, out.height * k), Image.BICUBIC if soft else Image.NEAREST)


_rng = np.random.default_rng(11)
STARS = [(_rng.uniform(0, W), _rng.uniform(0, 1250), _rng.integers(3, 9), _rng.uniform(0, 6.3), _rng.uniform(.8, 2.4)) for _ in range(110)]
FLIES = [(_rng.uniform(0, W), _rng.uniform(300, H), int(_rng.integers(9, 26)), _rng.uniform(0, 6.3), _rng.uniform(16, 60), _rng.uniform(.4, 1.1))
         for _ in range(34)]


def flies(im, t, a=1.0):
    for x, y, r, p, up, speed in FLIES:
        px = x + 46 * math.sin(t * speed + p) + 18 * math.sin(t * speed * 2.3 + p * 2)
        py = (y - up * t - 40) % (H + 80) - 40
        add(im, spark(r), px - r, py - r, a * (.35 + .65 * (.5 + .5 * math.sin(t * 1.7 * speed + p * 3))))


def night(t, trees=True, seal=0.0, center=(540, 960), turn=2.4):
    im = sky().copy()
    for x, y, r, p, s in STARS:
        add(im, spark(int(r)), x - r, y - r, .25 + .6 * (.5 + .5 * math.sin(t * s + p)))
    if seal > 0:
        ring = load("ManaSigil").resize((1024, 1024), Image.LANCZOS).rotate(-t * turn, Image.BICUBIC)
        add(im, ring, center[0] - 512, center[1] - 512, seal)
    if trees:
        lay(im, wide("Firs_feerie", 5), -((t * 9) % 2560) * .4 - 200, H - 470, .55)
        lay(im, wide("Firs_feerie", 7), -((t * 16) % 3584) * .4, H - 520, .95)
        add(im, wide("ManaMist", 4, True), -((t * 34) % 1024), H - 512, .5)
    return im


def base(im, t, y, a):
    """two volutes that come from the sides and meet in the middle"""
    volute(im, 30 - 420 * (1 - a), y, 2, t, False, a)
    volute(im, W - 30 - 512 + 420 * (1 - a), y, 2, t, True, a)


# ---------------------------------------------------------------- the scenes: each gives a whole picture at its own time

def scene_hook(t, w):
    im = night(t, seal=.55 * ramp(t, 0, 1.6), center=(540, 860), turn=9)
    k, y = 6, 420
    whole = Image.new("RGBA", (128 * k, 48 * k))
    ornament(whole, "DecorMoon", k, "tl", 0, 0, t + 1.0)
    a = ramp(t, -.35, 1.1)  # it opens from the moon to both sides
    half = int(64 * k * a)
    lay(im, whole.crop((64 * k - half, 0, 64 * k + half, 48 * k)), 540 - half, y)
    write(im, "Sylve", 790, 190, SILVER, ramp(t, .1, .7))
    write(im, w["what"], 1060, 64, SKY, ramp(t, .4, 1.0))
    write(im, w["wow"], 1150, 46, SKY, ramp(t, .4, 1.0), head=False)
    base(im, t, 1330, ramp(t, .1, 1.5))
    flies(im, t)
    return im


@lru_cache(2)
def shot(i):
    im = Image.open(os.path.join(DIST, "reel", "%04d.png" % i)).convert("RGBA")
    return page.hide(im)


def scene_game(t, w):
    f = min(258, 20 + t * 20)
    im = shot(int(f) + 1)
    p = ease((t - .6) / 3.9)
    x, high = 120 * p, 1080 - 250 * p  # the view stays left of the route that is written on the screen
    wd = high * W / H
    im = im.resize((W, H), Image.LANCZOS, box=(x, 1080 - high, x + wd, 1080))
    lay(im, shade(), 0, 0)
    a = ramp(t, .4, 1.0) * (1 - ramp(t, 2.5, 3.0))  # gone before the portrait comes up to it
    write(im, w["game"], 250, 62, SILVER, a)
    ornament(im, "DecorBud", 4, "bottom", 540 - 128, 345, t, a)
    flies(im, t + 5, .55)
    return im


@lru_cache(None)
def shade():
    y, x = np.mgrid[0:H, 0:W]
    a = np.clip(1 - y / 620, 0, 1) ** 1.2 * .72 + np.clip((np.abs(x / W - .5) - .36) * 1.7, 0, .3)
    im = np.zeros((H, W, 4), np.uint8)
    im[..., :3] = (6, 10, 30)
    im[..., 3] = np.clip(a, 0, .9) * 255
    return Image.fromarray(im)


@lru_cache(None)
def buttons(k):
    raw = page.hide(Image.open(os.path.join(SHOTS, "overview.png")).convert("RGBA"))
    im = Image.new("RGBA", (1498 - 411, 88))
    for box in page.BARS + page.MENU:
        piece = raw.crop(box)
        mask = Image.new("L", piece.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, piece.width - 1, piece.height - 1), 3 if box in page.MENU else 0, fill=255)
        im.paste(piece, (box[0] - 411, box[1] - 990), mask)
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def scene_bars(t, w):
    k = 3
    im = night(t + 4, seal=.6, center=(540, 1130), turn=6)
    lines(im, w["bars"], 420, 84, t)
    row = buttons(k)
    left, right = 239 * k, 239 * k + row.width
    p = ease((t - .9) / 3.0)
    cam = -120 + (right + 256 * k + 60 - W) * p
    y = 1000
    volute(im, left - 239 * k - cam, y, k, t)
    volute(im, right - 17 * k - cam, y, k, t + 1.7, True)
    lay(im, row, left - cam, y + 38 * k)
    flies(im, t + 9)
    return im


BOX = (288, 268)


@lru_cache(None)
def pane(k):
    im = Image.new("RGBA", (BOX[0] + 60, BOX[1] + 80))
    window(im, ImageDraw.Draw(im), 30, 44, BOX[0], BOX[1], "", 0, face=False)
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


@lru_cache(None)
def note(k, color):
    im = Image.new("RGBA", (200, 90))
    tip(im, ImageDraw.Draw(im), 4, 4, 190, [("", color)] * 3, color)
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def scene_box(t, w):
    k = 3
    im = night(t + 8, seal=.35, center=(540, 1100), turn=6)
    lines(im, w["box"], 330, 80, t)
    a = ramp(t, .1, .8)
    x0, y0 = (W - (BOX[0] + 60) * k) // 2, 560 + 60 * (1 - a)
    lay(im, pane(k), x0, y0, a)
    # the same places as arabesque() of make_ingame.py; only the light is laid again
    x, y, wd, hg = 25, 39, BOX[0] + 10, BOX[1] + 10
    for name, side, px, py in (("DecorCorner", "tl", x - 6, y - 6), ("DecorCorner", "tr", x + wd - 58, y - 6),
                               ("DecorCorner", "bl", x - 6, y + hg - 58), ("DecorCorner", "br", x + wd - 58, y + hg - 58),
                               ("DecorBud", "bottom", x + wd // 2 - 32, y + hg - 17), ("DecorBud", "left", x - 15, y + hg // 2 - 32),
                               ("DecorBud", "right", x + wd - 17, y + hg // 2 - 32), ("DecorMoon", "tl", x + wd // 2 - 64, y - 29)):
        for i in range(3):
            add(im, turned(name + "Fx", k, side, i), x0 + px * k, y0 + py * k, climb(t, i) * a)
    left, edge = x0 + 62 * k, x0 + (BOX[0] - 4) * k
    write(im, w["title"], y0 + 47 * k, 42, SKY, a, glow=False)
    for i, (s, n) in enumerate(w["rows"]):
        b = ramp(t, .6 + .14 * i, 1.1 + .14 * i)
        write(im, s, y0 + (84 + 27 * i) * k, 50, SKY, b, left - 30, False, False, "l")
        write(im, n, y0 + (84 + 27 * i) * k, 50, (255, 255, 255), b, edge, False, False, "r")
    # the tooltip takes the color of the rarity
    colors = ((30, 255, 0), (60, 140, 255), (190, 90, 255))
    step = min(2, max(0, int((t - 1.5) / .75)))
    b = ramp(t, 1.4, 1.8)
    tx, ty = 330, 1290 + 40 * (1 - b)
    lay(im, note(k, colors[step]), tx, ty, b)
    flash = math.exp(-((t - 1.5 - .75 * step) / .16) ** 2) if step else 0
    add(im, note(k, colors[step]), tx, ty, flash * .5)
    for i, s in enumerate(w["item"]):
        write(im, s, ty + (8 + 19 * i) * k, 42, colors[step] if i == 0 else (255, 255, 255), b, tx + 16 * k, i == 0, False, "l")
    flies(im, t + 14)
    return im


@lru_cache(None)
def beast(k):
    """the real portrait of captures/target.png: the ring, the face and the level of the animal, nothing round them"""
    raw = Image.open(os.path.join(SHOTS, "target.png")).convert("RGBA").crop((323 - 60, 138 - 60, 323 + 60, 138 + 60))
    m = Image.new("L", (480, 480))
    d = ImageDraw.Draw(m)
    d.ellipse((240 - 170, 242 - 170, 240 + 170, 242 + 170), fill=255)
    d.ellipse(((60 + 23.7 + 5 - 20.5) * 4, (60 + 32.5 + 1.5 - 20.5) * 4, (60 + 23.7 + 5 + 20.5) * 4, (60 + 32.5 + 1.5 + 20.5) * 4), fill=255)
    raw = raw.resize((120 * k, 120 * k), Image.LANCZOS).filter(ImageFilter.UnsharpMask(4, 60, 2))
    raw.putalpha(m.resize(raw.size, Image.LANCZOS))
    return raw


def scene_face(t, w):
    im = night(t + 12, trees=False)
    # the low mana glow of the addon rises from the bottom
    a = ramp(t, .2, 1.6)
    for name, k, speed, force in (("ManaMist", 5, 40, .9), ("ManaWisps", 4, -70, .8), ("ManaWisps", 3, 110, .6)):
        strip = wide(name, k, True)
        one = load(name).width * k
        add(im, strip, -((t * speed) % one), H - strip.height + 90 * (1 - a), force * a)
    lines(im, w["face"], 330, 84, t)
    b, cy = ramp(t, 0, .7), 1000
    portrait = beast(6)
    lay(im, portrait, 540 - 360, cy - 363, b)
    vine = Image.new("RGBA", (1024, 1024))
    ornament(vine, "DecorHalo", 4, "tl", 0, 0, t * 1.25 + .6)
    # the vine grows along the ring, from the level to the leaf at the other end
    sweep = Image.new("L", (256, 256))
    ImageDraw.Draw(sweep).pieslice((-200, -200, 456, 456), 60 - 220 * ramp(t, .35, 1.7), 60, fill=255)
    vine.putalpha(ImageChops.multiply(vine.getchannel("A"), sweep.filter(ImageFilter.GaussianBlur(3)).resize((1024, 1024), Image.BICUBIC)))
    lay(im, vine, 540 - 512 + 3, cy - 512, b)
    disc = portrait.crop((420, 440, 720, 720))  # the level stays in front of the vine
    m = Image.new("L", disc.size)
    ImageDraw.Draw(m).ellipse((532 - 420 - 121, 564 - 440 - 121, 532 - 420 + 121, 564 - 440 + 121), fill=255)
    disc.putalpha(ImageChops.multiply(disc.getchannel("A"), m))
    lay(im, disc, 540 - 360 + 420, cy - 363 + 440, b)
    flies(im, t + 18)
    return im


def scene_addons(t, w):
    im = night(t + 14, seal=.3, center=(540, 900), turn=6)
    lines(im, w["addons"], 270, 84, t)
    ornament(im, "DecorBud", 4, "bottom", 540 - 128, 390, t + 1, ramp(t, .3, .9))
    for i, (name, what) in enumerate(w["list"]):
        a = ramp(t, .5 + .16 * i, 1.0 + .16 * i)
        y = 560 + 160 * i + 26 * (1 - a)
        write(im, name, y, 62, SILVER, a)
        write(im, what, y + 74, 38, SKY, a, head=False)
    a = ramp(t, 1.5, 2.1)
    write(im, w["part"], 1400, 38, SILVER, a)
    for i, s in enumerate(OTHERS):
        write(im, s, 1456 + 48 * i, 34, SKY, a, head=False)
    flies(im, t + 20, .7)
    return im


def scene_end(t, w):
    im = night(t + 16, seal=.7, center=(540, 800), turn=7)
    a = ramp(t, .1, .9)
    k = 4
    lamp = big("Lantern_feerie", k)
    swing = 5 * math.sin(t * 1.6)
    hold = Image.new("RGBA", (512, 512))
    hold.alpha_composite(lamp, (128, 200))
    glow = spark(330)
    add(im, glow, 540 - 330, 545 - 330, a * (.75 + .2 * math.sin(t * 2.1)))
    lay(im, hold.rotate(swing, Image.BICUBIC, center=(256, 200)), 540 - 256, 220, a)
    write(im, "Sylve", 720, 210, SILVER, ramp(t, .35, 1.0))
    b = ramp(t, .7, 1.4)
    ornament(im, "DecorBud", 5, "bottom", 540 - 160, 1000, t + 1, b)
    write(im, w["what"], 1160 + 20 * (1 - b), 64, SKY, b)
    write(im, w["wow"], 1250 + 20 * (1 - b), 46, SKY, b, head=False)
    base(im, t, 1500, ramp(t, .3, 1.7))
    flies(im, t + 22)
    return im


def frame(t, lang):
    im = None
    for name, a, b in SCENES:
        if a <= t < b or (name == "end" and t >= b):
            new = globals()["scene_" + name](t - a, WORDS[lang]).convert("RGB")
            im = new if im is None else Image.blend(im, new, ease((t - a) / .5))
    black = max(1 - ramp(t, -.25, .35), ramp(t, LONG - .7, LONG - .05))
    if black > 0:
        im = Image.blend(im, Image.new("RGB", im.size, (3, 5, 16)), black)
    return im


# ---------------------------------------------------------------- the music: made here, note by note

def music(path):
    rate = 48000
    n = int(LONG * rate)
    out = np.zeros((n + rate * 5, 2))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    rng = np.random.default_rng(5)

    def pluck(at, m, force, pan, long=2.6):
        q = np.arange(int(long * rate)) / rate
        f = hz(m)
        s = sum(np.sin(2 * np.pi * f * h * q * (1 + .0004 * h * h)) * np.exp(-q * (1.5 + 1.5 * h)) / h ** 1.5 for h in range(1, 7))
        s *= np.clip(q / .004, 0, 1) * np.clip((long - q) / .3, 0, 1) * force
        i = int(max(0, at) * rate)
        if i < n:
            out[i:i + len(s)] += np.stack([s * math.cos(pan * math.pi / 2), s * math.sin(pan * math.pi / 2)], 1)[:len(out) - i]

    def pad(at, long, notes, force):
        q = np.arange(int((long + 1.6) * rate)) / rate
        env = np.clip(q / 1.1, 0, 1) ** 1.5 * np.clip((long + 1.6 - q) / 1.6, 0, 1) ** 1.5
        i = int(at * rate)
        for m in notes:
            for side in (0, 1):
                for off in (-.055, .06):
                    f, ph = hz(m + off + side * .03), rng.uniform(0, 6.3)
                    s = (np.sin(2 * np.pi * f * q + ph) + .35 * np.sin(4 * np.pi * f * q + ph * 2) * (.6 + .4 * np.sin(q * 1.3 + ph))
                         + .12 * np.sin(6 * np.pi * f * q)) * env * force
                    end = min(len(out), i + len(s))
                    out[i:end, side] += s[:end - i]

    beat = .4833
    chords = [(38, 57, 62, 65, 69), (34, 53, 58, 62, 69), (41, 57, 60, 65, 72), (36, 55, 60, 64, 74), (38, 57, 62, 65, 69), (34, 58, 62, 65, 70)]
    bar = beat * 8
    for i, c in enumerate(chords):
        pad(i * bar - (.0 if i else 0), bar, c[1:4], .05)
        pad(i * bar, bar, c[:1], .10)
        run = [c[1], c[3], c[4], c[2] + 12, c[4], c[3] + 12, c[4], c[2] + 12]
        for j, m in enumerate(run):
            at = i * bar + j * beat
            if at < LONG - 2.6:
                pluck(at + rng.uniform(-.008, .008), m + 12, (.17 if j % 4 == 0 else .11) * (.7 if i == 0 else 1), .5 + .32 * math.sin(i * 8 + j * 1.9))
    tune = [(2, 81), (5, 77), (7, 76), (8, 74), (12, 77), (15, 81), (16, 84), (20, 81), (23, 79), (24, 79), (28, 76), (30, 74), (32, 81), (36, 77),
            (38.5, 76), (40, 74)]
    for b, m in tune:
        pluck(b * beat, m, .19, .5, 3.4)
    for name, a, _ in SCENES[1:]:  # a breath of wind and small bells on each change of scene
        q = np.arange(int(1.5 * rate)) / rate
        air = np.convolve(rng.normal(0, 1, len(q)), np.ones(24) / 24, "same") * np.exp(-((q - .75) / .3) ** 2) * .10
        i = int(max(0, a - .5) * rate)
        out[i:i + len(q)] += np.stack([air * np.linspace(1, .4, len(q)), air * np.linspace(.4, 1, len(q))], 1)
        for j, m in enumerate((86, 89, 93, 98)):
            pluck(a + .2 + j * .07, m, .05, .2 + .2 * j, 1.8)
    q = np.arange(int(2.8 * rate)) / rate
    room = rng.normal(0, 1, (len(q), 2)) * (np.exp(-q * 2.3) * np.clip(q / .02, 0, 1))[:, None]
    size = 2 ** int(np.ceil(np.log2(len(out) + len(q))))
    wet = np.fft.irfft(np.fft.rfft(out, size, 0) * np.fft.rfft(room, size, 0) * (np.abs(np.fft.rfftfreq(size, 1 / rate)) < 7000)[:, None], size, 0)[:len(out)]
    mix = (out + wet * .55 * np.abs(out).max() / np.abs(wet).max() * 1.0)[:n]
    q = np.arange(n) / rate
    mix *= (np.clip(q / .15, 0, 1) * np.clip((LONG - q) / 1.8, 0, 1))[:, None]
    mix = np.tanh(mix / np.abs(mix).max() * 1.25) * .8
    with wave.open(path, "wb") as f:
        f.setnchannels(2), f.setsampwidth(2), f.setframerate(rate)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- the film

def one(job):
    i, lang = job
    return frame(i / FPS, lang).tobytes()


def film(lang, pool):
    path = os.path.join(DIST, "reel-sylve-%s.mp4" % lang)
    run = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                            "-i", "-", "-i", os.path.join(DIST, "reel", "music.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-maxrate", "20M", "-bufsize", "40M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    for data in pool.imap(one, [(i, lang) for i in range(int(LONG * FPS))], 4):
        run.stdin.write(data)
    run.stdin.close()
    if run.wait():
        raise SystemExit("ffmpeg failed")
    print(path, os.path.getsize(path) // 1024, "KB")


def prepare():
    folder = os.path.join(DIST, "reel")
    os.makedirs(folder, exist_ok=True)
    if not os.path.exists(os.path.join(folder, "0259.png")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(SHOTS, "overview.mkv"), "-vf", "fps=20", "-frames:v", "259",
                        os.path.join(folder, "%04d.png")], check=True)
    music(os.path.join(folder, "music.wav"))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        for s in sys.argv[2:]:
            frame(float(s), sys.argv[1]).save(os.path.join(DIST, "reel-%s-%s.png" % (sys.argv[1], s)))
    else:
        prepare()
        with Pool(min(16, os.cpu_count() or 4)) as pool:
            for lang in sys.argv[1:] or ("fr", "en"):
                film(lang, pool)
