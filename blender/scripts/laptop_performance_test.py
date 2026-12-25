"""Neutral Blender performance test. Uses only spheres and plain jointed tubes.

In Blender: Scripting tab > open this file > Run Script. Then open the Layout tab,
press N in the 3D view, choose the "Perf Test" tab and click "Run full test".
Everything it creates is named PERF_ and is removed afterwards.
"""
import ctypes
import math
import os
import platform
import statistics
import tempfile
import time
from pathlib import Path

import bpy
import bmesh  # must come after bpy

REPORT = Path.home() / "blender_perf_results.txt"
P = "PERF_"
BALL_FACES = 1280
# name, sphere faces, animated tubes, geometry shared between copies
LEVELS = [
    ("L1", 50_000, 2, True),
    ("L2", 150_000, 5, True),
    ("L3", 300_000, 10, True),
    ("L3-unique", 300_000, 10, False),
    ("L4", 600_000, 20, True),
    ("L5", 1_200_000, 40, True),
]
STOP_MS = 500        # stop adding load when a frame takes longer than this
MIN_FREE_MB = 900    # stop when Windows has less free memory than this
SECONDS = 5          # longest time spent on one viewport measurement


# ---------- measuring ----------
def memory():
    """Return (Blender MB, free system MB, total system MB); zeros mean not measured."""
    try:
        return read_memory()
    except Exception:
        return 0, 99999, 0


def read_memory():
    if platform.system() == "Windows":
        from ctypes import wintypes

        class Status(ctypes.Structure):
            _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "free", "tp", "ap", "tv", "av", "ae")]

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in ("peak", "working", "a", "b", "c", "d", "page", "peakpage", "private")]

        st = Status()
        st.length = ctypes.sizeof(st)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        pc = Counters()
        pc.cb = ctypes.sizeof(pc)
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(pc), pc.cb)
        return pc.private >> 20, st.free >> 20, st.total >> 20
    if platform.system() == "Linux":
        def field(path, key):
            for line in open(path):
                if line.startswith(key):
                    return int(line.split()[1]) >> 10
            return 0
        return (field("/proc/self/status", "VmRSS"), field("/proc/meminfo", "MemAvailable"),
                field("/proc/meminfo", "MemTotal"))
    return 0, 99999, 0


def on_mains():
    if platform.system() != "Windows":
        return "unknown"
    try:
        buf = (ctypes.c_ubyte * 12)()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(buf))
        return {0: "NO, on battery", 1: "yes"}.get(buf[0], "unknown")
    except Exception:
        return "unknown"


def log(text, new=False):
    """Write to disk at once, so the report survives a crash."""
    print("[perf]", text)
    with open(REPORT, "w" if new else "a", encoding="utf-8") as f:
        f.write(text + "\n")
        f.flush()
        os.fsync(f.fileno())


def header(where):
    log(f"BLENDER PERFORMANCE TEST - {where}", new=True)
    log(f"Blender {bpy.app.version_string} | {platform.system()} {platform.release()} "
        f"| {platform.processor() or platform.machine()} | {os.cpu_count()} threads")
    try:
        import gpu
        log(f"Graphics: {gpu.platform.renderer_get()} | {gpu.platform.version_get()} "
            f"| backend {gpu.platform.backend_type_get()}")
    except Exception as e:
        log(f"Graphics: not available ({type(e).__name__})")
    used, free, total = memory()
    log(f"Memory: {total} MB total, {free} MB free, Blender {used} MB | Mains power: {on_mains()}")


# ---------- neutral test content ----------
def clean():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures, bpy.data.cameras,
                 bpy.data.lights, bpy.data.materials, bpy.data.actions, bpy.data.worlds):
        for item in [i for i in coll if i.name.startswith(P)]:
            coll.remove(item)


def material():
    m = bpy.data.materials.new(P + "mat")
    if m.node_tree is None:
        m.use_nodes = True
    n = m.node_tree
    shader = next(x for x in n.nodes if x.type == "BSDF_PRINCIPLED")
    noise = n.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8
    bump = n.nodes.new("ShaderNodeBump")
    n.links.new(noise.outputs[0], bump.inputs["Height"])
    n.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Base Color"].default_value = (0.35, 0.35, 0.38, 1)
    return m


