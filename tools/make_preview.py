"""preview.png, palettes.png and animation.gif: a mock-up built from the real textures.
It imitates how the game cuts, repeats and animates them. It is not a screenshot."""
import functools
import math
import os
from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Fonts")
TEXT, HEAD = "SylveText-Medium.ttf", "SylveText-SemiBold.ttf"  # text and numbers, then titles
FRAMES = 64  # one loop of the mock-up: 64 x 100 ms = 6.4 s
STEP = 100
HOLD = 2  # the animated textures change every 2 frames of the mock-up: 200 ms, as in tools/fx.lua
W, H = 960, 640


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


@functools.lru_cache(None)
def font(n, head=False):
    return ImageFont.truetype(os.path.join(FONTS, HEAD if head else TEXT), n)


def tile(dst, im, x0, y0, x1, y1):
    if x1 <= x0 or y1 <= y0:
        return
    box = Image.new("RGBA", (x1 - x0, y1 - y0))
    for y in range(0, box.height, im.height):
        for x in range(0, box.width, im.width):
            box.paste(im, (x, y))
    dst.alpha_composite(box, (x0, y0))


def sliced(dst, im, x0, y0, x1, y1, cut, cutv=None, center=True):
    l, t = cut, cutv or cut
    w, h = im.size
    cx, cy = ((0, l), (l, w - l), (w - l, w)), ((0, t), (t, h - t), (h - t, h))
    dx, dy = (x0, x0 + l, x1 - l, x1), (y0, y0 + t, y1 - t, y1)
    for j in range(3):
        for i in range(3):
            if i == j == 1 and not center:
                continue
            tile(dst, im.crop((cx[i][0], cy[j][0], cx[i][1], cy[j][1])), dx[i], dy[j], dx[i + 1], dy[j + 1])


def text(d, xy, s, c, n=13, head=False, anchor="la", outline=False, shadow=True, zoom=1):
    """dark shadow under light text; a full outline where the background is bright (bars, icons)"""
    x, y = xy[0] * zoom, xy[1] * zoom
    face = font(n * zoom, head)
    if outline:
        d.text((x, y), s, font=face, fill=c, anchor=anchor, stroke_width=zoom, stroke_fill=(0, 0, 0))
        return
    if shadow:
        d.text((x + zoom, y + zoom), s, font=face, fill=(0, 0, 0), anchor=anchor)
    d.text((x, y), s, font=face, fill=c, anchor=anchor)


def tint(im, c, alpha=1.0):
    r, g, b, a = im.split()
    return Image.merge("RGBA", [ch.point(lambda v, k=k: v * k // 255) for ch, k in zip((r, g, b), c)] + [a.point(lambda v: int(v * alpha))])


def fade(im, alpha):
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * alpha))))


