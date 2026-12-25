"""Grey stills of Tairn's open wings through the SHOT 02 and SHOT 03 cameras. Test only, saves no scene.

First build a wing shape into FOLDER (SHAPE is broad, long or heavy):
  blender -b --factory-startup --python build_tairn.py -- FOLDER/SHAPE.blend flight SHAPE
Then:
  blender -b ../scenes/sh020_layout_v001.blend --python test_wing_positions.py -- FOLDER SHAPE f192:level f192:up f192:down
  blender -b ../scenes/sh020_layout_v001.blend --python test_wing_positions.py -- FOLDER SHAPE s5:level s5:up s5:down
f192 is SHOT 02 at frame 192; s5 is the SHOT 03 camera. Do not mix the two in one run.
"""
import bpy,sys,math
from mathutils import Vector,Quaternion
A=sys.argv[sys.argv.index('--')+1:]; name=A[1]; jobs=A[2:]
D=A[0].rstrip('/')+'/'; O=bpy.data.objects; s=bpy.context.scene
with bpy.data.libraries.load(D+name+'.blend') as (a,b): b.collections=['CH_tairn']
s.collection.children.link(bpy.data.collections['CH_tairn']); rig=O['RIG_tairn']; root=O['MARK_tairn']
bpy.data.collections['CH_tairn_laptop'].hide_render=True
g=bpy.data.materials['MAT_grey_tairn'].copy(); g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.035,.035,.038,1)
for o in O:
    if o.name.startswith('MARK') and o.type=='MESH': o.hide_render=True
    if o.name.startswith('GEO_tairn'):
        o.hide_viewport=False
        for q in o.material_slots:
            if 'eye' not in q.material.name and (jobs[0][0]=='f' or 'scales' in q.material.name or 'membrane' in q.material.name): q.material=g
rig.parent=root; rig.location=(0,0,-10.5)
def turn(n,ax,deg):
    b=rig.pose.bones[n]; R=b.bone.matrix_local.to_3x3().to_quaternion(); b.rotation_quaternion=R.inverted()@Quaternion(ax,math.radians(deg))@R
TILT,FN,FH=8,3.5,6
P={'up':(34,10,-10),'level':(4,0,0),'down':(-24,-8,14)}
def pose(n):
    a,f,t=P[n]
    for x,k in(('L',-1),('R',1)):
        turn(f'wing_arm.{x}',(0,1,0),k*a); turn(f'wing_fore.{x}',(0,1,0),k*f)
        for i in range(1,5): turn(f'wing_finger_{i}.{x}',(0,1,0),k*t*.45*(1.1-.1*i)); turn(f'wing_tip_{i}.{x}',(0,1,0),k*t*.75*(1.1-.1*i))
r=s.render; r.resolution_percentage=25; s.cycles.samples=12; r.image_settings.file_format='PNG'; r.image_settings.color_depth='8'
cam=s.camera; done=False
CAMS={'s1':((9,5,26.5),(1,-24,2.5),26),'s2':((6.5,3,21),(-1,-22,6),26),'s3':((5,5,23),(-1,-22,5),24),'s4':((8,8,25),(0,-20,5),28),'s5':((9.5,12,28),(.5,-18,4),26),'s6':((8.5,11,26),(1.5,-20,6),22),'s7':((11,17,31),(.5,-17,3),24),'s8':((10,19,30),(2.5,-18,4),21),'s9':((12,14,32),(2,-18,2),21)}
def shoulder():
    import random; random.seed(2); M=bpy.data.meshes; Y0=230
    for o in list(O):
        if o.name.startswith(('block','dragon','ENV_hills')): o.hide_render=True
    for y in range(210,-520,-21):
        for b in range(-9,9):
            x=(b+.5)*30+math.copysign(3.5,b+.5)
            if abs(x)>.62*(Y0-y)+60: continue
            if random.random()<.12: me=M['dragon_shape']; at=(x,y+7,0); t=random.uniform(0,6.28)
            else: me=M[f'block_infantry_{random.randrange(3)}'] if y>40 else M['block_far']; at=(x,y,0); t=0
            o=O.new('t',me); o.location=at; o.rotation_euler.z=t; s.collection.objects.link(o)
    h=O.new('g',M.new('g')); h.data.from_pydata([(-1500,-2500,-.05),(1500,-2500,-.05),(1500,400,-.05),(-1500,400,-.05)],[],[(0,1,2,3)]); h.data.materials.append(bpy.data.materials['MAT_grey_ground']); s.collection.objects.link(h); O['ENV_ground'].hide_render=True
    root.animation_data_clear(); root.location=(0,Y0,72.5); root.rotation_euler=(0,0,0); cam.animation_data_clear()
    sun=O['LGT_sun']; d=Vector((.45,-1,.22)); sun.rotation_euler=d.to_track_quat('Z','Y').to_euler(); sun.data.energy=3.5; s.view_settings.exposure=.7
    for i in range(1,6): turn(f'neck_{i}',(1,0,0),NECK)
    turn('head',(1,0,0),HEAD)
NECK,HEAD=4,8
if jobs[0][0]=='f':
    rig.rotation_euler.x=math.radians(TILT)
    for i in range(1,6): turn(f'neck_{i}',(1,0,0),FN)
    turn('head',(1,0,0),FH)
for j in jobs:
    c,p=j.split(':'); pose(p)
    if c[0]=='f':
        s.frame_set(int(c[1:]))
        if p=='level':
            from bpy_extras.object_utils import world_to_camera_view as W
            dg=bpy.context.evaluated_depsgraph_get(); q=[]
            for o in O:
                if o.name.startswith('GEO_tairn'):
                    e=o.evaluated_get(dg); q+=[(W(s,cam,e.matrix_world@v.co),e.matrix_world@v.co) for v in e.data.vertices]
            H=3840/2.39/2160; xs=[a.x for a,_ in q]; ys=[(a.y-.5)/H+.5 for a,_ in q]; wx=[b.x for _,b in q]
            print('F',name,c,'x %.2f-%.2f y %.2f-%.2f span %.1f m'%(min(xs),max(xs),min(ys),max(ys),max(wx)-min(wx)))
    else:
        if not done: shoulder(); done=True
        a,b,l=CAMS[c]; cam.data.lens=l; cam.location=Vector(a)+root.location+Vector((0,0,-10.5)); cam.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
    r.filepath=D+f'{name}_{c}_{p}.png'; bpy.ops.render.render(write_still=True)
