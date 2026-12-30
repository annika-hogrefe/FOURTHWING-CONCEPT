# Laptop performance test

> **Status, 30 December 2026: the film is finished and approved.** The test was done on 25 December 2026; results in `08_laptop_results_analysis.md`.

Tests what the ASUS ZenBook Flip 15 UX562FAC (i5-10210U, Intel UHD, 8 GB, Windows 11) can
handle in Blender. The content is only spheres and plain jointed tubes. The approved final
picture settings are unchanged.

## Files

| File | Use |
| --- | --- |
| `blender/scenes/laptop_performance_test.blend` | Test file for Blender 5.2, with the script inside |
| `blender/scripts/laptop_performance_test.py` | The same script, if the `.blend` does not open in an older version |

## Before you start

1. Note your version in Blender under **Help > About Blender**. The project uses 5.2 LTS.
2. Save your work, close other programs and plug in the charger.
3. Allow about 10 to 20 minutes, and do not use the laptop during the test.

## Run it

1. Open `laptop_performance_test.blend` with **File > Open**.
2. Click the **Scripting** tab at the top, then the **Run Script** button (a triangle) above
   the text.
3. Click the **Layout** tab. Press **N** with the mouse over the 3D view if no sidebar shows.
4. Choose the **Perf Test** tab in the sidebar and click **Run full test**.
5. The view will turn and change by itself. Windows may say "Not responding" for a while;
   wait. Press **Esc** between steps to stop.
6. When it finishes, the results are already copied. **Paste them into the chat with Ctrl+V.**

The results are also saved in your user folder as `blender_perf_results.txt`. They hold
hardware details and timings, but no file names or personal data.

**Older Blender:** open a new General file, go to **Scripting**, open the `.py` file there, and
continue from step 2. It is written for 4.2 or newer but was only tested in 5.2.6.

## If Blender crashes or freezes

That is a useful result. Wait five minutes before closing a frozen window. Then:

1. Open `blender_perf_results.txt` in your user folder and paste its contents. Its last line
   shows which test was running.
2. **Do this before running again**, because each run replaces the file.
3. Restart Blender, repeat steps 1 to 3 and click the remaining parts one at a time.

## What it measures

| Part | Content |
| --- | --- |
| Solid view | Six scenes, 50,000 to 1.2 million sphere faces and 2 to 40 animated tubes |
| Cycles | Three small stills, 640 x 268 and 960 x 402, 16 samples, denoised, processor only |
| Material Preview | The same six scenes |
| EEVEE | Three small stills, 32 samples, with a check that the picture is not blank |

- **orbit:** time to redraw while the view turns. **playback:** time per animation frame.
- 42 ms is 24 fps. The screen normally limits results to about 60 fps.
- `L3` and `L3-unique` have the same faces. The first shares geometry between copies.
- Heavier scenes are skipped when a frame takes over 500 ms or free memory falls below 900 MB.
- Playback covers the viewport only, not sound or dropped frames.

## Please also report

1. Did the picture flicker, show wrong colours or go black?
2. Which scene first felt too slow to work with?
3. Did the laptop get very hot or loud?

## Results: CLOUD ENVIRONMENT, not the laptop

Measured 25 December 2026 to prove that the test works. Linux, 4 server cores, 16 GB, **no
graphics card**: all viewport and EEVEE work ran in software on the processor. **These numbers
do not predict the laptop.** Shortened scenes were used for the viewport.

| Test | Cloud result |
| --- | --- |
| Solid, 50k faces | orbit 126 ms, playback 119 ms |
| Solid, 300k separate faces | orbit 170 ms, playback 166 ms |
| Material Preview, 50k faces | orbit 224 ms, playback 287 ms |
| Material Preview, 300k separate faces | orbit 324 ms, playback 447 ms |
| Cycles 640 x 268 / 960 x 402, 50k faces | 1.7 s / 3.4 s |
| EEVEE 640 x 268 / 960 x 402, 50k faces | 10.2 s / 11.3 s |

Not tested in the cloud: Windows memory and power readings, Intel graphics, and the three
heaviest scenes in the viewport.

## Results: LAPTOP

From the director's summary, 25 December 2026. Blender 5.3.1, Intel UHD, 8 GB, Windows 11.

| Test | Laptop result |
| --- | --- |
| Solid, 50k faces | 9.8 fps |
| Material Preview, 50k-150k faces | 5.4-6 fps |
| Material Preview, 300k faces | 4.6 fps |
| Cycles, EEVEE | Skipped: under 900 MB of free memory |

The full report file was not received. Analysis: `08_laptop_results_analysis.md`.
