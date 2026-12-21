"""Package a build folder as a mod zip for HD2Arsenal / HD2ModManager.

Layout matches mods already installed in HD2Arsenal (e.g. Leveller 3D Reticle):
  manifest.json, icon.png, 9ba626afa44a3aa3.patch_0 (+ .gpu_resources, .stream)
The manager renumbers patch_N on deploy, so the zip always uses patch_0.

Run: python src/package_mod.py build/poc1 "Kai's Commandos Cape (test 1)" 0.1.0
"""
import json, os, re, sys, uuid, zipfile
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON = os.path.join(ROOT, "Kais_COmmandos_Patch-1.png")
# Fixed GUID so a rebuilt zip updates the same mod in the manager instead of adding a copy.
GUID = str(uuid.uuid5(uuid.NAMESPACE_URL, "hd2-cape-mod/kais-commandos"))


def main(build_dir, name, version, desc="Adds the Kai's Commandos patch to capes."):
    patches = sorted(f for f in os.listdir(build_dir) if re.match(r"^[0-9a-f]{16}\.patch_\d+", f))
    if not patches:
        sys.exit(f"no patch files in {build_dir}")
    out_dir = os.path.join(ROOT, "dist")
    os.makedirs(out_dir, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    zip_path = os.path.join(out_dir, f"{safe}_{version}.zip")

    manifest = {
        "Version": 1,
        "Guid": GUID,
        "Name": name,
        "Description": f"{desc} Texture only. v{version}",
        "IconPath": "icon.png",
    }
    thumb = Image.open(ICON).convert("RGBA")
    thumb.thumbnail((512, 512))
    thumb_path = os.path.join(out_dir, "icon.png")
    thumb.save(thumb_path)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=2))
        z.write(thumb_path, "icon.png")
        for f in patches:
            arc = re.sub(r"\.patch_\d+", ".patch_0", f)
            z.write(os.path.join(build_dir, f), arc)
    os.remove(thumb_path)
    print(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        for i in z.infolist():
            print(f"  {i.filename} {i.file_size}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "Kai's Commandos Cape (test 1)",
         sys.argv[3] if len(sys.argv) > 3 else "0.1.0",
         sys.argv[4] if len(sys.argv) > 4 else "Adds the Kai's Commandos patch to capes.")
