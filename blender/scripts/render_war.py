"""Render the battle at its film speed. The scenes hold the movement; this file holds the rhythm.

  blender -b SCENE.blend --python render_war.py -- take|fire FOLDER PERCENT SAMPLES FIRST LAST

FIRST and LAST count film frames from 1. "blender -b SCENE.blend --python render_war.py -- take length" prints the length.
The build-up and the flight run faster than they were animated, the leap and the last look almost at normal speed."""
import os
import sys

import bpy

RHYTHM = {"take": [(37, 1.45), (150, 1.45), (166, 1.10), (194, 1.10), (212, 1.28), (288, 1.28)],          # scene frame, speed
          "fire": [(1, 1.30), (100, 1.30), (114, 1.12), (126, 1.12), (140, 1.30), (205, 1.25), (222, 1.0), (240, 1.0)]}


def scene_frames(shot):
    """Scene time for every film frame."""
    keys, out = RHYTHM[shot], []
    f = float(keys[0][0])
    while f <= keys[-1][0]:
        out.append(f)
        a, b = next((p, q) for p, q in zip(keys, keys[1:]) if p[0] <= f <= q[0])
        f += a[1] + (b[1] - a[1]) * (f - a[0]) / (b[0] - a[0])
    return out


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    times = scene_frames(args[0])
    if args[1] == "length":
        print("FILM FRAMES", args[0], len(times))
        sys.exit()
    folder, percent, samples, first, last = args[1], *map(int, args[2:6])
    s = bpy.context.scene
    r = s.render
    r.resolution_percentage, s.cycles.samples = percent, samples
    r.image_settings.file_format, r.image_settings.color_depth = "PNG", "8" if percent < 100 else "16"
    if percent < 100:                                             # quick denoising for previews
        s.cycles.use_denoising, s.cycles.denoising_quality, s.cycles.denoising_prefilter, s.cycles.denoising_input_passes = True, "FAST", "NONE", "RGB"
    else:                                                         # as measured in the full-quality time test
        s.cycles.adaptive_threshold, s.cycles.tile_size = .02, 512
    for k in range(first, min(last, len(times)) + 1):
        path = os.path.join(os.path.abspath(folder), f"f_{k:04}.png")
        if os.path.exists(path):
            continue
        t = times[k - 1]
        s.frame_set(int(t), subframe=t - int(t))
        r.filepath = path[:-4] + "_unfinished.png"                # so that a broken picture never counts as finished
        bpy.ops.render.render(write_still=True)
        os.replace(r.filepath, path)
    print("RENDERED", args[0], first, last)
