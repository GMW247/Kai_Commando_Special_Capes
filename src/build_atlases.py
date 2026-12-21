"""Build a patch that puts the icon into every emblem cell of all four cape decal atlases.

- Emblem cells come from data/atlas_cells.json (src/find_cells.py).
- Cells with aspect ratio between MIN_ASPECT and 1/MIN_ASPECT get the icon, fitted and centered,
  replacing the original emblem in that cell. Thin cells (stripes) keep the original art.
- Output keeps each atlas's original size, format (BC3_UNORM) and mip count.

Run: python src/build_atlases.py   -> build/atlases/9ba626afa44a3aa3.patch_0 (+ sidecars)
"""
import json, os, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
from stingray_patch import Patch, texture_entry_from_dds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXCONV = os.path.join(ROOT, "tools", "HD2SDK-CommunityEdition", "deps", "texconv.exe")
ICON = os.path.join(ROOT, "Kais_COmmandos_Patch-1.png")
DECALS = os.path.join("content", "fac_helldivers", "capes", "decals")
PNG_DIR = os.path.join(ROOT, "data", "extracted_cape_other", DECALS)
RAW_DIR = os.path.join(ROOT, "data", "atlas_raw", DECALS)
CELLS = os.path.join(ROOT, "data", "atlas_cells.json")
OUT = os.path.join(ROOT, "build", "atlases")
ARCHIVE = "9ba626afa44a3aa3"
MIN_ASPECT = 0.5
PADDING = 0.04   # fraction of the cell left empty around the icon

ATLAS_IDS = {
    "decal_atlas_01": 0xE31836670DB264A4,
    "decal_atlas_02": 0x0665210854AA1969,
    "decal_atlas_03": 0xDEF05DEBF678E33E,
    "decal_atlas_04": 0x8D08EB0717651E49,
}


def round_icon():
    """Icon with everything outside its circle made fully transparent (corners were alpha 38)."""
    im = Image.open(ICON).convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(mask).ellipse((8, 8, w * 4 - 8, h * 4 - 8), fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    a = np.minimum(np.asarray(im.getchannel("A")), np.asarray(mask))
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def build_atlas(name, cells, icon):
    atlas = Image.open(os.path.join(PNG_DIR, name + ".png")).convert("RGBA")
    used = 0
    for x0, y0, x1, y1 in cells:
        w, h = x1 - x0, y1 - y0
        if not (MIN_ASPECT <= w / h <= 1 / MIN_ASPECT):
            continue
        # clear the original emblem in this cell
        atlas.paste((0, 0, 0, 0), (x0, y0, x1, y1))
        side = int(min(w, h) * (1 - 2 * PADDING))
        ic = icon.resize((side, side), Image.LANCZOS)
        atlas.alpha_composite(ic, (x0 + (w - side) // 2, y0 + (h - side) // 2))
        used += 1
    return atlas, used


def to_dds(png_path, mips):
    subprocess.run([TEXCONV, "-y", "-nologo", "-f", "BC3_UNORM", "-m", str(mips), "-dx10",
                    "-o", OUT, png_path], check=True, stdout=subprocess.DEVNULL)
    return open(os.path.splitext(png_path)[0] + ".dds", "rb").read()


def main():
    os.makedirs(OUT, exist_ok=True)
    cells = json.load(open(CELLS))
    icon = round_icon()
    patch = Patch()
    for name, fid in ATLAS_IDS.items():
        orig = open(os.path.join(RAW_DIR, name + ".texture.main"), "rb").read()
        unk_id = struct.unpack_from("<I", orig, 0)[0]
        hdr = orig[192:340]
        mips = struct.unpack_from("<I", hdr, 28)[0]
        atlas, used = build_atlas(name, cells[name], icon)
        png = os.path.join(OUT, name + ".png")
        atlas.save(png)
        dds = to_dds(png, mips)
        for off, fmt in ((12, "<2I"), (28, "<I"), (128, "<I"), (140, "<I")):
            n = struct.calcsize(fmt)
            assert dds[off:off + n] == hdr[off:off + n], f"{name}: header field at {off} differs"
        patch.entries.append(texture_entry_from_dds(fid, dds, unk_id))
        print(f"{name}: icon placed in {used} of {len(cells[name])} cells")
    target = os.path.join(OUT, f"{ARCHIVE}.patch_0")
    patch.write(target)
    # self-check: read back and compare pixel data
    back = Patch.read(target)
    assert len(back.entries) == 4 and all(a.gpu == b.gpu for a, b in zip(patch.entries, back.entries))
    for s in ("", ".gpu_resources", ".stream"):
        print(os.path.basename(target) + s, os.path.getsize(target + s))


if __name__ == "__main__":
    main()
