"""Our own fire simulation (Mantaflow in Blender), step 1 of 3. No outside material.

1  blender -b --python fire_simulation.py -- KIND RESOLUTION FRAMES CACHE_FOLDER SEED JSON
     F1: flame 176 112 .. 1 '{"burn":0.35,"smoke":0.4}'
     F2: flame 176 112 .. 7 '{"burn":0.45,"smoke":0.4,"vort":0.3,"beta":1.4}'
     B1: burst 160 50 .. 2 '{"burn":0.09,"vel":1.5,"vort":0.4,"beta":0.12,"alpha":0.05,"smoke":1.6}'
     B2: burst 160 50 .. 5 '{"burn":0.08,"vel":1.8,"vort":0.5,"beta":0.2,"alpha":0.05,"smoke":1.6}'
2  blender -b --python fire_projection.py -- CACHE_FOLDER OUT.npy 0      (and 1 for the view from the side)
3  python3 fire_atlas.py flame assets/effects/fire/flame_v001.png F1.npy F1y.npy F2.npy F2y.npy
   python3 fire_atlas.py burst assets/effects/fire/burst_v001.png B1.npy B1y.npy B2.npy B2y.npy
"""
import bpy,sys,math,time
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; kind,res,frames,out=A[0],int(A[1]),int(A[2]),A[3]
import json; P=json.loads(A[5]) if len(A)>5 else {}; g=lambda k,v:P.get(k,v)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.frame_end=frames; s.render.fps=24
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0)); d=bpy.context.object; d.name='D'
d.scale=(4.4,4.4,4.4) if kind=='burst' else (2.5,2.5,5); d.location.z=.1 if kind=='burst' else d.scale.z/2-.35
bpy.ops.object.transform_apply(location=False,scale=True)
m=d.modifiers.new('F','FLUID'); m.fluid_type='DOMAIN'; q=m.domain_settings; q.domain_type='GAS'
q.resolution_max=res; q.cache_directory=out; q.cache_type='ALL'; q.cache_frame_start,q.cache_frame_end=1,frames; q.cache_data_format='OPENVDB'
q.use_adaptive_domain=False; q.vorticity=g('vort',.2); q.flame_vorticity=g('fv',.6); q.burning_rate=g('burn',.2); q.flame_smoke=g('smoke',1.2); q.flame_ignition,q.flame_max_temp=1.2,3.2
q.alpha,q.beta=g('alpha',.4),g('beta',1.0); q.use_dissolve_smoke=True; q.dissolve_speed=90; q.cfl_condition=3; q.timesteps_max=4; q.time_scale=1.0
seed=int(A[4]) if len(A)>4 else 1
import random; r=random.Random(seed)
def src(loc,rad,vel,on,fuel):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=rad,location=loc); o=bpy.context.object
    f=o.modifiers.new('F','FLUID'); f.fluid_type='FLOW'; w=f.flow_settings; w.flow_type='FIRE'; w.flow_behavior='INFLOW'; w.fuel_amount=fuel; w.temperature=1.5; w.surface_distance=.4
    w.use_initial_velocity=True; w.velocity_coord=vel; w.velocity_normal=1.2 if kind=='burst' else 0
    t=bpy.data.textures.new('n','CLOUDS'); t.noise_scale=.18; w.use_texture=True; w.noise_texture=t; w.texture_map_type='AUTO'; w.texture_size=1; w.texture_offset=r.random()*9
    for f_,v in on: w.use_inflow=v; w.keyframe_insert('use_inflow',frame=f_)
if kind=='burst':
    for k in range(9):
        a=k*2.4; v=Vector((math.cos(a)*r.uniform(.5,1),math.sin(a)*r.uniform(.5,1),r.uniform(-.7,1.1)))
        src(v*.45*g('size',1),r.uniform(.3,.5)*g('size',1),v*r.uniform(1.6,3.2)*g('vel',1),((1,True),(3+k%4,False)),r.uniform(1.2,2.0))
else:
    for k in range(9):
        a=k*2.4; R=.62*math.sqrt(k/8); src((R*math.cos(a),R*math.sin(a),0),r.uniform(.14,.26),(r.uniform(-.5,.5),r.uniform(-.5,.5),r.uniform(.5,2)*g('vel',1)),((1,True),),r.uniform(.6,1.5))
        o=bpy.context.object
        for f in range(1,frames,5): o.scale=(r.uniform(.6,1.3),)*3; o.keyframe_insert('scale',frame=f); o.location.x+=r.uniform(-.08,.08); o.location.y+=r.uniform(-.08,.08); o.keyframe_insert('location',frame=f)
t=time.time(); bpy.context.view_layer.objects.active=d; bpy.ops.fluid.bake_all(); print('BAKED',kind,res,round(time.time()-t))
