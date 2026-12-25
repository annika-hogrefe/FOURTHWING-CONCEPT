"""Build Tairn (model, skeleton, materials, light laptop version) for shot sh010.

  blender --background --factory-startup --python build_tairn.py -- OUTPUT.blend

Sculpted from scratch by script, from documentation/dragon-design-bible.md and
documentation/09_tairn_model_brief.md. No outside models or images are used.
Real size in metres, facing -Y, feet at the origin. Points are written (forward, side, up).
Artistic choices, not canon: horns, face shape, body proportions.
"""
import math
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

VOXEL = 0.06
random.seed(7)


def P(f, s, u):
    return Vector((s, -f, u))


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def spline(keys, n):
    """Smooth curve through lists of numbers, n steps between each pair."""
    out = []
    for i in range(len(keys) - 1):
        a, b = keys[max(0, i - 1)], keys[i]
        c, d = keys[i + 1], keys[min(len(keys) - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append([0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                               + (3 * q - p - 3 * r + s) * t ** 3)
                        for p, q, r, s in zip(a, b, c, d)])
    out.append(list(keys[-1]))
    return out


class Mesh:
    def __init__(self):
        self.v, self.f, self.anchor, self.mat = [], [], [], []

    def tube(self, keys, sides=20, n=6, mat=0, anchor=None):
        """Closed tube. Each key is (forward, side, up, half width, half height)."""
        rows = spline(keys, n)
        pts = [P(*r[:3]) for r in rows]
        start = len(self.v)
        for i, (r, p) in enumerate(zip(rows, pts)):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = Vector((1, 0, 0)) - t * t.x
            side = side.normalized() if side.length > 0.2 else Vector((0, 1, 0))
            up = side.cross(t)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                self.v.append(p + side * math.cos(a) * max(r[3], .004) + up * math.sin(a) * max(r[4], .004))
                self.anchor.append(anchor or p)
        for i in range(len(rows) - 1):
            for k in range(sides):
                a, b = start + i * sides + k, start + i * sides + (k + 1) % sides
                self.f.append((a, b, b + sides, a + sides))
                self.mat.append(mat)
        self.f.append(tuple(start + k for k in reversed(range(sides))))
        self.f.append(tuple(start + (len(rows) - 1) * sides + k for k in range(sides)))
        self.mat += [mat, mat]

    def spike(self, base, direction, length, radius, bend=Vector((0, 0, 0)), mat=1, sides=8, flat=1.0):
        d = direction.normalized()
        keys, sideways = [], d.orthogonal().normalized()
        start = len(self.v)
        steps = 6
        for i in range(steps):
            t = i / (steps - 1)
            c = base + d * (length * t - radius * 0.6) + bend * length * t * t
            r = radius * (1 - t) ** 0.85 + 0.004
            q = d.cross(Vector((1, 0, 0)))
            q = q.normalized() if q.length > 0.1 else sideways
            w = d.cross(q)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                self.v.append(c + q * math.cos(a) * r + w * math.sin(a) * r * flat)
                self.anchor.append(base)
        for i in range(steps - 1):
            for k in range(sides):
                a, b = start + i * sides + k, start + i * sides + (k + 1) % sides
                self.f.append((a, b, b + sides, a + sides))
                self.mat.append(mat)
        self.f.append(tuple(start + (steps - 1) * sides + k for k in range(sides)))
        self.mat.append(mat)

    def ball(self, centre, radii, mat=0, seg=18, rings=12):
        start = len(self.v)
        for i in range(rings + 1):
            a = math.pi * i / rings
            for k in range(seg):
                b = 2 * math.pi * k / seg
                self.v.append(centre + Vector((radii[1] * math.sin(a) * math.cos(b),
                                               radii[0] * math.sin(a) * math.sin(b), radii[2] * math.cos(a))))
                self.anchor.append(centre)
        for i in range(rings):
            for k in range(seg):
                a, b = start + i * seg + k, start + i * seg + (k + 1) % seg
                self.f.append((a, a + seg, b + seg, b))
                self.mat.append(mat)

    def object(self, name, coll, materials):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mat)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ---------------------------------------------------------------- shape
