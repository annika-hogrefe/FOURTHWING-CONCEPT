"""Builds the four other dragon types that follow Tairn, from Tairn himself.

  blender -b TAIRN_FLIGHT.blend --python build_other_dragons.py -- OUTPUT.blend [PICTURE.png]

Blue Daggertail, green Clubtail, red Scorpiontail, orange Swordtail (types and colours named in Fourth Wing). They share
Tairn's body and way of flying, but have their own colours, tails, horns and slightly different proportions. None is black.
Tairn's file is only read. Each dragon is one light mesh; the wingbeat is stored in eight shape keys, beat_0 .. beat_7,
around a gliding base shape. The scenes shrink them to a third or a half of his size. They face -Y.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_new_order_tests as film

SKIN, HORN, TEETH, EYE, HORNS, WING = range(6)                    # same order as on Tairn
KEEP = {"body": .055, "details": .20, "head": .22, "head_details": .40, "wing_L": 1, "wing_R": 1, "skin_L": .35, "skin_R": .35}
# size: width, length, height. body, neck: thickness. horns: length and how far they spread
KINDS = {
    "blue_daggertail": dict(colour=(.014, .040, .115), wing=(.040, .042, .105), horn=(.040, .044, .055), eye=(.80, .52, .10), size=(1.0, 1.08, .98), body=.88, neck=.86, horns=(1.35, .85), tail="dagger"),
    "green_clubtail": dict(colour=(.024, .062, .022), wing=(.095, .078, .022), horn=(.16, .13, .085), eye=(.75, .60, .08), size=(.94, .96, 1.0), body=1.20, neck=1.15, horns=(.75, 1.35), tail="club"),
    "red_scorpiontail": dict(colour=(.120, .013, .010), wing=(.120, .022, .014), horn=(.055, .036, .032), eye=(.90, .45, .04), size=(1.06, 1.0, .96), body=.94, neck=1.0, horns=(1.1, 1.25), tail="scorpion"),
    "orange_swordtail": dict(colour=(.170, .058, .012), wing=(.150, .030, .010), horn=(.15, .10, .060), eye=(.55, .70, .12), size=(.98, 1.03, 1.0), body=1.05, neck=.95, horns=(.95, 1.0), tail="sword"),
}


class Tail:
    """The tail end that names the type, in place of Tairn's morningstar."""
    def __init__(self, kind):
        self.v, self.f, self.m = [], [], []
        up, d = Vector((0, -.23, .973)), Vector((0, .973, .23))
        p = Vector((0, 24.7, 8.26))
        self.loft([[p + d * a + (Vector((1, 0, 0)) * math.cos(t) + up * math.sin(t)) * r for t in (2 * math.pi * c / 12 for c in range(12))] for a, r in ((-1.6, .55), (-.8, .66), (0, .60), (.3, .30))], SKIN)
        across = Vector((1, 0, 0))
        if kind == "dagger":                                      # short, broad point with hooked barbs behind it
            for side in (1, -1):
                for out, back in ((2.6, 1.0), (1.7, -.9)):
                    self.rod([(p, .50), (p + across * side * out * .7 - d * .3, .36), (p + across * side * out + d * back, .03)], HORN, 5)
            self.blade(p - d * .3, d, across, up, [(0, .5, .45), (1.2, 1.7, .50), (3.2, 1.25, .36), (7.2, .03, .03)])
        elif kind == "club":                                      # long, thick club covered in blunt spikes
            club = [(0, .8), (1.2, 1.5), (3, 2.1), (5.5, 2.5), (7.8, 2.4), (9.4, 1.7), (10.2, .5)]
            self.loft([[p + d * a + (across * math.cos(t) + up * math.sin(t)) * w_ for t in (2 * math.pi * c / 12 for c in range(12))] for a, w_ in club], SKIN)
            for j in range(44):
                a, t = 1.4 + 8.2 * j / 43, j * 2.4
                r_ = next(w0 + (w1 - w0) * (a - a0) / (a1 - a0) for (a0, w0), (a1, w1) in zip(club, club[1:]) if a <= a1)
                o = across * math.cos(t) + up * math.sin(t)
                self.rod([(p + d * a + o * r_ * .9, .42), (p + d * (a + .2) + o * (r_ + .8), .26), (p + d * (a + .4) + o * (r_ + 1.5), .04)], HORN, 5)
        elif kind == "scorpion":                                  # plated tail, one curved stinger like a blade
            for j in range(4):
                b = p - d * (1.2 + 1.7 * j)
                self.loft([[b + d * a + (across * math.cos(t) + up * math.sin(t)) * .64 * g for t in (2 * math.pi * c / 10 for c in range(10))] for a, g in ((-.8, 1.0), (.5, 1.35), (.8, 1.05))], HORN)
            path = [(p, .7), (p + d * 1.4, 1.15), (p + d * 3.2 + up * .3, 1.5), (p + d * 5.0 + up * 1.5, 1.25), (p + d * 6.0 + up * 3.6, .75), (p + d * 5.7 + up * 6.4, .03)]
            rings = []
            for j, (b, w_) in enumerate(path):
                e = (path[min(j + 1, 5)][0] - path[max(j - 1, 0)][0]).normalized()
                u = across.cross(e)
                rings.append([b + u * w_, b + across * w_ * .38, b - u * w_ * .8, b - across * w_ * .38])
            self.loft(rings, HORN)
        else:                                                     # long two-edged blade with a guard
            for side in (1, -1):
                self.rod([(p, .55), (p + across * side * 1.7 + d * .3, .42), (p + across * side * 2.9 - d * 1.3, .03)], HORN, 5)
            self.blade(p - d * .4, d, across, up, [(0, .55, .5), (1.4, 1.25, .46), (4.5, 1.0, .40), (9.5, 1.45, .32), (12.5, 1.0, .22), (16, .03, .03)])

    def blade(self, p, d, across, up, shape):
        """Flat blade with a ridge. shape: (distance, half width, half thickness)."""
        self.loft([[p + d * a + across * w, p + d * a + up * t, p + d * a - across * w, p + d * a - up * t] for a, w, t in shape], HORN)

    def loft(self, rings, mat):
        n, i = len(rings[0]), len(self.v)
        for r in rings:
            self.v += [Vector(p) for p in r]
        for a in range(len(rings) - 1):
            for c in range(n):
                q = (c + 1) % n
                self.f.append((i + a * n + c, i + a * n + q, i + (a + 1) * n + q, i + (a + 1) * n + c))
                self.m.append(mat)
        for a in (0, len(rings) - 1):
            self.f.append(tuple(i + a * n + c for c in range(n)))
            self.m.append(mat)

    def rod(self, pts, mat, n=6):
        """pts: (point, radius)."""
        rings = []
        for j, (p, r) in enumerate(pts):
            d = (Vector(pts[min(j + 1, len(pts) - 1)][0]) - Vector(pts[max(j - 1, 0)][0])).normalized()
            x = d.orthogonal().normalized()
            y = d.cross(x)
            rings.append([Vector(p) + (x * math.cos(t) + y * math.sin(t)) * r for t in (2 * math.pi * c / n for c in range(n))])
        self.loft(rings, mat)


