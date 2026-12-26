"""The parade ground before the college, where the battle is fought. Own design, built by script.

A stone road runs through the middle towards the college and ends at a raised platform with two fire pillars. Paved lanes
divide the field into drill squares. Banners and fire bowls line the road; a gatehouse
closes the other end, and a wall with towers surrounds everything. The banners carry no emblem.

Local directions: y = 0 is where the camera stands in shots 1 and 3, +y runs along the road.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

ROAD = 6.9                                                        # half width of the road


class Build:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def box(self, x, y, z, w, d, h, mat=0, taper=1.0):
        """x, y: middle; z: bottom."""
        i = len(self.v)
        for k, zz in ((1, z), (taper, z + h)):
            self.v += [(x + a * w / 2 * k, y + b * d / 2 * k, zz) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.f += [(i + 4, i + 5, i + 6, i + 7)] + [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]
        self.m += [mat] * 5

    def turned(self, rings, mat=0, n=10, x=0, y=0):
        """A round shape from (radius, height) pairs."""
        i = len(self.v)
        self.v += [(x + r * math.cos(k * math.tau / n), y + r * math.sin(k * math.tau / n), z) for r, z in rings for k in range(n)]
        for a in range(len(rings) - 1):
            self.f += [(i + a * n + k, i + a * n + (k + 1) % n, i + (a + 1) * n + (k + 1) % n, i + (a + 1) * n + k) for k in range(n)]
            self.m += [mat] * n

    def mesh(self, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        return me


class Nodes:
    """Short helper for node materials."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.b = self.t.nodes["Principled BSDF"]

    def new(self, kind, **k):
        q = self.t.nodes.new("ShaderNode" + kind)
        for a, b in k.items():
            setattr(q, a, b)
        return q

    def put(self, v, socket):
        if isinstance(v, (int, float, tuple)):
            socket.default_value = v
        else:
            self.t.links.new(v, socket)

    def maths(self, op, *v):
        q = self.new("Math", operation=op)
        for a, s in zip(v, q.inputs):
            self.put(a, s)
        return q.outputs[0]

    def ramp(self, v, a, b, c=0.0, d=1.0):
        q = self.new("MapRange", interpolation_type="SMOOTHSTEP")
        for x, s in zip((v, a, b, c, d), q.inputs):
            self.put(x, s)
        return q.outputs[0]

    def noise(self, where, scale, detail=3, stretch=None):
        q = self.new("TexNoise")
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, detail
        if stretch:
            k = self.new("VectorMath", operation="MULTIPLY")
            k.inputs[1].default_value = stretch
            self.put(where, k.inputs[0])
            where = k.outputs[0]
        self.put(where, q.inputs["Vector"])
        return q.outputs[0]

    def mix(self, k, a, b):
        q = self.new("Mix", data_type="RGBA")
        self.put(k, q.inputs[0])
        self.put(a, q.inputs[6])
        self.put(b, q.inputs[7])
        return q.outputs[2]


