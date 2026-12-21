"""Build the cape mod: icon in every emblem cell of the four decal atlases, patched in every
archive that holds a copy of an atlas.

Why per archive: each cape's own archive (e.g. c1214d1c6238c29a for Seal of General Consensus)
carries its own copy of the atlas it uses. A patch only replaces the copy in the archive it is
named after, so one 9ba626afa44a3aa3 patch is not enough (worklog entry 13).

Archives per atlas come from data_list_all.txt (filediver --list). 9ba626afa44a3aa3 also gets
all four atlases, as in test 2.

Run: python src/build_mod.py [cells|icon|seal]   (default icon)
  icon  -> build/mod/      the real mod
  cells -> build/mod_cells/ labeled cell finder`n  seal  -> build/mod_seal/  Seal of General Consensus only, no other cape changes
"""
import os, re, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
from stingray_patch import Patch, texture_entry_from_dds
import build_atlases as ba
import json

LIST = os.path.join(ba.ROOT, "data_list_all.txt")


def atlas_archives():
    found = {}
    for line in open(LIST, encoding="utf-8-sig"):
        m = re.match(r"^content/fac_helldivers/capes/decals/(decal_atlas_0\d)\.texture, \S+ <- (.+)$", line.strip())
        if m:
            found[m.group(1)] = [a.strip() for a in m.group(2).split(",")]
    return found


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "icon"
    out = os.path.join(ba.ROOT, "build", {"icon": "mod", "cells": "mod_cells", "seal": "mod_seal"}[mode])
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if ".patch_" in f:
            os.remove(os.path.join(out, f))
    ba.OUT = out
    icon = ba.round_icon()

    if mode == "seal":
        # Seal of General Consensus only: just its id map, nothing on any other cape
        import build_seal
        entry, pv = build_seal.entry(icon)
        pv.save(os.path.join(out, "seal_preview.png"))
        total = 0
        for archive in (build_seal.ARCHIVE, ba.ARCHIVE):
            target = os.path.join(out, f"{archive}.patch_0")
            Patch(entries=[entry]).write(target)
            assert Patch.read(target).entries[0].gpu == entry.gpu
            total += sum(os.path.getsize(target + s) for s in ("", ".gpu_resources", ".stream"))
        print(f"2 archive patches (Seal only), {total / 1e6:.0f} MB, in {out}")
        return

    cells = json.load(open(ba.CELLS))       # only the emblem-sheet modes need this
    entries = {}
    for n, (name, fid) in enumerate(ba.ATLAS_IDS.items(), start=1):
        orig = open(os.path.join(ba.RAW_DIR, name + ".texture.main"), "rb").read()
        unk_id = struct.unpack_from("<I", orig, 0)[0]
        mips = struct.unpack_from("<I", orig[192:340], 28)[0]
        png = os.path.join(out, name + ".png")
        if mode == "icon":
            atlas, used = ba.build_atlas(name, cells[name], icon)
        else:
            import build_cell_ids
            atlas = build_cell_ids.label_atlas(n, cells[name])
        atlas.save(png)
        entries[name] = texture_entry_from_dds(fid, ba.to_dds(png, mips), unk_id)

    by_archive = {ba.ARCHIVE: list(entries)}
    for name, archives in atlas_archives().items():
        for a in archives:
            by_archive.setdefault(a, [])
            if name not in by_archive[a]:
                by_archive[a].append(name)

    if mode == "icon":
        # Seal of General Consensus: emblem lives in its id map, not in an atlas (build_seal.py)
        import build_seal
        entries["seal_idmap"], pv = build_seal.entry(icon)
        pv.save(os.path.join(out, "seal_preview.png"))
        for a in (build_seal.ARCHIVE, ba.ARCHIVE):
            by_archive.setdefault(a, []).append("seal_idmap")

    total = 0
    for archive, names in sorted(by_archive.items()):
        p = Patch(entries=[entries[n] for n in names])
        target = os.path.join(out, f"{archive}.patch_0")
        p.write(target)
        back = Patch.read(target)
        assert [e.gpu for e in back.entries] == [e.gpu for e in p.entries]
        total += sum(os.path.getsize(target + s) for s in ("", ".gpu_resources", ".stream"))
    print(f"{len(by_archive)} archive patches, {total / 1e6:.0f} MB, in {out}")
    print("Seal of General Consensus archive 141c4246482cd9de:", by_archive.get("141c4246482cd9de"))


if __name__ == "__main__":
    main()
