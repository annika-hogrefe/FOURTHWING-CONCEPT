"""Step 3 of fire_simulation.py: 16 x 16 cells, 4 fires of 64 moments."""
import numpy as np,sys
from PIL import Image
def cells(kind,arrs,foot_px=None):
    out=np.zeros((4096,4096,4),np.float32)
    for v,a in enumerate(arrs):
        n,H,W=a.shape[:3]
        if kind=='flame':
            size=int(round(H*3.0/5)); a=a[:,H-size:]                     # lower three metres
            L=np.zeros((n,size,size,4),np.float32); o=(size-W)//2; L[:,:,o:o+W]=a; a=L
            top=np.clip(np.arange(size)/(size*.30),0,1)[None,:,None]; side=np.clip(np.minimum(np.arange(size)-o,o+W-1-np.arange(size))/(W*.08),0,1)[None,None,:]
            x01=(np.arange(size)+.5)/size; xx=np.abs(x01-.5)/.32; yy=1-x01; rag=sum(h*np.sin(x01*w*6.283+v*2.1+w) for h,w in((.05,2.3),(.04,5.1),(.025,11.7))); k=np.clip((yy[:,None]-.13-rag[None]-.05*np.clip(xx,0,1.2)[None]**2)/.38,0,1); low=(k*k*(3-2*k))[None]
            a[...,3]*=top*side*low; a[...,0]*=.45+.55*low             # the foot fades unevenly and glows darker
            S=n-66; seq=[]
            for i in range(64):
                q=a[S+i]
                if i>=48: k=(i-48)/16; q=q*(1-k)+a[S+i-64]*k
                seq.append(q)
        else:
            e=np.minimum(np.arange(W),W-1-np.arange(W)); m=np.clip(np.minimum(e[None],e[:,None])/(W*.1),0,1); a=a.copy(); a[...,3]*=m[None]
            pos=np.linspace(7,n-1,64); seq=[a[int(p)]*(1-p%1)+a[min(n-1,int(p)+1)]*(p%1) for p in pos]
        for i,q in enumerate(seq):
            c=np.stack([np.asarray(Image.fromarray(q[...,k]).resize((256,256),Image.BICUBIC)) for k in range(4)],-1)
            y=(v*4+i//16)*256; x=(i%16)*256; out[y:y+256,x:x+256]=np.clip(c,0,1)
    Image.fromarray((out*255+.5).astype('uint8'),'RGBA').save(sys.argv[2],optimize=True); print('ATLAS',kind,a.shape)
cells(sys.argv[1],[np.load(f) for f in sys.argv[3:]])
