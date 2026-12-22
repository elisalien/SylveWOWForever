"""Sylve: the pictures of the project page, in curseforge/images.

    python tools/make_page.py

interface.jpg, overview_*.jpg and the GIFs come from captures/ (the game's own window, kept out of the repository). What tells who
or where the player is (name, level, place, time, chat tab) is replaced by a few flat colors before anything is saved.
The banner, the windows, the cast bar and the portrait come from make_cards.py. how_*.png and parts_*.png are drawings, made with the pictures of the addon at one pixel for one pixel.
"""
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
from make_ingame import button, cell, load, put, tip, wide, window
from make_preview import fade, flip, sliced, spell, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPTURES, OUT = os.path.join(ROOT, "captures"), os.path.join(ROOT, "curseforge", "images")
SKY, SILVER, WHITE, GREY = (171, 215, 255), (220, 232, 255), (255, 255, 255), (150, 166, 196)

# x0, y0, x1, y1 in a window of 1920 x 1080
PRIVATE = [(322, 441, 452, 477), (245, 471, 273, 495), (1741, 2, 1870, 20), (1713, 128, 1773, 147), (1773, 237, 1832, 254),
           (805, 254, 1142, 332), (113, 699, 141, 717), (1625, 272, 1679, 291)]


def hide(im, x=0, y=0):
    """im is the part of the capture whose top left corner is x, y"""
    for x0, y0, x1, y1 in PRIVATE:
        box = (max(0, x0 - x), max(0, y0 - y), min(im.width, x1 - x), min(im.height, y1 - y))
        if box[0] >= box[2] or box[1] >= box[3]:
            continue
        w, h = box[2] - box[0], box[3] - box[1]
        few = im.crop(box).resize((max(1, w // 45), max(1, h // 30)), Image.BOX)
        im.paste(few.resize((w, h), Image.BICUBIC), box)
    return im


def night(w, h):
    im, body = Image.new("RGBA", (w, h)), load("Body_feerie")
    for x in range(0, w, 256):
        for y in range(0, h, 256):
            im.paste(body, (x, y))
    put(im, fade(wide(load("Firs_feerie"), w), .5), 0, h - 80)
    return im


def border(im):
    sliced(im, load("Line_feerie"), 0, 0, im.width, im.height, 16, center=False)
    return im


def number(d, x, y, n):
    d.ellipse((x - 19, y - 19, x + 19, y + 19), fill=(10, 18, 48), outline=(143, 166, 204), width=3)
    text(d, (x, y), str(n), SILVER, 21, True, "mm", shadow=False)


def save(im, name):
    im.convert("RGB").save(os.path.join(OUT, name + ".png"), optimize=True)


# ---------------------------------------------------------------- the real screen

MARKS = [(505, 700), (278, 402), (150, 1000), (695, 962), (1535, 280), (1690, 70)]
OVERVIEW = {
    "en": ("Sylve in the game, here with FlareUI and HealKit",
           ["Chat: ornaments and moon (FlareUI)", "Portraits: a vine (HealKit)", "Volutes and moving smoke",
            "A silver frame on each button", "Quest title (FlareUI)", "Minimap: silver line (FlareUI)"]),
    "fr": ("Sylve dans le jeu, ici avec FlareUI et HealKit",
           ["Chat : ornements et lune (FlareUI)", "Portraits : une liane (HealKit)", "Volutes et fumée qui bouge",
            "Un cadre d'argent par bouton", "Titre des quêtes (FlareUI)", "Minicarte : ligne d'argent (FlareUI)"]),
}


def overview(lang):
    title, legend = OVERVIEW[lang]
    shot = hide(Image.open(os.path.join(CAPTURES, "overview.png")).convert("RGBA"))
    im = night(1920, 1080 + 210)
    im.paste(shot, (0, 0))
    d = ImageDraw.Draw(im)
    for i, (x, y) in enumerate(MARKS):
        number(d, x, y, i + 1)
    text(d, (960, 1098), title, SILVER, 34, True, "ma")
    for i, s in enumerate(legend):
        x, y = 90 + i % 3 * 610, 1176 + i // 3 * 58
        number(d, x, y, i + 1)
        text(d, (x + 34, y), s, SKY, 25, False, "lm")
    border(im).convert("RGB").save(os.path.join(OUT, "overview_%s.jpg" % lang), quality=90)


# ---------------------------------------------------------------- the interface alone

# The opaque parts are cut out of the capture. The game shows through the ornaments, so these are laid again with the
# pictures of the addon, at their own places.
BARS = [(427, 990, 947, 1036), (961, 990, 1481, 1036), (411, 1036, 925, 1078)]
MENU = [(x, 1041, x + 23, 1071) for x in (931, 956, 981, 1006, 1030, 1055, 1080, 1104, 1129, 1154, 1178)] + [
    (1203, 1038, 1230, 1077), (1235, 1038, 1273, 1077)] + [(x, 1038, x + 39, 1077) for x in (1278, 1321, 1364, 1407, 1459)]
BUTTONS = [(1726, 50, 11), (1750, 50, 11), (1785, 46, 12), (1859, 51, 12), (1890, 56, 16), (1718, 102, 12), (1897, 91, 12), (1749, 237, 12)]


def disc(shot, x, y, r):
    """a round piece of the capture, with a soft edge"""
    box = (x - r - 1, y - r - 1, x + r + 2, y + r + 2)
    side = 2 * r + 3
    mask = Image.new("L", (side * 4, side * 4))
    ImageDraw.Draw(mask).ellipse((4, 4, side * 4 - 5, side * 4 - 5), fill=255)
    piece = shot.crop(box)
    piece.putalpha(mask.resize((side, side), Image.LANCZOS))
    return piece


def corners(dst, name, x, y, w, h, out, skip=()):
    art = load(name)
    for right in (0, 1):
        for low in (0, 1):
            if (right, low) in skip:
                continue
            t = art.transpose(Image.FLIP_LEFT_RIGHT) if right else art
            t = t.transpose(Image.FLIP_TOP_BOTTOM) if low else t
            put(dst, t, x + (w - art.width + out if right else -out), y + (h - art.height + out if low else -out))


def chat(shot):
    """the border of FlareUI is at 25, 698, 473, 931 of the capture"""
    im, x, y, w, h = Image.new("RGBA", (500, 290)), 25, 38, 448, 233
    im.paste((8, 11, 24, 235), (x, y, x + w, y + h))
    d = ImageDraw.Draw(im)
    d.line((x, y + 24, x + w, y + 24), fill=(60, 74, 110, 255))
    d.rectangle((x, y, x + w, y + h), outline=(16, 24, 48, 255))
    d.rectangle((x + 1, y + 1, x + w - 1, y + h - 1), outline=(110, 134, 178, 255))
    text(d, (40, 41), "Général", SKY, 15)
    tools = shot.crop((390, 701, 462, 717)).convert("L").point(lambda v: 0 if v < 70 else min(255, (v - 70) * 3))
    im.paste((150, 142, 128, 255), (390, 41), tools)
    corners(im, "DecorCorner", x, y, w, h, 11)
    bud = load("DecorBud")
    left = bud.transpose(Image.ROTATE_90).transpose(Image.FLIP_TOP_BOTTOM)
    put(im, bud.transpose(Image.FLIP_TOP_BOTTOM), x + w // 2 - 32, y + h - 17)
    put(im, left, x - 15, y + h // 2 - 32)
    put(im, left.transpose(Image.FLIP_LEFT_RIGHT), x + w - 17, y + h // 2 - 32)
    put(im, load("DecorMoon"), x + w // 2 - 64, y - 29)
    return im


def portrait(shot):
    """0, 0 is 225, 405 of the capture"""
    im = Image.new("RGBA", (250, 146))
    im.paste(shot.crop((317, 427, 463, 497)), (92, 22))
    im.alpha_composite(disc(shot, 278, 460, 36), (278 - 37 - 225, 460 - 37 - 405))
    halo = flip(load("DecorHalo")).resize((142, 142), Image.LANCZOS)
    put(im, halo, 278 - 71 - 225, 460 - 71 - 405)
    ImageDraw.Draw(im).ellipse((19, 64, 45, 90), fill=(16, 20, 32, 255), outline=(84, 98, 128, 255))  # the level
    corners(im, "DecorTwig", 92, 22, 146, 70, 8, ((0, 0), (0, 1)))
    im.paste(shot.crop((316, 501, 463, 545)), (91, 96))
    return im


def minimap(shot):
    """0, 0 is 1700, 20 of the capture"""
    im = Image.new("RGBA", (220, 235))
    im.paste(shot.crop((1713, 55, 1894, 235)), (13, 35))
    im.paste(shot.crop((1738, 25, 1762, 39)), (38, 5))
    for x, y, r in BUTTONS:
        im.alpha_composite(disc(shot, x, y, r), (x - r - 1 - 1700, y - r - 1 - 20))
    return im


def quests(shot):
    im = Image.new("RGBA", (228, 64))
    im.paste(shot.crop((1556, 267, 1782, 295)), (0, 34))
    put(im, load("DecorMoon"), 1669 - 64 - 1556, 0)
    return im


def interface():
    w, h, low = 1660, 740, 700
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        k = y / h
        d.line((0, y, w, y), fill=(int(9 + 7 * k), int(14 + 12 * k), int(32 + 24 * k), 255))
    raw = Image.open(os.path.join(CAPTURES, "overview.png")).convert("RGBA")
    shot = hide(raw.copy())
    # what is hidden gives way to the ground or the color just beside it: the name of the place, a logo that stands
    # half out of the map, the number of quests
    for box, x, y in (((1731, 106, 1774, 127), 1731, 127), ((1731, 106, 1748, 127), 1715, 127), ((1735, 196, 1757, 218), 1714, 215),
                      ((1682, 272, 1712, 291), 1624, 272), ((1682, 272, 1712, 291), 1652, 272)):
        shot.paste(raw.crop(box), (x, y))

    def big(part, x, y):
        put(im, part.resize((part.width * 3 // 2, part.height * 3 // 2), Image.LANCZOS), x, y)

    big(chat(shot), 40, 70)
    big(portrait(shot), 796, 150)
    big(minimap(shot), 1165, 20)
    big(quests(shot), 1160, 400)
    im.paste(shot.crop((1826, 351, 1917, 868)), (1530, 24))
    dx, dy = w // 2 - (411 + 1498) // 2, low - 1078
    for t in (cell(load("TrailFx_feerie"), 6), load("Trail_feerie")):
        put(im, t, 411 + dx - 256 + 17, low - 126)
        put(im, flip(t), 1498 + dx - 17, low - 126)
    for box in BARS + MENU:
        piece = shot.crop(box)
        mask = Image.new("L", piece.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, piece.width - 1, piece.height - 1), 3 if box in MENU else 0, fill=255)
        im.paste(piece, (box[0] + dx, box[1] + dy), mask)
    im.convert("RGB").save(os.path.join(OUT, "interface.jpg"), quality=93, subsampling=0)


# ---------------------------------------------------------------- how it works

HOW = {
    "en": ("How it works", ["1. The game draws its window", "2. Sylve makes the metal transparent", "3. and lays its pictures on top"],
           "The content, size and place of the window stay the same.", "Drawing, not a screenshot",
           "Character", ("Strength", "Agility", "Stamina", "Intellect", "Spirit"), "Close"),
    "fr": ("Comment ça marche", ["1. Le jeu dessine sa fenêtre", "2. Sylve rend le métal transparent", "3. et pose ses images par-dessus"],
           "Le contenu, la taille et la place de la fenêtre ne changent pas.", "Dessin, pas une capture du jeu",
           "Personnage", ("Force", "Agilité", "Endurance", "Intelligence", "Esprit"), "Fermer"),
}


def rows(d, x, y, w, names, warm):
    for i, (a, b) in enumerate(zip(names, (42, 57, 88, 120, 96))):
        text(d, (x + 26, y + 66 + 24 * i), a, (255, 209, 0) if warm else SKY, 15)
        text(d, (x + w - 30, y + 66 + 24 * i), str(b), WHITE, 15, False, "ra")


def how(lang):
    title, steps, foot, note, name, stats, close = HOW[lang]
    w, h, top = 400, 270, 150
    im = night(1600, 560)
    d = ImageDraw.Draw(im)
    text(d, (800, 26), title, SILVER, 36, True, "ma")
    for i, s in enumerate(steps):
        x = 90 + i * 510
        text(d, (x + w // 2, 92), s, SKY, 21, True, "ma")
        if i < 2:
            d.rectangle((x, top, x + w, top + h), fill=(34, 31, 28, 255))
            if i == 0:  # a plain metal frame, ours: no picture of the game is copied here
                for k, c in enumerate(((52, 46, 40), (128, 112, 90), (176, 156, 124), (128, 112, 90), (52, 46, 40), (52, 46, 40))):
                    d.rectangle((x - 5 + k, top - 5 + k, x + w + 5 - k, top + h + 5 - k), outline=c)
                d.rectangle((x + 1, top + 1, x + w - 1, top + 22), fill=(84, 72, 58, 255))
                d.rectangle((x + w // 2 - 50, top + 231, x + w // 2 + 50, top + 252), fill=(120, 22, 16, 255), outline=(176, 156, 124))
            else:
                for k in range(0, w, 14):
                    for y in (top, top + h):
                        d.line((x + k, y, x + k + 6, y), fill=(120, 134, 160))
                for k in range(0, h, 14):
                    for c in (x, x + w):
                        d.line((c, top + k, c, top + k + 6), fill=(120, 134, 160))
            text(d, (x + w // 2 + 14, top + 3), name, (255, 209, 0), 15, True, "ma")
            text(d, (x + w // 2, top + 233), close, (255, 209, 0), 14, False, "ma")
            d.ellipse((x - 2, top - 4, x + 52, top + 50), fill=(74, 58, 92, 255), outline=(176, 156, 124) if i == 0 else None, width=4)
            text(d, (x + w + 55, top + h // 2), "›", SILVER, 70, True, "mm")
        else:
            window(im, d, x, top, w, h, name, 0)
            button(im, d, x + w // 2 - 50, top + 231, 100, close)
        rows(d, x, top, w, stats, i < 2)
    text(d, (800, 474), foot, SILVER, 23, False, "ma")
    text(d, (1576, 526), note, GREY, 15, False, "ra")
    save(border(im), "how_" + lang)


# ---------------------------------------------------------------- the parts

PARTS = {
    "en": ("Keep only the parts you like", "A command turns its part on or off, then type /reload. The last one shows a preview of the glow.", "Drawing, not a screenshot",
           [("Windows", "/sylve windows"), ("Tooltips", "/sylve tooltips"), ("Action bars", "/sylve bar"),
            ("Easier font", "/sylve font"), ("Calm colors", "/sylve colors"), ("Low mana glow (HealKit)", "/sylve mana")],
           "Quest", ("Old oak staff", "Two-hand", "+12 Intellect"), "larger text: /sylve size 0 to 6", ("Quest title", "Copper", "Warning")),
    "fr": ("Garde seulement ce que tu aimes", "Une commande active ou coupe sa partie, puis tape /reload. La dernière montre un aperçu du halo.", "Dessin, pas une capture du jeu",
           [("Fenêtres", "/sylve fenetres"), ("Infobulles", "/sylve infobulles"), ("Barres d'action", "/sylve barre"),
            ("Police plus lisible", "/sylve police"), ("Couleurs calmes", "/sylve couleurs"), ("Halo de mana basse (HealKit)", "/sylve mana")],
           "Quête", ("Bâton du vieux chêne", "Deux mains", "+12 Intelligence"), "texte plus grand : /sylve taille 0 à 6", ("Titre de quête", "Cuivre", "Alerte")),
}


def cool(c):
    """ns.cool of Colors.lua"""
    r, g, b = (v / 255 for v in c)
    hue, force, light = (g - b) / (r - b), min(1, (r - b) / r / .6), .55 + .45 * r
    if hue < .31:
        return c
    return tuple(int(255 * v + .5) for v in (light * (.92 + (.36 + .38 * hue - .92) * force),
                                             light * (.96 + (.58 + .32 * hue - .96) * force), light))


def parts(lang):
    title, sub, note, names, quest, item, size, tints = PARTS[lang]
    im = night(1600, 900)
    d = ImageDraw.Draw(im)
    text(d, (800, 26), title, SILVER, 36, True, "ma")
    text(d, (800, 78), sub, SKY, 22, False, "ma")
    for i, (name, command) in enumerate(names):
        w, h = 480, 340
        x, y = 50 + i % 3 * 510, 130 + i // 3 * 368
        card = Image.new("RGBA", (w, h), (8, 13, 36, 235))
        c = ImageDraw.Draw(card)
        if i == 0:
            window(card, c, 60, 44, 360, 190, quest, 0)
        elif i == 1:
            for k, (tx, ty, color) in enumerate(((40, 40, (163, 53, 238)), (236, 118, (30, 255, 0)))):
                tip(card, c, tx, ty, 210, [(item[0], color), (item[1], WHITE), (item[2], WHITE)], color)
        elif i == 2:
            left = 144
            put(card, cell(load("TrailFx_feerie"), 6), left - 256 + 40, 100)
            put(card, load("Trail_feerie"), left - 256 + 40, 100)
            for row in range(2):
                for k in range(6):
                    sx, sy = left + 40 + k * 48, 181 - row * 48
                    put(card, spell(k + row * 5).resize((46, 46), Image.LANCZOS), sx, sy)
                    sliced(card, load("Slot_feerie"), sx - 1, sy - 1, sx + 47, sy + 47, 16, center=False)
        elif i == 3:
            text(c, (w // 2, 44), "I l 1", SILVER, 92, True, "ma")
            text(c, (w // 2, 180), size, SKY, 19, False, "ma")
        elif i == 4:
            for k, (s, color) in enumerate(zip(tints, ((255, 209, 0), (205, 127, 50), (255, 32, 32)))):
                text(c, (50, 56 + 60 * k), s, color, 24, True)
                text(c, (w // 2 + 6, 56 + 60 * k), "›", GREY, 24, True)
                text(c, (w // 2 + 40, 56 + 60 * k), s, cool(color), 24, True)
        else:
            glow = Image.new("RGBA", (w, 244), (22, 30, 52, 255))
            for file in ("ManaMist", "ManaWisps", "ManaSparkA", "ManaSparkB", "ManaSparkC"):
                strip = load(file)
                put(glow, wide(strip, w), 0, 244 - strip.height)
            seal = load("ManaSigil")
            put(glow, seal, -128, 244 - 128)
            put(glow, seal, w - 128, 244 - 128)
            card.paste(glow, (0, 0))
        c.rectangle((0, h - 92, w, h), fill=(10, 18, 48, 255))
        text(c, (w // 2, h - 82), name, SILVER, 24, True, "ma")
        text(c, (w // 2, h - 44), command, (108, 214, 244), 22, False, "ma")
        put(im, border(card), x, y)
    text(d, (1576, 872), note, GREY, 15, False, "ra")
    save(border(im), "parts_" + lang)


# ---------------------------------------------------------------- the real animations: name, x, y, width, height, seconds, zoom

CLIPS = [("anim_bars", 160, 940, 640, 140, 6.4, 1), ("anim_ornaments", 0, 660, 500, 290, 8, 1)]


def clip(name, x, y, w, h, seconds, zoom):
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-t", str(seconds), "-i", os.path.join(CAPTURES, "overview.mkv"), "-vf",
                        "fps=10,crop=%d:%d:%d:%d:exact=1" % (w, h, x, y), os.path.join(folder, "%03d.png")], check=True)
        frames = [hide(Image.open(os.path.join(folder, f)).convert("RGB"), x, y) for f in sorted(os.listdir(folder))]
        for i, f in enumerate(frames):
            f.resize((w * zoom, h * zoom), Image.LANCZOS).save(os.path.join(folder, "o%03d.png" % i))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "10", "-i", os.path.join(folder, "o%03d.png"), "-vf",
                        "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                        os.path.join(OUT, name + ".gif")], check=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    interface()
    for lang in ("en", "fr"):
        overview(lang)
        how(lang)
        parts(lang)
    for c in CLIPS:
        clip(*c)
