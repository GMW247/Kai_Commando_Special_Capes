"""List which cape armor kit packages reference decal atlases (data/pkg from filediver).
Run: python src/list_cape_decals.py
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fs = sorted(glob.glob(os.path.join(ROOT, "data", "pkg", "packages", "generated", "armor_kits", "*.package.json")))
use, none = {}, []
for f in fs:
    name = os.path.basename(f).replace(".package.json", "")
    items = json.load(open(f))
    decals = [it["KnownFileName"].split("_")[-1] for it in items if "/decals/" in it["KnownFileName"]]
    unnamed = [it["File"] for it in items if not it["KnownFileName"]]
    if decals:
        use[name] = decals
    else:
        none.append(name + (f" (unnamed tex: {len(unnamed)})" if unnamed else ""))
print(len(use), "packages use decal atlases:")
for k, v in use.items():
    print(f"  {k}: atlas {','.join(v)}")
print(len(none), "packages without decals:")
print("  " + ", ".join(none))
