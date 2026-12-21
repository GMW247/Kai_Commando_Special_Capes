"""Diagnostic build: fill every emblem cell with a solid color and a label like "2-14".

Color shows the atlas (1 red, 2 green, 3 blue, 4 yellow), the label shows atlas-cell index from
data/atlas_cells.json. Looking at a cape in game then tells exactly which cell it uses.

Run: python src/build_cell_ids.py   -> build/cell_ids/9ba626afa44a3aa3.patch_0 (+ sidecars)
"""
import json, os, struct, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from stingray_patch import Patch, texture_entry_from_dds
import build_atlases as ba

OUT = os.path.join(ba.ROOT, "build", "cell_ids")
COLORS = {1: (220, 40, 40, 255), 2: (40, 200, 60, 255), 3: (50, 90, 230, 255), 4: (240, 210, 30, 255)}
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def label_atlas(n, cells):
    im = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, (x0, y0, x1, y1) in enumerate(cells):
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=COLORS[n])
        text = f"{n}-{i}"
        w, h = x1 - x0, y1 - y0
        size = 200
        while size > 8:
            f = ImageFont.truetype(FONT, size)
            l, t, r, b = d.textbbox((0, 0), text, font=f)
            if r - l <= w * 0.9 and b - t <= h * 0.9:
                break
            size -= 4
        d.text((x0 + (w - (r - l)) // 2 - l, y0 + (h - (b - t)) // 2 - t), text, font=f, fill=(0, 0, 0, 255))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    ba.OUT = OUT
    cells = json.load(open(ba.CELLS))
    patch = Patch()
    for n, (name, fid) in enumerate(ba.ATLAS_IDS.items(), start=1):
        orig = open(os.path.join(ba.RAW_DIR, name + ".texture.main"), "rb").read()
        unk_id = struct.unpack_from("<I", orig, 0)[0]
        mips = struct.unpack_from("<I", orig[192:340], 28)[0]
        png = os.path.join(OUT, name + ".png")
        label_atlas(n, cells[name]).save(png)
        patch.entries.append(texture_entry_from_dds(fid, ba.to_dds(png, mips), unk_id))
    target = os.path.join(OUT, f"{ba.ARCHIVE}.patch_0")
    patch.write(target)
    print("built", target)


if __name__ == "__main__":
    main()
