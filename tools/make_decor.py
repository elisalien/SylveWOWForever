"""The ornaments that Sylve hangs on the frames of the other addons, in the colors of the feerie palette.

DecorCorner  64 x 64    a corner of a large frame (top left; the game mirrors it): the border runs through (12, 12)
DecorMoon    128 x 48   middle of the top border, which runs through y = 34
DecorHalo    256 x 256  round a portrait whose ring has a radius of 64 (portrait on the right; the game mirrors it)
Decor*Fx     three pictures side by side: the light on the first, second and last third of the stems. The game
             fades them one after the other, so the light seems to climb without any picture being swapped.
DecorBud     64 x 32    middle of a side; the border runs through y = 21
DecorTwig    32 x 32    a corner of a small frame (HealKit); the border runs through (9.5, 9.5)
DecorTip     32 x 40    the left end of a cast bar (the game mirrors it); the border runs through x = 22
CastFill     256 x 32   the filling of a cast bar, in greys that the game tints with the color of the spell
CastMist     512 x 32   the smoke that drifts in it, added; it repeats along x
Edge-Tip, Edge-Dialog   the same for the game's old borders, which most addons use
Edge-FlareUI-*.tga      the borders that FlareUI draws, same thickness and same place, in greys that the game tints
"""
import math
import os

import numpy as np
from PIL import Image, ImageFilter

import make_media as mm
from make_media import (PHI, Canvas, ball, blade, crescent, edgefile, moonring, reach, rounded, span, spark, sprout, stem,
                        stone, stroke, whip)

P = mm.Pal("feerie")


def light(size, paths, points):
    """three glowing thirds of the stems, on see-through"""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    out = Image.new("RGBA", (w * 3, h))
    for k in range(3):
        a = np.zeros((h, w))
        for path in paths:
            path = mm.resample(path, 1.0)
            t = np.linspace(0, 1, len(path))
            for (x, y), u in zip(path, t):
                force = math.exp(-((u - (k + .5) / 3) / .15) ** 2)
                if force > .03:
                    q = (xx - x) ** 2 + (yy - y) ** 2
                    a = np.maximum(a, force * (.80 * np.exp(-q / 2.2) + .34 * np.exp(-q / 26)))
        for x, y, r in points[k]:
            q = (xx - x) ** 2 + (yy - y) ** 2
            rays = np.exp(-np.abs(xx - x) * 1.6 - np.abs(yy - y) / r) + np.exp(-np.abs(yy - y) * 1.6 - np.abs(xx - x) / r)
            a = np.maximum(a, np.clip(np.exp(-q / 2.4) + .8 * rays + .3 * np.exp(-q / (r * r * 3)), 0, 1))
        edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        a = np.clip(a, 0, 1) * np.clip(edge / 4, 0, 1)  # nothing may be cut by the border of the picture
        rgb = np.zeros((h, w, 4), np.uint8)
        cold, white = np.array(P.at("fae", .42)), np.array((236, 246, 255))
        rgb[..., :3] = cold + (white - cold) * np.clip(a * 1.2 - .25, 0, 1)[..., None]
        rgb[..., 3] = np.round(a * 255)
        out.paste(Image.fromarray(rgb), (k * w, 0))
    return out


def corner():
    cv = Canvas(64, 64)
    flip = lambda q: np.asarray(q, float)[:, ::-1]
    # everything stays on the border or outside it: the text begins a few pixels further in
    w1 = reach((12, 12), (45, 5.6), 5.4, 1.1, .02, 2.6, -1)
    w2 = reach((13, 11), (27, 5.0), 3.6, 1.05, .05, 2.4, -1)
    leaf = span(whip(.02, 4.0, .10, 2.4, 1), (30, 13), (62, 12))
    for f in (lambda q: np.asarray(q, float), flip):
        blade(cv, f(leaf), 1.4)
        stem(cv, f(w2), .7, .6, .5)
        stem(cv, f(w1), 1.5, .7, .5)
        ball(cv, *f(w1)[-1], 1.3, "silver")
    stone(cv, 12, 12, 2.6)
    return cv, light((64, 64), [w1, flip(w1)], [[(12, 12, 4)], [], [(*w1[-1], 3), (*flip(w1)[-1], 3)]])


