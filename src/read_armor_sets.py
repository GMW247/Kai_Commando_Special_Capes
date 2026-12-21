"""Read generated_customization_armor_sets.dl_bin and list every cape kit's textures.

Layout follows filediver datalibrary/armor_sets.go. Read-only; used to find which cape kits
have a decal sheet (DecalSheet) and which do not.

Run: python src/read_armor_sets.py [path_to_dl_bin]
Writes data/cape_kits.json
"""
import json, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "tools", "filediver-src", "datalibrary", "generated_customization_armor_sets.dl_bin")

HDR = struct.Struct("<4sIIIB7x")                 # magic, version, type, size, is64
KIT = struct.Struct("<IIIIIIIIQII qQ")           # ... Archive u64, Type, Unk00, BodyArray(off,count)
BODY = struct.Struct("<I4x qQ")
PIECE = struct.Struct("<QIII4x QQQQQQQQ B7x qQ")  # Path, Slot, Type, Weight, 8 hashes, tones, camo array
PIECE_FIELDS = ["MaterialLut", "PatternLut", "CapeLut", "CapeGradient", "CapeNac",
                "DecalScalarFields", "BaseData", "DecalSheet"]


def names():
    """hash -> resource name from the filediver listing."""
    out = {}
    for line in open(os.path.join(ROOT, "data_list_all.txt"), encoding="utf-8-sig"):
        m = re.match(r"^(\S+?)\.\w+, 0x([0-9a-f]{16})\.", line)
        if m:
            out[int(m.group(2), 16)] = m.group(1)
    return out


def strings_gb():
    p = os.path.join(ROOT, "data", "strings", "localization", "strings_equipment_gb.strings.json")
    return {it["Key"]: it["Value"] for it in json.load(open(p, encoding="utf-8"))["Items"]}


def read(path):
    data = open(path, "rb").read()
    (count,) = struct.unpack_from("<I", data, 0)
    off = 4
    kits = []
    for _ in range(count):
        magic, ver, typ, size, is64 = HDR.unpack_from(data, off)
        base = off + HDR.size
        k = KIT.unpack_from(data, base)
        kit = dict(Id=k[0], DlcId=k[1], SetId=k[2], NameUpper=k[3], NameCased=k[4], Description=k[5],
                   Rarity=k[6], Passive=k[7], Archive=k[8], Type=k[9], pieces=[], _base=base)
        boff, bcount = k[11], k[12]
        for b in range(bcount if boff >= 0 else 0):
            btype, poff, pcount = BODY.unpack_from(data, base + boff + b * BODY.size)
            for p in range(pcount if poff >= 0 else 0):
                at = base + poff + p * PIECE.size
                v = PIECE.unpack_from(data, at)
                piece = dict(Path=v[0], Slot=v[1], Type=v[2], Weight=v[3], BodyType=btype, _file_offset=at)
                piece.update(zip(PIECE_FIELDS, v[4:12]))
                kit["pieces"].append(piece)
        kits.append(kit)
        off = base + size
    return kits


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    kits = read(path)
    nm, st = names(), strings_gb()
    capes = []
    for k in kits:
        if k["Type"] != 2:
            continue
        pc = k["pieces"][0] if k["pieces"] else {}
        row = dict(name=st.get(k["NameCased"], hex(k["NameCased"])), archive=f"{k['Archive']:016x}",
                   path=nm.get(pc.get("Path"), hex(pc.get("Path", 0))),
                   pieces=len(k["pieces"]))
        for f in PIECE_FIELDS:
            v = pc.get(f, 0)
            row[f] = nm.get(v, f"{v:016x}") if v else None
        row["decal_sheet_offsets"] = [p["_file_offset"] + PIECE.size - 8 - 8 - 8 - 8 for p in k["pieces"]]
        capes.append(row)
    json.dump(capes, open(os.path.join(ROOT, "data", "cape_kits.json"), "w"), indent=1)
    print(len(kits), "kits,", len(capes), "capes")
    with_decal = [c for c in capes if c["DecalSheet"]]
    print(len(with_decal), "capes with DecalSheet")
    for c in capes:
        if any(s in c["name"] for s in ("Consensus", "Independence")):
            print(json.dumps(c, indent=1))


if __name__ == "__main__":
    main()
