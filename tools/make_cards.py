"""Sylve: the newer pictures of the project page and of the README, in curseforge/images.

    python tools/make_cards.py

banner.jpg, social.jpg, windows_*.jpg, cast_*.gif and anim_portrait.gif are not captures: they are drawn with the pictures of the addon,
enlarged by whole numbers, and with its animations. The drawing itself is the one of make_reel.py. Needs captures/target.png for
the face in the portrait.
"""
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import make_reel as reel

OUT = os.path.join(reel.ROOT, "curseforge", "images")
LOOP = 8 / 1.5  # seconds: the light of the ornaments comes back to its start
RATE = 12
SILVER, SKY, WHITE = reel.SILVER, reel.SKY, reel.WHITE


def canvas(w, h):
    """make_reel.py draws for its own W and H: give it others before the first picture"""
    reel.W, reel.H = w, h
    im = reel.sky().copy()
    reel.drift(im, "Firs_feerie", 2, 5, h - 190, 0, .6, color=((30, 62, 126), (34, 72, 142)))
    reel.drift(im, "ManaMist", 3, 22, h - 260, 0, .25, True, soft=True)
    reel.drift(im, "Firs_feerie", 2, 9, h - 150, 40, 1, color=((7, 14, 38), (4, 8, 24)))
    return im


def small(im):
    return im.resize((im.width // reel.Z, im.height // reel.Z), Image.LANCZOS)


def banner():
    im = canvas(1600, 520)
    reel.add(im, reel.halo(600, .6), 800 - 600, 250 - 600, .8)
    reel.add(im, reel.seal(), 800 - reel.SEAL / 2, 250 - reel.SEAL / 2, .4)
    k = 3
    reel.ornament(im, "DecorMoon", k, "tl", 800 - 64 * k, 28, 1.6)
    reel.write(im, "Sylve", 160, 150, x=800)
    reel.write(im, "Interface theme", 340, 40, SKY, x=800)
    reel.write(im, "for World of Warcraft: Forever", 396, 32, SKY, x=800, head=False)
    reel.volute(im, 24, 170, 2, 2.0)
    reel.volute(im, 1600 - 24 - 512, 170, 2, 2.0, True)
    small(im).save(os.path.join(OUT, "banner.jpg"), quality=92)


def social():
    """the picture that other sites show with a link to the repository: 1280 x 640"""
    im = canvas(1280, 640)
    reel.add(im, reel.halo(600, .6), 640 - 600, 300 - 600, .8)
    reel.add(im, reel.seal(), 640 - reel.SEAL / 2, 300 - reel.SEAL / 2, .4)
    reel.ornament(im, "DecorMoon", 3, "tl", 640 - 64 * 3, 30, 1.6)
    reel.write(im, "Sylve", 160, 150, x=640)
    reel.write(im, "Interface theme for World of Warcraft: Forever", 340, 36, SKY, x=640, head=False)
    reel.base(im, 2.0, 400, 1)
    small(im).save(os.path.join(OUT, "social.jpg"), quality=92)


def windows(lang):
    w, k = reel.WORDS[lang], 2
    im = canvas(1600, 900)
    reel.write(im, w["box"], 44, 54, x=800)
    x0, y0 = 90, 130
    reel.lay(im, reel.pane(k), x0, y0)
    reel.write(im, w["title"], y0 + 47 * k, 28, SKY, x=x0 + (reel.BOX[0] + 60) * k / 2, glow=False)
    for i, (s, n) in enumerate(w["rows"]):
        y = y0 + (90 + 30 * i) * k
        reel.write(im, s, y, 34, SKY, x=x0 + 56 * k, head=False, glow=False, anchor="l")
        reel.write(im, n, y, 34, WHITE, x=x0 + (reel.BOX[0] + 4) * k, head=False, glow=False, anchor="r")
    for i, (color, x, y) in enumerate((((30, 255, 0), 850, 200), ((60, 140, 255), 1080, 400), ((190, 90, 255), 850, 600))):
        reel.add(im, reel.halo(300, .7), x + 200 - 300, y + 90 - 300, .35)
        reel.lay(im, reel.note(k, color), x, y)
        for j, s in enumerate(w["items"][i]):
            reel.write(im, s, y + (8 + 19 * j) * k, 28, color if j == 0 else WHITE, x=x + 16 * k, head=j == 0, glow=False, anchor="l")
    small(im).save(os.path.join(OUT, "windows_%s.jpg" % lang), quality=92)


def cast(t, lang):
    im = canvas(1000, 620)
    names = reel.WORDS[lang]["spells"]
    for i, (color, long, start) in enumerate((((.46, .66, 1.0), 10, 4.6), ((.42, .88, .98), 20, 6), ((.60, .70, .98), 6, .6))):
        left = max(0, long - start - t)
        full = left / long if i == 1 else 1 - left / long  # fishing is a channel: it empties
        reel.castbar(im, 120 + 180 * i, t, names[i], color, left, full, -9, i)
    return im.resize((720, 446), Image.LANCZOS)


def portrait(t, _):
    im = canvas(480, 480)
    k, zoom, c = 2, 3, 240
    ring, level = reel.beast(zoom)
    reel.add(im, reel.halo(260, .9), c - 260, c - 260)
    reel.lay(im, ring, c - 64 * zoom, c - 64 * zoom)
    reel.ornament(im, "DecorHalo", k, "tl", c - 128 * k, c - 128 * k + .6 * zoom, t)
    reel.lay(im, level, c - 64 * zoom, c - 64 * zoom)
    return small(im)


def film(job):
    name, draw, lang = job
    with tempfile.TemporaryDirectory() as folder:
        for i in range(round(LOOP * RATE)):
            globals()[draw](i / RATE, lang).convert("RGB").save(os.path.join(folder, "%03d.png" % i))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(RATE), "-i", os.path.join(folder, "%03d.png"), "-vf",
                        "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                        os.path.join(OUT, name + ".gif")], check=True)


def work(job):
    if job[0] == "banner":
        banner()
    elif job[0] == "social":
        social()
    elif job[0] == "windows":
        windows(job[1])
    else:
        film(job)


if __name__ == "__main__":
    # one process for each: the sizes of the pictures are kept with what make_reel.py remembers
    with Pool(6, maxtasksperchild=1) as pool:
        pool.map(work, [("banner",), ("social",), ("windows", "en"), ("windows", "fr"), ("cast_en", "cast", "en"), ("cast_fr", "cast", "fr"),
                        ("anim_portrait", "portrait", "")], 1)
