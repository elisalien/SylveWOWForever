"""Sylve: a vertical reel with its own music, in dist/ (not in the repository, not in the addon).

    python tools/make_reel.py            both languages, 1080 x 1920 and 2160 x 3840, 60 pictures a second
    python tools/make_reel.py fr 4.5     one picture, to look at: dist/reel-fr-4.5.png

Places and sizes are written for 1080 x 1920; everything is drawn twice as large (Z), so slow movements glide by half
pixels and the letters stay sharp. The scene "game" is the real screen of captures/overview.mkv, never enlarged much, without
the name, the level and the places. The other scenes show the pictures of the addon enlarged by whole numbers, with their
real animations, a little faster than in the game.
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
W, H, Z, FPS = 1080, 1920, 2, 60
BEAT = .48333  # the scenes, the entrances and the music keep the same time
LONG = 60 * BEAT
SILVER, SKY, WHITE = (232, 240, 255), (171, 215, 255), (255, 255, 255)

# plain words only: what the theme changes, and which addons it dresses
WORDS = {
    "fr": dict(what="Thème d'interface", wow="pour World of Warcraft: Forever", game="Avec FlareUI et HealKit", bars="Barres d'action", cast="Barre d'incantation", spells=("Pierre de foyer", "Pêche", "Bandage en lin"), tour=("Chat", "Minicarte et quêtes", "Volutes et boutons"),
               box="Fenêtres et infobulles", face="Portraits", addons="Addons compatibles", part="Aussi, en partie :",
               list=(("FlareUI", "barres, chat, minicarte, quêtes, cadres d'unité"), ("HealKit", "cadres de groupe et de raid, mana basse"),
                     ("Bartender4", "boutons des barres d'action"), ("Baganator", "sacs"), ("Mastercraft", "cadres et boutons")),
               title="Forêt", rows=(("Force", "42"), ("Agilité", "57"), ("Intelligence", "120"), ("Esprit", "96")),
               items=(("Cape de mousse", "Dos", "+4 Agilité"), ("Anneau de rosée", "Doigt", "+8 Esprit"), ("Bâton du vieux chêne", "Deux mains", "+12 Intelligence"))),
    "en": dict(what="Interface theme", wow="for World of Warcraft: Forever", game="With FlareUI and HealKit", bars="Action bars", cast="Cast bar", spells=("Hearthstone", "Fishing", "Linen bandage"), tour=("Chat", "Minimap and quests", "Volutes and buttons"),
               box="Windows and tooltips", face="Portraits", addons="Compatible addons", part="Also, in part:",
               list=(("FlareUI", "bars, chat, minimap, quests, unit frames"), ("HealKit", "party and raid frames, low mana"),
                     ("Bartender4", "action bar buttons"), ("Baganator", "bags"), ("Mastercraft", "frames and buttons")),
               title="Forest", rows=(("Strength", "42"), ("Agility", "57"), ("Intellect", "120"), ("Spirit", "96")),
               items=(("Moss cloak", "Back", "+4 Agility"), ("Dew ring", "Finger", "+8 Spirit"), ("Old oak staff", "Two-hand", "+12 Intellect"))),
}
OTHERS = ("Auctionator · AzerothGPS · Better Fishing Forever", "DynamicCam · FrameWorks · Immersion · Lueur", "ItemQuester Forever · OpenMap · Panorama")
# name, first beat, how it comes: a transition lasts one beat, half of it before the cut
CUTS = [("title", 0, None), ("game", 6, "iris"), ("bars", 17, "dive"), ("cast", 25, "left"), ("box", 32, "burst"), ("face", 40, "up"),
        ("addons", 46, "ring"), ("end", 55, "iris")]
SCENES = [(n, b * BEAT, (CUTS[i + 1][1] if i + 1 < len(CUTS) else 60) * BEAT, how) for i, (n, b, how) in enumerate(CUTS)]
SWAP = .30  # half of a transition, in seconds


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


def settle(t, a, b):
    """fast at first, then very slowly to its place"""
    return 1 - (1 - min(1, max(0, (t - a) / (b - a)))) ** 4


def spring(t, a, long=.9):
    """past its place, then back to it"""
    x = (t - a) / long
    return 0 if x <= 0 else 1 if x > 2 else 1 - math.exp(-5.5 * x) * math.cos(8.5 * x)


# ---------------------------------------------------------------- pieces: pictures at the size of the film, places in 1080 x 1920

@lru_cache(None)
def big(name, k, side="tl", index=None):
    """a picture of the addon enlarged k times, without any blur; index: one third of an Fx picture"""
    im = load(name)
    if index is not None:
        w = im.width // 3
        im = im.crop((index * w, 0, index * w + w, im.height))
    for op in {"tl": (), "tr": (0,), "bl": (1,), "br": (0, 1), "bottom": (1,), "left": (2, 1), "right": (2, 1, 0)}[side]:
        im = im.transpose((Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM, Image.ROTATE_90)[op])
    # light has no pixels to show: it stays smooth
    return im.resize((round(im.width * k * Z), round(im.height * k * Z)), Image.NEAREST if index is None else Image.BICUBIC)


def spot(dst, im, x, y):
    x, y = round(x * Z), round(y * Z)
    box = (max(0, x), max(0, y), min(dst.width, x + im.width), min(dst.height, y + im.height))
    return (x, y, box) if box[0] < box[2] and box[1] < box[3] else None


def add(dst, im, x, y, a=1.0):
    """light: the picture is added, as the blend mode ADD of the game"""
    at = spot(dst, im, x, y) if a > .004 else None
    if not at:
        return
    x, y, box = at
    part = im.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
    lit = Image.composite(part.convert("RGB"), Image.new("RGB", part.size), part.getchannel("A").point(lambda v: int(v * min(1, a))))
    dst.paste(ImageChops.add(dst.crop(box), lit), box)


def lay(dst, im, x, y, a=1.0):
    at = spot(dst, im, x, y) if a > .004 else None
    if not at:
        return
    x, y, box = at
    part = im.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
    alpha = part.getchannel("A")
    dst.paste(part.convert("RGB"), box, alpha if a > .995 else alpha.point(lambda v: int(v * a)))


def climb(t, i):
    """ns.climb: three lights one after the other, here 1.5 times faster"""
    q = (t * 1.5 + 1.2) % 8 - i * 1.5
    return 0 if q < 0 or q > 3.6 else ease(q / 1.8 if q < 1.8 else (3.6 - q) / 1.8)


def ornament(dst, name, k, side, x, y, t, a=1.0):
    lay(dst, big(name, k, side), x, y, a)
    for i in range(3):
        add(dst, big(name + "Fx", k, side, i), x, y, climb(t, i) * a)


@lru_cache(48)
def smoke(i, k, mirror):
    im = cell(load("TrailFx_feerie"), i % 32)
    return (flip(im) if mirror else im).resize((256 * k * Z, 128 * k * Z), Image.BICUBIC)


def volute(dst, x, y, k, t, mirror=False, a=1.0):
    f = t * 7
    i, part = int(f), f % 1
    lay(dst, smoke(i, k, mirror), x, y, (1 - part) * a)
    lay(dst, smoke(i + 1, k, mirror), x, y, part * a)
    lay(dst, big("Trail_feerie", k, "tr" if mirror else "tl"), x, y, a)


@lru_cache(None)
def face(size, head=True):
    return ImageFont.truetype(os.path.join(ROOT, "Fonts", "SylveText-%s.ttf" % ("SemiBold" if head else "Medium")), size)


@lru_cache(64)
def words(s, size, color, head=True, glow=True):
    n, pad = size * Z, 40 * Z
    f = face(n, head)
    x0, y0, x1, y1 = f.getbbox(s)
    im = Image.new("RGBA", (x1 - x0 + pad * 2, n * 2 + pad), color + (0,))
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).text((pad - x0, pad // 2), s, font=f, fill=255)
    if glow:
        soft = mask.filter(ImageFilter.GaussianBlur(15 * Z)).point(lambda v: min(255, int(v * .7)))
        im = Image.new("RGBA", im.size, (60, 130, 230, 0))
        im.putalpha(soft)
        dark = Image.new("RGBA", im.size, (4, 8, 26, 0))
        dark.putalpha(mask.filter(ImageFilter.GaussianBlur(5 * Z)).point(lambda v: min(255, int(v * 1.2))))
        im = Image.alpha_composite(im, dark)
    ink = Image.new("RGBA", im.size, color + (0,))
    if glow and size > 50:  # the large letters go from white to moonlight
        v = np.clip((np.arange(im.height) - pad / 2 - n * .25) / (n * .9), 0, 1)[:, None, None]
        shade = np.array(WHITE) * (1 - v) + np.array(color) * (.80, .87, 1) * v
        ink = Image.fromarray(np.broadcast_to(shade, (im.height, im.width, 3)).astype(np.uint8)).convert("RGBA")
    ink.putalpha(mask)
    return Image.alpha_composite(im, ink)


def write(dst, s, y, size, color=SILVER, a=1.0, x=W / 2, head=True, glow=True, anchor="m"):
    if a > .004:
        im = words(s, size, color, head, glow)
        wd = im.width / Z
        lay(dst, im, x - (wd / 2 if anchor == "m" else wd - 40 if anchor == "r" else 40), y - 20, a)


@lru_cache(4)
def glint(w, h):
    """a slanted ray of light, for the letters"""
    y, x = np.mgrid[0:h // 4, 0:w // 4]
    v = np.exp(-(((x + y * .5) * 4 / Z - 130) / 34) ** 2) * 255
    return Image.fromarray(v.astype(np.uint8)).resize((w, h), Image.BICUBIC)


def reveal(dst, s, y, size, t, color=SILVER, x=W / 2, shine=.9):
    """the letters appear from left to right and rise; a ray of light crosses them a moment later"""
    p = (t - .05) / .55
    if p <= 0:
        return
    im = words(s, size, color)
    top = y - 20 + 46 * (1 - settle(t, .05, .9))
    left = x - im.width / Z / 2
    if p < 1.4:
        u = np.clip((p * 1.35 - np.linspace(0, 1, im.width)) / .35, 0, 1) * 255
        veil = Image.fromarray(np.broadcast_to(u.astype(np.uint8), (im.height, im.width)).copy())
        full, im = im, im.copy()
        im.putalpha(ImageChops.multiply(full.getchannel("A"), veil))
    lay(dst, im, left, top)
    q = (t - shine) / .8
    if 0 < q < 1:
        n = 300 * Z
        ray = Image.new("L", im.size)
        ray.paste(glint(n, im.height), (round(-n + (im.width + n) * q), 0))
        letters = Image.new("L", im.size)
        ImageDraw.Draw(letters).text((40 * Z - face(size * Z).getbbox(s)[0], 20 * Z), s, font=face(size * Z), fill=255)
        lit = Image.new("RGBA", im.size, (150, 200, 255, 0))
        lit.putalpha(ImageChops.multiply(ray, letters.filter(ImageFilter.GaussianBlur(2 * Z))))
        add(dst, lit, left, top)


def unfold(dst, name, k, side, x, y, t, p, seed=0):
    """an ornament that opens from its middle to both ends"""
    im = big(name, k, side)
    if p >= 1:
        return ornament(dst, name, k, side, x, y, t + seed)
    half = max(0, p) * im.width / 2
    if half >= 1:
        lay(dst, im.crop((round(im.width / 2 - half), 0, round(im.width / 2 + half), im.height)), x + (im.width / 2 - half) / Z, y)


def title(dst, s, t, y=250, size=80, k=3):
    reveal(dst, s, y, size, t)
    unfold(dst, "DecorBud", k, "bottom", 540 - 32 * k, y + size * 1.45, t, settle(t, .2, 1.0), .4)


def burst(dst, x, y, t, n=46, reach=420, seed=1, flat=1.0):
    """sparks that fly out and die"""
    if not 0 < t < 1.6:
        return
    rng = np.random.default_rng(seed)
    for _ in range(n):
        q, far, r, life = rng.uniform(0, 6.283), rng.uniform(.25, 1) * reach, int(rng.choice((8, 11, 15, 22, 34))), rng.uniform(.7, 1.6)
        if t < life:
            go = 1 - (1 - t / life) ** 3
            add(dst, spark(r), x + math.cos(q) * far * go - r, y + math.sin(q) * far * go * flat + 60 * t * t - r, (1 - t / life) ** 1.3)


@lru_cache(8)
def hoop(thick):
    n = 512
    y, x = np.mgrid[-n:n, -n:n] / n
    d = np.abs(np.hypot(x, y) - .86)
    a = np.exp(-(d / thick) ** 2) * .9 + np.exp(-(d / (thick * 6)) ** 2) * .35
    im = np.zeros((2 * n, 2 * n, 4), np.uint8)
    im[..., :3], im[..., 3] = (170, 212, 255), np.clip(a, 0, 1) * 255
    return Image.fromarray(im)


def ripple(dst, x, y, r, a):
    """a ring of light with the radius r"""
    if r < 4 or a <= .01:
        return
    half = r / .86
    n = round(half * 2 * Z)
    x0, y0 = round((x - half) * Z), round((y - half) * Z)
    box = (max(0, x0), max(0, y0), min(dst.width, x0 + n), min(dst.height, y0 + n))
    if box[0] < box[2] and box[1] < box[3]:
        k = 1024 / n  # only the visible part is enlarged
        part = hoop(.008).resize((box[2] - box[0], box[3] - box[1]), Image.BILINEAR,
                                 box=((box[0] - x0) * k, (box[1] - y0) * k, (box[2] - x0) * k, (box[3] - y0) * k))
        add(dst, part, box[0] / Z, box[1] / Z, a)


# ---------------------------------------------------------------- the night

def noise(seed, cells):
    """soft clouds, 0 to 1"""
    rng, out = np.random.default_rng(seed), np.zeros((H * Z // 4, W * Z // 4))
    for i in range(4):
        n = cells * 2 ** i
        small = Image.fromarray((rng.random((n * 16 // 9 + 1, n + 1)) * 255).astype(np.uint8))
        out += np.asarray(small.resize((out.shape[1], out.shape[0]), Image.BICUBIC), float) / 255 / 2 ** i
    out -= out.min()
    return out / out.max()


@lru_cache(None)
def sky():
    """deep at the top, a breath of blue near the trees, a pale band of stars across it"""
    h, w = H * Z // 4, W * Z // 4
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / h, x / w
    top, mid, low = np.array((4, 7, 22)), np.array((10, 20, 54)), np.array((26, 58, 122))
    im = np.where(y[..., None] < .5, top + (mid - top) * (y[..., None] / .5), mid + (low - mid) * (np.clip(y[..., None] - .5, 0, 1) / .5) ** 1.3)
    band = np.exp(-((y - .62 + .55 * x) / .17) ** 2) * (.25 + .75 * noise(2, 5)) * np.clip(1.25 - y * 1.2, 0, 1)
    im = im + band[..., None] * np.array((26, 38, 74)) + ((noise(8, 3) - .5) * 14)[..., None] * np.array((.5, .8, 1.5)) * (.4 + y[..., None])
    im = np.dstack([np.asarray(Image.fromarray(im[..., c].astype(np.float32), "F").resize((W * Z, H * Z), Image.BICUBIC)) for c in range(3)])
    rng = np.random.default_rng(3)
    im += rng.normal(0, 1.3, (H * Z, W * Z, 1))  # no stripes in the gradient once compressed
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    for _ in range(420):  # the far stars do not move
        v = rng.random() ** 3
        add(im, spark(3 if v < .5 else 5), rng.uniform(0, W), rng.uniform(0, 1350), .12 + .55 * v)
    return im


@lru_cache(None)
def spark(r):
    n = r * Z
    y, x = np.mgrid[-n:n + 1, -n:n + 1] / n
    d = np.hypot(x, y)
    a = np.clip(np.exp(-d * d * 60) + .34 * np.exp(-d * d * 7) * np.clip(1 - d, 0, 1), 0, 1)
    im = np.zeros((2 * n + 1, 2 * n + 1, 4), np.uint8)
    im[..., :3] = np.array((120, 196, 255)) + (np.array(WHITE) - (120, 196, 255)) * np.exp(-d * d * 40)[..., None]
    im[..., 3] = a * 255
    return Image.fromarray(im)


@lru_cache(None)
def halo(r, force):
    """a wide light without a center"""
    n = r * Z // 8
    y, x = np.mgrid[-n:n + 1, -n:n + 1] / n
    a = np.exp(-(x * x + y * y) * 4.5) * np.clip((1 - np.hypot(x, y)) * 3, 0, 1) * force * 255
    im = np.zeros((2 * n + 1, 2 * n + 1, 4), np.uint8)
    im[..., :3], im[..., 3] = (70, 130, 235), a
    return Image.fromarray(im).resize((2 * r * Z, 2 * r * Z), Image.BICUBIC)


@lru_cache(None)
def wide(name, k, soft=False, color=None):
    im = load(name)
    out = Image.new("RGBA", (im.width * (W // (im.width * k) + 3), im.height))
    for x in range(0, out.width, im.width):
        out.paste(im, (x, 0))
    if color:  # only the outline, in one color that thickens toward the ground
        a = np.asarray(out.getchannel("A"), float) / 255
        v = np.linspace(0, 1, out.height)[:, None, None]
        rgb = np.array(color[0]) * (1 - v) + np.array(color[1]) * v
        out = Image.fromarray(np.dstack([np.broadcast_to(rgb, a.shape + (3,)), a * 255]).astype(np.uint8))
        ground = Image.new("RGBA", (out.width, out.height + 90), tuple(color[1]) + (255,))
        ground.paste(out, (0, 0))
        out = ground
    return out.resize((out.width * k * Z, out.height * k * Z), Image.BICUBIC if soft else Image.NEAREST)


SEAL = 1000


@lru_cache(None)
def seal():
    """the seal of the low mana glow, drawn again with fine lines: two rings, the hours, a star of seven, the moons"""
    n = SEAL * Z * 2
    im, soft = Image.new("L", (n, n)), Image.new("L", (n, n))
    d, c, u = ImageDraw.Draw(im), n / 2, n / 1000
    at = lambda r, q: (c + r * u * math.cos(q), c + r * u * math.sin(q))
    ring = lambda r, wd, v: d.ellipse((c - r * u, c - r * u, c + r * u, c + r * u), outline=v, width=round(wd * u))
    ring(440, 2.4, 235), ring(428, 1.0, 130), ring(330, 1.6, 190), ring(212, 1.0, 120)
    for i in range(84):
        q = 2 * math.pi * i / 84
        d.line((*at(428, q), *at(404 if i % 7 == 0 else 417, q)), fill=200 if i % 7 == 0 else 110, width=round(1.4 * u))
    star = [at(330, 2 * math.pi * i / 7 - math.pi / 2) for i in range(7)]
    for i in range(7):
        d.line((*star[i], *star[(i + 3) % 7]), fill=120, width=round(1.1 * u))
        d.ellipse((star[i][0] - 5 * u, star[i][1] - 5 * u, star[i][0] + 5 * u, star[i][1] + 5 * u), fill=255)
    for i in range(8):  # the moon from new to full and back
        q, r = 2 * math.pi * i / 8 - math.pi / 2, 19 * u
        x, y = at(384, q)
        disc = Image.new("L", (n // 16, n // 16))
        e, m = ImageDraw.Draw(disc), n / 32
        e.ellipse((m - r, m - r, m + r, m + r), fill=235)
        off = (i / 4 if i <= 4 else (8 - i) / 4) * 2 * r * (1 if i <= 4 else -1)
        if i != 4:
            e.ellipse((m - r + off, m - r, m + r + off, m + r), fill=30)
            e.ellipse((m - r, m - r, m + r, m + r), outline=150, width=round(1.2 * u))
        disc = disc.rotate(-math.degrees(q) - 90, Image.BICUBIC)
        im.paste(ImageChops.lighter(im.crop((round(x - m), round(y - m), round(x - m) + disc.width, round(y - m) + disc.height)), disc),
                 (round(x - m), round(y - m)))
    im = im.resize((SEAL * Z, SEAL * Z), Image.LANCZOS)
    soft = im.filter(ImageFilter.GaussianBlur(9 * Z)).point(lambda v: min(255, int(v * 1.5)))
    out = Image.new("RGBA", im.size, (112, 168, 255, 0))
    out.putalpha(ImageChops.add(im, soft))
    return out


_rng = np.random.default_rng(11)
STARS = [(_rng.uniform(0, W), _rng.uniform(0, 1250), int(_rng.integers(5, 12)), _rng.uniform(0, 6.3), _rng.uniform(.8, 2.4)) for _ in range(46)]
FLIES = [(_rng.uniform(0, W), _rng.uniform(200, H), int(_rng.choice((8, 11, 15, 22, 34))), _rng.uniform(0, 6.3), _rng.uniform(16, 60),
          _rng.uniform(.4, 1.1)) for _ in range(38)]


def flies(im, t, a=1.0):
    for x, y, r, p, up, speed in FLIES:
        px = x + 46 * math.sin(t * speed + p) + 18 * math.sin(t * speed * 2.3 + p * 2)
        py = (y - up * t - 40) % (H + 80) - 40
        add(im, spark(r), px - r, py - r, a * (.25 + .6 * (.5 + .5 * math.sin(t * 1.7 * speed + p * 3))))


def drift(im, name, k, speed, y, t, a=1.0, add_light=False, **how):
    one = load(name).width * k
    (add if add_light else lay)(im, wide(name, k, **how), -((t * speed) % one), y, a)


# where the seal stands in each scene: the center and how bright. It glides from one to the next
SEALS = dict(title=(800, .62), game=(1000, .0), bars=(960, .34), cast=(985, .50), box=(960, .16), face=(800, .55), addons=(960, .14), end=(800, .62))


@lru_cache(2)
def night(t):
    im = sky().copy()
    for x, y, r, p, s in STARS:
        add(im, spark(r), x - r, y - r, .15 + .65 * (.5 + .5 * math.sin(t * s + p)) ** 2)
    y, force = SEALS["title"]
    for name, a, _, _ in SCENES[1:]:
        k = ramp(t, a - SWAP, a + SWAP)
        y, force = y + (SEALS[name][0] - y) * k, force + (SEALS[name][1] - force) * k
    force *= ramp(t, -.2, 1.4)
    if force > .01:
        add(im, halo(900, .5), 540 - 900, y - 900, force)
        ring = seal().rotate(-t * 7, Image.BICUBIC)
        if t < 2.2:  # at first it is drawn by a hand that goes round
            pie = Image.new("L", (256, 256))
            ImageDraw.Draw(pie).pieslice((-80, -80, 336, 336), -90, -90 + 360 * settle(t, .1, 2.2), fill=255)
            ring.putalpha(ImageChops.multiply(ring.getchannel("A"), pie.resize(ring.size, Image.BICUBIC)))
        add(im, ring, 540 - SEAL / 2, y - SEAL / 2, force)
    # three rows of firs, the near ones darker and faster, with mist between
    drift(im, "Firs_feerie", 2, 5, H - 330, t, .55, color=((30, 62, 126), (34, 72, 142)))
    drift(im, "ManaMist", 3, 22, H - 420, t, .30, True, soft=True)
    drift(im, "Firs_feerie", 3, 10, H - 330, t + 40, .8, color=((16, 36, 84), (18, 42, 96)))
    drift(im, "ManaMist", 3, -31, H - 340, t + 9, .34, True, soft=True)
    drift(im, "Firs_feerie", 4, 18, H - 300, t + 80, 1, color=((7, 14, 38), (4, 8, 24)))
    return im


def base(im, t, y, a):
    """two volutes that come from the sides and meet in the middle"""
    volute(im, 28 - 420 * (1 - a), y, 2, t, False, a)
    volute(im, W - 28 - 512 + 420 * (1 - a), y, 2, t, True, a)


# ---------------------------------------------------------------- the scenes: each draws on the night, at its own time

def name_card(im, t, w):
    reveal(im, "Sylve", 770, 210, t - .15, shine=1.1)
    ripple(im, 540, 800, 60 + 900 * settle(t, .3, 1.7), .7 * (1 - ramp(t, .4, 1.5)))
    burst(im, 540, 640, t - .3, 40, 620, 3)
    reveal(im, w["what"], 1072, 62, t - .55, SKY, shine=1.2)
    a = ramp(t, .85, 1.35)
    write(im, w["wow"], 1158 + 24 * (1 - a), 44, SKY, a, head=False)
    base(im, t, 1370, settle(t, .25, 1.7))


def scene_title(im, t, w):
    k = 5
    unfold(im, "DecorMoon", k, "tl", 540 - 64 * k, 520, t, settle(t, .05, 1.3), 1)
    name_card(im, t, w)


def scene_end(im, t, w):
    a, k = ramp(t, .05, .4), 4
    hold = Image.new("RGBA", (512 * Z, 512 * Z))
    hold.paste(big("Lantern_feerie", k), (128 * Z, 200 * Z))
    drop = 290 - 260 * (1 - spring(t, .05, 1.1))
    add(im, halo(330, 1.0), 540 - 330, drop + 320 - 330, a * (.75 + .2 * math.sin(t * 2.1)))
    swing = 5 * math.sin(t * 1.6) + 16 * math.exp(-t * 1.6) * math.sin(t * 6)
    lay(im, hold.rotate(swing, Image.BICUBIC, center=(256 * Z, 200 * Z)), 540 - 256, drop, a)
    name_card(im, t, w)


@lru_cache(4)
def shot(i):
    raw = Image.open(os.path.join(DIST, "reel", "%04d.png" % i)).convert("RGB")
    im = page.hide(raw.copy())
    # as in make_page.py: what is hidden gives way to what is just beside it
    for box, x, y in (((1731, 106, 1774, 127), 1731, 127), ((1731, 106, 1748, 127), 1715, 127), ((1735, 196, 1757, 218), 1714, 215),
                      ((1682, 272, 1712, 291), 1624, 272), ((1682, 272, 1712, 291), 1652, 272)):
        im.paste(raw.crop(box), (x, y))
    d = ImageDraw.Draw(im)  # a clean disc where the level was
    d.ellipse((244, 469, 270, 495), fill=(16, 20, 32), outline=(84, 98, 128))
    return im


def screen(t, box, w, h):
    """a part of the capture, w x h on the film; 20 pictures a second melt into 60"""
    f = 1 + min(256, 20 + t * 20)
    a, b = shot(int(f)), shot(int(f) + 1)
    size = (round(w * Z), round(h * Z))
    a, b = (s.resize(size, Image.LANCZOS, box=box) for s in (a, b))
    return Image.blend(a, b, f % 1).filter(ImageFilter.UnsharpMask(1.6, 60, 2)).convert("RGBA")


def frame_of(im, x, y, w, h, t, a, moon=True):
    """a thin silver line and the ornaments of a window round a picture"""
    d = ImageDraw.Draw(im, "RGBA")
    for off, color in ((3, (4, 8, 24)), (2, (146, 172, 214)), (1, (200, 220, 246)), (0, (4, 8, 24))):
        d.rectangle(((x - off) * Z, (y - off) * Z, (x + w + off) * Z - 1, (y + h + off) * Z - 1), outline=color + (int(255 * a),), width=Z)
    k = 2
    out = 12.5 * k + 1
    for side, px, py in (("tl", x - out, y - out), ("tr", x + w - 64 * k + out, y - out), ("bl", x - out, y + h - 64 * k + out),
                         ("br", x + w - 64 * k + out, y + h - 64 * k + out)):
        ornament(im, "DecorCorner", k, side, px, py, t, a)
    if moon:
        ornament(im, "DecorMoon", k, "tl", x + w / 2 - 64 * k, y - 34.5 * k, t, a)
    ornament(im, "DecorBud", k, "bottom", x + w / 2 - 32 * k, y + h - 11 * k, t, a)


# the parts of the screen that the lower picture shows: left, top, width (16:9), all inside 1920 x 1080
STOPS = ((0, 680, 700), (1420, 34, 500), (330, 811, 478))


def scene_game(im, t, w):
    title(im, w["game"], t, 170, 66)
    a, s = ramp(t, .1, .45), spring(t, .1, 1.0)
    x, y, wd, hg = 50, 455 + 240 * (1 - s), 980, 551.25
    lay(im, screen(t, (0, 0, 1920, 1080), wd, hg), x, y, a)
    frame_of(im, x, y, wd, hg, t, a)
    # a silver frame travels on the whole screen; below, what it shows
    marks = [BEAT * b for b in (2, 5, 8)]
    at, rushed = list(STOPS[0]), 0
    for i in (1, 2):
        k = ramp(t, marks[i] - .28, marks[i] + .28)
        rushed += 4 * k * (1 - k)
        at = [u + (v - u) * k for u, v in zip(at, STOPS[i])]
    b = ramp(t, marks[0] - .35, marks[0] + .05)
    left, top, span = at
    q = wd / 1920
    d = ImageDraw.Draw(im, "RGBA")
    if b > 0:
        rx, ry, rw, rh = x + left * q, y + top * q, span * q, span * 9 / 16 * q
        for off, color in ((3, (4, 8, 24, 200)), (2, (255, 255, 255, 255)), (1, (171, 215, 255, 255)), (0, (4, 8, 24, 200))):
            d.rectangle(((rx - off) * Z, (ry - off) * Z, (rx + rw + off) * Z - 1, (ry + rh + off) * Z - 1), outline=color[:3] + (int(color[3] * b),), width=Z)
        y2 = 1105 + 260 * (1 - spring(t, marks[0] - .35, 1.0))
        for cx, cx2 in ((rx, x), (rx + rw, x + wd)):  # two threads of light tie them
            d.line((cx * Z, (ry + rh) * Z, cx2 * Z, y2 * Z), fill=(171, 215, 255, int(110 * b)), width=Z)
        lay(im, smear(screen(t, (left, top, left + span, top + span * 9 / 16), wd, hg), True, 1 + 60 * rushed), x, y2, b)
        frame_of(im, x, y2, wd, hg, t + 2, b, False)
        for i, s in enumerate(w["tour"]):
            end = marks[i + 1] - .3 if i < 2 else 99
            v = ramp(t, marks[i] - .05, marks[i] + .25) * (1 - ramp(t, end, end + .25))
            if v > 0:
                write(im, s, 1700 + 26 * (1 - v), 54, SKY, v)


@lru_cache(None)
def buttons(k):
    raw = page.hide(Image.open(os.path.join(SHOTS, "overview.png")).convert("RGBA"))
    im = Image.new("RGBA", ((1498 - 411) * k * Z, 88 * k * Z))
    for box in page.BARS + page.MENU:
        piece = raw.crop(box)
        piece = piece.resize((piece.width * k * Z, piece.height * k * Z), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2 * Z, 70, 2))
        mask = Image.new("L", piece.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, piece.width - 1, piece.height - 1), 4 * k * Z if box in page.MENU else 0, fill=255)
        im.paste(piece, ((box[0] - 411) * k * Z, (box[1] - 990) * k * Z), mask)
    return im


def march(im, row, x, y, k, t, back):
    """the buttons fall into their places one after the other"""
    wide_row = row.width / (k * Z)
    for top, low, shift in ((0, 46, 16), (46, 88, 0)):
        n = 0
        left = shift - 43.33
        while left < wide_row:
            x0, x1 = max(0, left), min(wide_row, left + 43.33)
            px = x + x0 * k
            left += 43.33
            if x1 <= x0 or px > W or px + 44 * k < 0:
                continue
            order = (W - px) / 130 if back else px / 130
            p = spring(t, .12 + .055 * order + (.06 if top else 0), .8)
            if p > 0:
                piece = row.crop((round(x0 * k) * Z, top * k * Z, round(x1 * k) * Z, low * k * Z))
                lay(im, piece, x + round(x0 * k), y + top * k - 150 * (1 - p), min(1, p * 1.6))
            n += 1


def scene_bars(im, t, w):
    k = 3
    row = buttons(k)
    wide_row, p = row.width / Z, settle(t, 0, 1.4)
    # the two ends of the same bar, above and below the name: they glide in opposite directions
    x, y = round((30 - 62 * t - 700 * (1 - p)) * Z) / Z, 330
    volute(im, x, y, k, t)
    march(im, row, x + 239 * k, y + 38 * k, k, t, False)
    x, y = round((W - 30 + 62 * t + 700 * (1 - p)) * Z) / Z, 1150
    volute(im, x - 256 * k, y, k, t + 1.7, True)
    march(im, row, x - 239 * k - wide_row, y + 38 * k, k, t - .15, True)
    title(im, w["bars"], t - .25, 850, 112, 4)


@lru_cache(None)
def tube(wd, hg, color):
    a = np.asarray(load("CastFill").convert("RGB").resize((wd * Z, hg * Z), Image.BICUBIC), float) * color
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")


@lru_cache(None)
def threads(hg):
    im = load("CastMist")
    out = Image.new("RGBA", (im.width * 2, im.height))
    out.paste(im, (0, 0)), out.paste(im, (im.width, 0))
    return out.resize((out.width * 3 * Z, hg * Z), Image.BICUBIC)


def castbar(im, y, t, s, color, shown, full, t0, seed):
    """one cast bar: `shown` seconds on its counter, `full` the filled part"""
    k, wd, hg = 3, 820, 84
    a, p = ramp(t, t0, t0 + .3), spring(t, t0, .9)
    if a <= 0:
        return
    x = (W - wd) / 2 + (1 - p) * (520 if seed % 2 else -520)
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle(((x - 3) * Z, (y - 3) * Z, (x + wd + 3) * Z - 1, (y + hg + 3) * Z - 1), fill=(6, 10, 26, int(235 * a)))
    n = round(wd * full * Z)
    if n > 0:
        lay(im, tube(wd, hg, color).crop((0, 0, n, hg * Z)), x, y, a)
        off = round((t * 60 + seed * 400) % 1536) * Z
        add(im, threads(hg).crop((off, 0, off + min(n, 1536 * Z), hg * Z)), x, y, .42 * a)
        add(im, spark(120), x + n / Z - 120, y + hg / 2 - 120, a * .9)
    for off, c in ((9, (6, 10, 28)), (7, (110, 136, 182)), (5, (196, 216, 244)), (3, (6, 10, 28))):
        d.rectangle(((x - off) * Z, (y - off) * Z, (x + wd + off) * Z - 1, (y + hg + off) * Z - 1), outline=c + (int(255 * a),), width=2 * Z)
    unfold(im, "DecorMoon", k, "tl", x + wd / 2 - 64 * k, y - 6 - 37 * k, t, settle(t, t0 + .2, t0 + 1.0), seed)
    ornament(im, "DecorTip", k, "tl", x - 6 - 22 * k, y + hg / 2 - 20 * k, t + seed, a)
    ornament(im, "DecorTip", k, "tr", x + wd + 6 - 10 * k, y + hg / 2 - 20 * k, t + seed, a)
    write(im, s, y + 11, 46, WHITE, a, x + 28, False, True, "l")
    write(im, "%.1f" % shown, y + 11, 46, WHITE, a, x + wd - 28, False, True, "r")
    return x


def scene_cast(im, t, w):
    title(im, w["cast"], t, 330, 88)
    end = 7 * BEAT - SWAP  # the hearthstone is ready when the scene ends
    left = max(0, end - t)
    castbar(im, 760, t, w["spells"][0], (.46, .66, 1.0), left, 1 - left / 10, .1, 0)
    run = max(0, 16.4 - t)
    castbar(im, 1045, t, w["spells"][1], (.42, .88, .98), run, run / 20, .1 + BEAT / 2, 1)
    left = max(0, 1 - max(0, t - .6) / 2.0)
    castbar(im, 1330, t, w["spells"][2], (.60, .70, .98), left * 3, 1 - left, .1 + BEAT, 2)
    burst(im, 950, 1372, t - 2.6, 34, 300, 9)


BOX = (288, 268)


@lru_cache(None)
def pane(k):
    im = Image.new("RGBA", (BOX[0] + 60, BOX[1] + 80))
    window(im, ImageDraw.Draw(im), 30, 44, BOX[0], BOX[1], "", 0, face=False)
    return im.resize((im.width * k * Z, im.height * k * Z), Image.NEAREST)


@lru_cache(None)
def note(k, color, lit=False):
    im = Image.new("RGBA", (200, 90))
    tip(im, ImageDraw.Draw(im), 4, 4, 190, [("", color)] * 3, color)
    return im.resize((im.width * k * Z, im.height * k * Z), Image.NEAREST)


def scene_box(im, t, w):
    k = 3
    title(im, w["box"], t, 170, 72)
    # the window opens from its middle line
    p = settle(t, .05, .95)
    x0, y0 = (W - (BOX[0] + 60) * k) / 2, 420
    whole = pane(k)
    half = whole.height / 2 * p
    lay(im, whole.crop((0, round(whole.height / 2 - half), whole.width, round(whole.height / 2 + half))), x0, y0 + (whole.height / 2 - half) / Z, ramp(t, .05, .3))
    a = ramp(t, .8, 1.1)
    # the same places as arabesque() of make_ingame.py; only the light is laid again
    x, y, wd, hg = 25, 39, BOX[0] + 10, BOX[1] + 10
    for name, side, px, py in (("DecorCorner", "tl", x - 6, y - 6), ("DecorCorner", "tr", x + wd - 58, y - 6),
                               ("DecorCorner", "bl", x - 6, y + hg - 58), ("DecorCorner", "br", x + wd - 58, y + hg - 58),
                               ("DecorBud", "left", x - 15, y + hg // 2 - 32),
                               ("DecorBud", "right", x + wd - 17, y + hg // 2 - 32), ("DecorMoon", "tl", x + wd // 2 - 64, y - 29)):
        for i in range(3):
            add(im, big(name + "Fx", k, side, i), x0 + px * k, y0 + py * k, climb(t, i) * a)
    left, edge = x0 + 62 * k, x0 + (BOX[0] - 4) * k
    write(im, w["title"], y0 + 47 * k, 42, SKY, ramp(t, .4, .7), glow=False)
    for i, (s, n) in enumerate(w["rows"]):
        t0 = .45 + .12 * i
        b, go = ramp(t, t0, t0 + .3), 90 * (1 - settle(t, t0, t0 + .7))
        write(im, s, y0 + (84 + 27 * i) * k, 50, SKY, b, left - 30 - go, False, False, "l")
        v = str(round(int(n) * settle(t, t0, t0 + 1.1)))  # the numbers count up
        write(im, v, y0 + (84 + 27 * i) * k, 50, WHITE, b, edge + go, False, False, "r")
    # three tooltips, one on each beat, with the color of their rarity
    colors = ((30, 255, 0), (60, 140, 255), (190, 90, 255))
    for i, (tx, ty) in enumerate(((36, 990), (444, 1145), (220, 1372))):
        t0 = BEAT * (3 + i) - .08
        b, p = ramp(t, t0, t0 + .14), spring(t, t0, .7)
        if b <= 0:
            continue
        ty += 130 * (1 - p) + 5 * math.sin(t * 1.7 + i * 2)
        add(im, halo(420, .7), tx + 300 - 420, ty + 130 - 420, .8 * math.exp(-max(0, t - t0) * 2.2))
        lay(im, note(k, colors[i]), tx, ty, b)
        add(im, note(k, colors[i]), tx, ty, .7 * math.exp(-max(0, t - t0) * 6))
        burst(im, tx + 300, ty + 130, t - t0, 18, 420, 20 + i, .6)
        for j, s in enumerate(w["items"][i]):
            write(im, s, ty + (8 + 19 * j) * k, 42, colors[i] if j == 0 else WHITE, b, tx + 16 * k, j == 0, False, "l")


@lru_cache(None)
def beast(k):
    """the real face of captures/target.png; its ring and its level are drawn again, sharp, with the same sizes and colors"""
    side, n = 128, 128 * k * Z
    raw = Image.open(os.path.join(SHOTS, "target.png")).convert("RGB").crop((323 - 64, 138 - 64, 323 + 64, 138 + 64))
    raw = raw.resize((n, n), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.1 * k * Z, 60, 1)).convert("RGBA")
    y, x = np.mgrid[0:n, 0:n] / (k * Z) - side / 2

    def ring(cx, cy, r, thick, fill):
        d = np.hypot(x - cx, y - cy)
        cover = lambda v: np.clip(v * k * Z + .5, 0, 1)
        u = np.clip((d - (r - thick)) / thick, 0, 1)
        shine = (.35 + .65 * np.sin(np.pi * u) ** 1.5) * (.86 - .22 * (y - cy) / r)
        rgb = np.array((150, 178, 224)) * shine[..., None]
        out = np.dstack([rgb, cover(r - d) * 255])
        inner = cover(r - thick - d)[..., None]
        out[..., :3] = out[..., :3] * (1 - inner) + np.array(fill or (0, 0, 0)) * inner
        if not fill:
            out[..., 3] *= 1 - inner[..., 0]
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    m = Image.fromarray((np.clip((39 - np.hypot(x, y - .6)) * k * Z, 0, 1) * 255).astype(np.uint8))
    im = Image.new("RGBA", (n, n))
    im.paste(raw, (0, 0), m)
    im.alpha_composite(ring(0, .6, 42.5, 5.2, None))
    level = ring(28.7, 34, 20.5, 3.2, (18, 24, 38))
    f = face(round(17.5 * k * Z))
    ImageDraw.Draw(level).text((n / 2 + 28.7 * k * Z, n / 2 + 34 * k * Z), "31", font=f, fill=(64, 208, 74), anchor="mm")
    return im, level


def scene_face(im, t, w):
    # the low mana glow of the addon rises from the bottom
    a = ramp(t, .1, 1.0)
    for name, k, speed, force in (("ManaMist", 4, 60, .9), ("ManaWisps", 3, -110, .8), ("ManaWisps", 2, 160, .6)):
        drift(im, name, k, speed, H - load(name).height * k + 160 * (1 - a), t, force * a, True, soft=True)
    b, cy, k = ramp(t, 0, .3), 800 + 6 * math.sin(t * 1.8), 4
    # the ring of the vine has a radius of 64.5 pixels in its picture, the ring of the portrait 42.5: 4 x 64.5 = 6.07 x 42.5
    zoom = 6
    portrait, level = beast(zoom)
    add(im, halo(520, .8), 540 - 520, cy - 520, b)
    ripple(im, 540, cy, 260 + 700 * settle(t, .1, 1.4), .8 * (1 - ramp(t, .1, 1.1)))
    grow = .55 + .45 * spring(t, .0, .9)

    def sized(p):
        return p if abs(grow - 1) < .002 else p.resize((round(p.width * grow),) * 2, Image.BICUBIC)
    lay(im, sized(portrait), 540 - 64 * zoom * grow, cy - 64 * zoom * grow, b)
    # the vine grows along the ring, from the level to the leaf at the other end, with a light at its tip
    go = ramp(t, .35, 1.6)
    if go > 0:
        sweep = Image.new("L", (256, 256))
        ImageDraw.Draw(sweep).pieslice((-200, -200, 456, 456), 38 - 175 * go, 60, fill=255)
        sweep = sweep.filter(ImageFilter.GaussianBlur(3)).resize((256 * k * Z,) * 2, Image.BICUBIC)
        vine = big("DecorHalo", k).copy()
        vine.putalpha(ImageChops.multiply(vine.getchannel("A"), sweep))
        lay(im, vine, 540 - 128 * k, cy - 128 * k + .6 * zoom, b)
        q = math.radians(38 - 175 * go)
        add(im, spark(110), 540 + 66 * k * math.cos(q) - 110, cy + 66 * k * math.sin(q) - 110, min(1, go * 6) * (1 - ramp(t, 1.45, 1.75)))
        burst(im, 540 + 66 * k * math.cos(math.radians(-130)), cy + 66 * k * math.sin(math.radians(-130)), t - 1.5, 36, 360, 31)
        for i in range(3):
            add(im, big("DecorHaloFx", k, "tl", i), 540 - 128 * k, cy - 128 * k + .6 * zoom, climb(t * 1.5 - .4, i) * ramp(t, 1.3, 1.7))
    lay(im, sized(level), 540 - 64 * zoom * grow, cy - 64 * zoom * grow, b)
    title(im, w["face"], t - .3, 1250, 112, 4)


@lru_cache(None)
def card(wd, hg):
    """a night blue plate with a silver line; the twigs of the small frames on two of its corners"""
    pad, k = 40, 2
    im = Image.new("RGBA", ((wd + 2 * pad) * Z, (hg + 2 * pad) * Z))
    d = ImageDraw.Draw(im)
    x, y = pad * Z, pad * Z
    for i in range(hg * Z):
        v = i / (hg * Z)
        d.line((x, y + i, x + wd * Z, y + i), fill=(int(14 + 10 * (1 - v)), int(26 + 20 * (1 - v)), int(66 + 34 * (1 - v)), 225))
    for off, c in ((3, (4, 8, 24, 255)), (2, (128, 154, 200, 255)), (1, (206, 224, 248, 255)), (0, (4, 8, 24, 255))):
        d.rectangle((x - off * Z, y - off * Z, x + (wd + off) * Z - 1, y + (hg + off) * Z - 1), outline=c, width=Z)
    out = (9.5 * k + 1)
    for side, px, py in (("tl", pad - out, pad - out), ("br", pad + wd - 32 * k + out, pad + hg - 32 * k + out)):
        im.alpha_composite(big("DecorTwig", k, side), (round(px * Z), round(py * Z)))
    return im


def scene_addons(im, t, w):
    title(im, w["addons"], t, 170, 84)
    wd, hg = 900, 158
    for i, (name, what) in enumerate(w["list"]):
        t0 = .25 + BEAT / 2 * i
        b, p = ramp(t, t0, t0 + .2), spring(t, t0, .85)
        if b <= 0:
            continue
        x, y = 90 + (1 - p) * (-700 if i % 2 == 0 else 700), 420 + 186 * i
        lay(im, card(wd, hg), x - 40, y - 40, b)
        add(im, card(wd, hg), x - 40, y - 40, .8 * math.exp(-max(0, t - t0) * 5))
        q = (t - t0 - .5) / .7  # a ray crosses the plate
        if 0 < q < 1:
            ray = Image.new("RGBA", (wd * Z, hg * Z), (90, 140, 230, 0))
            m = Image.new("L", ray.size)
            m.paste(glint(300 * Z, hg * Z), (round((-300 + (wd + 300) * q) * Z), 0))
            ray.putalpha(m.point(lambda v: v // 2))
            add(im, ray, x, y)
        write(im, name, y + 14, 58, SILVER, b, x + 50, anchor="l")
        write(im, what, y + 90, 36, SKY, b, x + 50, head=False, anchor="l")
        add(im, spark(60), x + wd - 70 - 60, y + hg / 2 - 60, b * (.45 + .3 * math.sin(t * 3 + i)))
    t0 = .25 + BEAT / 2 * 5
    a, up = ramp(t, t0, t0 + .4), 40 * (1 - settle(t, t0, t0 + .9))
    write(im, w["part"], 1385 + up, 38, SILVER, a)
    for i, s in enumerate(OTHERS):
        write(im, s, 1440 + 48 * i + up, 34, SKY, a, head=False)


# ---------------------------------------------------------------- from one scene to the next

def smear(im, across, n):
    """a blur along one direction, as a fast camera makes it"""
    if n < 2:
        return im
    size = (max(8, round(im.width / n)), im.height) if across else (im.width, max(8, round(im.height / n)))
    return im.resize(size, Image.BOX).resize(im.size, Image.BICUBIC)


def closer(im, k, x=540, y=960):
    """the camera nearer by k, toward x, y"""
    if k <= 1.0005:
        return im
    w, h = im.width / k, im.height / k
    left, top = x * Z * (1 - 1 / k), y * Z * (1 - 1 / k)
    return im.resize(im.size, Image.BILINEAR, box=(left, top, left + w, top + h))


def rush(im, k, x, y, force):
    """nearer, with the trails of a fast move"""
    if force <= .02:
        return closer(im, k, x, y)
    n, w0, h0 = 20, W // 2, H // 2
    small, total = im.resize((w0, h0), Image.BOX), None
    for i in range(n):  # many thin layers: a trail, not copies
        z = k * (1 + force * i / n)
        left, top = x / 2 * (1 - 1 / z), y / 2 * (1 - 1 / z)
        a = np.asarray(small.resize((w0, h0), Image.BILINEAR, box=(left, top, left + w0 / z, top + h0 / z)), np.float32)
        total = a if total is None else total + a
    trail = Image.fromarray((total / n).astype(np.uint8)).resize(im.size, Image.BICUBIC)
    return Image.blend(closer(im, k, x, y), trail, min(1, force * 5))


def hole(x, y, r, soft=3):
    m = Image.new("L", (W * Z // 4, H * Z // 4))
    q = Z / 4
    ImageDraw.Draw(m).ellipse(((x - r) * q, (y - r) * q, (x + r) * q, (y + r) * q), fill=255)
    return m.filter(ImageFilter.GaussianBlur(soft)).resize((W * Z, H * Z), Image.BICUBIC)


FAR = math.hypot(540, 1120)


def swap(old, new, how, p):
    """p goes from 0 to 1; old and new are whole pictures"""
    if how in ("left", "up"):
        go = p * p * p * (p * (6 * p - 15) + 10)
        speed = 30 * p * p * (1 - p) ** 2 / 1.875
        across = how == "left"
        size = old.width if across else old.height
        n = round(go * size)
        both = Image.new("RGB", old.size)
        both.paste(old, (-n, 0) if across else (0, -n))
        both.paste(new, (size - n, 0) if across else (0, size - n))
        return smear(both, across, 1 + 34 * speed)
    if how == "dive":  # into the volutes of the lower picture, out in front of the large ones
        go = p * p
        a = rush(old, 1 + 2.4 * go, 420, 1600, .45 * p)
        b = rush(new, 1 + .5 * (1 - p) ** 2, 540, 960, .30 * (1 - p))
        return Image.blend(a, b, ramp(p, .5, .8))
    if how == "burst":  # the spell is ready: light, then the next scene in the ring that spreads
        x, y, r = 540, 802, FAR * 1.05 * p ** 1.7
        im = Image.composite(new, rush(old, 1 + .16 * p, x, y, .12 * p), hole(x, y, r, 5))
        ripple(im, x, y, r, 1)
        ripple(im, x, y, r * .8, .5 * (1 - p))
        flash = math.exp(-((p - .12) / .14) ** 2)
        add(im, halo(900, 1.0), x - 900, y - 900, flash)
        burst(im, x, y, p * SWAP * 2 + .05, 70, 900, 5)
        return im
    if how == "ring":  # through the ring of the portrait
        x, y, k = 540, 800, 1 + 5.5 * p ** 2.2
        r = 222 * k * (.25 + .75 * ramp(p, 0, .45))
        a = rush(old, k, x, y, .35 * p)
        im = Image.composite(new, a, hole(x, y, min(r, FAR * 1.1) * ramp(p, .05, .3) + .1, 4))
        ripple(im, x, y, r, ramp(p, .1, .3) * .7)
        return im
    x, y, r = 540, 800, FAR * 1.05 * p ** 1.6  # iris: from the moon
    im = Image.composite(new, rush(old, 1 + .22 * p * p, x, y, .10 * p), hole(x, y, r))
    ripple(im, x, y, r, 1)
    return im


@lru_cache(None)
def edges():
    """the corners of the picture are a little darker"""
    y, x = np.mgrid[0:H * Z // 4, 0:W * Z // 4]
    d = np.hypot((x / (W * Z / 4) - .5) * .85, y / (H * Z / 4) - .5)
    v = Image.fromarray((255 * (1 - .42 * np.clip((d - .33) / .4, 0, 1) ** 1.6)).astype(np.uint8)).resize((W * Z, H * Z), Image.BICUBIC)
    return Image.merge("RGB", (v, v, v))


def bloom(im):
    """what shines spreads a little light around it"""
    small = im.resize((W * Z // 8, H * Z // 8), Image.BOX).point(lambda v: max(0, v - 120) * 1.4)
    soft = Image.blend(small.filter(ImageFilter.GaussianBlur(4)), small.filter(ImageFilter.GaussianBlur(14)), .5)
    return ImageChops.add(im, soft.point(lambda v: v * .55).resize(im.size, Image.BICUBIC))


def look(i, t, lang):
    """a scene on its night; it starts a little before its cut, so nothing is empty when it comes"""
    name, a, b, _ = SCENES[i]
    im = night(t).copy()
    globals()["scene_" + name](im, t - a + (SWAP * .75 if i else 0), WORDS[lang])
    flies(im, t, .9)
    return closer(im, 1 + .035 * (t - a + SWAP) / (b - a), 540, 900)  # the camera never stands still


def frame(t, lang):
    now = max(i for i, s in enumerate(SCENES) if s[1] <= t or i == 0)
    im = None
    for i in range(1, len(SCENES)):
        cut = SCENES[i][1]
        if abs(t - cut) < SWAP:
            im = swap(look(i - 1, t, lang), look(i, t, lang), SCENES[i][3], (t - cut + SWAP) / (2 * SWAP))
    im = ImageChops.multiply(bloom(im or look(now, t, lang)), edges())
    black = max(1 - ramp(t, -.25, .3), ramp(t, LONG - .7, LONG - .05))
    return Image.blend(im, Image.new("RGB", im.size, (2, 3, 10)), black) if black > 0 else im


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

    beat = BEAT
    chords = [(38, 57, 62, 65, 69), (34, 53, 58, 62, 69), (41, 57, 60, 65, 72), (36, 55, 60, 64, 74), (38, 57, 62, 65, 69), (34, 53, 58, 62, 69), (38, 57, 62, 65, 74), (38, 57, 62, 65, 69)]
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
            (38.5, 76), (40, 77), (44, 81), (47, 79), (48, 81), (51, 76), (52, 74)]
    for b, m in tune:
        pluck(b * beat, m, .19, .5, 3.4)
    def drum(at, low, force, long=.5):
        q = np.arange(int(long * rate)) / rate
        s = np.sin(2 * np.pi * (low * q + (low * 1.6) * .035 * (1 - np.exp(-q / .035)))) * np.exp(-q * 9) * np.clip(q / .002, 0, 1) * force
        i = int(at * rate)
        if i < n:
            out[i:i + len(s)] += s[:len(out) - i, None]

    def shake(at, force, pan):
        q = np.arange(int(.09 * rate)) / rate
        s = np.diff(rng.normal(0, 1, len(q) + 1)) * np.exp(-q * 55) * np.clip(q / .004, 0, 1) * force
        i = int(at * rate)
        out[i:i + len(s)] += np.stack([s * (1 - pan), s * pan], 1)
    for i in range(6, 55):  # a soft pulse from the first cut to the last
        if i % 4 == 0:
            drum(i * beat, 52, .42)
        if i % 4 == 3:
            drum((i + .5) * beat, 52, .24)
        if i % 4 == 2:
            drum(i * beat, 92, .13, .35)
        shake((i + .5) * beat, .035, .65), shake(i * beat, .016, .35)
        if i % 2:
            shake((i + .75) * beat, .014, .5)
    for name, a, _, _ in SCENES[1:]:  # a breath of wind and small bells on each change of scene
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

FOLDER = os.path.join(DIST, "reel")
STEP = 30  # pictures in one piece of the film: the pieces are drawn at the same time, then put end to end
SIZES = {"": (W, H, ["-preset", "slow", "-crf", "15"]), "-4k": (W * Z, H * Z, ["-preset", "medium", "-crf", "18"])}


def piece(job):
    langs, first = job  # both languages at once: they share the night
    runs, count = [], min(STEP, round(LONG * FPS) - first)
    for lang in langs:
        for size, (w, h, how) in SIZES.items():
            run = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(FPS), "-i", "-",
                   "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", *how, "-threads", "2", "-pix_fmt", "yuv420p",
                   "-x264-params", "aq-mode=3:deblock=-1,-1", "-g", str(STEP), "-colorspace", "bt709", "-color_primaries", "bt709",
                   "-color_trc", "bt709", "-video_track_timescale", "60000", os.path.join(FOLDER, "%s%s-%05d.mp4" % (lang, size, first))]
            runs.append((lang, (w, h), subprocess.Popen(run, stdin=subprocess.PIPE)))
    for i in range(first, first + count):
        done = {lang: frame(i / FPS, lang) for lang in langs}
        for lang, size, run in runs:
            im = done[lang]
            run.stdin.write((im if im.size == size else im.resize(size, Image.BOX)).tobytes())
    for _, _, run in runs:
        run.stdin.close()
        if run.wait():
            raise SystemExit("ffmpeg failed")


def join(lang, firsts):
    for size in SIZES:
        path, names = os.path.join(DIST, "reel-sylve-%s%s.mp4" % (lang, size)), os.path.join(FOLDER, "%s%s.txt" % (lang, size))
        with open(names, "w") as f:
            f.writelines("file '%s%s-%05d.mp4'\n" % (lang, size, i) for i in firsts)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", names, "-i", os.path.join(FOLDER, "music.wav"),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", path], check=True)
        print(path, os.path.getsize(path) // 1024, "KB")


def prepare():
    os.makedirs(FOLDER, exist_ok=True)
    if not os.path.exists(os.path.join(FOLDER, "0259.png")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(SHOTS, "overview.mkv"), "-vf", "fps=20", "-frames:v", "259",
                        os.path.join(FOLDER, "%04d.png")], check=True)
    music(os.path.join(FOLDER, "music.wav"))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        for s in sys.argv[2:]:
            frame(float(s), sys.argv[1]).save(os.path.join(DIST, "reel-%s-%s.png" % (sys.argv[1], s)))
    else:
        prepare()
        langs, firsts = sys.argv[1:] or ["fr", "en"], range(0, round(LONG * FPS), STEP)
        with Pool(min(16, os.cpu_count() or 4)) as pool:
            for _ in pool.imap_unordered(piece, [(langs, i) for i in firsts], 1):
                pass
        for lang in langs:
            join(lang, firsts)
