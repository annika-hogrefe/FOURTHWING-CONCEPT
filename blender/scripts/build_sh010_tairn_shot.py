"""Put Tairn into shot sh010 and animate the approved movement: a slow head raise.

  blender --background blender/scenes/sh010_layout_v001.blend \\
      --python blender/scripts/build_sh010_tairn_shot.py -- TAIRN.blend OUTPUT.blend

The ridge itself is unchanged; storm cloud, light on Tairn and a little haze are added here. Tairn is linked, so later fixes to his file reach the shot.
"""
import math
import sys

import bpy
from mathutils import Matrix, Vector

YAW = -54                         # degrees; three-quarter view, chest and both wings visible
CLOUD_DRIFT = .30                 # wind: about 125 m sideways during the shot
CLOUD_CHANGE = .16                # how much the clouds change shape
SINK = 0.18                       # metres that the feet press into the broken rock


def turn(pb, x=0.0, z=0.0):
    """Pose rotation given in the model's own axes: x lowers the head, z turns it to camera."""
    b = pb.bone.matrix_local.to_3x3()
    r = Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(x), 3, "X")
    return (b.inverted() @ r @ b).to_quaternion()


def key(pb, frame, x=0.0, z=0.0):
    pb.rotation_quaternion = turn(pb, x, z)
    pb.keyframe_insert("rotation_quaternion", frame=frame)


def animate(rig):
    pose = rig.pose.bones
    for pb in pose:
        pb.rotation_mode = "QUATERNION"
    # The raise starts at the base of the neck and travels up to the head.
    for i in range(1, 6):
        pb, d = pose[f"neck_{i}"], 3 * (i - 1)
        key(pb, 1, 5.4, -2.0)
        key(pb, 40 + d, 5.9, -2.0)
        key(pb, 122 + d, -.7, 1.0)
        key(pb, 150 + d, 0.0, 1.2)
        key(pb, 192, 0.2, 1.2)
    for f, x, z in ((1, -10, 0), (52, -11, 0), (136, 2, 5), (162, 0, 6), (192, .5, 6)):
        key(pose["head"], f, x, z)
    for f, x in ((1, -10), (104, -10), (146, -8), (192, -9)):       # calm: mouth almost closed
        key(pose["jaw"], f, x)
    # One wing settles as he comes to rest
    for name, a, b, c in (("wing_arm.L", 0, -3.2, 0.8), ("wing_arm.R", 0, -1.2, 0.2)):
        for f, v in ((1, a), (70, a), (112, b), (152, c), (192, c * .6)):
            key(pose[name], f, v)
    for f, v in ((1, 0), (74, 0), (118, 2.0), (158, -1.0), (192, -.5)):
        key(pose["wing_fore.L"], f, v)
    # Slow breathing, about 4 seconds a breath
    for k in range(5):
        f, v = 1 + k * 48, 1.0 if k % 2 == 0 else 1.028
        pose["chest"].scale = (v, 1, v)
        pose["chest"].keyframe_insert("scale", frame=f)
    # A little weight in the tail, later towards the tip
    for i in range(3, 7):
        for k, v in enumerate((-.7, .8, -.5)):
            key(pose[f"tail_{i}"], 1 + k * 96 + (i - 3) * 6 * (k > 0), 0, v * (i - 2) * .8)


def light(s, tairn):
    """Thin warm edge from behind and a faint cool fill, on Tairn only."""
    group = bpy.data.collections.new("LGT_only_tairn")
    for o in tairn:
        group.objects.link(o)
    for name, power, colour, angle, towards in (
            ("LGT_tairn_edge", 5.0, (1.0, .88, .74), 12, (-.45, .72, .62)),
            ("LGT_tairn_edge_tail", 3.0, (1.0, .90, .78), 12, (.80, .60, .50)),
            ("LGT_tairn_sky", 5.0, (.84, .92, 1.0), 70, (-.80, -.55, .75))):
        data = bpy.data.lights.new(name, "SUN")
        data.energy, data.color, data.angle = power, colour, math.radians(angle)
        ob = bpy.data.objects.new(name, data)
        ob.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
        s.collection.children["LGT_sh010"].objects.link(ob)
        ob.light_linking.receiver_collection = group