def paving(gap, light, wet=1.0, wild=False):
    """Road, lanes and drill squares in one material. UV holds metres in local directions. gap: middle of one cross lane."""
    n = Nodes("MAT_parade_ground")
    uv, xyz = n.new("UVMap"), n.new("SeparateXYZ")
    uv.uv_map = "metres"
    where = uv.outputs[0]
    n.put(where, xyz.inputs[0])
    rough_edge = n.maths("MULTIPLY", n.maths("SUBTRACT", n.noise(where, .7, 4), .5), 1.6)
    ax = n.maths("ABSOLUTE", xyz.outputs[0])
    road = n.ramp(ax, ROAD - .02, ROAD, 1, 0)
    kerb = n.maths("MULTIPLY", n.ramp(ax, ROAD - .55, ROAD - .53), road)
    side = n.maths("PINGPONG", n.maths("SUBTRACT", ax, 3.5), 15)                     # distance from the middle of a lane
    cross = n.maths("PINGPONG", n.maths("ADD", n.maths("SUBTRACT", xyz.outputs[1], gap), 21000), 10.5)
    lane = n.maths("MAXIMUM", n.ramp(n.maths("ADD", side, rough_edge), 2.3, 2.5, 1, 0), n.ramp(n.maths("ADD", cross, rough_edge), 1.9, 2.1, 1, 0))
    stone = n.maths("MAXIMUM", lane, road)
    if wild:                                                      # open battlefield: only churned earth, no road, lanes or squares
        stone, kerb = n.maths("MULTIPLY", stone, 0), n.maths("MULTIPLY", kerb, 0)
    slab = n.new("TexBrick", offset=.5)
    n.put(where, slab.inputs["Vector"])
    for k, v in (("Color1", (0, 0, 0, 1)), ("Color2", (1, 1, 1, 1)), ("Mortar", (.5, .5, .5, 1)), ("Scale", 1.0), ("Mortar Size", .022), ("Mortar Smooth", .5), ("Brick Width", 1.55), ("Row Height", .95)):
        slab.inputs[k].default_value = v
    tone = n.new("SeparateColor")
    n.put(slab.outputs["Color"], tone.inputs[0])
    joint = n.maths("MULTIPLY", slab.outputs["Fac"], stone)
    wear, fine = n.noise(where, .23, 5), n.noise(where, 5.5, 5)
    flag = n.mix(tone.outputs[0], (.050 * light, .053 * light, .057 * light, 1), (.092 * light, .094 * light, .098 * light, 1))
    flag = n.mix(n.ramp(wear, .35, .70, 0, .55), flag, (.036 * light, .035 * light, .033 * light, 1))              # dirt trodden over it
    flag = n.mix(kerb, flag, (.12 * light, .122 * light, .126 * light, 1))
    mud = n.mix(n.ramp(n.noise(where, 1.3, 6), .35, .65), (.017 * light, .015 * light, .013 * light, 1), (.044 * light, .040 * light, .035 * light, 1))
    if wild:                                                      # grass that is left, then burnt patches
        mud = n.mix(n.ramp(n.noise(where, .06, 6), .46, .60, 0, .8), mud, (.020 * light, .026 * light, .014 * light, 1))
        mud = n.mix(n.ramp(n.noise(where, .045, 7, (1, 1.2, 1)), .52, .62, 0, .85), mud, (.005 * light, .005 * light, .005 * light, 1))
    colour = n.mix(joint, n.mix(stone, mud, flag), (.012 * light, .012 * light, .012 * light, 1))
    pool = n.maths("MAXIMUM", n.ramp(n.noise(where, .17, 5, (1, .55, 1)), .575, .60), n.maths("MULTIPLY", n.ramp(n.noise(where, .55, 4), .61, .635), .9))        # puddles
    pool = n.maths("MULTIPLY", pool, n.maths("SUBTRACT", 1, n.maths("MULTIPLY", tone.outputs[0], n.maths("MULTIPLY", stone, .35))))
    pool = n.maths("MULTIPLY", pool, wet)
    n.put(n.mix(n.maths("MULTIPLY", pool, .6), colour, (.012, .013, .014, 1)), n.b.inputs["Base Color"])
    n.put(n.maths("MULTIPLY_ADD", pool, -.27, n.maths("MULTIPLY_ADD", fine, .25, .46)), n.b.inputs["Roughness"])
    n.put(n.maths("MULTIPLY_ADD", pool, .05, .05), n.b.inputs["Specular IOR Level"])
    high = n.maths("ADD", n.maths("MULTIPLY", joint, -.022), n.maths("MULTIPLY", n.maths("SUBTRACT", 1, stone), n.maths("MULTIPLY", n.noise(where, 3.2, 6), .10)))
    high = n.maths("ADD", high, n.maths("ADD", n.maths("MULTIPLY", tone.outputs[0], n.maths("MULTIPLY", stone, .012)), n.maths("MULTIPLY", fine, .012)))
    up = n.new("Bump")
    up.inputs["Distance"].default_value = 1
    n.put(n.maths("SUBTRACT", 1, pool), up.inputs["Strength"])
    n.put(high, up.inputs["Height"])
    n.put(up.outputs[0], n.b.inputs["Normal"])
    return n.mat


