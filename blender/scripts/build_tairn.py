"""Build Tairn (model, skeleton, materials, light laptop version) for shot sh010.

  blender --background --factory-startup --python build_tairn.py -- OUTPUT.blend

Sculpted from scratch by script, from documentation/dragon-design-bible.md and
documentation/09_tairn_model_brief.md. No outside models or images are used.
Real size in metres, facing -Y, feet at the origin. Points are written (forward, side, up).
Artistic choices, not canon: horns, cheek spines, face shape, body proportions, height.
"""
import math
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

VOXEL = 0.068
SCALE = 1.5                       # shapes below are 12 m tall; the finished dragon is 18 m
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
        if ROOTS:                                                 # a rounded root that grows out of the skin instead of a hollow end
            q = d.cross(Vector((1, 0, 0)))
            q = q.normalized() if q.length > 0.1 else sideways
            w, ring = d.cross(q), start
            for deep, wide in ((.7, 1.12), (1.5, .95), (2.2, .45)):
                low = len(self.v)
                for k in range(sides):
                    a = 2 * math.pi * k / sides
                    self.v.append(base - d * radius * (.6 + deep) + (q * math.cos(a) + w * math.sin(a) * flat) * radius * wide)
                    self.anchor.append(base)
                for k in range(sides):
                    self.f.append((low + k, low + (k + 1) % sides, ring + (k + 1) % sides, ring + k))
                    self.mat.append(mat)
                ring = low
            self.f.append(tuple(ring + k for k in reversed(range(sides))))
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
TORSO = [(5.3, 0, 6.95, 1.35, 1.60), (4.1, 0, 6.85, 1.98, 2.30), (2.3, 0, 6.75, 2.30, 2.55),
         (0.0, 0, 6.75, 1.90, 2.02), (-2.4, 0, 6.55, 1.50, 1.62), (-4.7, 0, 5.95, 1.80, 1.95),
         (-6.5, 0, 5.2, 1.25, 1.35)]
TAIL = [(-5.8, 0, 5.45, 1.50, 1.65), (-8.0, 0, 4.7, 1.10, 1.20), (-10.2, 0, 3.35, .82, .87),
        (-12.4, 0, 2.3, .54, .56), (-14.4, 0, 1.95, .44, .45), (-16.0, 0, 2.5, .37, .38),
        (-17.1, 0, 3.5, .35, .35)]
MACE = P(-17.5, 0, 3.95)
NECK = [(3.2, 0, 7.4, 2.15, 2.45), (5.0, 0, 8.7, 1.78, 2.05), (6.6, 0, 9.6, 1.42, 1.62),
        (8.1, 0, 9.9, 1.36, 1.46), (9.3, 0, 9.55, 1.32, 1.36), (10.2, 0, 8.85, 1.22, 1.20)]
HEAD_AT = (10.15, 0, 8.80)                                        # head hangs low from an arched neck
HEAD_TILT = Matrix.Rotation(math.radians(30), 3, "X")             # and looks down


FLIGHT = False                    # True: wings that can open
TUCKED = False                    # True: also tucked legs, stretched neck and tail
WING = "broad"
# Open wing shapes to choose from. For each finger: tip, then the point it bends through (forward, side, up).
WINGS = {
    "broad": dict(el=(-.5, 5.6, 9.2), wr=(2.3, 8.9, 9.8), hip=(-5.6, 1.0, 6.5), scallop=.17, thick=1.0, fingers=(
        ((-2.2, 20.2, 8.9), (2.0, 14.8, 10.3)), ((-6.6, 17.4, 8.4), (-1.4, 13.8, 10.0)),
        ((-9.4, 12.8, 7.9), (-3.4, 11.4, 9.6)), ((-9.6, 7.9, 7.4), (-3.8, 8.9, 9.1)))),
    # Chosen by the director: the broad shape, widened to 90 m. "arm" thickens arm, muscles and wrist claw.
    "broad90": dict(el=(-1.0, 7.7, 9.6), wr=(2.6, 12.7, 10.5), hip=(-6.6, .9, 6.1), scallop=.16, thick=1.45, arm=1.28, fingers=(
        ((-3.2, 30.0, 9.2), (2.2, 21.7, 11.2)), ((-8.8, 25.7, 8.5), (-2.2, 20.2, 10.8)),
        ((-12.4, 18.7, 7.8), (-4.7, 16.5, 10.2)), ((-12.7, 11.2, 7.1), (-5.3, 12.7, 9.5)))),
    # The same 90 m, reworked: elbow further back, lean arm, deep skin in front of it, stronger fingers, hardly torn.
    "war90": dict(el=(-2.5, 7.0, 9.7), wr=(3.0, 12.3, 10.5), hip=(-6.6, .9, 6.1), scallop=.20, thick=1.62, arm=1.12, lean=True, scars=.30, fingers=(
        ((-3.4, 30.0, 9.0), (2.9, 21.6, 11.3)), ((-9.0, 25.7, 8.4), (-1.6, 20.2, 10.9)),
        ((-12.6, 18.7, 7.8), (-4.3, 16.4, 10.3)), ((-12.7, 11.2, 7.1), (-5.0, 12.5, 9.6)))),
    "long": dict(el=(-.7, 5.9, 9.2), wr=(2.0, 9.9, 9.9), hip=(-4.6, 1.1, 6.7), scallop=.14, thick=1.0, fingers=(
        ((-4.0, 23.2, 9.1), (1.5, 17.0, 10.5)), ((-6.3, 19.4, 8.6), (-1.0, 15.4, 10.1)),
        ((-7.6, 14.2, 8.1), (-2.5, 12.6, 9.7)), ((-7.4, 8.9, 7.6), (-2.8, 9.9, 9.2)))),
    "heavy": dict(el=(-.6, 5.5, 9.3), wr=(2.9, 8.7, 10.1), hip=(-7.6, .7, 5.7), scallop=.25, thick=1.25, fingers=(
        ((-4.6, 19.6, 8.3), (2.3, 15.6, 10.6)), ((-9.6, 17.0, 7.8), (-1.6, 14.4, 10.3)),
        ((-12.4, 12.4, 7.3), (-4.0, 11.6, 9.9)), ((-12.6, 7.4, 6.8), (-4.6, 8.7, 9.3)))),
}
MACE_NECK = P(-16.5, 0, 2.95)
TAIL_END = (-18.2, 0, 4.7)


def set_flight():
    """Switch the same dragon to his flying shape. Head, torso, materials and bone names stay the same."""
    global TUCKED, NECK, HEAD_AT, HEAD_TILT, TAIL, MACE, MACE_NECK, TAIL_END
    TUCKED = True
    NECK = [(3.2, 0, 7.4, 2.15, 2.45), (5.1, 0, 8.25, 1.78, 2.05), (7.0, 0, 8.95, 1.50, 1.68),
            (8.9, 0, 9.35, 1.38, 1.48), (10.6, 0, 9.45, 1.32, 1.36), (12.0, 0, 9.30, 1.22, 1.20)]
    HEAD_AT = (11.95, 0, 9.28)
    HEAD_TILT = Matrix.Rotation(math.radians(10), 3, "X")
    TAIL = [(-5.8, 0, 5.45, 1.50, 1.65), (-8.0, 0, 5.25, 1.10, 1.20), (-10.2, 0, 5.0, .82, .87),
            (-12.4, 0, 4.9, .54, .56), (-14.4, 0, 5.05, .44, .45), (-16.0, 0, 5.4, .37, .38), (-17.1, 0, 5.7, .35, .35)]
    MACE, MACE_NECK, TAIL_END = P(-17.6, 0, 5.85), P(-16.5, 0, 5.5), (-18.5, 0, 6.05)


ROOTS = False                     # "refined": closed roots under spikes, claws and horns; soft folds at chest and legs
BULK = 0.88                       # size of the muscle groups
MUZZLE = 0.62                     # length of the snout in front of the eyes