TORSO = [(4.3, 0, 6.0, .75, .95), (3.4, 0, 5.65, 1.50, 1.90), (1.9, 0, 5.45, 1.78, 2.22),
         (0.0, 0, 5.5, 1.62, 1.92), (-2.2, 0, 5.62, 1.18, 1.32), (-4.2, 0, 5.4, 1.25, 1.38),
         (-5.8, 0, 4.95, .92, 1.0)]
TAIL = [(-5.2, 0, 5.1, 1.0, 1.1), (-7.4, 0, 4.25, .68, .74), (-9.6, 0, 3.1, .50, .54),
        (-11.8, 0, 2.15, .40, .42), (-14.0, 0, 1.85, .33, .34), (-15.9, 0, 2.4, .28, .29),
        (-17.3, 0, 3.4, .27, .27)]
MACE = P(-17.75, 0, 3.85)
NECK = [(2.8, 0, 6.05, 1.55, 1.90), (4.3, 0, 6.8, 1.36, 1.66), (5.4, 0, 7.95, 1.12, 1.34),
        (5.75, 0, 9.15, .92, 1.10), (6.0, 0, 10.15, .77, .90), (6.7, 0, 10.95, .62, .68)]
HEAD_SIZE = 1.22


def hd(f, side, u, *radii):
    """Scale the head as one piece about the point where it joins the neck."""
    return (6.75 + (f - 6.75) * HEAD_SIZE, side * HEAD_SIZE, 10.92 + (u - 11.05) * HEAD_SIZE,
            *[q * HEAD_SIZE for q in radii])


SKULL = [hd(*k) for k in (
    (6.6, 0, 11.0, .46, .52), (7.25, 0, 11.24, .62, .56), (7.9, 0, 11.16, .58, .46),
    (8.5, 0, 10.95, .45, .36), (9.2, 0, 10.78, .40, .30), (9.75, 0, 10.66, .37, .28),
    (10.05, 0, 10.56, .22, .17))]
JAW = [hd(*k) for k in (
    (7.0, 0, 10.80, .46, .32), (7.8, 0, 10.48, .43, .25), (8.7, 0, 10.25, .35, .18),
    (9.5, 0, 10.15, .28, .15), (9.82, 0, 10.17, .14, .08))]


def heavier(keys, by=1.17):
    return [(*k[:3], k[3] * by, k[4] * (by if k[2] > .6 else 1.0)) for k in keys]


def leg_front(s):
    k = 0.55 if s > 0 else -0.75                      # near and far legs are staggered
    return heavier([(2.7, s * 1.05, 5.9, .75, .95), (2.4 + k * .3, s * 1.42, 4.6, .68, .92),
            (1.75 + k * .8, s * 1.58, 3.1, .56, .70), (2.2 + k, s * 1.58, 1.75, .43, .48),
            (2.55 + k, s * 1.6, .75, .42, .42), (2.85 + k, s * 1.6, .32, .50, .30)])


def leg_back(s):
    k = -0.75 if s > 0 else 0.6
    return heavier([(-4.2, s * .85, 5.5, .8, 1.15), (-3.75 + k * .3, s * 1.3, 4.3, .78, 1.12),
            (-3.0 + k * .8, s * 1.55, 3.05, .62, .80), (-4.2 + k, s * 1.55, 1.95, .42, .50),
            (-4.75 + k, s * 1.55, 1.2, .36, .41), (-4.25 + k, s * 1.58, .45, .40, .36),
            (-3.95 + k, s * 1.6, .30, .50, .29)])


def wing_points(s):
    """Folded wing: arm back and up, forearm forward to a high wrist, fingers swept back."""
    d = 0.0 if s > 0 else -0.55
    sh, el, wr = (1.5, s * 1.15, 6.75), (-1.9 + d, s * 2.0, 7.55), (1.15 + d, s * 2.25, 9.75)
    tips = [(-8.3 + d, s * 2.35, 7.6), (-7.6 + d, s * 2.7, 5.9), (-6.0 + d, s * 2.8, 4.5),
            (-3.6 + d, s * 2.6, 3.95)]
    lift = [1.25, .95, .60, .25]
    fingers = []
    for (tf, ts, tu), up in zip(tips, lift):
        mid = (wr[0] * .5 + tf * .5, s * 2.75, wr[2] * .5 + tu * .5 + up)
        fingers.append(spline([wr, mid, (tf, ts, tu)], 12))
    return sh, el, wr, fingers


