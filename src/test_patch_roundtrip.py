"""Read the game's own patch files, rewrite them, and check the data survives.

Run: python src/test_patch_roundtrip.py
"""
import glob, os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from stingray_patch import Patch, TEXTURE_TYPE, parse_texture

DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Helldivers 2\data"


def main():
    files = [f for f in glob.glob(os.path.join(DATA, "9ba626afa44a3aa3.patch_*"))
             if not f.endswith((".stream", ".gpu_resources"))]
    ok = bad = tex = 0
    tmp = tempfile.mkdtemp()
    for f in sorted(files):
        p = Patch.read(f)
        out = os.path.join(tmp, "x.patch_0")
        p.write(out)
        q = Patch.read(out)
        same = len(p.entries) == len(q.entries) and all(
            (a.file_id, a.type_id, a.toc, a.gpu, a.stream) == (b.file_id, b.type_id, b.toc, b.gpu, b.stream)
            for a, b in zip(sorted(p.entries, key=lambda e: (e.type_id, e.file_id)),
                            sorted(q.entries, key=lambda e: (e.type_id, e.file_id))))
        ok += same
        bad += not same
        for e in p.entries:
            if e.type_id == TEXTURE_TYPE:
                tex += 1
                if tex <= 5:
                    t = parse_texture(e)
                    print(os.path.basename(f), hex(e.file_id), {k: v for k, v in t.items() if k != "header"},
                          "gpu", len(e.gpu), "stream", len(e.stream))
    print(f"patches round-tripped ok={ok} bad={bad}; texture entries seen={tex}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
