"""Grey layout for shot sh020, The Gathering: framing, timing and sense of size only.

Run without a window:
  blender --background --factory-startup --python build_sh020_grey_layout.py -- OUTPUT.blend

People are plain blocks, gathered dragons are flat grey shapes and Tairn is a simple marker.
None of these shapes is a design. Numbers: docs/production/shot-02-breakdown.md.
"""
import math
import random
import sys

import bpy
from mathutils import Euler, Vector

FRAMES = 192                                       # 8 seconds at 24 fps
CAM_Z = (4.2, 4.6)                                 # just above the heads, rising slowly
HORIZON = .14                                      # how far below the middle the horizon sits (part of height)
DISTANCE = (330, 120)                              # Tairn, first and last frame, in metres
HEIGHT = (28, 24)
SUN = Vector((-.07, math.cos(math.radians(5.6)), math.sin(math.radians(5.6))))
random.seed(4)


def ground(y):
    return max(0, y - 150) * .025                  # far ranks stand a little higher


def mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.validate()
    return me


def box(v, f, c, size):
    i = len(v)
    v += [(c[0] + x * size[0] / 2, c[1] + y * size[1] / 2, c[2] + z * size[2])
          for z in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f += [(i + 4, i + 5, i + 6, i + 7)] + [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]


def grey(name, value):
    """Flat grey that fades into the mist with distance."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (value, value, value, 1)
    n, l = m.node_tree.nodes, m.node_tree.links
    b, out = n["Principled BSDF"], n["Material Output"]
    b.inputs["Base Color"].default_value = (value, value, value * 1.04, 1)
    b.inputs["Roughness"].default_value = .9
    cam, fade, mist, mix = (n.new(k) for k in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeMixShader"))
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs[1].default_value, fade.inputs[2].default_value, fade.inputs[4].default_value = 20, 720, .93
    mist.inputs[0].default_value = (.36, .40, .44, 1)
    l.new(cam.outputs["View Distance"], fade.inputs[0])
    l.new(fade.outputs[0], mix.inputs[0])
    l.new(b.outputs[0], mix.inputs[1])
    l.new(mist.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    return m


def key(ob, path, frame, value, index=-1):
    if index < 0:
        setattr(ob, path, value)
    else:
        getattr(ob, path)[index] = value
    ob.keyframe_insert(path, index=index, frame=frame)


def linear(ob):
    a = ob.animation_data.action
    for c in (c for la in a.layers for st in la.strips for bag in st.channelbags for c in bag.fcurves):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def tairn(coll, mat):
    """Marker with the right size and wing hinge. Faces the camera (-Y)."""
    root, body = bpy.data.objects.new("MARK_tairn", None), None
    coll.objects.link(root)
    rows = [(-25, 1.5, .3, .3), (-15, .3, .8, .8), (-7, 0, 1.9, 1.8), (0, 0, 3.0, 2.8), (4, .4, 3.0, 2.9),
            (7.5, 1.2, 1.9, 2.0), (11, 1.7, 1.6, 1.6), (13, 1.7, 2.4, 1.9), (16.5, 1.0, 1.5, 1.1)]
    v = [(w * math.cos(a), -f, u + h * math.sin(a)) for f, u, w, h in rows for a in [k * math.tau / 10 for k in range(10)]]
    f = [(i * 10 + k, i * 10 + (k + 1) % 10, i * 10 + 10 + (k + 1) % 10, i * 10 + 10 + k) for i in range(len(rows) - 1) for k in range(10)]
    f += [tuple(range(9, -1, -1)), tuple(range(len(v) - 10, len(v)))]
    for s in (-1, 1):                                                       # horns
        i = len(v)
        v += [(s * .8, -12.6, 3.0), (s * 1.8, -12.6, 2.8), (s * 1.3, -11.6, 2.9), (s * 2.7, -9.5, 6.4)]
        f += [(i, i + 1, i + 3), (i + 1, i + 2, i + 3), (i + 2, i, i + 3)]
    body = bpy.data.objects.new("MARK_tairn_body", mesh("MARK_tairn_body", v, f, mat))
    wings = []
    for s, x in ((1, "L"), (-1, "R")):
        inner = bpy.data.objects.new(f"MARK_wing_inner.{x}", mesh("wing_inner", [
            (0, -3, 0), (s * 7, -5, .5), (s * 15, -7, 0), (s * 15.5, 7, -.6), (s * 12, 11, -.4), (s * 8, 8, 0), (s * 4, 10, -.4), (0, 6, -.6)],
            [(0, 1, 5, 6), (0, 6, 7), (1, 2, 3), (1, 3, 4), (1, 4, 5)], mat))
        outer = bpy.data.objects.new(f"MARK_wing_outer.{x}", mesh("wing_outer", [
            (0, 0, 0), (s * 7, 4, .3), (s * 13, 10, 0), (s * 7.5, 12, 0), (s * 5, 16, -.2), (s * .5, 14, -.6)],
            [(0, 1, 5), (1, 4, 5), (1, 3, 4), (1, 2, 3)], mat))
        inner.location, outer.location = (s * 2, 0, 1.6), (s * 15, -7, 0)
        outer.parent = inner
        inner.parent = root
        wings.append((s, inner, outer))
        for o in (inner, outer):
            coll.objects.link(o)
            t = o.modifiers.new("Thickness", "SOLIDIFY")
            t.thickness = .35
    body.parent = root
    coll.objects.link(body)
    # One heavy beat, then a glide with the wings fully extended. The outer wing follows late.
    for fr, a, b in ((1, 14, 8), (22, 38, -6), (31, 30, 26), (52, -20, 14), (62, -16, -14), (84, 12, 0), (104, 8, 5), (150, 9, 4), (FRAMES, 8, 5)):
        for s, inner, outer in wings:
            key(inner, "rotation_euler", fr, -s * math.radians(a), 1)
            key(outer, "rotation_euler", fr, -s * math.radians(b), 1)
    for fr in range(1, FRAMES + 1, 4):
        t = (fr - 1) / (FRAMES - 1)
        d = DISTANCE[0] + (DISTANCE[1] - DISTANCE[0]) * t
        beat = math.exp(-((fr - 60) / 16) ** 2) * 1.9 - math.exp(-((fr - 26) / 14) ** 2) * 1.2     # sinks, then is lifted
        key(root, "location", fr, ((d - DISTANCE[1]) * .16 - 6, d, HEIGHT[0] + (HEIGHT[1] - HEIGHT[0]) * t + beat))
        key(root, "rotation_euler", fr, Euler((math.radians(-13 - beat), math.radians(4 * math.sin(t * 3)), math.radians(-10))))
    return root


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    colls = {}
    for name in ("CAM_sh020", "LGT_sh020", "ENV_layout", "CROWD_layout", "CH_layout"):
        colls[name] = bpy.data.collections.new(name)
        s.collection.children.link(colls[name])
    near, rank, beast, floor, hill = (grey(n, v) for n, v in (
        ("MAT_grey_riders", .025), ("MAT_grey_infantry", .11), ("MAT_grey_dragon", .06), ("MAT_grey_ground", .17), ("MAT_grey_hills", .15)))
    marker = grey("MAT_grey_tairn", .012)

    def put(name, me, coll, at, turn=0, size=1):
        o = bpy.data.objects.new(name, me)
        o.location, o.rotation_euler, o.scale = at, (0, 0, turn), (size, size, size)
        colls[coll].objects.link(o)
        return o

    # Blocks of 10 rows by 16. Each shape is stored once and shared.
    people = {}
    for mat, tag in ((near, "riders"), (rank, "infantry")):
        for k in range(3):
            v, f = [], []
            for r in range(10):
                for c in range(16):
                    x, y, h = (c - 7.5) * 1.5 + random.uniform(-.12, .12), r * 1.5 + random.uniform(-.1, .1), random.uniform(.95, 1.05)
                    box(v, f, (x, y, 0), (.56, .36, 1.5 * h))
                    box(v, f, (x, y, 1.53 * h), (.22, .24, .27))
            people[tag, k] = mesh(f"block_{tag}_{k}", v, f, mat)
    v, f = [], []
    for r in range(10):
        box(v, f, (0, r * 1.5, 0), (23, .35, 1.7))
    far = mesh("block_far", v, f, rank)
    side = [(-7, 2), (-4, 3), (-2, 4.6), (0, 4.6), (1.8, 6.6), (2.6, 8), (4, 7.6), (3.8, 6.8), (2.8, 6.4), (2.4, 3.6), (2.2, 0),
            (1.4, 0), (1.1, 2.4), (-1.8, 2.4), (-2, 0), (-2.9, 0), (-3, 2.2)]
    n = len(side)
    v = [(x, w, z) for w in (-.7, .7) for x, z in side]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    for w in (-1, 1):                                                       # folded wings
        i = len(v)
        v += [(1, w * .8, 4.6), (-1.5, w * 1.6, 8.6), (-6, w * 1.4, 5.8), (-4, w * 1.0, 4.0)]
        f.append((i, i + 1, i + 2, i + 3))
    dragon = mesh("dragon_shape", v, f, beast)

    count = {"people": 0, "far blocks": 0, "dragons": 0}
    y, row = 11, 0
    while y < 600:
        for b in range(-math.ceil(.52 * (y + 15) / 30) - 1, math.ceil(.52 * (y + 15) / 30) + 2):
            x = b * 30 if y < 40 else (b + .5) * 30 + math.copysign(3.5, b + .5)     # 14 m way down the middle
            if abs(x) - 12 > .53 * (y + 15):
                continue
            if y > 60 and random.random() < .13:                            # a dragon stands in the gap
                put(f"dragon_{count['dragons']:02}", dragon, "CROWD_layout", (x, y + 7, ground(y + 7)),
                    (0 if x < 0 else math.pi) + random.uniform(-.5, .5), random.uniform(.82, 1.12))
                count["dragons"] += 1
            elif y < 150:
                put(f"block_{row}_{b}", people["riders" if row == 0 else "infantry", random.randrange(3)], "CROWD_layout", (x, y, 0))
                count["people"] += 160
            else:
                put(f"block_{row}_{b}", far, "CROWD_layout", (x, y, ground(y)))
                count["far blocks"] += 1
        y += 21
        row += 1

    ys = [-40, 150, 300, 600, 1200]
    v = [(x, yy, ground(min(yy, 620))) for yy in ys for x in (-1500, 1500)]
    put("ENV_ground", mesh("ENV_ground", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], floor), "ENV_layout", (0, 0, 0))
    for name, yy, high, seed in (("near", 1000, 95, 5), ("far", 1500, 230, 1)):
        q = random.Random(seed)
        ph = [q.uniform(0, 6) for _ in range(4)]
        v = []
        for i in range(121):
            x = -1300 + i * 2600 / 120
            h = high * (.35 + .75 * min(1, abs(x) / 700)) * (.72 + .18 * math.sin(x / 140 + ph[0]) + .12 * math.sin(x / 52 + ph[1]) + .05 * math.sin(x / 19 + ph[2]))
            v += [(x, yy, 0), (x, yy, 12 + h)]
        put(f"ENV_hills_{name}", mesh(f"ENV_hills_{name}", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(120)], hill), "ENV_layout", (0, 0, 0))

    tairn(colls["CH_layout"], marker)

    cam = bpy.data.cameras.new("CAM_sh020")
    cam.lens, cam.sensor_width, cam.clip_start, cam.clip_end = 35, 36, .5, 4000
    co = bpy.data.objects.new("CAM_sh020", cam)
    co.rotation_euler = (math.pi / 2 + math.atan(HORIZON * 36 / 2.39 / 35), 0, 0)
    colls["CAM_sh020"].objects.link(co)
    key(co, "location", 1, (0, 0, CAM_Z[0]))
    key(co, "location", FRAMES, (0, 0, CAM_Z[1]))
    s.camera = co

    sun = bpy.data.lights.new("LGT_sun", "SUN")
    sun.energy, sun.angle, sun.color = 2.2, math.radians(2.5), (1, .9, .78)
    so = bpy.data.objects.new("LGT_sun", sun)
    so.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    colls["LGT_sh020"].objects.link(so)
    w = bpy.data.worlds.new("LGT_sky")
    s.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    geo, dot, ramp = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeValToRGB")
    dot.operation, dot.inputs[1].default_value = "DOT_PRODUCT", -SUN.normalized()
    ramp.color_ramp.interpolation = "EASE"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .70, (.075, .092, .115, 1)
    e[1].position, e[1].color = 1.0, (.72, .67, .60, 1)
    m = e.new(.94)
    m.color = (.27, .30, .34, 1)
    l.new(geo.outputs["Incoming"], dot.inputs[0])
    l.new(dot.outputs["Value"], ramp.inputs[0])
    l.new(ramp.outputs[0], n["Background"].inputs[0])

    r = s.render
    s.frame_start, s.frame_end, r.fps = 1, FRAMES, 24
    r.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 16, True, 2
    r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 50
    half = 3840 / 2.39 / 2160 / 2
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, .5 - half, .5 + half
    s.view_settings.view_transform = "AgX"
    linear(co)
    linear(bpy.data.objects["MARK_tairn"])
    faces = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print("LAYOUT", count, "visible faces", faces, "stored faces", sum(len(m.polygons) for m in bpy.data.meshes))


if __name__ == "__main__":
    build()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1], compress=True)
