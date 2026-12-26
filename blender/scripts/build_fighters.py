"""Builds people at war from the approved uniforms: running, striking, shooting and fallen; and the venin they fight.

  blender -b --factory-startup --python build_fighters.py -- OUTPUT.blend [PICTURE.png]

Every person is a figure of build_crowd.py bent at hips, knees, waist, shoulders and elbows. The movement is a loop of
STEPS shapes stored in the mesh, with its own rhythm for each person, so linked copies of a whole group move by
themselves. Venin, from the books: red or purple robes, staffs, dark red veins. Everybody faces +Y.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crowd as crowd
from build_crowd import CAPE, COAT, HAIR, LEATHER, METAL, SKIN, TRIM, WOOD, Shape, cloth

STEPS, LAST = 8, 330
LOOP = {"run": 17, "fight": 34, "cast": 70, "fallen": 0, "stand": 60}   # frames for one round


def smooth(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def spin(p, pivot, x=0.0, y=0.0, z=0.0):
    """Turn a point about a pivot, in degrees. Plus x leans forward for things above the pivot."""
    q = p - pivot
    for a, axis in ((-x, "X"), (y, "Y"), (z, "Z")):
        if a:
            q = Matrix.Rotation(math.radians(a), 3, axis) @ q
    return pivot + q


def curve(keys, t):
    """Loop through (time 0..1, value) pairs."""
    t %= 1
    ks = [(keys[-1][0] - 1, keys[-1][1])] + list(keys) + [(keys[0][0] + 1, keys[0][1])]
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if a <= t <= b:
            return u + (v - u) * smooth(a, b, t)
    return keys[0][1]


def stance(act, t, own):
    """Angles for one moment. thigh and shoulder swing forward with plus; knee bends back, elbow bends up."""
    w = math.tau * t
    a = dict(lean=0, twist=0, bob=0, thigh=(0, 0), knee=(0, 0), shoulder=(0, 0), out=(6, 6), elbow=(15, 15), nod=0)
    if act == "run":
        s = math.sin(w)
        a.update(lean=17 + own * 4, twist=9 * s, bob=.05 * abs(math.cos(w)) - .05, thigh=(12 + 40 * s, 12 - 40 * s),
                 knee=(38 + 40 * math.cos(w), 38 - 40 * math.cos(w)), shoulder=(-38 * s + 6, 38 * s + 20), elbow=(78, 85), nod=-12)
    elif act == "fight":
        up = curve([(0, 15), (.30, 150), (.42, 158), (.56, 38), (.70, 25)], t)       # sword arm: raised, then a hard stroke
        a.update(lean=curve([(0, 10), (.40, -4), (.56, 27), (.75, 20)], t), twist=curve([(0, 0), (.40, -28), (.56, 30), (.75, 18)], t), bob=-.09,
                 thigh=(-24, 34), knee=(24, 40), shoulder=(up, 42), out=(18, 24), elbow=(curve([(0, 60), (.40, 82), (.56, 14), (.8, 40)], t), 88), nod=-6)
    elif act == "cast":
        a.update(lean=4 + 4 * math.sin(w), twist=10, bob=-.03, thigh=(-10, 16), knee=(8, 16), shoulder=(118 + 10 * math.sin(w), 62 + 14 * math.sin(w + 1)), out=(10, 26), elbow=(24, 22), nod=-10)
    elif act == "stand":
        a.update(lean=4 + 1.5 * math.sin(w), thigh=(-8, 12), knee=(6, 12), shoulder=(34, 20), out=(12, 8), elbow=(70, 48), bob=-.02)
    elif act == "fallen":
        a.update(lean=8, thigh=(10, 42), knee=(20, 70), shoulder=(120, 20), out=(24, 50), elbow=(30, 60))
    return a


def bend(points, parts, a, act, own):
    """Moves the points of one upright figure into the stance."""
    out = []
    hip, waist = Vector((0, 0, .93)), Vector((0, 0, 1.0))
    for p, part in zip(points, parts):
        q = p.copy()
        side = 1 if p.x > 0 else 0                                # 0 right, 1 left
        if part[:3] == "leg":
            side = 1 if part[3] == "L" else 0
            knee = Vector((p.x, -.01, .50))
            q = q.lerp(spin(q, knee, x=a["knee"][side]), smooth(.60, .42, p.z)) if p.z < .60 else q
            q = spin(q, Vector((p.x, 0, .92)), x=-a["thigh"][side])
        elif part == "skirt":
            k = smooth(1.0, .55, p.z)
            fwd = a["thigh"][side]
            fly = -10 if act == "run" else 0                      # the coat flies behind a runner
            ahead = p.y > .02
            swing = max(fwd, -4) if ahead else min(fwd, 4) + fly
            q = spin(q, Vector((p.x, 0, .95)), x=-swing * k * .92)
        else:
            if part[:3] == "arm":
                side = 1 if part[3] == "L" else 0
                sg = 1 if side else -1
                elbow, shoulder = Vector((sg * .262, -.03, 1.15)), Vector((sg * .195, -.005, 1.41))
                if p.z < 1.21:
                    q = q.lerp(spin(q, elbow, x=-a["elbow"][side]), smooth(1.21, 1.10, p.z))
                k = smooth(.13, .20, abs(p.x)) if p.z > 1.3 else 1
                q = q.lerp(spin(spin(q, shoulder, y=-sg * a["out"][side]), shoulder, x=-a["shoulder"][side]), k)
            if part == "head":
                q = spin(q, Vector((0, 0, 1.52)), x=a["nod"], z=own * 14)
            k = smooth(.95, 1.12, p.z) if part in ("", "head") else 1
            q = spin(q, waist, x=a["lean"] * k, z=a["twist"] * k)
        q.z += a["bob"]
        out.append(q)
    return out


def robe(s, rng, detail):
    """A venin: hooded robe with wide sleeves, a staff, dark veins on a pale face."""
    n = 26 if detail == 2 else 10
    f0, f1 = rng.uniform(0, 6), rng.choice((7, 8, 9))

    def ring(z, rx, ry, fold=0.0, shift=0.0, part=n):
        return [Vector((rx * math.cos(t) * (1 + fold * math.sin(f1 * t + f0 + z)), shift + ry * math.sin(t) * (1 + fold * math.sin(f1 * t + f0 + z)), z)) for t in (math.tau * k / part for k in range(part))]
    s.part = "skirt"
    s.loft([ring(*q) for q in ((.02, .27, .25, .16, -.03), (.35, .245, .22, .13, -.02), (.70, .215, .18, .08), (1.0, .175, .140, .03))], COAT, 1)
    for side in (-1, 1):
        s.part = "leg" + "RL"[side > 0]
        s.rod((side * .10, 0, .02), (side * .10, 0, .9), .06, .07, LEATHER, 1, 6)
    s.part = ""
    s.loft([ring(*q) for q in ((1.0, .186, .152, .02), (1.2, .19, .145), (1.38, .215, .145), (1.47, .16, .12), (1.52, .09, .09))], COAT, 1)
    s.loft([ring(*q) for q in ((1.0, .195, .160), (1.06, .195, .160))], TRIM, 1)
    for side in (-1, 1):
        s.part = "arm" + "RL"[side > 0]
        m, rings = 12 if detail == 2 else 6, []
        for (x, y, z), r in (((side * .165, 0, 1.435), .065), ((side * .215, -.01, 1.38), .072), ((side * .245, -.02, 1.24), .070), ((side * .262, -.03, 1.10), .085), ((side * .27, 0, .96), .125), ((side * .27, .02, .90), .150)):
            rings.append([Vector((x + r * math.cos(math.tau * k / m), y + r * math.sin(math.tau * k / m), z)) for k in range(m)])
        s.loft(rings, COAT, .9)
        s.rod((side * .27, .01, 1.0), (side * .27, .03, .80), .035, .030, SKIN, 1, 6)
    s.part = "head"
    s.loft([ring(z, a, b, 0, .012, 12 if detail == 2 else 6) for z, a, b in ((1.50, .05, .055), (1.58, .055, .07), (1.68, .070, .088), (1.76, .062, .080), (1.80, .02, .03))], SKIN, 1)
    g = [math.pi * .72 + math.pi * 1.56 * k / (n - 1) for k in range(n)]
    s.loft([[Vector((rx * math.cos(t), shift + ry * math.sin(t), z)) for t in g] for z, rx, ry, shift in ((1.44, .20, .15, 0), (1.55, .125, .13, -.01), (1.68, .115, .140, -.01), (1.78, .105, .130, -.02), (1.86, .050, .075, -.05), (1.88, .012, .02, -.08))], COAT, .85, closed=False)
    if detail == 2:
        for side in (-1, 1):
            s.rod((side * .030, .088, 1.692), (side * .031, .100, 1.692), .014, .010, TRIM, 6, 6)
            for k in range(4):
                s.rod((side * .036, .094, 1.69 + .004 * k), (side * (.058 + .004 * k), .070, 1.655 + .032 * k), .004, .002, TRIM, 2, 4)
    if rng.random() < .6:
        s.part = "armR"                                           # the staff, held upright in the raised hand
        s.rod((-.27, -.55, .84), (-.27, 1.10, .84), .016, .020, WOOD, 1, 6)
        s.rod((-.27, 1.10, .84), (-.27, 1.24, .84), .045, .01, METAL, 1, 6)


def weapon(s, act, kind, rng):
    s.part = "armR"
    if kind == "infantry" and act != "fight" and rng.random() < .35:
        s.rod((-.265, -1.0, .83), (-.265, 1.25, .83), .014, .012, WOOD, 1, 5)
        s.rod((-.265, 1.25, .83), (-.265, 1.55, .83), .030, .002, METAL, 1, 4)
    else:
        s.rod((-.265, -.03, .83), (-.265, .12, .83), .014, .014, LEATHER, 1, 5)
        s.rod((-.36, .13, .83), (-.17, .13, .83), .012, .012, METAL, 1, 4)
        s.loft([[Vector((-.265 + w * c, y, .83 + .006 * d)) for c, d in ((1, 0), (0, 1), (-1, 0), (0, -1))] for y, w in ((.13, .034), (.85, .028), (1.02, .003))], METAL, 1)
    if kind == "infantry" and rng.random() < .3:                  # round shield
        s.part = "armL"
        rings = [[Vector((.33 + dx, .05 + r * math.cos(math.tau * k / 14), 1.0 + r * math.sin(math.tau * k / 14))) for k in range(14)] for r, dx in ((.36, 0), (.35, .03), (.10, .06), (.01, .10))]
        s.loft(rings, lambda a, k: METAL if a != 1 else TRIM, 1)


def group(name, people, kits, detail):
    """people: (kind, act, x, y, turn). All in one mesh with a looping movement."""
    whole, loops, keys = Shape(), [], [[] for _ in range(STEPS)]
    for i, (kind, act, x, y, turn) in enumerate(people):
        rng = random.Random(f"{name}{i}")
        one = Shape()
        if kind == "venin":
            robe(one, rng, detail)
        else:
            crowd.figure(one, 0, 0, rng, kind, max(1, detail), spears=False)
            if act != "fallen":
                weapon(one, act, kind, rng)
        points, own, start = [Vector(p) for p in one.v], rng.uniform(-1, 1), rng.random()
        speed = rng.choice((1, 1, 2)) if act == "run" else 1
        put = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        if act == "fallen":
            put = put @ Matrix.Translation((0, 0, .17)) @ Matrix.Rotation(math.radians(rng.choice((-84, 82))), 4, "X")
        for k in range(STEPS):
            t = start + k / STEPS if act != "fallen" else 0
            if act != "fallen" or k == 0:
                shape = [put @ q for q in bend(points, one.parts, stance(act, t, own), act, own)]
            keys[k] += shape
        base = len(whole.v)
        whole.v += one.v
        whole.f += [tuple(base + v for v in f) for f in one.f]
        whole.m += one.m
        whole.tone += one.tone
    whole.v = [tuple(p) for p in keys[0]]
    me = crowd.store(name, whole, kits)
    act = people[0][1] if people[0][1] != "fallen" else "fight"
    o = bpy.data.objects.new(name, me)
    o.shape_key_add(name="rest")
    ks = []
    for k in range(1, STEPS):
        q = o.shape_key_add(name=f"step_{k}", from_mix=False)
        q.data.foreach_set("co", [c for p in keys[k] for c in p])
        q.value = 0
        ks.append((k, q))
    if any(p[1] != "fallen" for p in people):
        pace = LOOP[act]
        for f in range(-2, LAST, max(2, pace // STEPS)):
            at = f / pace % 1 * STEPS
            for k, q in ks:
                d = abs(at - k)
                q.value = max(0, 1 - min(d, STEPS - d))
                q.keyframe_insert("value", frame=f)
        for la in me.shape_keys.animation_data.action.layers:
            for bag in (b for st in la.strips for b in st.channelbags):
                for c in bag.fcurves:
                    for kp in c.keyframe_points:
                        kp.interpolation = "LINEAR"
    bpy.data.objects.remove(o)
    return me


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rest = [cloth("MAT_war_skin", (.30, .19, .14), .55, 0), cloth("MAT_war_metal", (.42, .44, .47), .28, 0), cloth("MAT_war_leather", (.018, .015, .013), .42, 0), cloth("MAT_war_wood", (.045, .030, .020), .6, 0)]
    rest[1].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
    red, slate, hair, pale, cape = cloth("MAT_war_red", (.070, .005, .007), .5, .25), cloth("MAT_war_slate", (.020, .025, .040), .52, .25), cloth("MAT_war_hair", (.026, .016, .010), .42, 0, True), cloth("MAT_war_pale", (.40, .39, .37), .55, .2), cloth("MAT_war_cape", (.009, .009, .011), .46, .25)
    kits = {"infantry": [cloth("MAT_war_navy", (.010, .017, .043), .52, .25)] + rest + [red, slate, hair, pale, cape],
            "riders": [cloth("MAT_war_black", (.012, .012, .014), .46, .25)] + rest + [cloth("MAT_war_ash", (.050, .050, .055), .5, .2), cloth("MAT_war_coal", (.020, .020, .023), .5, .25), hair, pale, cape]}
    pallid = cloth("MAT_venin_skin", (.36, .27, .25), .5, 0)
    for tag, colour in (("purple", (.026, .006, .038)), ("red", (.075, .005, .007))):
        kits[tag] = [cloth("MAT_venin_" + tag, colour, .55, .3), pallid, *rest[1:], cloth("MAT_venin_veins_" + tag, (.16, .004, .006), .4, 0), slate, hair, pale, cape]

    def scatter(rng, count, wide, deep, near):
        out = []
        for _ in range(6000):
            p = (rng.uniform(-wide, wide), rng.uniform(0, deep))
            if len(out) < count and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > near ** 2 for q in out):
                out.append(p)
        return out
    for detail, tag, n in ((2, "near", 14), (1, "middle", 44)):
        for k in range(2):
            rng = random.Random(40 * detail + k)
            wide, deep = (6, 9) if detail == 2 else (11, 15)
            for kind in ("infantry", "riders"):
                group(f"war_run_{kind}_{tag}_{k}", [(kind, "run", x, y, rng.gauss(0, 8)) for x, y in scatter(rng, n, wide, deep, 1.35)], kits[kind], detail)
                group(f"war_fight_{kind}_{tag}_{k}", [(kind, "fight", x, y, rng.gauss(0, 28)) for x, y in scatter(rng, n * 2 // 3, wide, deep, 2.0)], kits[kind], detail)
    for tag in ("purple", "red"):
        for detail, size in ((2, "near"), (1, "middle")):
            for act, n in (("cast", 5 if detail == 2 else 14), ("fight", 4 if detail == 2 else 14)):
                rng = random.Random(f"{tag}{act}{detail}")
                group(f"war_{act}_{tag}_{size}", [("venin", act, x, y, rng.gauss(0, 22)) for x, y in scatter(rng, n, 5 if detail == 2 else 11, 7 if detail == 2 else 14, 2.2)], kits[tag], detail)
    for kind, kit in (("infantry", "infantry"), ("riders", "riders"), ("venin", "purple")):
        rng = random.Random(kind)
        group(f"war_fallen_{kind}", [(kind, "fallen", x, y, rng.uniform(0, 360)) for x, y in scatter(rng, 9, 9, 12, 2.4)], kits[kit], 1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=args[0], compress=True)
    if len(args) < 2:
        return
    sc = bpy.context.scene
    for name, x, y, turn in (("war_run_riders_near_0", -4.6, 0, -78), ("war_fight_infantry_near_0", 2.2, 0, -90), ("war_fight_purple_near", 11.5, 2, 90), ("war_cast_red_near", 13.5, 3, 90), ("war_fallen_infantry", 2, -2.5, 0), ("war_run_infantry_middle_0", -9, 12, -80)):
        o = bpy.data.objects.new(name, bpy.data.meshes[name])
        o.location, o.rotation_euler.z = (x - 3, y + 2, 0), math.radians(turn)
        sc.collection.objects.link(o)
    g = bpy.data.meshes.new("ground")
    g.from_pydata([(-200, -40, 0), (200, -40, 0), (200, 300, 0), (-200, 300, 0)], [], [(0, 1, 2, 3)])
    g.materials.append(cloth("wet", (.06, .058, .055), .4, 0))
    g.attributes.new("tone", "FLOAT", "FACE").data[0].value = 1
    sc.collection.objects.link(bpy.data.objects.new("ground", g))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.location, cam.rotation_euler = 34, (.5, -12.5, 2.6), (math.radians(86), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for d, e, c, soft in (((-.6, -.7, .6), 2.6, (.85, .92, 1), 12), ((.7, .6, .4), 2.2, (1, .60, .30), 12)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, c, math.radians(soft)
        o.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
        sc.collection.objects.link(o)
    sc.world = bpy.data.worlds.new("sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.17, .20, .24, 1)
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.filepath = "CYCLES", 1600, 800, args[1]
    r.image_settings.file_format = "PNG"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 24, True, 3
    bpy.ops.render.render(write_still=True)


main()