def shaped(p, k, horn):
    """Tairn's resting body with the proportions of this type."""
    q = p.copy()
    torso = max(0, 1 - abs(p.y - 1) / 9)
    neck = max(0, min(1, (-6 - p.y) / 3, (p.y + 18.5) / 2))
    q.x *= 1 + (k["body"] - 1) * torso + (k["neck"] - 1) * neck
    mid = 9.8 if p.y > -5.6 else 11.1 + (-5.6 - p.y) * .30
    q.z = mid + (p.z - mid) * (1 + (k["body"] - 1) * torso + (k["neck"] - 1) * neck)
    if horn:                                                      # the big horns grow from where they sit; horn = that place
        root = horn
        r = p - root
        long_, spread = k["horns"]
        q = root + Vector((r.x * spread * long_, r.y * long_, r.z * long_))
    return q


def horn_roots(me):
    """For every point of a big horn: the middle of that horn's foot."""
    near = {}
    for p in me.polygons:
        if p.material_index == HORNS:
            for v in p.vertices:
                near.setdefault(v, set()).update(p.vertices)
    out = {}
    for first in near:
        if first in out:
            continue
        horn, todo = {first}, [first]
        while todo:
            for v in near[todo.pop()] - horn:
                horn.add(v)
                todo.append(v)
        foot = sorted((me.vertices[v].co.copy() for v in horn), key=lambda c: (c - Vector((0, -19.5, 12.5))).length)[:max(3, len(horn) // 8)]
        root = sum(foot, Vector()) / len(foot)
        out.update((v, root) for v in horn)
    return out


def coat(name, source, colour, wing=False):
    """Tairn's own surface in another colour, a little uneven."""
    m = source.copy()
    m.name = name
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(q for q in n if q.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*colour, 1)
    for q in n:
        if q.type == "BSDF_TRANSLUCENT":
            q.inputs[0].default_value = (*(min(1, c * 1.8) for c in colour), 1)
    at = next((q for q in n if q.type == "ATTRIBUTE"), None)
    if at:
        noise, ramp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .35, 5
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = .34, (*(c * .45 for c in colour), 1)
        e[1].position, e[1].color = .68, (*(c * 1.3 for c in colour), 1)
        l.new(at.outputs["Vector"], noise.inputs["Vector"])
        l.new(noise.outputs[0], ramp.inputs[0])
        l.new(ramp.outputs[0], b.inputs["Base Color"])
    return m


def light_parts(share=1):
    """Simplified copies of Tairn's parts without the morningstar; still on his skeleton."""
    rig, parts = bpy.data.objects["RIG_tairn"], []
    for name, keep in KEEP.items():
        o = bpy.data.objects["GEO_tairn_" + name].copy()
        o.data, o.hide_viewport = o.data.copy(), False            # hidden parts would be left out of the simplifying and posing
        bpy.context.scene.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type != "ARMATURE":
                o.modifiers.remove(m)
        if keep < 1:
            arm = o.modifiers[0]
            arm.show_viewport = False
            d = o.modifiers.new("light", "DECIMATE")
            d.ratio = keep * share
            bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
            o.modifiers.remove(d)
            o.data = me
            arm.show_viewport = True
        parts.append((name, o))
    return rig, parts


def pose(rig, f):
    """One moment of Tairn's own power stroke (36 frames a beat); None is the glide."""
    if f is None:
        film.power_pose(rig, 0, [(-99, 5), (99, 5)], [], [(-99, 0), (99, 0)], 5)
        return
    arm = [k for i in range(-2, 4) for k in ((36 * i, 40), (36 * i + 14, -27))]
    lift = [k for i in range(-2, 4) for k in ((36 * i + 4, -1.5), (36 * i + 19, 1.5))]
    film.power_pose(rig, f, arm, [36 * i + 25 for i in range(-2, 4)], lift, 5)


def build(name, k, rig, parts, tag=""):
    """All parts in one mesh, with the beat as shape keys."""
    drawn, faces, mats, rest, smooth = [], [], [], [], []
    for part, o in parts:
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c)
        me = c.data
        start = [v.co.copy() for v in me.vertices]
        wing = part[:4] in ("wing", "skin")
        horny = horn_roots(me) if part == "head_details" else {}
        if not wing:
            for v in me.vertices:
                v.co = shaped(v.co, k, horny.get(v.index))
        drop = set() if wing else {i for i, p in enumerate(start) if p.y > 23.95}               # his morningstar
        new, base = {}, len(rest)
        for i, p in enumerate(start):
            if i not in drop:
                new[i] = base + len(new)
                rest.append(p)
        for p in me.polygons:
            if not drop.intersection(p.vertices):
                faces.append([new[i] for i in p.vertices])
                mats.append(WING if part[:4] == "skin" else p.material_index)
                smooth.append(p.use_smooth)
        drawn.append((c, sorted(new)))
    t = Tail(k["tail"])
    me = bpy.data.meshes.new("tail")
    me.from_pydata(t.v, [], t.f)
    c = bpy.data.objects.new("tail", me)
    bpy.context.scene.collection.objects.link(c)
    c.vertex_groups.new(name="tail_6").add(range(len(t.v)), 1, "REPLACE")
    c.modifiers.new("rig", "ARMATURE").object = rig
    base = len(rest)
    rest += t.v
    faces += [[base + i for i in f] for f in t.f]
    mats += t.m
    smooth += [m == SKIN for m in t.m]
    drawn.append((c, range(len(t.v))))

    def moment(f):
        pose(rig, f)
        bpy.context.view_layer.update()
        g, out = bpy.context.evaluated_depsgraph_get(), []
        for c, keep in drawn:
            e = c.evaluated_get(g)
            co, w = e.data.vertices, e.matrix_world
            for i in keep:
                p = w @ co[i].co
                out += (p.x * k["size"][0], p.y * k["size"][1], (p.z - 9.8) * k["size"][2])
        return out
    glide = moment(None)
    me = bpy.data.meshes.new("other_" + name + tag)
    me.from_pydata([glide[i:i + 3] for i in range(0, len(glide), 3)], [], faces)
    same = bpy.data.objects.get("other_" + name) if tag else None
    source = {i: bpy.data.objects["GEO_tairn_body"].data.materials[i] for i in range(5)}
    tooth = source[TEETH].copy()
    tooth.name = "MAT_tooth_" + name
    for m in same.data.materials if same else (coat("MAT_" + name, source[SKIN], k["colour"]), coat("MAT_horn_" + name, source[HORN], k["horn"]), tooth, coat("MAT_eye_" + name, source[EYE], k["eye"]),
              coat("MAT_horns_" + name, source[HORNS], k["horn"]), coat("MAT_wing_" + name, bpy.data.materials["MAT_tairn_membrane"], k["wing"])):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", smooth)
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [x for p in rest for x in p])      # the scales stay in place while he moves
    o = bpy.data.objects.new("other_" + name + tag, me)
    o.shape_key_add(name="glide")
    for b in range(8):
        key = o.shape_key_add(name=f"beat_{b}", from_mix=False)
        key.value = 0                                             # new keys are switched on by default
        key.data.foreach_set("co", moment(36 * b / 8))
    for c, _ in drawn:
        bpy.data.objects.remove(c)
    print("OTHER", name + tag, len(me.polygons), "faces, span %.0f" % (max(v.co.x for v in me.vertices) * 2))
    return o


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    s, view = bpy.context.scene, bpy.context.view_layer
    rig, parts = light_parts()
    made = [build(name, k, rig, parts) for name, k in KINDS.items()]
    rig, parts = light_parts(.28)                                 # lighter copies for the far ones
    far = [build(name, k, rig, parts, "_far") for name, k in KINDS.items()]
    for o in list(bpy.data.objects):
        if o not in made + far:
            bpy.data.objects.remove(o)
    for o in made + far:
        s.collection.objects.link(o)
    for _ in range(4):
        bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[0]), compress=True)
    if len(args) < 2:
        return
    for o in far:
        bpy.data.objects.remove(o)
    for o, (x, z), key, turn in zip(made, ((-44, 24), (44, 24), (-44, -26), (44, -26)), (7, 1, 2, None), (34, -30, 38, -36)):
        o.location, o.rotation_euler = (x, 0, z), (math.radians(-6), math.radians(turn * .75), math.radians(turn))
        if key is not None:
            o.data.shape_keys.key_blocks[f"beat_{key}"].value = 1
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_end, cam.location = 66, 2000, (0, -400, -70)
    cam.rotation_euler = (math.radians(100), 0, 0)
    s.collection.objects.link(cam)
    s.camera = cam
    for a, e, c, soft_ in (((-.7, -.6, .55), 3.6, (.9, .95, 1), 8), ((.6, .7, .5), 2.2, (1, .92, .82), 10), ((.2, -.6, -.7), .7, (.8, .88, 1), 60)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, c, math.radians(soft_)
        o.rotation_euler = Vector(a).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
    s.world = bpy.data.worlds.new("sky")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.22, .255, .30, 1)
    r = s.render
    r.engine, r.resolution_x, r.resolution_y, r.filepath = "CYCLES", 1600, 900, args[1]
    r.image_settings.file_format = "PNG"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, True, 3
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
