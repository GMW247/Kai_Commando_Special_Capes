# HD2 Cape Icon Mod: Design Document

Status: DRAFT v0.2
Progress log: see [WORKLOG.md](WORKLOG.md)

## 1. Goal

Add a custom icon (image) to every cape in Helldivers 2. Only cape textures change. Meshes, rigs, cloth physics, and materials stay as they are.

## 2. Scope

In scope:
- Find the texture files for every cape.
- Composite the user's icon onto each cape texture at a sensible position.
- Package the edited textures as a patch the game loads, without modifying original archives.
- Install, uninstall, and verify commands.

Out of scope:
- New meshes, new physics, new rigs.
- Other cosmetic slots, gameplay, or network changes.
- A distribution site or GUI.

## 3. Findings so far

Confirmed on the development PC (see worklog):
- Install: `C:\Program Files (x86)\Steam\steamapps\common\Helldivers 2`, with `data\` (156 entries), `EasyAntiCheat\`, and `start_protected_game.exe`.
- `data\` contains large `bundles.NN.nxa` files and many `<16 hex>.patch_0` files.
- Python 3.12.2, .NET 8 SDK, and git are installed.

From web research (sources in worklog):
- Texture-only cape mods are published and in use (e.g. Nexus mods 12099 "77th Femmeguard Custom CapeSet", 10793 cape replacer). They ship as patch files copied into `data\`.
- Existing mod managers (HD2ModManager, Democracy Defender, Ordnance) install and track patch files and are Apache-2.0.
- A patch from Oct 2026 added Easy Anti-Cheat and a new bundle layout (`.nxa`). Community notes say patch files in `data\` are still the way file mods load. This must be tested here, not assumed.
- `filediver` (BSD-3, Go) extracts HD2 textures to PNG and exposes resource IDs. It does not write patches.
- Stingray patch files are named by hashes of the resource path and type. A mod patch contains a replacement for the resource under the same hashes.

Cape structure (found 2026, see worklog entry 4): two cape models share palette strips (112, 16x5 px), per-cape id alpha maps (118), and four decal atlases (2048x2048). No single full-color cape image exists. Approaches A/B/C are in the worklog.

Constraint (worklog entry 15): a cape shows a full-color decal only if its DecalSheet entry in the customization table points to a real atlas. That table is encrypted and integrity checked, and we do not edit it. Capes whose DecalSheet is the black dummy (e.g. Seal of General Consensus) can only get a palette-color version through their id map.

Not yet known:
- Which resource IDs are the cape textures, and how many there are.
- Texture layout of a cape (single atlas, or separate color / normal / masks) and where the icon can sit without UV stretching.
- A tool or method to write a texture back into a patch file for the current game build.

## 4. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| EasyAntiCheat or the new `.nxa` layout rejects or ignores patch files | Mod does not load | Test one known cape mod's patch first (Phase 0) before building anything |
| Game updates change archives or hashes | Mod breaks | Keep resource IDs in a data file, add a `verify` command, document the update step |
| Icon lands on a UV seam or is stretched | Looks wrong | Preview on the extracted texture and in game, adjust position per cape |
| Texture compression (BC/DXT) and mip levels must be rebuilt correctly | Corrupt or blurry texture | Reuse the original's format, size, and mip count when writing |
| Bad patch crashes the game | Bad experience | Never edit originals, uninstall removes only our files, manifest tracks them |
| Source icon copyright | Legal | Use only an image you have rights to |

Anti-cheat note: this is a cosmetic, patch-file-only mod like the existing cape mods. We never touch the game process or memory.

## 5. Approach

Prefer existing tools, write only the glue.

1. **Extract** cape textures with filediver (PNG plus resource IDs).
2. **Composite** the icon onto each PNG with a Python script (Pillow). Position and size come from a per-cape config.
3. **Repack** edited textures into a Stingray patch (`<hash>.patch_0` plus `.gpu_resources` / `.stream` as required). Method to decide in Phase 0: use an existing community tool (e.g. the Blender modding tool or the mod manager's format helpers) or write a small patch writer.
4. **Package** as a mod zip (manifest.json, icon.png, 9ba626afa44a3aa3.patch_0 + .gpu_resources + .stream) and install with HD2Arsenal, the user's mod manager. Arsenal handles patch numbering, enabling, and removal.

Planned layout:

```
HD2_CAPE_MOD/
  docs/       DESIGN.md, WORKLOG.md
  src/        Python scripts (composite, pack, install)
  assets/     icon.png (user-provided), per-cape placement config
  data/       capes.json (resource IDs), extracted originals (not committed)
  tools/      downloaded third-party tools
  build/      generated patch files
```

Language: Python 3.12 for the glue. A .NET or Go tool is used only if a required existing tool needs it.

## 6. Phases

**Phase 0: Feasibility**
- Install filediver CLI. Extract a cape texture to PNG.
- Install a known texture-only cape mod and confirm it shows in game on the current build with EAC. If it does not, stop and re-plan.
- Pick the repack method.
- Exit: one known texture swap works in game.

**Phase 1: Cape discovery**
- List all cape texture resources and write `data/capes.json`.
- Note texture size, format, and layout for each.
- Exit: list reviewed by the user.

**Phase 2: One-cape proof of concept**
- Add the icon to one cape, pack, install, view in game.
- Exit: icon visible, correctly placed, no crash.

**Phase 3: All capes**
- Per-cape placement config, batch build.
- Exit: every cape shows the icon.

**Phase 4: Install tooling**
- `install`, `uninstall`, `verify`, `status`, manifest.
- Exit: install then uninstall leaves `data\` unchanged.

**Phase 5: Maintenance**
- Re-run discovery after game updates, document the process.

## 7. Testing

- Unit tests for compositing placement and manifest handling.
- Compare packed texture header (size, format, mips) against the original.
- In-game check per cape, recorded in the worklog.
- Before and after file listing of `data\` for uninstall.

## 8. Open questions for the user

1. Icon image: you'll supply it. Preferred format is PNG with transparency. Where on the cape should it go (center of back, lower corner, etc.)?
2. Should the icon replace cape art underneath or blend over it?
3. Is it OK to download third-party tools (filediver, a mod manager) into `tools\`?

## 9. Documentation practice

`docs/WORKLOG.md` is updated at each milestone with: what was done, decisions, findings (IDs, paths, tool versions), and next steps. Design changes go in this file and are noted in the worklog.