def body_mesh(coll, mats):
    m = Mesh()
    m.tube(TORSO, 28, 8)
    m.tube(TAIL, 20, 8)
    m.tube(NECK, 24, 8)
    m.tube(SKULL, 22, 8)
    m.tube(JAW, 18, 8)
    m.ball(MACE, (.76, .76, .76))
    for s in (1, -1):
        m.tube(leg_front(s), 18, 7)
        m.tube(leg_back(s), 18, 7)
        m.ball(P(2.5, s * .95, 6.2), (1.15, .75, 1.25))          # shoulder
        m.ball(P(3.0, s * .62, 4.75), (1.15, .75, 1.0))          # chest muscle
        m.ball(P(-4.0, s * .75, 5.35), (1.35, .75, 1.15))        # haunch
        m.ball(P(*hd(7.22, s * .38, 10.88)), (.60, .36, .50))         # jaw muscle
        m.tube([hd(7.25, s * .44, 11.52, .12, .12), hd(7.8, s * .50, 11.50, .17, .14),
                hd(8.3, s * .40, 11.26, .13, .11), hd(8.95, s * .24, 11.04, .07, .06)], 10, 5)   # brow
        m.ball(P(*hd(9.70, s * .20, 10.88)), (.24, .15, .14))         # nostril
        for foot, k in ((leg_front(s)[-1], .5), (leg_back(s)[-1], .5)):
            for t in (-.34, -.11, .12, .34):
                m.tube([(foot[0] - .1, foot[1] + t * .7, .30, .17, .17),
                        (foot[0] + .40 - abs(t) * .4, foot[1] + t * 1.35, .27, .15, .17),
                        (foot[0] + .80 - abs(t) * .6, foot[1] + t * 1.75, .14, .12, .12)], 10, 4)
    # Thick ridges of scale where the neck meets the shoulders
    for f, u, w in ((3.75, 7.72, .62), (3.35, 7.62, .74), (2.95, 7.50, .82)):
        m.tube([(f, -w, u - .42, .10, .16), (f + .05, 0, u, .13, .20), (f, w, u - .42, .10, .16)], 10, 6)
    ob = m.object("GEO_tairn_body", coll, mats)
    bpy.context.view_layer.objects.active = ob
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", VOXEL, True
    q = ob.modifiers.new("s", "SMOOTH")
    q.factor, q.iterations = 0.5, 5
    with bpy.context.temp_override(object=ob, active_object=ob):
        for name in ("r", "s"):
            bpy.ops.object.modifier_apply(modifier=name)
    # Loose skin, muscle and rough hide, pushed along the surface
    me = ob.data
    normals = [n.vector.copy() for n in me.vertex_normals]
    for v, n in zip(me.vertices, normals):
        p = v.co
        head = smooth(6.4, 7.4, -p.y) * smooth(9.5, 10.3, p.z)
        big = noise.noise(p * 0.9) * 0.055 + noise.noise(p * 2.3) * 0.030
        folds = math.sin(-p.y * 7.0 + noise.noise(p * 1.1) * 3.0) * 0.012
        d = noise.voronoi(Vector((p.x * 3.6, p.y * 2.9, p.z * 3.6)))[0]
        v.co = p + n * ((big + folds) * (1 - .7 * head) + (min(.5, d[1] - d[0]) - .2) * 0.055 * (1 - .4 * head))
    return ob


def curve_at(keys, k):
    rows = spline(keys, 20)
    i = min(len(rows) - 2, max(0, int(k * (len(rows) - 1))))
    a, b = rows[i], rows[i + 1]
    t = (P(*b[:3]) - P(*a[:3])).normalized()
    up = Vector((1, 0, 0)).cross(t)
    if up.z < 0:
        up = -up
    return P(*a[:3]), t, up, a[4], a[3]


