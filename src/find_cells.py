"""Find the emblem areas (cells) in each decal atlas from the original alpha channel.

Each emblem is a group of opaque pixels. Nearby pieces (e.g. a skull's separate stripes) are
merged by dilating the mask first. Writes data/atlas_cells.json and a preview PNG per atlas.
Run: python src/find_cells.py
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "extracted_cape_other", "content", "fac_helldivers", "capes", "decals")
OUT = os.path.join(ROOT, "data", "atlas_cells")
MERGE_PX = 12        # pieces closer than this are one emblem
MIN_AREA = 32 * 32   # ignore specks


def cells_for(path):
    a = np.asarray(Image.open(path).convert("RGBA"))[:, :, 3] > 16
    grown = ndimage.binary_dilation(a, iterations=MERGE_PX)
    labels, _ = ndimage.label(grown)
    boxes = []
    for sl in ndimage.find_objects(labels):
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        # shrink back by the dilation amount, clamp to image
        x0, y0 = max(0, x0 + MERGE_PX), max(0, y0 + MERGE_PX)
        x1, y1 = min(a.shape[1], x1 - MERGE_PX), min(a.shape[0], y1 - MERGE_PX)
        if (x1 - x0) * (y1 - y0) >= MIN_AREA:
            boxes.append([int(x0), int(y0), int(x1), int(y1)])
    boxes.sort(key=lambda b: (b[1] // 256, b[0]))
    return boxes


def main():
    os.makedirs(OUT, exist_ok=True)
    result = {}
    for i in range(1, 5):
        name = f"decal_atlas_0{i}"
        path = os.path.join(SRC, name + ".png")
        boxes = cells_for(path)
        result[name] = boxes
        im = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", im.size, (40, 40, 40, 255))
        bg.alpha_composite(im)
        d = ImageDraw.Draw(bg)
        for n, b in enumerate(boxes):
            d.rectangle(b, outline=(255, 0, 255, 255), width=6)
            d.text((b[0] + 10, b[1] + 10), str(n), fill=(255, 0, 255, 255))
        bg.convert("RGB").resize((1024, 1024)).save(os.path.join(OUT, name + "_cells.png"))
        print(name, len(boxes), "cells")
    json.dump(result, open(os.path.join(ROOT, "data", "atlas_cells.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
