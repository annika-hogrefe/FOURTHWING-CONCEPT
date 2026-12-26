"""Cliffs, forested slopes and pine trees on both sides of the battlefield. Own shapes, built by script."""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import parade_ground


def pine(rng, n=9, tiers=9, burnt=False):
    """One conifer about 1 high: drooping, uneven tiers of branches."""
    b = parade_ground.Build()
    b.turned([(.022, -.05), (.014, .5), (.003, 1.0)], 1, 5)
    if burnt:
        for k in range(12):
            z, a = rng.uniform(.25, .92), rng.uniform(0, math.tau)
            r = .16 * (1.05 - z)
            i = len(b.v)
            b.v += [(0, 0, z), (0, 0, z + .018), (r * math.cos(a), r * math.sin(a), z + rng.uniform(-.02, .05))]
            b.f.append((i, i + 1, i + 2))
            b.m.append(1)
        return b
    for t in range(tiers):
        z0 = .10 + .84 * t / tiers
        r = .19 * (1 - .93 * (t / tiers) ** .9) * rng.uniform(.85, 1.12)
        i, turn = len(b.v), rng.uniform(0, 6)
        b.v.append((0, 0, z0 + .17 * (1 - .35 * t / tiers)))
        for k in range(2 * n):
            a = turn + math.pi * k / n
            q = r * (rng.uniform(.85, 1.2) if k % 2 == 0 else rng.uniform(.42, .62))
            b.v.append((q * math.cos(a), q * math.sin(a), z0 - (.035 if k % 2 == 0 else -.012) * rng.uniform(.6, 1.4)))
        b.f += [(i, i + 1 + k, i + 1 + (k + 1) % (2 * n)) for k in range(2 * n)]
        b.m += [0] * 2 * n
    return b


def rock():
    n = parade_ground.Nodes("MAT_cliff")
    geo, xyz, up = n.new("NewGeometry"), n.new("SeparateXYZ"), n.new("SeparateXYZ")
    where = geo.outputs["Position"]
    n.put(where, xyz.inputs[0])
    n.put(geo.outputs["Normal"], up.inputs[0])
    layers = n.noise(where, .10, 7, (.35, .35, 2.2))
    cracks = n.noise(where, .16, 8, (1.6, 1.6, .22))
    stone = n.mix(n.ramp(layers, .34, .68), (.020, .022, .025, 1), (.082, .085, .090, 1))
    stone = n.mix(n.ramp(cracks, .30, .48, .85, 0), stone, (.008, .009, .010, 1))
    green = n.mix(n.ramp(n.noise(where, .35, 5), .35, .65), (.010, .015, .009, 1), (.030, .035, .020, 1))
    n.put(n.mix(n.ramp(n.maths("ADD", up.outputs[2], n.maths("MULTIPLY", n.maths("SUBTRACT", cracks, .5), .5)), .62, .80), stone, green), n.b.inputs["Base Color"])
    n.b.inputs["Roughness"].default_value, n.b.inputs["Specular IOR Level"].default_value = .62, .25
    bump = n.new("Bump")
    bump.inputs["Distance"].default_value = 3.5
    n.put(n.maths("ADD", cracks, n.maths("MULTIPLY", layers, .7)), bump.inputs["Height"])
    n.put(bump.outputs[0], n.b.inputs["Normal"])
    return n.mat