def moon():
    cv = Canvas(128, 48)
    c = 63.5
    w1 = reach((c - 3, 37), (30, 29), 6.6, 1.1, .30, 2.8)
    w2 = reach((c - 5, 36), (45, 16), 4.4, 1.05, .30, 2.8)
    l1 = span(whip(.02, 4.0, .30, 2.4, -1), (c - 2, 38), (12, 35))
    for f in (lambda q: np.asarray(q, float), lambda q: mm.mirror(q, 128)):
        blade(cv, f(l1), 1.3)
        stem(cv, f(w2), 1.0, .6, .5)
        ball(cv, *f(w2)[-1], 1.0, "silver")
        stem(cv, f(w1), 1.6, .7, .5)
        ball(cv, *f(w1)[-1], 1.4, "silver")
    crescent(cv, c, 16, 10, 4.3, -3, 8.2)
    stone(cv, c, 36, 2.6)
    q = np.radians(np.linspace(65, 245, 60))
    rim = np.stack([c + 9 * np.cos(q), 16 + 9 * np.sin(q)], 1)
    m = lambda path: mm.mirror(path, 128)
    return cv, light((128, 48), [w1, m(w1), rim], [[(c, 36, 3)], [], [(c - 7, 19, 4), (*w1[-1], 2), (*m(w1)[-1], 2)]])


AXIS = 21.0  # the line of the border in the bud


def bud():
    """a moonstone between two long leaves"""
    cv = Canvas(64, 32)
    c = 31.5
    for f in (lambda q: np.asarray(q, float), lambda q: mm.mirror(q, 64)):
        blade(cv, f(span(whip(.02, 4.0, .30, 2.4, -1), (c - 1, AXIS + 2), (4, AXIS - 2))), 1.6)
        w = reach((c - 2, AXIS), (c - 11, 9), 4.0, 1.05, .30, 2.6)
        stem(cv, f(w), 1.0, .7, .5)
        ball(cv, *f(w)[-1], 1.0, "silver")
    mm.leaf(cv, c, AXIS - 3, -90, 12, 1.7)
    stone(cv, c, AXIS, 3.2)
    return cv, light((64, 32), [np.array([(c - 1, AXIS + 2), (6, AXIS)]), np.array([(c + 1, AXIS + 2), (57, AXIS)])],
                     [[(c, AXIS, 4)], [], [(c, AXIS - 13, 2)]])


def twig():
    """the corner of a small frame: two short curls outside the border, which runs through (9.5, 9.5)"""
    cv = Canvas(32, 32)
    flip = lambda q: np.asarray(q, float)[:, ::-1]
    w = reach((10, 9), (24, 4.6), 3.2, 1.05, .05, 2.4, -1)
    leaf = span(whip(.02, 4.0, .10, 2.4, 1), (15, 9.5), (31, 9))
    for f in (lambda q: np.asarray(q, float), flip):
        blade(cv, f(leaf), 1.0)
        stem(cv, f(w), 1.0, .6, .5)
        ball(cv, *f(w)[-1], .9, "silver")
    stone(cv, 9.5, 9.5, 2.0)
    return cv, light((32, 32), [w, flip(w)], [[(9.5, 9.5, 3)], [], [(*w[-1], 2), (*flip(w)[-1], 2)]])


def tip():
    """the end of a cast bar: a moonstone on the border, two curls and a leaf that leave it"""
    cv = Canvas(32, 40)
    flip = lambda q: np.asarray(q, float) * (1, -1) + (0, 39)
    x, c = 22.0, 19.5
    w = reach((x, c - 2), (x - 9, c - 11), 4.0, 1.05, .30, 2.6)
    for f in (lambda q: np.asarray(q, float), flip):
        stem(cv, f(w), 1.3, .7, .5)
        ball(cv, *f(w)[-1], 1.1, "silver")
    mm.leaf(cv, x - 3, c, 180, 15, 1.9)
    stone(cv, x, c, 3.0)
    return cv, light((32, 40), [w, flip(w)], [[(x, c, 4)], [], [(x - 16, c, 2), (*w[-1], 2), (*flip(w)[-1], 2)]])


