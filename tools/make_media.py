"""Sylve: draws every texture of the addon with Pillow and numpy. No outside picture.

    python tools/make_media.py

Shapes are drawn once as (material, tone) maps: every tube, leaf, log or stone has a real volume lit
from the top left. Each palette then turns the tones into 12 flat colors with a light ordered dither.
One drawn pixel = one texture pixel. Alpha is 0 or 255, except in the Glow texture (light halo) and in the
textures that Aseprite paints: the animated lights (tools/fx.lua) and the enchanted forest (tools/scene.lua).
With palette names after the command, only these palettes are drawn again and the GIF is skipped. Set the ASEPRITE variable if aseprite.exe moves.
The result is the same on every run (fixed seeds).
Writes Media/*.png, Aseprite/*.aseprite, preview.png, palettes.png and animation.gif.
"""
import math
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

SEED = 1601
PALETTES = {  # ground, wood, plant, light, accent, magic
    "feerie": ("#0A1230", "#34405E", "#3C9A6C", "#F2F0C4", "#2E5FB4", "#6CD6F4"),
    "lune": ("#0D131E", "#38424F", "#45666C", "#BFD0E2", "#40558A", "#9C8FDC"),
    "crepuscule": ("#14181C", "#4A3728", "#4F6B3A", "#E0A458", "#7A4E6D", "#B48CC8"),
    "sousbois": ("#10180F", "#3E3222", "#6B8F47", "#D9C27A", "#8C4A2F", "#8FCBB0"),
    "automne": ("#1C1512", "#523524", "#8A6B2E", "#E8893A", "#A33B2A", "#D08FA0"),
    "hiver": ("#131A24", "#3F4452", "#6F8C8A", "#CFE3EA", "#5B7FA6", "#A9A6E6"),
}
DEFAULT = "feerie"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "Media")
ASEPRITE = os.environ.get("ASEPRITE", r"F:\Downloads\ae\ae\aseprite.exe")
FX = ("CrestFx", "TrailFx", "Sparkle", "Firefly")
SCENE = ("Body", "Firs", "Rays", "Tree", "Canopy", "Vine", "DustA", "DustB", "DustC")
TONES = 12
MATS = ("wood", "silver", "leaf", "soil", "dusk", "gem", "stone", "fae", "sky", "tree", "glass", "cap", "water", "grey")
ID = {m: i for i, m in enumerate(MATS)}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
LIGHT = np.array([-0.52, -0.66, 0.54])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1])
HALF = HALF / np.linalg.norm(HALF)


# ------------------------------------------------------------------ colors
def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def ramp(*stops):
    out = []
    for i in range(TONES):
        k = i / (TONES - 1) * (len(stops) - 1)
        j = min(len(stops) - 2, int(k))
        out.append(mix(stops[j], stops[j + 1], k - j))
    return out


class Pal:
    """Every ramp comes from the six base colors: shadows go to the cold ground, lights to the moon."""

    def __init__(self, key):
        g, w, v, l, a, f = (rgb(c) for c in PALETTES[key])
        white, cold = (255, 255, 255), mix(g, a, 0.20)
        self.key, self.ground, self.light, self.magic = key, g, l, f
        self.ink = ink = mix(g, (0, 0, 0), 0.55)
        self.ramps = {
            "wood": ramp(ink, mix(w, cold, .88), mix(w, cold, .62), mix(w, cold, .30), w, mix(w, l, .16), mix(w, l, .34), mix(w, l, .58)),
            "silver": ramp(ink, mix(g, f, .24), mix(mix(g, f, .46), w, .45), mix(w, l, .30), mix(w, l, .58), mix(f, l, .72), l,
                           mix(l, white, .55), mix(l, white, .92)),
            "leaf": ramp(ink, mix(v, cold, .80), mix(v, cold, .52), mix(v, cold, .22), v, mix(v, l, .24), mix(v, l, .50), mix(v, l, .78)),
            "soil": ramp(mix(g, (0, 0, 0), .42), mix(g, (0, 0, 0), .20), g, mix(g, w, .16), mix(g, w, .34), mix(g, v, .42)),
            "dusk": ramp(mix(g, (0, 0, 0), .35), mix(g, f, .07), mix(g, f, .15), mix(g, f, .24), mix(g, f, .34)),
            "gem": ramp(ink, mix(g, a, .60), a, mix(a, f, .60), mix(f, l, .45), mix(l, white, .40), white),
            "stone": ramp(ink, mix(g, w, .42), mix(g, w, .72), w, mix(w, l, .22), mix(w, l, .46)),
            "fae": ramp(mix(g, f, .34), mix(g, f, .66), f, mix(f, l, .50), l, mix(l, white, .60), white),
            "sky": ramp(mix(g, a, .20), mix(g, a, .38), mix(g, a, .56), mix(g, a, .70), mix(mix(g, a, .70), f, .12)),
            "tree": ramp(mix(g, v, .07), mix(g, v, .16), mix(mix(g, a, .24), v, .10), mix(g, a, .36), mix(g, a, .48), mix(mix(g, a, .6), l, .10)),
            "glass": ramp(mix(a, l, .25), mix(f, l, .55), l, mix(l, white, .65), white),
            "cap": ramp(ink, mix(a, g, .62), mix(a, g, .25), a, mix(a, f, .45), mix(f, l, .45), mix(l, white, .30)),
            "water": ramp(mix(g, (0, 0, 0), .15), mix(g, a, .14), mix(g, a, .30), mix(g, a, .50), mix(a, l, .40), mix(l, white, .30), white),
            "grey": ramp((34, 34, 34), (72, 72, 72), (112, 112, 112), (160, 160, 160), (208, 208, 208), (252, 252, 252)),
        }
        self.table = np.array([np.round(self.ramps[m]) for m in MATS]).astype(np.uint8)
        self.text = mix(l, white, 0.62)

    def at(self, name, tone):
        return tuple(int(round(c)) for c in self.ramps[name][round(tone * (TONES - 1))])


# ------------------------------------------------------------------ canvas and noise
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.m = np.full((h, w), -1, np.int8)
        self.t = np.zeros((h, w))
        self.d = np.full((h, w), 0.55)  # strength of the dither
        self.s = np.full((h, w), -1.0)  # position along the last stroke, for the moving light

    def put(self, mask, mat, tone, dither=0.55):
        self.m[mask] = ID[mat]
        self.t[mask] = tone[mask] if isinstance(tone, np.ndarray) else tone
        self.d[mask] = dither

    def dot(self, x, y, mat, tone):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.m[y, x], self.t[y, x], self.d[y, x] = ID[mat], tone, 0

    def erase(self, mask):
        self.m[mask] = -1

    def array(self, P):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        k = np.clip(np.round(self.t * (TONES - 1) + BAYER[yy % 4, xx % 4] * self.d), 0, TONES - 1).astype(int)
        out = np.zeros((self.h, self.w, 4), np.uint8)
        on = self.m >= 0
        out[on, :3] = P.table[self.m[on], k[on]]
        out[on, 3] = 255
        return out

    def image(self, P):
        return Image.fromarray(self.array(P))