def tube(scene, mat):
    """One tube bent by eight bones, with a looping 48-frame wave."""
    ring, rows, bones = 16, 32, 8
    verts = [(i / 4, .3 * math.cos(2 * math.pi * k / ring), .3 * math.sin(2 * math.pi * k / ring))
             for i in range(rows + 1) for k in range(ring)]
    faces = [(i * ring + k, i * ring + (k + 1) % ring, (i + 1) * ring + (k + 1) % ring, (i + 1) * ring + k)
             for i in range(rows) for k in range(ring)]
    mesh = bpy.data.meshes.new(P + "tube")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    arm = bpy.data.armatures.new(P + "rig")
    rig = bpy.data.objects.new(P + "rig", arm)
    obj = bpy.data.objects.new(P + "tube", mesh)
    scene.collection.objects.link(rig)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    prev = None
    for i in range(bones):
        b = arm.edit_bones.new(f"b{i}")
        b.head, b.tail = (i, 0, 0), (i + 1, 0, 0)
        if prev:
            b.parent, b.use_connect = prev, True
        prev = b
    bpy.ops.object.mode_set(mode="OBJECT")
    for i in range(bones):
        g = obj.vertex_groups.new(name=f"b{i}")
        for v in mesh.vertices:
            w = max(0.0, 1 - abs(v.co.x - i - .5))
            if v.co.x < .5 and i == 0 or v.co.x > bones - .5 and i == bones - 1:
                w = 1.0
            if w:
                g.add([v.index], w, "REPLACE")
    for i, b in enumerate(rig.pose.bones):
        b.rotation_mode = "XYZ"
        for f in range(1, 50, 6):
            b.rotation_euler.x = .25 * math.sin(2 * math.pi * (f - 1) / 48 - i * .6)
            b.keyframe_insert("rotation_euler", index=0, frame=f)
    if rig.animation_data.action:
        rig.animation_data.action.name = P + "wave"
    obj.modifiers.new("rig", "ARMATURE").object = rig
    obj.parent = rig
    return rig, obj


