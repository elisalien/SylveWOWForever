"""Sylve: builds the zip to upload by hand, dist/Sylve-<version>.zip, with one folder "Sylve" inside.

    python tools/build_zip.py

Leaves out what the "ignore" list of .pkgmeta names, like the BigWigs packager. Stops if a file of the TOC or
a picture or font named in the Lua is missing from the zip, and names the pictures that nothing uses.
"""
import fnmatch
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def ignored():
    patterns, inside = [], False
    for line in read(".pkgmeta").splitlines():
        if re.match(r"\s*(#|$)", line):
            continue
        if not line.startswith(" "):
            inside = line.startswith("ignore:")
        elif inside:
            item = line.strip()[2:].strip().strip('"')
            patterns += [item, item + "/*"]
    return patterns


def packed():
    patterns, files = ignored(), []
    for folder, folders, names in os.walk(ROOT):
        folders[:] = sorted(d for d in folders if not d.startswith("."))
        for name in sorted(names):
            path = os.path.relpath(os.path.join(folder, name), ROOT).replace(os.sep, "/")
            if not name.startswith(".") and not any(fnmatch.fnmatchcase(path, p) for p in patterns):
                files.append(path)
    return files


def wanted(toc):
    lua = [l.strip().replace("\\", "/") for l in toc.splitlines() if l.strip() and not l.startswith("#")]
    code = "\n".join([toc] + [read(f) for f in lua])
    need = set(lua)
    need |= {"Media/" + n for n in re.findall(r"[\w-]+\.(?:png|tga)", code)}
    need |= {"Fonts/" + n for n in re.findall(r"[\w-]+\.ttf", code) if n.startswith("Sylve")}
    # Arabesque.lua and Addons.lua add ".png" and "Fx.png" to these names
    for n in re.findall(r'"(Decor\w+)"', code):
        need |= {"Media/%s.png" % n, "Media/%sFx.png" % n}
    need.discard("Media/Fx.png")
    return need


def main():
    toc = read("Sylve.toc")
    version = re.search(r"^## Version: (\S+)", toc, re.M).group(1)
    files, need = packed(), wanted(toc)
    missing = sorted(need - set(files))
    if missing:
        sys.exit("missing from the zip: " + ", ".join(missing))
    unused = [f for f in files if f.startswith("Media/") and f not in need]
    if unused:
        print("not used by the addon:", ", ".join(unused))
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "Sylve-%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(ROOT, f), "Sylve/" + f)
    print("%s: %d files, %d KB" % (out, len(files), os.path.getsize(out) // 1024))


main()
