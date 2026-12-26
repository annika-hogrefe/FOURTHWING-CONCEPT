"""The battle for Basgiath: the war version of the film. One shot per run.

  blender -b SCENE --python build_war.py -- SHOT TAIRN.blend OUTPUT.blend

SHOT    SCENE                      TAIRN
field   sh020_layout_v001.blend    -                          1: among the soldiers, the college under attack
take    sh010_anim_v003.blend      tairn_takeoff_v001.blend   2: take-off and flight over the battle
fire    sh020_layout_v001.blend    tairn_flight_v001.blend    3: he comes over the field spilling fire

Ours: infantry in navy, riders in black, orange fire. Theirs: grey wyverns, venin in purple and red, blue fire.
Fire, smoke and explosions are soft cards that face the camera and small stones; no simulation.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_new_order_tests as film
import build_sh020_flight_test as flight
import mountain_valley
import parade_ground
from build_sh020_flight_test import at

SMOKE_AIR = (.175, .195, .220)                                    # darker than the calm mist: smoke hangs in the rain


def rise(y):
    return max(0, y - 150) * .025


class Fire:
    """All flames, smoke and explosions of a shot. Colour of each card: red = heat, green = blue fire?, alpha = density."""
    def __init__(self, s):
        self.s, self.n, self.rng = s, 0, random.Random(17)
        self.coll = bpy.data.collections.new("FX_fire")
        s.collection.children.link(self.coll)
        s.cycles.transparent_max_bounces = 48
        n = parade_ground.Nodes("MAT_FX_fire")
        t = n.t
        uv, info, look = n.new("TexCoord"), n.new("ObjectInfo"), n.new("SeparateColor")
        n.put(info.outputs["Color"], look.inputs[0])
        heat, blue = look.outputs[0], look.outputs[1]
        mid, far = n.new("VectorMath", operation="SUBTRACT"), n.new("VectorMath", operation="LENGTH")
        mid.inputs[1].default_value = (.5, .5, 0)
        n.put(uv.outputs["UV"], mid.inputs[0])
        n.put(mid.outputs[0], far.inputs[0])

        def cloud(scale, detail, shift):
            q = n.new("TexNoise", noise_dimensions="4D")
            q.inputs["Scale"].default_value, q.inputs["Detail"].default_value, q.inputs["Roughness"].default_value, q.inputs["Distortion"].default_value = scale, detail, .62, .35
            n.put(uv.outputs["UV"], q.inputs["Vector"])
            n.put(n.maths("ADD", n.maths("MULTIPLY", info.outputs["Random"], 90), n.maths("ADD", shift, n.maths("MULTIPLY", look.outputs[2], 1.6))), q.inputs["W"])
            return q.outputs[0]
        puff, fine = cloud(2.4, 7, 0), cloud(4.6, 6, 7)
        body = n.maths("SUBTRACT", n.maths("ADD", puff, n.maths("MULTIPLY", fine, .35)), n.maths("MULTIPLY", far.outputs["Value"], 1.55))
        dense = n.maths("MULTIPLY", n.ramp(body, .02, .34), n.ramp(far.outputs["Value"], .34, .49, 1, 0))
        dense = n.maths("MINIMUM", n.maths("MULTIPLY", dense, info.outputs["Alpha"]), 1)
        hot = n.maths("ADD", n.maths("MULTIPLY", heat, 1.15), n.maths("MULTIPLY", n.maths("SUBTRACT", fine, .56), 2.2))
        hot = n.maths("MULTIPLY", n.ramp(hot, .12, 1.15), n.ramp(heat, 0, .10))
        ramps = []
        for colours in (((.35, .018, .002), (1, .13, .012), (1, .42, .07), (1, .78, .36)), ((.006, .03, .22), (.02, .16, .95), (.10, .50, 1), (.62, .88, 1))):
            q = n.new("ValToRGB")
            e = q.color_ramp.elements
            e[0].position, e[0].color, e[1].position, e[1].color = 0, (*colours[0], 1), 1, (*colours[3], 1)
            e.new(.30).color, e.new(.62).color = (*colours[1], 1), (*colours[2], 1)
            n.put(hot, q.inputs[0])
            ramps.append(q.outputs[0])
        shade = n.mix(n.ramp(n.maths("ADD", puff, n.maths("MULTIPLY", n.maths("SUBTRACT", fine, .5), .8)), .34, .72), (.016, .017, .019, 1), (.085, .092, .102, 1))
        glow, clear, mix = n.new("Emission"), n.new("BsdfTransparent"), n.new("MixShader")
        n.put(n.mix(n.ramp(hot, .02, .30), shade, n.mix(blue, *ramps)), glow.inputs[0])
        n.put(n.maths("MULTIPLY_ADD", n.maths("POWER", hot, 1.8), 4.2, .9), glow.inputs[1])
        n.put(dense, mix.inputs[0])
        n.put(clear.outputs[0], mix.inputs[1])
        n.put(glow.outputs[0], mix.inputs[2])
        n.put(mix.outputs[0], t.nodes["Material Output"].inputs[0])
        t.nodes.remove(n.b)
        self.card = bpy.data.meshes.new("FX_fire_card")
        self.card.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
        for q, c in zip(self.card.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            q.uv = c
        self.card.materials.append(n.mat)
        self.stone = bpy.data.meshes.new("FX_stone")
        self.stone.from_pydata([(1, 0, 0), (-.8, .3, 0), (0, 1, .2), (.1, -.9, 0), (0, 0, .7), (.2, 0, -.8)], [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
        self.stone.materials.append(parade_ground.plain("MAT_FX_stone", (.02, .018, .016), .8))
        self.spark = {}
        for blue, colour in ((0, (1, .38, .07)), (1, (.25, .62, 1))):
            m = bpy.data.materials.new(f"MAT_FX_spark_{blue}")
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value, b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (0, 0, 0, 1), (*colour, 1), 26
            me = self.stone.copy()
            me.materials[0] = m
            self.spark[blue] = me

    def puff(self, start, speed, small, big, birth, life, heat, density, blue=0, drag=.8, lift=0.0, cool=1.6, loop=False):
        """One card. heat falls to zero during its life, then it is smoke."""
        o = bpy.data.objects.new(f"FX_fire_{self.n:04}", self.card)
        self.n += 1
        self.coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = self.s.camera, "TRACK_Z", "UP_Y"
        steps = 10
        for i in range(steps + 1):
            t = i / steps
            f, sec = birth + life * t, life * t / 24
            o.location = start + speed * drag * (1 - math.exp(-sec / drag)) + Vector((.35 * lift * sec, 0, lift * sec))
            o.scale = (small + (big - small) * (1 - (1 - t) ** 2.2),) * 3
            o.color = (heat * max(0, 1 - t * cool) ** 1.2, blue, t * life / 60, density * min(1, t * 8) * (1 - t) ** .9)
            for path in ("location", "scale", "color"):
                o.keyframe_insert(path, frame=f)
        for f, v in ((birth - 1, True), (birth, False), (birth + life, True)):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=f)
        return o

    def lamp(self, place, keys, blue, size=1.0):
        d = bpy.data.lights.new("LGT_fire", "POINT")
        d.color, d.shadow_soft_size = ((.25, .55, 1) if blue else (1, .45, .14)), size
        for f, e in keys:
            d.energy = e
            d.keyframe_insert("energy", frame=f)
        o = bpy.data.objects.new("LGT_fire", d)
        o.location = place
        self.coll.objects.link(o)

    def explosion(self, place, frame, size, blue=0):
        """size: radius of the fireball in metres."""
        r = self.rng

        def away(up=1.0):
            a, z = r.uniform(0, math.tau), r.uniform(.05, 1) * up
            return Vector((math.cos(a) * (1 - z * .5), math.sin(a) * (1 - z * .5), z))
        for _ in range(20):                                       # fireball that turns to black smoke
            d = away()
            self.puff(place + d * size * .25, d * size * r.uniform(1.6, 3.6), size * .5, size * r.uniform(1.2, 2.0), frame + r.uniform(0, 3), r.uniform(46, 76), r.uniform(.85, 1.15), 1.25, blue, .35, size * .22, 2.1)
        for _ in range(12):                                       # earth thrown up in fingers
            d = away(1.0) + Vector((0, 0, .9))
            self.puff(place, d * size * r.uniform(2.2, 4.0), size * .2, size * r.uniform(.6, 1.0), frame + r.uniform(0, 2), r.uniform(26, 40), .35, 1.2, blue, .4, -size * .15, 3.5)
        for _ in range(12):                                       # dust along the ground
            a = r.uniform(0, math.tau)
            self.puff(place + Vector((0, 0, .6)), Vector((math.cos(a), math.sin(a), .06)) * size * r.uniform(2.6, 4.6), size * .3, size * 1.1, frame + 1, r.uniform(34, 50), 0, .55, 0, .5)
        for k in range(46):                                       # stones and sparks
            o = bpy.data.objects.new("FX_bit", self.spark[blue] if k % 2 else self.stone)
            self.coll.objects.link(o)
            o.scale = (r.uniform(.012, .030) * size ** .7,) * 3 if k % 2 else (r.uniform(.03, .10) * size ** .6,) * 3
            v = away() * size * r.uniform(2.0, 5.5)
            for i in range(11):
                t = i * 3 / 24
                p = place + v * t + Vector((0, 0, -4.9 * t * t))
                o.location, o.rotation_euler = p, (t * 9, t * 7, k)
                o.keyframe_insert("location", frame=frame + i * 3)
                o.keyframe_insert("rotation_euler", frame=frame + i * 3)
            for f, v_ in ((frame - 1, True), (frame, False), (frame + r.uniform(16, 30), True)):
                o.hide_render = v_
                o.keyframe_insert("hide_render", frame=f)
        e = 1900 * size ** 2
        self.lamp(place + Vector((0, 0, size * .8)), [(frame - 1, 0), (frame, e), (frame + 3, e * .8), (frame + 9, e * .3), (frame + 22, e * .06), (frame + 40, 0)], blue, size * .5)

    def burning(self, place, size, last, blue=0, smoke=1.0, lamp=True, first=0):
        """A fire that keeps burning, with a column of smoke leaning in the wind."""
        r = self.rng
        for f in range(first - 28, last, 4):                             # many small tongues, wide at the foot, that rise and tear off
            for _ in range(3):
                x = r.gauss(0, .55)
                self.puff(place + Vector((x, r.uniform(-.3, .3), .1)) * size, Vector((.35, 0, r.uniform(1.4, 2.8) * max(.35, 1 - abs(x)))) * size, size * r.uniform(.6, .85), size * r.uniform(.25, .5), f + r.uniform(0, 4), r.uniform(16, 26), r.uniform(.65, .95), 1.15, blue, 1.1, 0, .75)
        if smoke:
            for f in range(first - 170, last, 13):
                self.puff(place + Vector((0, 0, size * 1.1)), Vector((.9, 0, 2.6)) * size ** .5, size * .9, size * r.uniform(2.6, 3.8), f + r.uniform(0, 5), 190, .10, .62 * smoke, blue, 2.5, 1.5 * size ** .5, 6)
        if lamp:
            self.lamp(place + Vector((0, -.4 * size, size * .8)), [(f, 1000 * size ** 2 * r.uniform(.7, 1.2)) for f in range(-1, last + 6, 3)], blue, size * .4)

    def breath(self, mouth, aim, first, last, reach, blue=1, strong=1.0):
        """Fire from the jaws. mouth(frame), aim(frame): place and direction."""
        r = self.rng
        for f in range(first, last):
            for _ in range(3):
                d = (aim(f) + Vector((r.gauss(0, .06), r.gauss(0, .06), r.gauss(0, .06)))).normalized()
                self.puff(mouth(f), d * reach * 1.9, reach * .035, reach * r.uniform(.22, .36), f + r.random(), r.uniform(20, 30), 1.05, 1.15, blue, .55, reach * .05, 1.15)
        mid = (first + last) / 2
        self.lamp(mouth(mid) + aim(mid).normalized() * reach * .6, [(first - 1, 0), (first + 4, 55 * strong * reach ** 2), (last, 55 * strong * reach ** 2), (last + 14, 0)], blue, reach * .1)


def people(s, places, near, far):
    """places: (group, x, y, turn, metres per second). A group moves by itself; its copies share everything."""
    names = sorted({p[0] for p in places})
    with bpy.data.libraries.load(film.asset("humans/crowd/fighters_v001.blend"), link=True) as (_, to):
        to.meshes = list(names)
    mats, groups = {}, {}
    coll = bpy.data.collections.new("CROWD_battle")
    s.collection.children.link(coll)
    for name, me in zip(names, to.meshes):
        o = bpy.data.objects.new("group_" + name, me)
        for slot in o.material_slots:
            m = slot.material
            if m.name not in mats:
                mats[m.name] = m.copy()
                film.fade_into_mist(mats[m.name], near, far, SMOKE_AIR)
            slot.link = "OBJECT"
            slot.material = mats[m.name]
        groups[name] = bpy.data.collections.new("GROUP_" + name)
        groups[name].objects.link(o)
    for i, (name, x, y, turn, speed, *up) in enumerate(places):
        o = bpy.data.objects.new(f"war_{i:03}", None)
        o.instance_type, o.instance_collection = "COLLECTION", groups[name]
        coll.objects.link(o)
        a = math.radians(turn)
        o.rotation_euler.z = a
        go = Vector((-math.sin(a), math.cos(a), 0)) * speed / 24
        for f in (0, s.frame_end + 6):
            p = Vector((x, y, 0)) + go * f
            o.location = (p.x, p.y, up[0] if up else rise(p.y))
            o.keyframe_insert("location", frame=f)
        for la in o.animation_data.action.layers:
            for c in (c for st in la.strips for b in st.channelbags for c in b.fcurves):
                for k in c.keyframe_points:
                    k.interpolation = "LINEAR"


def wyverns(s, flights, near, far):
    """flights: (path(frame), size, bank). They beat like the dragons and keep looking where they fly."""
    with bpy.data.libraries.load(film.asset("dragons/wyverns/wyvern_v002.blend")) as (_, to):
        to.objects = ["other_wyvern"]
    first = to.objects[0]
    for m in first.data.materials:
        out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
        last = out.inputs[0].links[0].from_node
        torn = last.type == "MIX_SHADER" and last.inputs[2].links and last.inputs[2].links[0].from_node.type == "BSDF_TRANSPARENT"
        if torn:                                                  # the mist colours the skin, not the holes in it
            m.node_tree.links.new(last.inputs[1].links[0].from_socket, out.inputs[0])
        film.fade_into_mist(m, near, far, (.085, .095, .110), .72)
        if torn:
            m.node_tree.links.new(out.inputs[0].links[0].from_socket, last.inputs[1])
            m.node_tree.links.new(last.outputs[0], out.inputs[0])
    rng = random.Random(31)
    coll = bpy.data.collections.new("CH_wyverns")
    s.collection.children.link(coll)
    kinds = []
    for k, (path, size, bank) in enumerate(flights):
        o = first.copy()
        if k < 5:
            o.data = o.data.copy()
            kinds.append(o.data)
        else:                                                     # further ones share a wingbeat with an earlier one
            o.data = kinds[k % 5]
        o.name = f"WYVERN_{k:02}"
        o.scale, o.rotation_mode = (size,) * 3, "XYZ"
        coll.objects.link(o)
        beat, phase, keys = rng.uniform(.95, 1.2) * (.42 / size) ** .5, rng.random(), o.data.shape_keys.key_blocks
        for f in range(-2, s.frame_end + 8, 3):
            where = (beat * f / 24 + phase) % 1 * 8
            for b in range(8 if k < 5 else 0):
                d = abs(where - b)
                keys[f"beat_{b}"].value = max(0, 1 - min(d, 8 - d))
                keys[f"beat_{b}"].keyframe_insert("value", frame=f)
            v = path(f + 2) - path(f - 2)
            o.location = path(f)
            o.rotation_euler = (math.radians(-6) - math.atan2(v.z, math.hypot(v.x, v.y)), math.radians(bank), math.atan2(v.x, -v.y))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    bpy.data.objects.remove(first)


def mouth_of(path, size):
    """Place of the jaws and the direction of flight."""
    ahead = lambda f: (path(f + 2) - path(f - 2)).normalized()
    return (lambda f: path(f) + ahead(f) * 21 * size + Vector((0, 0, 2.2 * size))), ahead


def ruins(s, mist, spots):
    """Broken stone, fallen poles and craters, so that the field has been fought over for a while."""
    rng, b = random.Random(4), parade_ground.Build()
    for x, y, wide in spots:
        for _ in range(26):
            a, r = rng.uniform(0, math.tau), wide * rng.random() ** .6
            q = rng.uniform(.15, .9) * (1.2 - r / wide)
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            b.box(px, py, rise(py) - .1, q * rng.uniform(.7, 1.6), q * rng.uniform(.7, 1.6), q * rng.uniform(.5, 1), 0, rng.uniform(.6, .95))
        for _ in range(3):
            a = rng.uniform(0, math.pi)
            c, d = Vector((x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), rise(y) + .2)), Vector((math.cos(a), math.sin(a), rng.uniform(.1, .5))) * rng.uniform(1.5, 3)
            i, up = len(b.v), Vector((0, 0, .09))
            side = Vector((-d.y, d.x, 0)).normalized() * .09
            b.v += [tuple(c + e * d + p) for e in (-1, 1) for p in (side, up, -side, -up)]
            b.f += [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]
            b.m += [1] * 4
    stone, wood = parade_ground.stone(.8), parade_ground.plain("MAT_burnt_wood", (.012, .010, .009), .7)
    mist(stone)
    mist(wood)
    s.collection.objects.link(bpy.data.objects.new("ENV_ruins", b.mesh("ENV_ruins", [stone, wood])))


def field(s, _):
    """Shot 1. The camera rises out of the running soldiers; before the college the two armies crash into each other."""
    film.no_marker()
    for o in [o for o in s.objects if o.name.startswith(("block_", "dragon_"))]:
        bpy.data.objects.remove(o)
    bpy.data.objects["ENV_hills_near"].hide_render = True
    film.STORM_MIST = SMOKE_AIR
    film.basgiath((-10, 780, 6), 1.0, (.60, .63, .67))
    s.frame_end = 72
    mist = lambda m: film.fade_into_mist(m, 25, 520, SMOKE_AIR)
    parade_ground.build(s, Matrix(), rise, 28.7, 45, 640, mist, near=-40, platform=215, side_poles=60, lamps=4)
    mountain_valley.build(s, Matrix(), rise, lambda y: 92 + .16 * y, 95, 770, 74, lambda m: film.fade_into_mist(m, 80, 1250, SMOKE_AIR, .80), forest=350, trees=1900)
    film.storm_sky(s, Vector((.35, 1, .30)), .72)
    film.storm_light(s, .016)
    bpy.data.objects["LGT_sun"].data.energy = 1.2
    d = bpy.data.lights.new("LGT_from_behind", "SUN")             # a little sky light from behind us, so that the uniforms can be read
    d.energy, d.color, d.angle = .75, (.80, .89, 1), math.radians(60)
    lamp = bpy.data.objects.new("LGT_from_behind", d)
    lamp.rotation_euler = Vector((-.45, -.75, .60)).to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(lamp)
    cam = s.camera
    cam.animation_data_clear()
    for f in range(1, 73, film.STEP):
        k = at([(-20, 0), (78, 1)], f)
        shake = .10 * sum(math.exp(-(f - b) / 6) * (f >= b) for b in (13, 37, 58))
        cam.location = (0, 4 * k, 2.3 + 11.7 * k)
        cam.rotation_euler = (math.radians(96.2 - 4.4 * k + shake * math.sin(f * 2.1) * 3), 0, math.radians(shake * 2 * math.sin(f * 1.7)))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    rng, places = random.Random(12), []
    for x, y in ((-9, 6), (9.5, 5), (-20, 9), (21, 10), (-3.5, 17), (8, 19), (-14, 21)):          # runners right in front of us
        places.append((f"war_run_{rng.choice(('riders', 'infantry'))}_near_{rng.randrange(2)}", x, y, rng.uniform(-6, 6), 4.6))
    y = 31
    while y < 78:                                                 # the charge
        for i in range(-6, 7):
            x = i * 21 + rng.uniform(-4, 4)
            if abs(x) < .62 * y + 12:
                places.append((f"war_run_{rng.choice(('riders', 'infantry', 'infantry'))}_middle_{rng.randrange(2)}", x, y + rng.uniform(-3, 3), rng.uniform(-7, 7), 4.4))
        y += 14
    while y < 200:                                                # the clash, then the enemy
        k = (y - 78) / 122
        for i in range(-8, 9):
            x = i * 18 + rng.uniform(-5, 5)
            if abs(x) > min(.60 * y + 10, 84 + .14 * y) or (abs(x) < 26 and y > 190):
                continue
            if rng.random() > k * 1.15:
                places.append((f"war_fight_{rng.choice(('riders', 'infantry'))}_middle_{rng.randrange(2)}", x, y, rng.uniform(-30, 30), 0))
            places.append((f"war_{'fight' if rng.random() > k else 'cast'}_{rng.choice(('purple', 'red'))}_middle", x + 4, y + 13, 180 + rng.uniform(-35, 35), 0))
        y += 13
    for _ in range(16):
        y = rng.uniform(26, 130)
        places.append((f"war_fallen_{rng.choice(('infantry', 'riders', 'venin'))}", rng.uniform(-.5, .5) * y, y, rng.uniform(0, 360), 0))
    people(s, places, 25, 520)
    film.rng = rng
    fire = Fire(s)
    for x, y, size in ((-31, 74, 2.6), (27, 96, 3.4), (-58, 128, 4.5), (62, 150, 5), (14, 63, 1.4), (-22, 170, 5.5), (88, 232, 7), (-104, 262, 8), (-60, 372, 7), (72, 402, 7)):
        fire.burning(Vector((x, y, rise(y))), size, 78, lamp=y < 160)
    for (x, y), f, size, blue in (((-24, 88), 12, 7.5, 0), ((33, 74), 36, 6.5, 0), ((-52, 140), 26, 10, 1), ((12, 128), 57, 9, 1), ((70, 190), 4, 13, 0), ((-11, 58), 64, 4.5, 0), ((-78, 210), 46, 12, 0)):
        fire.explosion(Vector((x, y, rise(y) + 1)), f, size, blue)
    # The college burns
    for x, z, size in ((-150, 78, 26), (-262, 46, 20), (205, 95, 20), (95, 150, 16)):
        fire.burning(Vector((x, 760, z + 6)), size, 78, lamp=False, smoke=.8)
    # Wyverns: two over the battle, more round the towers
    low = lambda f: Vector((66 - 1.0 * f, 205 - .45 * f, 36 + 3 * math.sin(f / 22)))
    left = lambda f: Vector((-104 + .62 * f, 268 - .30 * f, 53 - .05 * f))
    circles = [(lambda f, a=a, r=r, z=z, cx=cx: Vector((cx + r * math.cos(a + f / 95), 570 + .5 * r * math.sin(a + f / 95), z + 8 * math.sin(a * 3 + f / 40)))) for a, r, z, cx in
               ((.4, 95, 120, -120), (2.4, 120, 138, 90), (3.9, 90, 96, 190), (5.2, 130, 128, -30), (1.5, 160, 150, 20), (4.6, 70, 92, -230))]
    wyverns(s, [(low, .50, 14), (left, .46, -12)] + [(c, .55, 16) for c in circles], 60, 980)
    mouth, ahead = mouth_of(low, .50)
    fire.breath(mouth, lambda f: ahead(f) + Vector((0, -.1, -.55)), 16, 62, 42)
    ruins(s, mist, [(-24, 88, 7), (33, 74, 6), (-31, 74, 5), (27, 96, 6), (14, 63, 4), (-15, 40, 4), (17, 37, 4)])


def scatter(rng, count, inside, seed=0):
    """Places in loose, uneven knots, as fighting breaks up a line: never rows or squares."""
    from mathutils import noise
    out, tries = [], 0
    while len(out) < count and tries < count * 30:
        tries += 1
        p = inside()
        if p and noise.noise(Vector((p[0] / 26, p[1] / 26, seed))) + .5 * noise.noise(Vector((p[0] / 9, p[1] / 9, seed + 3))) > rng.uniform(-.55, .12):
            out.append(p)
    return out


def siege(s, fx, world, first, last, towers, blasts, breaths, count, centre, near, far, size=.62, lamp=False):
    """The wyverns attack the college: they circle and dive at it, blue fire strikes the towers, which burn.

    world(x, y, z): place in the scene. centre: middle of the swarm. breaths: (wyvern, first frame, last frame)."""
    rng, ways = random.Random(41), []
    cx, cy, cz = centre
    for k in range(count):
        a, wide, up, turn, dive = rng.uniform(0, math.tau), rng.uniform(70, 230), rng.uniform(-28, 62), rng.choice((-1, 1)) * rng.uniform(52, 80), rng.uniform(8, 26)
        ways.append((lambda f, a=a, w=wide, u=up, t=turn, d=dive: world(cx + w * math.cos(a + f / t), cy + .22 * w * math.sin(a + f / t), cz + u + d * math.sin(a * 3 + f / 27)), size * rng.uniform(.85, 1.15), 18 * (1 if turn > 0 else -1)))
    wyverns(s, ways, near, far)
    for k, a, b in breaths:
        jaws, ahead = mouth_of(ways[k][0], ways[k][1])
        target = world(*towers[k % len(towers)][:3])
        fx.breath(jaws, lambda f, j=jaws, t=target: (t - j(f)).normalized(), a, b, 85, strong=.4)
    for x, y, z, wide, blue in towers:
        fx.burning(world(x, y, z), wide, last, blue, first=first, lamp=False, smoke=.9)
    for x, y, z, f, wide, blue in blasts:
        fx.explosion(world(x, y, z), f, wide, blue)


def embers(fx, world, box, count, last):
    """Glowing ash that drifts through the air."""
    r = fx.rng
    for k in range(count):
        o = bpy.data.objects.new("FX_ember", fx.spark[0])
        fx.coll.objects.link(o)
        o.scale = (r.uniform(.012, .035),) * 3
        p = Vector([r.uniform(a, b) for a, b in box])
        v = Vector((r.uniform(1.0, 3.5), r.uniform(-1.5, .5), r.uniform(.2, 1.8)))
        turn = r.uniform(0, 6)
        for f in range(0, last + 8, 8):
            t = f / 24
            o.location = world(*(p + v * t + Vector((.5 * math.sin(t * 2 + turn), 0, .4 * math.sin(t * 2.7 + turn)))))
            o.keyframe_insert("location", frame=f)


def clash(rng, spots, floor=None, ours=.5):
    """Mixed fighting for a list of (x, y, turn towards the enemy, share of the way to the enemy)."""
    out = []
    for x, y, turn, k in spots:
        z = () if floor is None else (floor,)
        r = rng.random()
        if r > k * 1.25:
            act = "run" if k < .35 and rng.random() < .8 else "fight"
            out.append((f"war_{act}_{rng.choice(('riders', 'infantry', 'infantry'))}_middle_{rng.randrange(2)}", x, y, turn + rng.gauss(0, 14), 4.0 if act == "run" else 0, *z))
        if r > .35 + (1 - k) * .55 or k > .8:
            a = math.radians(turn)
            out.append((f"war_{rng.choice(('cast', 'fight'))}_{rng.choice(('purple', 'red'))}_middle", x - 11 * math.sin(a), y + 11 * math.cos(a), turn + 180 + rng.gauss(0, 20), 0, *z))
    return out


def grapple(s, fire, meet, ground, first, hit, kind="red_scorpiontail", size=.50):
    """One of our dragons seizes a wyvern from above and drives it into the ground."""
    with bpy.data.libraries.load(film.asset("dragons/others/others_v002.blend")) as (_, to):
        to.objects = ["other_" + kind]
    with bpy.data.libraries.load(film.asset("dragons/wyverns/wyvern_v002.blend")) as (_, wy):
        wy.objects = ["other_wyvern"]
    ours, theirs = to.objects[0], wy.objects[0]
    ours.name, theirs.name = "OTHER_hunter", "WYVERN_prey"
    for o in (ours, theirs):
        s.collection.objects.link(o)
        o.scale, o.rotation_mode = (size, size, size), "QUATERNION"
        o.scale *= 1.0 if o is ours else .92
    side = 1 if ground.x > meet.x else -1
    calm = Vector((side * 1.0, -.75, 0)).normalized()             # direction of the wyvern before it is caught
    beat = lambda o, f, speed, k=1.0: [setattr(q, "value", k * max(0, 1 - min(d, 8 - d))) for b in range(8) for q, d in ((o.data.shape_keys.key_blocks[f"beat_{b}"], abs((f / 24 * speed) % 1 * 8 - b)),)]
    from mathutils import Quaternion
    last = {}
    for f in range(-1, s.frame_end + 6, 2):
        fall = at([(first, 0), (hit, 1)], f)
        drop = max(0, min(1, (f - first) / (hit - first)))
        if f < first:
            w = meet + calm * (f - first) * .62
        else:
            w = meet.lerp(ground, drop)
            w.z = ground.z + (meet.z - ground.z) * (1 - drop ** 1.9)
        shake = math.exp(-max(0, f - hit) / 5) * (f >= hit)
        w = w + Vector((0, 0, 1.1 * shake * math.sin(f * 1.5)))
        roll = 142 * at([(first - 2, 0), (first + (hit - first) * .55, 1)], f)                                   # thrown on its back
        yaw = math.atan2(calm.x, -calm.y) + 1.1 * fall
        qw = Quaternion((0, 0, 1), yaw) @ Quaternion((0, 1, 0), math.radians(roll)) @ Quaternion((1, 0, 0), math.radians(18 * fall * (1 - at([(hit - 4, 0), (hit, 1)], f))))
        near = at([(first - 44, 0), (first, 1)], f)
        above = Vector((0, 0, 11.5 * size))
        start = meet + Vector((-side * 46, 62, 44))
        d = start.lerp(w + above, near ** 1.5) if f < first else w + above * (1 - .12 * at([(hit, 0), (hit + 6, 1)], f))
        dive = 38 * at([(first - 40, 0), (first - 16, 1)], f) * (1 - at([(first - 8, 0), (first + 4, 1)], f)) + 24 * at([(first + 2, 0), (first + 12, 1)], f) * (1 - at([(hit - 6, 0), (hit + 5, 1)], f))
        qd = Quaternion((0, 0, 1), yaw + .5 * (1 - near) * side) @ Quaternion((1, 0, 0), math.radians(dive - 6)) @ Quaternion((0, 1, 0), math.radians(10 * math.sin(f / 7) * near))
        beat(theirs, f, 1.5 if f < first else 2.4, 1 if f < hit else max(.25, 1 - (f - hit) / 26))
        beat(ours, f, 1.1 if near < .5 else .75 if f < first else 1.7)
        for o, p, q in ((theirs, w, qw), (ours, d, qd)):
            if o in last and last[o].dot(q) < 0:
                q.negate()
            last[o] = q.copy()
            o.location, o.rotation_quaternion = p, q
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
            for b in range(8):
                o.data.shape_keys.key_blocks[f"beat_{b}"].keyframe_insert("value", frame=f)
    r = fire.rng                                                  # earth and dust when they strike, no fire
    foot = Vector((ground.x, ground.y, .5))
    for k in range(46):
        a = r.uniform(0, math.tau)
        out = Vector((math.cos(a), math.sin(a), 0))
        fire.puff(foot + out * r.uniform(2, 14), out * r.uniform(14, 34) + Vector((0, 0, r.uniform(2, 15))), r.uniform(3, 5), r.uniform(9, 17), hit + r.uniform(-1, 3), r.uniform(40, 74), 0, 1.0, 0, .55, .8)
    for k in range(60):
        o = bpy.data.objects.new("FX_bit", fire.stone)
        fire.coll.objects.link(o)
        o.scale = (r.uniform(.12, .55),) * 3
        a = r.uniform(0, math.tau)
        v = Vector((math.cos(a) * r.uniform(5, 20), math.sin(a) * r.uniform(5, 20), r.uniform(7, 21)))
        for i in range(13):
            t = i * 3 / 24
            o.location, o.rotation_euler = foot + v * t + Vector((0, 0, -4.9 * t * t)), (t * 8, t * 6, k)
            o.keyframe_insert("location", frame=hit + i * 3)
            o.keyframe_insert("rotation_euler", frame=hit + i * 3)
        for f, h in ((hit - 1, True), (hit, False), (hit + 36, True)):
            o.hide_render = h
            o.keyframe_insert("hide_render", frame=f)
    for o, near_ in ((theirs, 0), (ours, 0)):
        for m in o.data.materials:
            out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
            node = out.inputs[0].links[0].from_node
            if not (node.type == "MIX_SHADER" and node.inputs[2].links and node.inputs[2].links[0].from_node.type == "BSDF_TRANSPARENT"):
                film.fade_into_mist(m, 60, 700, SMOKE_AIR, .7)


def fire(s, source):
    """Shot 3. Tairn leads the dragons in over the battle, burns a path through the enemy and passes close above us."""
    for o in [o for o in s.objects if o.name.startswith(("block_", "dragon_"))]:
        bpy.data.objects.remove(o)
    film.STORM_MIST = SMOKE_AIR
    film.crowd_now = lambda _: None
    film.overhead(s, source)
    mist = lambda m: film.fade_into_mist(m, 25, 520, SMOKE_AIR)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    bpy.data.objects["LGT_sun"].data.energy = 1.8
    parade_ground.build(s, Matrix(), rise, 28.7, 45, 740, lambda m: film.fade_into_mist(m, 25, 1100, SMOKE_AIR, .8), near=-40, wild=True, wet=.8)
    mountain_valley.build(s, Matrix(), rise, lambda y: 84 + .24 * y, 60, 760, 80, lambda m: film.fade_into_mist(m, 80, 1150, SMOKE_AIR, .82), forest=470, trees=1900, wide=300)
    film.basgiath((-6, 800, 4), .74, (.60, .65, .70), top=(.50, .74))
    for o in s.objects:
        if o.name.startswith("ENV_mountain_"):                    # these layers would stand in front of the college
            o.hide_render = True
    rng = random.Random(15)

    def inside():
        y = 24 + 330 * rng.random() ** 1.25
        x = rng.uniform(-1, 1) * min(.72 * y + 10, 88 + .36 * y)
        return x, y, rng.gauss(0, 25), max(0, min(1, (y - 26) / 75))
    places = clash(rng, scatter(rng, 330, inside, 2))
    for x, y in ((-10, 5), (9, 6), (-22, 11), (20, 9), (-4, 16), (12, 19)):
        places.append((f"war_run_{rng.choice(('riders', 'infantry'))}_near_{rng.randrange(2)}", x, y, rng.uniform(-8, 8), .9))
    for _ in range(18):
        y = rng.uniform(24, 150)
        places.append((f"war_fallen_{rng.choice(('infantry', 'riders', 'venin'))}", rng.uniform(-.6, .6) * y, y, rng.uniform(0, 360), 0))
    people(s, places, 25, 520)
    fx = Fire(s)
    rig = next(o for o in s.objects if o.type == "ARMATURE")
    # Tairn's fire: the jaw opens, the stream strikes the ground ahead of him and leaves it burning
    first, last = 84, 176
    jaw = rig.pose.bones["jaw"]
    for f in range(first - 14, last + 16, 2):
        open_ = at([(first - 12, 0), (first, 1)], f) * (1 - at([(last, 0), (last + 14, 1)], f))
        flight.turn(jaw, x=-8 + JAW * open_)
        jaw.keyframe_insert("rotation_quaternion", frame=f)
    mouth = {}
    for f in range(first, last + 1):
        s.frame_set(f)
        head = rig.matrix_world @ rig.pose.bones["head"].matrix
        lip = rig.matrix_world @ rig.pose.bones["jaw"].tail
        mouth[f] = lip.copy()
    hits = lambda f: Vector((mouth[f].x * .6 + 9 * math.sin(f / 13), mouth[f].y - 34, rise(mouth[f].y)))
    r = fx.rng
    for f in range(first, last):
        for _ in range(5):
            p, q = mouth[f], hits(f) + Vector((r.gauss(0, 3), r.gauss(0, 3), 0))
            d = q - p
            fx.puff(p + d * r.uniform(0, .05), d * 3.0 + Vector((0, -29, 0)) * .5, 1.7, r.uniform(9, 15), f + r.random(), r.uniform(20, 32), 1.1, 1.2, 0, .42, 4, 1.05)
        if f % 6 == 0:
            q = hits(f)
            for _ in range(5):
                fx.puff(q + Vector((r.gauss(0, 6), r.gauss(0, 3), 1)), Vector((r.gauss(0, 8), r.gauss(0, 5), r.uniform(6, 15))), 4, r.uniform(9, 15), f + 7 + r.uniform(0, 5), r.uniform(44, 72), 1.0, 1.1, 0, .7, 2, 1.5)
        if f % 13 == 0:
            q = hits(f) + Vector((r.uniform(-4, 4), 0, 0))
            fx.burning(q, r.uniform(3, 4.6), 244, first=f + 40, smoke=.7, lamp=f % 26 == 0)
    fx.lamp(Vector((3, 90, 14)), [(first - 1, 0), (first + 6, 7e4), (last, 6e4), (last + 20, 1e4)], 0, 7)
    lamp = bpy.data.objects.new("LGT_breath", bpy.data.lights.new("LGT_breath", "POINT"))              # his own fire lights his face and chest
    lamp.data.color, lamp.data.shadow_soft_size = (1, .47, .15), 3
    s.collection.objects.link(lamp)
    for f in range(first - 2, last + 8, 2):
        g = max(first, min(last, f))
        lamp.location = mouth[g] + (hits(g) - mouth[g]).normalized() * 9
        lamp.data.energy = 5.5e4 * (first <= f <= last) * r.uniform(.8, 1.15)
        lamp.keyframe_insert("location", frame=f)
        lamp.data.keyframe_insert("energy", frame=f)
    for (x, y), size in (((-38, 82), 2.8), ((41, 104), 3.4), ((-74, 150), 5), ((88, 190), 6), ((-130, 270), 8), ((22, 235), 5)):
        fx.burning(Vector((x, y, rise(y))), size, 244, lamp=y < 160)
    for (x, y), f, size, blue in (((-30, 96), 8, 7, 1), ((44, 86), 34, 6.5, 0), ((-70, 170), 52, 11, 0), ((62, 150), 74, 9, 1), ((-26, 70), 128, 5.5, 0), ((40, 78), 150, 6, 0)):
        fx.explosion(Vector((x, y, rise(y) + 1)), f, size, blue)
    grapple(s, fx, Vector((-72, 150, 45)), Vector((-36, 92, 7.0)), 72, 116)
    # Wyverns that come at the dragons
    ways = [(lambda f: Vector((112 - .75 * f, 150 + .25 * f, 40 + 6 * math.sin(f / 30))), .48, 12), (lambda f: Vector((-150 + .7 * f, 250 - .1 * f, 66 + 4 * math.sin(f / 24))), .46, -14),
            (lambda f: Vector((170 - .5 * f, 330 - .3 * f, 78)), .50, 10), (lambda f: Vector((-40 - .5 * f, 380 - .2 * f, 88)), .5, 8)]
    wyverns(s, ways, 60, 760)
    siege(s, fx, lambda x, y, z: Vector((x, y, z)), 0, 244, [(-118, 775, 78, 17, 0), (84, 775, 92, 15, 1), (-44, 775, 60, 13, 1), (150, 775, 66, 18, 0), (-170, 775, 48, 14, 0)],
          [(-90, 770, 96, 14, 17, 1), (104, 770, 118, 44, 18, 0), (-150, 770, 70, 70, 16, 1), (60, 770, 74, 98, 17, 1), (-60, 770, 104, 130, 19, 0), (140, 770, 84, 158, 17, 1)],
          [(0, 4, 40), (1, 50, 88), (2, 96, 130), (3, 20, 60)], 9, (0, 660, 118), 60, 900)
    embers(fx, lambda x, y, z: Vector((x, y, z)), ((-24, 14), (7, 46), (0, 15)), 150, 244)
    jaws, ahead = mouth_of(ways[0][0], .48)
    fx.breath(jaws, lambda f: ahead(f) + Vector((0, 0, -.5)), 6, 48, 38)
    ruins(s, mist, [(-30, 96, 6), (44, 86, 6), (-41, 112, 9), (15, 44, 4), (-17, 38, 4)])


JAW = 30


def take(s, source):
    """Shot 2. The approved ridge view and leap; below him the battle now rages in a valley between cliffs."""
    old = next(o for o in s.objects if o.type == "ARMATURE")
    place, yaw, floor = old.location.copy(), old.rotation_euler.z, -46
    turned = Matrix.Rotation(yaw, 3, "Z")
    film.COLLEGE = (860, 1.12)
    rng, places = random.Random(6), []

    def soldiers(objects, *_):                                    # the ranks of the old gathering give way to a loose fight
        for o, _, _ in objects:
            bpy.data.objects.remove(o)

        def inside():
            y = 45 + 590 * rng.random() ** 1.15
            q = turned @ Vector((rng.uniform(-212, 212), -y, 0)) + place
            return q.x, q.y, math.degrees(yaw) + 180 + rng.gauss(0, 25), max(0, min(1, (y - 40) / 200))
        places.extend(clash(rng, scatter(rng, 900, inside, 5), floor))
    film.soldiers = soldiers
    film.take(s, source)
    grey = (.190, .215, .245)
    for q in bpy.data.materials["MAT_grey_valley"].node_tree.nodes:      # the plain beyond has the colours of the battlefield
        if q.type == "BSDF_PRINCIPLED":
            q.inputs["Base Color"].default_value = (.045, .044, .043, 1)
        elif q.type == "EMISSION":
            q.inputs[0].default_value = (*grey, 1)
    people(s, places, 90, 760)
    mist = lambda m: film.fade_into_mist(m, 70, 800, grey)
    frame = Matrix.Translation((place.x, place.y, floor)) @ Matrix.Rotation(yaw + math.pi, 4, "Z")
    parade_ground.build(s, frame, lambda y: 0, 78.5, 60, 700, mist, near=-320, half=420, light=1.3, wet=.25, wild=True, since=177)
    mountain_valley.build(s, frame, lambda y: 0, lambda y: 215 + .02 * y, -330, 850, 105, mist, forest=560, trees=2300, step=8, wide=420, since=177)
    fx = Fire(s)
    world = lambda x, y, z=0: frame @ Vector((x, y, z))
    for x, y, size in ((-46, 150, 5), (58, 190, 6), (-110, 240, 8), (120, 300, 9), (24, 330, 7), (-60, 400, 10), (150, 150, 6), (-160, 330, 9), (80, 480, 10), (-75, 95, 4), (20, 110, 4), (95, 105, 5), (-130, 130, 6), (-20, 215, 5), (180, 230, 7), (-190, 190, 7)):
        fx.burning(world(x, y), size, 292, first=190, lamp=y < 230)
    for x, y, f, size, blue in ((-52, 105, 199, 9, 0), (-30, 170, 208, 11, 0), (46, 240, 212, 13, 1), (-90, 200, 224, 13, 0), (70, 330, 236, 15, 0), (-26, 300, 247, 14, 0), (-120, 380, 256, 16, 1), (34, 420, 264, 16, 0), (110, 300, 272, 14, 0), (-60, 360, 280, 15, 0)):
        fx.explosion(world(x, y, 1), f, size, blue)
    siege(s, fx, world, 190, 292, [(-160, 838, 84, 27, 0), (120, 838, 150, 22, 1), (-280, 838, 50, 24, 0), (225, 838, 106, 24, 0), (-70, 838, 96, 20, 1)],
          [(-210, 832, 120, 232, 25, 1), (170, 832, 170, 244, 27, 0), (-110, 832, 170, 254, 25, 1), (250, 832, 130, 264, 26, 1), (-250, 832, 90, 273, 28, 0), (90, 832, 110, 281, 25, 1)],
          [(0, 226, 262), (1, 240, 280), (2, 252, 290), (3, 262, 292)], 12, (0, 700, 150), 110, 1050, .85)
    # First view: wyverns stream past behind the ridge, all towards the college; smoke and flashes rise from below
    ahead = Vector((math.sin(yaw), -math.cos(yaw), 0))
    far = [((lambda f, c=Vector(c), v=v, k=k: c + ahead * v * (f - 100) + Vector((0, 0, 5 * math.sin(f / 26 + k)))), size, 8) for k, (c, v, size) in enumerate((
        ((-60, 250, 62), 1.15, .52), ((40, 330, 88), 1.05, .52), ((110, 300, 52), 1.2, .50), ((190, 420, 100), 1.0, .55), ((-150, 460, 92), .9, .55), ((250, 380, 66), 1.2, .5), ((20, 520, 118), .9, .55), ((-210, 330, 48), 1.0, .5), ((330, 460, 84), 1.2, .55)))]
    for x, y, size in ((-150, 300, 12), (-60, 380, 14), (70, 400, 15), (210, 340, 12), (-250, 420, 15)):
        fx.burning(Vector((x, y, -14)), size, 200, lamp=False, smoke=1.0)
    for x, y, f, size, blue in ((-95, 260, 44, 19, 0), (130, 300, 66, 22, 1), (-170, 300, 88, 22, 0), (170, 280, 108, 21, 0), (-110, 270, 128, 21, 1), (70, 280, 146, 20, 0), (-190, 320, 160, 22, 0)):
        fx.explosion(Vector((x, y, -6)), f, size, blue)
    s.frame_set(100)
    embers(fx, lambda x, y, z: s.camera.matrix_world @ Vector((x, y, z)), ((-26, 14), (-10, 10), (-60, -14)), 90, 176)
    cross = [((lambda f, x=x, y=y, z=z, v=v: world(x + v * (f - 236), y, z)), .5, 12) for x, y, z, v in ((-120, 210, 66, .75), (150, 330, 84, -.8), (-190, 430, 96, .5), (60, 520, 110, -.35))]
    wyverns(s, far + cross, 90, 900)
    jaws, ahead = mouth_of(cross[1][0], .5)
    fx.breath(jaws, lambda f: ahead(f) + Vector((0, 0, -.7)), 226, 276, 60)


if __name__ == "__main__":
    film.OTHERS_FILE = "dragons/others/others_v002.blend"
    shot, tairn, output = sys.argv[sys.argv.index("--") + 1:][:3]
    globals()[shot](bpy.context.scene, os.path.abspath(tairn))
    film.rain(bpy.context.scene, .30 if shot == "take" else .55)
    bpy.context.preferences.filepaths.save_version = 0
    flight.save(os.path.abspath(output))
