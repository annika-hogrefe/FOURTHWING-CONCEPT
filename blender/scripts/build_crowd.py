"""Builds the soldiers, officers and riders of the gathering in uniform, in three levels of detail.

  blender -b --factory-startup --python build_crowd.py -- OUTPUT.blend [PICTURE.png]

Own designs. Infantry: long belted navy coat with dark red collar, cuffs and edges. Officers, at a front corner of each
infantry block: pale tunic, silver epaulettes, black cape over one shoulder. Riders: the coat in black, two swords.
Colours from Fourth Wing: navy for the infantry, black for the riders. Everyone faces +Y, away from the camera.
The blocks have the size of the grey blocks they replace: 16 wide, 10 deep, 1.5 m apart, first row at y = 0.
"""
import math
import random
import sys

import bpy
from mathutils import Vector, noise

COAT, SKIN, METAL, LEATHER, WOOD, TRIM, PANEL, HAIR, TUNIC, CAPE = range(10)


class Shape:
    def __init__(self):
        self.v, self.f, self.m, self.tone = [], [], [], []
        self.part, self.parts = "", []                            # which limb each point belongs to

    def loft(self, rings, mat, tone, closed=True, cap=False):
        n, i = len(rings[0]), len(self.v)
        for r in rings:
            self.v += r
            self.parts += [self.part] * len(r)
        for a in range(len(rings) - 1):
            for k in range(n if closed else n - 1):
                q = (k + 1) % n
                self.face((i + a * n + k, i + a * n + q, i + (a + 1) * n + q, i + (a + 1) * n + k), mat(a, k) if callable(mat) else mat, tone)
        if cap:
            self.face(tuple(i + (len(rings) - 1) * n + k for k in range(n)), mat(len(rings) - 2, 0) if callable(mat) else mat, tone)

    def face(self, f, mat, tone):
        self.f.append(f)
        self.m.append(mat)
        self.tone.append(tone)

    def rod(self, a, b, r0, r1, mat, tone, n=5):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        x = d.orthogonal().normalized()
        y = d.cross(x)
        self.loft([[tuple(p + (x * math.cos(t) + y * math.sin(t)) * r) for t in (2 * math.pi * k / n for k in range(n))] for p, r in ((a, r0), (b, r1))], mat, tone, cap=True)


