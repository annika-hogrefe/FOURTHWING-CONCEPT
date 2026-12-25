"""Build shot sh010: a misty mountain ridge with an empty place for the dragon.

Run without a window:
  blender --background --factory-startup --python build_sh010_ridge.py -- OUTPUT.blend

Everything is generated here: no image textures, simulations or volumes. Fog is worked out in
the materials from distance and height, so it adds no noise and very little render time.
The scene contains no dragon and no stand-in, only an invisible marker (CH_subject_place).
"""
import math
import sys

import bpy
from mathutils import Vector, noise

FRAMES = 192                      # 8 seconds at 24 fps
CAM_START = Vector((-11.0, -110.0, -5.5))
PUSH = 2.75                       # metres forward: 2.5% of the distance to the subject
SUN_AZIMUTH, SUN_ELEVATION = math.radians(4.0), math.radians(5.6)
SUN_DIR = Vector((math.sin(SUN_AZIMUTH) * math.cos(SUN_ELEVATION),
                  math.cos(SUN_AZIMUTH) * math.cos(SUN_ELEVATION), math.sin(SUN_ELEVATION)))


# ---------------------------------------------------------------- helpers
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ridged(x, y, z, octaves=6):
    """Sharp-crested mountain noise, about 0 to 1."""
    total, amp, weight, norm = 0.0, 0.5, 1.0, 0.0
    for _ in range(octaves):
        n = (1.0 - abs(noise.noise(Vector((x, y, z))))) ** 2 * weight
        total += n * amp
        norm += amp
        weight = min(1.0, max(0.0, n * 1.6))
        x, y, amp = x * 2.07 + 3.1, y * 2.07 - 1.7, amp * 0.5
    return total / norm


