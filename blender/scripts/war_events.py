"""Lists the explosions and cross-bolt shots of a war scene, for battle_sound.py.
blender -b SCENE.blend --python blender/scripts/war_events.py -- FOLDER/ev_take.json (or ev_fire.json)"""
import bpy,sys,json
from bpy_extras.object_utils import world_to_camera_view as W
s=bpy.context.scene; out=[]
def curves(id):
    a=id.animation_data.action
    for l in a.layers:
        for st in l.strips:
            for b in st.channelbags:
                if b.slot==id.animation_data.action_slot: yield from b.fcurves
for o in s.objects:
    if o.name.startswith('LGT_fire') and o.data.animation_data:
        k=[tuple(p.co) for c in curves(o.data) if c.data_path=='energy' for p in c.keyframe_points]
        if len(k)==6 and k[0][1]==0: out.append(['blast',k[1][0],k[1][1],o.location.copy()])
    if o.name.startswith('FX_bolt') and o.animation_data:
        k=[p.co[0] for c in curves(o) if c.data_path=='location' for p in c.keyframe_points]
        if k: out.append(['bolt',min(k),0,o.location.copy()])
res=[]
for t,f,e,p in sorted(out,key=lambda x:x[1]):
    s.frame_set(int(max(1,f))); c=s.camera; v=W(s,c,p); d=(c.matrix_world.translation-p).length
    res.append([t,round(f,1),round(e),round(v.x,2),round(d,1)])
json.dump(res,open(sys.argv[-1],'w')); print('N',len(res))
for r in res: print(r)
