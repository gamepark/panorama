"""Illustrate the choices of the "objectives" game option for the platform pages.

Usage: py -3.13 tools/images/options.py <publisher-dir>

Each choice shows its 3 Objective tokens on a strip of the game background, 800 x 296 like the option images of
It's a Wonderful World. The random choice shows the backs of the 3 tokens, one of each colour: they are not in
app/src/images (never shown in the game), so they are cut here from the back of the punchboard, along the Diecut
layer of the front IDML mirrored, then given the cardboard shadow of the other pieces.

Writes app/public/options/objectives-*.webp. The sets mirror rules/src/material/ObjectiveSet.ts.
"""
import os
import subprocess
import sys
import tempfile

import pymupdf
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import cut  # noqa: E402
import diecut  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OBJECTIVES = os.path.join(ROOT, "app", "src", "images", "objectives")
OUT = os.path.join(ROOT, "app", "public", "options")
SHADOW = os.path.join(ROOT, ".claude", "skills", "game-park", "scripts", "shadow.py")

W, H = 800, 296
TOKEN_HEIGHT = 236
GAP = 18
TILTS = (-6, 2, 7)
BACKGROUND_TOP = 330  # the strip of background.webp: sky, mountains and valley

# One token of each colour, to cut its back: the backs of a colour are all alike
BACKS = ["LargestSky", "LongestRiver", "MostCrows"]

# Value of ObjectiveSet -> file name, tokens (in the order of the Objective enum: sky, river, terrain)
SETS = {
    1: ("random", None),
    2: ("first-game", ["FewestClouds", "LongestRiver", "MostCrows"]),
    3: ("animal-festival", ["MostAnimalsSameRiver", "MostCrows", "MostZonesWithAnimal"]),
    4: ("river-lover", ["LongestRiver", "MostAnimalsSameRiver", "MostWaterfallsSameRiver"]),
    5: ("long-way-home", ["FewestClouds", "MostTilesOneSide", "MostSeparateRivers"]),
    6: ("great-view", ["MostTilesOneSide", "LongestRiver", "FewestZones"]),
    7: ("riverside-roam", ["LargestSky", "MostWaterfallsSameRiver", "FewestTiles"]),
    8: ("less-is-more", ["FewestClouds", "FewestTiles", "FewestZones"]),
}


def cut_backs(src, tmp):
    """The backs of the 3 colours, upright with their shadow, as WebP files in tmp."""
    board = cut.find(src, "PAN_Punchboard+Tiles_")
    front = cut.find(board, "PAN_Punchboard_Front_")
    spreads = diecut.load(os.path.join(front, os.path.basename(front).replace(" Folder", "")) + ".idml", master=False)
    back = cut.find(board, "PAN_Punchboard_Back_")
    pdf = pymupdf.open(os.path.join(back, os.path.basename(back).replace(" Folder", "")) + ".pdf")
    files = {}
    for index, names in cut.PUNCHBOARD.items():
        width = pdf[index].rect.width
        found = sorted(cut.pieces(spreads[index]), key=lambda p: (round(cut.bbox(p).y0), cut.bbox(p).x0))
        for name, pts in zip(names, found):
            name = name.split("/")[1]
            if name not in BACKS:
                continue
            # The back is the mirror of the front, so its pieces are printed a quarter turn counterclockwise
            mirrored = [[(width - x, y) for (x, y) in segment] for segment in pts]
            cut.cut(pdf[index], mirrored, tmp, name, erode=2)
            png = os.path.join(tmp, name + ".png")
            Image.open(png).rotate(-90, expand=True).save(png)
            files[name] = os.path.join(tmp, name + ".webp")
            subprocess.run([sys.executable, SHADOW, png, files[name], "--kind", "cardboard", "--defringe"], check=True)
    return [files[name] for name in BACKS]


def compose(strip, tokens, out):
    image = strip.copy()
    placed = []
    for path, tilt in zip(tokens, TILTS):
        token = Image.open(path).convert("RGBA")
        token = token.resize((round(token.width * TOKEN_HEIGHT / token.height), TOKEN_HEIGHT), Image.LANCZOS)
        placed.append(token.rotate(tilt, expand=True, resample=Image.BICUBIC))
    x = (W - sum(t.width for t in placed) - GAP * (len(placed) - 1)) // 2
    for token in placed:
        image.alpha_composite(token, (x, (H - token.height) // 2))
        x += token.width + GAP
    image.convert("RGB").save(out, quality=85, method=6)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    background = Image.open(os.path.join(ROOT, "app", "src", "images", "background.webp")).convert("RGBA")
    strip = background.crop((0, BACKGROUND_TOP, background.width, BACKGROUND_TOP + round(background.width * H / W)))
    strip = strip.resize((W, H), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        backs = cut_backs(sys.argv[1], tmp)
        for name, objectives in SETS.values():
            tokens = backs if objectives is None else [os.path.join(OBJECTIVES, o + ".webp") for o in objectives]
            compose(strip, tokens, os.path.join(OUT, "objectives-%s.webp" % name))
            print("objectives-%s.webp" % name)


if __name__ == "__main__":
    main()