def details(coll, mats):
    """Spikes, claws, teeth, horns and eyes: rigid pieces that follow the nearest bone."""
    m = Mesh()
    back = Vector((0, 1, 0))
    n = 17
    for i in range(n):                                            # neck mane
        k = .20 + .80 * i / (n - 1)
        p, t, up, h, w = curve_at(NECK, k)
        size = .80 + .50 * math.sin(math.pi * min(1, .15 + k * .85)) + random.uniform(-.07, .09)
        m.spike(p + up * h * .90, up - t * .55, size, .17, -t * .22, flat=.6)
        for s in (1, -1):
            q = p + up * h * .66 + Vector((s * w * .62, 0, 0))
            m.spike(q + t * .12, up - t * .95 + Vector((s * .55, 0, 0)), size * .62, .095, -t * .25, flat=.7)
    for i in range(12):                                           # back, behind the wings
        k = .47 + .53 * i / 11
        p, t, up, h, w = curve_at(TORSO, k)
        m.spike(p + up * h * .95, up + t * .8, .72 + random.uniform(-.08, .08), .18, t * .25, flat=.55)
    for i in range(24):                                           # tail
        k = .10 + .84 * i / 23
        p, t, up, h, w = curve_at(TAIL, k)
        m.spike(p + up * h * .93, up + t * .9, .66 - .28 * k, .15 - .05 * k, t * .2, flat=.55)
    for i in range(26):                                           # morningstar
        z = 1 - 2 * (i + .5) / 26
        a = i * 2.39996
        d = Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
        if d.dot((P(-16.4, 0, 2.7) - MACE).normalized()) < .78:
            m.spike(MACE + d * .68, d, .84 + random.uniform(-.1, .14), .23)
    for s in (1, -1):
        # Horns: artistic choice. Two plain swept-back horns with smaller ones below.
        m.spike(P(*hd(7.05, s * .36, 11.52)), Vector((s * .22, 1, .36)), 2.0, .23, Vector((0, 0, .16)), sides=12)
        m.spike(P(*hd(7.0, s * .52, 11.2)), Vector((s * .45, 1, .10)), 1.0, .15, Vector((0, 0, .12)))
        m.spike(P(*hd(6.95, s * .54, 10.88)), Vector((s * .5, 1, -.12)), .72, .12)
        for i in range(9):                                        # teeth
            f = 8.15 + i * .195
            w = .43 - (f - 8.1) * .055
            long = .20 if i in (6, 7) else .12 + .03 * (i % 2)
            m.spike(P(*hd(f, s * w * .86, 10.74 - (f - 8.1) * .145)), Vector((0, .15, -1)), long * 1.05, .05, mat=2, sides=6)
            if i < 8:
                m.spike(P(*hd(f + .06, s * w * .74, 10.46 - (f - 8.1) * .13)), Vector((0, .1, 1)), long * .8, .045, mat=2, sides=6)
        m.ball(P(*hd(8.05, s * .475, 11.22)), (.135, .10, .115), mat=3)
        for foot, big in ((leg_front(s)[-1], 1.0), (leg_back(s)[-1], .9)):
            for t in (-.34, -.11, .12, .34):
                m.spike(P(foot[0] + .82 - abs(t) * .6, foot[1] + t * 1.78, .17),
                        Vector((t * .3, -1, -.12)), .50 * big, .10, Vector((0, 0, -.16)))
        _, el, wr, _ = wing_points(s)
        m.spike(P(*wr), Vector((s * .15, -.75, .75)), .62, .12, Vector((0, -.1, -.35)))
        m.spike(P(*el), Vector((s * .1, 1, .1)), .35, .12)
    return m.object("GEO_tairn_details", coll, mats), m.anchor


