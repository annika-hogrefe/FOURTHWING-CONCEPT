# Blender technical specification (draft)

Status: **draft for approval.** Items marked DECISION are not settled.
The picture settings were approved on 25 December 2026.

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

Starting points, to be revised after tests on the project computer.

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

## Storage and versions

GitHub blocks files over 100 MiB in ordinary Git. Its Git LFS free allowance is
listed as 10 GiB of storage and 10 GiB of bandwidth a month.

| Content | Proposal | |
| --- | --- | --- |
| `.blend` files and selected textures | Git LFS | DECISION |
| Frame sequences, caches, purchased models | Outside GitHub, with a backup | DECISION |

EXR sequences will exceed the free allowance quickly.

## Approval gates

1. Canon table checked against the books
2. Base models and licences chosen
3. This specification approved
4. Wing test
5. Blockout
6. Rigs, then animation, lighting, final render and grade

No modelling starts before gates 1 to 3 are approved.

## Needed from the project owner

- Computer: graphics card, memory and operating system
- Target length and number of dragons on screen
- Budget for models
- Where the film will be shown

## Sources

- https://www.blender.org/releases/5-2/
- https://www.blendernation.com/2026/12/19/blender-5-2-6-lts-and-4-5-18-lts-released/
- https://docs.github.com/en/billing/concepts/product-billing/git-lfs
- https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- https://www.blackmagicdesign.com/support/content/readme/872e312fc365492dbb9af19c469e6102

These were read as search-result summaries. Everything not covered by them is a
proposal from general Blender practice.