def noise(x, y, nx, ny, seed):
    """smooth value noise; it repeats every nx cells in x and ny cells in y"""
    g = np.random.default_rng(SEED + seed).random((ny, nx))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = g[yi % ny, xi % nx], g[yi % ny, (xi + 1) % nx]
    c, d = g[(yi + 1) % ny, xi % nx], g[(yi + 1) % ny, (xi + 1) % nx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def grow(mask):
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = mask[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def lit(nx, ny, nz, mat):
    """tone of a surface from its normal: matte for wood and leaves, polished for silver and gems"""
    lam = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    spec = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1)
    back = np.clip(nx * .62 + ny * .70 - .52, 0, 1)
    if mat == "silver":
        return .10 + .50 * lam ** 1.3 + .46 * spec ** 14 + .42 * back
    if mat in ("gem", "cap", "glass"):
        return .16 + .48 * lam + .40 * spec ** 22 + .50 * back
    if mat == "grey":
        return .16 + .58 * lam + .22 * spec ** 10 + .16 * back
    return .10 + .66 * lam + .10 * spec ** 6 + .16 * back


# ------------------------------------------------------------------ strokes: every curve is a lit tube
def resample(pts, step=0.45):
    p = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(2, int(d[-1] / step))
    k = np.linspace(0, d[-1], n)
    return np.stack([np.interp(k, d, p[:, 0]), np.interp(k, d, p[:, 1])], 1)


def bezier(*c):
    t = np.linspace(0, 1, 90)[:, None]
    c = [np.asarray(q, float) for q in c]
    if len(c) == 3:
        return (1 - t) ** 2 * c[0] + 2 * t * (1 - t) * c[1] + t * t * c[2]
    return (1 - t) ** 3 * c[0] + 3 * t * (1 - t) ** 2 * c[1] + 3 * t * t * (1 - t) * c[2] + t ** 3 * c[3]


def scroll(start, center, r, a0, turns, turn, pull, end=0.22):
    """a line that leaves `start` and rolls up around `center`; degrees, turn = 1 or -1"""
    a0, c = math.radians(a0), np.asarray(center, float)
    p1 = c + r * np.array([math.cos(a0), math.sin(a0)])
    tan = np.array([-math.sin(a0), math.cos(a0)]) * turn
    root = np.asarray(start, float)
    lead = bezier(root, root + (p1 - tan * pull - root) * .55, p1 - tan * pull, p1)
    t = np.linspace(0, 1, 400)
    k = a0 + turn * t * turns * math.tau
    q = r * (1 - (1 - end) * t ** .82)
    return resample(np.r_[lead, np.stack([c[0] + q * np.cos(k), c[1] + q * np.sin(k)], 1)[1:]])


def mirror(path, w):
    q = np.array(path, float)
    q[:, 0] = w - 1 - q[:, 0]
    return q


def stroke(cv, path, r0, r1, mat, bulge=0.0, ink=True, shadow=True, bias=0.0, grain=0.0, dither=0.55, seed=0, keep=None, groove=False, taper=0.0):
    """a tube along `path`; its radius goes from r0 to r1, `bulge` swells the middle (leaves)"""
    path = resample(path)
    n = len(path)
    t = np.linspace(0, 1, n)
    rad = r0 + (r1 - r0) * t + bulge * np.sin(np.pi * t ** .8)
    if taper:
        rad = rad * np.clip(.18 + .82 * (t / taper) ** .7, 0, 1)
    best = np.full((cv.h, cv.w), 9.0)
    nx, ny, pos = np.zeros((cv.h, cv.w)), np.zeros((cv.h, cv.w)), np.zeros((cv.h, cv.w))
    for i in range(n):
        x, y, r = path[i, 0], path[i, 1], max(.45, rad[i])
        x0, x1 = max(0, int(x - r - 1)), min(cv.w, int(x + r + 2))
        y0, y1 = max(0, int(y - r - 1)), min(cv.h, int(y + r + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        gy, gx = np.mgrid[y0:y1, x0:x1]
        dx, dy = (gx - x) / r, (gy - y) / r
        q = np.hypot(dx, dy)
        b = best[y0:y1, x0:x1]
        hit = q < b
        b[hit] = q[hit]
        nx[y0:y1, x0:x1][hit], ny[y0:y1, x0:x1][hit] = dx[hit], dy[hit]
        pos[y0:y1, x0:x1][hit] = t[i]
    mask = best <= 1
    if keep is not None:
        mask &= keep
    if shadow:
        under = (shift(mask, 1, 2) | shift(mask, 1, 1) | shift(mask, 2, 2)) & ~mask & (cv.m >= 0)
        cv.t[under] *= .62
    if ink:
        edge = grow(mask) & ~mask
        if keep is not None:
            edge &= keep
        cv.put(edge, mat, 0.0, 0)
    tone = lit(nx, ny, np.sqrt(np.clip(1 - best ** 2, 0, 1)), mat) + bias
    if groove:  # a fine engraved line along the middle of the tube
        tone = np.where((best < .30) & (rad[(pos * (n - 1)).astype(int)] > 2.1), tone - .20, tone)
    if grain:
        yy, xx = np.mgrid[0:cv.h, 0:cv.w]
        side = np.where(np.abs(nx) > np.abs(ny), nx, ny)
        tone = tone + grain * (noise(pos * n * .45 / 9, side * 3 + 9, 64, 24, seed) - .5) * 2
    cv.put(mask, mat, np.clip(tone, .05, 1), dither)
    cv.s[mask] = pos[mask]
    return mask


def ball(cv, x, y, r, mat, bias=0.0, ink=True, shadow=True, flat=1.0, keep=None):
    gy, gx = np.mgrid[0:cv.h, 0:cv.w]
    dx, dy = (gx - x) / r, (gy - y) / (r * flat)
    q = np.hypot(dx, dy)
    mask = q <= 1
    if keep is not None:
        mask &= keep
    if shadow:
        under = shift(mask, 1, 2) & ~mask & (cv.m >= 0)
        cv.t[under] *= .62
    if ink:
        cv.put(grow(mask) & ~mask & (keep if keep is not None else True), mat, 0.0, 0)
    cv.put(mask, mat, np.clip(lit(dx, dy, np.sqrt(np.clip(1 - q * q, 0, 1)), mat) + bias, .05, 1), .4)


def leaf(cv, x, y, angle, length, width, bend=0.0, mat="silver", **k):
    """a pointed leaf with a dark vein; angle in degrees, 0 = right, -90 = up"""
    a = math.radians(angle)
    d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    p = np.array([x, y], float)
    path = bezier(p, p + d * length * .5 + n * bend * length, p + d * length + n * bend * length * .2)
    stroke(cv, path, .6, .45, mat, bulge=width, **k)
    if width > 1.6:
        vein = resample(path[12:70])
        for i, (u, v) in enumerate(vein):
            ix, iy = int(round(u)), int(round(v))
            if 0 <= ix < cv.w and 0 <= iy < cv.h and cv.m[iy, ix] == ID[mat]:
                cv.t[iy, ix] = max(.1, cv.t[iy, ix] - .26)


def volute(cv, path, thick, thin=1.1, bead=2.2, mat="silver", leaves=(), **k):
    """a forged scroll: leaves behind, an engraved tapering tube, and a bead at its heart"""
    path = resample(path)
    n = len(path)
    for at, side, size in leaves:
        i = int(at * (n - 1))
        d = path[min(n - 1, i + 3)] - path[max(0, i - 3)]
        angle = math.degrees(math.atan2(d[1], d[0]))
        r = thick + (thin - thick) * at
        nrm = np.array([-d[1], d[0]]) / max(1e-6, np.hypot(*d)) * side * r * .4
        q = {x: y for x, y in k.items() if x in ("keep", "ink", "shadow")}
        leaf(cv, *(path[i] + nrm), angle + side * 50, size * 1.35 + r, size * .20 + .5, -side * .34, mat, **q)
        leaf(cv, *(path[i] + nrm), angle + side * 20, size * 1.15 + r, size * .15 + .4, -side * .20, mat, **q)
    stroke(cv, path, thick, thin, mat, groove=True, taper=.10, **k)
    ball(cv, path[-1, 0], path[-1, 1], bead, mat, keep=k.get("keep"))


SPARK = [0, 1, 2, 4, 6, 9]


def spark(cv, x, y, size, ramp_="fae", low=.25):
    """a glint with four thin rays that fade from the heart"""
    x, y, r = int(round(x)), int(round(y)), SPARK[size]
    for i in range(r, 0, -1):
        tone = low + (1 - low) * (1 - i / (r + 1)) ** .9
        for u, v in ((i, 0), (-i, 0), (0, i), (0, -i)):
            cv.dot(x + u, y + v, ramp_, tone)
    if r >= 4:
        for i in range(1, r // 3 + 1):
            for u, v in ((i, i), (-i, i), (i, -i), (-i, -i)):
                cv.dot(x + u, y + v, ramp_, low + .35 / i)
    cv.dot(x, y, ramp_, 1)


# ------------------------------------------------------------------ wood
def log(cv, a0, a1, b0, thick, period, seed, upright=False, knots=(), dark=0.0, mat="wood"):
    """a trunk from a0 to a1; its grain repeats every `period` pixels"""
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    u, b = (yy, xx) if upright else (xx, yy)
    v = (b - b0 - (thick - 1) / 2) / (thick / 2)
    mask = (np.abs(v) <= 1) & (u >= a0) & (u <= a1)
    bent = v * 1.0
    ring = np.zeros_like(v)
    core = np.full_like(v, 9.0)
    for ku, kv in knots:
        du = (u - ku + period / 2) % period - period / 2
        r = np.hypot(du / 6.5, (v - kv) * thick / 2 / 3.4)
        bent = bent + np.sign(v - kv + 1e-6) * .55 * np.exp(-r * r / 2.2)
        core = np.minimum(core, r)
    cells = period // 16
    big = noise(u / 16, bent * 2.4 + 8, cells, 32, seed)
    fine = noise(u / 8, bent * thick * .42 + 16, cells * 2, 48, seed + 1)
    ridge = np.abs(noise(u / 32, bent * 3.1 + 20, period // 32, 40, seed + 2) - .5)
    z = np.sqrt(np.clip(1 - (v * .94) ** 2, 0, 1))
    zero = np.zeros_like(v)
    tone = lit(v * .94, zero, z, mat) if upright else lit(zero, v * .94, z, mat)
    tone = tone + (big - .5) * .26 + (fine - .5) * .30 - dark
    tone = np.where(ridge < .045, tone - .24, tone)
    tone = np.where((ridge >= .045) & (ridge < .085), tone + .07, tone)
    tone = np.where(core < 1, .30 + .17 * np.cos(core * 10) - .16 * (core < .28), tone)
    tone = np.where((core >= 1) & (core < 1.35), tone - .16, tone)
    cv.put(mask, mat, np.clip(tone, .07, .97))
    cv.put(grow(mask) & ~mask, mat, 0.0, 0)
    return mask


def cord(cv, a0, a1, b, upright=False, mat="silver"):
    """a thin twisted silver cord between two dark lines: the inner trim of the frames"""
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    u, w = (yy, xx) if upright else (xx, yy)
    inside = (u >= a0) & (u <= a1)
    cv.put(inside & ((w == b) | (w == b + 3)), mat, 0.0, 0)
    twist = (u + w * 2) % 8
    tone = np.select([twist < 1, twist < 3, twist < 5, twist < 7], [.86, .66, .50, .36], .22)
    cv.put(inside & (w == b + 1), mat, tone, 0)
    cv.put(inside & (w == b + 2), mat, tone - .16, 0)


def moss(cv, x0, x1, y, period, seed, deep=9, blades=11, keep=None):
    """many small lit cushions, then thin blades and a few pale buds; repeats every `period` pixels"""
    rng = np.random.default_rng(SEED + seed)
    spots = []
    for x in np.arange(0, period, 2.1):
        depth = deep * (.35 + .65 * noise(np.array([x / 16]), np.array([.5]), period // 16, 4, seed)[0])
        for _ in range(3):
            spots.append((x + rng.uniform(-1, 1), y + rng.uniform(-1.5, 1) + rng.random() ** 1.7 * depth, rng.uniform(1.5, 2.7)))
    spots.sort(key=lambda q: -q[1])
    grass = [(rng.uniform(0, period), rng.uniform(5, 10), rng.uniform(-3.5, 3.5)) for _ in range(blades)]
    copies = [k * period for k in range(-1, cv.w // period + 2)]
    for sx, sy, r in spots:
        fade = -.16 * (sy - y) / deep
        for k in copies:
            if x0 <= sx + k <= x1:
                X = sx + k
                a0, a1, b0, b1 = int(X - r - 1), int(X + r + 2), int(sy - r - 1), int(sy + r + 2)
                for py in range(max(0, b0), min(cv.h, b1)):
                    for px in range(max(0, a0), min(cv.w, a1)):
                        dx, dy = (px - X) / r, (py - sy) / r
                        q = dx * dx + dy * dy
                        if q <= 1:
                            cv.m[py, px] = ID["leaf"]
                            cv.t[py, px] = min(.95, max(.08, lit(dx, dy, math.sqrt(1 - q), "leaf") + fade - .10 * (q > .7 and dy > 0)))
                            cv.d[py, px] = .3
    for gx, h, bend in grass:
        for k in copies:
            if x0 + 4 <= gx + k <= x1 - 4:
                p = bezier((gx + k, y + 1), (gx + k, y - h * .6), (gx + k + bend, y - h))
                for i, (u, v) in enumerate(resample(p, .8)):
                    cv.dot(u, v, "leaf", .34 + .56 * i / (h * 1.25))
                if h > 8.4:
                    cv.dot(gx + k + bend, y - h, "fae", .85)
    return spots


# ------------------------------------------------------------------ frames
CUT, SIZE = 64, 256


def window(cv=None):
    """large frame, corner cut 64: wood, moss, a silver cord, forged corners"""
    cv = Canvas(SIZE, SIZE)
    n = SIZE - 1
    log(cv, 24, 250, 2, 13, 128, 10, True, ((40, .1), (104, -.2)))
    log(cv, 24, 250, n - 14, 13, 128, 13, True, ((78, .15),), .05)
    log(cv, 2, n - 2, 239, 13, 128, 16, False, ((22, .1),))
    log(cv, 2, n - 2, 13, 13, 128, 19)
    cord(cv, 29, 235, 15, True)
    cord(cv, 29, 235, n - 18, True)
    cord(cv, 15, n - 15, 26)
    cord(cv, 15, n - 15, 235)
    moss(cv, 26, n - 26, 14, 128, 22, deep=8)
    for x, y in ((72, 15), (97, 18), (121, 13), (150, 17), (176, 14)):  # flowers of light in the moss
        for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cv.dot(x + u, y + v, "fae", .34)
        cv.dot(x, y, "fae", .95)
    for side in (0, 1):
        f = (lambda p: mirror(p, SIZE)) if side else (lambda p: np.asarray(p, float))
        flipped = -1 if side else 1  # a mirrored path turns the other way
        # roots that grip the lower corner
        stroke(cv, f(bezier((8, 206), (7, 232), (14, 246), (52, 249))), 6.2, 1.6, "wood", taper=.35, grain=.16, seed=31 + side)
        stroke(cv, f(bezier((6, 224), (8, 242), (20, 243), (40, 241))), 4.6, 1.0, "wood", taper=.35, grain=.16, seed=33 + side)
        stroke(cv, f(bezier((4, 214), (3, 236), (4, 250), (24, 251))), 3.6, 1.2, "wood", taper=.35, grain=.16, seed=35 + side)
        # forged silver scroll that grows between the roots
        volute(cv, f(scroll((9, 232), (33, 217), 12, 90, 1.35, -1, 9, .26)), 3.4, 1.2, 2.5, leaves=((.14, -flipped, 7), (.50, flipped, 8)))
        volute(cv, f(scroll((22, 236), (53, 227), 5.5, 90, 1.0, -1, 7, .4)), 2.2, 1.0, 1.7)
        # top corner: a scroll laid on the beam and a stone set in silver
        volute(cv, f(scroll((56, 20), (16, 18), 10, 90, 1.25, 1, 20, .30)), 3.2, 1.2, 0.1, leaves=((.20, flipped, 8),))
        ball(cv, *f([(16, 18)])[0], 4.2, "silver")
        ball(cv, *f([(16, 18)])[0], 2.7, "gem", .08)
        # silver band on the post
        x = 8 if not side else n - 8
        for j, tone in enumerate((0, .1, .18, .1, .05, 0)):
            for i in range(-7, 8):
                v = i / 7
                k = 0 if j in (0, 5) or abs(i) == 7 else lit(np.array(v * .9), np.array(0.0), np.array(math.sqrt(1 - (v * .9) ** 2)), "silver") + tone
                cv.dot(x + i, 36 + j, "silver", float(min(1, k)))
        stroke(cv, f([(8, 44), (8, 54)]), 2.4, .5, "silver")
    return cv


def panel(size=128, tinted=False):
    """small frame, corner cut 32"""
    cv = Canvas(size, size)
    n, wood = size - 1, "grey" if tinted else "wood"
    log(cv, 6, n - 4, 2, 7, 64, 40, True, mat=wood)
    log(cv, 6, n - 4, n - 8, 7, 64, 43, True, dark=.05, mat=wood)
    log(cv, 2, n - 2, n - 8, 7, 64, 46, mat=wood)
    log(cv, 2, n - 2, 5, 7, 64, 49, mat=wood)
    for a, up in ((9, True), (n - 12, True), (12, False), (n - 12, False)):
        cord(cv, 12, n - 12, a, up)
    moss(cv, 18, n - 18, 5, 64, 52, deep=3, blades=4)
    for sx in (0, 1):
        for sy in (0, 1):
            f = lambda p: np.stack([(lambda q: n - q if sx else q)(np.asarray(p, float)[:, 0]), (lambda q: n - q if sy else q)(np.asarray(p, float)[:, 1])], 1)
            turn = 1 if sx == sy else -1
            stroke(cv, f(bezier((30, 7), (16, 5), (7, 6), (6, 14))), .8, 2.2, "silver")
            stroke(cv, f(bezier((6, 30), (5, 18), (6, 8), (13, 7))), .8, 2.2, "silver")
            ball(cv, *f([(8, 8)])[0], 4, "silver")
            ball(cv, *f([(8, 8)])[0], 2.4, "gem", .06)
    return cv


def branch(size=128):
    """tooltip border in greys, corner cut 24; the game tints it with the item quality"""
    cv = Canvas(size, size)
    n = size - 1
    log(cv, 4, n - 4, 1, 5, 80, 60, True, mat="grey")
    log(cv, 4, n - 4, n - 5, 5, 80, 63, True, mat="grey", dark=.10)
    log(cv, 4, n - 4, n - 5, 5, 80, 66, mat="grey", dark=.06)
    log(cv, 4, n - 4, 1, 5, 80, 69, mat="grey")
    for sx in (0, 1):
        for sy in (0, 1):
            f = lambda p: np.stack([(lambda q: n - q if sx else q)(np.asarray(p, float)[:, 0]), (lambda q: n - q if sy else q)(np.asarray(p, float)[:, 1])], 1)
            for path in (((22, 3), (12, 2), (5, 4), (7, 10)), ((3, 22), (2, 12), (4, 5), (10, 7))):
                stroke(cv, f(bezier(*path)), .6, 1.9, "grey", bias=.10)
            for path in (((20, 5), (15, 8), (12, 6)), ((5, 20), (8, 15), (6, 12))):
                stroke(cv, f(bezier(*path)), .5, .5, "grey", bulge=1.1, bias=.06)
            ball(cv, *f([(5, 5)])[0], 3.2, "grey", .18)
    return cv


def slot():
    """bark ring for an action button, corner cut 16; the icon stays free"""
    cv = Canvas(64, 64)
    log(cv, 1, 62, 1, 4, 32, 70, True)
    log(cv, 1, 62, 59, 4, 32, 73, True, dark=.08)
    log(cv, 1, 62, 59, 4, 32, 76, dark=.05)
    log(cv, 1, 62, 1, 4, 32, 79)
    yy, xx = np.mgrid[0:64, 0:64]
    d = np.minimum(np.minimum(xx, 63 - xx), np.minimum(yy, 63 - yy))
    cv.put((d == 5), "silver", np.where((xx == 5) | (yy == 5), .46, .28), .3)
    cv.erase(d > 5)
    for sx in (0, 1):
        for sy in (0, 1):
            f = lambda p: np.stack([(lambda q: 63 - q if sx else q)(np.asarray(p, float)[:, 0]), (lambda q: 63 - q if sy else q)(np.asarray(p, float)[:, 1])], 1)
            stroke(cv, f([(3, 3), (13, 3)]), 2.1, .6, "silver")
            stroke(cv, f([(3, 3), (3, 13)]), 2.1, .6, "silver")
            ball(cv, *f([(3, 3)])[0], 2.2, "silver", .10)
    return cv


def button(state):
    """a plank set in silver, 128 x 32, cuts 16 and 10"""
    w, h = 128, 32
    cv = Canvas(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    base = {"up": .43, "over": .56, "down": .27, "off": .22}[state]
    big = noise(xx / 16, yy / 4.2, 6, 16, 90) - .5
    fine = noise(xx / 8, yy / 1.6, 12, 32, 91) - .5
    ridge = np.abs(noise(xx / 24, yy / 5.5, 4, 16, 92) - .5)
    rows = (yy - 15.5) / 15.5
    tone = base - rows * (.13 if state != "down" else -.09) + big * .16 + fine * .16
    tone = np.where(ridge < .035, tone - .16, np.where(ridge < .07, tone + .05, tone))
    tone = np.where(state == "off", base + (tone - base) * .45, tone)
    cv.put(np.ones((h, w), bool), "wood", np.clip(tone, .08, .80))
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    near = np.minimum(xx, yy) <= np.minimum(w - 1 - xx, h - 1 - yy)
    hi, lo = {"up": (.62, .30), "over": (.86, .52), "down": (.26, .44), "off": (.28, .20)}[state]
    cv.put(d == 0, "silver", 0.0, 0)
    cv.put(d == 1, "silver", np.where(near, hi, lo) + ((xx + yy) % 12 < 3) * .10, .3)
    cv.put(d == 2, "silver", np.where(near, hi, lo) - .22, .3)
    cv.put(d == 3, "wood", 0.04, 0)
    cv.t[(d >= 4) & (yy == 4)] += .14 if state != "down" else -.10
    cv.t[(d >= 4) & (yy == h - 5)] -= .10
    for q in ((0, 0), (1, 0), (0, 1)):
        for x, y in ((q[0], q[1]), (w - 1 - q[0], q[1]), (q[0], h - 1 - q[1]), (w - 1 - q[0], h - 1 - q[1])):
            cv.m[y, x] = -1
    glow_ = {"up": 0, "over": .12, "down": -.14, "off": -.30}[state]
    for sx in (0, 1):  # small forged corners
        for sy in (0, 1):
            f = lambda q: np.stack([(lambda c: w - 1 - c if sx else c)(np.asarray(q, float)[:, 0]), (lambda c: h - 1 - c if sy else c)(np.asarray(q, float)[:, 1])], 1)
            stroke(cv, f(bezier((14, 3), (8, 2), (4, 3))), .5, 1.7, "silver", bias=glow_)
            stroke(cv, f(bezier((3, 9), (2, 6), (3, 3))), .5, 1.7, "silver", bias=glow_)
            ball(cv, *f([(3.5, 3.5)])[0], 1.8, "silver", glow_ + .1)
    return cv


def bar():
    """status bar fill, 256 x 16, greys: the game keeps its own colors"""
    cv = Canvas(256, 16)
    yy, xx = np.mgrid[0:16, 0:256]
    curve = np.interp(np.arange(16), [0, 1, 3, 6, 9, 13, 15], [.86, .98, .95, .84, .72, .58, .46])
    silk = noise(xx / 16, yy / 2.6, 16, 8, 95) - .5
    cv.put(np.ones((16, 256), bool), "grey", np.clip(curve[yy] + silk * .10, 0, 1), .9)
    return cv


# ------------------------------------------------------------------ scenery
MOON = 72


def fir(cv, x, base, h, tone, rng, rim=0.0):
    for j in range(h):
        tier = max(3, h // 5)
        k = j / h
        half = .3 + k * h * .36 * (.50 + .50 * ((j % tier) / tier)) + rng.uniform(-.5, .6)
        for i in range(-int(half), int(half) + 1):
            if x + i >= 0 or cv.w == 512:  # the title wraps around
                cv.dot((x + i) % cv.w, base - h + j, "tree", tone + (rim if i == -int(half) and j % 2 else 0))


def title():
    """512 x 32: dusk or night sky, dust ribbon, three rows of trees with mist; repeats sideways"""
    cv = Canvas(512, 32)
    rng = np.random.default_rng(SEED + 100)
    yy, xx = np.mgrid[0:32, 0:512]
    veil = noise(xx / 32, yy / 7, 16, 8, 101) - .5
    cv.put(np.ones((32, 512), bool), "sky", np.clip(yy / 24 + veil * .22, 0, .86), 1.0)
    for k, (amp, phase, width) in enumerate(((4.2, 0, 3.4), (3.0, 2.2, 2.2))):  # two veils of light
        mid = 9 + amp * np.sin(xx * math.tau / 256 + phase) + 1.6 * np.sin(xx * math.tau / 128 + phase * 2)
        near = np.exp(-((yy - mid) / width) ** 2)
        cv.t = np.where(yy < 26, np.clip(cv.t + near * (.24 - .06 * k), 0, 1), cv.t)
    for _ in range(90):
        x, y = rng.integers(512), rng.integers(1, 9)
        if y < 4:
            cv.dot(x, y, "fae", rng.choice((.20, .28, .42)))
    cx, cy, r = MOON, 12, 8.2
    q = np.hypot(xx - cx, yy - cy)
    halo = (q > r) & (q < 17)
    cv.t[halo] = np.clip(cv.t[halo] + .34 * (1 - (q[halo] - r) / 9).clip(0, 1), 0, 1)
    sea = noise(xx / 3.2, yy / 3.2, 160, 16, 102)
    disc = .80 - .22 * (((xx - cx) + (yy - cy)) / (2 * r)) - .16 * (sea > .62)
    cv.put(q <= r, "silver", np.clip(disc, .45, .95), .8)
    ridge = 20 + 3 * noise(xx / 32, yy * 0, 16, 1, 103)
    cv.put(yy > ridge, "tree", .74, .4)
    for tone, low, high, step in ((.60, 6, 13, 5), (.38, 6, 15, 8), (.12, 5, 16, 12)):
        x = 0
        while x < 512:
            close = abs(x - cx) < 14
            grove = .55 + .75 * noise(np.array([x / 32]), np.array([.5]), 16, 2, 104 + int(tone * 100))[0]
            fir(cv, x, 30, max(4, int(rng.integers(low, high) * grove * (.62 if close else 1))), tone, rng, .10)
            x += int(rng.integers(3, step * 2))
        ground = 27.5 + 1.5 * noise(xx / 16, yy * 0, 32, 1, int(tone * 100))
        cv.put(yy > ground, "tree", tone - .06, .3)
        if tone > .3:
            mist = noise(xx / 32, yy / 2.2, 16, 16, int(tone * 100) + 1)
            cv.put((mist > .66) & (yy > 21) & (yy < 28), "tree", tone + .20, .8)
    return cv


def water():
    """512 x 64: grass, a bank of stones, then the broken reflection of the title"""
    w, h, shore = 512, 64, 34
    cv = Canvas(w, h)
    rng = np.random.default_rng(SEED + 120)
    yy, xx = np.mgrid[0:h, 0:w]
    top = 23 + 2.4 * noise(xx / 32, yy * 0, 16, 1, 121)
    cv.put((yy >= top) & (yy < shore), "stone", .16, .5)
    x = 0
    while x < w - 3:  # stones, two rows
        r = rng.uniform(3.2, 7)
        ball(cv, x + r, shore - r * .55, r, "stone", rng.uniform(-.16, .02), flat=.62)
        x += r * 1.72
    cv.erase(yy > shore)
    deep = (yy - shore) / (h - shore)
    cv.put(yy >= shore, "water", np.clip(.12 + deep * .30, 0, 1), 1.1)
    cv.put(yy == shore, "stone", 0.0, 0)
    x = 0
    while x < w:  # reflected trees, cut into strips
        hgt, half = rng.integers(10, 22), rng.integers(4, 9)
        for j in range(hgt):
            k = half * (1 - j / hgt) + rng.uniform(-.8, .8)
            off = 1.6 * math.sin(j * 1.3 + x)
            for i in range(-int(k), int(k) + 1):
                if j < hgt * .7 or (i + j) % 2:
                    cv.dot((x + i + off) % w, shore + 1 + j, "water", .08 + .006 * j)
        x += int(rng.integers(9, 22))
    for j in range(shore + 4, h):  # path of the moon
        if j % 3:
            half = 5 + (j - shore) * .26 + rng.uniform(-2, 2)
            for i in range(-int(half), int(half) + 1):
                cv.dot(MOON + i + 1.5 * math.sin(j * .9), j, "water", .84 - .045 * abs(i) + rng.uniform(-.06, .06))
    copies = []
    x = 0.0
    while x < w - 2:  # blades in clumps
        clump = noise(np.array([x / 32]), np.array([.5]), 16, 2, 122)[0]
        copies.append((x, 4 + clump ** 2 * 22 * rng.uniform(.55, 1), rng.uniform(-4, 4)))
        x += rng.uniform(1.2, 3.4) if clump > .45 else rng.uniform(3, 7)
    for gx, hgt, bend in copies:
        base = top[0, int(gx)] + 2
        for i, (u, v) in enumerate(resample(bezier((gx, base), (gx, base - hgt * .6), (gx + bend, base - hgt)), .8)):
            if v >= 1:
                k = i / (hgt * 1.25)
                cv.dot(u % w, v, "leaf", .22 + .62 * k)
                if k < .45:
                    cv.dot((u + 1) % w, v, "leaf", .14 + .3 * k)
        if hgt > 14 and rng.random() < .30:
            spark(cv, (gx + bend) % w, max(2, base - hgt), 1)
    return cv


def glints(seed):
    """moving light on the water; two of these fade into each other in game"""
    cv = Canvas(512, 32)
    rng = np.random.default_rng(SEED + seed)
    for _ in range(18):
        x, y, n = rng.integers(512), rng.integers(4, 31), rng.integers(6, 15)
        for i in range(n):
            k = 1 - abs(i - (n - 1) / 2) / (n / 2)
            cv.dot((x + i) % 512, y, "water", .54 + .42 * k * (y / 31) ** .5)
    return cv


# ------------------------------------------------------------------ small decorations
def lantern():
    cv = Canvas(64, 64)
    volute(cv, scroll((32, 0), (32, 8), 4.5, 0, .9, 1, 3, .8), 1.4, 1.1, .1)
    for y in range(13, 22):  # cap
        half = 3 + (y - 13) * 1.35
        for i in range(-int(half), int(half) + 1):
            v = i / (half + .6)
            cv.dot(32 + i, y, "silver", float(lit(np.array(v), np.array(-.35), np.array(math.sqrt(max(0, .88 - v * v)) if v * v < .88 else 0), "silver")) * .8)
    yy, xx = np.mgrid[0:64, 0:64]
    v = (xx - 32) / 9.5
    glass = (np.abs(v) <= 1) & (yy >= 23) & (yy <= 42)
    q = np.hypot((xx - 32) / 9, (yy - 33) / 11)
    cv.put(glass, "glass", np.clip(1.08 - q * .85, .05, 1), .8)
    for x in (22, 32, 42):
        stroke(cv, [(x, 23), (x + (0 if x == 32 else (.8 if x < 32 else -.8)), 42)], 1.0, 1.0, "silver", bias=-.12, ink=x != 32, shadow=False)
    flame = resample(bezier((32, 39), (28, 33), (32, 26)))
    stroke(cv, flame, 2.6, .5, "glass", bulge=1.2, bias=.45, ink=False, shadow=False)
    for y0, half in ((21, 12), (43, 12), (46, 8)):
        stroke(cv, [(32 - half, y0), (32 + half, y0)], 1.6, 1.6, "silver", shadow=False)
    for s in (-1, 1):
        volute(cv, scroll((32 + s * 10, 45), (32 + s * 15, 38), 4, 90 if s > 0 else 90, .9, -s, 3, .4), 1.6, .8, 1.3)
    ball(cv, 32, 51, 2.6, "gem")
    return cv


def mushrooms():
    cv = Canvas(64, 64)
    for x, base, h, r, tilt in ((44, 60, 17, 9, 3), (24, 61, 30, 15, -2), (55, 61, 9, 5.5, 1)):
        stroke(cv, bezier((x, base), (x + tilt, base - h * .5), (x + tilt * .4, base - h)), r * .30, r * .20, "glass", bias=-.22)
        cx, cy = x + tilt * .4, base - h
        yy, xx = np.mgrid[0:64, 0:64]
        dx, dy = (xx - cx) / r, (yy - cy) / (r * .82)
        keep = yy <= cy + r * .16
        ball(cv, cx, cy, r, "cap", flat=.82, keep=keep)
        gill = (np.abs(dx) < .9) & (yy > cy + r * .16) & (yy <= cy + r * .16 + max(1, r * .14))
        cv.put(gill & (cv.m >= -1), "fae", np.where((xx % 3) == 0, .20, .52), 0)
        rng = np.random.default_rng(SEED + int(r))
        for _ in range(int(r * .8)):
            a, k = rng.uniform(math.pi, math.tau), rng.uniform(.15, .8)
            sx, sy = cx + math.cos(a) * r * k, cy + math.sin(a) * r * .82 * k
            if r > 8:
                ball(cv, sx, sy, rng.uniform(.9, 1.6), "glass", .1, ink=False, shadow=False)
            else:
                cv.dot(sx, sy, "glass", .9)
    moss(cv, 6, 60, 60, 64, 131, deep=3, blades=9)
    for x, y, s in ((8, 40, 1), (46, 30, 1)):
        spark(cv, x, y, s)
    return cv


def fern():
    cv = Canvas(128, 64)
    fronds = [((64, 62), (26, 14), (4, 46), -.10), ((64, 62), (102, 14), (124, 46), -.10), ((64, 62), (40, 10), (22, 16), 0),
              ((64, 62), (88, 10), (106, 16), 0), ((64, 62), (58, 26), (50, 4), .06), ((64, 62), (72, 26), (80, 6), .06)]
    for a, b, c, light in fronds:
        path = resample(bezier(a, b, c))
        n = len(path)
        for i in range(int(n * .22), n - 2, 7):
            t = i / n
            d = path[min(n - 1, i + 3)] - path[i - 3]
            ang = math.degrees(math.atan2(d[1], d[0]))
            size = 10.5 * math.sin(math.pi * min(1, .20 + t * .80)) ** .8 + 1.5
            for s in (1, -1):
                leaf(cv, path[i, 0], path[i, 1], ang + s * 62, size, 1.15, -s * .10, "leaf", bias=light - (.12 if s > 0 else 0), ink=False)
        stroke(cv, path, 1.4, .5, "leaf", ink=False, shadow=False, bias=.06 + light)
    return cv


def flowers():
    cv = Canvas(64, 64)
    for x, top, bend, r in ((14, 18, 5, 5.5), (34, 9, -4, 6.5), (51, 24, 3, 5)):
        stem = bezier((x, 62), (x + bend, 44), (x, top))
        stroke(cv, stem, 1.0, .7, "leaf", ink=False)
        leaf(cv, x + bend * .4, 48, -40, 11, 1.7, .2, "leaf")
        leaf(cv, x + bend * .3, 53, 220, 10, 1.6, -.2, "leaf")
        for a in range(0, 360, 60):  # six pointed petals
            leaf(cv, x, top, a - 90, r + 1, 1.6, .1, "cap", bias=.26)
        ball(cv, x, top, 1.7, "glass", .2, ink=False)
    moss(cv, 4, 60, 61, 64, 141, deep=2, blades=10)
    return cv


# ------------------------------------------------------------------ silver scrolls and magic dust
def crescent(cv,cx,cy,r,bx,by,rb):
    yy,xx=np.mgrid[0:cv.h,0:cv.w]
    m=(np.hypot(xx-cx,yy-cy)<=r)&(np.hypot(xx-cx-bx,yy-cy-by)>rb)
    nx,ny=(xx-cx)/r,(yy-cy)/r; z=np.sqrt(np.clip(1-nx**2-ny**2,0,1))
    sea=noise(xx/5,yy/5,64,32,151)-.5
    tone=lit(nx,ny,z,"silver")*.72+.30+sea*.18
    cv.put(grow(m)&~m,"silver",0.0,0); cv.put(m,"silver",np.clip(tone,.2,1),.6)


def stone(cv,x,y,r):
    ball(cv,x,y,r+1.8,"silver",-.06); ball(cv,x,y,r,"gem",.04)
    cv.dot(int(x-r*.35),int(y-r*.4),"gem",1)


PHI = (1 + 5 ** .5) / 2


def whip(turns=1.1, lead=4.0, sway=.3, power=3.0, turn=1):
    """The whiplash line of Art nouveau. It leans one way, gathers speed, then snaps the other way into a golden
    spiral: the radius is divided by PHI at each quarter turn. Unit radius, heart of the spiral at (0, 0).
    The curvature never jumps: that is what makes the line look drawn in one movement."""
    b = 2 * math.log(PHI) / math.pi
    k = np.linspace(0, turns * math.tau, 700)
    q = np.exp(-b * k)
    roll = np.stack([q * np.cos(k), q * np.sin(k)], 1)
    n = 600
    s = np.linspace(0, lead, n)
    u = 1 - s / lead
    bend = ((1 + sway) * u ** power - sway) / math.hypot(1, b)
    turned = np.r_[0, np.cumsum((bend[1:] + bend[:-1]) / 2 * np.diff(s))]
    h = math.atan2(1, -b) - turned
    step = np.stack([np.cos(h), np.sin(h)], 1)
    back = np.array([1.0, 0]) - np.r_[[[0, 0]], np.cumsum((step[1:] + step[:-1]) / 2 * (lead / (n - 1)), 0)]
    path = np.r_[back[::-1], roll[1:]]
    return path * (1, turn)


def between(shape, root, heart):
    """the same line, turned and scaled so that it starts at `root` and rolls up around `heart`"""
    z, a, b = shape[:, 0] + 1j * shape[:, 1], complex(*root), complex(*heart)
    z = a + (z - z[0]) * (b - a) / (0 - z[0])
    return resample(np.stack([z.real, z.imag], 1))


def span(shape, root, tip):
    """the same line from `root` to `tip`"""
    return between(shape - shape[-1], root, tip)


def sprout(shape, parent, at, size, tilt=0.0):
    """a line of radius `size` that leaves its parent along its movement, as a stem does"""
    m = len(parent)
    i = int(at * (m - 1))
    d = parent[min(m - 1, i + 5)] - parent[max(0, i - 5)]
    e = shape[6] - shape[0]
    a = math.atan2(d[1], d[0]) - math.atan2(e[1], e[0]) + math.radians(tilt)
    z = ((shape[:, 0] - shape[0, 0]) + 1j * (shape[:, 1] - shape[0, 1])) * size * np.exp(1j * a)
    return resample(np.stack([z.real + parent[i, 0], z.imag + parent[i, 1]], 1))


def stem(cv, path, fat, r0=.7, r1=.5, **k):
    """swells like a stem at the smaller golden section, then thins out to nothing"""
    stroke(cv, path, r0, r1, "silver", bulge=fat, groove=fat > 1.5, **k)


def reach(root, heart, radius, turns=1.1, sway=.3, power=3.0, turn=1):
    """the whiplash line from `root` whose golden spiral opens at `radius` round `heart`"""
    want = math.dist(root, heart) / radius
    lo, hi = .3, 14.0
    for _ in range(40):
        mid = (lo + hi) / 2
        z = whip(turns, mid, sway, power, turn)[0]
        lo, hi = (mid, hi) if math.hypot(*z) < want else (lo, mid)
    return between(whip(turns, lo, sway, power, turn), root, heart)


def blade(cv, path, fat):
    """a long leaf that follows the movement: wide at the smaller golden section, sharp at both ends"""
    stroke(cv, path, .5, .4, "silver", bulge=fat, groove=fat > 1.7)


def moonring(cv, x, y, r, a0, a1, big=2.4):
    """an arc of the moon circle; from the middle to its ends, beads and gaps shrink by PHI"""
    a = np.radians(np.linspace(a0, a1, 500))
    stroke(cv, np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), .45, .45, "silver", bulge=.45)
    mid, half = (a0 + a1) / 2, (a1 - a0) / 2
    for side in (-1, 1):
        left, k = 1.0, 0
        while left > .08:
            q = math.radians(mid + side * half * (1 - left))
            ball(cv, x + r * math.cos(q), y + r * math.sin(q), max(1.0, big / PHI ** (k * .5)), "silver")
            left, k = left / PHI, k + 1


def trail():
    """256 x 128: beside the bars. A sheaf of stems leaves the bar, and each whips into a golden spiral PHI times
    smaller than the one before; the largest holds the moon"""
    cv = Canvas(256, 128)
    root = np.array([256.0, 121])
    R = 35
    hearts = ((66, 62), (148, 47), (204, 27))
    w1 = reach(root, hearts[0], R, .60, .34)
    w2 = reach(root - (0, 4), hearts[1], R / PHI, 1.12, .34)
    w3 = reach(root - (0, 8), hearts[2], R / PHI ** 2, 1.12, .34)
    moonring(cv, *hearts[0], R * PHI * .86, 128, 318)
    # what grows on a stem leaves it along its movement and never leans back over it (sway 0)
    curls = [(sprout(whip(1.1, 3.4, 0, 2.2, 1), w1, .37, R / PHI ** 2.5), 1.5, 1.6),
             (sprout(whip(1.1, 3.0, 0, 2.2, -1), w1, .50, R / PHI ** 3.5), 1.1, 1.2),
             (sprout(whip(1.1, 3.2, 0, 2.2, 1), w2, .36, R / PHI ** 3.5), 1.2, 1.3)]
    for path, fat in ((span(whip(.02, 4.0, .42, 2.4, 1), root + (0, 3), (134, 117)), 1.8),
                      (sprout(whip(.03, 4.2, 0, 2.0, 1), w2, .20, R / PHI ** 2.2), 1.8),
                      (sprout(whip(.03, 4.0, 0, 2.0, 1), w3, .22, R / PHI ** 2.6), 1.5),
                      (sprout(whip(.03, 3.4, 0, 2.0, -1), w1, .63, R / PHI ** 2), 1.7)):
        blade(cv, path, fat)
    for path, fat, bead in curls:
        stem(cv, path, fat)
        ball(cv, *path[-1], bead, "silver")
    stem(cv, w3, 1.7)
    stone(cv, *w3[-1], 1.7)
    stem(cv, w2, 2.2)
    stone(cv, *w2[-1], 2.2)
    stem(cv, w1, 2.9)
    crescent(cv, hearts[0][0], hearts[0][1], 13, 5.6, -4, 10.6)
    return cv


def crest():
    """256 x 128: above the windows. Two stems part from a moonstone and whip into golden spirals; a lyre of
    finer lines carries the moon. Heights and sizes follow each other by PHI"""
    cv = Canvas(256, 128)
    R = 19.5
    foot = np.array([125.0, 117])
    w1 = reach(foot, (128 - 128 / PHI, 101), R, 1.12, .30)
    w2 = reach(foot - (0, 5), (128 - 128 / PHI ** 2, 73), R / PHI ** .5, 1.12, .34)
    w3 = reach(foot - (-1, 8), (92, 21), R / PHI ** 1.7, 1.1, .33, 2.6, -1)
    c1 = sprout(whip(1.1, 3.2, 0, 2.2, 1), w1, .30, R / PHI ** 2.4)
    l1 = sprout(whip(.03, 3.6, 0, 2.0, -1), w1, .56, R / PHI ** 1.2)
    l2 = sprout(whip(.03, 3.4, 0, 2.0, -1), w2, .50, R / PHI ** 1.8)
    l3 = span(whip(.02, 4.0, .2, 2.4, -1), foot + (0, 5), (84, 125))
    for f in (lambda q: np.asarray(q, float), lambda q: mirror(q, 257)):
        for path, fat in ((l3, 1.6), (l1, 1.7), (l2, 1.4)):
            blade(cv, f(path), fat)
        stem(cv, f(c1), 1.2)
        ball(cv, *f(c1)[-1], 1.3, "silver")
        stem(cv, f(w3), 1.6)
        ball(cv, *f(w3)[-1], 1.4, "silver")
        stem(cv, f(w2), 2.1)
        stone(cv, *f(w2)[-1], 1.8)
        stem(cv, f(w1), 2.7)
        stone(cv, *f(w1)[-1], 2.2)
    crescent(cv, 128, 57, 17, 7.2, -5, 14)
    ball(cv, 128, 112, 9, "silver", -.08)
    ball(cv, 128, 112, 6.4, "gem", .02)
    for x, y in ((125, 109), (126, 108), (125, 108)):
        cv.dot(x, y, "gem", 1)
    for q, n in ((-90, 21), (-60, 13), (-120, 13)):  # a lily bud: 13 and 21, two neighbours of Fibonacci
        leaf(cv, 128 + 8 * math.cos(math.radians(q)), 112 + 8 * math.sin(math.radians(q)), q, n, 1.7)
    return cv


def rounded(w, h, d, r):
    """closed line at `d` pixels of the border, with round corners"""
    pts = []
    for cx, cy, a0 in ((w - 1 - d - r, d + r, -90), (w - 1 - d - r, h - 1 - d - r, 0), (d + r, h - 1 - d - r, 90), (d + r, d + r, 180)):
        for q in np.linspace(a0, a0 + 90, 24):
            pts.append((cx + r * math.cos(math.radians(q)), cy + r * math.sin(math.radians(q))))
    return resample(pts + pts[:1])


def even(cv, edge=14):
    """the same tone all along each straight side: the game stretches it, and any dot would become a stain"""
    n = cv.w
    for i in [*range(edge), *range(n - edge, n)]:
        cv.t[i, edge:n - edge] = np.median(cv.t[i, edge:n - edge])
        cv.t[edge:n - edge, i] = np.median(cv.t[edge:n - edge, i])
    return cv


def line():
    """128 x 128, cut 16: the thin border of the windows, 6 pixels from the outside; the ornaments hang on it"""
    cv = Canvas(128, 128)
    stroke(cv, rounded(128, 128, 5.5, 3), 1.5, 1.5, "silver", bias=-.08, dither=0)
    return even(cv)


def ring():
    """80 x 80: the moon circle round the portrait of a window"""
    cv = Canvas(80, 80)
    a = np.linspace(0, math.tau, 700)
    line = lambda r: np.stack([39.5 + r * np.cos(a), 39.5 + r * np.sin(a)], 1)
    stroke(cv, line(36.5), .5, .5, "silver", shadow=False)
    stroke(cv, line(31.5), 2.1, 2.1, "silver", shadow=False, groove=True)
    for q in range(0, 360, 15):
        r = math.radians(q)
        ball(cv, 39.5 + 36.5 * math.cos(r), 39.5 + 36.5 * math.sin(r), 1.6 if q % 45 == 0 else .8, "silver", shadow=False)
    for q in (45, 135, 225, 315):
        stone(cv, 39.5 + 34 * math.cos(math.radians(q)), 39.5 + 34 * math.sin(math.radians(q)), 2.4)
    return cv


def tip():
    """64 x 64, cut 14: the border of the tooltips, in greys; the game gives it the color of the item"""
    cv = Canvas(64, 64)
    stroke(cv, rounded(64, 64, 3, 5), 1.5, 1.5, "grey", bias=.12, shadow=False)
    for x in (5, 58):
        for y in (5, 58):
            ball(cv, x, y, 2.6, "grey", .14, shadow=False)
    return cv


def swirl():
    """256 x 256: the same golden stems, almost lost in the dark, behind the text of the windows"""
    cv = Canvas(256, 256)
    R = 78
    main = reach((10, 250), (150, 256 / PHI ** 2), R, 1.3, .3, 3.0, -1)
    lines = [(sprout(whip(1.2, 3.4, 0, 2.2, 1), main, .30, R / PHI ** 2), 2.4),
             (sprout(whip(1.2, 3.4, 0, 2.2, 1), main, .44, R / PHI ** 3), 1.9),
             (sprout(whip(.03, 4.0, 0, 2.0, 1), main, .14, R / PHI ** 2), 2.6), (main, 4.2)]
    for path, fat in lines:
        stroke(cv, path, .8, .6, "dusk", bulge=fat, groove=fat > 2, shadow=False, ink=False)
    rng = np.random.default_rng(SEED + 160)
    for path, _ in lines:
        for i in range(0, len(path), 24):
            x, y = path[i] + rng.normal(0, 7, 2)
            cv.dot(x, y, "dusk", rng.choice((.4, .5, .6)))
    for x, y, s in ((232, 70, 2), (92, 40, 2), (120, 176, 1)):
        spark(cv, x, y, s, "dusk", .3)
    return cv


def glow():
    """white halo in 10 steps of alpha, tinted and blended by the game"""
    yy, xx = np.mgrid[0:128, 0:128]
    q = np.hypot(xx - 63.5, yy - 63.5) / 63
    a = np.clip(1 - q, 0, 1) ** 1.9 * 10 + BAYER[yy % 4, xx % 4] * .8
    out = np.full((128, 128, 4), 255, np.uint8)
    out[..., 3] = np.clip(np.round(a), 0, 10) / 10 * 200
    return Image.fromarray(out)


def edgefile(src, cut):
    """border strip for LibSharedMedia: left, right, top, bottom, then the corners, 32 x 32 each.
    Top and bottom are stored turned, as the game expects."""
    n, w = 32, src.w
    cv = Canvas(n * 8, n)
    m = cut
    for name in "mtd":
        s, o = getattr(src, name), getattr(cv, name)
        parts = [s[m:m + n, :n], s[m:m + n, w - n:], s[:n, m:m + n][:, ::-1].T, s[w - n:, m:m + n][:, ::-1].T,
                 s[:n, :n], s[:n, w - n:], s[w - n:, :n], s[w - n:, w - n:]]
        for k, q in enumerate(parts):
            o[:, k * n:k * n + n] = q
    return cv


def icon():
    cv = Canvas(64, 64)
    sky = title()
    yy, xx = np.mgrid[0:64, 0:64]
    rng = np.random.default_rng(SEED + 190)
    q = np.hypot(xx - 32, yy - 30)
    cv.put(np.ones((64, 64), bool), "sky", np.clip(yy / 60 + .5 * np.clip(1 - q / 30, 0, 1), 0, 1), 1)
    for tone, low, high in ((.55, 22, 34), (.30, 16, 28), (.08, 10, 24)):
        for x in range(-2, 68, 8):
            if abs(x - 32) > 10 or tone > .4:
                fir(cv, max(0, min(63, x + int(rng.integers(-2, 3)))), 62, int(rng.integers(low, high)), tone, rng, .1)
    cv.put(yy > 58, "tree", .05, 0)
    lamp = lantern()
    on = shift(lamp.m >= 0, 0, 5)
    for name in "mtd":
        a = getattr(lamp, name)
        getattr(cv, name)[on] = np.roll(a, 5, 0)[on]
    for x, y, s in ((12, 20, 4), (52, 16, 3), (54, 40, 4), (10, 46, 3), (20, 9, 2), (45, 54, 2)):
        spark(cv, x, y, s)
    return cv


# ------------------------------------------------------------------ everything
def draw():
    """name -> canvas, in the materials of the palettes"""
    c = {"Window": window(), "Panel": panel(), "Title": title(), "Water": water(), "GlintA": glints(201), "GlintB": glints(202),
         "Slot": slot(), "Lantern": lantern(), "Mushrooms": mushrooms(), "Fern": fern(), "Flowers": flowers(),
         "Crest": crest(), "Trail": trail(), "Swirl": swirl(), "Line": line(), "Ring": ring()}
    for s in ("up", "over", "down", "off"):
        c["Button_" + s] = button(s)
    c["EdgeWood"] = edgefile(c["Panel"], 40)
    grey = branch()
    return c, {"Tip": tip(), "Branch": grey, "EdgeBranch": edgefile(grey, 40), "Bar": bar(), "Icon": icon()}


def aseprite(P):
    """forest and animated lights of one palette, painted by Aseprite; the still ornaments are already in Media"""
    tint = {"core": P.at("fae", .9), "arm": P.at("fae", .33)}
    cmd = [ASEPRITE, "-b", "--script-param", "root=" + os.path.abspath(ROOT), "--script-param", "key=" + P.key]
    for name, c in tint.items():
        cmd += ["--script-param", "%s=#%02x%02x%02x" % (name, *c)]
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "ramps.json")
        with open(data, "w") as f:
            json.dump({m: [[round(c) for c in tone] for tone in r] for m, r in P.ramps.items()}, f)
        cmd += ["--script-param", "data=" + data]
        for name in ("scene", "fx"):
            cmd += ["--script", os.path.join(ROOT, "tools", name + ".lua")]
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if "scene %s ok" % P.key not in done.stdout or "fx %s ok" % P.key not in done.stdout:
        raise RuntimeError("Aseprite: " + done.stdout + done.stderr)
    return {n: Image.open(os.path.join(OUT, "%s_%s.png" % (n, P.key))).convert("RGBA") for n in SCENE + FX}


def main():
    if not os.path.isfile(ASEPRITE):  # checked before the old pictures are removed
        raise SystemExit("Aseprite not found: %s. Set the ASEPRITE variable." % ASEPRITE)
    os.makedirs(os.path.join(ROOT, "Aseprite"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    only = [k for k in PALETTES if k in sys.argv[1:]]
    for f in os.listdir(OUT):  # pictures of an earlier run; make_mana.py owns Mana*.png and make_decor.py Decor*.png
        if f.endswith(".png") and not f.startswith(("Mana", "Decor")) and (not only or f[:-4].rsplit("_", 1)[-1] in only):
            os.remove(os.path.join(OUT, f))
    colored, shared = draw()
    pals = {k: Pal(k) for k in only or PALETTES}
    images = {k: {n: cv.image(P) for n, cv in colored.items()} for k, P in pals.items()}
    common = {n: cv.image(Pal(DEFAULT)) for n, cv in shared.items()}
    common["Glow"] = glow()
    for k, group in images.items():
        for n, im in group.items():
            im.save(os.path.join(OUT, "%s_%s.png" % (n, k)))
    for n, im in common.items():
        im.save(os.path.join(OUT, n + ".png"))
    with ThreadPoolExecutor(3) as pool:
        for k, extra in zip(pals, pool.map(aseprite, pals.values())):
            images[k].update(extra)
    from make_preview import preview, compare, animate, mock
    if only:
        mock(pals[only[0]], {**images[only[0]], **common}).convert("RGB").save(os.path.join(tempfile.gettempdir(), "sylve_%s.png" % only[0]))
        return
    preview(pals[DEFAULT], {**images[DEFAULT], **common}).save(os.path.join(ROOT, "preview.png"))
    compare(pals, images, common).save(os.path.join(ROOT, "palettes.png"))
    animate(pals[DEFAULT], {**images[DEFAULT], **common}, os.path.join(ROOT, "animation.gif"))
    print(sum(map(len, images.values())) + len(common), "textures")


if __name__ == "__main__":
    main()
