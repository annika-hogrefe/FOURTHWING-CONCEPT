"""Paints Basgiath War College as one flat picture (a matte painting) for the far background.

  blender -b --factory-startup --python build_basgiath_matte.py -- OUTPUT.png [PERCENT] [SAMPLES]

A rough model is built here, rendered once with a see-through sky, and thrown away. The film only uses the picture.
From the books: the main college cut into the side of Basgiath Mountain, tall battlements round a high keep, a turret
on each corner and one of them with the bells; across a ravine and higher up the Riders Quadrant on massive footings,
with a rounded academic wing, a rotunda, the dorms over the cliff and a turret whose fire never goes out; between them
the parapet, a thin stone bridge. Own design; the fan pictures were only used for the mood.
Units are metres. The picture covers x -800..800 and z -20..513.3.
"""
import math
import random
import sys

import bpy
from mathutils import Vector, noise

WIDE, LOW = 1600, -20
rng = random.Random(4)
V, F, M = [], [], []
STONE, SLATE, DARK, LIT, FIRE = range(5)


def add(v, f, m):
    i = len(V)
    V.extend(v)
    F.extend(tuple(i + k for k in q) for q in f)
    M.extend([m] * len(f))


def prism(x, y, z, ring, h, m=STONE, top=1.0):
    """ring: outline points round (x, y); top: how much of it is left at the top."""
    n = len(ring)
    v = [(x + a, y + b, z) for a, b in ring] + [(x + a * top, y + b * top, z + h) for a, b in ring]
    add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], m)


def box(x, y, z, w, d, h, m=STONE, top=1.0):
    prism(x, y, z, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h, m, top)


def circle(r, n=16):
    return [(r * math.cos(2 * math.pi * i / n + .2), r * math.sin(2 * math.pi * i / n + .2)) for i in range(n)]