def stone(light):
    n = Nodes("MAT_parade_stone")
    co, slab = n.new("NewGeometry"), n.new("TexBrick")
    where = co.outputs["Position"]
    xyz, face, wall = n.new("SeparateXYZ"), n.new("SeparateXYZ"), n.new("CombineXYZ")
    n.put(where, xyz.inputs[0])
    n.put(n.maths("ADD", xyz.outputs[0], xyz.outputs[1]), wall.inputs[0])
    n.put(xyz.outputs[2], wall.inputs[1])
    n.put(wall.outputs[0], slab.inputs["Vector"])
    for k, v in (("Color1", (.050, .053, .058, 1)), ("Color2", (.098, .100, .105, 1)), ("Mortar", (.018, .018, .019, 1)), ("Scale", 1.0), ("Mortar Size", .02), ("Brick Width", 1.3), ("Row Height", .55)):
        slab.inputs[k].default_value = tuple(c * light for c in v[:3]) + (1,) if isinstance(v, tuple) else v
    streak = n.ramp(n.noise(where, .8, 5, (1, 1, .12)), .35, .7, 0, .7)                   # rain runs down it
    n.put(n.mix(streak, slab.outputs["Color"], (.022 * light, .024 * light, .025 * light, 1)), n.b.inputs["Base Color"])
    n.b.inputs["Roughness"].default_value, n.b.inputs["Specular IOR Level"].default_value = .5, .3
    up = n.new("Bump")
    up.inputs["Distance"].default_value = .05
    n.put(n.maths("ADD", n.maths("MULTIPLY", slab.outputs["Fac"], -.6), n.noise(where, 3, 6)), up.inputs["Height"])
    n.put(up.outputs[0], n.b.inputs["Normal"])
    return n.mat


def plain(name, colour, rough, metal=0.0, through=0.0):
    n = Nodes(name)
    n.b.inputs["Base Color"].default_value = (*colour, 1)
    n.b.inputs["Roughness"].default_value, n.b.inputs["Metallic"].default_value = rough, metal
    return n.mat


def steady(owner, path=""):
    for la in owner.animation_data.action.layers:
        for bag in (b for st in la.strips for b in st.channelbags):
            for c in bag.fcurves:
                c.extrapolation = "LINEAR"
                for k in c.keyframe_points:
                    k.interpolation = "LINEAR"


def flames():
    n = Nodes("MAT_parade_fire")
    t = n.t
    uv, xyz, rise = n.new("TexCoord"), n.new("SeparateXYZ"), n.new("VectorMath", operation="ADD")
    own = n.new("ObjectInfo")
    n.put(uv.outputs["UV"], xyz.inputs[0])
    n.put(uv.outputs["UV"], rise.inputs[0])
    for f, v in ((1, 0), (241, -17)):
        rise.inputs[1].default_value = (0, v, 0)
        rise.inputs[1].keyframe_insert("default_value", frame=f)
    steady(t)
    tex = n.new("TexNoise", noise_dimensions="4D")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 2.6, 4
    n.put(rise.outputs[0], tex.inputs["Vector"])
    n.put(n.maths("MULTIPLY", own.outputs["Random"], 50), tex.inputs["W"])
    side = n.maths("ABSOLUTE", n.maths("SUBTRACT", xyz.outputs[0], .5))
    body = n.maths("SUBTRACT", n.maths("MULTIPLY_ADD", tex.outputs[0], 1.5, -.05), n.maths("ADD", n.maths("MULTIPLY", side, 2.1), n.maths("MULTIPLY", xyz.outputs[1], .72)))
    body = n.maths("MULTIPLY", body, n.ramp(side, .36, .49, 1, 0))
    glow, clear, mix = n.new("Emission"), n.new("BsdfTransparent"), n.new("MixShader")
    n.put(n.mix(n.ramp(body, .05, .55), (1, .16, .018, 1), (1, .58, .20, 1)), glow.inputs[0])
    n.put(n.ramp(body, .0, .5, 1.5, 9), glow.inputs[1])
    n.put(n.ramp(body, .02, .16), mix.inputs[0])
    n.put(clear.outputs[0], mix.inputs[1])
    n.put(glow.outputs[0], mix.inputs[2])
    n.put(mix.outputs[0], t.nodes["Material Output"].inputs[0])
    t.nodes.remove(n.b)
    me = bpy.data.meshes.new("ENV_flame")
    v, f = [], []
    for k in range(3):
        a = k * math.pi / 3 + .3
        i, c, d = len(v), math.cos(a) * .55, math.sin(a) * .55
        v += [(-c, -d, 0), (c, d, 0), (c, d, 1.5), (-c, -d, 1.5)]
        f.append((i, i + 1, i + 2, i + 3))
    me.from_pydata(v, [], f)
    q = me.uv_layers.new().data
    for i in range(3):
        for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            q[i * 4 + k].uv = c
    me.materials.append(n.mat)
    return me


