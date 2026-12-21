"""Seal of General Consensus (cape_super_warbond_13_1): replace the gold seal with the icon,
drawn in the cape's own colors through its id map.

The Seal has no decal atlas. Its emblem is drawn in the id map
(content/fac_helldivers/capes/id_alpha_maps/cape_super_warbond_13_1_idxa, originally 512x512 R8G8B8A8):
  G channel = gold zone (the seal), B channel = grey zone (ring lines), A = cape mask.
The id map can only pick palette colors, so the icon becomes a two-tone gold/grey version:
light parts of the icon -> gold, mid tones -> grey, dark parts -> cape black.

Test 5 changes (worklog entry 17):
  - the id map is rebuilt at 2048x2048 (SCALE 4) so the emblem has 16x the pixels. The map is
    sampled by UV, so the size does not change where things land.
  - the emblem is EMBLEM_SCALE (0.9) of the size used in test 4, same center.

Run directly for a preview: python src/build_seal.py  -> build/seal/
"""
import glob, os, struct, subprocess
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXCONV = os.path.join(ROOT, "tools", "HD2SDK-CommunityEdition", "deps", "texconv.exe")
FILE_ID = 0x61340BFCF21C691F
ARCHIVE = "141c4246482cd9de"          # the Seal cape's own archive
OUT = os.path.join(ROOT, "build", "seal")
GOLD_MIN = 0.55                        # icon luminance above this -> gold
GREY_MIN = 0.22                        # between GREY_MIN and GOLD_MIN -> grey
EDGE = 0.06                            # luminance width of the soft edge between classes
SCALE = 4                              # 512 -> 2048
EMBLEM_SCALE = 0.9                     # 10% smaller than test 4


def _paths():
    png = glob.glob(os.path.join(ROOT, "data", "idmaps", "**", "cape_super_warbond_13_1_idxa.png"), recursive=True)[0]
    main = glob.glob(os.path.join(ROOT, "data", "seal_raw", "**", "cape_super_warbond_13_1_idxa.texture.main"),
                     recursive=True)[0]
    return png, main


def seal_box(g):
    """Bounding box of the central part of the seal (laurel ring + globe + skull), not the side wings."""
    lab, n = ndimage.label(ndimage.binary_dilation(g > 0.3, iterations=3))
    h, w = g.shape
    boxes = [sl for sl in ndimage.find_objects(lab)
             if abs((sl[1].start + sl[1].stop) / 2 - w / 2) < w * 0.08]
    y0 = min(b[0].start for b in boxes); y1 = max(b[0].stop for b in boxes)
    x0 = min(b[1].start for b in boxes); x1 = max(b[1].stop for b in boxes)
    return x0, y0, x1, y1


def _upscale(ch, n):
    """Smooth upscale of one float channel (the original maps are soft ramps)."""
    im = Image.fromarray(ch.astype(np.float32), "F").resize((n, n), Image.BICUBIC)
    return np.clip(np.asarray(im), 0.0, 1.0)


def _step(lum, edge0):
    return np.clip((lum - edge0) / EDGE + 0.5, 0.0, 1.0)


def build_idmap(icon):
    png, main = _paths()
    a = np.asarray(Image.open(png).convert("RGBA")).astype(np.float32) / 255
    x0, y0, x1, y1 = seal_box(a[:, :, 1])
    side0 = max(x1 - x0, y1 - y0)                      # old (test 4) emblem size, 512 units
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    n = a.shape[0] * SCALE
    r, g, b, al = (_upscale(a[:, :, i], n) for i in range(4))
    g[:] = 0                                           # remove the whole gold seal (incl. side wings)

    # clear the original grey ring where the old emblem sat
    yy, xx = np.mgrid[0:n, 0:n]
    ring_r = side0 * SCALE / 2
    b[(xx - cx * SCALE) ** 2 + (yy - cy * SCALE) ** 2 <= ring_r ** 2] = 0

    es = int(round(side0 * SCALE * EMBLEM_SCALE / 2)) * 2      # emblem size in pixels, even
    left, top = int(round(cx * SCALE)) - es // 2, int(round(cy * SCALE)) - es // 2
    ic = np.asarray(icon.resize((es, es), Image.LANCZOS)).astype(np.float32) / 255
    lum = ic[:, :, :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    cover = ic[:, :, 3]
    gold = _step(lum, GOLD_MIN) * cover
    grey = np.clip(_step(lum, GREY_MIN) - _step(lum, GOLD_MIN), 0, 1) * cover

    region = (slice(top, top + es), slice(left, left + es))
    g[region] = gold
    b[region] = np.maximum(b[region], grey)

    out = np.stack([r, g, b, al], axis=2)
    img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")
    return img, dict(left=left, top=top, size=es, map=n)


def entry(icon):
    """Return (texture entry, preview image) for the patch."""
    from stingray_patch import texture_entry_from_dds
    os.makedirs(OUT, exist_ok=True)
    img, info = build_idmap(icon)
    png = os.path.join(OUT, "cape_super_warbond_13_1_idxa.png")
    img.save(png)
    _, main = _paths()
    orig = open(main, "rb").read()
    unk_id = struct.unpack_from("<I", orig, 0)[0]
    hdr = orig[192:340]
    subprocess.run([TEXCONV, "-y", "-nologo", "-f", "R8G8B8A8_UNORM", "-m", "0", "-dx10",
                    "-o", OUT, png], check=True, stdout=subprocess.DEVNULL)
    dds = open(os.path.splitext(png)[0] + ".dds", "rb").read()
    # format and array size must match the original; size and mip count are ours
    assert dds[128:132] == hdr[128:132], "seal id map pixel format differs"
    assert dds[140:144] == hdr[140:144], "seal id map array size differs"
    h, w, mips = struct.unpack_from("<II", dds, 12) + struct.unpack_from("<I", dds, 28)
    print(f"seal id map {w}x{h}, {mips} mips, emblem {info['size']} px at ({info['left']},{info['top']})")
    return texture_entry_from_dds(FILE_ID, dds, unk_id), preview(img)


def preview(img):
    """Rough look of the cape: black cloth, gold for G, grey for B, outside mask dark grey."""
    a = np.asarray(img.resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255
    col = np.zeros(a.shape[:2] + (3,), np.float32) + 0.06
    gw = np.clip((a[:, :, 2] - 0.3) / 0.4, 0, 1)[..., None]
    col = col * (1 - gw) + np.array((0.45, 0.45, 0.47), np.float32) * gw
    gw = np.clip((a[:, :, 1] - 0.3) / 0.4, 0, 1)[..., None]
    col = col * (1 - gw) + np.array((0.78, 0.62, 0.25), np.float32) * gw
    col[a[:, :, 3] < 0.5] = (0.2, 0.2, 0.2)
    return Image.fromarray((col * 255).astype(np.uint8))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_atlases as ba
    e, pv = entry(ba.round_icon())
    pv.save(os.path.join(OUT, "preview.png"))
    print("id map entry", hex(e.file_id), "gpu bytes", len(e.gpu))