def figure(s, x, y, rng, kind, detail, spears=True):
    """detail 2 = close to the camera, 1 = middle, 0 = far."""
    officer, rider = kind == "officer", kind == "riders"
    h, tone = rng.uniform(.94, 1.06), rng.uniform(.8, 1.2)
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))
    folds, phase = rng.choice((4, 5, 6)), rng.uniform(0, 6.28)
    sway, broad, turn, nod = rng.uniform(-.015, .015), rng.uniform(.90, 1.08), rng.gauss(0, .07), rng.uniform(-.01, .03)
    main, edge = TUNIC if officer else COAT, METAL if officer else TRIM
    shade = .85 if officer else tone

    def place(a, b, z):
        c, d = math.cos(turn), math.sin(turn)
        return (x + a * c - b * d + sway * z, y + a * d + b * c, z * h)

    def ring(z, rx, ry, angles, fold=0.0, shift=0.0):
        """angles run anticlockwise; a quarter turn is the front."""
        out = []
        for t in angles:
            c, d = math.cos(t), math.sin(t)
            q = 1 + fold * (math.sin(folds * t + phase) + .4 * math.sin((2 * folds + 1) * t + 2 * phase))
            if detail == 2 and fold:
                q += fold * 1.8 * noise.noise(seed + Vector((c * 2.4, d * 2.4, z * .8)))
            out.append(place(rx * broad * q * c, shift + ry * q * d, z))
        return out

    def tube(points, mat, tone, n):
        rings = []
        for j, (p, q) in enumerate(points):
            d = (Vector(points[min(j + 1, len(points) - 1)][0]) - Vector(points[max(j - 1, 0)][0])).normalized()
            a = Vector((0, 1, 0)).cross(d).normalized()
            b = d.cross(a)
            rings.append([place(*(Vector(p) + (a * math.cos(t) + b * math.sin(t)) * q)) for t in (2 * math.pi * k / n for k in range(n))])
        s.loft(rings, mat, tone, cap=True)
    round_ = lambda n: [2 * math.pi * k / n for k in range(n)]
    hair = rng.choice((.45, .6, .8, 1.0, 1.0, 1.6, 2.6, 4.5))
    if detail == 0:
        a = round_(6)
        s.loft([ring(z, p, q, a) for z, p, q in ((.40, .27, .21), (1.0, .165, .13), (1.38, .24, .14), (1.50, .10, .09))], main, shade)
        s.loft([ring(1.47, .11, .10, a), ring(1.57, .12, .11, a)], edge, 1)
        s.loft([ring(1.55, .06, .06, a), ring(1.68, .085, .10, a), ring(1.80, .05, .06, a)], HAIR, hair, cap=True)
        s.loft([ring(.02, .15, .10, a[::2]), ring(.42, .16, .10, a[::2])], LEATHER, 1)
        if officer:
            s.loft([ring(.35, .30, .24, [2.0, 2.8, 3.6, 4.5]), ring(1.46, .22, .15, [2.0, 2.8, 3.6, 4.5])], CAPE, 1, closed=False)
        elif not rider and rng.random() < .22:
            s.rod(place(.36, .10, 1.2), place(.36, .12, 2.75), .02, .012, WOOD, 1, 3)
        return
    fine = detail == 2
    # Tall boots
    for side in (-1, 1):
        s.part = "leg" + "RL"[side > 0]
        tube([((side * .10, 0, .04), .055), ((side * .10, -.005, .12), .050), ((side * .105, -.01, .36), .068), ((side * .105, 0, .56), .078)], LEATHER, 1.2, 10 if fine else 5)
        s.rod(place(side * .10, -.06, .045), place(side * .125, .19, .035), .052, .036, LEATHER, 1.2, 7 if fine else 4)
    s.part = "skirt"
    # Coat skirt in two halves, open at the front and with a vent at the back; the edges carry the trim
    hem, top = (.62, 1.02) if officer else (.34, 1.02)
    levels = [hem, hem + .022] + [hem + (top - hem) * q for q in (.3, .55, .8, 1)] if fine else [hem, hem + .03, top]
    flare = .235 if officer else .285
    for half in (0, 1):
        rings = []
        for z in levels:
            low = (top - z) / (top - hem)
            front, back = .05 + .16 * low, .01 + .13 * max(0, low - .2)
            a0, a1 = (math.pi / 2 + front, 1.5 * math.pi - back) if half else (-math.pi / 2 + back, math.pi / 2 - front)
            m = 13 if fine else 5
            b = .055 / (.8 + low)
            angles = [a0] + [a0 + b + (a1 - a0 - 2 * b) * k / (m - 1) for k in range(m)] + [a1]
            rings.append(ring(z, .160 + (flare - .160) * low ** .8, .122 + (flare * .78 - .122) * low ** .8, angles, .055 * low))
        last = len(rings[0]) - 2
        s.loft(rings, lambda a, k, last=last: edge if k in (0, last) or a == 0 else main, shade, closed=False)
    s.part = ""
    # Upper body with a lighter double-breasted front
    n = 32 if fine else 12
    a = [t + math.pi / n for t in round_(n)]
    trunk = [(1.00, .158, .120), (1.10, .160, .122), (1.22, .182, .136), (1.34, .203, .138), (1.42, .198, .126), (1.475, .150, .102), (1.51, .085, .080)]
    trunk = trunk if fine else trunk[::2]

    def chest(_, k):
        away = abs(a[k] + math.pi / n - math.pi / 2)
        return main if away > .74 or officer and away < .55 else (edge if away > .55 else PANEL)
    s.loft([ring(z, p, q, a, .012) for z, p, q in trunk], chest, shade)
    s.loft([ring(z, p, q, a) for z, p, q in ((.995, .170, .132), (1.00, .176, .138), (1.065, .172, .134), (1.07, .162, .125))], LEATHER, 1.2)
    # Standing collar that opens at the front and folds over
    m = 20 if fine else 8
    c = [math.pi / 2 + .38 + (2 * math.pi - .76) * k / (m - 1) for k in range(m)]
    s.loft([ring(1.485, .092, .086, c), ring(1.60, .108, .108, c, 0, -.012), ring(1.605, .118, .118, c, 0, -.014), ring(1.525, .150, .130, c, 0, -.010)], CAPE if officer else edge, 1, closed=False)
    # Arms: sleeve with a stripe on the outside, wide cuff, glove
    bend = rng.uniform(-.01, .03)
    for side in (-1, 1):
        s.part = "arm" + "RL"[side > 0]
        ribs = 12 if fine else 6
        out = 0 if side > 0 else ribs // 2
        arm = [((side * .165, -.005, 1.435), .060), ((side * .205, -.01, 1.40), .066), ((side * .235, -.02, 1.28), .058), ((side * .262, -.03, 1.13), .050), ((side * .272, .02 + bend, .98), .043), ((side * .272, .045 + bend, .90), .038)]
        tube(arm if fine else arm[::2] + arm[-1:], main, shade, ribs)
        if fine:                                                  # stripe, a hand's breadth down the outside
            strip = []
            for q, rr in arm[1:5]:
                q = Vector(q) + Vector((side * (rr + .003), 0, 0))
                strip.append([place(q.x, q.y - .013 * side, q.z), place(q.x, q.y + .013 * side, q.z)])
            s.loft(strip[::-1], edge, 1, closed=False)
        tube([((side * .272, .045 + bend, .90), .045), ((side * .272, .040 + bend, .925), .052), ((side * .270, .012 + bend, 1.035), .068), ((side * .270, .012 + bend, 1.04), .052)], CAPE if officer else edge, 1, 12 if fine else 6)
        tube([((side * .272, .045 + bend, .91), .030), ((side * .270, .055 + bend, .86), .040), ((side * .262, .062 + bend, .80), .030), ((side * .258, .065 + bend, .765), .012)], LEATHER, 2.2, 8 if fine else 4)
    s.part = "head"
    # Neck and head
    s.loft([ring(z, p, q, round_(10 if fine else 6)) for z, p, q in ((1.48, .058, .060), (1.60, .056, .060))], SKIN, 1)
    n = 16 if fine else 8
    skull = [(1.555, .030, .040, .050), (1.585, .056, .066, .028), (1.63, .068, .084, .012), (1.69, .076, .094, .004), (1.74, .074, .092, 0), (1.78, .058, .074, -.004), (1.805, .026, .034, -.006)]
    s.loft([ring(z, p, q, round_(n), 0, sh + nod) for z, p, q, sh in (skull if fine else skull[::2])], SKIN, 1, cap=True)
    if fine:
        s.rod(place(0, .092 + nod, 1.70), place(0, .118 + nod, 1.655), .008, .015, SKIN, 1, 5)
        s.rod(place(-.020, .088 + nod, 1.627), place(.020, .088 + nod, 1.627), .006, .006, TRIM if not rider else SKIN, .6, 4)      # mouth
        for side in (-1, 1):
            s.rod(place(side * .030, .078 + nod, 1.692), place(side * .031, .089 + nod, 1.692), .013, .009, LEATHER, .6, 6)       # eyes under the brows
            s.rod(place(side * .014, .092 + nod, 1.709), place(side * .048, .082 + nod, 1.712), .005, .004, HAIR, hair, 4)
            s.rod(place(side * .070, -.005 + nod, 1.66), place(side * .085, -.015 + nod, 1.70), .012, .016, SKIN, 1, 5)
    style = rng.choice(("short", "short", "crop", "bun", "tail", "bob"))
    g = [math.pi * .80 + math.pi * 1.40 * k / (n - 1) for k in range(n)]
    low = {"short": 1.60, "crop": 1.64, "bun": 1.60, "tail": 1.60, "bob": 1.50}[style]
    puff = {"short": 1.06, "crop": 1.02, "bun": 1.04, "tail": 1.04, "bob": 1.16}[style]

    def lock(z, p, q, angles, shift):
        """A ring of hair: uneven strands that part and clump in the rain."""
        out = ring(z, p * puff, q * puff, angles, 0, shift)
        if not fine:
            return out
        mid = Vector(place(0, shift, z))
        for k, t in enumerate(angles):
            w = Vector((math.cos(t) * 5.5, math.sin(t) * 5.5, z * 3))
            d = 1 + .11 * noise.noise(seed + w) + .07 * noise.noise(seed + w * 2.3)
            v = Vector(out[k])
            v = mid + (v - mid) * d
            v.z += .020 * noise.noise(seed + w * 1.7 + Vector((5, 0, 0)))
            out[k] = tuple(v)
        return out
    if fine:
        n = 34
        g = [math.pi * .84 + math.pi * 1.32 * k / (n - 1) for k in range(n)]
        sides = [(low - .02, .060, .074), (low + .02, .070, .088)] + [(z, .080, .099) for z in (1.655, 1.69) if z > low + .03]
        s.loft([lock(z, p, q, g, nod - .006) for z, p, q in sides] + [lock(1.725, .082, .100, g, nod - .004)], HAIR, hair, closed=False)
        crown = [(1.700, .081, .094, .006), (1.735, .082, .098, .002), (1.770, .076, .092, -.002), (1.800, .062, .078, -.006), (1.822, .042, .054, -.010), (1.834, .016, .022, -.012)]
        s.loft([lock(z, p, q, round_(n), nod + sh) for z, p, q, sh in crown], HAIR, hair, cap=True)
    else:
        s.loft([lock(low, .062, .078, g, nod - .002), lock(1.66, .077, .096, g, nod), lock(1.72, .080, .098, g, nod)], HAIR, hair, closed=False)
        s.loft([lock(1.715, .080, .096, round_(n), nod), lock(1.77, .074, .090, round_(n), nod - .004), lock(1.822, .024, .030, round_(n), nod - .010)], HAIR, hair, cap=True)
    if style == "bun":
        tube([((0, -.085, 1.675), .020), ((0, -.105, 1.69), .040), ((0, -.135, 1.70), .036), ((0, -.150, 1.705), .010)], HAIR, hair, 8 if fine else 5)
    if style == "tail":
        tube([((0, -.085, 1.70), .020), ((0, -.125, 1.68), .030), ((.01, -.165, 1.56), .026), ((.01, -.170, 1.40), .020), ((.01, -.160, 1.28), .006)], HAIR, hair, 7 if fine else 4)
    s.part = ""
    if fine:                                                      # buckle and buttons
        f = .139
        s.rod(place(0, f - .01, 1.033), place(0, f + .008, 1.033), .036, .034, METAL, 1, 4)
        for z, d in ((1.12, .125), (1.19, .134), (1.26, .139), (1.33, .139), (1.40, .130)):
            for side in (-1, 1):
                s.rod(place(side * .062, d - .012, z), place(side * .066, d + .003, z), .010, .008, METAL, 1, 6)
    if officer:
        for side in (-1, 1):                                      # epaulettes with fringe
            s.loft([ring_ for ring_ in ([place(side * .195 + .068 * math.cos(t) * q, -.005 + .062 * math.sin(t) * q, z) for t in round_(14 if fine else 6)] for z, q in ((1.385, 1.10), (1.44, 1.06), (1.468, 1.0), (1.478, .7)))], METAL, 1, cap=True)
        m = 16 if fine else 6                                     # cape over the left shoulder, edged in silver, red inside
        g = [math.pi * .74 + math.pi * .78 * k / (m - 1) for k in range(m)]
        folds += 4
        lay = [(.22, .36, .30, .10), (.24, .355, .295, .10), (.55, .325, .265, .085), (.90, .300, .235, .06), (1.20, .285, .205, .035), (1.40, .262, .175, .01), (1.49, .175, .135, 0), (1.525, .115, .105, 0)]
        lay = lay if fine else lay[::2] + lay[-1:]
        s.loft([ring(z, p, q, g, f) for z, p, q, f in lay], lambda b, k: METAL if b == 0 else CAPE, 1, closed=False)
        s.loft([ring(z, p * .965, q * .965, g[::-1], f) for z, p, q, f in lay], TRIM, 1, closed=False)
        s.loft([[place(.15 - .30 * t, sg * (.142 - .02 * abs(t - .5)), 1.47 - .42 * t + dz) for t in (0, .25, .5, .75, 1)] for sg, dz in ((1, -.03), (1, .03))], TRIM, 1.2, closed=False)       # sash
        s.rod(place(.205, .02, 1.0), place(.25, -.30, .38), .018, .012, LEATHER, 1.4, 6)          # sword at the hip
        s.rod(place(.205, .02, 1.0), place(.19, .12, 1.12), .012, .014, METAL, 1, 6)
    if rider:                                                     # two swords crossed on the back
        for side in (-1, 1):
            q0, q1 = Vector((-side * .15, -.178, .86)), Vector((side * .15, -.158, 1.44))
            d = (q1 - q0).normalized()
            s.rod(place(*q0), place(*q1), .017, .021, LEATHER, 1.3, 5)
            s.rod(place(*q1), place(*(q1 + d * .16)), .013, .011, LEATHER, 2, 5)
            if fine:
                q = Vector((d.z, 0, -d.x)) * .055
                s.rod(place(*(q1 - q)), place(*(q1 + q)), .010, .010, METAL, 1, 4)
                s.rod(place(*(q1 + d * .16)), place(*(q1 + d * .19)), .018, .015, METAL, 1, 5)
    elif not officer and spears and rng.random() < .22:           # some of the infantry carry spears
        top, lean = 2.45 * rng.uniform(.98, 1.02), rng.uniform(-.03, .03)
        s.rod(place(.325, .10, .02), place(.325 + lean, .10, top), .015, .012, WOOD, 1, 5)
        s.rod(place(.325 + lean, .10, top), place(.325 + lean, .10, top + .08), .012, .030, METAL, 1, 4)
        s.rod(place(.325 + lean, .10, top + .08), place(.325 + lean, .10, top + .30), .030, .002, METAL, 1, 4)