def castfill():
    """bright under the upper edge, deep at the bottom: a round tube of moonlight"""
    v = np.linspace(0, 1, 32)[:, None]
    a = .50 + .50 * np.exp(-((v - .22) / .17) ** 2) - .16 * v + .13 * np.exp(-((v - 1) / .13) ** 2)
    a = np.repeat(a, 256, 1) + np.random.default_rng(4).normal(0, .006, (32, 256))
    grey = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([grey] * 3 + [np.full_like(grey, 255)]))


def castmist():
    """threads of smoke that cross each other; every wave goes a whole number of times into the width"""
    w, h = 512, 32
    rng = np.random.default_rng(9)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    turn = 2 * np.pi * x / w
    a = np.zeros((h, w))
    for i in range(6):
        n, m = rng.integers(2, 5), rng.integers(5, 9)
        p, q, s = rng.uniform(0, 6.3, 3)
        line = h / 2 + 8.5 * np.sin(turn * n + p) + 3.2 * np.sin(turn * m + q)
        force = .5 + .5 * np.sin(turn * rng.integers(1, 4) + s)
        d = y - line
        a += force * (.55 * np.exp(-(d / 1.0) ** 2) + .20 * np.exp(-(d / 4.5) ** 2))
    a = np.clip(a, 0, 1) * np.clip(np.minimum(y, h - 1 - y) / 3, 0, 1)
    out = np.zeros((h, w, 4), np.uint8)
    cold, white = np.array(P.at("fae", .42)), np.array((236, 246, 255))
    out[..., :3] = cold + (white - cold) * np.clip(a * 1.3 - .2, 0, 1)[..., None]
    out[..., 3] = np.round(a * 255)
    return Image.fromarray(out)


def halo():
    cv = Canvas(256, 256)
    o, r = 127.5, 66.0  # the stem lies on the outer edge of the ring (64.5): no landscape between them
    at = lambda q, d=0.0: np.array([o + (r + d) * math.cos(math.radians(q)), o + (r + d) * math.sin(math.radians(q))])
    vine = np.array([at(q, 1.5 * math.sin(math.radians(q * 6))) for q in np.linspace(22, -112, 300)])
    tail = sprout(whip(1.1, 3.0, 0, 2.2, 1), vine, .985, 9.0)
    leaves = [(.10, 1, 15), (.27, 1, 19), (.45, 1, 17), (.80, 1, 13)]
    for u, turn, size in leaves:
        blade(cv, sprout(whip(.03, 3.4, 0, 2.0, turn), vine, u, size / 2.4, 12), 2.5)
    curl = sprout(whip(1.1, 3.2, 0, 2.2, 1), vine, .58, 5.4)
    stem(cv, curl, 1.5, .9, .7)
    ball(cv, *curl[-1], 1.9, "silver")
    stem(cv, tail, 1.8, 1.6, .8)
    stone(cv, *tail[-1], 2.4)
    stroke(cv, vine, .8, 1.6, "silver", bulge=2.0, groove=True)
    x, y = at(-38, 1)
    crescent(cv, x + 3, y - 2, 11, 4.6, -3.4, 9)
    whole = np.r_[vine, tail]
    return cv, light((256, 256), [whole], [[(*at(4, 1), 5)], [(x - 4, y + 3, 7)], [(*tail[-1], 5), (*curl[-1], 4)]])