def hd(f, side, u, *radii):
    """Head and jaw bone positions."""
    g = f - 6.75
    if g > 1.15:
        g = 1.15 + (g - 1.15) * MUZZLE
    v = HEAD_TILT @ Vector((side * 1.50, -g * 1.20, (u - 11.05) * 1.45))
    return (HEAD_AT[0] - v.y, v.x, HEAD_AT[2] + v.z,
            *[q * k for q, k in zip(radii, (1.50, 1.45))])


def hv(x, y, z):
    """A direction on the head, tilted with it."""
    return HEAD_TILT @ Vector((x, y, z))


# The head is a separate mesh made from flat planes. Positions are (forward, side, up) from HEAD_AT.
HINGE = (.42, -.435)                                              # jaw joint (forward, up)
SNOUT = .84                       # length of the muzzle in front of the eyes
JAW_OPEN = math.radians(9)                                        # modelled a little open
# forward, crown height, then crown edge, cheek and lip as (side, up), and underside height
SKULL = [(-.95, .70, .60, .62, 1.05, .15, .95, -.50, -.70), (-.10, 1.02, .82, .98, 1.46, .30, 1.38, -.58, -.75),
         (.65, 1.08, .98, 1.08, 1.46, .28, 1.32, -.54, -.62), (1.25, .96, .98, 1.02, 1.22, .22, 1.20, -.48, -.55),
         (1.85, .86, .70, .80, 1.10, .12, 1.12, -.48, -.52), (2.50, .74, .62, .68, 1.02, .06, 1.06, -.50, -.52),
         (3.05, .60, .56, .53, .95, .02, .99, -.54, -.54), (3.50, .36, .42, .28, .76, -.10, .80, -.60, -.58),
         (3.82, -.06, .26, -.10, .46, -.24, .48, -.54, -.54)]
JAW = [(-.35, -.50, .95, -.50, 1.24, -.70, .95, -1.30, -1.38), (.55, -.56, 1.0, -.56, 1.26, -.74, 1.02, -1.42, -1.50),
       (1.50, -.60, .90, -.60, 1.08, -.76, .90, -1.40, -1.48), (2.50, -.62, .80, -.62, .98, -.76, .80, -1.32, -1.38),
       (3.15, -.62, .70, -.62, .88, -.78, .70, -1.30, -1.36), (3.48, -.66, .40, -.66, .52, -.78, .42, -1.00, -1.04)]


def H(f, side, u, jaw=False):
    """Head position to model position; jaw parts are turned open around the hinge."""
    if jaw:
        a, b = f - HINGE[0], u - HINGE[1]
        c, q = math.cos(JAW_OPEN), math.sin(JAW_OPEN)
        f, u = HINGE[0] + a * c + b * q, HINGE[1] - a * q + b * c
    f = min(f, 1.6) + max(0, f - 1.6) * SNOUT
    return P(*HEAD_AT) + HEAD_TILT @ Vector((side, -f, u))


def on_head(p):
    v = HEAD_TILT.transposed() @ (p - P(*HEAD_AT))
    return min(-v.y, 1.6) + max(0, -v.y - 1.6) / SNOUT, v.x, v.z


def jaw_share(p):
    """How much a point follows the jaw: everything below the line of the mouth."""
    f, _, u = on_head(p)
    a = f - HINGE[0]
    soft = .05 + .40 * (1 - smooth(0, 1.0, a))
    return (1 - smooth(-soft, soft, u - HINGE[1] + .13 + .08 * a)) * smooth(-.6, .6, a)


def leg_front(s):
    if TUCKED:                                        # folded under the chest
        return [(3.1, s * 1.6, 6.6, 1.22, 1.50), (2.0, s * 2.15, 5.3, 1.10, 1.40), (.5, s * 2.35, 4.75, .82, 1.00),
                (1.5, s * 2.3, 4.15, .60, .66), (2.5, s * 2.25, 3.95, .54, .52), (3.0, s * 2.25, 3.85, .76, .38)]
    k = 0.75 if s > 0 else -0.95                      # near and far legs are staggered
    return [(3.1, s * 1.6, 6.9, 1.22, 1.62), (2.8 + k * .3, s * 2.2, 5.3, 1.12, 1.48),
            (2.0 + k * .8, s * 2.5, 3.75, .84, 1.02), (2.45 + k, s * 2.5, 2.05, .59, .67),
            (2.9 + k, s * 2.52, .92, .56, .56), (3.25 + k, s * 2.52, .40, .82, .38)]


def leg_back(s):
    if TUCKED:                                        # trailing beside the tail
        return [(-4.7, s * 1.35, 6.0, 1.28, 1.70), (-5.1, s * 1.9, 5.2, 1.20, 1.55), (-5.5, s * 2.15, 4.35, .96, 1.15),
                (-7.0, s * 2.15, 4.2, .64, .76), (-8.2, s * 2.1, 4.3, .54, .58), (-9.1, s * 2.1, 4.2, .52, .44),
                (-9.7, s * 2.1, 4.1, .74, .36)]
    k = -0.95 if s > 0 else 0.75
    return [(-4.7, s * 1.35, 6.2, 1.28, 1.80), (-4.2 + k * .3, s * 1.95, 4.95, 1.24, 1.72),
            (-3.3 + k * .8, s * 2.35, 3.5, .96, 1.22), (-4.6 + k, s * 2.35, 2.25, .64, .78),
            (-5.3 + k, s * 2.35, 1.38, .58, .66), (-4.75 + k, s * 2.38, .54, .64, .52),
            (-4.4 + k, s * 2.4, .38, .78, .38)]


def wing_points(s):
    """Half-open wing: arm back and up, forearm to a high wrist, fingers swept back."""
    if FLIGHT:                                        # fully open, see WINGS
        o = WINGS[WING]
        side = lambda q: (q[0], s * q[1], q[2])
        sh, el, wr = (1.4, s * 1.7, 8.1), side(o["el"]), side(o["wr"])
        return sh, el, wr, [spline([wr, side(mid), side(tip)], 12) for tip, mid in o["fingers"]]
    d = 0.0 if s > 0 else -0.8
    sh, el, wr = (1.3, s * 1.7, 8.0), (-1.9 + d, s * 3.1, 10.9), (1.2 + d, s * 4.1, 12.6)
    tips = [(-10.6 + d, s * 5.4, 8.0), (-9.6 + d, s * 5.6, 5.5), (-7.5 + d, s * 5.1, 4.0),
            (-5.2 + d, s * 4.2, 4.0)]
    lift = [1.35, .95, .55, .20]
    fingers = []
    for (tf, ts, tu), up in zip(tips, lift):
        mid = (wr[0] * .5 + tf * .5, s * 5.0, wr[2] * .5 + tu * .5 + up)
        fingers.append(spline([wr, mid, (tf, ts, tu)], 12))
    return sh, el, wr, fingers