def blocks(x, y, size, seed):
    """Broken, tilted rock blocks with sharp steps between them, about -0.5 to 0.5."""
    wx = x + noise.noise(Vector((x / size, y / size, seed))) * size * 0.45
    p = Vector((wx / size, y / size * 0.8, seed))
    _, points = noise.voronoi(p)
    c = points[0]
    level = noise.cell(c * 7.31 + Vector((seed, 0, 0)))
    tilt = noise.cell(c * 5.17 + Vector((0, seed, 0)))
    return (level - 0.5) * 0.7 + (p.x - c.x) * (tilt - 0.25) * 0.9


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def grid(name, coll, material, xs, ys, height):
    verts = [(x, y, height(x, y)) for y in ys for x in xs]
    w = len(xs)
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i)
             for j in range(len(ys) - 1) for i in range(w - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def span(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


class Nodes:
    """Small wrapper that keeps the node code short."""

    def __init__(self, tree):
        self.t = tree

    def add(self, kind, inputs=(), **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for key, v in (inputs.items() if isinstance(inputs, dict) else enumerate(inputs)):
            if hasattr(v, "is_output"):
                self.t.links.new(v, n.inputs[key])
            elif v is not None:
                n.inputs[key].default_value = v
        return n

    def math(self, op, *v, clamp=False):
        return self.add("ShaderNodeMath", v, operation=op, use_clamp=clamp).outputs[0]

    def ramp(self, value, a, b):
        """Smooth 0 to 1 as value goes from a to b."""
        n = self.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.t.links.new(value, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.add("ShaderNodeMix", data_type="RGBA")
        for s, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(v, "is_output"):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n.outputs[2]


# ---------------------------------------------------------------- light and mist colour
def air_group():
    """Colour of the lit mist in any direction. Shared by the sky, the fog and the mist."""
    g = bpy.data.node_groups.new("NG_air_colour", "ShaderNodeTree")
    g.interface.new_socket("Direction", in_out="INPUT", socket_type="NodeSocketVector")
    g.interface.new_socket("Colour", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = Nodes(g)
    d = n.add("ShaderNodeVectorMath", (n.add("NodeGroupInput").outputs[0],),
              operation="NORMALIZE").outputs[0]
    up = n.add("ShaderNodeSeparateXYZ", (d,)).outputs[2]
    base = n.mix(n.ramp(up, -0.05, 0.42), (0.112, 0.152, 0.196, 1), (0.016, 0.027, 0.044, 1))
    dot = n.math("MAXIMUM", n.add("ShaderNodeVectorMath", (d, SUN_DIR),
                                  operation="DOT_PRODUCT").outputs["Value"], 0.0)
    wide = n.math("MULTIPLY", n.math("POWER", dot, 26.0), 0.36)
    near = n.math("MULTIPLY", n.math("POWER", dot, 190.0), 0.62)
    core = n.math("MULTIPLY", n.math("POWER", dot, 3500.0), 1.7)

    def tint(value, colour):
        return n.add("ShaderNodeVectorMath", (colour, None, None, value),
                     operation="SCALE").outputs[0]
    total = base
    for value, colour in ((wide, (0.82, 0.86, 0.90)), (near, (1.0, 0.80, 0.58)),
                          (core, (1.0, 0.76, 0.50))):
        total = n.add("ShaderNodeVectorMath", (total, tint(value, colour)),
                      operation="ADD").outputs[0]
    n.add("NodeGroupOutput", (total,))
    return g


def air(n, group, direction):
    node = n.add("ShaderNodeGroup", node_tree=group)
    n.t.links.new(direction, node.inputs[0])
    return node.outputs[0]


def view_direction(n):
    return n.add("ShaderNodeVectorMath", (n.add("ShaderNodeNewGeometry").outputs["Incoming"],
                                          None, None, -1.0), operation="SCALE").outputs[0]


def world(group):
    w = bpy.data.worlds.new("LGT_sky")
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    colour = air(n, group, n.add("ShaderNodeTexCoord").outputs["Generated"])
    n.add("ShaderNodeOutputWorld", (n.add("ShaderNodeBackground", (colour, 1.0)).outputs[0],))
    return w


def rock(name, group, fog_distance, fog_top, fog_bottom, low_fog, scale, bump, tone=1.0):
    """Dark wet rock that fades into the lit mist with distance and towards the valley."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodes(m.node_tree)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    stretch = n.add("ShaderNodeVectorMath", (pos, (1.0, 1.0, 2.2)), operation="MULTIPLY").outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": stretch, "Scale": scale, "Detail": 9.0,
                                        "Roughness": 0.62}).outputs[0]
    broad = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": scale * 0.13,
                                         "Detail": 3.0}).outputs[0]
    colour = n.mix(n.ramp(broad, 0.35, 0.65), (0.016 * tone, 0.018 * tone, 0.021 * tone, 1),
                   (0.050 * tone, 0.052 * tone, 0.054 * tone, 1))
    normal = n.add("ShaderNodeBump", {"Strength": 0.85, "Distance": bump, "Height": fine}).outputs[0]
    surface = n.add("ShaderNodeBsdfPrincipled", {
        "Base Color": colour, "Roughness": 0.62 if tone == 1.0 else 0.95,
        "Specular IOR Level": 0.5 * tone * tone, "Normal": normal}).outputs[0]
    dist = n.add("ShaderNodeCameraData").outputs["View Distance"]
    far = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", dist, -fog_distance)))
    z = n.add("ShaderNodeSeparateXYZ", (pos,)).outputs[2]
    wobble = n.math("MULTIPLY", n.math("SUBTRACT", broad, 0.5), (fog_top - fog_bottom) * 0.9)
    low = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.ramp(n.math("ADD", z, wobble),
                                                         fog_bottom, fog_top)), low_fog)
    clear = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, far), n.math("SUBTRACT", 1.0, low))
    fog = n.add("ShaderNodeEmission", (air(n, group, view_direction(n)), 1.0)).outputs[0]
    n.add("ShaderNodeOutputMaterial", (n.add("ShaderNodeMixShader", (clear, fog, surface)).outputs[0],))
    return m


def mist_sheet(name, coll, group, centre, size, scale, density, drift, seed, gain=1.0):
    """One upright, partly transparent sheet of mist that drifts sideways."""
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodes(m.node_tree)
    uv = n.add("ShaderNodeTexCoord").outputs["UV"]
    u, v, _ = n.add("ShaderNodeSeparateXYZ", (uv,)).outputs
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    shift = n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (scale, scale, scale * 2.4)})
    flow = n.add("ShaderNodeTexNoise", {"Vector": shift.outputs[0], "Scale": 1.0, "Detail": 5.0,
                                        "Roughness": 0.52, "Distortion": 0.35},
                 noise_dimensions="4D")
    for f, k in ((1, 0.0), (FRAMES, 1.0)):
        shift.inputs["Location"].default_value = (seed * 7.3 - drift * scale * k, seed, 0)
        shift.inputs["Location"].keyframe_insert("default_value", frame=f)
        flow.inputs["W"].default_value = seed + 0.22 * k
        flow.inputs["W"].keyframe_insert("default_value", frame=f)
    body = n.ramp(flow.outputs[0], 0.40, 0.66)
    edge = n.math("MULTIPLY", n.ramp(u, 0.0, 0.18), n.math("SUBTRACT", 1.0, n.ramp(u, 0.82, 1.0)))
    vert = n.math("MULTIPLY", n.ramp(v, 0.0, 0.30), n.math("SUBTRACT", 1.0, n.ramp(v, 0.35, 1.0)))
    alpha = n.math("MULTIPLY", n.math("MULTIPLY", body, n.math("MULTIPLY", edge, vert)), density)
    glow = n.add("ShaderNodeEmission", (air(n, group, view_direction(n)), gain)).outputs[0]
    clear = n.add("ShaderNodeBsdfTransparent").outputs[0]
    n.add("ShaderNodeOutputMaterial", (n.add("ShaderNodeMixShader", (alpha, clear, glow)).outputs[0],))
    m.surface_render_method = "BLENDED"
    (cx, cy, cz), (w, h) = centre, size
    me = bpy.data.meshes.new(name)
    me.from_pydata([(cx - w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz - h / 2),
                    (cx + w / 2, cy, cz + h / 2), (cx - w / 2, cy, cz + h / 2)], [], [(0, 1, 2, 3)])
    layer = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        layer.data[i].uv = c
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.visible_shadow = False
    ob.visible_diffuse = ob.visible_glossy = False
    coll.objects.link(ob)


# ---------------------------------------------------------------- land
def ridge_height(x, y):
    """Dark ridge. The ground is z = 0 and nearly level at the dragon's place (0, 0)."""
    # The dragon's place is the highest point: a long shoulder to the left, a steep fall right.
    crest = -6.5 * smooth(-7, -34, x) - 5.5 * smooth(-36, -66, x) - 11.0 * smooth(7, 46, x)
    crest += 2.2 * math.exp(-((x + 41) / 6.0) ** 2)
    place = 1.0 - smooth(6.5, 17.0, math.hypot(x, y * 1.1))
    rough = (ridged(x * 0.045, y * 0.06, 4.2) - 0.62) * 6.0
    rough += blocks(x, y, 6.5, 3.3) * 1.1 + blocks(x, y, 2.3, 8.1) * 0.6
    rough += (ridged(x * 0.19, y * 0.22, 9.1, 5) - 0.60) * 1.9
    front = -0.42 * max(0.0, -y - 9.0) - 0.006 * max(0.0, -y - 9.0) ** 2
    back = -0.8 * max(0.0, y - 10.0)
    small = blocks(x, y, 1.5, 5.7) * 0.35 + (ridged(x * 0.6, y * 0.7, 2.0, 4) - 0.55) * 0.35 - 0.035 * abs(x) * place
    return crest * (1 - 0.6 * place) + rough * (1 - place) + small + front + back


def foreground_height(x, y):
    """Broken rock close to the camera, along the bottom of the frame."""
    edge = 1.0 - smooth(-96.0, -92.5, y)
    side = 1.05 * smooth(-12.0, -15.5, x) + 0.45 * smooth(-8.5, -6.0, x)
    return -6.75 + edge * (side + blocks(x, y, 1.3, 2.9) * 0.5 + blocks(x, y, 0.45, 6.2) * 0.16) - 2.5 * (1 - edge)


def mountain(peaks, base, rough, freq, seed, y0, depth):
    def h(x, y):
        k = (y - y0) / depth
        top = max(a - abs(x - c) * s for c, a, s in peaks)
        r = ridged(x * freq, y * freq * 0.8, seed)
        body = (top + (r - 0.5) * rough) * math.sin(math.pi * min(1.0, max(0.0, 0.08 + k * 0.84)))
        return max(base, base + (body - base) * 1.0)
    return h


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.name = "sh010"
    s.unit_settings.system = "METRIC"
    env, lgt, cams, ch = (collection(n) for n in (
        "ENV_ridge", "LGT_sh010", "CAM_sh010", "CH_subject"))
    group = air_group()
    s.world = world(group)

    near = rock("MAT_rock_foreground", group, 6000, -9.0, -12.0, 0.2, 1.9, 0.10, 0.30)
    mid = rock("MAT_rock_ridge", group, 2300, -7.0, -21.0, 0.72, 0.55, 0.35)
    far_a = rock("MAT_mountain_near", group, 900, 55, -15, 0.85, 0.030, 5.0)
    far_b = rock("MAT_mountain_far", group, 1500, 200, 20, 0.85, 0.012, 12.0)

    grid("ENV_foreground", env, near, span(-20, -1, 130), span(-102, -92, 44), foreground_height)
    grid("ENV_ridge", env, mid, span(-64, 52, 440), span(-36, 11, 58), ridge_height)
    grid("ENV_mountain_near", env, far_a, span(-420, 420, 230), span(560, 800, 34), mountain(
        [(-290, 92, .34), (-175, 62, .40), (255, 74, .36), (370, 98, .30)],
        -60, 52, 0.0080, 7.7, 560, 240))
    grid("ENV_mountain_far", env, far_b, span(-1150, 1150, 230), span(1700, 2300, 30), mountain(
        [(-560, 300, .42), (-830, 330, .35), (640, 345, .40), (300, 175, .35), (1000, 300, .3)],
        -80, 150, 0.0030, 2.4, 1700, 600))

    mist_sheet("ENV_haze_sky", env, group, (0, 3000, 620), (3600, 900), 0.0016, 0.55, 40, 3.2, 1.12)
    mist_sheet("ENV_mist_far", env, group, (0, 1200, 60), (1900, 260), 0.0042, 0.75, 26, 1.7, 1.25)
    mist_sheet("ENV_mist_valley", env, group, (0, 420, 14), (700, 100), 0.011, 0.85, 13, 4.1, 1.35)
    mist_sheet("ENV_mist_behind_ridge", env, group, (0, 40, -1), (190, 38), 0.045, 0.70, 5.5, 6.6, 1.30)
    mist_sheet("ENV_mist_front", env, group, (-6, -48, -11.5), (120, 17), 0.060, 0.55, 4.0, 9.2, 0.95)

    sun = bpy.data.lights.new("LGT_sun", "SUN")
    sun.energy, sun.color, sun.angle = 4.0, (1.0, 0.78, 0.56), math.radians(3)
    so = bpy.data.objects.new("LGT_sun", sun)
    # The light sits higher than the visible glow so that it grazes the top of the ridge.
    so.rotation_euler = Vector((SUN_DIR.x, SUN_DIR.y, 0.30)).to_track_quat("Z", "Y").to_euler()
    lgt.objects.link(so)

    place = bpy.data.objects.new("CH_subject_place", None)
    place.empty_display_type, place.empty_display_size = "PLAIN_AXES", 3.0
    place.location = (0, 0, ridge_height(0, 0))
    ch.objects.link(place)

    cam = bpy.data.cameras.new("CAM_sh010")
    cam.lens, cam.sensor_width, cam.clip_start, cam.clip_end = 50, 36, 0.5, 6000
    cam.dof.use_dof, cam.dof.aperture_fstop = True, 1.4
    cam.dof.focus_object = place
    co = bpy.data.objects.new("CAM_sh010", cam)
    cams.objects.link(co)
    s.camera = co
    aim = Vector((math.sin(math.radians(1.2)), 1.0, math.tan(math.radians(5.4))))
    co.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    forward = (Vector((0, 0, 0)) - Vector((CAM_START.x, CAM_START.y, -3.0))).normalized()
    for f, k in ((1, 0.0), (FRAMES, 1.0)):
        co.location = CAM_START + forward * PUSH * k
        co.keyframe_insert("location", frame=f)
    for a in bpy.data.actions:                      # constant speed, no easing
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"

    r = s.render
    s.frame_start, s.frame_end, r.fps = 1, FRAMES, 24
    r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 50
    r.use_border, r.use_crop_to_border = True, False      # 2.39:1 inside the 16:9 frame
    bar = (1 - (3840 / 2.39) / 2160) / 2
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, bar, 1 - bar
    r.use_persistent_data = False
    r.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 24, True, 0.02
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 3, 1, 2
    c.transparent_max_bounces, c.use_auto_tile, c.tile_size = 10, True, 512
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_mode, r.image_settings.color_depth = "RGB", "16"
    r.filepath = "//../../renders/lighting_tests/sh010_ridge_v001_"
    s.frame_set(1)
    return s


if __name__ == "__main__":
    scene = build()
    out = sys.argv[sys.argv.index("--") + 1]
    faces = sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH")
    print("FACES", faces, "place z", round(scene.objects["CH_subject_place"].location.z, 3))
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