def edge(kind):
    """the line sits where FlareUI draws it: 6 pixels from the outside, 3 wide (5 for Thick)"""
    n = 128
    cv = Canvas(n, n)
    at, r = (5.0, 1.9) if kind == "Thick" else (6.0, 1.05)
    if kind == "Thin":  # half the size in the file: the corner is simpler, or it would be mud
        stroke(cv, rounded(n, n, 6.0, 3), 1.0, 1.0, "grey", bias=.10, shadow=False)
    else:
        stroke(cv, rounded(n, n, at, 5), r, r, "grey", bias=.10, shadow=False, groove=kind == "Thick")
    lines = [(6.0, 9.0, 1.7)] if kind == "Thin" else [(at + 1, 13, 1.5)]
    for u in (0, 1):
        for v in (0, 1):
            sx, sy = (-1 if u else 1), (-1 if v else 1)
            ox, oy = (n - 1 if u else 0), (n - 1 if v else 0)
            for a, b, fat in lines:
                p = np.array([ox + sx * (a + .5), oy + sy * (a + .5)])
                ball(cv, *p, 2.1 if kind == "Thin" else 2.6, "grey", .16, shadow=False)
                if kind != "Thin":
                    for d in ((1, 0), (0, 1)):
                        q0 = p + np.array(d) * (sx, sy) * 5 + np.array(d[::-1]) * (sx, sy) * 1.0
                        q1 = p + np.array(d) * (sx, sy) * b + np.array(d[::-1]) * (sx, sy) * .2
                        stroke(cv, mm.bezier(q0, (q0 + q1) / 2 + np.array(d[::-1]) * (sx, sy) * 1.4, q1), .5, .4, "grey", bulge=1.0,
                               bias=.12, shadow=False)
    im = np.array(edgefile(cv, 48).image(P))
    if kind == "Thin":
        im = np.concatenate([thin(cv, k) for k in range(8)], 1)
    # a soft shadow on both sides, as FlareUI's own: it keeps the line readable on a bright landscape
    parts = []
    for k in range(8):
        w = im.shape[0]
        cell = im[:, k * w:k * w + w]
        solid = Image.fromarray(np.pad(cell[..., 3], 8, mode="edge"))
        dark = np.array(solid.filter(ImageFilter.GaussianBlur(1.6)))[8:-8, 8:-8] * .95
        cell[..., :3][cell[..., 3] == 0] = 0
        cell[..., 3] = np.maximum(cell[..., 3], dark.astype(np.uint8))
        parts.append(cell)
    return Image.fromarray(np.concatenate(parts, 1))


def thin(cv, k):
    a, n, m = np.array(cv.image(P)), cv.w, 16
    turn = lambda q: np.transpose(q[:, ::-1], (1, 0, 2))
    return [a[48:64, :m], a[48:64, n - m:], turn(a[:m, 48:64]), turn(a[n - m:, 48:64]), a[:m, :m], a[:m, n - m:], a[n - m:, :m],
            a[n - m:, n - m:]][k].copy()


def tipedge():
    """the border of the game's old tooltips and lists: 16 pixels a cell, in greys"""
    cv = Canvas(128, 128)
    stroke(cv, rounded(128, 128, 3.4, 4), 1.1, 1.1, "grey", bias=.12, shadow=False)
    for x in (4.5, 122.5):
        for y in (4.5, 122.5):
            ball(cv, x, y, 2.1, "grey", .16, shadow=False)
    return Image.fromarray(np.concatenate([thin(cv, k) for k in range(8)], 1))


def dialog():
    """the old dialog border, 32 pixels a cell: a thin line just outside the background, a pearl in the corners"""
    cv = Canvas(128, 128)
    stroke(cv, rounded(128, 128, 9.5, 4), 1.5, 1.5, "silver", bias=-.08, dither=0)
    mm.even(cv, 16)
    for x in (10, 117):
        for y in (10, 117):
            stone(cv, x, y, 2.6)
    return cv


def main():
    for name, make in (("Corner", corner), ("Moon", moon), ("Halo", halo), ("Bud", bud), ("Twig", twig), ("Tip", tip)):
        cv, fx = make()
        cv.image(P).save(os.path.join(mm.OUT, "Decor%s.png" % name))
        fx.save(os.path.join(mm.OUT, "Decor%sFx.png" % name))
    castfill().save(os.path.join(mm.OUT, "CastFill.png"))
    castmist().save(os.path.join(mm.OUT, "CastMist.png"))
    for kind in ("Thin", "Thick", "Frames"):
        edge(kind).save(os.path.join(mm.OUT, "Edge-FlareUI-%s.tga" % kind))
    tipedge().save(os.path.join(mm.OUT, "Edge-Tip.tga"))
    edgefile(dialog(), 48).image(P).save(os.path.join(mm.OUT, "Edge-Dialog.tga"))


if __name__ == "__main__":
    main()
