"""Placeholder battle sound for the rough cut, made only from noise and tones (no recordings).
Run from the repository root: python3 blender/scripts/battle_sound.py FOLDER
FOLDER holds ev_take.json, ev_fire.json (war_events.py) and the preview pictures in r7_take; writes battle.wav there."""
import sys
import numpy as np,wave,json,re,ast
r=44100; N=386; T=N/24; n=int(r*T); g=np.random.default_rng(8); t=np.arange(n)/r
def band(x,lo,hi):
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/r); F*=1/(1+(np.maximum(f,1)/hi)**4)*(1-1/(1+(f/lo)**4)); y=np.fft.irfft(F,len(x)); return y/y.std()
R=ast.literal_eval(re.search(r'RHYTHM = (\{.*?\]\})',open('blender/scripts/render_war.py').read(),re.S).group(1))
C={}
for k,keys in R.items():
    o=[];f=float(keys[0][0])
    while f<=keys[-1][0]:
        o.append(f);a,b=next((p,q) for p,q in zip(keys,keys[1:]) if p[0]<=f<=q[0]);f+=a[1]+(b[1]-a[1])*(f-a[0])/(b[0]-a[0])
    C[k]=o
CUT=191/24
def when(s,f):
    o=C[s]
    if f<o[0] or f>o[-1]: return None
    return (np.interp(f,o,range(len(o))))/24+(CUT if s=='fire' else 0)
out=np.zeros((2,n))
def add(sig,at,v,pan=.5):
    i=int(at*r); j=0
    if i<0: j=-i; i=0
    m=min(len(sig)-j,n-i)
    if m<=0: return
    pan=min(.85,max(.15,pan)); out[0,i:i+m]+=v*np.cos(pan*np.pi/2)*sig[j:j+m]; out[1,i:i+m]+=v*np.sin(pan*np.pi/2)*sig[j:j+m]
env=lambda x,y:np.interp(t,x,y)
for ch in range(2):
    out[ch]+=.03*band(g.normal(size=n),600,7000)*(1+.2*np.sin(t*1.1+ch))+.035*band(g.normal(size=n),50,300)                # rain, wind
    roar=band(g.normal(size=n),250,1100)*(1+.35*band(g.normal(size=n),.7,4)/2)                                             # the mass of fighters, far away
    out[ch]+=.045*roar*env([0,4.6,5.4,CUT,CUT+.05,14.5,T],[.35,.35,.8,1.0,1.5,1.3,.6])
    crackle=band(g.normal(size=n),60,900)*(1+.6*np.clip(band(g.normal(size=n),6,30),-1,2))
    out[ch]+=.02*crackle*env([0,5.2,CUT,CUT+.05,T],[.2,.6,1,1.6,.8])
def boom(size,near):
    m=int(r*2.6); q=np.arange(m)/r
    return (.9*band(g.normal(size=m),24,110)*np.exp(-q/.75)+.6*near*band(g.normal(size=m),90,2600)*np.exp(-q/.10)+.5*band(g.normal(size=m),60,420)*np.exp(-q/.38)+1.2*np.sin(2*np.pi*(38*q+22*.12*(1-np.exp(-q/.12))))*np.exp(-q/.4))*np.clip(q/.004,0,1)
count=0
for s in('take','fire'):
    for kind,f,e,x,d in json.load(open(f'{sys.argv[1]}/ev_{s}.json')):
        a=when(s,f)
        if a is None: continue
        count+=1
        if kind=='blast':
            v=min(.30,.05*(e/1e5)**.35*(260/max(d,60))**.8); add(boom(1,min(1,120/d)),a+min(.2,d/2500),v,x)
        else:                                                                                                                # string of a cross-bolt and the bolt
            m=int(r*.5); q=np.arange(m)/r
            add(np.sin(2*np.pi*95*q)*np.exp(-q/.05)+.5*band(g.normal(size=m),900,4000)*np.exp(-((q-.05)/.07)**2),a,min(.16,9/d),x)
def whoosh(l,lo,hi,p=.35):
    m=int(r*l); q=np.arange(m)/m; return band(g.normal(size=m),lo,hi)*np.where(q<p,(q/p)**2,((1-q)/(1-p))**1.6)
for f in (30,122,8,98,62,160): add(whoosh(1.0,120,1200),when('fire',f)-.1,.07,.4)                                      # catapults
th=(105-1)/24                                                                                                               # thunder: lightning in picture 105? see check
import glob; from PIL import Image
sky=[np.asarray(Image.open(f'{sys.argv[1]}/r7_take/f_{k:04}.png').convert('L'),float)[70:300,:300].mean() for k in range(96,116)]
k=int(np.argmax(np.diff(sky)))+97; th=(k-1)/24; print('lightning in picture',k)
m=int(r*5); q=np.arange(m)/r
for pan in(.3,.7): add(.9*band(g.normal(size=m),150,5000)*np.exp(-q*8)+band(g.normal(size=m),25,150)*(1-np.exp(-q*14))*np.exp(-q/1.5)*(1+.5*np.sin(q*5.1)*np.sin(q*2.3+1)),th+.05,.30,pan)
for f,v in((187,.8),(221,.75),(257,.65),(293,.6)):                                                                          # Tairn's strokes down
    a=when('take',f); 
    if a: add(whoosh(.75,40,420),a-.35,.30*v,.55)
for i in range(9):
    a=when('fire',-40+36*i+8)
    if a: add(whoosh(.8,38,420),a-.3,.34*min(1,.2+(a-CUT)/8),.5)
a,b=when('fire',93),when('fire',210)                                                                                        # his fire
f=np.interp(t,[a,a+.15,b-.5,b+.4],[0,1,1,0]); j=1+.3*band(g.normal(size=n),2,14)
for ch in range(2): out[ch]+=f*j*(.10*band(g.normal(size=n),45,500)+.045*band(g.normal(size=n),500,3000))
add(boom(1,1),when('fire',116),.42,.2)                                                                                      # the wyvern hits the ground
def growl(l,p0,p1):
    m=int(r*l); q=np.arange(m)/r; f=np.interp(q,[0,l*.25,l],[p0,p0*1.25,p1])*(1+.03*band(g.normal(size=m),4,25)); ph=2*np.pi*np.cumsum(f)/r
    y=sum(np.sin(ph*h)/h**.7 for h in range(1,14))*(1+.6*np.sin(2*np.pi*27*q))+1.2*band(g.normal(size=m),200,1800); y=band(y,60,1500); return y*np.clip(q/.12,0,1)*np.clip((l-q)/(l*.5),0,1)
add(growl(1.5,62,42),2.6,.075,.45); add(growl(1.3,150,90),when('fire',84),.05,.2); add(growl(1.6,58,38),T-1.75,.13,.5)
y=out.T*(np.clip(t/.3,0,1)*np.clip((T-t)/.35,0,1))[:,None]; y=np.tanh(y*1.25)*.9
print('events',count,'peak',abs(y).max().round(2),'loudness per second',[round(float(y[int(i*r):int((i+1)*r)].std()),2) for i in range(16)])
w=wave.open(f'{sys.argv[1]}/battle.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(r); w.writeframes((y*32767).astype('<i2').tobytes())
