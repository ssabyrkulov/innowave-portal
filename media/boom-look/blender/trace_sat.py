import numpy as np, json
from PIL import Image, ImageDraw
U=np.load('/tmp/claude-0/s/888223475182/scratchpad/unroll.npz'); im=U['img'].astype(float); s,o=U['s'],U['o']; H,W=im.shape[:2]
def box(a,k,ax): 
    c=np.cumsum(np.insert(a,0,0,ax),ax); p=k//2; idx=np.arange(a.shape[ax]); hi=np.minimum(idx+p+1,a.shape[ax]); lo=np.maximum(idx-p,0); return (np.take(c,hi,ax)-np.take(c,lo,ax))/np.expand_dims(hi-lo,1-ax)
R,G,B=im[...,0],im[...,1],im[...,2]
teal=((G-R>28)&(B-R>8)).astype(float); teal=box(box(teal,9,1),7,0)>.45
med=lambda v,k:np.array([np.nanmedian(v[max(0,i-k):i+k+1]) for i in range(len(v))]); sm=lambda v,k:np.convolve(np.pad(v,k,'edge'),np.ones(2*k+1)/(2*k+1),'valid')
c=np.full(H,np.nan);h=np.full(H,np.nan); prev=None
for i in range(H):
    if 560<s[i]<600: prev=(15+150)*2; continue   # под мостом
    m=np.r_[0,teal[i].astype(int),0]; d=np.diff(m); a=np.where(d==1)[0]; b=np.where(d==-1)[0]; run=[(q-p,p,q) for p,q in zip(a,b) if q-p>14]
    if not run: continue
    if prev is None: t=max(run)
    else: t=min(run,key=lambda t:abs((t[1]+t[2])/2-prev)-.3*t[0])
    k=(t[1]+t[2])/2
    if prev is None or abs(k-prev)<70: prev=k; c[i]=o[0]+k/2; h[i]=t[0]/4
ok=~np.isnan(c); c=np.interp(s,s[ok],c[ok]); h=np.interp(s,s[ok],h[ok]); c=sm(med(c,8),7); h=np.clip(sm(med(h,12),12),7,22)
# полотно: серый, ненасыщенный
g=((im.max(2)-im.min(2)<34)&(im.mean(2)>105)).astype(float); g=box(box(g,7,1),25,0)>.5; L=np.full(H,np.nan);Q=np.full(H,np.nan)
for i in range(H):
    m=np.r_[0,g[i].astype(int),0]; d=np.diff(m); run=[(p,q) for p,q in zip(np.where(d==1)[0],np.where(d==-1)[0]) if p<=290 and q>=280]
    if run: p,q=max(run,key=lambda t:t[1]-t[0]); L[i]=o[0]+p/2; Q[i]=o[0]+q/2
w=Q-L; bad=(w<14)|(w>27); print('полотно: ширина медиана %.1f м, 25–75%% %.1f–%.1f, годных %.0f%%'%(np.nanmedian(w[~bad]),*np.nanpercentile(w[~bad],[25,75]),100*np.mean(~bad&~np.isnan(w)))); 
cc=(L+Q)/2; cc[bad]=np.nan; ok=~np.isnan(cc); cc=np.interp(s,s[ok],cc[ok]); cc=sm(sm(med(cc,30),45),30)
rail=np.array([(-533,45),(-433,35),(-333,28),(-233,30),(-133,52),(-33,72),(67,83),(100,78),(167,62),(267,47),(367,58),(420,75),(467,95),(520,115),(567,125),(640,122),(700,100),(767,72),(819,45),(860,25),(919,8),(1019,5),(1119,8),(1219,6),(1319,4),(1419,5),(1519,8),(1619,10),(1719,15),(1819,30),(1919,40),(1990,35),(2060,18),(2119,12),(2171,14),(2371,16),(2471,14),(2571,12),(2671,8),(2771,8),(2871,5),(2971,8),(3071,9),(3171,10),(3271,12),(3371,10),(3471,10)],float); rl=sm(np.interp(s,rail[:,0],rail[:,1]+3),12)
p=lambda q:np.c_[U['ax']+U['uy']*q,U['ay']-U['ux']*q]
k=slice(None,None,3); json.dump(dict(note='местные координаты сцены «in» (км 127,5): x вправо, y вдоль дороги, м. Снято со спутникового снимка Esri World Imagery',s=s[k].round(1).tolist(),road=p(cc)[k].round(2).tolist(),river=p(c)[k].round(2).tolist(),river_half=h[k].round(1).tolist(),rail=p(rl)[k].round(2).tolist()),open('/home/user/innowave-portal/media/boom-look/blender/km127-satellite.json','w'),ensure_ascii=False)
I=Image.fromarray(U['img']); d=ImageDraw.Draw(I)
for i in range(0,H,2):
    for v,co in ((c[i]-h[i],'cyan'),(c[i]+h[i],'cyan'),(cc[i],'yellow'),(cc[i]-9.5,'orange'),(cc[i]+9.5,'orange'),(rl[i],'red')): d.point(((v+150)*2,i),fill=co); d.point(((v+150)*2+1,i),fill=co)
I=I.transpose(Image.FLIP_TOP_BOTTOM); O=Image.new('RGB',(1820,H//3)); [O.paste(I.crop((0,H*k//3,600,H*(k+1)//3)),((2-k)*610,0)) for k in range(3)]; O.save('/tmp/claude-0/s/888223475182/scratchpad/det.jpg')