def teeth(points, z, size=2.2, high=2.6):
    """Battlements along a line."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / (size * 1.9)))
        for i in range(n):
            t = (i + .5) / n
            box(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z, size, size, high)


def windows(x, y, z, w, h, columns, rows, tall=3.6, wide=1.2, lit=.10):
    """Narrow openings on a wall that faces us at depth y."""
    for c in range(columns):
        for r in range(rows):
            a, b = x + (c + .5 - columns / 2) * w / columns, z + (r + .4) * h / rows
            m = LIT if rng.random() < lit else DARK
            wide *= rng.uniform(.9, 1.05)
            add([(a - wide / 2, y - .25, b), (a + wide / 2, y - .25, b), (a + wide / 2, y - .25, b + tall * .75), (a, y - .25, b + tall), (a - wide / 2, y - .25, b + tall * .75)], [(0, 1, 2, 3, 4)], m)


def tower(x, y, z, r, h, roof=0, n=16, lit=.12):
    """Round tower: a wider crown with battlements, or a pointed roof of the given height."""
    prism(x, y, z, circle(r * 1.10, n), h * .12, top=.92)
    prism(x, y, z, circle(r, n), h)
    prism(x, y, z + h - r * .55, circle(r * 1.0, n), r * .4, top=1.16)
    prism(x, y, z + h - r * .15, circle(r * 1.16, n), r * .45)
    crown = z + h + r * .3
    if roof:
        prism(x, y, crown, circle(r * 1.22, n), roof, SLATE, .02)
    else:
        ring = [(x + a, y + b) for a, b in circle(r * 1.06, n)]
        teeth(ring + ring[:1], crown, max(1.3, r * .2), max(1.6, r * .24))
    for k in range(int(h / 13)):
        windows(x + rng.uniform(-.25, .25) * r, y - r, z + h * .2 + k * 12, 1, 5, 1, 1, 3.4, 1.1, lit)


def spire(x, y, z, w, h, point):
    """Square gothic tower: corner ribs, tall openings, four small points round a high one."""
    box(x, y, z, w, w, h)
    for a in (-1, 1):
        for b in (-1, 1):
            box(x + a * w / 2, y + b * w / 2, z, w * .22, w * .22, h + w * .25)
            box(x + a * w / 2, y + b * w / 2, z + h + w * .25, w * .24, w * .24, w * 1.0, SLATE, .03)
    box(x, y, z + h * .62, w * 1.09, w * 1.09, 1.4)
    box(x, y, z + h, w * .86, w * .86, point, SLATE, .02)
    windows(x, y - w / 2, z + h * .66, w * .7, h * .3, 2, 1, h * .20, w * .10, .5)
    windows(x, y - w / 2, z + h * .1, w * .6, h * .5, 2, 3, 5, 1.2)


def hall(x, y, z, w, d, h, roof, bays, rows=2, lit=.12):
    """Long building with buttresses and a pitched roof."""
    box(x, y, z, w, d, h)
    i = len(V)
    e = d / 2 + 1.2
    V.extend([(x - w / 2, y - e, z + h), (x + w / 2, y - e, z + h), (x + w / 2, y + e, z + h), (x - w / 2, y + e, z + h), (x - w / 2, y, z + h + roof), (x + w / 2, y, z + h + roof)])
    F.extend([(i, i + 1, i + 5, i + 4), (i + 2, i + 3, i + 4, i + 5), (i, i + 4, i + 3), (i + 1, i + 2, i + 5)])
    M.extend([SLATE, SLATE, STONE, STONE])
    for k in range(bays + 1):
        a = x - w / 2 + k * w / bays
        box(a, y - d / 2 - 1.2, z, 1.8, 3, h * .92, top=.8)
        box(a, y - d / 2 - 1.2, z + h * .92, 1.5, 1.5, 7, SLATE, .05)
    windows(x, y - d / 2 - .4, z + h * .08, w, h * .86, bays * 2, rows, h * .46 / rows, 1.7, lit)


def wall(x0, y0, x1, y1, z, h, thick=5):
    a = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(a) * thick / 2, math.cos(a) * thick / 2
    prism(0, 0, z, [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], h)
    teeth([(x0 - nx * .7, y0 - ny * .7), (x1 - nx * .7, y1 - ny * .7)], z + h)


def college():
    z, l, r, f, b = 56, -262, 10, 34, 130
    for q in ((l, f, r, f), (l, b, r, b), (l, f, l, b), (r, f, r, b)):
        wall(*q, z - 26, 56)
    for k in range(17):                                           # sloping ribs under the wall
        box(l + 8 + k * (r - l - 16) / 16, f - 4, z - 34, 3.4, 9, 42, top=.55)
    windows((l + r) / 2, f - 2.5, z + 8, r - l - 40, 16, 26, 1, 4, 1.1, .16)
    for a, c in ((r, f), (l, b), (r, b)):
        tower(a, c, z - 30, 12.5, 78)
    tower(l + 68, f - 2, z - 30, 9.5, 68)
    tower(r - 72, f - 2, z - 30, 9.5, 68)
    # The gate between them
    box((l + r) / 2, f - 4, z - 26, 40, 12, 66)
    teeth([((l + r) / 2 - 19, f - 9), ((l + r) / 2 + 19, f - 9)], z + 40)
    add([((l + r) / 2 + a, f - 10.3, z - 26 + c) for a, c in ((-8, 0), (8, 0), (8, 17), (4, 24), (0, 27), (-4, 24), (-8, 17))], [tuple(range(7))], DARK)
    # The corner with the bells
    prism(l, f, z - 30, circle(13.5), 84)
    box(l, f, z + 54, 21, 21, 4)
    for a in (-1, 1):
        for c in (-1, 1):
            box(l + a * 8.5, f + c * 8.5, z + 58, 4, 4, 17)
    prism(l, f, z + 63, circle(4.2), 8, DARK, .55)
    box(l, f, z + 75, 23, 23, 3)
    box(l, f, z + 78, 22, 22, 34, SLATE, .02)
    # The high keep
    box(-126, 92, z, 104, 46, 62)
    hall(-126, 84, z + 20, 100, 50, 62, 24, 9, 2, .2)
    hall(-212, 98, z, 74, 36, 48, 18, 7, 2)
    hall(-40, 98, z, 74, 36, 52, 19, 7, 2)
    for a, c, w, h, p in ((-176, 66, 17, 104, 40), (-76, 66, 17, 104, 40), (-126, 104, 22, 128, 54), (-154, 112, 12, 112, 34), (-98, 112, 12, 114, 34)):
        spire(a, c, z, w, h, p)
    for a, c, q, h, p in ((-232, 74, 7, 66, 26), (-196, 70, 6, 58, 22), (-56, 72, 6, 62, 24), (-20, 76, 7.5, 74, 28), (-142, 60, 5, 78, 20), (-110, 60, 5, 78, 20), (-250, 112, 8, 78, 0), (-8, 116, 8, 84, 0)):
        tower(a, c, z, q, h, p, 12)


def citadel():
    z, cx, cy = 118, 176, 62
    for k in range(13):                                           # massive footings up the mountain
        a = math.pi * (1.02 + .96 * k / 12)
        box(cx + 58 * math.cos(a), cy + 46 * math.sin(a), z - 66, 9, 11, 72, top=.62)
    ring = [(cx + 54 * math.cos(math.pi * (1 + k / 18)), cy + 42 * math.sin(math.pi * (1 + k / 18))) for k in range(19)]
    prism(0, 0, z - 40, ring + [(cx + 54, cy + 60), (cx - 54, cy + 60)], 41)
    for p, q in zip(ring, ring[1:]):
        wall(*p, *q, z, 13, 6)
    # Academic wing with its rounded end; the fire burns in the highest turret
    prism(cx - 40, cy + 22, z, circle(23, 24), 50)
    for k in range(4):
        prism(cx - 40, cy + 22, z + 12.4 * (k + 1) - 1, circle(23.7, 24), 1)
        for j in range(9):
            a = math.pi * (1.1 + .8 * j / 8)
            windows(cx - 40 + 23.4 * math.cos(a), cy + 22 + 23.4 * math.sin(a), z + 12.4 * k + 2, 1, 8, 1, 1, 5.5, 1.5, .25)
    c = [(cx - 40 + x, cy + 22 + y) for x, y in circle(22.5, 24)]
    teeth(c + c[:1], z + 50, 2, 2.4)
    tower(cx - 48, cy + 34, z, 9.5, 88)
    prism(cx - 48, cy + 34, z + 91, circle(3.6), 1.5, DARK)
    prism(cx - 48, cy + 34, z + 92, circle(3.4, 9), 8, FIRE, .15)
    # Rotunda
    prism(cx + 4, cy + 36, z, circle(21, 24), 38)
    prism(cx + 4, cy + 36, z + 38, circle(22.5, 24), 3)
    for k in range(6):
        a0, a1 = k * math.pi / 12, (k + 1) * math.pi / 12
        prism(cx + 4, cy + 36, z + 41 + 17 * math.sin(a0), circle(21 * math.cos(a0), 24), 17 * (math.sin(a1) - math.sin(a0)), SLATE, max(.02, math.cos(a1) / math.cos(a0)))
    prism(cx + 4, cy + 36, z + 57, circle(3, 8), 7)
    prism(cx + 4, cy + 36, z + 64, circle(3.6, 8), 12, SLATE, .02)
    for j in range(9):
        a = math.pi * (1.1 + .8 * j / 8)
        windows(cx + 4 + 21.4 * math.cos(a), cy + 36 + 21.4 * math.sin(a), z + 8, 1, 24, 1, 1, 20, 2, .3)
    # The dorms tower over the cliff
    box(cx + 74, cy + 14, z - 74, 76, 44, 80, top=.95)
    hall(cx + 74, cy + 14, z, 74, 40, 62, 20, 8, 5, .22)
    hall(cx + 98, cy + 26, z, 46, 34, 78, 20, 5, 6, .18)
    for a, c, q, h, p in ((cx + 36, cy - 4, 8, 82, 30), (cx + 112, cy - 4, 9, 92, 0), (cx + 74, cy - 6, 5.5, 80, 22), (cx + 122, cy + 40, 7, 104, 30), (cx + 24, cy + 62, 7, 78, 26)):
        tower(a, c, z - 20 if a > cx + 30 else z, q, h + 20, p, 12)


def bridges():
    a, b = Vector((14, 34, 105)), Vector((123, 52, 129))            # the parapet: thin, bare, rising to the citadel
    n = 20
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        sag = [1.6 + 7 * (2 * k / n - 1) ** 4 for k in (i, i + 1)]
        add([(p.x, p.y - 1, p.z), (q.x, q.y - 1, q.z), (q.x, q.y + 1, q.z), (p.x, p.y + 1, p.z), (p.x, p.y - 1, p.z - sag[0]), (q.x, q.y - 1, q.z - sag[1]), (q.x, q.y + 1, q.z - sag[1]), (p.x, p.y + 1, p.z - sag[0])],
            [(0, 1, 2, 3), (4, 5, 1, 0), (7, 6, 5, 4), (3, 2, 6, 7)], STONE)
    box(68, 88, 58, 128, 8, 9)                                    # the covered bridge below
    box(68, 88, 67, 128, 9, 5, SLATE, .9)
    windows(68, 84, 60, 118, 7, 12, 1, 3.4, 1.2, .4)
    for x in (20, 116):
        box(x, 88, 28, 10, 8, 31, top=1.4)


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ground(x, y):
    p = Vector((x / 95, y / 95, 3.1))
    rough = noise.fractal(p * 2.2, 1, 2.1, 6)
    ridge = noise.ridged_multi_fractal(p * .75, 1, 2.1, 6, 1, 2) / 2.2
    edge = 13 * noise.fractal(Vector((x / 38, 7, 0)), 1, 2, 4)
    level = 26 + 30 * smooth(-420, -280, x) - 6 * smooth(20, 34, x)                             # the college stands here
    level += (118 - 50) * smooth(100, 122, x) - 60 * smooth(310, 430, x) - 30 * smooth(430, 700, x)     # and the citadel here
    level -= 26 * smooth(-420, -640, x) if x < -420 else 0
    cliff = smooth(-16 + edge, 26 + edge, y)
    slope = .22 * smooth(-150, 10, y)
    flat = (smooth(-285, -262, x) * smooth(34, 12, x) + smooth(112, 124, x) * smooth(312, 296, x)) * smooth(172, 130, y) * smooth(18, 30, y)
    h = level * (slope + (1 - slope) * cliff) + (20 * rough + 26 * (ridge - .5)) * (.25 + .75 * smooth(-150, 30, y)) * (1 - flat)
    gorge = smooth(26, 40, x + edge * .5) * smooth(112, 98, x + edge * .5) * smooth(420, 180, y)
    h = h * (1 - .93 * gorge)
    # Basgiath Mountain behind, and the southern ridgeline
    back = smooth(120, 640, y)
    peak = 420 * math.exp(-(((x + 150) / 330) ** 2)) + 250 * math.exp(-(((x - 420) / 260) ** 2)) + 200 * math.exp(-(((x + 640) / 210) ** 2)) + 40
    h += back * peak * (.66 + .42 * ridge) + 30 * rough * back
    return h * smooth(-170, -60, y) - 3


def mountain():
    xs = [-830 + 4 * i for i in range(416)]
    ys = [-170 + 6 * i for i in range(22)] + [-36 + 2.2 * i for i in range(45)] + [64 + 7 * i for i in range(90)]
    v = [(x + 2.5 * noise.noise(Vector((x / 9, y / 9, 0))), y, ground(x, y)) for y in ys for x in xs]
    n = len(xs)
    me = bpy.data.meshes.new("rock")
    me.from_pydata(v, [], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)])
    return me


def hazy(name, make):
    """A material that fades into the mist with depth, and near the valley floor. Colours match the film's grey mist."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    surface = make(n, l)
    geo, xyz, far, low, wisp, bend, both, mist, mix = (n.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeMixShader"))
    far.inputs[1].default_value, far.inputs[2].default_value, far.inputs[3].default_value, far.inputs[4].default_value = 40, 560, .10, .90
    low.interpolation_type = "SMOOTHSTEP"
    low.inputs[1].default_value, low.inputs[2].default_value, low.inputs[3].default_value, low.inputs[4].default_value = 40, -12, 0, .97
    wisp.inputs["Scale"].default_value, wisp.inputs["Detail"].default_value = .011, 5
    bend.operation, bend.inputs[1].default_value, bend.inputs[2].default_value = "MULTIPLY_ADD", -90, 44
    lift = n.new("ShaderNodeMath")
    both.operation, mist.inputs[0].default_value = "MAXIMUM", (.36, .40, .44, 1)
    l.new(geo.outputs["Position"], xyz.inputs[0])
    l.new(geo.outputs["Position"], wisp.inputs["Vector"])
    l.new(xyz.outputs["Y"], far.inputs[0])
    l.new(wisp.outputs[0], bend.inputs[0])
    l.new(bend.outputs[0], lift.inputs[0])
    l.new(xyz.outputs["Z"], lift.inputs[1])
    l.new(lift.outputs[0], low.inputs[0])
    l.new(far.outputs[0], both.inputs[0])
    l.new(low.outputs[0], both.inputs[1])
    l.new(both.outputs[0], mix.inputs[0])
    l.new(surface, mix.inputs[1])
    l.new(mist.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs[0])
    return m


def rock(dark, light, scale, bump, streak=1.0):
    def make(n, l):
        geo, size, tex, ramp, b, up = (n.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBsdfDiffuse", "ShaderNodeBump"))
        size.operation, size.inputs[1].default_value = "MULTIPLY", (1, 1, streak)
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, 9
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .34, .68
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
        up.inputs["Distance"].default_value = bump
        l.new(geo.outputs["Position"], size.inputs[0])
        l.new(size.outputs[0], tex.inputs["Vector"])
        l.new(tex.outputs[0], ramp.inputs[0])
        l.new(ramp.outputs[0], b.inputs[0])
        l.new(tex.outputs[0], up.inputs["Height"])
        l.new(up.outputs[0], b.inputs["Normal"])
        return b.outputs[0]
    return make


def glow(colour, power):
    def make(n, l):
        e = n.new("ShaderNodeEmission")
        e.inputs[0].default_value, e.inputs[1].default_value = (*colour, 1), power
        return e.outputs[0]
    return make


def main():
    out, percent, samples = (sys.argv[sys.argv.index("--") + 1:] + ["100", "24"])[:3] if len(sys.argv) - sys.argv.index("--") < 4 else sys.argv[sys.argv.index("--") + 1:][:3]
    s = bpy.context.scene
    for o in list(s.objects):
        bpy.data.objects.remove(o)
    college()
    citadel()
    bridges()
    me = bpy.data.meshes.new("college")
    me.from_pydata(V, [], F)
    for m in (hazy("stone", rock((.034, .034, .037), (.130, .126, .120), .10, 1.2, .28)), hazy("slate", rock((.016, .019, .024), (.045, .050, .058), .2, .5)),
              hazy("dark", glow((.012, .013, .016), 1)), hazy("lit", glow((1, .55, .22), .62)), hazy("fire", glow((1, .42, .10), 2.6))):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", M)
    stone = mountain()
    stone.materials.append(hazy("rock", rock((.022, .025, .024), (.115, .115, .108), .045, 7, .45)))
    for name, d in (("college", me), ("rock", stone)):
        s.collection.objects.link(bpy.data.objects.new(name, d))
    cam = bpy.data.cameras.new("painter")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", WIDE, 5000
    c = bpy.data.objects.new("painter", cam)
    c.location, c.rotation_euler = (0, -1000, LOW + WIDE / 6), (math.pi / 2, 0, 0)
    s.collection.objects.link(c)
    s.camera = c
    for angle, power, colour in (((-.75, .10, .55), 3.4, (1, .95, .88)), ((.9, -.4, .5), .7, (.75, .86, 1))):
        d = bpy.data.lights.new("sun", "SUN")
        d.energy, d.angle, d.color = power, math.radians(9), colour
        o = bpy.data.objects.new("sun", d)
        o.rotation_euler = Vector(angle).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
    s.world = bpy.data.worlds.new("sky")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.42, .48, .56, 1)
    r = s.render
    r.engine, r.film_transparent = "CYCLES", True
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.diffuse_bounces = int(samples), True, 2, 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = 6144, 2048, int(percent)
    s.view_settings.view_transform = "Standard"
    r.image_settings.file_format, r.image_settings.color_mode, r.filepath = "PNG", "RGBA", out
    print("MATTE faces", len(F), len(stone.polygons))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