def flip(im):
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def cell(im, f, w, h):
    k = im.width // w
    return im.crop((f % k * w, f // k * h, f % k * w + w, f // k * h + h))


def spell(i):
    im = Image.new("RGB", (36, 36))
    base = ((150, 70, 50), (60, 100, 140), (70, 120, 70), (140, 120, 60), (110, 70, 130), (70, 120, 130))[i % 6]
    for y in range(36):
        for x in range(36):
            k = 1.25 - math.hypot(x - 14, y - 12) / 30
            im.putpixel((x, y), tuple(min(255, int(v * k)) for v in base))
    return im.convert("RGBA")


def halo(im, I, P, x, y, size, alpha):
    im.alpha_composite(tint(I["Glow"].resize((size, size), Image.NEAREST), tuple(int(c) for c in mix(P.light, P.magic, .7)), alpha), (x - size // 2, y - size // 2))


def mock(P, I, f=20, zoom=1):
    """one moment of the interface; f = frame of the animation, 0 to FRAMES - 1.
    The pictures are pixel art and grow in whole pixels; the text is written last, at the final size,
    as the game does"""
    notes = []

    def note(*args, **more):
        notes.append((args, more))

    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):  # a neutral landscape behind the interface
        c = mix((88, 104, 122), (150, 142, 128), y / 360) if y < 360 else mix((86, 92, 62), (52, 58, 42), (y - 360) / 280)
        d.line([(0, y), (W, y)], fill=c)
    wave = .5 + .5 * math.sin(f / FRAMES * math.tau)  # one slow breath per loop
    beat = f // HOLD
    cream = tuple(int(c) for c in P.text)
    ink = tuple(int(c) for c in P.ink)

    def frame(x0, y0, x1, y1, title, paper=False):
        if paper:
            d.rectangle([x0, y0, x1, y1], fill=(214, 190, 146))
        else:
            forest(x0, y0, x1, y1)
        tile(im, I["Title"], x0, y0, x1, y0 + 30)
        d.rectangle([x0, y0 + 30, x1, y0 + 31], fill=ink)
        if not paper:
            tile(im, I["Water"], x0, y1 - 62, x1, y1 + 2)
            tile(im, fade(I["GlintA"], .20 + .80 * wave), x0, y1 - 29, x1, y1 + 2)
            tile(im, fade(I["GlintB"], 1 - .80 * wave), x0, y1 - 29, x1, y1 + 2)
        mid = (x0 + x1) // 2
        halo(im, I, P, mid, y0 - 76, 128, .25 + .28 * wave)
        im.alpha_composite(I["Crest"], (mid - 128, y0 - 137))
        im.alpha_composite(cell(I["CrestFx"], beat, 256, 128), (mid - 128, y0 - 137))
        sliced(im, I["Window"], x0 - 16, y0 - 28, x1 + 16, y1 + 18, 64, center=False)
        note((mid, y0 + 15), title, cream, 19, True, "mm")

    def forest(x0, y0, x1, y1):
        """far to near: haze, rays, far trees, trunk, leaves, then three veils of stars that take turns"""
        w, h = x1 - x0, y1 - y0
        box = Image.new("RGBA", (w, h))
        tile(box, I["Body"], 0, 0, w, h)
        box.alpha_composite(fade(I["Rays"], .75 + .25 * wave), (max(0, (w - 256) // 2 - 10), 16))
        tile(box, I["Firs"], 0, h - 118, w, h - 38)
        box.alpha_composite(flip(I["Tree"]), (w - 128, h - 48 - 256))
        for k, n in enumerate(("DustA", "DustB", "DustC")):
            tile(box, fade(I[n], .5 + .5 * math.sin((f / FRAMES + k / 3) * math.tau)), 0, 30, w, h)
        tile(box, I["Canopy"], 0, 4, w, 116)
        box.alpha_composite(I["Vine"], (w // 2 + 34, 30))
        im.alpha_composite(box, (x0, y0))

    def btn(x, y, w, label, state="up"):
        sliced(im, I["Button_" + state], x, y, x + w, y + 26, 16, 10)
        o = 1 if state == "down" else 0
        note((x + w // 2 + o, y + 13 + o), label, (160, 167, 178) if state == "off" else cream, 15, False, "mm")

    frame(44, 146, 394, 500, "Personnage")
    halo(im, I, P, 372, 182, 76, .32 + .30 * wave)
    im.alpha_composite(I["Lantern"], (340, 146))
    halo(im, I, P, 96, 434, 104, .30 + .30 * (1 - wave))
    im.alpha_composite(I["Mushrooms"], (70, 398))
    im.alpha_composite(I["Fern"], (256, 398))
    for i, (a, b) in enumerate((("Force", "42"), ("Agilité", "57"), ("Endurance", "88"), ("Intelligence", "120"), ("Esprit", "96"))):
        note((72, 194 + i * 24), a, mix(P.light, (255, 255, 255), .45), 16)
        note((336, 194 + i * 24), b, (248, 246, 240), 16, anchor="ra")
    btn(66, 326, 134, "Normal")
    btn(222, 326, 134, "Survol", "over")
    btn(66, 360, 134, "Pressé", "down")
    btn(222, 360, 134, "Désactivé", "off")
    frame(456, 146, 700, 368, "Quête", True)
    note((474, 186), "Un service à rendre", (48, 28, 14), 19, True, shadow=False)
    for i, line in enumerate(("Le parchemin reste clair,", "le texte foncé reste lisible.")):
        note((474, 218 + i * 22), line, (48, 28, 14), 16, shadow=False)
    btn(482, 316, 96, "Accepter")
    btn(584, 316, 96, "Refuser")
    for y, c, name in ((120, (163, 53, 238), "Bâton du vieux chêne"), (232, (30, 255, 0), "Ceinture de mousse"), (344, None, "Objet commun")):
        x = 734
        d.rectangle([x + 2, y + 2, x + 202, y + 98], fill=mix(P.ground, (0, 0, 0), .25))
        shade = mix(c, P.at("wood", .7), .35) if c else P.at("silver", .62)
        sliced(im, tint(I["Branch"], shade), x - 3, y - 3, x + 207, y + 103, 24, center=False)
        note((x + 16, y + 9), name, c or (255, 255, 255), 16)
        note((x + 16, y + 31), "Arme à deux mains", (255, 255, 255), 15)
        note((x + 16, y + 50), "+12 Intelligence", (255, 255, 255), 15)
        note((x + 16, y + 69), "Équipé : soins +18", (30, 255, 0), 15)
    x, y = 474, 420
    d.rectangle([x, y, x + 210, y + 66], fill=mix(P.ground, (0, 0, 0), .3))
    note((x + 12, y + 2), "Joueur", (255, 255, 255), 15)
    for yy, c, full, lab in ((y + 24, (60, 190, 70), .82, "2 460 / 3 000"), (y + 43, (60, 110, 230), .64, "1 920 / 3 000")):
        d.rectangle([x + 10, yy, x + 200, yy + 16], fill=(12, 12, 14))
        tile(im, tint(I["Bar"], c), x + 10, yy, x + 10 + int(190 * full), yy + 16)
        note((x + 105, yy + 8), lab, (255, 255, 255), 14, False, "mm", True)
    sliced(im, I["Panel"], x - 13, y - 16, x + 223, y + 79, 32, center=False)
    for i in range(12):
        bx = 230 + i * 42
        im.alpha_composite(spell(i), (bx, 578))
        sliced(im, I["Slot"], bx - 3, 575, bx + 39, 617, 16, center=False)
        note((bx + 33, 579), "1234567890)="[i], (255, 255, 255), 14, False, "ra", True)
    for art, x, g in ((I["Trail"], -24, False), (I["Trail"], 728, True)):
        fx = cell(I["TrailFx"], beat, 256, 128)
        im.alpha_composite(flip(art) if g else art, (max(0, x), 510), (max(0, -x), 0))
        im.alpha_composite(flip(fx) if g else fx, (max(0, x), 510), (max(0, -x), 0))
    for k, (x, y) in enumerate(((426, 470), (724, 180), (944, 330))):
        im.alpha_composite(cell(I["Sparkle"], (beat + k * 5) % 16, 32, 32), (x - 16, y - 16))
    for k, (x, y) in enumerate(((742, 484), (884, 492), (816, 474))):
        a = f / FRAMES * math.tau + k * 2.4
        im.alpha_composite(cell(I["Firefly"], (beat + k * 7) % 16, 16, 16), (round(x + 10 * math.cos(a)), round(y + 5 * math.sin(a))))
    im = im.resize((W * zoom, H * zoom), Image.NEAREST) if zoom > 1 else im
    d = ImageDraw.Draw(im)
    for args, more in notes:
        text(d, *args, **more, zoom=zoom)
    return im


def compare(pals, images, common):
    out = Image.new("RGB", (W * 2 + 30, 3 * (H + 40)), (30, 33, 38))
    d = ImageDraw.Draw(out)
    for i, key in enumerate(pals):
        x, y = 10 + i % 2 * (W + 10), 30 + i // 2 * (H + 40)
        out.paste(mock(pals[key], {**images[key], **common}).convert("RGB"), (x, y))
        d.text((x, y - 26), key, font=font(18, True), fill=(230, 232, 236))
    return out


def animate(P, I, path):
    shots = [mock(P, I, f).convert("RGB") for f in range(FRAMES)]
    pal = shots[20].quantize(256, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    shots = [s.quantize(palette=pal, dither=Image.Dither.NONE) for s in shots]
    shots[0].save(path, save_all=True, append_images=shots[1:], duration=STEP, loop=0, optimize=False)


def preview(P, I):
    m = mock(P, I, zoom=2)
    pad, lab, width = 24, 26, 2120
    order = ["Window", "Panel", "Branch", "Crest", "Trail", "Swirl", "Slot", "Icon", "Lantern", "Mushrooms", "Flowers", "Fern", "Glow", "Firefly", "Sparkle",
             "Title", "Water", "GlintA", "GlintB", "Body", "Bar", "Button_up", "Button_over", "Button_down", "Button_off", "EdgeWood", "EdgeBranch",
             "CrestFx", "TrailFx"]
    items, x, y, row = [], pad, 0, 0
    for n in order:
        k = 2 if n.endswith("Fx") else 4
        im = I[n].resize((I[n].width * k, I[n].height * k), Image.NEAREST)
        if x + im.width > width - pad and x > pad:
            x, y, row = pad, y + row + lab + pad, 0
        items.append((n, im, k, x, y))
        x, row = x + max(im.width, 190) + pad, max(row, im.height)
    top = 70 + m.height + 90
    out = Image.new("RGBA", (width, top + y + row + lab + pad * 2), (54, 58, 62, 255))
    d = ImageDraw.Draw(out)
    d.text((pad, 20), "Sylve, palette %s : maquette x2 (simulation, pas une capture du jeu)" % P.key, font=font(30, True), fill=(230, 232, 236))
    out.alpha_composite(m, (pad, 70))
    d.text((pad, top - 56), "Textures x4 (planches animées x2)", font=font(30, True), fill=(230, 232, 236))
    for n, im, k, x, y in items:
        d.text((x, top + y), "%s  %dx%d" % (n, im.width // k, im.height // k), font=font(18), fill=(214, 218, 224))
        out.alpha_composite(im, (x, top + y + lab))
    return out.convert("RGB")
