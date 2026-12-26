"""Flight test for shot sh020: Tairn with open wings makes one heavy wingbeat, then glides. Plain grey.

  blender --background blender/scenes/sh020_layout_v001.blend \\
      --python blender/scripts/build_sh020_flight_test.py -- TAIRN_FLIGHT.blend OUTPUT.blend

The layout is unchanged except that the simple marker is replaced. Tairn is linked.
"""
import math
import sys

import bpy
from mathutils import Matrix, Vector

STEP = 3                                           # a key every 3 frames
DISTANCE, HEIGHT = (330, 120), (36, 23)            # metres, first and last frame; height of his body

# Turning points only: (frame, value). Angles in degrees, up is positive.
ARM = [(-14, -12), (24, 30), (61, -17), (102, 10), (134, 5), (166, 7), (204, 5)]
LIFT = [(-10, 1.0), (30, -1.7), (66, 2.0), (104, -.8), (140, 0), (172, .3), (204, 0)]
PITCH = [(-14, 5), (30, 8), (62, 2.5), (104, 6.5), (140, 5), (204, 4)]     # nose up
ROLL = [(-20, 0), (70, -1.5), (130, 3), (192, 1), (230, 0)]


def at(keys, f):
    """Smooth value between turning points."""
    for (a, v), (b, w) in zip(keys, keys[1:]):
        if a <= f <= b:
            t = (f - a) / (b - a)
            return v + (w - v) * t * t * (3 - 2 * t)
    return keys[0][1] if f < keys[0][0] else keys[-1][1]


def speed(f):
    return (at(ARM, f + 1) - at(ARM, f - 1)) / 2


def turn(pb, x=0.0, y=0.0, z=0.0):
    """Pose rotation in the model's own axes."""
    b = pb.bone.matrix_local.to_3x3()
    r = Matrix.Identity(3)
    for v, axis in ((y, "Y"), (z, "Z"), (x, "X")):
        r = r @ Matrix.Rotation(math.radians(v), 3, axis)
    pb.rotation_quaternion = (b.inverted() @ r @ b).to_quaternion()


def pose(rig, f):
    p = rig.pose.bones
    fold = math.exp(-((f - 83) / 13) ** 2)                        # half closed while the wing comes up again
    for x, k in (("L", 1), ("R", -1)):
        late = 0 if x == "L" else 1                               # never perfectly mirrored
        g = f - late
        turn(p[f"wing_arm.{x}"], y=-k * at(ARM, g), z=k * 9 * fold)
        turn(p[f"wing_fore.{x}"], y=-k * (.30 * at(ARM, g - 4) + 2.5 * speed(g - 3)), z=-k * 15 * fold)
        for i in range(1, 5):                                     # air bends the fingers against the movement
            bend = -speed(g - 5 - i * .5)
            turn(p[f"wing_finger_{i}.{x}"], y=-k * (4.0 * bend), z=k * (13 - 2 * i) * fold)
            turn(p[f"wing_tip_{i}.{x}"], y=-k * (7.0 * -speed(g - 8 - i * .7) + 1.2 * math.sin(f / 6 + i)))
        for part, v in (("front_upper", 2.2), ("back_upper", 3.0), ("back_lower", 2.0)):
            turn(p[f"{part}.{x}"], x=v * speed(f - 6 - 2 * late))
    nose = at(PITCH, f)
    for i in range(1, 6):                                         # the neck keeps the head steady
        turn(p[f"neck_{i}"], x=(nose - 5) * .22 + 2.6 + .35 * at(LIFT, f - i))
    turn(p["head"], x=5 - .5 * at(LIFT, f - 5) + 5 * at([(110, 0), (165, 1)], f))
    turn(p["jaw"], x=-8)
    for i in range(1, 7):                                         # the tail follows late, more towards the tip
        turn(p[f"tail_{i}"], x=(.5 + .22 * i) * at(LIFT, f - 6 - 4 * i), z=(.4 + .25 * i) * math.sin((f - 7 * i) / 30))


def link(source, name="MAT_grey_tairn"):
    """Link Tairn into the open scene as an editable copy, in plain grey if a material name is given."""
    s = bpy.context.scene
    with bpy.data.libraries.load(source, link=True) as (_, to):
        to.collections = ["CH_tairn"]
    linked = to.collections[0]
    s.collection.children.link(linked)
    linked.override_hierarchy_create(s, bpy.context.view_layer)
    for c in list(s.collection.children):
        if c.library:
            s.collection.children.unlink(c)
    rig = next(o for o in s.objects if o.type == "ARMATURE" and o.override_library)
    grey = bpy.data.materials.get(name) if name else None
    for o in s.objects:
        if o.override_library and o.type == "MESH":
            if o.name.startswith("LOW_"):
                o.hide_render = True
                continue
            for slot in o.material_slots:
                if grey and "eye" not in slot.material.name:
                    slot.link = "OBJECT"
                    slot.material = grey
    return rig


def flying_bones(rig):
    out = [b for b in rig.pose.bones if b.name.startswith(("wing", "neck", "head", "jaw", "tail_", "front_upper",
                                                           "back_upper", "back_lower")) and b.name != "tail_mace"]
    for b in out:
        b.rotation_mode = "QUATERNION"
    return out


def key_bones(bones, f, last, scale=False):
    for b in bones:
        if b.name in last and last[b.name].dot(b.rotation_quaternion) < 0:
            b.rotation_quaternion.negate()
        last[b.name] = b.rotation_quaternion.copy()
        b.keyframe_insert("rotation_quaternion", frame=f)
        if scale:
            b.keyframe_insert("scale", frame=f)


def save(output):
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=output, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    print("SAVED", output.split("/")[-1], [l.filepath for l in bpy.data.libraries])


def main():
    source, output = sys.argv[sys.argv.index("--") + 1:][:2]
    s, objects = bpy.context.scene, bpy.data.objects
    for o in [o for o in objects if o.name.startswith("MARK_")]:
        objects.remove(o)
    rig = link(source)
    fly = bpy.data.objects.new("CTRL_tairn_flight", None)          # flight path, at the middle of his body
    s.collection.children["CH_layout"].objects.link(fly)
    rig.parent, rig.location = fly, (0, 0, -10.5)
    bones = flying_bones(rig)
    last = {}
    for f in range(1 - STEP, s.frame_end + 2 * STEP, STEP):
        t = (f - 1) / (s.frame_end - 1)
        d = DISTANCE[0] + (DISTANCE[1] - DISTANCE[0]) * t
        fly.location = ((d - DISTANCE[1]) * .16 - 5, d, HEIGHT[0] + (HEIGHT[1] - HEIGHT[0]) * t + at(LIFT, f))
        fly.rotation_euler = (math.radians(-at(PITCH, f)), math.radians(at(ROLL, f)), math.radians(-10))
        fly.keyframe_insert("location", frame=f)
        fly.keyframe_insert("rotation_euler", frame=f)
        pose(rig, f)
        key_bones(bones, f, last)
    save(output)


if __name__ == "__main__":
    main()