def banner(name, wide, long, mats, last, rng):
    """Heavy wet cloth on a crossbar that swings in the wind; slit in two at the foot."""
    nx, nz, v, f, m = 12, 22, [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            a = abs(i / nx - .5) * 2
            v.append(((i / nx - .5) * wide, 0, -long * j / nz * (1 - .10 * (1 - a) * (j / nz) ** 3)))
    for j in range(nz):
        for i in range(nx):
            f.append(tuple(j * (nx + 1) + i + k for k in (0, 1, nx + 2, nx + 1)))
            m.append(1 if i in (0, nx - 1) or j == nz - 1 else 0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for q in mats:
        me.materials.append(q)
    me.polygons.foreach_set("material_index", m)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    o = bpy.data.objects.new(name, me)                            # only an owner while the shapes are made
    o.shape_key_add(name="calm", from_mix=False)
    start, keys = rng.uniform(0, 6), []
    for p in range(4):
        k = o.shape_key_add(name=f"wind_{p}", from_mix=False)
        k.value = 0
        for (x, _, z), q in zip(v, k.data):
            d = -z / long
            t = start + p * math.tau / 4
            wave = math.sin(t - 5.0 * d + x * 1.6) + .45 * math.sin(2 * t - 9 * d - x * 3.1)
            fold = .05 * math.sin(x * 9 / wide * 2) * d ** .5
            q.co = (x * (1 - .10 * d) + .10 * long * d * d + .04 * wave * d, (.085 * wave * d ** .8 + .10 * d * d) * long * .45 + fold, z * (1 - .02 * d))
        keys.append(k)
    pace = rng.uniform(1.5, 2.0) * 24
    for fr in range(-2, last + 10, 3):
        at_ = (fr / pace) % 1 * 4
        for p, k in enumerate(keys):
            d = abs(at_ - p)
            k.value = max(0, 1 - min(d, 4 - d))
            k.keyframe_insert("value", frame=fr)
    bpy.data.objects.remove(o)
    return me


def tower(b, x, y, w, h, lights=True):
    b.box(x, y, -2, w * 1.12, w * 1.12, 4.5)
    b.box(x, y, 2, w, w, h - 2)
    b.box(x, y, h, w * 1.16, w * 1.16, 1.1)
    k = 4
    for i in range(k):                                            # battlements
        a = (i + .5) / k * w * 1.16 - w * .58
        for px, py in ((a, w * .53), (a, -w * .53), (w * .53, a), (-w * .53, a)):
            b.box(x + px, y + py, h + 1.1, w * .15, w * .15, 1.3)
    if lights:
        for z in (h * .45, h * .72):
            for sg in (-1, 1):
                for px in (-w * .22, w * .22):
                    b.box(x + px, y + sg * w * .5, z, .45, .12, 1.5, 1)


def wall(b, a, c, h, gap=0):
    """From point a to point c; battlements on top."""
    a, c = Vector(a), Vector(c)
    long = (c - a).length
    mid = (a + c) / 2
    along_x = abs(c.x - a.x) > abs(c.y - a.y)
    b.box(mid.x, mid.y, -2, long if along_x else 2.4, 2.4 if along_x else long, h + 2)
    for i in range(int(long / 3)):
        p = a.lerp(c, (i + .5) / int(long / 3))
        b.box(p.x, p.y, h, 1.6 if along_x else .7, .7 if along_x else 1.6, 1.1)


def build(s, frame, rise, gap, first, end, mist, half=470, near=0.0, light=1.0, platform=None, gate=None, walls=False, side_poles=None, lamps=8, since=None, people=None, wet=1.0, wild=False):
    """frame: matrix from local to world. rise(y): height of the ground. mist(material): lets it sink into the mist.

    Returns a test that says which places the platform and the gate need for themselves."""
    rng = random.Random(21)
    coll = bpy.data.collections.new("ENV_parade_ground")
    s.collection.children.link(coll)
    made = []

    def put(name, data, x=0, y=0, z=0.0, turn=0, size=1.0, lift=True):
        o = bpy.data.objects.new(name, data)
        o.matrix_world = frame @ Matrix.LocRotScale((x, y, z + (rise(y) if lift else 0)), Matrix.Rotation(turn, 3, "Z"), (size,) * 3)
        coll.objects.link(o)
        made.append(o)
        return o
    floor, rock = paving(gap, light, wet, wild), stone(light)
    iron, wood = plain("MAT_parade_iron", (.02, .02, .021), .42, .8), plain("MAT_parade_wood", (.028, .021, .016), .5)
    window = Nodes("MAT_parade_window")
    window.b.inputs["Emission Color"].default_value, window.b.inputs["Emission Strength"].default_value = (1, .50, .16, 1), 3.0
    black, red, silver = plain("MAT_banner_black", (.008, .008, .010), .55), plain("MAT_banner_red", (.085, .006, .008), .55), plain("MAT_banner_edge", (.20, .21, .22), .5)
    for m in (floor, rock, iron, wood, window.mat, black, red, silver):
        mist(m)
    ys = [near] + [y for y in range(20, int(end), 10) if y > near + 5] + [end]
    xs = [-half, -120, -30, -ROAD, ROAD, 30, 120, half]
    me = bpy.data.meshes.new("ENV_parade_ground")
    me.from_pydata([(x, y, rise(y) + .03) for y in ys for x in xs], [], [(j * 8 + i, j * 8 + i + 1, j * 8 + i + 9, j * 8 + i + 8) for j in range(len(ys) - 1) for i in range(7)])
    q = me.uv_layers.new(name="metres").data
    for lo in me.loops:
        q[lo.index].uv = me.vertices[lo.vertex_index].co[:2]
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(floor)
    put("ENV_parade_ground", me, lift=False)
    # One pole and one bowl, repeated
    b = Build()
    b.box(0, 0, 0, .9, .9, .35)
    b.turned([(.075, .3), (.06, 7.0), (.12, 7.05), (0, 7.45)], 1, 8)
    b.box(0, -.10, 6.62, 1.9, .07, .07, 1)
    pole = b.mesh("ENV_pole", [rock, wood])
    b = Build()
    b.box(0, 0, 0, 1.0, 1.0, .30)
    b.box(0, 0, .30, .70, .70, .85, 0, .85)
    b.turned([(.12, 1.1), (.16, 1.25), (.52, 1.45), (.66, 1.72), (.60, 1.72), (.45, 1.52), (0, 1.48)], 1, 12)
    bowl, flame = b.mesh("ENV_fire_bowl", [rock, iron]), flames()
    cloths = [banner(f"ENV_banner_{k}", 1.7, 4.1, [(black, red)[k % 2], silver if k % 2 == 0 else black], s.frame_end, rng) for k in range(4)]
    glow = []
    for k in range(3):                                            # firelight that flickers
        d = bpy.data.lights.new(f"LGT_fire_{k}", "POINT")
        d.color, d.shadow_soft_size = (1, .47, .16), .45
        for f in range(-1, s.frame_end + 8, 3):
            d.energy = 950 * rng.uniform(.72, 1.2)
            d.keyframe_insert("energy", frame=f)
        glow.append(d)

    def fire(x, y, z=0.0, size=1.0, lamp=True):
        put("ENV_fire_bowl", bowl, x, y, z, 0, size)
        o = put("FX_flame", flame, x, y, z + 1.5 * size, rng.uniform(0, 3), size * rng.uniform(.9, 1.15))
        o.visible_shadow = o.visible_diffuse = False
        if lamp:
            put("LGT_fire", rng.choice(glow), x, y, z + 2.5 * size, 0, 1)
    row, y = 0, gap
    while y < first:
        y += 21
    if wild:                                                      # no poles, banners, bowls or platform
        end, platform, gate, walls = -1e9, None, None, False
    stop = min(end - 8, platform - 24 if platform else 1e9, gate - 12 if gate else 1e9)
    while y < stop:
        for sg in (-1, 1):
            if row % 2 == 0:
                put("ENV_pole", pole, sg * 8.0, y)
                put("ENV_banner", cloths[(row // 2 + (sg > 0)) % 4], sg * 8.0, y - .14, 6.62)
            else:
                fire(sg * 7.9, y, lamp=row < 2 * lamps)
            if side_poles is not None and y > side_poles and row % 2 == 0:
                for k in range(1, 7):
                    x = sg * (3.5 + 30 * k)
                    if abs(x) < .62 * y + 20:
                        put("ENV_pole", pole, x, y)
                        put("ENV_banner", cloths[(k + row // 2) % 4], x, y - .14, 6.62)
        y += 21
        row += 1
    if platform:
        b = Build()
        for k in range(8):                                        # broad steps, then the platform
            b.box(0, 3 + k * .5, -1 if k == 0 else k * .36, 46 - k * 1.2, 30 - k * 1.5, .36 + (1 if k == 0 else 0))
        for sg in (-1, 1):
            b.box(sg * 16.5, 6, 0, 4.4, 4.4, 5.5)
            b.box(sg * 16.5, 6, 5.5, 3.4, 3.4, 12.5, 0, .82)
            b.box(sg * 16.5, 6, 18, 4.0, 4.0, .8)
            b.box(sg * 16.5, 4.1, 15.6, 3.0, .16, .16, 1)
        put("ENV_platform", b.mesh("ENV_platform", [rock, wood]), 0, platform)
        for sg in (-1, 1):
            fire(sg * 16.5, platform + 6, 18.8, 2.2)
            put("ENV_banner_large", cloths[1], sg * 16.5, platform + 3.95, 15.5, 0, 2.3)
            for k in (0, 1):
                fire(sg * (7 + 5 * k), platform - 10.2, .4 * 0, 1.2, lamp=k == 0)
        if people:
            for k, x in enumerate((0, -2.4, 2.4, -4.6, 4.6, -6.8, 6.8)):
                put("CH_leader", people["officer" if k < 3 else "riders"], x, platform - .5 + .35 * (k > 2), 2.88, math.pi)
    if gate:
        b = Build()
        for sg in (-1, 1):
            tower(b, sg * 14, gate, 11, 25)
            tower(b, sg * 118, gate, 9, 14)
            wall(b, (sg * 19, gate, 0), (sg * 113, gate, 0), 8.5)
            wall(b, (sg * 122, gate, 0), (sg * 330, gate, 0), 8.5)
        b.box(0, gate, 12.5, 18, 7, 4)                            # bridge over the gateway
        for k in range(6):
            b.box(-7.5 + 3 * k, gate - 3, 16.5, 1.5, .9, 1.2)
        put("ENV_gatehouse", b.mesh("ENV_gatehouse", [rock, window.mat]), 0, 0, rise(gate), lift=False)
        for sg in (-1, 1):
            fire(sg * 14, gate - 1, 26.1, 2.4)
            put("ENV_banner_large", cloths[1], sg * 14, gate - 5.75, 17.5, 0, 2.6)
    if walls:
        b = Build()
        for sg in (-1, 1):
            wall(b, (sg * half, near, 0), (sg * half, end, 0), 9)
            wall(b, (sg * 16, end, 0), (sg * half, end, 0), 9)
            for y in range(int(near), int(end) + 1, 105):
                tower(b, sg * half, y, 11, 17)
            tower(b, sg * 14, end, 11, 25)
        put("ENV_parade_wall", b.mesh("ENV_parade_wall", [rock, window.mat]))
    if since:
        for o in made:
            for f, v in ((1, True), (since, False)):
                o.hide_render = v
                o.keyframe_insert("hide_render", frame=f)
            if o.animation_data.action:
                pass
    print("PARADE", len(made), "objects")

    def taken(x, y0, y1):
        return bool(platform and abs(x) < 38 and y1 > platform - 17 and y0 < platform + 22) or bool(gate and y1 > gate - 9)
    return taken
