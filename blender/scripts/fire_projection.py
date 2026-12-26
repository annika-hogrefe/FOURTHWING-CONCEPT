"""Step 2 of fire_simulation.py."""
# looks through the simulated volume and writes one picture per frame: red heat, green light on smoke, blue brightness of flame, alpha
import sys,glob,numpy as np,os
import openvdb as v
A=sys.argv[sys.argv.index('--')+1:]; d,out,axis=A[0],A[1],int(A[2]); fs=sorted(glob.glob(d+'/data/*.vdb')); step=int(A[3]) if len(A)>3 else 1; fs=fs[::step]
g={x.name:x for x in v.readAllGridMetadata(fs[0])}
def arr(f,n,sh):
    a=np.zeros(sh,np.float32); G=v.read(f,n); G.copyToArray(a,ijk=(0,0,0)); return a
G=v.read(fs[0],'shadow'); b=G.evalActiveVoxelBoundingBox(); sh=tuple(int(x)+1 for x in b[1])
vox=1/max(sh)*5; os.makedirs(os.path.dirname(out) or '.',exist_ok=True); fr=[]
for f in fs:
    D,F,T=(arr(f,n,sh) for n in('density','flame','temperature'))
    if axis==1: D,F,T=(np.swapaxes(x,0,1) for x in(D,F,T))       # now [across, depth, up]
    if axis==2: D,F,T=(x[::-1,::-1] for x in(D,F,T))
    ks,kf=D*70*vox,F**1.5*3.0*vox
    ext=ks+kf; t=np.exp(-np.cumsum(ext,1)+ext); w=t*(1-np.exp(-ext)); alpha=w.sum(1)
    fl=(w*kf/(ext+1e-6))
    heat=(fl*np.clip(F,0,1)**.8*np.clip(T/3,0,1)**.5).sum(1)/(fl.sum(1)+1e-5)
    fire=fl.sum(1)
    up=np.exp(-.55*(np.cumsum(ks[:,:,::-1],2)[:,:,::-1])); light=(w*up).sum(1)/(alpha+1e-5)
    fr.append(np.stack([heat,light,fire,alpha],-1).transpose(1,0,2)[::-1])
fr=np.clip(np.array(fr),0,1).astype(np.float32); np.save(out,fr); print('PROJ',fr.shape,'max',fr.reshape(-1,4).max(0),'mean alpha',fr[...,3].mean((1,2))[::6].round(3), 'fire',fr[...,2].mean((1,2))[::6].round(3))
