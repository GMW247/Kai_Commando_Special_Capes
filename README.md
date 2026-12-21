# Kai's Commandos patch on the Seal of General Consensus cape (Helldivers 2)

A cosmetic, texture-only mod. It puts the 326th Division / Kai's Commandos patch on the back of the
**Seal of General Consensus** cape, in the cape's own gold and grey. No other cape is changed.
No game code, memory or original game files are touched. The mod only adds patch files.

Not affiliated with Arrowhead Game Studios. Use at your own risk.

## Install (easy way)

1. Get a mod manager that reads `manifest.json` zips. This was tested with **HD2Arsenal**.
   HD2ModManager uses the same format.
2. Close Helldivers 2.
3. Drag `dist/Kai_s_Commandos_Seal_of_General_Consensus_1.0.0.zip` into the manager's mod list.
   Do not unzip it first.
4. Tick the mod and click **Deploy**.
5. Start the game, open the armory, and equip the Seal of General Consensus cape
   (you need to own it).

## Remove

Untick the mod in the manager and deploy again, or delete the mod from the manager.
The manager removes only the files it added.

## Check the download

`dist/*.sha256` holds the SHA-256 of the zip. In PowerShell:

    Get-FileHash dist\Kai_s_Commandos_Seal_of_General_Consensus_1.0.0.zip -Algorithm SHA256

## What is in the zip

- `manifest.json` and `icon.png` for the mod manager.
- `141c4246482cd9de.patch_0` (+ `.gpu_resources`, `.stream`): replaces one texture, the Seal cape's
  2048x2048 colour map `cape_super_warbond_13_1_idxa`, in the cape's own archive.
- `9ba626afa44a3aa3.patch_0` (+ sidecars): the same texture under the shared patch name that
  mod managers expect.

The patch is drawn in two tones because that cape can only use its palette colours (gold, grey, black).
A full-colour version is not possible with texture files alone. The details are in `docs/WORKLOG.md`
(entries 14 and 15).

## Limits

- Built and tested against the game as it was on 2026-12-08. A game update can change the
  files and break the mod. Untick it if the cape looks wrong after an update.
- Only the Seal cape changes.

## Rebuilding (advanced, optional)

The scripts in `src/` build the patch. They need game files that are not included, because those belong
to Arrowhead. Nothing here contains extracted game assets.

1. Python 3.10+ and `pip install -r requirements.txt`.
2. [filediver](https://github.com/xypwn/filediver) (BSD-3) to extract the Seal's colour map from your own
   install, as PNG into `data/idmaps` and as raw into `data/seal_raw`.
3. `texconv.exe` (Microsoft DirectXTex) at `tools/HD2SDK-CommunityEdition/deps/texconv.exe`.
4. `python src/build_mod.py seal`, then
   `python src/package_mod.py build/mod_seal "Kai's Commandos - Seal of General Consensus" 1.0.0 "Puts the Kai's Commandos patch on the Seal of General Consensus cape only."`

`docs/DESIGN.md` and `docs/WORKLOG.md` describe how it was worked out. `src/stingray_patch.py` is a small
reader/writer for the game's patch file format, written from public community documentation
(HD2 Modding Wiki, HD2SDK Community Edition) and checked against patch files from other mods.

## Credits and licences

- Emblem artwork credit: Sylvia. Patch artwork belongs to its creators (Kai's Commandos). Share it only with their OK.
- filediver by xypwn and contributors (BSD-3-Clause), used to read the game's files.
- HD2SDK Community Edition, used as a format reference (not redistributed).
- Microsoft DirectXTex `texconv`, used to write DDS textures (not redistributed).
- Helldivers 2 is a trademark of Arrowhead Game Studios / Sony.