def wing(coll, mats, s):
    sh, el, wr, fingers = wing_points(s)
    m = Mesh()
    m.tube([(*sh, .42, .55), ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2, (sh[2] + el[2]) / 2 + .1, .32, .40),
            (*el, .24, .27)], 14, 7)
    m.tube([(*el, .25, .28), ((el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2, (el[2] + wr[2]) / 2 + .12, .21, .27),
            (*wr, .19, .21)], 14, 7)
    m.ball(P(*wr), (.20, .19, .20))
    for i, c in enumerate(fingers):
        w = len(c) - 1
        m.tube([(*c[j], .125 * (1 - .78 * j / w), .125 * (1 - .78 * j / w)) for j in range(0, w + 1, 3)], 10, 3)
    ob = m.object(f"GEO_tairn_wing_{'L' if s > 0 else 'R'}", coll, mats)
    # Skin between the fingers, with a scalloped edge
    body_line = spline([el, (-2.6, s * 1.75, 6.6), (-3.4, s * 1.45, 5.9), (-3.3, s * 1.6, 4.9)], 8)
    lines = fingers + [body_line]
    verts, faces = [], []
    for a, b in zip(lines, lines[1:]):
        nu, nv, start, last = 26, 14, len(verts), b is body_line
        for i in range(nu + 1):
            for j in range(nv + 1):
                t = j / nv
                u = i / nu
                reach = 1 - (.13 if not last else .10) * math.sin(math.pi * t) ** .8
                if s > 0 and not last:                           # old tears on the scarred wing
                    for centre, width, depth in SCARS.get(lines.index(a), ()):
                        reach -= depth * math.exp(-((t - centre) / width) ** 2)
                reach += noise.noise(Vector((t * 9, start * .1, s))) * .012
                k = u * reach
                def at(line):
                    x = k * (len(line) - 1)
                    q = min(len(line) - 2, int(x))
                    return P(*[g + (h - g) * (x - q) for g, h in zip(line[q], line[q + 1])])
                p = at(a).lerp(at(b), t)
                p.x += s * (.16 * math.sin(math.pi * t) * math.sin(math.pi * u)
                            + .035 * math.sin(u * 23 + t * 4) * math.sin(math.pi * t))
                verts.append(p)
        for i in range(nu):
            for j in range(nv):
                q = start + i * (nv + 1) + j
                faces.append((q, q + 1, q + nv + 2, q + nv + 1))
    # Front skin between shoulder, elbow and wrist
    start = len(verts)
    for i in range(9):
        a = P(*sh).lerp(P(*wr), i / 8) + Vector((0, .28 * math.sin(math.pi * i / 8), 0))
        for j in range(7):
            verts.append(a.lerp(P(*el), j / 6))
    faces += [(start + i * 7 + j, start + i * 7 + j + 1, start + i * 7 + j + 8, start + i * 7 + j + 7)
              for i in range(8) for j in range(6)]
    me = bpy.data.meshes.new("skin")
    me.from_pydata(verts, [], faces)
    me.materials.append(mats[0])
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    skin = bpy.data.objects.new(f"GEO_tairn_skin_{'L' if s > 0 else 'R'}", me)
    coll.objects.link(skin)
    return ob, skin


SCARS = {0: ((.62, .05, .26),), 1: ((.30, .045, .20), (.70, .035, .13)), 2: ((.5, .05, .17),)}


# ---------------------------------------------------------------- skeleton
def skeleton(coll):
    arm = bpy.data.armatures.new("RIG_tairn")
    rig = bpy.data.objects.new("RIG_tairn", arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    size = {}

    def bone(name, a, b, parent=None, radius=1.0, deform=True):
        e = arm.edit_bones.new(name)
        e.head, e.tail = P(*a[:3]), P(*b[:3])
        e.use_deform = deform
        if parent:
            e.parent = arm.edit_bones[parent]
        size[name] = radius
    bone("root", (0, 0, 0), (1.5, 0, 0), deform=False)
    bone("hips", (-3.0, 0, 5.6), (-5.2, 0, 5.15), "root", 1.3)
    bone("spine", (-3.0, 0, 5.6), (0, 0, 5.6), "root", 1.5)
    bone("chest", (0, 0, 5.6), (3.4, 0, 5.8), "spine", 1.7)
    n = spline(NECK, 1)
    parent = "chest"
    for i in range(1, 5):
        bone(f"neck_{i}", n[i - 1] if i > 1 else (3.4, 0, 6.3), n[i], parent, n[i][4] * 1.1)
        parent = f"neck_{i}"
    bone("neck_5", n[4], (6.75, 0, 10.95), "neck_4", .75)
    bone("head", (6.75, 0, 10.95), hd(10.0, 0, 10.6), "neck_5", .75)
    bone("jaw", hd(7.1, 0, 10.75), hd(9.8, 0, 10.1), "head", .30)
    parent = "hips"
    for i in range(len(TAIL) - 1):
        a, b, c = TAIL[i], TAIL[i + 1], None
        bone(f"tail_{i + 1}", a, b, parent, a[4])
        parent = f"tail_{i + 1}"
    bone("tail_mace", TAIL[-1], (-18.4, 0, 4.5), parent, .7)
    for s, x in ((1, "L"), (-1, "R")):
        for kind, keys, cuts, par in (("front", leg_front(s), (0, 2, 3, 5), "spine"),
                                      ("back", leg_back(s), (0, 2, 4, 6), "hips")):
            parent = par
            for part, a, b in (("upper", cuts[0], cuts[1]), ("lower", cuts[1], cuts[2]), ("foot", cuts[2], cuts[3])):
                bone(f"{kind}_{part}.{x}", keys[a], keys[b], parent, keys[a][4])
                parent = f"{kind}_{part}.{x}"
        sh, el, wr, fingers = wing_points(s)
        bone(f"wing_arm.{x}", sh, el, "chest", .4)
        bone(f"wing_fore.{x}", el, wr, f"wing_arm.{x}", .3)
        for i, c in enumerate(fingers):
            bone(f"wing_finger_{i + 1}.{x}", c[0], c[-1], f"wing_fore.{x}", .3)
    for e in arm.edit_bones:
        if e.name != "root":
            e.inherit_scale = "NONE"
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig, size


def bind(ob, rig, size, names, anchors=None, power=5.0):
    """Weights from the distance to each bone, measured against that body part's thickness."""
    segs = [(rig.data.bones[n], size[n]) for n in names]
    groups = {n: ob.vertex_groups.new(name=n) for n in names}
    for v in ob.data.vertices:
        p = anchors[v.index] if anchors else v.co
        best = []
        for b, r in segs:
            if b.name[-2:] == ".L" and p.x < 0.15 or b.name[-2:] == ".R" and p.x > -0.15:
                continue
            a, d = b.head_local, b.tail_local - b.head_local
            t = min(1, max(0, (p - a).dot(d) / d.length_squared))
            best.append((1 / (((p - a - d * t).length / r) ** power + 1e-4), b.name))
        best = sorted(best, reverse=True)[:4]
        total = sum(w for w, _ in best)
        for w, name in best:
            if w / total > .01:
                groups[name].add([v.index], w / total, "REPLACE")
    ob.parent = rig
    ob.modifiers.new("Armature", "ARMATURE").object = rig


# ---------------------------------------------------------------- materials
def material(name, base, rough, spec=.45, scales=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    m.diffuse_color = (*[c * 2 for c in base], 1)
    if scales:
        rest = n.new("ShaderNodeAttribute")
        rest.attribute_name = "rest"                              # scales stay fixed to the skin
        v = n.new("ShaderNodeTexVoronoi")
        v.feature, v.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", scales
        l.new(rest.outputs["Vector"], v.inputs["Vector"])
        cell = n.new("ShaderNodeTexVoronoi")
        cell.inputs["Scale"].default_value = scales
        l.new(rest.outputs["Vector"], cell.inputs["Vector"])
        ramp = n.new("ShaderNodeMapRange")
        ramp.inputs["From Max"].default_value = .16
        l.new(v.outputs[0], ramp.inputs[0])
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .55, .05
        off = n.new("ShaderNodeVectorMath")
        off.operation = "SUBTRACT"
        l.new(rest.outputs["Vector"], off.inputs[0])
        l.new(cell.outputs["Position"], off.inputs[1])
        lean = n.new("ShaderNodeVectorMath")
        lean.operation = "DOT_PRODUCT"
        lean.inputs[1].default_value = (0, .75 * scales * .6, -.66 * scales * .6)
        l.new(off.outputs[0], lean.inputs[0])
        add = n.new("ShaderNodeMath")
        add.operation = "MULTIPLY_ADD"
        add.inputs[1].default_value = .45
        l.new(ramp.outputs[0], add.inputs[0])
        l.new(lean.outputs["Value"], add.inputs[2])
        l.new(add.outputs[0], bump.inputs["Height"])
        l.new(bump.outputs[0], b.inputs["Normal"])
        tone = n.new("ShaderNodeMapRange")                        # each scale a little different
        tone.inputs["To Min"].default_value, tone.inputs["To Max"].default_value = rough - .10, rough + .14
        l.new(cell.outputs["Color"], tone.inputs[0])
        l.new(tone.outputs[0], b.inputs["Roughness"])
    return m


def wrinkles(m):
    """Fine creases for the wing skin."""
    n, l = m.node_tree.nodes, m.node_tree.links
    rest = n.new("ShaderNodeAttribute")
    rest.attribute_name = "rest"
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 2.2, 6
    tex.inputs["Distortion"].default_value = 1.2
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .6, .12
    l.new(rest.outputs["Vector"], tex.inputs["Vector"])
    l.new(tex.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], n["Principled BSDF"].inputs["Normal"])


def remember_rest(ob):
    at = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", [c for v in ob.data.vertices for c in v.co])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    coll = bpy.data.collections.new("CH_tairn")
    s.collection.children.link(coll)
    skin = material("MAT_tairn_scales", (.0085, .0085, .0095), .64, .26, 5.6)
    horn = material("MAT_tairn_horn", (.011, .010, .010), .52, .32)
    teeth = material("MAT_tairn_teeth", (.20, .17, .13), .4)
    eye = material("MAT_tairn_eye", (.75, .40, .05), .12, .8)
    membrane = material("MAT_tairn_membrane", (.0075, .007, .0075), .62, .30)
    wrinkles(membrane)
    mats = [skin, horn, teeth, eye]
    rig, size = skeleton(coll)
    names = [b.name for b in rig.data.bones if b.use_deform]
    trunk = [n for n in names if not n.startswith("wing")]
    body = body_mesh(coll, mats)
    remember_rest(body)
    bind(body, rig, size, trunk)
    det, anchors = details(coll, mats)
    remember_rest(det)
    bind(det, rig, size, names, anchors, 9.0)
    parts = [body, det]
    for sgn, x in ((1, "L"), (-1, "R")):
        w = [n for n in names if n.startswith("wing") and n.endswith(x)]
        bones, sk = wing(coll, mats, sgn)
        sk.data.materials[0] = bones.data.materials[0] = membrane
        for ob in (bones, sk):
            remember_rest(ob)
            bind(ob, rig, size, w + ["chest"], power=4.0)
            parts.append(ob)
        t = sk.modifiers.new("Thickness", "SOLIDIFY")
        t.thickness, t.offset = .035, 0
    # Light version for the laptop: same skeleton, few faces
    light = bpy.data.collections.new("CH_tairn_laptop")
    coll.children.link(light)
    flat = material("MAT_tairn_laptop", (.03, .03, .035), .6)
    for ob, ratio in zip(parts, (.009, .07, .06, .06, .06, .06)):
        lo = ob.copy()
        lo.data = ob.data.copy()
        lo.name = ob.name.replace("GEO_", "LOW_")
        lo.modifiers.clear()
        light.objects.link(lo)
        dm = lo.modifiers.new("d", "DECIMATE")
        dm.ratio = ratio
        with bpy.context.temp_override(object=lo, active_object=lo):
            bpy.ops.object.modifier_apply(modifier="d")
        lo.data.materials.clear()
        lo.data.materials.append(flat)
        lo.modifiers.new("Armature", "ARMATURE").object = rig
        lo.hide_render = True
        ob.hide_viewport = True
    count = lambda pre: sum(len(o.data.polygons) for o in bpy.data.objects if o.name.startswith(pre))
    print("TAIRN final faces", count("GEO_"), "laptop faces", count("LOW_"), "bones", len(rig.data.bones))
    return rig


if __name__ == "__main__":
    build()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1], compress=True)
