# Blender technical specification

> **Status, 30 December 2026: the film is finished and approved.** The picture settings were kept: 24 fps, 2.39:1, 4K, Cycles, AgX.
> The edit was made with FFmpeg instead of DaVinci Resolve. No backup place has been chosen yet.

Status: **APPROVED** on 25 December 2026. Performance targets remain provisional until
tested on the project computer.

## Software

| Item | Proposal |
| --- | --- |
| Blender | 5.2 LTS, supported until July 2028. Latest patch found: 5.2.6 |
| Version policy | Stay on 5.2 for the whole project; take patch updates only |
| Editing and grading | DaVinci Resolve. The free version's output is limited to Ultra HD |
| Scripts | Python through Blender's API |

Blender 5.2 changed how scripts access Geometry Nodes modifier inputs, so
older scripts and add-ons may need updating.

## Picture

| Item | Proposal | |
| --- | --- | --- |
| Frame rate | 24 fps | APPROVED |
| Resolution | 3840 x 2160 final, 1920 x 1080 tests | APPROVED |
| Aspect ratio | 2.39:1 inside the 16:9 frame | APPROVED |
| Final renderer | Cycles | APPROVED |
| Preview renderer | EEVEE or Workbench | |
| View transform | AgX | APPROVED |

## Scene conventions

- Metric units, 1 Blender unit = 1 metre, real-world scale.
- Z up; characters face -Y; origin on the ground between the feet.
- Apply scale before rigging.
- Very large creatures at real scale may need adjusted clip distances and
  simulation settings.

## File organisation

| Content | Location |
| --- | --- |
| Asset files | `assets/<type>/<name>/` |
| Shared materials, node groups, light rigs | `blender/libraries/` |
| Shot files | `blender/scenes/` |
| Scripts | `blender/scripts/` |

Each asset lives in its own `.blend` with one top-level collection. Shots
**link** that collection and use a **library override** to pose it, so fixes to
an asset reach every shot. Use relative paths.

## Naming

Lowercase with underscores:

- Asset: `<name>_<stage>_v001.blend`, where stage is `model`, `rig` or `look`
- Shot: `sh010_<stage>_v001.blend`, numbered in tens
- Render: `sh010_<layer>_v001_0001.exr`
- Collections `CH_`, `ENV_`, `PROP_`, `LGT_`, `CAM_`; materials `MAT_`

## Performance targets

For final versions only. The laptop uses the lighter versions in `06_low_spec_pipeline.md`.

| Level | Base faces | Textures |
| --- | --- | --- |
| Hero | 80k-200k plus subdivision and displacement | 4K-8K tiles |
| Mid | 20k-60k | 2K-4K |
| Crowd | 3k-15k, instanced | 1K-2K |

## Output

- Finals: image sequences, never direct to video, so a crash loses one frame.
- Format: OpenEXR, 16-bit half float, multilayer.
- Passes: combined, depth, normal, vector, Cryptomatte, main light groups.
- Vector pass and rendered motion blur do not work together: choose per shot.
- Previews: H.264. The free Linux version of Resolve lacks H.264 support.
- EXR and colour-managed import into the free version of Resolve is unverified;
  test it with a few frames first.

## Storage and backup

**APPROVED** on 25 December 2026.

| Where | Content | Enforced by |
| --- | --- | --- |
| Git LFS | `.blend` files; selected project textures | `.gitattributes` |
| Normal Git | Documentation, scripts, configuration and other lightweight files | Default |
| Outside GitHub | Rendered frames, image sequences, simulation caches, temporary files, purchased 3D models | `.gitignore` |

### Rules

- Install Git LFS once on each computer, with `git lfs install`, **before** adding any
  `.blend` file or texture.
- Texture rules cover PNG, JPEG, TIFF, TGA, EXR and HDR files inside `assets/`. Commit only
  the textures the project needs. Images elsewhere, such as `concept/`, use normal Git, so
  keep them small.
- Everything in `renders/` is ignored except the `.gitkeep` files.
- `.vdb` files are ignored as simulation caches everywhere.
- Put purchased assets in a folder named `purchased`, which is ignored at any level. Git
  cannot recognise a purchased file anywhere else, including one appended or packed into a
  `.blend` file.
- **Do not commit purchased assets unless their licence explicitly permits it.** Record the
  licence and source of each one in `documentation/`.
- Check `git status` before each commit.

### Limits

GitHub blocks files over 100 MiB in normal Git. The free Git LFS allowance is listed as
10 GiB of storage and 10 GiB of bandwidth a month. Each saved version of a `.blend` file
counts in full, so commit at milestones, not after every save.

### Backups

GitHub is not the only backup, and it holds none of the ignored files.

| Content | Backup |
| --- | --- |
| `.blend` files and textures | Separate copy in addition to GitHub |
| Purchased models, with licences and receipts | Separate copy; they are not on GitHub |
| Final rendered frames | Separate copy until the film is delivered |
| Test renders, caches, temporary files | None needed; they can be recreated |

Recommended: keep two copies besides the working one, on different devices, with one in
another location. Back up after each working day and test restoring a file at each
approval gate. The backup devices or service are still to be chosen.

## Approval gates

1. Canon table checked against the books (done: `dragon-canon-audit.md`)
2. Production owner for each creature chosen (replaces base models and licences; see
   `05_production_plan.md`)
3. This specification approved (done)
4. Wing test
5. Blockout
6. Rigs, then animation, lighting, final render and grade

No modelling starts before gates 1 to 3 are approved.

## Needed from the project owner

- Target length and number of dragons on screen
- Where the film will be shown

## Sources

- https://www.blender.org/releases/5-2/
- https://www.blendernation.com/2026/12/19/blender-5-2-6-lts-and-4-5-18-lts-released/
- https://docs.github.com/en/billing/concepts/product-billing/git-lfs
- https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- https://www.blackmagicdesign.com/support/content/readme/872e312fc365492dbb9af19c469e6102

These were read as search-result summaries. Everything not covered by them is a
proposal from general Blender practice.