def build(scene, level):
    clean()
    _, faces, tubes, shared = level
    mat = material()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.45)
    ball = bpy.data.meshes.new(P + "ball")
    bm.to_mesh(ball)
    bm.free()
    ball.materials.append(mat)
    count = faces // BALL_FACES
    side = math.ceil(math.sqrt(count))
    for i in range(count):
        o = bpy.data.objects.new(P + "ball", ball if shared or i == 0 else ball.copy())
        o.location = (i % side - side / 2, i // side - side / 2, 0)
        scene.collection.objects.link(o)
    rig, obj = tube(scene, mat)
    rig.location = (-4, -side / 2, 2)
    for i in range(1, tubes):
        r, t = rig.copy(), obj.copy()
        r.location = (-4 + 9 * (i % 4 - 1.5), -side / 2 + 1.5 * (i // 4), 2 + i % 3)
        t.modifiers[0].object = r
        t.parent = r
        scene.collection.objects.link(r)
        scene.collection.objects.link(t)
    cam = bpy.data.objects.new(P + "cam", bpy.data.cameras.new(P + "cam"))
    cam.location = (0, -side * 1.1 - 6, side * .55 + 4)
    cam.rotation_euler = (math.radians(63), 0, 0)
    sun = bpy.data.objects.new(P + "sun", bpy.data.lights.new(P + "sun", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = (.7, .3, 0)
    for o in (cam, sun):
        scene.collection.objects.link(o)
    world = bpy.data.worlds.new(P + "world")
    world.color = (.05, .05, .06)
    scene.world = world
    scene.camera = cam
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 48, 24
    scene.view_settings.view_transform = "AgX"
    bpy.context.view_layer.update()


# ---------- tests ----------
def view3d(context):
    areas = [a for a in context.window.screen.areas if a.type == "VIEW_3D"]
    return max(areas, key=lambda a: a.width * a.height) if areas else None


def timed_frames(change):
    times, start, i = [], time.perf_counter(), 0
    while i < 96 and time.perf_counter() - start < SECONDS or i < 3:
        t = time.perf_counter()
        change(i)
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        times.append((time.perf_counter() - t) * 1000)
        i += 1
    times.sort()
    return statistics.median(times), times[int(len(times) * .95) - 1 if len(times) > 1 else 0]


def viewport(context, scene, level, mode):
    """Return False when heavier levels should be skipped."""
    from mathutils import Quaternion
    build(scene, level)
    area = view3d(context)
    space = area.spaces.active
    region = next(r for r in area.regions if r.type == "WINDOW")
    space.shading.type = mode
    r3d = space.region_3d
    with context.temp_override(window=context.window, area=area, region=region):
        r3d.view_perspective = "CAMERA"
        t = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        first = time.perf_counter() - t
        while mode == "MATERIAL" and time.perf_counter() - t < 6:   # let shaders compile
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
            time.sleep(.05)
        r3d.view_perspective = "PERSP"
        r3d.view_distance = math.sqrt(level[1] / BALL_FACES) * 1.3 + 6
        base = Quaternion((1, 0, 0), math.radians(60))

        def turn(i):
            r3d.view_rotation = Quaternion((0, 0, 1), i * .06) @ base

        orbit, orbit95 = timed_frames(turn)
        play, play95 = timed_frames(lambda i: scene.frame_set(1 + i % 48))
    used, free, _ = memory()
    log(f"{mode:8} {level[0]:9} {level[1] // 1000:>5}k faces {level[2]:>2} tubes | first {first:5.1f} s"
        f" | orbit {orbit:6.1f} ms ({1000 / orbit:5.1f} fps, slow {orbit95:.0f} ms)"
        f" | playback {play:6.1f} ms ({1000 / play:5.1f} fps, slow {play95:.0f} ms)"
        f" | Blender {used} MB, free {free} MB")
    if max(orbit, play) > STOP_MS or free < MIN_FREE_MB:
        log(f"{mode}: stopped here, the limit was reached. Heavier levels skipped.")
        return False
    return True


def still(scene, level, engine, w, h, samples):
    build(scene, level)
    if memory()[1] < MIN_FREE_MB:
        log(f"{engine} {w}x{h}: skipped, not enough free memory")
        return False
    r = scene.render
    if engine == "EEVEE":
        names = [e.identifier for e in type(r).bl_rna.properties["engine"].enum_items]
        for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                r.engine = name
                break
            except TypeError:
                continue
        else:
            log(f"EEVEE: engine not found in {names}")
            return False
        scene.eevee.taa_render_samples = samples
    else:
        r.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "PNG"
    r.filepath = os.path.join(tempfile.gettempdir(), f"blender_perf_{engine.lower()}.png")
    if os.path.exists(r.filepath):
        os.remove(r.filepath)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True, scene=scene.name)
    seconds = time.perf_counter() - t
    img = bpy.data.images.load(r.filepath)
    px = img.pixels[:]
    bpy.data.images.remove(img)
    grey = [px[i] for i in range(0, len(px), 4 * 97)]
    picture = "picture OK" if max(grey) - min(grey) > .05 else "PICTURE LOOKS BLANK"
    used, free, _ = memory()
    log(f"{engine:6} {w}x{h} {samples:>3} samples {level[0]:3} | {seconds:6.1f} s | {picture}"
        f" | Blender {used} MB, free {free} MB")
    return True


def steps(context, scene, parts):
    """List of (group, label, function). A function returning False ends its group."""
    out = []
    if "SOLID" in parts:
        out += [("SOLID", f"Solid view {l[0]}", lambda l=l: viewport(context, scene, l, "SOLID")) for l in LEVELS]
    if "CYCLES" in parts:
        out += [("CYCLES", f"Cycles {w}x{h} {l[0]}", lambda l=l, w=w, h=h: still(scene, l, "CYCLES", w, h, 16))
                for l, w, h in ((LEVELS[0], 640, 268), (LEVELS[0], 960, 402), (LEVELS[2], 960, 402))]
    if "MATERIAL" in parts:
        out += [("MATERIAL", f"Material Preview {l[0]}", lambda l=l: viewport(context, scene, l, "MATERIAL"))
                for l in LEVELS]
    if "EEVEE" in parts:
        out += [("EEVEE", f"EEVEE {w}x{h} {l[0]}", lambda l=l, w=w, h=h: still(scene, l, "EEVEE", w, h, 32))
                for l, w, h in ((LEVELS[0], 640, 268), (LEVELS[0], 960, 402), (LEVELS[2], 960, 402))]
    return out


def run_step(step, ended):
    group, label, fn = step
    if group in ended:
        return
    log(f"START {label}")
    try:
        if fn() is False:
            ended.add(group)
    except Exception as e:
        log(f"FAILED {label}: {type(e).__name__}: {str(e)[:200]}")
        ended.add(group)


class PERF_OT_run(bpy.types.Operator):
    bl_idname = "perf.run"
    bl_label = "Run performance test"
    bl_description = "Runs the neutral performance test. Press Esc between steps to stop"
    parts: bpy.props.StringProperty(default="SOLID,CYCLES,MATERIAL,EEVEE")

    def invoke(self, context, event):
        area = view3d(context)
        if area is None:
            self.report({"ERROR"}, "Open the Layout tab first")
            return {"CANCELLED"}
        if context.mode != "OBJECT":
            self.report({"ERROR"}, "Switch to Object Mode first")
            return {"CANCELLED"}
        self.old_scene, self.old_shading = context.window.scene, area.spaces.active.shading.type
        self.scene = bpy.data.scenes.new(P + "scene")
        context.window.scene = self.scene
        header("measured on this computer")
        log(f"3D view: {area.width}x{area.height} pixels | parts: {self.parts}")
        self.todo, self.ended = steps(context, self.scene, self.parts.split(",")), set()
        self.total = len(self.todo)
        self.timer = context.window_manager.event_timer_add(.5, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "ESC":
            log("Stopped by user")
            return self.finish(context)
        if event.type != "TIMER":
            return {"RUNNING_MODAL"}
        if not self.todo:
            log("TEST COMPLETE")
            return self.finish(context)
        step = self.todo.pop(0)
        context.workspace.status_text_set(f"Perf test {self.total - len(self.todo)}/{self.total}: {step[1]}")
        run_step(step, self.ended)
        return {"RUNNING_MODAL"}

    def finish(self, context):
        context.window_manager.event_timer_remove(self.timer)
        context.workspace.status_text_set(None)
        area = view3d(context)
        if area:
            area.spaces.active.shading.type = self.old_shading
        context.window.scene = self.old_scene
        clean()
        bpy.data.scenes.remove(self.scene)
        context.window_manager.clipboard = REPORT.read_text(encoding="utf-8")
        self.report({"INFO"}, "Test finished. Results are copied: paste them into the chat")
        return {"FINISHED"}


class PERF_PT_panel(bpy.types.Panel):
    bl_label = "Performance test"
    bl_idname = "PERF_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Perf Test"

    def draw(self, context):
        col = self.layout.column()
        col.operator("perf.run", text="Run full test", icon="PLAY")
        col.separator()
        col.label(text="Or one part:")
        for text, part in (("Solid view", "SOLID"), ("Cycles", "CYCLES"),
                           ("Material Preview", "MATERIAL"), ("EEVEE", "EEVEE")):
            col.operator("perf.run", text=text).parts = part


def register():
    for c in (PERF_OT_run, PERF_PT_panel):
        old = getattr(bpy.types, c.__name__, None)
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(c)


if __name__ == "__main__":
    if bpy.app.background:      # no window: only the render parts can run
        header("no window, render parts only")
        s = bpy.data.scenes.new(P + "scene")
        bpy.context.window_manager.windows and setattr(bpy.context.window_manager.windows[0], "scene", s)
        done = set()
        for st in steps(bpy.context, s, os.environ.get("PERF_PARTS", "CYCLES").split(",")):
            run_step(st, done)
        log("TEST COMPLETE")
    else:
        register()
