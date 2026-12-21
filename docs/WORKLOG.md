# Worklog

Newest entries at the bottom. Each entry: what was done, decisions, findings, next steps.

## Entry 1: Project start

- Workspace was empty.
- Wrote `docs/DESIGN.md` (draft v0.1) covering goal, scope, assumptions, risks, architecture, phases, testing, and open questions.
- Created this worklog.

Decisions: none yet.

Next steps:
- User answers the open questions in DESIGN.md section 8.
- Begin Phase 0: confirm install path, game version, and choose extraction tooling.

## Entry 2: Risk wording

- User noted the mod is cosmetic only and similar cape mods already exist. Lowered the anti-cheat risk rating in DESIGN.md section 4 and removed open question 6.
- Design constraint kept: patch files only, no process or memory access.

## Entry 3: Scope change and initial research

User answers:
- No cape image yet. User will supply an icon later and wants help finding one to work on.
- Use whatever tools work. No language preference.
- Change is texture only: add an icon to capes, no mesh or physics change.
- Install path: C:\Program Files (x86)\Steam\steamapps\common\Helldivers 2

Checked install (read only): data\ has 156 entries, large bundles.NN.nxa files, many <hash>.patch_0 files. EasyAntiCheat folder and start_protected_game.exe present. Python 3.12.2, .NET 8.0.428, git 2.48.1 available.

