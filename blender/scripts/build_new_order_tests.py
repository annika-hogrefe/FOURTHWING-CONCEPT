"""Rough tests for the new order of the film: gathering, take-off, overhead. One shot per run; nothing here is final.

  blender -b SCENE --python build_new_order_tests.py -- SHOT TAIRN.blend OUTPUT.blend

"take" is one continuous shot: head raise, take-off, lightning, camera round to his shoulder, glide.

SHOT        SCENE                      TAIRN
gathering   sh020_layout_v001.blend    -
take        sh010_anim_v003.blend      tairn_takeoff_v001.blend
overhead    sh020_layout_v001.blend    tairn_flight_v001.blend
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sh010_tairn_shot as ridge
import build_sh020_flight_test as flight
import tairn_wings
from build_sh020_flight_test import at

STEP = 3


def empty(name, coll):
    o = bpy.data.objects.new(name, None)
    bpy.data.collections[coll].objects.link(o)
    return o


def no_marker():
    for o in [o for o in bpy.data.objects if o.name.startswith("MARK_")]:
        bpy.data.objects.remove(o)


PARTS = ["MARK_tairn_body", "wing_inner", "wing_inner.001", "wing_outer", "wing_outer.001"]     # left wing first
KINDS = ((1, 1, 1), (.8, 1.18, 1.05), (1.25, .85, .92), (.9, 1.0, 1.22))              # body width, body length, wing length


def stand_down(s):
    """No dragon stands in the ranks any more: people fill those places."""
    for o in [o for o in s.objects if o.name.startswith("dragon_")]:
        o.location.y -= 7
        o.rotation_euler, o.scale = (0, 0, 0), (1, 1, 1)
        o.data = bpy.data.meshes["block_infantry_1" if o.location.y < 150 else "block_far"]
        o.name = "block_" + o.name


def flock(s, dragons, first=1):
    """Other dragons in the air: simple shapes, a third to a half of Tairn's size, each with its own wingbeat.

    dragons: (path, size), where path(frame) gives the place."""
    me = {n: bpy.data.meshes.get(n) for n in PARTS}
    if not all(me.values()):
        with bpy.data.libraries.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scenes/sh020_layout_v001.blend")) as (_, to):
            to.meshes = list(PARTS)
        me = dict(zip(PARTS, to.meshes))
    skin = bpy.data.materials["MAT_grey_dragon"]
    coll = bpy.data.collections.new("CH_other_dragons")
    s.collection.children.link(coll)
    rng = random.Random(8)

    def part(name, mesh, parent):
        o = bpy.data.objects.new(name, mesh)
        coll.objects.link(o)
        o.parent = parent
        if mesh:
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = skin
            if first > 1:
                for f, v in ((1, True), (shown, False)):
                    o.hide_render = v
                    o.keyframe_insert("hide_render", frame=f)
        return o
    view = {}
    if first > 1:
        for f in range(first, s.frame_end + 1, 2):
            s.frame_set(f)
            view[f] = s.camera.matrix_world.inverted(), 18 / s.camera.data.lens

    def outside(place, size, f):
        """True when nothing of a dragon at this place is in the picture."""
        to_eye, wide = view[f]
        p, reach = to_eye @ place, 60 * size
        return abs(p.x) - reach > max(0, -p.z) * wide or abs(p.y) - reach > max(0, -p.z) * wide / 2.39
    for k, (path, size) in enumerate(dragons):
        wide, long, span = KINDS[k % len(KINDS)]
        # Never pops up in the picture: it appears only while it is outside the frame
        shown = next((f for f in view if outside(path(f), size, f)), 9999) if view else 1
        root = part(f"OTHER_{k:02}", None, None)
        root.scale = (size,) * 3
        body = part(f"OTHER_{k:02}_body", me[PARTS[0]], root)
        body.scale = (wide, long, wide)
        wings = []
        for side, i in ((1, 1), (-1, 2)):
            inner = part(f"OTHER_{k:02}_inner", me[PARTS[i]], root)
            inner.location, inner.scale = (side * 2 * wide, 0, 1.6), (span, 1, 1)
            outer = part(f"OTHER_{k:02}_outer", me[PARTS[i + 2]], inner)
            outer.location = (side * 15, -7, 0)
            wings.append((side, inner, outer))
        pace, phase, rest = rng.uniform(4.8, 6.2) * (.42 / size) ** .5, rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        for f in range(1 - 4, s.frame_end + 8, 4):
            t = (f - 1) / 24
            work = .45 + .55 * math.sin(t * .8 + rest)                # beats for a while, then glides
            work = max(.12, work)
            a, b = 6 + 30 * work * math.sin(pace * t + phase), 4 + 22 * work * math.sin(pace * t + phase - 1.1)
            for side, inner, outer in wings:
                inner.rotation_euler.y, outer.rotation_euler.y = -side * math.radians(a), -side * math.radians(b)
                inner.keyframe_insert("rotation_euler", index=1, frame=f)
                outer.keyframe_insert("rotation_euler", index=1, frame=f)
            sway = math.sin(t * .6 + rest)
            speed = path(f + 2) - path(f - 2)
            heading = math.atan2(speed.x, -speed.y)
            root.location = path(f) + Vector((sway * 1.5, 0, -2.2 * size * work * math.sin(pace * t + phase - .4) + sway))
            root.rotation_euler = (math.radians(-6), math.radians(7 * sway), heading)
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)


def wedge():
    """Places behind Tairn in an arrowhead with him at the point: (side, metres behind him, metres higher, size)."""
    rng, out = random.Random(5), []
    for i in range(7):                                            # the two long arms
        for side in (1, -1):
            out.append((side * (60 + 27 * i) + rng.uniform(-4, 4), 42 + 36 * i + rng.uniform(-6, 6), 3 + 5 * i + rng.uniform(-3, 3), rng.uniform(.38, .50)))
    for i in range(3):                                            # a second, smaller arrowhead inside
        for side in (1, -1):
            out.append((side * (34 + 27 * i) + rng.uniform(-4, 4), 150 + 36 * i + rng.uniform(-6, 6), 14 + 5 * i + rng.uniform(-3, 3), rng.uniform(.34, .44)))
    return out


def basgiath(where, scale, tint, turn=0):
    """The war college as one flat picture far behind the crowd. where: ground point under the middle of the picture."""
    here = os.path.dirname(os.path.abspath(__file__))
    m = bpy.data.materials.new("MAT_basgiath_matte")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    pic, col, glow, clear, mix, uv, edge, cut = (n.new("ShaderNode" + k) for k in ("TexImage", "Mix", "Emission", "BsdfTransparent", "MixShader", "SeparateXYZ", "Math", "MapRange"))
    pic.image = bpy.data.images.load(os.path.normpath(os.path.join(here, "../../assets/environment/basgiath/basgiath_matte_v001.png")))
    coord, fade, both = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    col.data_type, col.blend_type = "RGBA", "MULTIPLY"
    col.inputs[0].default_value, col.inputs[7].default_value = 1, (*tint, 1)
    l.new(coord.outputs["UV"], pic.inputs[0])
    l.new(coord.outputs["UV"], uv.inputs[0])
    edge.operation, edge.inputs[1].default_value = "PINGPONG", .5            # 0 at both sides, .5 in the middle
    l.new(uv.outputs[0], edge.inputs[0])
    cut.inputs[1].default_value, cut.inputs[2].default_value = 0, .10
    l.new(edge.outputs[0], cut.inputs[0])
    fade.operation = both.operation = "MULTIPLY"
    l.new(cut.outputs[0], fade.inputs[0])
    l.new(pic.outputs["Alpha"], fade.inputs[1])
    l.new(pic.outputs[0], col.inputs[6])
    l.new(col.outputs[2], glow.inputs[0])
    l.new(fade.outputs[0], mix.inputs[0])
    l.new(clear.outputs[0], mix.inputs[1])
    l.new(glow.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs[0])
    me = bpy.data.meshes.new("ENV_basgiath")
    me.from_pydata([(-800, 0, -20), (800, 0, -20), (800, 0, 513.33), (-800, 0, 513.33)], [], [(0, 1, 2, 3)])
    for q, c in zip(me.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        q.uv = c
    me.materials.append(m)
    o = bpy.data.objects.new("ENV_basgiath", me)
    o.location, o.scale, o.rotation_euler.z = where, (scale,) * 3, turn
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    bpy.context.scene.collection.objects.link(o)
    return o


def gathering(s, _):
    """Only the soldiers, no dragons at all, with Basgiath behind them. The camera starts between the heads and rises until the size of the gathering shows."""
    no_marker()
    stand_down(s)
    bpy.data.objects["ENV_hills_near"].hide_render = True
    basgiath((-10, 930, 0), 1.0, (1, 1, 1))
    s.frame_end = 72
    cam = s.camera
    cam.animation_data_clear()
    for f in range(1, 73, STEP):
        k = at([(-20, 0), (78, 1)], f)
        cam.location = (0, 0, 2.3 + 11.7 * k)
        cam.rotation_euler.x = math.radians(95.4 - 3.0 * k)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


def camera_round(s, rig, position, yaw):
    """From the approved view the camera circles him, over the lowered wing, and settles behind his shoulder."""
    cam, start = s.camera, {}
    for f in range(130, s.frame_end + 6, STEP):
        s.frame_set(f)
        start[f] = cam.matrix_world.copy()
    eye, look = Vector((9.5, 13, 29)), Vector((.5, -18, 8.5))      # SHOT 03 framing, in his own directions
    turned = Matrix.Rotation(yaw, 3, "Z")
    end = turned @ eye
    a1, r1 = math.atan2(end.y, end.x), math.hypot(end.x, end.y)
    keys = []
    for f in range(130, s.frame_end + 6, STEP):
        him = position(f - 2 * at([(180, 0), (220, 1)], f))
        old = start[f].translation - him
        a0, r0 = math.atan2(old.y, old.x), math.hypot(old.x, old.y)
        ang = a0 + (a1 - a0) * at([(170, 0), (250, 1)], f)
        rad = r0 + (r1 - r0) * at([(164, 0), (246, 1)], f)
        up = at([(172, old.z), (212, 40), (258, 28)], f) if f >= 172 else old.z
        where = him + Vector((math.cos(ang) * rad, math.sin(ang) * rad, up))
        rise = at([(236, 0), (280, 1)], f)                          # then the college comes into view ahead of him
        where += turned @ Vector((2, 10, -4)) * rise
        k = at([(176, 0), (250, 1)], f)
        aim = him + (turned @ Vector((0, -3, 11))).lerp(turned @ look, k)
        far = where + turned @ Vector((-8.5, -34, -34.9 * math.tan(math.radians(5.2))))
        aim = aim.lerp(far, rise)
        q = start[f].to_quaternion().slerp((aim - where).to_track_quat("-Z", "Y"), at([(150, 0), (192, 1)], f))
        keys.append((f, where, q, at([(146, 50), (178, 36), (236, 25)], f)))
    act = cam.animation_data.action
    for bag in (b for la in act.layers for st in la.strips for b in st.channelbags):
        for c in list(bag.fcurves):
            for kp in [k for k in reversed(c.keyframe_points) if k.co.x > 129]:
                c.keyframe_points.remove(kp)
    cam.rotation_mode, last = "QUATERNION", None
    cam.rotation_quaternion = start[130].to_quaternion()
    cam.keyframe_insert("rotation_quaternion", frame=1)
    for f, where, q, lens in keys:
        if last and last.dot(q) < 0:
            q.negate()
        last = q.copy()
        cam.location, cam.rotation_quaternion, cam.data.lens = where, q, lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    cam.data.dof.focus_object = rig
    for name in ("ENV_haze_tairn", "ENV_mist_front"):             # thin sheets the camera flies through
        o = bpy.data.objects[name]
        for f, v in ((1, False), (177, True)):                   # gone inside the flash
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=f)


def valley(yaw, place):
    """What the first view never showed: sky and mountains all round, and the gathering below the ridge."""
    sky = bpy.data.objects["ENV_storm"].data                      # the wider lens sees past the old edges
    for q, (x, z) in zip(sky.vertices, ((-2600, -100), (2600, -100), (2600, 3200), (-2600, 3200))):
        q.co.x, q.co.z = x, z
    for deg in (62, 124, 186):
        turn = Matrix.Rotation(math.radians(deg), 4, "Z")
        for name in ("ENV_storm", "ENV_haze_sky", "ENV_mountain_near", "ENV_mountain_far", "ENV_mist_far"):
            o = bpy.data.objects[name].copy()
            o.animation_data_clear()
            o.matrix_world = turn
            bpy.data.collections["ENV_ridge"].objects.link(o)
            if "mountain" in name:
                continue
            m = o.data.materials[0].copy()                        # same clouds, read as if the sheet were not turned
            o.data = o.data.copy()
            o.data.materials[0] = m
            t = m.node_tree
            back = t.nodes.new("ShaderNodeVectorRotate")
            back.rotation_type, back.inputs["Angle"].default_value = "Z_AXIS", -math.radians(deg)
            for link in [q for q in t.links if q.from_socket.name == "Position"]:
                source, target = link.from_socket, link.to_socket
                t.links.new(back.outputs[0], target)
                t.links.new(source, back.inputs["Vector"])
    here = os.path.dirname(os.path.abspath(__file__))
    flight_deck = bpy.data.materials.get("MAT_grey_dragon")
    names = ["block_infantry_0", "block_infantry_1", "block_infantry_2", "block_far"]
    with bpy.data.libraries.load(os.path.join(here, "../scenes/sh020_layout_v001.blend")) as (_, to):
        to.meshes = list(names)
    me = dict(zip(names, to.meshes))
    if not flight_deck:
        bpy.data.materials["MAT_grey_infantry"].copy().name = "MAT_grey_dragon"
    ground = bpy.data.materials["MAT_grey_infantry"].copy()
    ground.name = "MAT_grey_valley"
    for m, v in ((ground, .20), (bpy.data.materials["MAT_grey_infantry"], .022), (bpy.data.materials["MAT_grey_dragon"], .006)):
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value = (v, v, v * 1.08, 1)
            elif n.type == "EMISSION":
                n.inputs[0].default_value = (.250, .295, .345, 1)
            elif n.type == "MAP_RANGE":
                n.inputs[1].default_value, n.inputs[2].default_value = 70, 820
    coll = bpy.data.collections.new("CROWD_valley")
    bpy.context.scene.collection.children.link(coll)
    floor, rng, turned, n = -46, random.Random(2), Matrix.Rotation(yaw, 3, "Z"), 0
    for y in range(-75, -1100, -21):
        for b in range(-15, 15):
            x = (b + .5) * 30 + math.copysign(3.5, b + .5)
            if abs(x) > .75 * -y + 130:
                continue
            n += 1
            mesh = me[f"block_infantry_{rng.randrange(3)}"] if y > -420 else me["block_far"]
            o = bpy.data.objects.new(f"below_{n}", mesh)
            o.location = turned @ Vector((x, y, 0)) + Vector((place.x, place.y, floor))
            o.rotation_euler.z = yaw
            coll.objects.link(o)
    g = bpy.data.meshes.new("ENV_valley_floor")
    g.from_pydata([(-70, -30, 0), (-700, 900, 0), (-3500, 900, 0), (-3500, -3500, 0), (2500, -3500, 0), (2500, -30, 0)], [], [(0, 1, 2, 3, 4, 5)])
    g.materials.append(ground)
    o = bpy.data.objects.new("ENV_valley_floor", g)
    o.location.z = floor - .05
    o.visible_shadow = False                                      # its edge would draw a thin line on the far half
    coll.objects.link(o)
    behind = o.copy()                                             # the far side; appears inside the flash, never in the approved view
    behind.name, behind.data = "ENV_valley_floor_behind", g.copy()
    behind.data.clear_geometry()
    behind.data.from_pydata([(-4000, -90, -.2), (4000, -90, -.2), (4000, 4000, -.2), (-4000, 4000, -.2)], [], [(0, 1, 2, 3)])
    coll.objects.link(behind)
    for f, v in ((1, True), (177, False)):
        behind.hide_render = v
        behind.keyframe_insert("hide_render", frame=f)
    data = bpy.data.lights.new("LGT_storm_ahead", "SUN")          # cold light from ahead of him, for the glide
    data.color, data.angle = (.80, .89, 1), math.radians(14)
    lamp = bpy.data.objects.new("LGT_storm_ahead", data)
    lamp.rotation_euler = (turned @ Vector((-.35, -1, .52))).to_track_quat("Z", "Y").to_euler()
    bpy.data.collections["LGT_sh010"].objects.link(lamp)
    for f in (1, 184, 192, 200, 208, 214):
        data.energy = 3.6 * at([(184, 0), (214, 1)], f)
        data.keyframe_insert("energy", frame=f)
    # The ridge lights belong to the first view. From behind they would turn him brown, so they fade as we circle.
    for name, left in (("LGT_sun", .12), ("LGT_tairn_edge", .03), ("LGT_tairn_edge_tail", .05), ("LGT_tairn_sky", .45)):
        lamp = bpy.data.objects[name].data
        full = lamp.energy
        for f in (180, 186, 192, 198, 204):
            lamp.energy = full * (1 + (left - 1) * at([(180, 0), (204, 1)], f))
            lamp.keyframe_insert("energy", frame=f)


FLASH = ((1, 0), (177, 1.0), (178, .55), (179, .12), (180, .9), (182, .45), (184, .2), (186, .08), (189, 0))


def lightning(s):
    """One strike behind the mountains at the moment he leaps. It lights him, the clouds and the rain."""
    rng = random.Random(11)
    v, f = [], []

    def branch(p, q, wide, depth):
        points, n = [p], 14 if depth == 0 else 7
        for i in range(1, n + 1):
            step = p.lerp(q, i / n)
            points.append(step + Vector((rng.uniform(-1, 1), 0, rng.uniform(-.4, .4))) * (q - p).length * .035)
        for i, (a, b) in enumerate(zip(points, points[1:])):
            w = wide * (1 - .5 * i / n)
            k = len(v)
            v.extend((a.x + dx, a.y, a.z) for dx in (-w, w))
            v.extend((b.x + dx, b.y, b.z) for dx in (w * .95, -w * .95))
            f.append((k, k + 1, k + 2, k + 3))
            if depth < 2 and rng.random() < (.45 if depth == 0 else .25):
                side = rng.choice((-1, 1))
                branch(b, b + Vector((side * rng.uniform(40, 130), 0, -rng.uniform(60, 150))) * (1 - .45 * depth), w * .45, depth + 1)
    branch(Vector((-420, 1500, 760)), Vector((-505, 1500, 230)), 3.6, 0)
    m = bpy.data.materials.new("MAT_ENV_lightning")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    glow, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    glow.inputs[0].default_value = (.78, .86, 1, 1)
    l.new(glow.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("ENV_lightning")
    me.from_pydata(v, [], f)
    me.materials.append(m)
    bolt = bpy.data.objects.new("ENV_lightning", me)
    s.collection.children["ENV_ridge"].objects.link(bolt)
    data = bpy.data.lights.new("LGT_lightning", "SUN")
    data.color, data.angle = (.80, .88, 1), math.radians(6)
    lamp = bpy.data.objects.new("LGT_lightning", data)
    lamp.rotation_euler = Vector((-.55, .55, .55)).to_track_quat("Z", "Y").to_euler()
    s.collection.children["LGT_sh010"].objects.link(lamp)
    nt = bpy.data.materials["MAT_ENV_storm"].node_tree
    e = next(q for q in nt.nodes if q.type == "EMISSION")
    old = e.inputs[1].links[0].from_socket
    boost = nt.nodes.new("ShaderNodeMath")
    boost.operation = "MULTIPLY"
    nt.links.new(old, boost.inputs[0])
    nt.links.new(boost.outputs[0], e.inputs[1])
    for frame, k in FLASH:
        for owner, path, value in ((glow.inputs[1], "default_value", 30 * k), (data, "energy", 14 * k),
                                   (boost.inputs[1], "default_value", 1 + 1.5 * k), (bolt, "hide_render", k < .3)):
            setattr(owner, path, value)
            owner.keyframe_insert(path, frame=frame)
    for owner, path in ((m.node_tree, 'nodes["Emission"]'), (data, "energy"), (nt, f'nodes["{boost.name}"]'), (bolt, "hide_render")):
        for bag in (b for la in owner.animation_data.action.layers for st in la.strips for b in st.channelbags):
            for c in bag.fcurves:
                if path in c.data_path:
                    for kp in c.keyframe_points:
                        kp.interpolation = "CONSTANT"


def rain(s, brightness=.5, fall=Vector((2.5, -1.0, -13))):
    """Falling streaks around the camera, near and far. They lean with the wind and with the camera's own speed."""
    m = bpy.data.materials.new("MAT_ENV_rain")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    glow, clear, mix, out = (n.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    glow.inputs[0].default_value, glow.inputs[1].default_value = (.74, .83, .92, 1), brightness
    mix.inputs[0].default_value = .30
    for a, b in ((clear.outputs[0], mix.inputs[1]), (glow.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        l.new(a, b)
    coll = bpy.data.collections.new("FX_rain")
    s.collection.children.link(coll)
    rng = random.Random(3)
    speeds = []
    for f in range(1, s.frame_end + 4, STEP):
        s.frame_set(f - 1)
        a = s.camera.matrix_world.translation.copy()
        s.frame_set(f + 1)
        speeds.append((f, (s.camera.matrix_world.translation - a) * 12))
    for name, box, count, wide, long in (("near", 26, 1500, .0055, .55), ("middle", 70, 5000, .014, 1.5), ("far", 190, 9000, .035, 3.6)):
        streak = bpy.data.meshes.new(f"FX_drop_{name}")
        streak.from_pydata([(wide, 0, 0), (-wide / 2, wide * .87, 0), (-wide / 2, -wide * .87, 0), (0, 0, long)], [], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])
        streak.materials.append(m)
        drop = bpy.data.objects.new(f"FX_drop_{name}", streak)
        coll.objects.link(drop)
        drop.hide_render = True
        for f, v in speeds:
            drop.rotation_euler = (v * .6 - fall).to_track_quat("Z", "Y").to_euler()
            drop.keyframe_insert("rotation_euler", frame=f)
        me = bpy.data.meshes.new(f"FX_rain_{name}")
        me.from_pydata([[rng.uniform(0, box) for _ in range(3)] for _ in range(count)], [], [])
        o = bpy.data.objects.new(f"FX_rain_{name}", me)
        coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        g = bpy.data.node_groups.new(f"NG_rain_{name}", "GeometryNodeTree")
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        q = {k: g.nodes.new(t) for k, t in dict(i="NodeGroupInput", o="NodeGroupOutput", pos="GeometryNodeInputPosition", time="GeometryNodeInputSceneTime",
             cam="GeometryNodeObjectInfo", drop="GeometryNodeObjectInfo", put="GeometryNodeSetPosition", copy="GeometryNodeInstanceOnPoints",
             move="ShaderNodeVectorMath", add="ShaderNodeVectorMath", low="ShaderNodeVectorMath", high="ShaderNodeVectorMath", wrap="ShaderNodeVectorMath",
             far="ShaderNodeVectorMath", keep="ShaderNodeMath").items()}
        q["cam"].inputs["Object"].default_value, q["drop"].inputs["Object"].default_value = s.camera, drop
        q["cam"].transform_space = q["drop"].transform_space = "RELATIVE"
        q["move"].operation, q["move"].inputs[0].default_value = "SCALE", fall
        q["low"].operation = q["high"].operation = "ADD"
        q["low"].inputs[1].default_value, q["high"].inputs[1].default_value = (-box / 2,) * 3, (box / 2,) * 3
        q["wrap"].operation = "WRAP"
        q["far"].operation, q["keep"].operation, q["keep"].inputs[1].default_value = "DISTANCE", "GREATER_THAN", .13 * box   # no drop right at the lens
        for a, b in ((q["time"].outputs["Seconds"], q["move"].inputs["Scale"]), (q["pos"].outputs[0], q["add"].inputs[0]), (q["move"].outputs[0], q["add"].inputs[1]),
                     (q["cam"].outputs["Location"], q["low"].inputs[0]), (q["cam"].outputs["Location"], q["high"].inputs[0]),
                     (q["add"].outputs[0], q["wrap"].inputs[0]), (q["high"].outputs[0], q["wrap"].inputs[1]), (q["low"].outputs[0], q["wrap"].inputs[2]),
                     (q["pos"].outputs[0], q["far"].inputs[0]), (q["cam"].outputs["Location"], q["far"].inputs[1]),
                     (q["far"].outputs["Value"], q["keep"].inputs[0]), (q["keep"].outputs[0], q["copy"].inputs["Scale"]),
                     (q["i"].outputs[0], q["put"].inputs["Geometry"]), (q["wrap"].outputs[0], q["put"].inputs["Position"]),
                     (q["put"].outputs[0], q["copy"].inputs["Points"]), (q["drop"].outputs["Geometry"], q["copy"].inputs["Instance"]), (q["copy"].outputs[0], q["o"].inputs[0])):
            g.links.new(a, b)
        o.modifiers.new("Rain", "NODES").node_group = g


def take(s, source):
    """The approved head raise; he leaps off the ridge; the camera swings round behind his shoulder and flies with him."""
    old = next(o for o in s.objects if o.type == "ARMATURE")
    place, yaw = old.location.copy(), old.rotation_euler.z
    only = bpy.data.collections["LGT_only_tairn"]
    for o in [o for o in bpy.data.objects if o.library is None and (o == old or o.parent == old)]:
        bpy.data.objects.remove(o)
    for lib in list(bpy.data.libraries):                          # the old model leaves completely
        bpy.data.libraries.remove(lib)
    rig = flight.link(source, None)
    for o in s.objects:
        if o.parent == rig and o.name.startswith("GEO_"):
            only.objects.link(o)
    s.frame_end = 296
    rig.rotation_euler = (0, 0, yaw)
    rig.location = place
    ridge.animate(rig)
    for a in bpy.data.actions:
        if a.library is None:
            for bag in (b for la in a.layers for st in la.strips for b in st.channelbags):
                for c in list(bag.fcurves):
                    if a == rig.animation_data.action and "wing_" in c.data_path:
                        bag.fcurves.remove(c)
                    elif a != rig.animation_data.action:
                        c.extrapolation = "LINEAR"                 # clouds and slow camera push go on
    bpy.context.view_layer.update()
    # Feet hold the rock until he leaves it
    hold = [(140, 1.0), (178, 1.0), (185, 0.0)]
    for leg in ("front", "back"):
        for x in "LR":
            foot = rig.pose.bones[f"{leg}_foot.{x}"]
            t = empty(f"CTRL_{leg}_foot.{x}", "CH_subject")
            t.matrix_world = rig.matrix_world @ foot.bone.matrix_local
            ik = rig.pose.bones[f"{leg}_lower.{x}"].constraints.new("IK")
            ik.target, ik.chain_count = t, 2
            flat = foot.constraints.new("COPY_ROTATION")
            flat.target = t
            for c in (ik, flat):
                for f, v in ((1, 0.0), (139, 0.0)) + tuple(hold):
                    c.influence = v
                    c.keyframe_insert("influence", frame=f)
    ahead = Vector((math.sin(yaw), -math.cos(yaw), 0))
    opened = {"wing_arm": (150, 170), "wing_fore": (152, 173), "wing_finger": (155, 177), "wing_tip": (158, 180)}
    beat = [(140, 0), (171, 46), (187, -24), (207, 40), (221, -28), (243, 32), (257, -22), (279, 26), (293, -20), (315, 24)]
    height = [(140, 0), (174, -1.9), (178, -1.7), (236, 17), (310, 10)]
    heave = [(180, 0), (192, 1.0), (211, -1.3), (225, 1.3), (247, -1.1), (261, 1.1), (283, -1.0), (297, 1.0)]     # each stroke lifts him
    nose = [(140, 0), (172, -5), (192, 19), (230, 7), (262, 3), (310, 3)]

    def position(f):
        gone = sum(26 / 24 * at([(176, 0), (226, 1)], g + .5) for g in range(176, int(f)))
        return place + ahead * gone + Vector((0, 0, at(height, f) + at(heave, f) + 7 * at([(177, 0), (196, 1)], f)))
    last, wings = {}, [b for b in rig.pose.bones if b.name.startswith("wing")]
    legs = [b for b in rig.pose.bones if b.name.startswith(("front_upper", "front_lower", "back_upper", "back_lower"))]
    necks = [b for b in rig.pose.bones if b.name.startswith("neck") or b.name == "head"]
    tail = [rig.pose.bones[f"tail_{i}"] for i in range(1, 7)]
    calm = {b.name: b.rotation_quaternion.copy() for b in necks + tail}
    for f in [1, 60] + list(range(100, s.frame_end + 7, STEP)):
        def openness(n):
            a, b = opened[n.rstrip("_1234")]
            half = sum(k * math.exp(-((f - u) / 6) ** 2) for u, k in ((197, .20), (232, .16), (268, .12)))
            return at([(a, 0), (b, 1)], f) - half * ("finger" in n or "tip" in n)

        def raised(n):
            speed = lambda g: (at(beat, g + 1) - at(beat, g - 1)) / 2
            late = {"wing_arm": 0, "wing_fore": 3, "wing_finger": 6, "wing_tip": 9}[n.rstrip("_1234")]
            bend = {"wing_arm": 0, "wing_fore": -1.5, "wing_finger": -5, "wing_tip": -11}[n.rstrip("_1234")]
            air = at([(172, 0), (186, 1)], f)
            settle = at([(70, 0), (112, -2.2), (152, .4)], f) if f < 150 else 0
            return at(beat, f - late * .3) * {0: 1, 3: 1.05, 6: 1.1, 9: 1.1}[late] + .38 * bend * speed(f - late * .4) * air + settle
        tairn_wings.set_wings(rig, openness, raised)
        flight.key_bones(wings, f, last, True)
        rig.location = position(f)
        rig.rotation_euler = (math.radians(-at(nose, f)), 0, yaw)
        if f >= 100:
            rig.keyframe_insert("location", frame=f)
            rig.keyframe_insert("rotation_euler", frame=f)
        if f >= 175:                                              # legs trail once he is in the air
            k = at([(182, 0), (206, 1)], f)
            for b in legs:
                front = b.name.startswith("front")
                flight.turn(b, x=k * ({"upper": 34, "lower": 38} if front else {"upper": 42, "lower": 22})[b.name.split("_")[1][:5]])
        else:
            for b in legs:
                flight.turn(b)
        flight.key_bones(legs, f, last)
        if f > 162:
            for i, b in enumerate(necks[:5]):
                flight.turn(b, x=1.2 + .28 * at(nose, f - 2) * (.6 + .2 * i) * .8 + 6.5 * at([(205, 0), (262, 1)], f - 2 * i), z=1.5 * at([(230, 0), (290, 1)], f))
            flight.turn(necks[5] if necks[5].name == "head" else rig.pose.bones["head"], x=.35 * at(nose, f - 4) - 14 * at([(205, 0), (262, 1)], f), z=4 + 4 * at([(230, 0), (290, 1)], f))
            for i, b in enumerate(tail):
                flight.turn(b, x=-at([(170, 0), (184, .6), (206, -4.0), (228, 2.5), (250, -2)], f - 2 * i) * (.5 + .22 * i))
            flight.key_bones([b for b in necks + tail], f, last)
    # Remove older calm keys of neck and tail that would fight with the leap
    act = rig.animation_data.action
    for bag in (b for la in act.layers for st in la.strips for b in st.channelbags):
        for c in bag.fcurves:
            if any(f'"{b.name}"' in c.data_path for b in necks + tail):
                for kp in [k for k in reversed(c.keyframe_points) if k.co.x > 150 and (round(k.co.x) - 100) % STEP]:
                    c.keyframe_points.remove(kp)
    camera_round(s, rig, position, yaw)
    valley(yaw, place)
    for name in ("ENV_mountain_near.002", "ENV_mountain_far.002", "ENV_mist_far.002"):
        bpy.data.objects[name].hide_render = True                 # the college stands here instead
    basgiath(place + ahead * 1230 + Vector((0, 0, -46 - place.z)), 1.2, (.66, .72, .77), yaw + math.pi)
    lightning(s)
    leap_dust(s, place, Matrix.Rotation(yaw, 3, "Z"))
    turned = Matrix.Rotation(yaw, 3, "Z")

    def follower(n, side, behind, up):
        """Four climb out of the valley and he overtakes them; the rest come from behind."""
        def path(f):
            base = position(max(f, 236)) - ahead * 26 / 24 * max(0, 236 - f)
            base.z = place.z + 22 - 5 * at([(236, 0), (310, 1)], f)
            if n < 4:
                pair, t = n // 2, (f - 196) / 24
                return base + turned @ Vector(((36 + 16 * pair + 4 * t) * (1 if side > 0 else -1), -84 - 34 * pair + 13 * t, -30 + 5 * t))
            return base + turned @ Vector((side, behind, up - 26 * (1 - at([(196, 0), (250, 1)], f))))
        return path
    flock(s, [(follower(n, *w[:3]), w[3]) for n, w in enumerate(wedge())], 164)


def dust(s, puffs, colour):
    """Soft clouds on flat cards that face the camera. No simulation.

    puffs: (start, speed in metres per second, first size, last size, birth frame, life in frames, strength)."""
    m = bpy.data.materials.new("MAT_FX_dust")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    uv, off, far, tex, info, low, cloud, thick, glow, clear, mix, out = (n.new("ShaderNode" + k) for k in (
        "TexCoord", "VectorMath", "VectorMath", "TexNoise", "ObjectInfo", "MapRange", "MapRange", "Math", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    much, wide = n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    off.operation, off.inputs[1].default_value = "SUBTRACT", (.5, .5, 0)
    far.operation, thick.operation, much.operation = "LENGTH", "MULTIPLY", "MULTIPLY"
    wide.operation, wide.inputs[1].default_value = "MULTIPLY", 60
    tex.noise_dimensions, tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = "4D", 3.2, 6
    low.interpolation_type = cloud.interpolation_type = "SMOOTHSTEP"
    low.inputs[1].default_value, low.inputs[2].default_value, low.inputs[3].default_value, low.inputs[4].default_value = .10, .48, 1, 0
    cloud.inputs[1].default_value, cloud.inputs[2].default_value = .36, .70
    glow.inputs[0].default_value = (*colour, 1)
    for a, b in ((uv.outputs["UV"], off.inputs[0]), (off.outputs[0], far.inputs[0]), (far.outputs["Value"], low.inputs[0]), (uv.outputs["UV"], tex.inputs["Vector"]),
                 (info.outputs["Random"], wide.inputs[0]), (wide.outputs[0], tex.inputs["W"]), (tex.outputs[0], cloud.inputs[0]), (low.outputs[0], thick.inputs[0]),
                 (cloud.outputs[0], thick.inputs[1]), (thick.outputs[0], much.inputs[0]), (info.outputs["Alpha"], much.inputs[1]), (much.outputs[0], mix.inputs[0]),
                 (clear.outputs[0], mix.inputs[1]), (glow.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        l.new(a, b)
    me = bpy.data.meshes.new("dust_card")
    me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
    for q, c in zip(me.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        q.uv = c
    me.materials.append(m)
    coll = bpy.data.collections.new("FX_dust")
    s.collection.children.link(coll)
    for k, (start, speed, small, big, birth, life, strength) in enumerate(puffs):
        o = bpy.data.objects.new(f"FX_dust_{k:03}", me)
        coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = s.camera, "TRACK_Z", "UP_Y"
        for i in range(0, 13):
            t = i / 12
            f, sec = birth + life * t, life * t / 24
            o.location = start + speed * .8 * (1 - math.exp(-sec / .8))              # shoots out, then slows
            o.scale = (small + (big - small) * (1 - (1 - t) ** 2),) * 3
            o.color = (1, 1, 1, strength * min(1, t * 6) * (1 - t) ** 1.3)
            for path in ("location", "scale", "color"):
                o.keyframe_insert(path, frame=f)
        for f, v in ((birth - 1, True), (birth, False), (birth + life, True)):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=f)
    s.cycles.transparent_max_bounces = 40


def leap_dust(s, place, turned):
    """His first stroke blasts dust and grit off the ridge."""
    rng, puffs = random.Random(12), []
    for i in range(64):
        a, late = rng.uniform(0, 2 * math.pi), rng.uniform(0, 9)
        out = Vector((math.cos(a), math.sin(a), 0))
        puffs.append((place + out * rng.uniform(5, 15) + Vector((0, 0, rng.uniform(-2.5, .5))),
                      out * rng.uniform(14, 34) + Vector((0, 0, rng.uniform(1, 7))), rng.uniform(3, 6), rng.uniform(15, 28), 172 + late, rng.uniform(34, 56), rng.uniform(.8, 1.3)))
    dust(s, puffs, (.150, .150, .152))
    # Grit: small stones thrown outwards, falling again
    v = [(1, 0, 0), (-.8, .3, 0), (0, 1, .2), (.1, -.9, 0), (0, 0, .7), (.2, 0, -.8)]
    me = bpy.data.meshes.new("grit")
    me.from_pydata(v, [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    me.materials.append(bpy.data.materials["MAT_grey_infantry"])
    for k in range(70):
        a = rng.uniform(0, 2 * math.pi)
        o = bpy.data.objects.new(f"FX_grit_{k:02}", me)
        bpy.data.collections["FX_dust"].objects.link(o)
        o.scale = (rng.uniform(.10, .38),) * 3
        out, up, birth = Vector((math.cos(a), math.sin(a), 0)), rng.uniform(5, 15), 173 + rng.uniform(0, 6)
        begin, fast = place + out * rng.uniform(4, 12), rng.uniform(8, 26)
        for i in range(12):
            t = i * 3 / 24
            o.location = begin + out * fast * t + Vector((0, 0, up * t - 4.9 * t * t))
            o.rotation_euler = (t * 9, t * 7, k)
            o.keyframe_insert("location", frame=birth + i * 3)
            o.keyframe_insert("rotation_euler", frame=birth + i * 3)
        for f, h in ((1, True), (birth, False), (birth + 33, True)):
            o.hide_render = h
            o.keyframe_insert("hide_render", frame=f)


def power_pose(rig, f, arm, ups, lift, nose, look=0):
    """Fast, strong beats: a hard stroke down, wings half closed on the way up, fingers bent by the air."""
    p, at_, turn = rig.pose.bones, at, flight.turn
    fold = sum(math.exp(-((f - u) / 6.0) ** 2) for u in ups)
    push = lambda g: (at_(arm, g + 1) - at_(arm, g - 1)) / 2
    for x, k in (("L", 1), ("R", -1)):
        g = f - (0 if x == "L" else .5)                           # never perfectly mirrored
        turn(p[f"wing_arm.{x}"], y=-k * at_(arm, g), z=k * 11 * fold)
        turn(p[f"wing_fore.{x}"], y=-k * (.32 * at_(arm, g - 2) + .7 * push(g - 1.5)), z=-k * 19 * fold)
        for i in range(1, 5):
            turn(p[f"wing_finger_{i}.{x}"], y=k * 1.5 * push(g - 2.5 - i * .3), z=k * (17 - 2.5 * i) * fold)
            turn(p[f"wing_tip_{i}.{x}"], y=-k * (-2.7 * push(g - 4 - i * .4) + 1.2 * math.sin(f / 4 + i)))
        for part, v in (("front_upper", .8), ("back_upper", 1.1), ("back_lower", .8)):
            turn(p[f"{part}.{x}"], x=v * push(f - 3 - (x == "R")))
    for i in range(1, 6):                                         # the neck keeps the head steady
        turn(p[f"neck_{i}"], x=(nose - 5) * .22 + 2.6 + .30 * at_(lift, f - i) + 4.0 * look)
    turn(p["head"], x=5 - .5 * at_(lift, f - 3) + 4 * look)              # look: he bends down towards us
    turn(p["jaw"], x=-8)
    for i in range(1, 7):
        turn(p[f"tail_{i}"], x=(.6 + .25 * i) * at_(lift, f - 3 - 2.5 * i), z=(.4 + .25 * i) * math.sin((f - 5 * i) / 22))


def misty_scales(s, rig):
    """His real scales, fading into the same mist as everything else when he is far away."""
    done = {}
    for o in s.objects:
        if o.parent != rig or o.type != "MESH" or o.name.startswith("LOW_"):
            continue
        for slot in o.material_slots:
            old = slot.material
            if old.name not in done:
                m = done[old.name] = old.copy()
                n, l = m.node_tree.nodes, m.node_tree.links
                out = next(q for q in n if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
                skin = out.inputs[0].links[0].from_socket
                cam, fade, mist, mix = (n.new(k) for k in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeMixShader"))
                fade.interpolation_type = "SMOOTHSTEP"
                fade.inputs[1].default_value, fade.inputs[2].default_value, fade.inputs[4].default_value = 45, 720, .93
                mist.inputs[0].default_value = (.36, .40, .44, 1)
                for a, b in ((cam.outputs["View Distance"], fade.inputs[0]), (fade.outputs[0], mix.inputs[0]), (skin, mix.inputs[1]), (mist.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
                    l.new(a, b)
            slot.link = "OBJECT"
            slot.material = done[old.name]


def overhead(s, source):
    """The soldiers again; he comes from far away over them, beating hard, and passes low above our heads."""
    no_marker()
    stand_down(s)
    rig = flight.link(source, None)
    misty_scales(s, rig)
    s.frame_end = 240
    period, down = 36, 14                                         # frames for one beat, and for the stroke down
    tops = [-40 + period * i for i in range(9)]
    high = {i: 40 for i in range(9)}
    low = {i: -27 for i in range(9)}
    low[7] = -13                                                  # the last stroke, right above us
    arm = [k for i, t in enumerate(tops) for k in ((t, high[i]), (t + down, low[i]))]
    lift = [k for t in tops for k in ((t + 4, -1.5), (t + down + 5, 1.5))]
    pitch = [k for t in tops for k in ((t + 3, 7.5), (t + down + 4, 3))]
    ups = [t + down + (period - down) * .5 for t in tops]
    fly = empty("CTRL_tairn_flight", "CH_layout")
    rig.parent, rig.location = fly, (0, 0, -10.5)
    cam = s.camera
    cam.animation_data_clear()
    cam.data.lens = 28
    bones, last = flight.flying_bones(rig), {}

    def course(f):
        d = 316 - 29.4 * (f - 1) / 24
        return Vector((d * .10, d, 40 - 22.5 * at([(60, 0), (222, 1)], f)))                     # comes down low over us
    path = lambda f: course(f) + Vector((0, 0, at(lift, f)))
    flock(s, [((lambda f, w=w: course(f) + Vector((w[0], w[1], w[2] + 22.5 * at([(60, 0), (222, 1)], f)))), w[3]) for w in wedge()])
    for f in range(-1, s.frame_end + 6, 2):
        here, nose = path(f), at(pitch, f)
        fly.location = here
        fly.rotation_euler = (math.radians(-nose), math.radians(1.5 * math.sin(f / 31)), math.radians(-6))
        power_pose(rig, f, arm, ups, lift, nose, at([(165, 0), (222, 1)], f))
        eye = Vector((0, 0, 4.2 + .5 * f / 240))
        aim = course(f - 1) + Vector((-1.5, -15, 0)) + Vector((0, 0, 5.0)) * at([(222, 0), (240, 1)], f) - eye   # follows his head and chest
        follow = math.degrees(math.atan2(aim.z, aim.y))
        rest = 2.5 + 6 * at([(16, 0), (84, 1)], f)               # first the soldiers, then the sky
        up = rest + (min(follow, 78) - rest) * at([(136, 0), (208, 1)], f)
        shake = sum(math.exp(-max(0, f - b) / 7) * (f >= b) * k for b, k in ((tops[6] + 12, .25), (tops[7] + 12, .7)))
        cam.location = eye
        cam.rotation_euler = (math.radians(90 + up + shake * math.sin(f * 1.9)), 0, math.radians(shake * .7 * math.sin(f * 2.7)))
        for o, p in ((fly, "location"), (fly, "rotation_euler"), (cam, "location"), (cam, "rotation_euler")):
            o.keyframe_insert(p, frame=f)
        flight.key_bones(bones, f, last)
    only = bpy.data.collections.new("LGT_only_tairn_below")       # light on his underside, for him alone
    for o in s.objects:
        if o.parent == rig and o.name.startswith("GEO_"):
            only.objects.link(o)
    for name, angle, power, colour, soft in (("LGT_below_side", (-.85, -.45, -.30), 4.5, (.80, .88, 1), 5), ("LGT_below_soft", (.45, -.6, -.65), 1.3, (.8, .88, 1), 50)):
        d = bpy.data.lights.new(name, "SUN")
        d.energy, d.color, d.angle = power, colour, math.radians(soft)
        o = bpy.data.objects.new(name, d)
        o.rotation_euler = Vector(angle).to_track_quat("Z", "Y").to_euler()
        o.light_linking.receiver_collection = o.light_linking.blocker_collection = only      # the ground must not block it
        bpy.data.collections["LGT_sh020"].objects.link(o)
    # Every stroke rolls dust out over the soldiers
    rng, puffs = random.Random(9), []
    for i, t in enumerate(tops):
        b = t + down - 3
        if not 20 < b < 236:
            continue
        for k in range(22):
            side = 1 if k % 2 else -1
            here = course(b)
            puffs.append((Vector((here.x + side * rng.uniform(4, 40), here.y + rng.uniform(-24, 16), rng.uniform(1, 5))),
                          Vector((side * rng.uniform(10, 24), rng.uniform(-14, 4), rng.uniform(1, 4))), rng.uniform(4, 8), rng.uniform(17, 30), b + rng.uniform(0, 5), rng.uniform(40, 62), rng.uniform(.9, 1.5)))
    dust(s, puffs, (.40, .395, .385))


if __name__ == "__main__":
    shot, tairn, output = sys.argv[sys.argv.index("--") + 1:][:3]
    globals()[shot](bpy.context.scene, os.path.abspath(tairn))
    rain(bpy.context.scene, .30 if shot == "take" else .55)
    flight.save(os.path.abspath(output))