def build(s, frame, floor, inner, y0, y1, high, mist, forest=None, trees=1500, step=5, wide=330, since=None, seed=3):
    """floor(y): height of the field. inner(y): half width of the open field. forest: y where a wooded slope closes the far end."""
    rng = random.Random(seed)
    coll = bpy.data.collections.new("ENV_mountain_valley")
    s.collection.children.link(coll)
    made = []

    def height(x, y):
        side = 1 if x > 0 else -1
        wob = 26 * noise.noise(Vector((y / 85, side * 7.3, seed))) + 9 * noise.noise(Vector((y / 23, side * 3.1, seed)))
        d = abs(x) - inner(y) - wob
        h = floor(y)
        if d > 0:
            top = high * (.75 + .55 * noise.noise(Vector((x / 190, y / 150, seed + 5))))
            wall = 1 - math.exp(-(d / 15) ** 1.7)                 # steep face, then a slope with ledges
            ledge = .5 + .5 * math.sin(d / 9 + 5 * noise.noise(Vector((x / 40, y / 40, 1))))
            h += top * (.50 * wall + .10 * wall * ledge) + max(0, d - 20) * .42 + min(d, 14) * .35 * (1 + noise.noise(Vector((x / 9, y / 9, 4))))
            h += min(1, d / 20) * (16 * noise.fractal(Vector((x / 48, y / 48, seed)), 1.0, 2.1, 5) + 5 * abs(noise.noise(Vector((x / 11, y / 11, 9)))))
        if forest and y > forest and abs(x) > 9:                  # wooded slope below the college, with the road cut through it
            k = min(1, (y - forest) / 130)
            h += k * k * (3 - 2 * k) * 17 * min(1, (abs(x) - 9) / 34) * (1 + .8 * noise.noise(Vector((x / 45, y / 45, 2))))
        return h
    v, f, grid = [], [], {}
    for side in (-1, 1):
        rows = int((y1 - y0) / step)
        cols = int(wide / step)
        base = len(v)
        for j in range(rows + 1):
            y = y0 + j * step
            start = max(8.0, inner(y) - 45) if not (forest and y > forest - 10) else 8.0
            for i in range(cols + 1):
                x = side * (start + (inner(y) + wide - start) * (i / cols) ** 1.25)
                jx, jy = (0, 0) if i == 0 else (rng.uniform(-.2, .2) * step, rng.uniform(-.2, .2) * step)
                h = height(x + jx, y + jy)
                v.append((x + jx, y + jy, h - (.12 if h - floor(y) < .05 else 0)))
        w = cols + 1
        for j in range(rows):
            for i in range(cols):
                q = (base + j * w + i, base + j * w + i + 1, base + (j + 1) * w + i + 1, base + (j + 1) * w + i)
                f.append(q if side > 0 else q[::-1])
    me = bpy.data.meshes.new("ENV_cliffs")
    me.from_pydata(v, [], f)
    stone = rock()
    mist(stone)
    me.materials.append(stone)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    o = bpy.data.objects.new("ENV_cliffs", me)
    o.matrix_world = frame
    coll.objects.link(o)
    made.append(o)
    needle, bark = parade_ground.plain("MAT_pine", (.012, .020, .013), .7), parade_ground.plain("MAT_bark", (.020, .015, .011), .8)
    mist(needle)
    mist(bark)
    kinds = [pine(rng).mesh(f"ENV_pine_{k}", [needle, bark]) for k in range(5)] + [pine(rng, burnt=True).mesh("ENV_pine_burnt", [needle, bark])]
    count = tries = 0
    while count < trees and tries < trees * 14:
        tries += 1
        y = y0 + (y1 - y0) * rng.random() ** 1.2
        side = rng.choice((-1, 1))
        if forest and y > forest and rng.random() < .75:
            x = side * rng.uniform(15, inner(y) + 60)
        else:
            x = side * (inner(y) + rng.uniform(-14, 60 if rng.random() < .6 else wide * .8))
        h = height(x, y)
        slope = math.hypot(height(x + 3, y) - h, height(x, y + 3) - h) / 3
        if slope > 1.05 or noise.noise(Vector((x / 38, y / 38, 6))) < -.18:
            continue
        o = bpy.data.objects.new("ENV_pine", kinds[5] if rng.random() < .07 else rng.choice(kinds[:5]))
        big = rng.uniform(10, 21)
        o.matrix_world = frame @ Matrix.LocRotScale((x, y, h - .5), Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rng.gauss(0, .035), 3, "X"), (big * rng.uniform(.9, 1.35), big * rng.uniform(.9, 1.35), big))
        coll.objects.link(o)
        made.append(o)
        count += 1
    if since:
        for o in made:
            for fr, h in ((1, True), (since, False)):
                o.hide_render = h
                o.keyframe_insert("hide_render", frame=fr)
    print("VALLEY", len(f), "faces", count, "trees")
    return height