Research findings:
- Texture-only cape mods exist on Nexus (mods 12099, 10793, 1347) and install by copying patch files into data\.
- Oct 2026 patch added Easy Anti-Cheat and the .nxa bundle format. Sources: https://github.com/Cavadus/ordnance and https://github.com/luka189/hd2-modding-notes say patch files are still deployed into data\. Not yet tested on this install.
- filediver (https://github.com/xypwn/filediver, BSD-3) extracts textures to PNG with resource IDs.
- Mod managers: https://github.com/teutinsa/HD2ModManager (Apache-2.0), Ordnance (Apache-2.0).

Decisions:
- Rewrote DESIGN.md to v0.2: texture-only icon overlay, existing tools plus Python glue.
- Phase 0 gate: confirm a known texture-only cape mod loads in game before building anything.

Next steps:
- User answers new open questions (DESIGN.md section 8).
- Download filediver CLI into tools\ and extract a cape texture.

## Entry 4: Icon received, filediver installed, cape asset structure found

Icon: Kais_COmmandos_Patch-1.png, 1500x1500 RGBA, round patch (326th Division, Kai's Commandos, Teamwork First). Corner pixels are nearly transparent (alpha 38), so trim or mask before use. Pillow installed with pip.

Tools: filediver CLI v0.7.74 downloaded to tools\filediver\filediver-cli (SHA256 matched the release digest 13411ccc...7c1d). Use --gamedir with the install root (not the data folder). Only the last -i flag counts, run one -i per call.

Files created: data_list_all.txt (full resource list, 83,869 lines), data_cape_scan.txt, data\extracted_cape_strips (112 PNGs), data\extracted_cape_other (decals, textures, one id map).

Findings, all under content/fac_helldivers/capes/:
- Two cape models only: medium_cape.unit and shock_trooper_cape.unit, with cloth physics files and two materials (m_standard_medium_cape, m_shocktrooper_cape). We do not touch these.
- cape_strips/ (112 textures, 16x5 px): per-cape color palettes. Not usable for an image.
- id_alpha_maps/ (118 textures, 256x256 for cape_01): per-cape maps that pick which regions use which color or decal.
- decals/decal_atlas_01..04 (2048x2048 RGBA): shared emblem shapes (skulls, chevrons, stripes, shields) drawn on capes. Atlas 01 viewed.
- textures/ (10): per-cape extras, e.g. standard_medium_cape_cfd (1024x1024 normal map showing the cape UV layout), shocktrooper_cape_nac (1024), cape_51_nac (2048), cape_warbond_17_2_gradient (4096).
- Shared shader materials: helldiver_customization_cape and helldiver_customization_cape_static.

Implication: capes are built from palette plus id map plus shared decal atlases, so there is no single full-color cape image to paint on. Candidate approaches (to test in Phase 0/1):
  A. Replace a decal cell in the atlases with the icon. Cheap, but only capes that use that decal change.
  B. Also edit the 118 id_alpha_maps so every cape points at the icon cell. Covers all capes, more work.
  C. Edit a shared texture or material used by both cape models. Possibly one file, needs inspection of the materials.

Next steps:
- Inspect the two cape materials (texture slots) with the tools in luka189/hd2-modding-notes (material_dump.py) or filediver to see which textures every cape uses.
- Still need: icon placement (user), and a method to write a texture back into a patch file.

## Entry 5: Placement decided, cape material inspected

Decision: icon goes center back of the cape.

Extracted both cape base materials with filediver (--material-format folder) into data\materials. Findings:
- m_standard_medium_cape and m_shocktrooper_cape are templates. Their default texture slots hold placeholders: a palette strip, id_alpha_maps/all_empty, material_strips, decal_atlas_01, plus shared tilers (camo, composite, dirt, mud, cobweb, blood) and a normal map (medium: standard_medium_cape_cfd, shock trooper: shocktrooper_cape_nac) and a tear mask.
- Each real cape overrides the strip, id map and material strip per cape, probably through packages/generated/armor_kits/cape_*.package. The package contents have not been read yet.
- cape_01_idxa.png (256x256) is a color-coded region map (green, black, blue zones on the cape shape). It selects palette zones, not emblems. So emblem placement is not in the id map, and approach B (edit id maps) does not place a decal.
- Decal position and atlas choice must therefore come from material or package variables per cape. Not yet found.

Revised open question: where does a cape's decal get its position, size, and atlas cell? Next: read an armor kit package for a cape that has a decal (e.g. cape_warbond_nacho_1.package) and dump the material variables with luka189/hd2-modding-notes tools\material_dump.py.

Alternative to consider (approach D): since center-back sits on a UV area shared by each cape model, a decal-independent route may exist if a color texture used by all capes can be found. None found yet; the shared tilers are material-pattern textures, not color.

## Entry 6: Mod packaging and patch writer research

User direction: build this as a mod and use it to load the change.

Interpretation: package the result as a mod (manifest.json plus <hash>.patch_N, .gpu_resources, .stream files) that a mod manager such as HD2ModManager or Ordnance installs into data\. No game code or memory is touched.

Mod manager manifest (from https://github.com/teutinsa/HD2ModManager): manifest.json with Guid, Name, Description, IconPath, Options (subfolders are variants). Zip or rar archives supported.

Patch writer research:
- The community texture tool is the Blender addon HD2SDK Community Edition (https://github.com/YourlordAdam/HD2SDK-CommunityEdition), cloned to tools\HD2SDK-CommunityEdition for reading only. It has no license file for the addon code, so we use it as a format reference and do not copy code into anything we distribute.
- How it writes a texture patch: a texture resource has a TOC part (3 uint32, 15 mipmap info records, 148-byte DX10 DDS header) and pixel data in the .gpu_resources file. The patch is a new archive named <archive id>.patch_N next to the original. It converts PNG to DDS with texconv.exe (tools\HD2SDK-CommunityEdition\deps\texconv.exe) and supports BC formats only.
- Blender was not installed on the development PC at that point.

Options for building patches:
  1. Install Blender 4.x and the addon, make the patch by hand in the GUI. Works but is manual and hard to repeat for many files.
  2. Write our own Python patch writer using the addon as the format reference and texconv for DDS. Repeatable and scriptable. More work up front.
Chosen: option 2, after a manual proof of concept if the writer proves harder than expected.

Still unknown: which resources must change so the icon shows on every cape (decal position and atlas data per cape). This decides how many files the mod contains.

Next steps:
- Read the archive writer code in the addon (StingrayArchive ToFile, TOC layout) and write src\patchwriter.py.
- Round-trip test: re-write an unmodified texture into a patch and confirm filediver reads it back.
- Read cape armor kit packages for decal parameters.

## Entry 7: Patch writer built, proof-of-concept patch installed

Blender 5.3.1 installed by user (C:\Program Files\Blender Foundation\Blender 5.3). The HD2SDK addon does not import on 5.3: it needs bpy_types (removed in newer Blender) and a missing lz4 _version module. The addon supports Blender 4.0 to 4.3. Not needed now, because the Python patch writer works without Blender.

New files:
- src\stingray_patch.py: reads and writes Stingray patch archives (TOC + .gpu_resources + .stream) and builds texture entries from DX10 DDS files.
- src\test_patch_roundtrip.py: reads all 26 game-folder patches 9ba626afa44a3aa3.patch_0..25, rewrites them, reads them back. Result: ok=26 bad=0, 35 texture entries.
- src\build_poc1.py: proof of concept. Replaces decal_atlas_01 (0xe31836670db264a4) with the icon stretched over the whole 2048x2048 atlas, BC3_UNORM, 12 mips (same as the original), via texconv.
- src\install.py: install/uninstall/status. Refuses to run while helldivers2.exe is running, refuses to overwrite files, records installed files in install_manifest.json.

Findings:
- Original atlas_01 texture header: unk_id 2781654951, 2048x2048, BC3_UNORM (77), 12 mips, pixel data in .stream in the base game. Our patch puts pixels in .gpu_resources (the SDK does the same).
- data\ has 19 loose base archives; the rest is in 31 bundles.*.nxa. 18235e0c9ec0e636 (the archive listing atlas_01) is not a loose file, so a patch named after it may not load. Tested and removed it.
- Existing installed mods (from other mods) use 9ba626afa44a3aa3.patch_0..25. None of them touch capes.
- filediver does not read patch files, so it cannot confirm our patch. In-game check is the only test.

Installed now: 9ba626afa44a3aa3.patch_26 (+ .gpu_resources, .stream). Remove with: python src\install.py uninstall

Next: user checks in game which capes show the icon (atlas_01 users show a stretched patch; capes using atlas 02-04 or no decal stay normal). That answers (1) whether our patch loads and (2) which capes use atlas_01.

## Entry 8: Switched to HD2Arsenal for installing

User's mod manager: HD2Arsenal 0.36.2 at C:\Program Files\HD2Arsenal. Mod library at <HD2Arsenal data folder>\mods, deploy record at <HD2Arsenal data folder>\deployment_snapshot.json (lists every file it owns in data\, 95 files).

Findings:
- Arsenal owns data\ patch files and renumbers 9ba626afa44a3aa3.patch_N on deploy. A hand-copied file can clash with or be removed by the next deploy.
- Installed mods have this layout: manifest.json (Guid, Name, Description, IconPath), icon, <archive>.patch_0 + .gpu_resources + .stream. Example: a reticle mod.
- One installed texture mod (a fog mod) names its patch after an archive that is not a loose file (ee6b1ba7e22d71ed), so patches named after archives inside .nxa bundles may work too. We keep 9ba626afa44a3aa3, the common name.

Actions:
- Uninstalled our hand-copied 9ba626afa44a3aa3.patch_26 with src\install.py. data\ is back to Arsenal's state. src\install.py is kept for reference but Arsenal is the install path from now on.
- New src\package_mod.py: builds dist\<name>_<version>.zip with manifest.json, icon.png, and patch files renamed to patch_0. Uses a fixed GUID (uuid5 of "hd2-cape-mod/kais-commandos") so rebuilds update the same mod in Arsenal.
- Built dist\Kai_s_Commandos_Cape_test_1_0.1.0.zip (test 1: decal_atlas_01 replaced by the stretched icon).

Next: user adds the zip in Arsenal, deploys, and checks capes in game.

## Entry 9: Mod not yet in Arsenal

- Arsenal does not pick up zips from our dist folder automatically. Its last log (deploy at 06:54) shows 10 mods, none ours, and its mods folder has no cape mod.
- Decision: user imports the zip through Arsenal's UI. We do not write into Arsenal's mods folder or hd2a_data.json, because Arsenal keeps its own database of mods.
- Opened dist\ in Explorer for the user.

## Entry 10: Test 1 result, test 2 built

Test 1 result (in game, via HD2Arsenal): Independence Bringer shows the top-left quarter of the icon. Confirms:
- Arsenal-deployed 9ba626afa44a3aa3.patch texture overrides load on the current build with EAC.
- Each cape shows only its own emblem's area of the shared atlas. Independence Bringer uses atlas_01's top-left skull.

New files:
- src\find_cells.py: finds emblem areas in each atlas from the original alpha channel (dilate 12 px, merge, min 32x32). Output data\atlas_cells.json and previews in data\atlas_cells\. Counts: atlas_01 18, atlas_02 26, atlas_03 29, atlas_04 18. scipy installed with pip.
- src\build_atlases.py: for every cell with aspect ratio 0.5 to 2, clears the original emblem and puts the icon (masked to its circle, 4% padding) centered in the cell. Thin stripe cells keep the original art. All four atlases go in one patch. Self-check reads the patch back.
  Placed: atlas_01 8/18, atlas_02 17/26, atlas_03 24/29, atlas_04 15/18 cells.
- dist\Kai_s_Commandos_Cape_test_2_0.2.0.zip (same GUID as test 1).

Known limits of test 2:
- Capes without an emblem (plain color capes) will not show the icon.
- Icon is placed where the original emblem was, which may not be center back on every cape.
- A cell that overlaps stripes (atlas_01 grey emblem) has its top area replaced and the stripes below kept.

Next: user tests test 2 in game and reports which capes show the full icon, which show none, and where it sits.

## Entry 11: Seal of General Consensus, cell finder build

User request: work on the Seal of General Consensus cape (Super Earth emblem in the center).

- Exported all strings with filediver into data\strings (265 files). English name "Seal of General Consensus" is string key 636846248 in localization\strings_equipment_gb. The link from string key to the cape's textures is not found yet.
- Super Earth globe emblems found in three cells: 2-0 (globe with stars and rings, wide), 4-5 (plain globe), 4-6 (globe with yellow laurels and stars). Test 2 already put the icon into all three.
- New src\build_cell_ids.py: diagnostic build that fills every cell with a solid color per atlas (1 red, 2 green, 3 blue, 4 yellow) and a label "atlas-cell". Overlapping cells hide parts of each other's labels; color still shows the atlas.
- Built dist\Kai_s_Commandos_Cape_cell_finder_0.2.1.zip (same GUID, replaces test 2 in Arsenal).

Next: user deploys the cell finder and reports the label on the Seal of General Consensus cape (and others if easy). Then make a build that targets that cell with the icon centered.

## Entry 12: Cell finder showed no change on Seal of General Consensus

User report: no visible change on the Seal of General Consensus with the cell finder build.

Checked:
- Arsenal log: cell finder (same GUID) deployed 07:26:31, 11/11 mods ok. Deployed file data\9ba626afa44a3aa3.patch_26.gpu_resources has the same SHA256 as build\cell_ids. Game started 07:26:37, after the deploy. So the build was loaded.
- All 119 cape armor kit packages extracted to data\pkg. New src\list_cape_decals.py: 44 packages reference an atlas (02, 03 or 04). No package references atlas_01. 75 packages reference no atlas. Independence Bringer showed atlas_01 in test 1, so capes without an atlas entry probably fall back to the material default (atlas_01).
- All 118 id maps extracted to data\idmaps, contact sheet data\idmaps_sheet.png, index data\idmaps_index.txt. Many capes draw their emblem directly into the id map (RGB zones that pick palette colors). Those emblems cannot show a full-color image.
- Wiki (https://helldivers.wiki.gg/wiki/Seal_of_General_Consensus): cape plus player card, Masters of Ceremony page in the Superstore. Nexus mod 4984 "707th Emblems" replaces this cape together with Federation's Embrace and CQC-1 One True Flag, so it is possible. Its page returned 403, method unknown.
- Internal name of the Seal cape is still unknown.

Conclusion so far: the Seal's globe is probably drawn in its id map, not taken from a decal atlas. Need the user to confirm the cell finder works on Independence Bringer (red block labelled 1-x), and a screenshot of the Seal.

## Entry 13: Seal of General Consensus identified, per-archive patches (test 3)

Session was closed by accident and resumed here.

Identification:
- Player cards are content/ui/ship/menu/shared/card/banner_<name> (80 extracted to data\cards, sheet data\cards_sheet.png). The Seal set is warbond 13 (Masters of Ceremony). banner_warbond_13_1 is the blue card with the gold laurel seal.
- So Seal of General Consensus = cape_warbond_13_1. Package cape_warbond_13_1 (0xc1214d1c6238c29a) uses cape_strips/cape_warbond_13_1, material_strips/cape_warbond_13_1, id_alpha_maps/cape_warbond_13_1_idxa and decal_atlas_04. Its globe is cell 4-6 (globe with yellow laurels and stars).

Why the cell finder and test 2 did not change it:
- decal_atlas_04 is stored in 14 archives, including the Seal's own archive c1214d1c6238c29a. atlas_02 is in 14, atlas_03 in 18. atlas_01 is only in 18235e0c9ec0e636, which is why the 9ba626afa44a3aa3 patch worked for Independence Bringer.
- A patch replaces the copy in the archive it is named after. The Seal loads its own copy.

New src\build_mod.py: builds the icon atlases once (same as test 2), then writes one patch per archive that holds an atlas copy, plus 9ba626afa44a3aa3 with all four. 48 patches, 285 MB unpacked. Mode "cells" builds the labeled version into build\mod_cells.
Built dist\Kai_s_Commandos_Cape_test_3_0.3.0.zip (46 MB, 146 files, same GUID).

Next: user deploys test 3 and checks the Seal (expect the icon in place of the laurel globe, center back) and other emblem capes.

## Entry 14: Seal is cape_super_warbond_13_1, id map version (test 4)

User report on test 3: Kai logo now shows on other capes; Seal of General Consensus unchanged. Screenshot: black cape, gold seal (skull, laurels, globe in oval), grey ring lines, gold laurel bands lower down.

Correction to entry 13: the Seal is NOT cape_warbond_13_1. It is a Superstore item, and Superstore sets use the super_warbond names. banner_super_warbond_13_1 (black and gold) matches. Seal = cape_super_warbond_13_1, package/archive 0x141c4246482cd9de.
- Its package lists material_strips, id map (0x61340bfcf21c691f), cape_gradient_01 and cape_strips. No decal atlas.
- Its id map (512x512, R8G8B8A8_UNORM, 10 mips, uncompressed) draws the whole seal in the G channel (gold zone). B = grey ring lines, R = lower laurel band, A = cape mask.
- The id map can only select palette colors, so a full-color icon is not possible on this cape through textures. Checked whether the R channel marks decal areas: no (R present on 70% of decal capes and 63% of non-decal capes).
- Palette strip values are encoded; only G=gold and B=grey are known from the screenshot.

New src\build_seal.py: clears G (whole seal including side wings), places the icon over the central seal box (laurel ring + globe + skull), luminance >= 0.55 -> G (gold), 0.22 to 0.55 -> B (grey), darker -> cape black. Grey lines under the icon cleared. Preview: build\mod\seal_preview.png.
build_mod.py now adds this id map to patches 141c4246482cd9de and 9ba626afa44a3aa3.
Built dist\Kai_s_Commandos_Cape_test_4_0.4.0.zip (49 patches, same GUID).

Open: full-color icon on capes without a decal atlas needs the decal placement settings, not found yet. Which capes show the icon from test 3, and whether it is centered, not yet reported.

## Entry 15: Why the Seal cannot be full color with patch files

User report on test 4: the Seal shows the icon in gold/grey on the upper back. Looks right, but user wants the real colors.

Findings (sources: filediver source cloned to tools\filediver-src, BSD-3):
- Cape shader (cmd\filediver-gui\widgets\previews\materials\shaders\lut.frag): the decal is sampled from the decal sheet at the mesh's UV2 and blended in full RGB by its alpha. So full color is possible on any cape that has a real decal sheet.
- Per-cape textures come from the customization table generated_customization_armor_sets (HelldiverCustomizationKit -> Body -> Piece: MaterialLut, CapeLut, CapeGradient, DecalScalarFields = id map, DecalSheet, ...). New src\read_armor_sets.py reads filediver's plaintext copy and writes data\cape_kits.json (123 capes).
- Seal of General Consensus: DecalSheet = content/art_shared/textures/black_all_channels_dummy. Independence Bringer: DecalSheet = decal_atlas_01. So the Seal has no decal by design.
- black_all_channels_dummy is a shared placeholder used by many materials; replacing it would affect the whole game. Not an option.
- The only way to give the Seal a real decal sheet is to change its DecalSheet entry in data\game\generated_customization_armor_sets.dl_bin. In the installed game this file is encrypted and integrity checked (Ordnance's hd2edit.rs decrypts it with the game's keys and forges the hash). Decision: we will not do this. It means bypassing the game's tamper protection, and it is outside a texture-only mod.

Options given to the user:
1. Keep the Seal two-tone (gold/grey) and tune it.
2. Full-color icon center back on capes that have a real decal sheet: needs the cape mesh UV2 to find where center back falls on the atlas.

## Entry 16: Request to investigate the sealed customization table

User asked to investigate changing the Seal's DecalSheet entry, read-only, to see how far it gets, because the goal is cosmetic.

What is already known without touching the protected file (from filediver's published plaintext copy, read by src\read_armor_sets.py):
- The Seal's entry is the cape piece in kit "Seal of General Consensus" (archive 141c4246482cd9de). Its DecalSheet field holds the hash of content/art_shared/textures/black_all_channels_dummy. Changing that one 8-byte hash to a real atlas would be the whole edit.

Where it stops: going further means decrypting the installed data\game\generated_customization_armor_sets.dl_bin with keys taken from the game and forging its integrity hash so the game accepts the edit. That is getting around the game's tamper protection, even if the result is only cosmetic. Decision: not doing that, including as a read-only investigation. The installed file was not opened or changed.

## Entry 17: Higher resolution and 10% smaller emblem on the Seal (test 5)

User request: raise the image resolution on the cape and make the emblem about 10% smaller.

Changes (src\build_seal.py):
- Seal id map rebuilt at 2048x2048 (was 512x512), R8G8B8A8_UNORM, 12 mips, same format and array size as the original. Original channels are upscaled with bicubic (they are soft ramps). The icon is resized straight to its final pixel size, so it now has 16x the pixels. The map is sampled by UV, so placement does not change.
- EMBLEM_SCALE = 0.9: emblem is 536 px of 2048 (was about 600 px equivalent), same center.
- The old grey ring is cleared over the original emblem circle, not just under the new smaller one, so no leftover ring shows around it.
- Gold/grey/black classes now have a soft edge (0.06 luminance) instead of a hard cut, so edges are anti-aliased at the new resolution.
- Limits: this is still gold/grey only (entry 15). Atlas capes are unchanged in size: their 2048 atlas cannot be enlarged safely because the shader reads colour rows inside the sheet by pixel offset (lut.frag decal_lut_size). Not tested.

Built dist\Kai_s_Commandos_Cape_test_5_0.5.0.zip (49 MB, 149 files, same GUID, replaces test 4). Seal patch verified by reading it back: 2048x2048, 12 mips, format 28.

Next: user deploys test 5 and checks the Seal for sharpness, size, and position.

## Entry 18: Test 5 approved, Seal-only release 1.0.0

User confirmed test 5 looks good on the Seal (screenshot: gold and grey patch, sharper text, correct size) and asked for the icon to be removed from all other capes.

Changes:
- src\build_mod.py has a new mode "seal" (python src\build_mod.py seal -> build\mod_seal). It writes only the Seal's id map (0x61340bfcf21c691f) into 141c4246482cd9de and 9ba626afa44a3aa3, with no atlas patches. 2 patches, 45 MB unpacked.
- src\package_mod.py takes an optional 4th argument for the manifest description. Fixed a stray "\n" I introduced in its last lines.
- Built dist\Kai_s_Commandos_Seal_of_General_Consensus_1.0.0.zip (2.7 MB). Same GUID as the earlier tests, so Arsenal replaces the old entry. Verified by reading the zip back: each patch holds only the Seal id map.
- Tests 1 to 5 and the cell finder zips are kept in dist\ for reference. test 3 to 5 contain the atlas patches that put the icon on other capes.

Next: user installs 1.0.0 in Arsenal (removing test 5 first) and checks that other capes are back to vanilla.

## Entry 19: Shareable copy

Seal of General Consensus work considered complete. Made a clean, shareable copy of the project: README.md, dist\ (final zip 1.0.0 and its SHA-256), src\ (scripts), docs\ (these notes with local paths and other installed mod names generalised), the patch artwork with metadata stripped, requirements.txt.

Left out on purpose: extracted game files (data\), downloaded tools (tools\), build output, older test zips, data_list_all.txt, install_manifest.json, and the scratch scripts probe_sdk.py, install.py, build_poc1.py.

Checks:
- Scanned every file and the zip contents for the Windows username, PC name, profile path, email addresses, Steam IDs, IPs and session identifiers. Only default program folders remain (Steam, Blender, HD2Arsenal, Windows Fonts).
- Rebuilt the mod from the shared source in a scratch folder: all 8 zip members identical to the shipped zip.
- Found and fixed a bug on the way: build_mod.py seal mode loaded data\atlas_cells.json, which it does not need. Fixed in both copies.