def cloth(name, colour, rough, sheen, strands=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    tone, mul = n.new("ShaderNodeAttribute"), n.new("ShaderNodeVectorMath")
    tone.attribute_name = "tone"
    mul.operation, mul.inputs[0].default_value = "SCALE", colour
    l.new(tone.outputs["Fac"], mul.inputs["Scale"])
    l.new(mul.outputs[0], b.inputs["Base Color"])
    if strands:                                                   # wet strands
        co, run, tex, up = (n.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "TexNoise", "Bump"))
        run.operation, run.inputs[1].default_value = "MULTIPLY", (1, 1, .12)
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 110, 3
        up.inputs["Distance"].default_value, up.inputs["Strength"].default_value = .012, .9
        for a, q in ((co.outputs["Object"], run.inputs[0]), (run.outputs[0], tex.inputs["Vector"]), (tex.outputs[0], up.inputs["Height"]), (up.outputs[0], b.inputs["Normal"])):
            l.new(a, q)
    if sheen:                                                     # wrinkles and damp patches
        co, big, fine, both, up, wet = (n.new("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "TexNoise", "Math", "Bump", "MapRange"))
        both.operation, both.inputs[1].default_value = "MULTIPLY_ADD", .02
        big.inputs["Scale"].default_value, big.inputs["Detail"].default_value, big.inputs["Distortion"].default_value = 5, 1.5, .6
        fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 60, 2
        up.inputs["Distance"].default_value, up.inputs["Strength"].default_value = .05, .55
        wet.inputs[1].default_value, wet.inputs[2].default_value, wet.inputs[3].default_value, wet.inputs[4].default_value = .35, .65, rough - .14, rough + .22
        run = n.new("ShaderNodeVectorMath")                       # stretched, so that folds hang down
        run.operation, run.inputs[1].default_value = "MULTIPLY", (1.3, 1.3, .28)
        for a, q in ((co.outputs["Object"], run.inputs[0]), (run.outputs[0], big.inputs["Vector"]), (co.outputs["Object"], fine.inputs["Vector"]), (fine.outputs[0], both.inputs[0]), (big.outputs[0], both.inputs[2]),
                     (both.outputs[0], up.inputs["Height"]), (up.outputs[0], b.inputs["Normal"]), (big.outputs[0], wet.inputs[0]), (wet.outputs[0], b.inputs["Roughness"])):
            l.new(a, q)
    return m


def store(name, s, mats):
    me = bpy.data.meshes.new(name)
    me.from_pydata(s.v, [], s.f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", s.m)
    me.polygons.foreach_set("use_smooth", [True] * len(s.f))
    a = me.attributes.new("tone", "FLOAT", "FACE")
    a.data.foreach_set("value", s.tone)
    me.use_fake_user = True
    print("CROWD", name, len(s.f), "faces")
    return me


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rest = [cloth("MAT_crowd_skin", (.35, .22, .16), .6, 0), cloth("MAT_crowd_metal", (.42, .44, .47), .30, 0), cloth("MAT_crowd_leather", (.018, .015, .013), .42, 0), cloth("MAT_crowd_wood", (.045, .030, .020), .6, 0)]
    rest[1].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
    red, slate, hair, pale, cape = cloth("MAT_crowd_red", (.070, .005, .007), .5, .25), cloth("MAT_crowd_slate", (.020, .025, .040), .52, .25), cloth("MAT_crowd_hair", (.040, .023, .012), .42, 0, True), cloth("MAT_crowd_pale", (.46, .45, .43), .55, .2), cloth("MAT_crowd_cape", (.009, .009, .011), .46, .25)
    navy, black, dark, ash = cloth("MAT_crowd_navy", (.009, .015, .038), .52, .25), cloth("MAT_crowd_black", (.011, .011, .013), .46, .25), cloth("MAT_crowd_ash", (.050, .050, .055), .5, .2), cloth("MAT_crowd_coal", (.020, .020, .023), .5, .25)
    kits = {"infantry": [navy] + rest + [red, slate, hair, pale, cape], "riders": [black] + rest + [dark, ash, hair, pale, cape]}
    made = {}
    for kind, kit in kits.items():
        for detail, tag in ((2, "near"), (1, "middle"), (0, "far")):
            for k in range(3 if detail == 1 else 2):
                rng, s = random.Random(100 * detail + 10 * (kind == "riders") + k), Shape()
                for r in range(10):
                    for c in range(16):
                        figure(s, (c - 7.5) * 1.5 + rng.gauss(0, .05), r * 1.5 + rng.gauss(0, .05), rng, kind, detail)
                if kind == "infantry":                            # the officer, at a front corner
                    figure(s, 11.3 if k % 2 else -11.3, 15.3, rng, "officer", detail)
                made[kind, tag, k] = store(f"crowd_{kind}_{tag}_{k}", s, kit)
    for kind in ("infantry", "officer", "riders"):                # single figures for pictures
        s = Shape()
        figure(s, 0, 0, random.Random({"infantry": 12, "officer": 4, "riders": 9}[kind]), kind, 2)
        made[kind] = store("crowd_one_" + kind, s, kits["riders" if kind == "riders" else "infantry"])
    bpy.ops.wm.save_as_mainfile(filepath=args[0], compress=True)
    if len(args) < 2:
        return
    # A picture for the director: riders left, infantry right, in rain light
    sc = bpy.context.scene
    for kind, x in (("riders", -13.2), ("infantry", 13.2)):
        for row, tag in ((0, "near"), (1, "middle"), (2, "middle"), (3, "far")):
            o = bpy.data.objects.new(kind + str(row), made[kind, tag, row % 2])
            o.location = (x, row * 17, 0)
            sc.collection.objects.link(o)
    g = bpy.data.meshes.new("ground")
    g.from_pydata([(-200, -40, 0), (200, -40, 0), (200, 300, 0), (-200, 300, 0)], [], [(0, 1, 2, 3)])
    wet = cloth("wet", (.05, .05, .052), .28, 0)
    g.materials.append(wet)
    a = g.attributes.new("tone", "FLOAT", "FACE")
    a.data[0].value = 1
    sc.collection.objects.link(bpy.data.objects.new("ground", g))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.location, cam.rotation_euler = 40, (0, -7.2, 2.75), (math.radians(84.5), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for d, e, c, soft in (((-.6, .8, .45), 3.0, (.85, .92, 1), 8), ((.7, -.5, .8), .8, (1, .93, .85), 40)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, c, math.radians(soft)
        o.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
        sc.collection.objects.link(o)
    sc.world = bpy.data.worlds.new("sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.20, .24, .29, 1)
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y = "CYCLES", 1600, 900
    r.image_settings.file_format = "PNG"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 24, True, 3
    r.filepath = args[1].replace(".png", "_block.png")
    bpy.ops.render.render(write_still=True)
    for o in [o for o in sc.objects if o.type == "MESH" and o.name != "ground"]:
        bpy.data.objects.remove(o)
    for i, (kind, back) in enumerate((("infantry", 0), ("infantry", 1), ("officer", 0), ("officer", 1), ("riders", 0), ("riders", 1))):
        o = bpy.data.objects.new("one" + str(i), made[kind])
        o.location, o.rotation_euler.z = ((i - 2.5) * .92, 0, 0), 0 if back else math.radians(168)
        sc.collection.objects.link(o)
    cam.data.lens, cam.location, cam.rotation_euler = 50, (0, -8.0, 1.25), (math.radians(88), 0, 0)
    for o in sc.objects:
        if o.type == "LIGHT":
            o.rotation_euler = Vector((-.6, -.7, .6) if o.data.energy > 2 else (.8, .5, .6)).to_track_quat("Z", "Y").to_euler()
    r.filepath = args[1]
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()