"""Builds the wyverns, the enemies in the sky.

  blender -b TAIRN_FLIGHT.blend --python build_wyverns.py -- OUTPUT.blend [PICTURE.png]

From the books: grey and leathery, bleary sightless eyes, horns, spiderwebbed wings riddled with holes, two hind legs and
talons on the wings instead of front legs, a barbed tail. Our own shape beyond that: gaunt body, thin long neck, ragged wing
edges. The body and wingbeat start from Tairn's skeleton, as for the other dragons; Tairn's file is only read.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_other_dragons as base
from build_other_dragons import EYE, HORN, HORNS, SKIN, TEETH

KIND = dict(colour=(.082, .085, .090), wing=(.070, .062, .062), horn=(.055, .052, .050), eye=(.62, .66, .64), size=(1.04, 1.06, 1.0), body=.74, neck=.68, horns=(1.15, .62), tail="barb")
KEEP = dict(base.KEEP, body=.075, skin_L=.6, skin_R=.6)


class Tail(base.Tail):
    def __init__(self, kind):
        super().__init__("dagger")
        self.v, self.f, self.m = [], [], []
        up, d, across = Vector((0, -.23, .973)), Vector((0, .973, .23)), Vector((1, 0, 0))
        p = Vector((0, 24.7, 8.26))
        self.loft([[p + d * a + (across * math.cos(t) + up * math.sin(t)) * r for t in (2 * math.pi * c / 10 for c in range(10))] for a, r in ((-1.6, .55), (0, .50), (3, .36), (6.5, .22))], SKIN)
        for j in range(9):                                        # crooked barbs that point back to the body
            q, big = p + d * (.2 + .72 * j), 1.9 - .13 * j
            for k in range(3):
                t = 2.1 * k + 1.1 * j
                o = across * math.cos(t) + up * math.sin(t)
                self.rod([(q, .26), (q + o * big * .6 + d * .15, .17), (q + o * big - d * .9, .02)], HORN, 4)
        self.blade(p + d * 6.0, d, across, up, [(0, .3, .25), (.5, 1.5, .3), (2.2, .75, .2), (4.8, .02, .02)])


def without_front_legs(parts):
    """The front legs shrink into the chest; claws and spikes on them disappear."""
    import bmesh
    for name, o in parts:
        if name not in ("body", "details"):
            continue
        b = bmesh.new()                                           # claws first
        b.from_mesh(o.data)
        claws = [f for f in b.faces if f.material_index != SKIN and f.calc_center_median().z < 8.6 and -12 < f.calc_center_median().y < 1]
        bmesh.ops.delete(b, geom=claws, context="FACES")
        b.to_mesh(o.data)
        b.free()
        legs = {g.index: g.name for g in o.vertex_groups if g.name.startswith("front_")}
        weight = {v.index: 1 if v.co.z < 6.5 and -14 < v.co.y < -2.0 and name == "details" else min(1, sum(g.weight for g in v.groups if g.group in legs)) for v in o.data.vertices}
        if name == "details":
            b = bmesh.new()
            b.from_mesh(o.data)
            b.verts.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[v for v in b.verts if weight[v.index] > .25], context="VERTS")
            b.to_mesh(o.data)
            b.free()
            continue
        chest = o.vertex_groups.get("spine_2") or o.vertex_groups.get("chest") or max((g for g in o.vertex_groups if not g.name.startswith(("front", "back", "wing", "tail", "neck", "head"))), key=lambda g: g.index)
        for v in o.data.vertices:
            w = weight[v.index]
            if w > .02:
                k = min(1, w * 1.25)
                k = k * k * (3 - 2 * k)
                side = 1 if v.co.x > 0 else -1
                inside = Vector((side * 1.0, max(-5.6, min(-3.4, v.co.y)), 9.6))
                v.co = v.co.lerp(inside, k * .985)
                for g in legs:
                    o.vertex_groups[g].remove([v.index])
                chest.add([v.index], max(.02, w), "ADD")
            low = 8.3 - .10 * v.co.x ** 2                         # whatever is left of the feet becomes a smooth chest
            if -10 < v.co.y < 0 and v.co.z < low:
                v.co.z = low + (v.co.z - low) * .06
                v.co.x *= .8


def talons(rig):
    """Knuckle and hooked talon on the wrist of each wing."""
    out = []
    for x in "LR":
        bone = rig.data.bones["wing_finger." + x] if "wing_finger." + x in rig.data.bones else next(b for b in rig.data.bones if b.name.startswith("wing_finger") and b.name.endswith(x))
        w, sg = bone.head_local.copy(), 1 if x == "L" else -1
        t = base.Tail.__new__(Tail)
        t.v, t.f, t.m = [], [], []
        t.rod([(w + Vector((-sg * 2.6, .3, -.15)), .42), (w + Vector((-sg * 1.0, 0, 0)), .62), (w, .72), (w + Vector((sg * 1.2, .5, 0)), .5), (w + Vector((sg * 2.6, 1.2, 0)), .25)], SKIN, 10)
        for a in (-.55, .55):
            t.rod([(w, .42), (w + Vector((sg * a, -1.5, .5)), .36), (w + Vector((sg * a * 1.6, -2.9, .1)), .20), (w + Vector((sg * a * 1.8, -3.7, -1.0)), .02)], HORN, 6)
        me = bpy.data.meshes.new("talon")
        me.from_pydata(t.v, [], t.f)
        for m in bpy.data.objects["GEO_tairn_body"].data.materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", t.m)
        me.polygons.foreach_set("use_smooth", [True] * len(t.f))
        o = bpy.data.objects.new("talon", me)
        bpy.context.scene.collection.objects.link(o)
        o.vertex_groups.new(name=bone.parent.name).add(range(len(t.v)), 1, "REPLACE")
        o.modifiers.new("rig", "ARMATURE").object = rig
        out.append(("wing_talon", o))
    return out


def ragged(m):
    """Old, torn wing skin: holes with frayed edges and a web of dark veins."""
    n, l = m.node_tree.nodes, m.node_tree.links
    out = next(q for q in n if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
    skin = out.inputs[0].links[0].from_socket
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "rest"

    def noise(scale, detail):
        q = n.new("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value, q.inputs["Roughness"].default_value = scale, detail, .62
        l.new(at.outputs["Vector"], q.inputs["Vector"])
        return q.outputs[0]

    def step(v, a, b, c=0, d=1):
        q = n.new("ShaderNodeMapRange")
        q.interpolation_type = "SMOOTHSTEP"
        for x, s in zip((a, b, c, d), q.inputs[1:5]):
            s.default_value = x
        l.new(v, q.inputs[0])
        return q.outputs[0]
    web = n.new("ShaderNodeTexVoronoi")
    web.feature, web.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", .62
    l.new(at.outputs["Vector"], web.inputs["Vector"])
    bend, bent = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeVectorMath")      # crooked threads of uneven strength
    bend.inputs["Scale"].default_value, bend.inputs["Detail"].default_value = .55, 5
    l.new(at.outputs["Vector"], bend.inputs["Vector"])
    bent.operation, bent.inputs[1].default_value = "MULTIPLY_ADD", (3.4, 3.4, 3.4)
    l.new(bend.outputs["Color"], bent.inputs[0])
    l.new(at.outputs["Vector"], bent.inputs[2])
    l.new(bent.outputs[0], web.inputs["Vector"])
    thin = n.new("ShaderNodeMath")
    thin.operation = "MULTIPLY"
    l.new(step(web.outputs[0], .0, .05, 1, 0), thin.inputs[0])
    l.new(step(noise(.4, 3), .40, .62, .12, .85), thin.inputs[1])
    lines = thin.outputs[0]
    hole = step(noise(.26, 7), .585, .592)
    fine = step(noise(1.3, 5), .66, .665)
    both = n.new("ShaderNodeMath")
    both.operation = "MAXIMUM"
    l.new(hole, both.inputs[0])
    l.new(fine, both.inputs[1])
    clear, dark, veins, mix = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeMixShader")
    dark.inputs[0].default_value = (.016, .012, .014, 1)
    for a, b in ((lines, veins.inputs[0]), (skin, veins.inputs[1]), (dark.outputs[0], veins.inputs[2]), (both.outputs[0], mix.inputs[0]), (veins.outputs[0], mix.inputs[1]), (clear.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        l.new(a, b)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    s = bpy.context.scene
    base.KEEP, base.Tail = KEEP, Tail
    made = []
    for share, tag in ((1, ""), (.3, "_far")):
        rig, parts = base.light_parts(share)
        without_front_legs(parts)
        parts += talons(rig)
        o = base.build("wyvern", KIND, rig, parts, tag)
        if not tag:
            ragged(o.data.materials[5])
            for q in o.data.materials[EYE].node_tree.nodes:
                if q.type == "BSDF_PRINCIPLED":
                    q.inputs["Emission Color"].default_value, q.inputs["Emission Strength"].default_value = (.6, .68, .66, 1), .25
        made.append(o)
    for o in list(bpy.data.objects):
        if o not in made:
            bpy.data.objects.remove(o)
    for o in made:
        s.collection.objects.link(o)
    for _ in range(4):
        bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0            # no backup copies
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[0]), compress=True)
    if len(args) < 2:
        return
    bpy.data.objects.remove(made.pop())
    two = made[0].copy()
    two.data = two.data.copy()
    s.collection.objects.link(two)
    for o, place, key, turn in ((made[0], (-24, 0, -4), 7, 30), (two, (40, 60, -16), 2, -52)):
        o.location, o.rotation_euler = place, (math.radians(-6), math.radians(turn * .5), math.radians(turn))
        o.data.shape_keys.key_blocks[f"beat_{key}"].value = 1
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_end, cam.location, cam.rotation_euler = 62, 2000, (0, -230, -28), (math.radians(97), 0, 0)
    s.collection.objects.link(cam)
    s.camera = cam
    for a, e, c, soft in (((-.7, -.6, .55), 3.4, (.9, .95, 1), 8), ((.6, .7, .5), 2.2, (1, .85, .70), 10), ((.2, -.6, -.7), .7, (.7, .85, 1), 60)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, c, math.radians(soft)
        o.rotation_euler = Vector(a).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
    s.world = bpy.data.worlds.new("sky")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.20, .235, .28, 1)
    r = s.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_border, r.filepath = "CYCLES", 1600, 900, 100, False, args[1]
    r.image_settings.file_format = "PNG"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = 24, True, 3, 12
    bpy.ops.render.render(write_still=True)


main()