def body_mesh(coll, mats):
    m = Mesh()
    m.tube(TORSO, 28, 8)
    m.tube(TAIL, 20, 8)
    m.tube(NECK, 24, 8)
    m.ball(MACE, (.95, .95, .95))
    for s in (1, -1):
        m.tube(leg_front(s), 18, 7)
        m.tube(leg_back(s), 18, 7)
        fk, bk = (.75, -.95) if s > 0 else (-.95, .75)
        for f, w, u, size in (                                   # muscle groups
                (2.7, 1.70, 7.55, (1.90, 1.25, 1.80)),           # shoulder
                (3.5 + fk * .3, 2.75, 5.95, (1.05, .72, 1.45)),  # front of the upper arm
                (1.7 + fk * .4, 2.75, 5.35, (1.00, .75, 1.55)),  # back of the upper arm
                (2.05 + fk * .9, 2.95, 3.25, (.95, .62, 1.10)),  # forearm
                (3.5, 1.15, 5.95, (1.60, 1.20, 1.55)),           # chest
                (0.3, 1.75, 6.75, (2.30, .85, 1.55)),            # side of the back
                (4.4, 1.30, 8.35, (1.90, .85, 1.15)),            # base of the neck
                (-4.6, 1.30, 6.45, (2.05, 1.20, 1.75)),          # haunch
                (-3.5 + bk * .4, 2.55, 4.75, (1.25, .82, 1.70)), # front of the thigh
                (-5.1 + bk * .4, 2.40, 4.85, (1.00, .78, 1.45)), # back of the thigh
                (-4.35 + bk * .9, 2.75, 2.95, (.80, .55, 1.05))):  # calf
            if not (TUCKED and w > 2.3):                         # limb muscles belong to the standing pose
                m.ball(P(f, s * w * .96, u), [q * BULK for q in size])
        for foot, k in ((leg_front(s)[-1], 1), (leg_back(s)[-1], -1 if TUCKED else 1)):       # k: way the toes point
            low = foot[2] if TUCKED else .40
            for t in (-.34, -.11, .12, .34):
                m.tube([(foot[0] - .1 * k, foot[1] + t * 1.0, low - .02, .25, .25),
                        (foot[0] + k * (.60 - abs(t) * .5), foot[1] + t * 1.95, low - .04, .22, .25),
                        (foot[0] + k * (1.50 - abs(t) * .9), foot[1] + t * 2.8, low - .18, .20, .20)], 10, 4)
        if FLIGHT:                                               # arm grows out of the body, with its muscles
            sh, el, wr, _ = wing_points(s)
            z = WINGS[WING].get("arm", 1.0)
            on = lambda a, b, k, f=0, u=0: [q + (w - q) * k + e for q, w, e in zip(a, b, (f, 0, u))]
            lean = WINGS[WING].get("lean")
            if lean:                                             # muscle at the shoulder, then sinew and bone
                m.tube([(.9, s * .5, 7.5, 1.7, 1.75), (*sh, 1.42, 1.50), (*on(sh, el, .28, 0, .10), 1.02 * z, 1.10 * z), (*on(sh, el, .60, 0, .06), .66 * z, .74 * z), (*on(sh, el, .86), .47 * z, .52 * z), (*el, .47 * z, .50 * z),
                        (*on(el, wr, .10), .50 * z, .54 * z), (*on(el, wr, .28, 0, .05), .54 * z, .58 * z), (*on(el, wr, .60), .37 * z, .41 * z), (*on(el, wr, .85), .31 * z, .34 * z), (*wr, .38 * z, .42 * z)], 18, 7)
            else:
              m.tube([(.9, s * .5, 7.5, 1.7, 1.75), (*sh, 1.50, 1.62), (*on(sh, el, .35, 0, .12), 1.02 * z, 1.16 * z),
                    (*on(sh, el, .72, 0, .08), .70 * z, .80 * z), (*el, .50 * z, .56 * z)], 18, 7)
            if not lean:
              m.tube([(*el, .50 * z, .56 * z), (*on(el, wr, .30, 0, .06), .60 * z, .68 * z), (*on(el, wr, .70), .40 * z, .45 * z), (*wr, .36 * z, .40 * z)], 16, 7)
            m.ball(P(*on(sh, el, .10, .35, .35)), (1.45, 1.35 * z, 1.15 * z))         # top of the shoulder
            m.tube([(3.0, s * .5, 6.3, 1.3, 1.0), (2.5, s * 1.45, 6.75, 1.25, .95), (*on(sh, el, .22, .45, -.45), 1.0 * z, .85 * z),
                    (*on(sh, el, .55, .1, -.12), .55 * z, .50 * z)], 16, 7)           # chest muscle that pulls the wing down
            m.ball(P(*on(sh, el, .30 if lean else .42, -.35 if lean else -.45, .05)), (.75 * z, (1.1 if lean else 1.35) * z, .80 * z))          # back of the upper arm
            m.tube([(-3.8, s * .75, 7.35, .35, .30), (-1.9, s * .95, 7.75, .85, .62), (0, s * 1.2, 7.95, 1.1, .85),
                    (*sh, 1.0, 1.0)], 14, 7)                                  # shoulder blade
            m.ball(P(*wr), (.46 * z, .42 * z, .46 * z))
    # Thick ridges of scale where the neck meets the shoulders
    for k in (.10, .17, .24):
        p, t, up, h, w = curve_at(NECK, k)
        a, b = p + up * h * .62, p + up * h * 1.02
        m.tube([(-a.y, -w * .80, a.z, .14, .20), (-b.y, 0, b.z, .19, .28), (-a.y, w * .80, a.z, .14, .20)], 10, 6)
    ob = m.object("GEO_tairn_body", coll, mats)
    bpy.context.view_layer.objects.active = ob
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", VOXEL, True
    q = ob.modifiers.new("s", "SMOOTH")
    q.factor, q.iterations = 0.5, 4
    with bpy.context.temp_override(object=ob, active_object=ob):
        for name in ("r", "s"):
            bpy.ops.object.modifier_apply(modifier=name)
    # Loose skin, muscle and rough hide, pushed along the surface
    me = ob.data
    normals = [n.vector.copy() for n in me.vertex_normals]
    for v, n in zip(me.vertices, normals):
        p = v.co
        head = smooth(-.2, .7, (p - P(*HEAD_AT)).dot(HEAD_TILT @ Vector((0, -1, 0))))
        # Broad plates along the throat, chest and belly
        under = smooth(.35, .75, n.dot(Vector((0, -.55, -.83)))) * smooth(4.2, 5.0, p.z) * (1 - head) * (1 - smooth(6.5, 7.5, p.y))
        if FLIGHT:
            under *= 1 - smooth(2.0, 2.8, abs(p.x))            # no belly plates under the arms
        along = (p.z * 1.25 - p.y * .75) * 1.55
        plate = under * ((along % 1.0) ** 2 * .085)
        big = noise.noise(p * 0.9) * 0.085 + noise.noise(p * 2.3) * 0.050
        folds = math.sin(-p.y * 7.0 + noise.noise(p * 1.1) * 3.0) * 0.012
        d = noise.voronoi(Vector((p.x * 3.6, p.y * 2.9, p.z * 3.6)))[0]
        v.co = p + n * (plate * (1 - head) + (big + folds) * (1 - .7 * head) + (1 - .8 * under) * (min(.5, d[1] - d[0]) - .2) * 0.075 * (1 - .4 * head))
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


