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

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_new_order_tests as film
import build_sh020_flight_test as flight
import mountain_valley
import parade_ground
from build_sh020_flight_test import at

SMOKE_AIR = (.175, .195, .220)                                    # darker than the calm mist: smoke hangs in the rain


def rise(y):
    return max(0, y - 150) * .025


FLAME = ((.0, (.09, .003, .0002)), (.22, (.50, .030, .002)), (.45, (1, .15, .006)), (.70, (1, .34, .025)), (1.0, (1, .62, .14)))
BLUE_FLAME = ((.0, (.003, .010, .10)), (.22, (.010, .06, .55)), (.45, (.03, .22, 1)), (.70, (.12, .52, 1)), (1.0, (.50, .84, 1)))
FOOT, ROOM = .29, 1.75              # height of a flame's foot in its cell; size of a cell compared to its fireball


class Fire:
    """All flames, smoke and explosions of a shot. Colour of each card: red = heat, green = blue fire?, alpha = density."""
    def __init__(self, s):
        self.s, self.n, self.rng, self.blasts = s, 0, random.Random(17), []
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
        self.rng2 = random.Random(23)                             # own dice for the simulated flames: nothing else in the shot moves
        self.burst, self.flame = self.simulated("burst"), self.simulated("flame")
        self.stone = bpy.data.meshes.new("FX_stone")
        self.stone.from_pydata([(1, 0, 0), (-.8, .3, 0), (0, 1, .2), (.1, -.9, 0), (0, 0, .7), (.2, 0, -.8)], [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
        self.stone.materials.append(parade_ground.plain("MAT_FX_stone", (.02, .018, .016), .8))
        self.spark = {}
        for blue, colour in ((0, (1, .38, .07)), (1, (.25, .62, 1))):
            m = bpy.data.materials.new(f"MAT_FX_spark_{blue}")
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value, b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (0, 0, 0, 1), (*colour, 1), 7
            me = bpy.data.meshes.new(f"FX_spark_{blue}")          # a small torn flake, never a clean diamond
            ball, dice = bmesh.new(), random.Random(5)
            bmesh.ops.create_icosphere(ball, subdivisions=2, radius=1)
            for v in ball.verts:
                v.co *= .62 + .5 * noise.noise(v.co * 1.7 + Vector((3, 1, 7))) + dice.uniform(0, .12)
                v.co.x *= 1.5
                v.co.z *= .7
            ball.to_mesh(me)
            ball.free()
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.materials.append(m)
            self.spark[blue] = me

    def simulated(self, kind):
        """A card that plays our own fire simulation (fire_simulation.py). The picture holds 16 x 16 cells: 4 fires of 64 moments.
        red = heat, green = light on the smoke, blue = share of flame, alpha = density. Colour of each card as above, but
        blue = how far the fire has burnt (burst) or its moment (flame: whole numbers are full rounds)."""
        n = parade_ground.Nodes(f"MAT_FX_{kind}")
        t, M = n.t, n.maths
        uv, info, look, at = n.new("TexCoord"), n.new("ObjectInfo"), n.new("SeparateColor"), n.new("SeparateXYZ")
        n.put(info.outputs["Color"], look.inputs[0])
        heat, blue, age, dice = look.outputs[0], look.outputs[1], look.outputs[2], info.outputs["Random"]
        n.put(uv.outputs["UV"], at.inputs[0])
        other = lambda k: M("FRACT", M("MULTIPLY", dice, k))     # more dice from the one
        x, y = M("SUBTRACT", at.outputs[0], .5), M("SUBTRACT", at.outputs[1], .5)
        if kind == "burst":                                       # turned, so that no two look alike
            a = M("MULTIPLY", M("SUBTRACT", other(37.7), .5), 2.2)
            x, y = M("SUBTRACT", M("MULTIPLY", x, M("COSINE", a)), M("MULTIPLY", y, M("SINE", a))), M("ADD", M("MULTIPLY", x, M("SINE", a)), M("MULTIPLY", y, M("COSINE", a)))
        x = M("MULTIPLY", x, M("SUBTRACT", M("MULTIPLY", M("GREATER_THAN", other(91.3), .5), 2), 1))
        swirl = n.new("TexNoise", noise_dimensions="4D")          # fine licks, smaller than the simulation can hold
        swirl.inputs["Scale"].default_value, swirl.inputs["Detail"].default_value = 9, 4
        n.put(uv.outputs["UV"], swirl.inputs["Vector"])
        n.put(M("ADD", M("MULTIPLY", dice, 70), M("MULTIPLY", age, 7)), swirl.inputs["W"])
        push = n.new("SeparateColor")
        n.put(swirl.outputs["Color"], push.inputs[0])
        x, y = (M("ADD", q, M("MULTIPLY", M("SUBTRACT", push.outputs[k], .5), .035)) for k, q in enumerate((x, y)))
        moment = M("MULTIPLY", M("MINIMUM", age, .999), 63) if kind == "burst" else M("MULTIPLY", M("FRACT", M("ADD", age, dice)), 64)
        first, part = M("FLOOR", moment), M("FRACT", moment)
        fire = M("FLOOR", M("MULTIPLY", other(13.1), 4))
        picture = bpy.data.images.get(f"FX_{kind}.png") or bpy.data.images.load(film.asset(f"effects/fire/{kind}_v001.png"), check_existing=True)
        picture.name, picture.colorspace_settings.name, picture.alpha_mode = f"FX_{kind}.png", "Non-Color", "CHANNEL_PACKED"
        inside = lambda q: M("MINIMUM", M("MAXIMUM", M("ADD", q, .5), .006), .994)

        def cell(k):
            place = n.new("CombineXYZ")
            row = M("ADD", M("MULTIPLY", fire, 4), M("FLOOR", M("DIVIDE", k, 16)))
            n.put(M("DIVIDE", M("ADD", M("MODULO", k, 16), inside(x)), 16), place.inputs[0])
            n.put(M("SUBTRACT", 1, M("DIVIDE", M("SUBTRACT", M("ADD", row, 1), inside(y)), 16)), place.inputs[1])
            q = n.new("TexImage", image=picture, interpolation="Cubic", extension="EXTEND")
            n.put(place.outputs[0], q.inputs[0])
            return q
        one, two = cell(first), cell(M("MODULO", M("ADD", first, 1), 64) if kind == "flame" else M("MINIMUM", M("ADD", first, 1), 63))
        both = n.new("SeparateColor")
        n.put(n.mix(part, one.outputs[0], two.outputs[0]), both.inputs[0])
        dense = M("ADD", M("MULTIPLY", one.outputs[1], M("SUBTRACT", 1, part)), M("MULTIPLY", two.outputs[1], part))
        far = M("SQRT", M("ADD", M("MULTIPLY", x, x), M("MULTIPLY", y, y)))
        dense = M("MULTIPLY", dense, n.ramp(far, .40, .50, 1, 0) if kind == "burst" else n.ramp(M("ABSOLUTE", x), .42, .5, 1, 0))
        dense = M("MULTIPLY", dense, n.ramp(both.outputs[2], 0, .5, .5, 1.25))                 # its smoke is thinner than its fire
        dense = M("MINIMUM", M("MULTIPLY", dense, info.outputs["Alpha"]), 1)
        hot = M("MULTIPLY", both.outputs[0], M("ADD", .25, M("MULTIPLY", heat, .85)))
        if kind == "burst":                                       # white-hot in the folds, dark and sooty at the rims, torn into fine threads
            thread = n.new("TexNoise", noise_dimensions="4D")
            thread.inputs["Scale"].default_value, thread.inputs["Detail"].default_value, thread.inputs["Roughness"].default_value, thread.inputs["Distortion"].default_value = 5, 7, .62, 1.6
            n.put(uv.outputs["UV"], thread.inputs["Vector"])
            n.put(M("ADD", M("MULTIPLY", dice, 50), M("MULTIPLY", age, 4)), thread.inputs["W"])
            fold = M("SUBTRACT", 1, M("MULTIPLY", M("ABSOLUTE", M("SUBTRACT", thread.outputs[0], .5)), 5.5))
            hot = n.ramp(M("ADD", hot, M("MULTIPLY", M("SUBTRACT", fold, .5), .32)), .16, 1.0)
        hot = M("MINIMUM", M("MAXIMUM", hot, 0), 1)
        ramps = []
        for colours in (FLAME, BLUE_FLAME):
            q = n.new("ValToRGB")
            e = q.color_ramp.elements
            e[0].position, e[0].color, e[1].position, e[1].color = colours[0][0], (*colours[0][1], 1), colours[-1][0], (*colours[-1][1], 1)
            for where, c in colours[1:-1]:
                e.new(where).color = (*c, 1)
            n.put(hot, q.inputs[0])
            ramps.append(q.outputs[0])
        shade = n.mix(both.outputs[1], (.012, .0125, .014, 1), (.085, .090, .098, 1))
        glow, clear, mix = n.new("Emission"), n.new("BsdfTransparent"), n.new("MixShader")
        shine = n.new("VectorMath", operation="SCALE")            # colour with its strength, before smoke is mixed in
        n.put(n.mix(blue, *ramps), shine.inputs[0])
        n.put(M("ADD", .7 if kind == "flame" else .45, M("MULTIPLY", M("POWER", hot, 2.2), 9 if kind == "flame" else 11)), shine.inputs["Scale"])
        n.put(n.mix(n.ramp(both.outputs[2], .05, .75), shade, shine.outputs[0]), glow.inputs[0])
        n.put(dense, mix.inputs[0])
        n.put(clear.outputs[0], mix.inputs[1])
        n.put(glow.outputs[0], mix.inputs[2])
        n.put(mix.outputs[0], t.nodes["Material Output"].inputs[0])
        t.nodes.remove(n.b)
        me = self.card.copy()
        me.name = f"FX_{kind}_card"
        me.materials[0] = n.mat
        return me

    def flames(self, place, size, last, blue, first):
        """A burning fire: two cards of the simulated flame, one a little behind the other."""
        r = self.rng2
        for k, (side, back, big) in enumerate(((-.22, .25, r.uniform(3.9, 4.5)), (.28, -.2, r.uniform(3.1, 3.7)))):
            o = bpy.data.objects.new(f"FX_flame_{self.n:04}", self.flame)
            self.n += 1
            self.coll.objects.link(o)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            c = o.constraints.new("TRACK_TO")
            c.target, c.track_axis, c.up_axis = self.s.camera, "TRACK_Z", "UP_Y"
            o.location = place + Vector((side, back, big * FOOT)) * size
            o.scale = (big * size * (1 if r.random() < .5 else .9), big * size, 1)
            pace = r.uniform(.95, 1.15) * min(1.0, (4 / size) ** .3) / 64                      # great fires move more slowly
            a, b = first - 24, last + 8
            for f in range(a, b + 1, 4):
                o.color = (r.uniform(.8, 1), blue, (f - a) * pace, min(1, (f - a) / 20))
                o.keyframe_insert("color", frame=f)
            for f, v in ((a - 1, True), (a, False), (b, True)):
                o.hide_render = v
                o.keyframe_insert("hide_render", frame=f)

    def lick(self, start, speed, small, big, birth, life, heat, density, blue, drag, lift, cool):
        """Like puff, but a long tongue of flame that points where it flies: for the stream from Tairn's jaws. Needs self.eye[frame]."""
        o = bpy.data.objects.new(f"FX_lick_{self.n:04}", self.flame)
        self.n += 1
        self.coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        o.rotation_mode = "QUATERNION"
        q = self.rng2
        wide, moment, before = q.uniform(.75, 1.1), q.uniform(0, 1), None
        for i in range(9):
            t = i / 8
            f, sec = birth + life * t, life * t / 24
            o.location = start + speed * drag * (1 - math.exp(-sec / drag)) + Vector((0, 0, lift * sec))
            size = (small + (big - small) * (1 - (1 - t) ** 1.8)) * 2.5
            o.scale = (size * wide * .8, size, 1)
            z = (self.eye[min(max(self.eye), max(min(self.eye), round(f)))] - o.location).normalized()
            y = speed.normalized() * (1 - t) + Vector((0, 0, .9)) * t       # at the end the flame rises as flames do
            y = (y - z * y.dot(z)).normalized()
            turn = Matrix((y.cross(z), y, z)).transposed().to_quaternion()
            if before and before.dot(turn) < 0:
                turn.negate()
            o.rotation_quaternion = before = turn
            o.color = (heat * (1.15 - .4 * t), blue, moment + life * t / 64 * 1.5, density * 1.5 * min(1, t * 9) * (1 - t) ** .7)
            for path in ("location", "scale", "color", "rotation_quaternion"):
                o.keyframe_insert(path, frame=f)
        for f, v in ((birth - 1, True), (birth, False), (birth + life, True)):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=f)

    def puff(self, start, speed, small, big, birth, life, heat, density, blue=0, drag=.8, lift=0.0, cool=1.6, loop=False):
        """One card. heat falls to zero during its life, then it is smoke."""
        real = heat > .5                                          # flame: from the simulation; plain smoke and dust stay as they were
        o = bpy.data.objects.new(f"FX_fire_{self.n:04}", self.burst if real else self.card)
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
            if real:                                              # the simulated fireball fills a part of its cell only
                o.scale = [q * ROOM for q in o.scale]
                o.color = (heat, blue, min(1, .02 + t * cool * .36), density * min(1, t * 10) * min(1, (1 - t) * 4))
            else: o.color = (heat * max(0, 1 - t * cool) ** 1.2, blue, t * life / 60, density * min(1, t * 8) * (1 - t) ** .9)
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
        self.blasts.append((place, frame, size))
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
        e = 1900 * size ** 2 * (.15 if size > 20 else 1)          # the great ones at the college must not colour the whole valley
        self.lamp(place + Vector((0, 0, size * .8)), [(frame - 1, 0), (frame, e), (frame + 3, e * .8), (frame + 9, e * .3), (frame + 22, e * .06), (frame + 40, 0)], blue, size * .5)

    def burning(self, place, size, last, blue=0, smoke=1.0, lamp=True, first=0):
        """A fire that keeps burning, with a column of smoke leaning in the wind."""
        r = self.rng
        for f in range(first - 28, last, 4):
            for _ in range(3):
                x = r.gauss(0, .55)
                [r.uniform(0, 1) for _ in range(7)]               # the old tongues threw these dice: keeps every other thing in its place
        self.flames(place, size, last, blue, first)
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


def deep_sky(s, glow, mist, rise, strength=1.0, speed=1.0):
    """Gives the sky depth: cloud banks that tower behind the mountains, a torn ceiling above them, thin mist only at the horizon.
    Only the camera sees it. The light on Tairn and the field stays that of film.storm_sky.
    glow: where the light breaks through. mist: colour of the air at the horizon. rise: how high the banks stand (0 = horizon, 1 = overhead)."""
    w = s.world
    n, l = w.node_tree.nodes, w.node_tree.links

    def node(kind, **k):
        q = n.new("ShaderNode" + kind)
        for a, b in k.items():
            setattr(q, a, b)
        return q

    def put(v, q):
        if hasattr(v, "is_output"):
            l.new(v, q)
        else:
            q.default_value = v

    def maths(op, a, b=0.0, c=0.0):
        q = node("Math", operation=op)
        for i, v in enumerate((a, b, c)):
            put(v, q.inputs[i])
        return q.outputs[0]

    def vec(op, a, b=None, c=None):
        q = node("VectorMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                put(v, q.inputs[i])
        return q.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def ramp(v, a, b, lo=0.0, hi=1.0):
        q = node("MapRange", interpolation_type="SMOOTHSTEP")
        for i, x in enumerate((v, a, b, lo, hi)):
            put(x, q.inputs[i])
        return q.outputs[0]

    def noise(v, scale, detail, rough):
        q = node("TexNoise")
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value, q.inputs["Roughness"].default_value = scale, detail, rough
        l.new(v, q.inputs["Vector"])
        return q

    def moving(way):
        q = node("CombineXYZ")
        for k, v in enumerate(way):
            q.inputs[k].default_value = 0
            q.inputs[k].keyframe_insert("default_value", frame=1)
            q.inputs[k].default_value = v * speed
            q.inputs[k].keyframe_insert("default_value", frame=241)
        return q

    def blend(k, a, b):
        q = node("Mix", data_type="RGBA")
        put(k, q.inputs[0])
        for i, x in ((6, a), (7, b)):
            put(x if hasattr(x, "is_output") else (*x, 1), q.inputs[i])
        return q.outputs[2]
    drifts = []
    way = vec("SCALE", node("NewGeometry").outputs["Incoming"])
    way.node.inputs["Scale"].default_value = -1
    xyz = node("SeparateXYZ")
    l.new(way, xyz.inputs[0])
    up = maths("MAXIMUM", xyz.outputs["Z"], 0)
    beam = ramp(vec("DOT_PRODUCT", way, tuple(glow.normalized())), .70, 1.0)

    def clouds(place, scale, detail, light, dense, soft, relief):
        """Returns how thick the cloud is and how much light its side catches."""
        warp = vec("MULTIPLY_ADD", noise(place, scale * .8, 3, .5).outputs["Color"], (.5 / scale,) * 3, place)
        here = noise(warp, scale, detail, .57).outputs[0]
        there = noise(vec("ADD", warp, light), scale, detail, .57).outputs[0]
        thick = ramp(maths("ADD", here, dense), .5 - soft, .5 + soft)
        side = maths("MULTIPLY_ADD", maths("SUBTRACT", here, there), relief, .5)
        return thick, maths("MINIMUM", maths("MAXIMUM", side, 0), 1)
    # The ceiling: flat clouds high above, that run towards the horizon
    deep = maths("ADD", up, .13)
    flat = node("CombineXYZ")
    l.new(maths("DIVIDE", xyz.outputs["X"], deep), flat.inputs[0])
    l.new(maths("DIVIDE", xyz.outputs["Y"], deep), flat.inputs[1])
    drifts.append(moving((.42, -.30, .16)))
    thick, side = clouds(vec("ADD", flat.outputs[0], drifts[-1].outputs[0]), 1.9, 10, (glow.x * .10, glow.y * .10, .10), .02, .13, 3.6)
    gap = blend(beam, (.180, .212, .248), (.460, .482, .490))
    colour = blend(thick, gap, blend(side, (.036, .046, .060), (.240, .274, .308)))
    dark = node("VectorMath", operation="SCALE")                  # heavier overhead
    l.new(colour, dark.inputs[0])
    l.new(ramp(up, .34, .66, 1, .50), dark.inputs["Scale"])
    colour = dark.outputs[0]
    # Two rows of cloud banks: their tops stand out against what lies behind; the nearer row is larger and darker
    for scale, foot, dense, dark, lit, wind in ((5.2, 2.3, .33, (.066, .080, .098), (.350, .382, .408), .035), (2.9, 2.1, .20, (.036, .045, .058), (.270, .303, .334), .055)):
        drifts.append(moving((wind, -.4 * wind, .3 * wind)))
        place = vec("ADD", vec("MULTIPLY", way, (1, 1, 1.9)), drifts[-1].outputs[0])
        thick, side = clouds(place, scale, 9, (glow.x * .10 / scale, glow.y * .10 / scale, .42 / scale), maths("MULTIPLY_ADD", maths("SUBTRACT", up, rise), -foot, dense), .055, 3.7)
        colour = blend(maths("MULTIPLY", thick, .88), colour, blend(side, dark, blend(beam, lit, tuple(v * 1.35 for v in lit))))
    air = blend(maths("MULTIPLY", beam, .6), mist, (.33, .355, .372))
    colour = blend(ramp(up, .02, .8 * rise + .02, .85, .04), colour, air)
    # Only for the camera
    back = [q for q in n if q.type == "BACKGROUND"][-1]
    old = back.inputs[0].links[0].from_socket
    path = node("LightPath")
    vec_strength = back.inputs[1].default_value
    k = strength / vec_strength
    seen = node("Mix", data_type="RGBA", blend_type="MULTIPLY")
    seen.inputs[0].default_value, seen.inputs[7].default_value = 1, (k, k, k, 1)
    l.new(colour, seen.inputs[6])
    l.new(blend(path.outputs["Is Camera Ray"], old, seen.outputs[2]), back.inputs[0])
    names = tuple(f'nodes["{q.name}"]' for q in drifts)
    for la in w.node_tree.animation_data.action.layers:           # an even wind, before the first and after the last key
        for st in la.strips:
            for bag in st.channelbags:
                for c in bag.fcurves:
                    if c.data_path.startswith(names):
                        c.extrapolation = "LINEAR"
                        for q in c.keyframe_points:
                            q.interpolation = "LINEAR"


def open_mountain(s, low=.28, high=.46):
    """The mist-grey mountain painted behind the college filled the whole sky. It now dissolves into cloud at an uneven height.
    The college itself (dark stone, lit windows) keeps every pixel."""
    t = bpy.data.materials["MAT_basgiath_matte"].node_tree
    n, l = t.nodes, t.links
    pic = next(q for q in n if q.type == "TEX_IMAGE")
    coord = next(q for q in n if q.type == "TEX_COORD")
    mix = next(q for q in n if q.type == "MIX_SHADER")
    new = lambda kind: n.new("ShaderNode" + kind)

    def maths(op, a, b=0.0, c=0.0):
        q = new("Math")
        q.operation = op
        for i, v in enumerate((a, b, c)):
            if hasattr(v, "is_output"):
                l.new(v, q.inputs[i])
            else:
                q.inputs[i].default_value = v
        return q.outputs[0]

    def ramp(v, a, b, lo, hi):
        q = new("MapRange")
        q.interpolation_type = "SMOOTHSTEP"
        l.new(v, q.inputs[0])
        for i, x in enumerate((a, b, lo, hi)):
            q.inputs[i + 1].default_value = x
        return q.outputs[0]
    grey, rgb, uv, wide, wisps = new("RGBToBW"), new("SeparateColor"), new("SeparateXYZ"), new("VectorMath"), new("TexNoise")
    l.new(pic.outputs[0], grey.inputs[0])
    l.new(pic.outputs[0], rgb.inputs[0])
    l.new(coord.outputs["UV"], uv.inputs[0])
    wide.operation, wide.inputs[1].default_value = "MULTIPLY", (3, 1.3, 1)
    l.new(coord.outputs["UV"], wide.inputs[0])
    l.new(wide.outputs[0], wisps.inputs["Vector"])
    wisps.inputs["Scale"].default_value, wisps.inputs["Detail"].default_value, wisps.inputs["Roughness"].default_value = 3.2, 8, .58
    stone = ramp(grey.outputs[0], .13, .20, 1, 0)
    window = ramp(maths("SUBTRACT", rgb.outputs[0], rgb.outputs[2]), -.015, .01, 0, 1)
    college = maths("MULTIPLY", maths("MAXIMUM", stone, window), ramp(uv.outputs[1], .53, .55, 1, 0))
    rock = ramp(maths("MULTIPLY_ADD", maths("SUBTRACT", wisps.outputs[0], .5), .42, uv.outputs[1]), low, high, 1, 0)
    old = mix.inputs[0].links[0].from_socket
    l.new(maths("MULTIPLY", old, maths("MAXIMUM", college, rock)), mix.inputs[0])


def richer_sheet():
    """The cloud sheet of the first view behind Tairn: same clouds, with finer billows and darker undersides."""
    for q in bpy.data.materials["MAT_ENV_storm"].node_tree.nodes:
        if q.type == "TEX_NOISE":
            q.inputs["Detail"].default_value, q.inputs["Roughness"].default_value = 12, .60
        elif q.type == "MATH" and q.operation == "MULTIPLY" and abs(q.inputs[1].default_value + .34) < .001:
            q.inputs[1].default_value = -.50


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


TOWERS = ((-261, 105), (-127, 170), (-60, 100), (129, 160), (213, 120), (290, 185))              # on the picture of the college at scale 1


def siege(s, fx, world, y, scale, base, first, last, near, far, size=.66, circling=0, attackers=(1, 4)):
    """The wyverns attack the college. Each has a tower of its own: it swoops at it, pours blue fire on it and comes round again.

    world(x, y, z): place in the scene; y, scale, base: where the picture of the college stands."""
    rng, ways, attacks = random.Random(41), [], []
    for k, (x, z) in enumerate(TOWERS):
        x, z, pace, start = x * scale, base + z * scale, rng.uniform(25, 30), first + 20 + (k * 37) % 95
        at_ = lambda f, x=x, z=z, t=pace, b=start: (f - b) / t
        fx.burning(world(x, y - 3, z - 6), rng.uniform(19, 27), last, k % 2, first=first, lamp=False, smoke=.9)      # every tower burns
        if k not in attackers:
            continue
        ways.append((lambda f, a=at_, x=x, z=z, k=k: world(x + 66 * math.sin(a(f)), y - 66 + 30 * math.cos(a(f)), z + 16 - 14 * math.cos(a(f)) + 3 * math.sin(f / 9 + k)), size * rng.uniform(.9, 1.1), 20))
        turn = math.tau * pace
        for n in range(-1, 3):
            a, b = max(first, start + n * turn - 1.25 * pace), min(last, start + n * turn + .25 * pace)
            if b - a > 8:
                attacks.append((len(ways) - 1, int(a), int(b), x, z))
    for k in range(circling):
        a, w, u, t = rng.uniform(0, math.tau), rng.uniform(90, 230), rng.uniform(150, 215) * scale, rng.choice((-1, 1)) * rng.uniform(42, 60)
        ways.append((lambda f, a=a, w=w, u=u, t=t: world(w * math.cos(a + f / t), y - 110 + .3 * w * math.sin(a + f / t), base + u + 14 * math.sin(a * 3 + f / 22)), size * rng.uniform(.8, 1), 18 * (1 if t > 0 else -1)))
    wyverns(s, ways, near, far)
    for k, a, b, x, z in attacks:
        jaws, _ = mouth_of(ways[k][0], ways[k][1])
        goal = world(x, y - 4, z)
        fx.breath(jaws, lambda f, j=jaws, t=goal: (t - j(f)).normalized(), a, b, 92, strong=.3)
        if a + 26 < last:
            fx.explosion(world(x + rng.uniform(-9, 9), y - 6, z + rng.uniform(-14, 10)), a + 24, rng.uniform(24, 32), 1)


def beam(b, p, q, thick, mat=1):
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    side = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized() * thick / 2
    up = side.cross(d)
    i = len(b.v)
    b.v += [tuple(e + a * side + c * up) for e in (p, q) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b.f += [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)] + [(i, i + 3, i + 2, i + 1), (i + 4, i + 5, i + 6, i + 7)]
    b.m += [mat] * 6


def defences(s, fx, mist, frame, floor, wall_y, reach, breach, bows, fallen, stakes, last, since=None):
    """What fills the field: the broken outer wall of the college, cross-bolts (as in the books) that shoot at the wyverns,
    wyverns that were brought down, and barricades of sharpened stakes, some burning.

    bows: (x, y, turn, frames at which they shoot); fallen: (x, y, turn, size); stakes: list of (x, y)."""
    rng, made = random.Random(12), []
    stone, wood, iron = parade_ground.stone(.75), parade_ground.plain("MAT_war_wood", (.030, .021, .014), .65), parade_ground.plain("MAT_war_iron", (.03, .03, .032), .4, .8)
    mist(wood)
    mist(iron)
    film.fade_into_mist(stone, 60, 1500, SMOKE_AIR, .8)
    world = lambda x, y, z=0: frame @ Vector((x, y, z + floor(y)))

    def put(name, me, x=0, y=0, turn=0, size=1.0, z=0):
        o = bpy.data.objects.new(name, me)
        o.matrix_world = frame @ Matrix.LocRotScale((x, y, z + floor(y)), Matrix.Rotation(math.radians(turn), 3, "Z"), (size,) * 3)
        s.collection.objects.link(o)
        made.append(o)
        return o
    b, x = parade_ground.Build(), -reach                          # the wall, broken in several places
    while x < reach:
        long = rng.uniform(16, 34)
        if abs(x + long / 2 - breach) > 34 and rng.random() < .80:
            h = 12 if rng.random() < .6 else rng.uniform(5, 9)
            parade_ground.wall(b, (x, 0, 0), (x + long, 0, 0), h)
            for k in range(7):                                    # torn end
                b.box(x + long + k * 1.0, rng.uniform(-.4, .4), -1, 1.3, 2.3, max(1, h * (1 - k / 6) * rng.uniform(.6, 1)))
        for _ in range(16):
            q = rng.uniform(.5, 2.4)
            b.box(x + rng.uniform(0, long), rng.uniform(-9, 3), -.4, q * rng.uniform(.7, 1.5), q, q * rng.uniform(.5, .9), 0, rng.uniform(.6, .95))
        x += long
        if abs(x - breach) > 40 and rng.random() < .62:
            parade_ground.tower(b, x, 0, 10, rng.choice((13, 19, 24)), lights=False)
    put("ENV_outer_wall", b.mesh("ENV_outer_wall", [stone, wood]), 0, wall_y)
    b = parade_ground.Build()                                     # cross-bolt on a frame
    for sg in (-1, 1):
        beam(b, (sg * 1.3, -1.8, .3), (sg * 1.3, 1.8, .3), .45)
        beam(b, (sg * 1.3, -1.5, .3), (sg * .4, 0, 2.6), .32)
        beam(b, (sg * 1.3, 1.5, .3), (sg * .4, 0, 2.6), .32)
        beam(b, (0, 2.6, 4.0), (sg * 1.9, 2.3, 4.0), .34, 2)
        beam(b, (sg * 1.9, 2.3, 4.0), (sg * 3.5, 1.0, 3.7), .24, 2)
        beam(b, (sg * 3.5, 1.0, 3.7), (0, -1.6, 2.2), .06, 2)
    beam(b, (0, -3.2, 1.3), (0, 3.4, 4.35), .50)
    beam(b, (-1.3, 0, .5), (1.3, 0, .5), .3)
    bow = b.mesh("ENV_cross_bolt", [stone, wood, iron])
    b = parade_ground.Build()
    beam(b, (0, -2.4, 0), (0, 2.4, 0), .16)
    beam(b, (0, 2.4, 0), (0, 3.3, 0), .30, 2)
    bolt = b.mesh("ENV_bolt", [stone, wood, iron])
    for x, y, turn, shots in bows:
        put("ENV_cross_bolt", bow, x, y, turn, 1.15)
        for f in shots:
            o = bpy.data.objects.new("FX_bolt", bolt)
            s.collection.objects.link(o)
            m = frame.to_3x3() @ Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Rotation(math.radians(24.8), 3, "X")
            o.rotation_euler = m.to_euler()
            for k in (0, 40):
                o.location = world(x, y, 3.6) + m @ Vector((0, 1, 0)) * 4.6 * k
                o.keyframe_insert("location", frame=f + k)
            for g, h in ((f - 1, True), (f, False), (f + 40, True)):
                o.hide_render = h
                o.keyframe_insert("hide_render", frame=g)
    source = bpy.data.objects["WYVERN_00"]
    for k, (x, y, turn, size) in enumerate(fallen):               # on their backs or sides, wings spread over the ground
        me = source.data.copy()
        me.shape_keys.animation_data_clear()
        for b_ in range(8):
            me.shape_keys.key_blocks[f"beat_{b_}"].value = 1.0 if b_ == (3 + k) % 8 else 0
        o = bpy.data.objects.new("WYVERN_fallen", me)
        o.matrix_world = frame @ Matrix.LocRotScale((x, y, floor(y) + 5.5 * size), Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Rotation(math.radians((158, 200, 24)[k % 3]), 3, "Y"), (size,) * 3)
        s.collection.objects.link(o)
        made.append(o)
    kinds = []
    for k in range(4):
        b = parade_ground.Build()
        beam(b, (-3, 0, .9), (3, 0, .9), .22)
        for i in range(7):
            x = -2.8 + i * .93 + rng.uniform(-.15, .15)
            sg = 1 if i % 2 else -1
            beam(b, (x, sg * 1.0, -.1), (x + rng.uniform(-.2, .2), -sg * 1.1, rng.uniform(1.7, 2.3)), .15)
        kinds.append(b.mesh(f"ENV_stakes_{k}", [stone, wood]))
    for k, (x, y) in enumerate(stakes):
        put("ENV_stakes", kinds[k % 4], x, y, rng.gauss(0, 28), rng.uniform(.95, 1.3))
        if k % 4 == 0:
            fx.burning(world(x, y, .4), rng.uniform(1.7, 2.8), last, first=since or 0, lamp=k % 8 == 0 and y < 170, smoke=.7)
    if since:
        for o in made:
            for f, h in ((1, True), (since, False)):
                o.hide_render = h
                o.keyframe_insert("hide_render", frame=f)


def burning_rock():
    """The stone a catapult throws: a rough black rock whose cracks glow."""
    if "FX_burning_rock" in bpy.data.meshes:
        return bpy.data.meshes["FX_burning_rock"]
    m = bpy.data.materials.new("MAT_FX_burning_rock")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b, at_, tex, ramp = n["Principled BSDF"], n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Emission Strength"].default_value = (.02, .016, .014, 1), .9, 5
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Roughness"].default_value = 1.9, 6, .65
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .44, (.012, .002, 0, 1), .66, (1, .46, .10, 1)
    e.new(.54).color = (.75, .13, .012, 1)
    l.new(at_.outputs["Object"], tex.inputs["Vector"])
    l.new(tex.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[0], b.inputs["Emission Color"])
    me, ball = bpy.data.meshes.new("FX_burning_rock"), bmesh.new()
    bmesh.ops.create_icosphere(ball, subdivisions=4, radius=1)
    for v in ball.verts:
        v.co *= .88 + .42 * noise.noise(v.co * 1.3) + .16 * noise.noise(v.co * 4)
    ball.to_mesh(me)
    ball.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(m)
    return me


def catapults(s, fx, mist, frame, floor, spots, since=None):
    """They hurl burning stones over the fighters. spots: (x, y, turn, distance, frames at which they shoot)."""
    wood, iron, stone = parade_ground.plain("MAT_catapult_wood", (.034, .024, .016), .65), parade_ground.plain("MAT_catapult_iron", (.03, .03, .032), .4, .8), parade_ground.stone(.7)
    mist(wood)
    mist(iron)
    b = parade_ground.Build()
    for sg in (-1, 1):
        beam(b, (sg * 1.9, -5, .8), (sg * 1.9, 5, .8), .6)
        beam(b, (sg * 1.9, -3.2, .8), (sg * 1.6, 0, 6.4), .5)
        beam(b, (sg * 1.9, 3.2, .8), (sg * 1.6, 0, 6.4), .5)
        for y in (-3.8, 3.8):                                     # wheels
            for k in range(10):
                a, c = math.tau * k / 10, math.tau * (k + 1) / 10
                beam(b, (sg * 2.5, y + math.cos(a), .95 + math.sin(a)), (sg * 2.5, y + math.cos(c), .95 + math.sin(c)), .32)
                if k % 5 < 2:
                    beam(b, (sg * 2.5, y - math.cos(a), .95 - math.sin(a)), (sg * 2.5, y + math.cos(a), .95 + math.sin(a)), .2)
    for y, z in ((-4.6, .8), (4.6, .8), (0, 6.4), (0, .8)):
        beam(b, (-2.1, y, z), (2.1, y, z), .5)
    base = b.mesh("ENV_catapult", [stone, wood, iron])
    b = parade_ground.Build()                                     # throwing arm, turning round its axle
    beam(b, (0, 0, 0), (0, -8.6, 0), .5)
    beam(b, (0, 0, 0), (0, 2.6, 0), .7)
    b.box(0, 2.6, -2.6, 2.4, 1.9, 2.4, 2)
    b.box(0, -8.6, .1, 1.5, 1.5, .5, 1, 1.2)
    arm = b.mesh("ENV_catapult_arm", [stone, wood, iron])
    r, flat = fx.rng, frame.to_3x3()
    for x, y, turn, reach, shots in spots:
        m = frame @ Matrix.Translation((x, y, floor(y))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        o, a = bpy.data.objects.new("ENV_catapult", base), bpy.data.objects.new("ENV_catapult_arm", arm)
        for q in (o, a):
            s.collection.objects.link(q)
            if since:
                for f, h in ((1, True), (since, False)):
                    q.hide_render = h
                    q.keyframe_insert("hide_render", frame=f)
        o.matrix_world = m
        a.parent, a.location = o, (0, 0, 6.4)
        for f0 in shots:                                          # pulled down, let go, swings out
            for f, deg in ((f0 - 26, -58), (f0 - 5, 34), (f0 - 1, 34), (f0 + 4, -84), (f0 + 9, -66), (f0 + 15, -76)):
                a.rotation_euler.x = math.radians(deg)
                a.keyframe_insert("rotation_euler", frame=f)
            start, ahead, last = m @ Vector((0, 1, 14.5)), m.to_3x3() @ Vector((0, 1, 0)), 46
            t_all = last / 24
            up = 4.9 * t_all - 14.5 / t_all
            fly = lambda t: start + ahead * reach * t / t_all + Vector((0, 0, up * t - 4.9 * t * t))
            ball = bpy.data.objects.new("FX_fire_stone", burning_rock())
            s.collection.objects.link(ball)
            ball.scale = (.38,) * 3
            for f in range(0, last + 1, 2):
                ball.location, ball.rotation_euler = fly(f / 24), (f * .3, f * .2, 0)
                ball.keyframe_insert("location", frame=f0 + 3 + f)
                ball.keyframe_insert("rotation_euler", frame=f0 + 3 + f)
            for f, h in ((f0 + 2, True), (f0 + 3, False), (f0 + 3 + last, True)):
                ball.hide_render = h
                ball.keyframe_insert("hide_render", frame=f)
            for f in range(last):
                p = fly(f / 24)
                fx.puff(p, Vector((r.gauss(0, .6), r.gauss(0, .6), r.uniform(0, 1.5))), 2.6, r.uniform(2.2, 4.2), f0 + 3 + f, r.uniform(14, 26), 1.0, 1.2, 0, .8, .8, 1.7)
            fx.explosion(fly(t_all) + Vector((0, 0, 1)), f0 + 3 + last, r.uniform(5.5, 8), 0)


def duel(s, fx, place, kind, prey, size, first, turn, seed):
    """A dragon and a wyvern locked together in the air: reared up, claws in each other, tearing and spinning, falling and catching
    themselves again. place(frame): the point between them. They share the wingbeats of dragons and wyverns already in the scene."""
    ours, theirs = (bpy.data.objects[n].copy() for n in (f"OTHER_{kind:02}", f"WYVERN_{prey:02}"))
    rng = random.Random(seed)
    phase, spin = rng.uniform(0, 6), rng.choice((-1, 1)) * rng.uniform(.020, .034)
    for o, sg, name in ((ours, 1, "DUEL_dragon"), (theirs, -1, "DUEL_wyvern")):
        o.animation_data_clear()
        o.name, o.hide_render, o.scale, o.rotation_mode = name, False, (size * (1.05 if sg > 0 else .95),) * 3, "XYZ"
        s.collection.objects.link(o)
        for f in range(first, s.frame_end + 8, 3):
            lunge = math.sin(f / 5.5 + phase) + .5 * math.sin(f / 2.9 + phase * 2)                    # who has the upper hand
            yaw = turn + spin * f + .25 * math.sin(f / 13 + phase)
            apart = (10.2 + 1.8 * lunge * sg) * size
            out = Vector((-math.sin(yaw) * sg, math.cos(yaw) * sg, 0))
            o.location = place(f) + out * apart + Vector((0, 0, (-9 + 2.6 * lunge * sg) * size))
            o.rotation_euler = (math.radians(-52 - 9 * lunge * sg), math.radians(13 * math.sin(f / 7 + phase + sg)), yaw + (0 if sg > 0 else math.pi))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        if first > 1:
            for f, h in ((1, True), (first, False)):
                o.hide_render = h
                o.keyframe_insert("hide_render", frame=f)
    for f in range(first + rng.randrange(20), s.frame_end, 43):   # fire at close quarters
        blue = rng.randrange(2)
        for _ in range(9):
            fx.puff(place(f) + Vector((0, 0, 5 * size)), Vector([rng.gauss(0, 14 * size) for _ in range(3)]), 3 * size, 13 * size, f + rng.uniform(0, 7), rng.uniform(16, 28), 1.0, 1.1, blue, .5, 2, 1.5)


def chase(s, fx, path, kind, prey, size, first, last, bursts):
    """A dragon close behind a wyvern, spitting fire at it."""
    ours, theirs = (bpy.data.objects[n].copy() for n in (f"OTHER_{kind:02}", f"WYVERN_{prey:02}"))
    for o, late, name in ((ours, 13, "CHASE_dragon"), (theirs, 0, "CHASE_wyvern")):
        o.animation_data_clear()
        o.name, o.hide_render, o.scale, o.rotation_mode = name, False, (size,) * 3, "XYZ"
        s.collection.objects.link(o)
        for f in range(first, last + 1, 3):
            g = f - late
            v, w = path(g + 2) - path(g - 2), path(g + 8) - path(g - 8)
            o.location = path(g)
            o.rotation_euler = (math.radians(-6) - math.atan2(v.z, math.hypot(v.x, v.y)), math.radians(30 * math.sin(g / 11)), math.atan2(w.x, -w.y))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        for f, h in ((first - 1, True), (first, False), (last, True)):
            o.hide_render = h
            o.keyframe_insert("hide_render", frame=f)
    jaws, ahead = mouth_of(lambda f: path(f - 13), size)
    for a, b in bursts:
        fx.breath(jaws, ahead, a, b, 34, 0, strong=.6)


def shaken(s, fx, first, last, hand=.0035, extra=()):
    """The camera is held by hand in the middle of it, and every blast jolts it. Moves the picture only, not the approved path."""
    d, jolts = s.camera.data, list(extra)
    for place, frame, size in fx.blasts:
        s.frame_set(int(frame))
        far = (s.camera.matrix_world.translation - place).length
        jolts.append((frame + 1 + far / 340 * 24 * .3, min(.020, .055 * size / far)))
    for f in range(first, last + 1):
        x = hand * (.6 * math.sin(f * .31) + .4 * math.sin(f * .83 + 1) + .25 * math.sin(f * 1.9))
        y = hand * (.6 * math.sin(f * .27 + 2) + .4 * math.sin(f * .71) + .25 * math.sin(f * 2.2 + 1))
        for b, k in jolts:
            if 0 <= f - b < 30:
                q = k * math.exp(-(f - b) / 6)
                x, y = x + .6 * q * math.sin((f - b) * 2.1), y + q * math.cos((f - b) * 1.7)
        d.shift_x, d.shift_y = x, y
        d.keyframe_insert("shift_x", frame=f)
        d.keyframe_insert("shift_y", frame=f)


def embers(fx, world, box, count, last):
    """Glowing ash that drifts through the air. Flakes that come near the camera are kept small."""
    r = fx.rng
    now, eyes = bpy.context.scene.frame_current, {}
    for f in range(0, last + 8, 8):
        bpy.context.scene.frame_set(f)
        eyes[f] = bpy.context.scene.camera.matrix_world.translation.copy()
    bpy.context.scene.frame_set(now)
    for k in range(count):
        o = bpy.data.objects.new("FX_ember", fx.spark[0])
        fx.coll.objects.link(o)
        size = r.uniform(.012, .035) * .8
        p = Vector([r.uniform(a, b) for a, b in box])
        v = Vector((r.uniform(1.0, 3.5), r.uniform(-1.5, .5), r.uniform(.2, 1.8)))
        turn = r.uniform(0, 6)
        for f in range(0, last + 8, 8):
            t = f / 24
            o.location = world(*(p + v * t + Vector((.5 * math.sin(t * 2 + turn), 0, .4 * math.sin(t * 2.7 + turn)))))
            o.rotation_euler = (t * 3 + turn, t * 2, turn * 2)
            o.scale = (min(size, .0011 * (o.location - eyes[f]).length),) * 3
            for what in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(what, frame=f)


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
    film.crowd_now, film.TAIRN_MIST = (lambda _: None), 2600
    arrow, flock = film.wedge(), film.flock
    film.flock = lambda s, d: flock(s, d, near=90, far=1900)      # darker than the college behind them
    film.wedge = lambda: [(a, b * .62, c, d) for a, b, c, d in arrow[:4]]     # four followers, closer behind him: the college stands nearer
    film.overhead(s, source)
    mist = lambda m: film.fade_into_mist(m, 25, 520, SMOKE_AIR)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    deep_sky(s, Vector((.02, 1, .16)), SMOKE_AIR, .24)
    bpy.data.objects["LGT_sun"].data.energy = 1.8
    parade_ground.build(s, Matrix(), rise, 28.7, 45, 535, lambda m: film.fade_into_mist(m, 25, 1100, SMOKE_AIR, .8), near=-40, wild=True, wet=.8)
    mountain_valley.build(s, Matrix(), rise, lambda y: 84 + .24 * y, 60, 540, 80, lambda m: film.fade_into_mist(m, 80, 1150, SMOKE_AIR, .82), forest=345, trees=1900, wide=300)
    film.basgiath((0, 540, 4), .78, (.86, .92, .98), top=(.52, .80))
    open_mountain(s)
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
    mouth, fx.eye = {}, {}
    for f in range(first, last + 1):
        s.frame_set(f)
        fx.eye[f] = s.camera.matrix_world.translation.copy()
        head = rig.matrix_world @ rig.pose.bones["head"].matrix
        lip = rig.matrix_world @ rig.pose.bones["jaw"].tail
        mouth[f] = lip.copy()
    hits = lambda f: Vector((mouth[f].x * .6 + 9 * math.sin(f / 13), mouth[f].y - 34, rise(mouth[f].y)))
    r = fx.rng
    for f in range(first, last):
        for k in range(5):
            p, q = mouth[f], hits(f) + Vector((r.gauss(0, 3), r.gauss(0, 3), 0))
            d = q - p
            (fx.lick if k < 3 else fx.puff)(p + d * r.uniform(0, .05), d * 3.0 + Vector((0, -29, 0)) * .5, 1.7, r.uniform(9, 15), f + r.random(), r.uniform(20, 32), 1.1, 1.2, 0, .42, 4, 1.05)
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
    for (x, y), f, size, blue in (((-30, 96), 8, 7, 1), ((44, 86), 34, 6.5, 0), ((-70, 170), 52, 11, 0), ((62, 150), 74, 9, 1), ((-26, 70), 128, 5.5, 0), ((40, 78), 150, 6, 0), ((-19, 44), 24, 4, 0), ((24, 48), 58, 4.5, 1), ((-30, 58), 92, 5, 1), ((13, 40), 112, 3.6, 0), ((52, 110), 134, 8, 1), ((-64, 130), 160, 9, 1)):
        fx.explosion(Vector((x, y, rise(y) + 1)), f, size, blue)
    grapple(s, fx, Vector((-72, 150, 45)), Vector((-36, 92, 7.0)), 72, 116)
    siege(s, fx, lambda x, y, z: Vector((x, y, z)), 540, .78, 4, 0, 244, 60, 900)
    spots = scatter(rng, 26, lambda: (lambda y: (rng.uniform(-1, 1) * (.6 * y + 6), y))(rng.uniform(22, 210)), 9)
    defences(s, fx, mist, Matrix(), rise, 300, 190, 30, [(-13, 31, 8, (12, 70, 128)), (27, 47, -12, (34, 100, 156)), (-37, 66, 14, (22, 88, 150)), (40, 74, -12, (48, 118)), (6, 96, 0, (6, 62))],
             [(33, 58, 60, .42), (-66, 118, 200, .5), (70, 160, 20, .5), (-20, 210, 110, .5)], spots, 244)
    catapults(s, fx, mist, Matrix(), rise, [(-27, 46, 6, 95, (30, 122)), (46, 60, -8, 100, (8, 98)), (-8, 78, 3, 110, (62, 160))])
    embers(fx, lambda x, y, z: Vector((x, y, z)), ((-24, 14), (7, 46), (0, 15)), 150, 244)
    ruins(s, mist, [(-30, 96, 6), (44, 86, 6), (-41, 112, 9), (15, 44, 4), (-17, 38, 4)])
    shaken(s, fx, 0, 246, extra=[(117, .012)])


JAW = 30


def limber_legs(rig):
    """The leap once more, for the legs alone: feet roll off over the toes, elbows, wrists and knees fold, paws hang loosely
    and swing late, and no two legs move alike. Everything else about the leap stays as approved."""
    legs = [b for b in rig.pose.bones if b.name.split("_")[0] in ("front", "back") and "_" in b.name]
    for bag in (b for la in rig.animation_data.action.layers for st in la.strips for b in st.channelbags):
        for c in bag.fcurves:
            if any(f'"{b.name}"' in c.data_path for b in legs) and "rotation" in c.data_path:
                for kp in [k for k in reversed(c.keyframe_points) if k.co.x > 171]:
                    c.keyframe_points.remove(kp)
    # Feet: the heel comes up and the foot turns over its toes before it leaves the rock
    roll = {"front": [(170, 0), (177, 30), (183, 66)], "back": [(177, 0), (186, 30), (194, 72)]}
    for leg in roll:
        for x, late in (("L", 0), ("R", 1.5)):
            t = bpy.data.objects[f"CTRL_{leg}_foot.{x}"]
            foot, start = rig.data.bones[f"{leg}_foot.{x}"], t.matrix_world.copy()
            toe = start @ Vector((0, foot.length, 0))
            side = (rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
            for f in range(166, 200, 2):
                about = Matrix.Translation(toe) @ Matrix.Rotation(math.radians(at(roll[leg], f - late)), 4, side) @ Matrix.Translation(-toe)
                t.matrix_world = about @ start
                t.keyframe_insert("location", frame=f)
                t.keyframe_insert("rotation_euler", frame=f)
    # Plus swings a limb back, minus forward. Turning points per joint
    way = {"front_upper": [(174, 0), (184, 14), (195, 46), (208, 34), (222, 42), (238, 36), (262, 41), (290, 37)],
           "front_lower": [(174, 0), (182, -22), (194, -84), (206, -62), (221, -76), (238, -66), (262, -74), (290, -68)],
           "front_foot": [(174, 0), (182, 60), (194, 124), (207, 82), (221, 108), (239, 88), (263, 100), (294, 90)],
           "back_upper": [(178, 0), (189, 42), (194, 48), (207, -26), (221, 0), (240, 40), (264, 34), (290, 42)],
           "back_lower": [(178, 0), (189, -44), (194, -40), (206, 60), (221, 36), (240, 4), (264, 14), (290, 6)],
           "back_foot": [(182, 0), (194, 60), (200, 74), (212, 20), (226, 54), (244, 34), (268, 44), (294, 34)]}
    last = {}
    for f in range(172, 304, 2):
        for b in legs:
            kind, x = b.name.split(".")
            front = kind.startswith("front")
            late, much = (0, 1) if (x == "L") == front else (3.5, .86)            # diagonal pairs, as an animal runs
            loose = at([(196, 0), (206, 1)], f) * {"upper": 1.2, "lower": 2.2, "foot": 4.5}[kind.split("_")[1]]
            out = {"front_upper": 7, "back_upper": 5}.get(kind, 0) * at([(184, 0), (200, 1)], f - late) * (1 if x == "L" else -1)
            flight.turn(b, x=at(way[kind], f - late) * (much if f > 180 else 1) + loose * math.sin((f - late) / 5.2), y=-out)
        flight.key_bones(legs, f, last)
    jaw = rig.pose.bones["jaw"]                                   # his mouth opens for the roar in the leap
    for bag in (b for la in rig.animation_data.action.layers for st in la.strips for b in st.channelbags):
        for c in bag.fcurves:
            if '"jaw"' in c.data_path:
                for kp in [k for k in reversed(c.keyframe_points) if k.co.x > 184]:
                    c.keyframe_points.remove(kp)
    for f in range(185, 262, 2):
        flight.turn(jaw, x=-9 + .85 * JAW * at([(186, 0), (193, 1), (206, .86), (222, .1), (230, 0)], f))
        flight.key_bones([jaw], f, last)


def take(s, source):
    """Shot 2. The approved ridge view and leap; below him the battle now rages in a valley between cliffs."""
    old = next(o for o in s.objects if o.type == "ARMATURE")
    place, yaw, floor = old.location.copy(), old.rotation_euler.z, -46
    turned = Matrix.Rotation(yaw, 3, "Z")
    film.COLLEGE = (560, .97)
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
    flock = film.flock
    film.flock = lambda s, d, first: flock(s, d[:4], first, near=80, far=1700)
    film.take(s, source)
    limber_legs(next(o for o in s.objects if o.name == "RIG_tairn" and o.override_library))
    grey = (.190, .215, .245)
    deep_sky(s, Vector((.12, 1, .14)), grey, .12)
    open_mountain(s)
    richer_sheet()
    for q in bpy.data.materials["MAT_grey_valley"].node_tree.nodes:      # the plain beyond has the colours of the battlefield
        if q.type == "BSDF_PRINCIPLED":
            q.inputs["Base Color"].default_value = (.045, .044, .043, 1)
        elif q.type == "EMISSION":
            q.inputs[0].default_value = (*grey, 1)
    people(s, places, 90, 760)
    mist = lambda m: film.fade_into_mist(m, 70, 800, grey)
    frame = Matrix.Translation((place.x, place.y, floor)) @ Matrix.Rotation(yaw + math.pi, 4, "Z")
    parade_ground.build(s, frame, lambda y: 0, 78.5, 60, 555, mist, near=-320, half=420, light=1.3, wet=.25, wild=True, since=177)
    mountain_valley.build(s, frame, lambda y: 0, lambda y: 215 + .02 * y, -330, 560, 105, lambda m: film.fade_into_mist(m, 90, 1700, grey, .8), forest=385, trees=2300, step=8, wide=420, since=177)
    fx = Fire(s)
    world = lambda x, y, z=0: frame @ Vector((x, y, z))
    for x, y, size in ((-46, 150, 5), (58, 190, 6), (-110, 240, 8), (120, 300, 9), (24, 330, 7), (-60, 400, 10), (150, 150, 6), (-160, 330, 9), (80, 480, 10), (-75, 95, 4), (20, 110, 4), (95, 105, 5), (-130, 130, 6), (-20, 215, 5), (180, 230, 7), (-190, 190, 7)):
        fx.burning(world(x, y), size, 292, first=190, lamp=y < 230)
    for x, y, f, size, blue in ((-52, 105, 199, 9, 0), (-30, 170, 208, 11, 0), (46, 240, 212, 13, 1), (-90, 200, 224, 13, 0), (70, 330, 236, 15, 0), (-26, 300, 247, 14, 0), (-120, 380, 256, 16, 1), (34, 420, 264, 16, 0), (110, 300, 272, 14, 0), (-60, 360, 280, 15, 0), (70, 150, 218, 9, 1), (-60, 230, 231, 11, 0), (20, 210, 242, 11, 1), (-140, 280, 251, 14, 0), (90, 230, 259, 12, 0), (-40, 260, 268, 12, 1)):
        fx.explosion(world(x, y, 1), f, size, blue)
    siege(s, fx, world, 560, .97, 0, 190, 292, 110, 900, .74)
    spots = scatter(rng, 44, lambda: (rng.uniform(-150, 150), rng.uniform(70, 420)), 9)
    defences(s, fx, mist, frame, lambda y: 0, 345, 214, 0, [(-22, 150, 6, (214, 252)), (30, 175, -8, (226, 262)), (-64, 230, 10, (238, 272)), (74, 260, -10, (220, 256)), (8, 300, 0, (246, 280))],
             [(-42, 128, 60, .5), (52, 215, 200, .5), (-96, 260, 20, .5), (24, 380, 110, .5)], spots, 292, since=177)
    # First view: wyverns stream past behind the ridge, all towards the college; smoke and flashes rise from below
    ahead = Vector((math.sin(yaw), -math.cos(yaw), 0))
    far = [((lambda f, c=Vector(c), v=v, k=k: c + ahead * v * (f - 100) + Vector((0, 0, 5 * math.sin(f / 26 + k)))), size, 8) for k, (c, v, size) in enumerate((
        ((190, 420, 100), 1.0, .55),))]
    for x, y, size in ((-150, 300, 12), (-60, 380, 14), (70, 400, 15), (210, 340, 12), (-250, 420, 15)):
        fx.burning(Vector((x, y, -14)), size, 200, lamp=False, smoke=1.0)
    for x, y, f, size, blue in ((-95, 260, 44, 19, 0), (130, 300, 66, 22, 1), (-170, 300, 88, 22, 0), (170, 280, 108, 21, 0), (-110, 270, 128, 21, 1), (70, 280, 146, 20, 0), (-190, 320, 160, 22, 0)):
        fx.explosion(Vector((x, y, -6)), f, size, blue)
    catapults(s, fx, mist, frame, lambda y: 0, [(-34, 118, 5, 120, (205, 250)), (38, 142, -6, 120, (216, 262)), (-88, 200, 8, 110, (228, 270)), (96, 210, -8, 110, (238, 280))], since=177)
    for k, (x, y, z, size) in enumerate(((-72, 235, 74, .50),)):
        duel(s, fx, lambda f, x=x, y=y, z=z, k=k: world(x + .06 * (f - 230), y, z - .05 * (f - 230) + 7 * math.sin(f / 17 + k)), k, k, size, 190, k * 1.3 + .8, 60 + k)
    duel(s, fx, lambda f: Vector((-112 + .06 * f, 300, 64 + 7 * math.sin(f / 19))), 2, 1, .50, 1, 1.0, 71)       # already behind the ridge in the first view
    s.frame_set(100)
    embers(fx, lambda x, y, z: s.camera.matrix_world @ Vector((x, y, z)), ((-26, 14), (-10, 10), (-60, -14)), 90, 176)
    wyverns(s, far, 90, 900)
    s.frame_set(200)                                              # the storm glows on after the flash, so that he stands out in the leap
    for name, way, power, only in (("LGT_leap", (.75, -.55, -.35), 2.2, 0), ("LGT_leap_rim", (.35, -.75, .55), 3.0, 0), ("LGT_leap_tairn", (.75, -.55, -.35), 12, 1), ("LGT_leap_tairn_rim", (.35, -.75, .55), 17, 1)):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        o.data.color, o.data.angle = (.80, .90, 1), math.radians(25)
        o.rotation_euler = (s.camera.matrix_world.to_3x3() @ Vector(way)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
        if only:                                                  # he is black: he needs far more light than the cliffs
            o.light_linking.receiver_collection = bpy.data.collections["LGT_only_tairn"]
        for f, v in ((180, 0), (188, .8), (191, 1), (194, .8), (212, .8), (234, 0)):
            o.data.energy = power * v
            o.data.keyframe_insert("energy", frame=f)
    shaken(s, fx, 37, 296, .0028, extra=[(178, .014), (190, .010)])


if __name__ == "__main__":
    film.OTHERS_FILE = "dragons/others/others_v002.blend"
    shot, tairn, output = sys.argv[sys.argv.index("--") + 1:][:3]
    globals()[shot](bpy.context.scene, os.path.abspath(tairn))
    film.rain(bpy.context.scene, .30 if shot == "take" else .55)
    bpy.context.preferences.filepaths.save_version = 0
    flight.save(os.path.abspath(output))
