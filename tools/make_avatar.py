"""Sylve: curseforge/avatar.png, the 400 x 400 picture of the project page.

    python tools/make_avatar.py

The icon of the addon, each pixel drawn as 6 x 6, in a silver border 8 pixels wide.
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE, BORDER = 400, 8
INK, SILVER, LIGHT = "#0A1230", "#8FA6CC", "#DCE8FF"

icon = Image.open(os.path.join(ROOT, "Media", "Icon.png")).convert("RGBA")
art = Image.new("RGBA", icon.size, INK)
art.alpha_composite(icon)
side = SIZE - 2 * BORDER
out = Image.new("RGB", (SIZE, SIZE), INK)
draw = ImageDraw.Draw(out)
draw.rectangle((2, 2, SIZE - 3, SIZE - 3), fill=SILVER)
draw.rectangle((2, 2, SIZE - 3, 3), fill=LIGHT)
draw.rectangle((2, 2, 3, SIZE - 3), fill=LIGHT)
draw.rectangle((6, 6, SIZE - 7, SIZE - 7), fill=INK)
out.paste(art.convert("RGB").resize((side, side), Image.NEAREST), (BORDER, BORDER))
out.save(os.path.join(ROOT, "curseforge", "avatar.png"))
