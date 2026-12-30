import math,io,urllib.request,sys,os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
D=np.load('/tmp/claude-0/s/888223475182/scratchpad/fly.npz'); fx,fy,tx,ty=D['in_frame']; LO,LA=75.98,42.605; R=6371008.8; kx=math.radians(1)*R*math.cos(math.radians(LA)); ky=math.radians(1)*R
r=D['in_road']; y=np.arange(-880,3190,2.); P=[]
s=np.r_[0,np.cumsum(np.hypot(*np.diff(r[:,:2],axis=0).T))]; s0=np.interp(0,r[:,1],s); sv=np.arange(5,s[-1]-5,2.); ax=np.interp(sv,s,r[:,0]); ay=np.interp(sv,s,r[:,1]); ux=np.gradient(ax); uy=np.gradient(ay); n=np.hypot(ux,uy); ux/=n; uy/=n
o=np.arange(-150,150,.5); X=ax[:,None]+uy[:,None]*o; Y=ay[:,None]-ux[:,None]*o; E=fx+X*ty+Y*tx; N=fy-X*tx+Y*ty; lo=LO+E/kx; la=LA+N/ky
Z=18; m=2**Z*256; q=np.radians(la); PX=(lo+180)/360*m; PY=(1-np.log(np.tan(q)+1/np.cos(q))/math.pi)/2*m
need=sorted({(int(a)//256,int(b)//256) for a,b in zip(PX[::20,::40].ravel(),PY[::20,::40].ravel())}|{(int(a)//256,int(b)//256) for a,b in zip(PX[:,::100].ravel(),PY[:,::100].ravel())}); print(len(need),'тайлов')
def get(a):
    p=f'/tmp/claude-0/s/888223475182/scratchpad/satc/{a[0]}_{a[1]}.jpg'
    if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{a[1]}/{a[0]}',headers={'User-Agent':'map-client'}),timeout=20).read())
    return a,np.asarray(Image.open(p).convert('RGB'))
os.makedirs('/tmp/claude-0/s/888223475182/scratchpad/satc',exist_ok=True); T=dict(ThreadPoolExecutor(16).map(get,need)); out=np.zeros(PX.shape+(3,),np.uint8); I,J=PX.astype(int),PY.astype(int)
for k,t in T.items(): w=(I//256==k[0])&(J//256==k[1]); out[w]=t[J[w]%256,I[w]%256]
np.savez('/tmp/claude-0/s/888223475182/scratchpad/unroll.npz',img=out,s=sv-s0,o=o,ax=ax,ay=ay,ux=ux,uy=uy)
# лист: 4 куска, сверху дальше
im=Image.fromarray(out[::-1]); H=im.height; c=[im.crop((0,H*k//3,600,H*(k+1)//3)) for k in (2,1,0)]; W=Image.new('RGB',(1830,H//3+30)); 
for k,i in enumerate(c):
    W.paste(i,(k*612,30)); d=ImageDraw.Draw(W)
    for v in range(-150,151,25): d.line((k*612+(v+150)*2,20,k*612+(v+150)*2,34),fill='yellow'); d.text((k*612+(v+150)*2-8,4),str(v),fill='yellow')
    a=[2,1,0][k]
    for j in range(0,H//3,50): ss=(sv-s0)[max(0,H-1-(H*a//3+j))]; d.text((k*612+4,30+j),f'{ss:.0f}',fill='yellow')
W.save(sys.argv[1])
