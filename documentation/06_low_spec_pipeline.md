# Low-spec technical pipeline (proposal)

> **Status, 30 December 2026: the film is finished and approved.** This proposal was not needed: all work and the final render ran on a cloud computer.

Proposed 25 December 2026. **Awaiting approval.** This is a general Blender workflow. Who
creates each creature is still open; see `05_production_plan.md`.

## The computer

| Item | Value | Effect |
| --- | --- | --- |
| Model | ASUS ZenBook Flip 15 UX562FAC, Windows 11 Home | Memory is reported as soldered, so no upgrade |
| Processor | Core i5-10210U, 4 cores | Slow renders; will slow further when hot |
| Graphics | Intel UHD, integrated | Meets Blender 5.2's reported minimum. Cannot speed up Cycles |
| Memory | 8 GB, shared with graphics | Blender's reported minimum. The main limit |

## Principle

**Work light, render heavy.** The laptop handles light versions of everything. The full
versions exist as separate files and are only used for final rendering. The approved final
settings (24 fps, 4K, 2.39:1, Cycles, AgX) stay as they are.

## Three machines, three jobs

| Machine | Used for | Not used for |
| --- | --- | --- |
| Laptop | Layout, posing, animation with proxies, reviewing | Simulation, detailed sculpting, 4K, final frames |
| Cloud session (4 cores, 15 GB, no graphics card) | Running scripts, building files, checks, Cycles stills | Long renders; storage, because it is temporary |
| Stronger computer or render farm | Final frames, heavy detail | |

The cloud session runs EEVEE only in software, which is slow, so EEVEE previews are planned for
the laptop. That depends on the result of `07_laptop_performance_test.md`.

## Versions of each creature

| Version | Base faces | Textures | Used on |
| --- | --- | --- | --- |
| Proxy | 2k-5k | None, flat colour | Laptop, all animation |
| Preview | 15k-30k | 1K | Laptop, one at a time |
| Final | 80k-200k plus render-time detail | 4K-8K | Render machine only |

All three share one skeleton with the same bone names, so animation made on the proxy plays
on the final version. This must be tested on the first prototype before it is relied on.

## File layout

- One file per creature version, one per environment, one per shot.
- Shots **link** creatures and environments; nothing is copied in.
- Animation is saved as actions in its own file, so it can move between versions.
- A script switches a shot from proxy to final before rendering.
- Paths are relative, so a shot opens on any computer.

## Budgets on the laptop

> **Superseded** by the measured budgets in `08_laptop_results_analysis.md`, section 4.

| Item | Limit |
| --- | --- |
| Visible faces in a scene | 300k |
| Preview versions open at once | 1; everything else proxy |
| Textures loaded | 1K, about 500 MB in total |
| Blender memory use | 3 GB; Windows and other programs need the rest |
| Subdivision in the viewport | 0-1 |

Measured in Blender 5.2.6 on the cloud machine: one million separate faces used 98 MB, and
one million faces made from 50 shared copies used 13 MB. This is raw mesh only. Modifiers,
rigs, undo and rendering add much more. **Repeat objects as linked copies, never as
duplicates.**

## Detail without heavy geometry

- Scale patterns as bump or normal detail, not modelled scales.
- Displacement only at render time.
- Wing membranes with bones and shape keys, not cloth simulation.
- Mist, haze and depth as separate layers added in compositing.
- Distant creatures as low-detail copies with baked loops, or as rendered image cards.
- No fluid, smoke or cloth simulation on the laptop.

## Previews

| Purpose | Method | Size |
| --- | --- | --- |
| Checking movement | Workbench or solid viewport playblast | 640 x 268, 24 fps |
| Checking light and mood | EEVEE still | 960 x 402 |
| Checking the final look | Cycles still with denoising, in the cloud session | 960 x 402 to 1920 x 804 |

Cloud timings for a plain test shape with denoising: 3.4 seconds at 960 x 540, 4.1 at
1280 x 536 and 12.2 at 1920 x 804. Detailed scenes will take longer. The laptop has not been
timed.

## Laptop settings

- Set the viewport to Solid; turn on Simplify with subdivision 0 and a 1K texture limit.
- Lower undo steps to about 16.
- Close browsers and other programs. Use mains power and the best-performance power mode.
- Leave at least 20 GB free on the SSD.
- Update the Intel graphics driver from ASUS or Intel.

## Protecting final quality

Explore these in order before lowering any approved setting:

1. **Borrow a computer** with an NVIDIA card for the final render.
2. **SheepIt**, a free volunteer render farm. Reported limits: 2 GB per project, animations
   only, no custom Python in the file. Its news pages report support for Blender 5.2 and 5.3. Files are
   processed on volunteers' computers.
3. **Fewer samples with denoising**, tested for flicker on dark surfaces.
4. **Render in layers**, so a heavy shot fits in less memory.
5. **Render at 2K and upscale**, compared side by side with a 4K frame.
6. **EEVEE for selected shots**, compared side by side with Cycles.

Options 3 to 6 change the image, so each needs approval after a comparison.

The 2.39:1 picture inside 3840 x 2160 is about 3840 x 1608. Rendering only that area saves about a quarter of the pixels with no loss of quality.

## Handing over to a render machine

- Same Blender version, 5.2 LTS.
- Bake all simulations and actions first; no scripts needed at render time.
- Output numbered EXR frames, so an interrupted render continues where it stopped.
- Test three frames from each shot before rendering the whole shot.

## Editing

DaVinci Resolve on Windows is reported to need 16 GB of memory, so it may not run well here.
Edit with small proxy videos, or use Blender's own video editor for the rough cut. Final
grading belongs on the stronger computer.

## Next tests

| Test | Pass if |
| --- | --- |
| Laptop opens a 300k-face scene of linked copies | Viewport stays usable, memory under 3 GB |
| Playblast with ten proxies | Close to 24 fps |
| One EEVEE still at 960 x 402 | Finishes without crashing |
| Same action on proxy and final versions | Poses match |

The first three need test files run on the laptop by the project owner.

## Sources

Read as search summaries, not checked on the official sites:

- https://lumionvietnam.com/2026/09/21/blender-5-2-lts-system-requirements-gpu-vram/
- https://blenderpro.net/blender-system-requirements/
- https://laptopmedia.com/?p=363185
- https://www.blender.farm/blog/free-blender-render-farm
- https://premiumbeat.com/blog/davinci-resolve-system-requirements/
