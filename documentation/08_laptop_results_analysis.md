# Laptop results: analysis and workflow

> **Status, 30 December 2026: the film is finished and approved.** The 4K target was reached on a cloud computer, not on the laptop.

25 December 2026. The final target (24 fps, 4K, 2.39:1, Cycles, AgX) is unchanged and
**provisional**: it has not been shown to be achievable yet.

Based on the director's summary. The full `blender_perf_results.txt` was not received, so exact
memory readings, orbit versus playback figures and the stop messages are missing.

## 1. Facts and assumptions

**Measured on the laptop** (Blender 5.3.1, Intel UHD, 8 GB, Windows 11)

| Test | Result | Time per frame |
| --- | --- | --- |
| Solid, 50k faces | 9.8 fps | 102 ms |
| Material Preview, 50k-150k faces | 5.4-6 fps | 167-185 ms |
| Material Preview, 300k faces | 4.6 fps | 217 ms |
| Cycles and EEVEE stills | Skipped | Free memory was under the test's 900 MB limit |

**Measured in the cloud** (no graphics card; shows causes, not laptop speed)

| Test | Result |
| --- | --- |
| Solid: empty scene / 50k / 300k | 112 / 141 / 203 ms |
| Same, redrawing only the 3D view | 78 / 92 / 164 ms |
| Turning overlays off | Saved 13-42 ms a frame |
| Blender at start, with window / without | About 900 MB / 268 MB |
| Cycles without window, 50k faces, 16 samples: 640 x 268 | 370 MB, 4.4 s |
| 1920 x 804 | 646 MB, 14.3 s |
| 3840 x 1608 | 1,539 MB, 60.9 s |

**Not shown by the test**

- That the laptop cannot render. The stills never started: the 900 MB limit was a cautious
  choice in the test script.
- That normal work is this slow. The test redraws the whole Blender window on every step,
  which is slower than redrawing the 3D view alone.
- Why no Solid result above 50k was reported. The likely cause is the same memory limit,
  because 102 ms is well under the 500 ms stop.

## 2. Bottlenecks

1. **Memory.** Under 900 MB was free. Windows then moves data to the SSD, which slows
   everything. *Confirmed as the reason for the skipped renders.*
2. **A high fixed cost per frame.** In Material Preview, six times the faces (50k to 300k)
   added only about 30-50 ms. Roughly 155-180 ms remains whatever the polygon count. *Estimate from
   three figures.* Likely causes: slow graphics, screen resolution, overlays, shading, and
   the test's full-window redraw.
3. **Shading.** Material Preview is much slower than Solid at the same 50k faces.
4. **Polygons** come last at these sizes. Fewer polygons alone will not reach 24 fps.

## 3. Improvements, in order

None has been tested on the laptop.

| Change | Why |
| --- | --- |
| Restart, then open only Blender; stop start-up programs in Task Manager | Frees the most memory |
| Work in Solid view; use Material Preview for single checks | Avoids the largest shading cost |
| Turn off overlays while playing animation | Fixed cost |
| Preferences > Viewport > Quality: anti-aliasing off; no shadows, cavity or outline | Fixed cost |
| Smaller 3D view, or a lower Windows screen resolution while animating | Fewer pixels to draw |
| Simplify on: subdivision 0, texture limit 1K; undo steps 16 | Memory and speed |
| **Render from the command line, without the window** | Saved about 600 MB in the cloud |
| Cycles: Persistent Data off, tile size 512 | Less memory, slightly slower |
| Update the Intel driver; mains power; best-performance mode | Blender's own advice for Intel includes the driver |
| Preferences > System: compare the OpenGL and Vulkan backends | Either may be faster here |
| Leave the Windows page file on automatic, with 20 GB of the SSD free | Prevents crashes |

Avoid "RAM booster" programs and registry changes.