def details(coll, mats, body):
    """Spikes, claws, teeth, horns and eyes: rigid pieces that follow the nearest bone."""
    m = Mesh()
    back = Vector((0, 1, 0))
    n = 17
    for i in range(n):                                            # neck mane
        k = .27 + .70 * i / (n - 1)
        p, t, up, h, w = curve_at(NECK, k)
        size = .80 + .50 * math.sin(math.pi * min(1, .15 + k * .85)) + random.uniform(-.07, .09)
        m.spike(p + up * h * .90, up - t * .35, size * .80, .25, -t * .10, flat=.6)
        for s in (1, -1):
            q = p + up * h * .66 + Vector((s * w * .62, 0, 0))
            m.spike(q + t * .12, up - t * .95 + Vector((s * .55, 0, 0)), size * .52, .15, -t * .25, flat=.7)
    for i in range(12):                                           # back, behind the wings
        k = .47 + .53 * i / 11
        p, t, up, h, w = curve_at(TORSO, k)
        m.spike(p + up * h * .95, up + t * .8, 1.0 + random.uniform(-.14, .14), .25, t * .25, flat=.55)
    for i in range(24):                                           # tail
        k = .10 + .84 * i / 23
        p, t, up, h, w = curve_at(TAIL, k)
        m.spike(p + up * h * .93, up + t * .9, .95 - .42 * k, .21 - .07 * k, t * .2, flat=.55)
    # Small spikes scattered over the skin, spaced apart and lying back like the scales
    normals = [n.vector.copy() for n in body.data.vertex_normals]
    order = list(range(len(normals)))
    random.shuffle(order)
    taken = []
    for i in order:
        p, n = body.data.vertices[i].co, normals[i]
        f, side, u = -p.y, abs(p.x), p.z
        if side < .35 or (p - P(*HEAD_AT)).dot(HEAD_TILT @ Vector((0, -1, 0))) > -.3:
            continue
        if f > 3.2 and u > 7.4:                                   # sides of the neck
            ok, gap, long = n.z > -.15, .62, .42
        elif f < -6.4:                                            # sides of the tail
            ok, gap, long = n.z > -.1, .70, .36
        elif u > 5.6:                                             # shoulders, back and haunches
            ok, gap, long = n.z > .15 and side > .9, .85, .40
        elif 1.2 < u < 5.2:                                       # back edge of arms and legs
            ok, gap, long = n.y > .72 and side > 1.7, .62, .46
        else:
            continue
        if not ok or any((p - q).length_squared < gap * gap for q in taken):
            continue
        taken.append(p.copy())
        k = random.uniform(.7, 1.25)
        if ROOTS and n.y < -.3 and 1 < f < 8 and side < 4.2 and u > 5:               # on the front of chest and shoulders they point at us and look like holes
            continue
        m.spike(p.copy(), n * .75 + back * .85 + Vector((0, 0, .15)), long * k, .085 * k, back * .15, sides=6)
    print("small spikes", len(taken))
    for i in range(26):                                           # morningstar
        z = 1 - 2 * (i + .5) / 26
        a = i * 2.39996
        d = Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
        if d.dot((MACE_NECK - MACE).normalized()) < .78:
            m.spike(MACE + d * .84, d, 1.02 + random.uniform(-.12, .16), .28)
    for s in (1, -1):
        for foot, big, k in ((leg_front(s)[-1], 1.0, 1), (leg_back(s)[-1], .9, -1 if TUCKED else 1)):
            for t in (-.34, -.11, .12, .34):
                m.spike(P(foot[0] + k * (1.52 - abs(t) * .9), foot[1] + t * 2.85, (foot[2] if TUCKED else .40) - .14),
                        Vector((t * .3, -k, -.12)), 1.25 * big, .22, Vector((0, 0, -.30)))
        _, el, wr, _ = wing_points(s)
        big = WINGS[WING].get("arm", 1.0) if FLIGHT else 1.0
        m.spike(P(*wr), Vector((s * .15, -.80, .62)), 1.6 * big, .34 * big, Vector((0, -.05, -.62)))
        m.spike(P(*el), Vector((s * .1, 1, .1)), .6, .18)
    return m.object("GEO_tairn_details", coll, mats), m.anchor


def loft(m, rows, jaw=False):
    """Head block from flat planes: eight corners at each step along the head."""
    rows = spline([list(k) for k in rows], 3)
    start = len(m.v)
    for f, top, ew, eh, sw, sh, lw, lh, low in rows:
        for w, u in ((0, top), (ew, eh), (sw, sh), (lw, lh), (0, low), (-lw, lh), (-sw, sh), (-ew, eh)):
            m.v.append(H(f, w, u, jaw))
            m.anchor.append(None)
    for i in range(len(rows) - 1):
        for k in range(8):
            a, b = start + i * 8 + k, start + i * 8 + (k + 1) % 8
            m.f.append((a, b, b + 8, a + 8))
    m.f += [tuple(start + k for k in reversed(range(8))), tuple(len(m.v) - 8 + k for k in range(8))]
    m.mat += [0] * (len(m.f) - len(m.mat))


def head(coll, mats, rig):
    """Broad, wedge-shaped reptile head: one skin mesh and one mesh of plates, horns, teeth and eyes."""
    def bar(keys, jaw=False, sides=8):
        m.tube([(-q.y, q.x, q.z, a, b) for q, a, b in ((H(*k[:3], jaw), *k[3:]) for k in keys)], sides, 5)

    m = Mesh()
    loft(m, SKULL)
    loft(m, JAW, True)
    for s in (1, -1):
        bar([(-.35, s * 1.05, 1.02, .24, .20), (.60, s * 1.12, 1.16, .30, .22), (1.40, s * 1.12, .94, .32, .21),
             (2.0, s * .84, .78, .22, .18), (2.8, s * .54, .68, .12, .11)])                 # heavy brow, running down the snout
        bar([(-.4, s * 1.40, .02, .26, .30), (.55, s * 1.42, .06, .24, .26), (1.35, s * 1.16, -.04, .16, .18),
             (2.2, s * .98, -.12, .10, .12)])                                                # cheekbone
        bar([(1.6, s * 1.10, -.42, .10, .10), (2.6, s * 1.00, -.45, .11, .10), (3.3, s * .82, -.50, .11, .10),
             (3.66, s * .34, -.46, .10, .10)])                                               # upper lip
        m.ball(H(.15, s * 1.10, -.72), (.80, .44, .62))                                      # jaw muscle
        m.ball(H(3.22, s * .50, .42), (.30, .24, .22))                                       # nostril mound
    ob = m.object("GEO_tairn_head", coll, mats)
    bpy.context.view_layer.objects.active = ob
    q = ob.modifiers.new("r", "REMESH")
    q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", .058, True
    q = ob.modifiers.new("s", "SMOOTH")
    q.factor, q.iterations = 0.5, 3
    with bpy.context.temp_override(object=ob, active_object=ob):
        for name in ("r", "s"):
            bpy.ops.object.modifier_apply(modifier=name)
    me = ob.data
    normals = [n.vector.copy() for n in me.vertex_normals]
    for v, n in zip(me.vertices, normals):
        p = v.co.copy()
        f, w, u = on_head(p)
        socket = 1 - smooth(.10, .40, math.dist((f, abs(w), u), (1.47, 1.12, .52)))
        nose = 1 - smooth(.04, .15, math.dist((f, abs(w), u), (3.42, .64, .46)))
        d = noise.voronoi(p * 3.4)[0]
        rough = (min(.4, d[1] - d[0]) - .16) * .07 + noise.noise(p * 1.6) * .05
        v.co = p - n * (socket * .17 + nose * .16) + n * rough * (1 - socket)
    me.update()

    # Overlapping plates, small on the snout and large towards the back
    m = Mesh()
    normals = [n.vector.copy() for n in me.vertex_normals]
    order = list(range(len(normals)))
    random.shuffle(order)
    taken = []
    along = HEAD_TILT @ Vector((0, 1, 0))
    for i in order:
        p, n = me.vertices[i].co, normals[i]
        f, w, u = on_head(p)
        jaw = jaw_share(p)
        if f < -.75 or f > 3.55 or .02 < jaw < .98 or math.dist((f, abs(w), u), (1.47, 1.12, .52)) < .33:
            continue
        a = f - HINGE[0]
        if a > .5 and abs(u - HINGE[1] + .13 + .08 * a) < .20 + .06 * a or abs(n.dot(along)) > .8:
            continue
        size = (.30 - .055 * max(0, f)) * random.uniform(.88, 1.12)
        if any((p - q).length_squared < (size + z) ** 2 * .30 for q, z in taken):
            continue
        taken.append((p.copy(), size))
        t = (along - n * along.dot(n)).normalized()
        side = n.cross(t)
        start = len(m.v)
        for x, y, z in ((-.75, 0, -.10), (-.45, .52, -.10), (.25, .60, -.02), (.95, 0, .16), (.25, -.60, -.02),
                        (-.45, -.52, -.10), (-.15, 0, .17), (.50, 0, .24)):
            m.v.append(p + (t * x + side * y + n * z) * size)
            m.anchor.append(p.copy())
        for q in ((0, 1, 6), (1, 2, 6), (2, 7, 6), (2, 3, 7), (3, 4, 7), (4, 6, 7), (4, 5, 6), (5, 0, 6)):
            m.f.append(tuple(start + k for k in q))
            m.mat.append(0)
    print("head plates", len(taken))
    for s in (1, -1):
        # Horns and spikes: artistic choice, swept back along the line of the neck
        for (f, w, u), d, long, thick, curl in (
                ((.05, .78, 1.02), (.26, 1, .16), 3.5, .43, .34), ((-.15, 1.20, .72), (.46, 1, .02), 2.5, .33, .30),
                ((.45, .34, 1.08), (.10, 1, .42), 1.5, .22, .10)):
            m.spike(H(f + .30, s * (w - .06), u - .16), hv(s * d[0], *d[1:]), long + .3, thick, hv(-s * .05, 0, curl), mat=4, sides=12)
        for i, (f, w, u, long) in enumerate(((-.30, 1.42, .38, 1.45), (-.25, 1.48, .08, 1.30), (-.20, 1.46, -.24, 1.10),
                                             (-.10, 1.36, -.56, .90))):
            m.spike(H(f, s * w, u), hv(s * .42, 1, .05 - .12 * i), long, .20, hv(0, 0, .08))
        for f, w, u, long in ((1.15, 1.16, 1.14, .50), (.70, 1.20, 1.24, .62), (.25, 1.18, 1.18, .72)):
            m.spike(H(f, s * w, u), hv(s * .30, 1, .50), long, .15)                          # along the brow
        for i in range(5):
            m.spike(H(.35 + i * .60, s * (1.02 - i * .09), -1.38 + i * .055, True), hv(s * .35, .9, -.50), .56 - i * .07, .13)
        for i in range(8):                                                                   # teeth
            f = 1.75 + i * .235
            w = 1.07 - (f - 1.75) * .10 if f < 3.2 else .90 - (f - 3.2) * 1.4
            m.spike(H(f, s * w, -.50), hv(s * .10, .10, -1), (.24, .18, .30, .20, .24, .20, .42, .26)[i], .065, mat=2, sides=6)
            if i < 7:
                m.spike(H(f + .10, s * (w - .24), -.62, True), hv(s * .05, .05, 1), (.16, .20, .15, .18, .16, .30, .18)[i], .05, mat=2, sides=6)
        eye = H(1.50, s * 1.00, .50)
        m.ball(eye, (.165, .14, .145), mat=3)
        out = hv(s * .86, -.48, .05).normalized()
        m.ball(eye + out * .112, (.034, .050, .10), mat=1, seg=10, rings=8)                 # slit pupil
    for i in range(4):
        m.spike(H(.95 - i * .42, 0, 1.02 + .03 * i), hv(0, 1, .75), .45 + .13 * i, .15, flat=.6)
    det = m.object("GEO_tairn_head_details", coll, mats)
    for o, at in ((ob, [v.co for v in me.vertices]), (det, m.anchor)):
        remember_rest(o)
        groups = [o.vertex_groups.new(name=n) for n in ("head", "jaw")]
        for i, p in enumerate(at):
            k = jaw_share(p)
            k = round(k) if o is det else k
            groups[0].add([i], 1 - k, "REPLACE")
            groups[1].add([i], k, "REPLACE")
        o.parent = rig
        o.modifiers.new("Armature", "ARMATURE").object = rig
    return ob, det