def haze(s):
    """A very faint sheet of air in front of Tairn, so he sits in the mist like the ridge."""
    m = bpy.data.materials.new("MAT_ENV_haze_tairn")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    geo, flip = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeVectorMath")
    flip.operation, flip.inputs[3].default_value = "SCALE", -1
    air = n.new("ShaderNodeGroup")
    air.node_tree = bpy.data.node_groups["NG_air_colour"]
    glow, clear, mix, out = (n.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                                               "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    l.new(geo.outputs["Incoming"], flip.inputs[0])
    l.new(flip.outputs[0], air.inputs[0])
    l.new(air.outputs[0], glow.inputs[0])
    mix.inputs[0].default_value = .030
    for a, b in ((clear.outputs[0], mix.inputs[1]), (glow.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        l.new(a, b)
    m.surface_render_method = "BLENDED"
    me = bpy.data.meshes.new("ENV_haze_tairn")
    me.from_pydata([(-70, -60, -40), (70, -60, -40), (70, -60, 50), (-70, -60, 50)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    ob = bpy.data.objects.new("ENV_haze_tairn", me)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    s.collection.children["ENV_ridge"].objects.link(ob)


def storm(s):
    """Heavy moving cloud behind the mountains: one flat sheet, no simulation."""
    m = bpy.data.materials.new("MAT_ENV_storm")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()

    def calc(op, a, b=0.0, c=0.0):
        q = n.new("ShaderNodeMath")
        q.operation = op
        for k, v in enumerate((a, b, c)):
            if hasattr(v, "is_output"):
                l.new(v, q.inputs[k])
            else:
                q.inputs[k].default_value = v
        return q.outputs[0]

    def ramp(v, a, b):
        q = n.new("ShaderNodeMapRange")
        q.interpolation_type = "SMOOTHSTEP"
        l.new(v, q.inputs[0])
        q.inputs[1].default_value, q.inputs[2].default_value = a, b
        return q.outputs[0]
    geo = n.new("ShaderNodeNewGeometry")

    def cloud(offset):
        """Cloud density; read twice, a little apart, to find the side facing the sun."""
        place = n.new("ShaderNodeMapping")
        l.new(geo.outputs["Position"], place.inputs["Vector"])
        place.inputs["Scale"].default_value = (.0024, 0, .0040)
        tex = n.new("ShaderNodeTexNoise")
        tex.noise_dimensions = "4D"
        for key_, v in (("Scale", 1.0), ("Detail", 7.0), ("Roughness", .50), ("Distortion", 0.0)):
            tex.inputs[key_].default_value = v
        for f, k in ((1, 0.0), (s.frame_end, 1.0)):
            place.inputs["Location"].default_value = (3.1 + offset[0] - CLOUD_DRIFT * k, 0, 1.7 + offset[1])
            place.inputs["Location"].keyframe_insert("default_value", frame=f)
            tex.inputs["W"].default_value = 4.4 + CLOUD_CHANGE * k
            tex.inputs["W"].keyframe_insert("default_value", frame=f)
        l.new(place.outputs[0], tex.inputs["Vector"])
        return tex.outputs[0]
    here, there = cloud((0, 0)), cloud((.03, -.13))
    lit = calc("MULTIPLY_ADD", calc("SUBTRACT", here, there), 3.0, .52)
    thick = ramp(here, .40, .64)
    shade = calc("MAXIMUM", calc("ADD", calc("MULTIPLY", lit, .95), calc("MULTIPLY", thick, -.34)), .07)
    flip = n.new("ShaderNodeVectorMath")
    flip.operation, flip.inputs[3].default_value = "SCALE", -1
    l.new(geo.outputs["Incoming"], flip.inputs[0])
    air = n.new("ShaderNodeGroup")
    air.node_tree = bpy.data.node_groups["NG_air_colour"]
    l.new(flip.outputs[0], air.inputs[0])
    glow, clear, mix, out = (n.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                                               "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    l.new(air.outputs[0], glow.inputs[0])
    l.new(calc("MULTIPLY", shade, 1.75), glow.inputs[1])
    z = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Position"], z.inputs[0])
    l.new(calc("MULTIPLY", ramp(z.outputs[2], 90, 420), .96), mix.inputs[0])   # open, bright horizon
    l.new(clear.outputs[0], mix.inputs[1])
    l.new(glow.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    m.surface_render_method = "BLENDED"
    me = bpy.data.meshes.new("ENV_storm")
    me.from_pydata([(-1900, 2700, -100), (1900, 2700, -100), (1900, 2700, 1300), (-1900, 2700, 1300)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    ob = bpy.data.objects.new("ENV_storm", me)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    s.collection.children["ENV_ridge"].objects.link(ob)
    s.view_settings.exposure = -.25


def main():
    source, out = sys.argv[sys.argv.index("--") + 1:]
    s = bpy.context.scene
    with bpy.data.libraries.load(source, link=True) as (have, get):
        get.collections = ["CH_tairn"]
    linked = get.collections[0]
    s.collection.children.link(linked)
    own = linked.override_hierarchy_create(s, bpy.context.view_layer)
    if linked.name in s.collection.children and linked.library:
        for c in list(s.collection.children):
            if c.library:
                s.collection.children.unlink(c)
    rig = next(o for o in s.objects if o.type == "ARMATURE" and o.override_library)
    place = s.objects["CH_subject_place"].location
    rig.rotation_euler = (0, 0, math.radians(YAW))
    # Rest the four feet on the ridge
    dg = bpy.context.evaluated_depsgraph_get()
    ridge = s.objects["ENV_ridge"].evaluated_get(dg)
    turnz = Matrix.Rotation(math.radians(YAW), 3, "Z")
    ground = []
    for name in ("front_foot.L", "front_foot.R", "back_foot.L", "back_foot.R"):
        p = turnz @ rig.data.bones[name].tail_local
        hit, where, *_ = ridge.ray_cast(Vector((place.x + p.x, place.y + p.y, 50)), Vector((0, 0, -1)))
        ground.append(where.z if hit else place.z)
        print("FOOT", name, round(ground[-1], 2))
    rig.location = (place.x, place.y, sum(ground) / 4 - SINK)
    animate(rig)
    light(s, [o for o in s.objects if o.type == "MESH" and o.override_library and o.name.startswith("GEO_")])
    haze(s)
    storm(s)
    s.render.filepath = "//../../renders/animation_tests/sh010_tairn_v001_"
    for a in [a for a in bpy.data.actions if a.library is None and a != rig.animation_data.action]:
        for fc in (c for la in a.layers for st in la.strips for bag in st.channelbags for c in bag.fcurves):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    for lib in bpy.data.libraries:                     # keep the link working on any computer
        lib.filepath = bpy.path.relpath(lib.filepath)
    bpy.ops.wm.save_mainfile(compress=True)
    print("SHOT", own.name if own else None, "rig at", [round(v, 2) for v in rig.location])


if __name__ == "__main__":
    main()