**Version:** the laptop has 5.3.1; the approved version is 5.2 LTS. Files saved in a newer
version may not open correctly in an older one. Recommended: install 5.2.6 beside 5.3.1 and
use it for this project. This needs the director's decision.

## 4. Provisional budgets for the laptop

These replace the earlier limits in `06_low_spec_pipeline.md`.

| Item | Working target | Upper limit |
| --- | --- | --- |
| Visible faces in Solid | 50k | 150k |
| Visible faces in Material Preview | 50k, still images only | 300k, very slow |
| Proxy creature | 2k-3k faces | 5k |
| Creatures animated at once | 1 | 3 |
| Bones in a proxy rig | 40-60 | 80 |
| Modifiers on a proxy | Armature only | |
| Textures | None on proxies | 1K, 4 images |
| Blender memory | 1.5 GB | 2 GB |
| Simulation | None | None |

Animate one creature at a time, with the others hidden or shown as boxes. Judge timing from
a rendered low-resolution playblast, not live playback: it plays at a true 24 fps however slow
the viewport is. Bone counts and creature limits are judgement, not measurements.

## 5. Free ways to reach the intended quality

| Option | Strength | Limits |
| --- | --- | --- |
| **SheepIt render farm** | Free; its news pages report support for 5.2 and 5.3, with Cycles and EEVEE | Reported 2 GB per project; animations only; no custom Python; no guaranteed speed; files go to volunteers |
| **Borrowed or library computer** | Full control, private | Needs several days of access |
| **Cloud session here** | Script-built files, checks, test stills | No graphics card; temporary |
| **Kaggle or Colab free tier** | Free graphics cards for tests | Session limits; Colab can disconnect; Kaggle's terms are reported as personal, non-commercial only |
| **Laptop overnight, no window** | Private and simple | Only short or simple shots; heat; untested |

Techniques that keep quality while reducing the load:

- Build shots from separate layers: distant creatures, main creature, mist, sky.
- Render far creatures once as image sequences and reuse them.
- Hold the camera or move it slowly, with fewer, longer shots.
- Use mist, backlight and silhouettes, which suit the approved visual direction.
- Compare 16, 64 and 128 samples with denoising on dark surfaces before choosing.

**Recommended:** animate with proxies on the laptop, assemble and check files by script in the
cloud, render finals on SheepIt or a borrowed computer, then edit with small video proxies.

**Main uncertainty:** the 60.9-second 4K frame above is a very simple scene. At that speed one
minute of film (1,440 frames) takes about 24 hours; detailed creatures will take several times
longer. A farm shares that between many computers.

## 6. What is realistic

| On the laptop | Not on the laptop |
| --- | --- |
| Layout and cameras with proxies | Final 4K Cycles frames for the film |
| Animating one low-detail creature at a time | Several detailed creatures in one view |
| Low-resolution playblasts | Real-time Material Preview |
| Simple modelling and light sculpting | High-detail sculpting |
| Probably small Cycles stills from the command line | Cloth, smoke or fluid simulation |
| Editing with small video proxies | 4K grading in DaVinci Resolve |

**Quality:** wide, atmospheric shots with strong silhouettes are realistic with this workflow.
Photorealistic close-ups are limited by sculpting and animation skill as much as by hardware,
and no free service solves that.

## 7. Next test

A short second test would settle the open points: an empty-scene baseline, 3D view only,
overlays on and off, and the Cycles and EEVEE stills run without Blender's window and with a
lower memory limit. It would use the same neutral shapes.

## Sources

Read as search summaries:

- https://docs.blender.org/manual/en/latest/troubleshooting/gpu/windows/intel.html
- https://docs.blender.org/manual/en/dev/render/cycles/render_settings/performance.html
- https://www.sheepit-renderfarm.com/news/1784135430
- https://www.sheepit-renderfarm.com/news/1794399731
- https://www.blender.farm/blog/free-blender-render-farm
- https://agentdeals.dev/vendor/kaggle