def share(ob, lists):
    """Give every point its own list of (bone, weight)."""
    for i, pairs in enumerate(lists):
        for name, w in pairs:
            if w > .004:
                (ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)).add([i], w, "ADD")


def open_wing(coll, mats, s):
    """Fully open wing. Each point is tied to the bones beside it, so the skin folds without tearing."""
    o, x = WINGS[WING], "L" if s > 0 else "R"
    sh, el, wr, fingers = wing_points(s)

    def at(line, k):
        q = min(len(line) - 2, int(k * (len(line) - 1)))
        return P(*line[q][:3]).lerp(P(*line[q + 1][:3]), k * (len(line) - 1) - q)

    def finger(i, k, w=1.0):                                      # the outer half of a finger bends late
        tip = smooth(.25, .80, k)
        return [(f"wing_finger_{i + 1}.{x}", w * (1 - tip)), (f"wing_tip_{i + 1}.{x}", w * tip)]
    m, ties = Mesh(), []
    for i, c in enumerate(fingers):
        big = (.34, .27, .25, .25)[i] * o["thick"]
        keys = []
        for j in range(0, 25, 2):
            k = j / 24
            knuckle = .05 * math.exp(-((k - .5) / .05) ** 2)
            q = big * (1 - .80 * k ** .8) + knuckle
            keys.append((*c[j], q, q * 1.1))
        start, rows = len(m.v), spline(keys, 2)
        for a, q in enumerate(rows):                              # own tube: Mesh.tube twists when it points sideways
            t = (P(*rows[min(a + 1, len(rows) - 1)][:3]) - P(*rows[max(a - 1, 0)][:3])).normalized()
            across = t.cross(Vector((0, 0, 1))).normalized()
            for b in range(10):
                g = math.tau * b / 10
                m.v.append(P(*q[:3]) + across * math.cos(g) * q[3] + across.cross(t) * math.sin(g) * q[4])
                m.anchor.append(P(*q[:3]))
                ties.append(finger(i, a / (len(rows) - 1)))
        m.f += [(start + a * 10 + b, start + a * 10 + (b + 1) % 10, start + a * 10 + 10 + (b + 1) % 10, start + a * 10 + 10 + b)
                for a in range(len(rows) - 1) for b in range(10)]
        m.f += [tuple(range(start + 9, start - 1, -1)), tuple(range(len(m.v) - 10, len(m.v)))]
        m.mat += [0] * ((len(rows) - 1) * 10 + 2)
    bones = m.object(f"GEO_tairn_wing_{x}", coll, mats)
    share(bones, ties)

    verts, faces, ties = [], [], []

    def sheet(nu, nv, point, tie):
        start = len(verts)
        for i in range(nu + 1):
            for j in range(nv + 1):
                verts.append(point(i / nu, j / nv))
                ties.append(tie(i / nu, j / nv))
        faces.extend((start + i * (nv + 1) + j, start + i * (nv + 1) + j + 1, start + (i + 1) * (nv + 1) + j + 1,
                      start + (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv))

    for n in range(3):                                            # skin between the fingers
        def reach(u, t, n=n):
            q = 1 - o["scallop"] * math.sin(math.pi * t) ** .8
            if s > 0:                                             # old tears on the scarred wing
                q -= o.get("scars", 1) * sum(d * .75 * math.exp(-((t - c) / w) ** 2) for c, w, d in SCARS.get(n, ()))
            return u * (q + noise.noise(Vector((t * 9, n * 3.1, s))) * .012 * math.sin(math.pi * t))

        def point(u, t, n=n):
            k = reach(u, t)
            p = at(fingers[n], k).lerp(at(fingers[n + 1], k), t)
            p.z += math.sin(math.pi * t) * (.60 * math.sin(math.pi * min(1, k) ** .8) + .03 * math.sin(k * 23 + t * 4))
            return p
        sheet(30, 20, point, lambda u, t, n=n: finger(n, reach(u, t), 1 - t) + finger(n + 1, reach(u, t), t))

    # One sheet from the last finger, behind the whole arm, to the flank and hip
    hip = P(o["hip"][0], s * o["hip"][1], o["hip"][2])
    root = P(1.2, s * 1.2, 7.9)
    flank = [P(*q) for q in spline([(1.2, s * 1.2, 7.9), (-2.0, s * 1.25, 7.5), (o["hip"][0], s * o["hip"][1], o["hip"][2])], 12)]
    arm, tip = [P(*wr), P(*el), P(*sh)], P(*fingers[3][-1])
    bend = (arm[0] - arm[1]).length / ((arm[0] - arm[1]).length + (arm[1] - arm[2]).length)

    def front(t):
        if t < bend:
            return arm[0].lerp(arm[1], t / bend)
        return arm[1].lerp(root, (t - bend) / (1 - bend))

    def rear(t):
        return tip.lerp(hip, t) + Vector((0, -1, .12)) * o["scallop"] * 14 * math.sin(math.pi * t) ** .85

    def along(u):
        q = min(len(flank) - 2, int(u * (len(flank) - 1)))
        return flank[q].lerp(flank[q + 1], u * (len(flank) - 1) - q)

    def inner(u, t):
        p = front(t) * (1 - u) + rear(t) * u + at(fingers[3], u) * (1 - t) + along(u) * t
        p -= (arm[0] * (1 - t) + root * t) * (1 - u) + (tip * (1 - t) + hip * t) * u
        p.z += math.sin(math.pi * t) * (.55 * math.sin(math.pi * u ** .8) + .03 * math.sin(u * 19 + t * 5))
        return p

    def inner_tie(u, t):
        a, b, c = (smooth(m0 + (m1 - m0) * u - w0 - (w1 - w0) * u, m0 + (m1 - m0) * u + w0 + (w1 - w0) * u, t)
                   for m0, m1, w0, w1 in ((.05, .30, .05, .30), (bend, .52, .07, .32), (.90, .74, .09, .26)))
        b, c = min(a, b), min(a, b, c)
        return finger(3, u, 1 - a) + [(f"wing_fore.{x}", a - b), (f"wing_arm.{x}", b - c), ("chest", c)]
    sheet(34, 40, inner, inner_tie)

    # Skin in front of the arm, from the base of the neck to the wrist
    neck = P(3.4, s * 1.2, 8.0)

    def fore(u, t):
        edge = neck.lerp(arm[0], t) + (Vector((0, 1.0 if o.get("lean") else .75, -.10)) * math.sin(math.pi * t))
        back = root.lerp(arm[1], t / (1 - bend)) if t < 1 - bend else arm[1].lerp(arm[0], (t - 1 + bend) / bend)
        return edge.lerp(back, u) + Vector((0, 0, .22 * math.sin(math.pi * u) * math.sin(math.pi * t)))

    def fore_tie(u, t):
        a, b = 1 - smooth(.0, .30, t), smooth(1 - bend - .10 - .2 * (1 - u), 1 - bend + .10 + .2 * (1 - u), t)
        b = min(b, 1 - a)
        return [("chest", a), (f"wing_arm.{x}", 1 - a - b), (f"wing_fore.{x}", b)]
    sheet(8, 24, fore, fore_tie)
    me = bpy.data.meshes.new("skin")
    me.from_pydata(verts, [], faces)
    me.materials.append(mats[0])
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    skin = bpy.data.objects.new(f"GEO_tairn_skin_{x}", me)
    coll.objects.link(skin)
    share(skin, ties)
    return bones, skin


def wing(coll, mats, s):
    sh, el, wr, fingers = wing_points(s)
    m = Mesh()
    m.tube([(*sh, 1.20, 1.60), ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2, (sh[2] + el[2]) / 2 + .15, .80, 1.04),
            (*el, .46, .54)], 14, 7)
    m.tube([(*el, .48, .56), ((el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2, (el[2] + wr[2]) / 2 + .12, .52, .68),
            (*wr, .32, .36)], 14, 7)
    m.ball(P(*wr), (.40, .37, .40))
    for i, c in enumerate(fingers):
        w = len(c) - 1
        m.tube([(*c[j], .19 * (1 - .78 * j / w), .19 * (1 - .78 * j / w)) for j in range(0, w + 1, 3)], 10, 3)
    ob = m.object(f"GEO_tairn_wing_{'L' if s > 0 else 'R'}", coll, mats)
    # Skin between the fingers, with a scalloped edge
    body_line = spline([el, (-4.0, s * 2.4, 8.4), (-4.4, s * 1.9, 7.2), (-4.4, s * 2.0, 6.0)], 8)
    lines = fingers + [body_line]
    verts, faces = [], []
    for a, b in zip(lines, lines[1:]):
        nu, nv, start, last = 26, 14, len(verts), b is body_line
        for i in range(nu + 1):
            for j in range(nv + 1):
                t = j / nv
                u = i / nu
                reach = 1 - (.17 if not last else .12) * math.sin(math.pi * t) ** .8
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
                p.x += s * (.30 * math.sin(math.pi * t) * math.sin(math.pi * u)
                            + .035 * math.sin(u * 23 + t * 4) * math.sin(math.pi * t))
                verts.append(p)
        for i in range(nu):
            for j in range(nv):
                q = start + i * (nv + 1) + j
                faces.append((q, q + 1, q + nv + 2, q + nv + 1))
    # Skin between the upper arm and the flank, so that no gap shows behind the arm
    start = len(verts)
    for i in range(13):
        k = i / 12 * 1.05                                         # reach a little past the seam, so no light leaks
        low = P(.6, s * 1.9, 7.2).lerp(P(*body_line[-1]), k)
        high = P(*sh).lerp(P(*el), k)
        for j in range(9):
            q = high.lerp(low, j / 8)
            at = j / 8 * (len(body_line) - 1)                     # meet the wing skin exactly
            n0 = min(int(at), len(body_line) - 2)
            edge = P(*body_line[n0]).lerp(P(*body_line[n0 + 1]), at - n0)
            q += (edge - P(*el).lerp(P(*body_line[-1]), j / 8)) * k
            q.x += s * .22 * math.sin(math.pi * j / 8) * (1 - k)
            verts.append(q)
    faces += [(start + i * 9 + j, start + i * 9 + j + 1, start + i * 9 + j + 10, start + i * 9 + j + 9)
              for i in range(12) for j in range(8)]
    # Front skin between shoulder, elbow and wrist
    start = len(verts)
    for i in range(9):
        a = P(*sh).lerp(P(*wr), i / 8) + Vector((0, .5 * math.sin(math.pi * i / 8), 0))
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
    bone("hips", (-3.4, 0, 6.5), (-5.8, 0, 5.85), "root", 1.7)
    bone("spine", (-3.4, 0, 6.5), (0, 0, 6.5), "root", 1.9)
    bone("chest", (0, 0, 6.5), (3.9, 0, 6.8), "spine", 2.3)
    n = spline(NECK, 1)
    parent = "chest"
    for i in range(1, 5):
        bone(f"neck_{i}", n[i - 1] if i > 1 else (3.7, 0, 7.4), n[i], parent, n[i][4] * 1.1)
        parent = f"neck_{i}"
    bone("neck_5", n[4], HEAD_AT, "neck_4", 1.0)
    bone("head", HEAD_AT, hd(10.0, 0, 10.6), "neck_5", 1.05)
    bone("jaw", hd(7.1, 0, 10.75), hd(9.8, 0, 10.1), "head", .40)
    parent = "hips"
    for i in range(len(TAIL) - 1):
        a, b, c = TAIL[i], TAIL[i + 1], None
        bone(f"tail_{i + 1}", a, b, parent, a[4])
        parent = f"tail_{i + 1}"
    bone("tail_mace", TAIL[-1], TAIL_END, parent, .95)
    for s, x in ((1, "L"), (-1, "R")):
        for kind, keys, cuts, par in (("front", leg_front(s), (0, 2, 3, 5), "spine"),
                                      ("back", leg_back(s), (0, 2, 4, 6), "hips")):
            parent = par
            for part, a, b in (("upper", cuts[0], cuts[1]), ("lower", cuts[1], cuts[2]), ("foot", cuts[2], cuts[3])):
                bone(f"{kind}_{part}.{x}", keys[a], keys[b], parent, keys[a][4])
                parent = f"{kind}_{part}.{x}"
        sh, el, wr, fingers = wing_points(s)
        bone(f"wing_arm.{x}", sh, el, "chest", .9 if FLIGHT else .4)
        bone(f"wing_fore.{x}", el, wr, f"wing_arm.{x}", .5 if FLIGHT else .3)
        for i, c in enumerate(fingers):
            if FLIGHT:                                            # two joints, so that a finger can curve
                bone(f"wing_finger_{i + 1}.{x}", c[0], c[12], f"wing_fore.{x}", .3)
                bone(f"wing_tip_{i + 1}.{x}", c[12], c[-1], f"wing_finger_{i + 1}.{x}", .3)
                continue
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


def soft_elbow(ob, rig):
    """The arm bends in a smooth curve instead of a kink: weights change gradually from upper arm to forearm."""
    for x in "LR":
        up, low = (ob.vertex_groups[f"wing_{n}.{x}"].index for n in ("arm", "fore"))
        a, b = rig.data.bones[f"wing_arm.{x}"], rig.data.bones[f"wing_fore.{x}"]
        u, w = (a.tail_local - a.head_local).normalized(), (b.tail_local - b.head_local).normalized()
        across = (u + w).normalized()                            # plane through the elbow that halves the angle
        for v in ob.data.vertices:
            g = {q.group: q.weight for q in v.groups}
            both = g.get(up, 0) + g.get(low, 0)
            if both > .05 and (v.co - a.tail_local).length < 3.2:
                k = smooth(-1.15, 1.15, (v.co - a.tail_local).dot(across))
                ob.vertex_groups[up].add([v.index], both * (1 - k), "REPLACE")
                ob.vertex_groups[low].add([v.index], both * k, "REPLACE")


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
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .75, .06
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
    glow, mix = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")   # low sun through thin skin
    glow.inputs[0].default_value, mix.inputs[0].default_value = (.075, .048, .034, 1), .30
    l.new(n["Principled BSDF"].outputs[0], mix.inputs[1])
    l.new(glow.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs[0])


# Old battle scars: bone, place along it, side they are on, slant in degrees, length, width, distance between claw marks (0 = one cut)
OLD_SCARS = (("spine", .35, (1, 0, .25), 28, 6.4, .13, 1.15), ("spine", .55, (-1, 0, .15), -35, 6.6, .13, 1.25),
             ("neck_2", .4, (1, -.1, .15), 42, 4.6, .11, .90), ("neck_4", .5, (1, 0, -.1), -38, 3.4, .10, 0), ("neck_3", .5, (-1, 0, .05), -30, 4.6, .13, 0),
             ("neck_1", .6, (-.35, -.3, -1), 50, 4.0, .12, .95), ("neck_3", .4, (.35, -.3, -1), -40, 3.6, .11, 0),
             ("chest", .75, (.35, -.5, -1), 35, 4.6, .13, 1.0), ("chest", .5, (1, -.2, .1), -48, 4.6, .13, 0), ("chest", .30, (-.8, 0, .7), 45, 4.8, .13, 1.1),
             ("back_upper.L", .35, (1, 0, .1), 35, 5.0, .12, 1.0), ("back_upper.R", .40, (-1, 0, .1), -20, 5.0, .13, 0),
             ("front_upper.L", .45, (1, -.2, 0), -30, 3.6, .11, 0), ("front_upper.R", .45, (-1, -.2, 0), 30, 3.4, .10, .80),
             ("tail_2", .4, (.9, 0, .5), 60, 3.2, .10, .80))


def scars(rig, body, m):
    """Healed claw marks and cuts: paler, smooth skin in a shallow groove. Lies in the material, so his shape is unchanged."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices for p in body.data.polygons])
    g = bpy.data.node_groups.new("old_scar", "ShaderNodeTree")
    for name, kind in (("Rest", "Vector"), ("Centre", "Vector"), ("Across", "Vector"), ("Along", "Vector"), ("Out", "Vector"), ("Length", "Float"), ("Width", "Float"), ("Gap", "Float"), ("Side marks", "Float")):
        g.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocket" + kind)
    g.interface.new_socket("Scar", in_out="OUTPUT", socket_type="NodeSocketFloat")
    n, l = g.nodes, g.links
    i, o = n.new("NodeGroupInput").outputs, n.new("NodeGroupOutput")

    def math_(op, a, b=0.0, c=None):
        q = n.new("ShaderNodeMath")
        q.operation = op
        for k, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                q.inputs[k].default_value = v
            else:
                l.new(v, q.inputs[k])
        return q.outputs[0]

    def vec(op, a, b):
        q = n.new("ShaderNodeVectorMath")
        q.operation = op
        l.new(a, q.inputs[0])
        l.new(b, q.inputs[1])
        return q.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]
    from_centre = vec("SUBTRACT", i["Rest"], i["Centre"])
    wob = n.new("ShaderNodeTexNoise")
    wob.inputs["Scale"].default_value, wob.inputs["Detail"].default_value = 1.1, 5
    l.new(i["Rest"], wob.inputs["Vector"])
    shake = math_("MULTIPLY", math_("SUBTRACT", wob.outputs[0], .5), .45)
    along = math_("DIVIDE", vec("DOT_PRODUCT", from_centre, i["Along"]), math_("MULTIPLY", i["Length"], .5))
    bow = math_("MULTIPLY", math_("MULTIPLY", along, along), .35)
    across = math_("DIVIDE", math_("ADD", math_("ADD", vec("DOT_PRODUCT", from_centre, i["Across"]), shake), bow), i["Gap"])
    nearest = math_("MAXIMUM", math_("MINIMUM", math_("ROUND", across), i["Side marks"]), math_("MULTIPLY", i["Side marks"], -1))
    away = math_("MULTIPLY", math_("ABSOLUTE", math_("SUBTRACT", across, nearest)), i["Gap"])
    along2 = math_("ADD", math_("ABSOLUTE", math_("ADD", along, math_("MULTIPLY", nearest, .12))), math_("MULTIPLY", math_("ABSOLUTE", nearest), .16))      # outer marks are shorter
    wide = math_("MULTIPLY", i["Width"], math_("MAXIMUM", math_("SUBTRACT", 1, math_("POWER", along2, 2.5)), .0001))
    line = math_("MAXIMUM", math_("SUBTRACT", 1, math_("DIVIDE", away, wide)), 0)
    near = math_("LESS_THAN", math_("ABSOLUTE", vec("DOT_PRODUCT", from_centre, i["Out"])), 1.7)
    l.new(math_("MULTIPLY", math_("MINIMUM", math_("MULTIPLY", line, 1.8), 1), near), o.inputs[0])
    t = m.node_tree
    rest = next(q for q in t.nodes if q.type == "ATTRIBUTE").outputs["Vector"]
    total = None
    for bone, k, side, slant, long, width, gap in OLD_SCARS:
        b = rig.data.bones[bone]
        middle, d = b.head_local.lerp(b.tail_local, k), Vector(side).normalized()
        hit, normal, _, _ = tree.ray_cast(middle, d)                 # from inside him outwards, so nothing is in the way
        if hit is None:
            print("SCAR MISSED", bone)
            continue
        normal = normal if normal.dot(d) > 0 else -normal
        up = Vector((0, -.2, 1)) if abs(normal.z) < .8 else Vector((0, -1, 0))
        up = (up - normal * up.dot(normal)).normalized()
        along_ = Matrix.Rotation(math.radians(slant), 3, normal) @ up
        q = t.nodes.new("ShaderNodeGroup")
        q.node_tree = g
        t.links.new(rest, q.inputs["Rest"])
        for name, v in (("Centre", hit), ("Across", normal.cross(along_)), ("Along", along_), ("Out", normal), ("Length", long), ("Width", width), ("Gap", gap or 1.0), ("Side marks", 1.0 if gap else 0.0)):
            q.inputs[name].default_value = v
        if total is None:
            total = q.outputs[0]
        else:
            x = t.nodes.new("ShaderNodeMath")
            x.operation = "MAXIMUM"
            t.links.new(total, x.inputs[0])
            t.links.new(q.outputs[0], x.inputs[1])
            total = x.outputs[0]
    skin = t.nodes["Principled BSDF"]
    base = skin.inputs["Base Color"]
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = base.default_value, (.120, .098, .092, 1)
    t.links.new(total, mix.inputs[0])
    t.links.new(mix.outputs[2], base)
    scale_bump = skin.inputs["Normal"].links[0].from_node
    groove = t.nodes.new("ShaderNodeBump")
    groove.invert, groove.inputs["Distance"].default_value, groove.inputs["Strength"].default_value = True, .16, .9
    t.links.new(total, groove.inputs["Height"])
    t.links.new(scale_bump.outputs[0], groove.inputs["Normal"])
    t.links.new(groove.outputs[0], skin.inputs["Normal"])


def fill_pits(me, centres, radius, rounds=1000):
    """Fill the hollows where the shoulders meet the chest, which no light reaches. The skin only moves outwards there."""
    count = len(me.vertices)
    co = np.empty(count * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(float)
    ed = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    d = np.min([np.linalg.norm(co - np.array(c), axis=1) for c in centres], axis=0)
    k = np.clip(1.6 * (1 - d / radius), 0, 1)
    k = (k * k * (3 - 2 * k))[:, None]
    ed = ed[(k[ed[:, 0], 0] > 0) | (k[ed[:, 1], 0] > 0)]
    near = np.maximum(np.bincount(ed.ravel(), minlength=count), 1)[:, None]
    for r in range(rounds):
        total = np.zeros_like(co)
        np.add.at(total, ed[:, 0], co[ed[:, 1]])
        np.add.at(total, ed[:, 1], co[ed[:, 0]])
        if r % 10 == 0:
            me.vertices.foreach_set("co", co.astype(np.float32).ravel())
            me.update()
            normal = np.empty(count * 3, np.float32)
            me.vertex_normals.foreach_get("vector", normal)
            normal = normal.reshape(-1, 3)
        pull = (total / near - co) * (k > 0)
        out = (pull * normal).sum(1, keepdims=True)
        co += k * .5 * np.where(out > 0, pull, pull - normal * out)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()


def soft_folds(ob, rig):
    """Chest, belly and legs share their movement over a wider band, so that the skin folds softly where the legs are drawn up."""
    me = ob.data
    count, names = len(me.vertices), [g.name for g in ob.vertex_groups]
    at = np.empty(count * 3)
    me.vertices.foreach_get("co", at)
    at = at.reshape(-1, 3)
    w = np.zeros((count, len(names)))
    for v in me.vertices:
        for q in v.groups:
            w[v.index, q.group] = q.weight
    old = w.copy()
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    for x in "LR":                                                # wrists, ankles, elbows and knees bend in the joint, not halfway along the foot
        for limb in ("front", "back"):
            for up, low, wide in (("upper", "lower", 1.0), ("lower", "foot", .62)):
                i, j = names.index(f"{limb}_{up}.{x}"), names.index(f"{limb}_{low}.{x}")
                one, two = rig.data.bones[names[i]], rig.data.bones[names[j]]
                across = ((one.tail_local - one.head_local).normalized() + (two.tail_local - two.head_local).normalized()).normalized()
                k = np.clip(((at - np.array(two.head_local)) @ np.array(across) + wide) / (2 * wide), 0, 1)
                k, both = k * k * (3 - 2 * k), w[:, i] + w[:, j]
                w[:, i], w[:, j] = both * (1 - k), both * k
    much = np.zeros(count)
    for b in rig.data.bones:                                      # full strength at the joints, fading out along the limbs
        for start, inner, outer in (("front_upper", 1.5, 3.0), ("front_lower", .5, 1.6), ("front_foot", .2, 1.0), ("back_upper", 1.3, 2.8), ("back_lower", .5, 1.6), ("back_foot", .3, 1.2)):
            if b.name.startswith(start):
                far = np.linalg.norm(at - np.array(b.head_local), axis=1)
                much = np.maximum(much, 1 - np.clip((far - inner) / (outer - inner), 0, 1))
    edges = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", edges)
    a, b = edges.reshape(-1, 2).T
    use = (much[a] > 0) | (much[b] > 0)
    a, b = a[use], b[use]
    near = np.maximum(np.bincount(a, minlength=count) + np.bincount(b, minlength=count), 1)
    k = (much * .9)[:, None]
    for _ in range(120):
        total = np.stack([np.bincount(a, w[b, j], count) + np.bincount(b, w[a, j], count) for j in range(w.shape[1])], 1) / near[:, None]
        w = w * (1 - k) + total * k
    for j, g in enumerate(ob.vertex_groups):
        for i in np.nonzero(np.abs(w[:, j] - old[:, j]) > .002)[0]:
            if w[i, j] > .004:
                g.add([int(i)], float(w[i, j]), "REPLACE")
            else:
                g.remove([int(i)])
    return w


def follow_skin(ob, body, anchors):
    """Every spike and claw moves exactly like the piece of skin it grows from."""
    tree = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    known = {}
    for i, p in enumerate(anchors):
        key = tuple(p)
        if key not in known:
            known[key] = [(body.vertex_groups[g.group].name, g.weight) for g in body.data.vertices[tree.find(p)[1]].groups]
        for g in ob.data.vertices[i].groups[:]:
            ob.vertex_groups[g.group].remove([i])
        for name, weight in known[key]:
            (ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)).add([i], weight, "REPLACE")


def remember_rest(ob):
    at = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", [c for v in ob.data.vertices for c in v.co])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    coll = bpy.data.collections.new("CH_tairn")
    s.collection.children.link(coll)
    skin = material("MAT_tairn_scales", (.0092, .0093, .0102), .60, .28, 5.0)
    horn = material("MAT_tairn_horn", (.011, .010, .010), .52, .32)
    teeth = material("MAT_tairn_teeth", (.20, .17, .13), .4)
    eye = material("MAT_tairn_eye", (.85, .42, .05), .22, .6)
    membrane = material("MAT_tairn_membrane", (.0075, .007, .0075), .62, .30)
    wrinkles(membrane)
    horns = material("MAT_tairn_horns", (.040, .035, .029), .50, .35)
    mats = [skin, horn, teeth, eye, horns]
    rig, size = skeleton(coll)
    names = [b.name for b in rig.data.bones if b.use_deform]
    trunk = [n for n in names if not n.startswith("wing")]
    body = body_mesh(coll, mats)
    remember_rest(body)
    bind(body, rig, size, trunk + [n for n in names if FLIGHT and n[:8] in ("wing_arm", "wing_for")])
    if FLIGHT and WINGS[WING].get("lean"):
        soft_elbow(body, rig)
    if ROOTS:
        soft_folds(body, rig)
    det, anchors = details(coll, mats, body)
    remember_rest(det)
    bind(det, rig, size, names, anchors, 9.0)
    if ROOTS:
        follow_skin(det, body, anchors)
        fill_pits(body.data, ((-2.4, -3.67, 6.4), (2.4, -3.67, 6.4)), 1.73)
    parts = [body, det, *head(coll, mats, rig)]
    for sgn, x in ((1, "L"), (-1, "R")):
        w = [n for n in names if n.startswith("wing") and n.endswith(x)]
        bones, sk = (open_wing if FLIGHT else wing)(coll, mats, sgn)
        sk.data.materials[0] = membrane
        for ob in (bones, sk):
            remember_rest(ob)
            if FLIGHT:                                            # already tied, point by point
                ob.parent = rig
                ob.modifiers.new("Armature", "ARMATURE").object = rig
            else:
                bind(ob, rig, size, w + ["chest"], power=4.0)
            parts.append(ob)
        if FLIGHT and WINGS[WING].get("lean"):                    # the skin relaxes between the bones instead of bulging
            c = sk.modifiers.new("Relax", "CORRECTIVE_SMOOTH")
            c.factor, c.iterations, c.smooth_type, c.use_pin_boundary = .5, 14, "LENGTH_WEIGHTED", True
        t = sk.modifiers.new("Thickness", "SOLIDIFY")
        t.thickness, t.offset = .035, 0
    big = Matrix.Scale(SCALE, 4)
    rig.data.transform(big)
    for ob in parts:
        ob.data.transform(big)
    if FLIGHT and WINGS[WING].get("lean"):
        scars(rig, body, skin)
    # Light version for the laptop: same skeleton, few faces
    light = bpy.data.collections.new("CH_tairn_laptop")
    coll.children.link(light)
    flat = material("MAT_tairn_laptop", (.03, .03, .035), .6)
    for ob, ratio in zip(parts, (.0065, .028, .019, .06, .05, .05, .05, .05)):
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
    print("TAIRN final faces", count("GEO_"), "laptop faces", count("LOW_"), {o.name: len(o.data.polygons) for o in light.objects}, "bones", len(rig.data.bones))
    return rig


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]        # OUTPUT.blend, then for the flying version: flight SHAPE [standing]
    if "flight" in args:
        FLIGHT = True
        if "standing" not in args:                    # "standing": on his feet, for the take-off
            set_flight()
        WING = args[args.index("flight") + 1]
    ROOTS = "refined" in args
    build()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=args[0], compress=True)
