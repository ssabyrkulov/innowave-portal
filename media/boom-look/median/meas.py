import sys,json,importlib.util
sys.argv=['x']; O='/tmp/claude-0/s/888223475182/scratchpad/sat/'
sp=importlib.util.spec_from_file_location('chips',O+'chips.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter1d as G
kms=np.arange(101.25,171.01,.25)
def one(km):
    im,p=c.chip(km); g=im[150:350].astype(float).mean(2); o=c.o
    # подгонка наклона: сдвиг строк, чтобы профиль был самым резким
    best=None
    for t in np.linspace(-.12,.12,49):
        sh=np.round((np.arange(200)-100)*t).astype(int); q=np.mean([np.roll(r,-k) for r,k in zip(g,sh)],0); v=np.abs(np.diff(q[60:420])).sum()
        if best is None or v>best[0]: best=(v,t,q)
    _,t,q=best; q=G(q,1); cand=None
    for i in range(130,350):
        L=q[i-75:i-28]; Rr=q[i+28:i+75]; 
        base=np.median(np.r_[L,Rr]); noise=L.std()+Rr.std()+abs(np.median(L)-np.median(Rr))*.7
        pk=np.abs(q[i-12:i+13]-base).mean(); sc=pk-1.0*noise
        if cand is None or sc>cand[0]: cand=(sc,i,base,pk,noise)
    sc,i,base,pk,noise=cand; bl=np.median(q[i-65:i-28]); br=np.median(q[i+28:i+65]); w=q[i-28:i+29]; j=int(np.argmax(np.abs(w-base)))+i-28; 
    dev=np.abs(q-np.interp(np.arange(480),[i-28,i+28],[bl,br])); h=dev[i-28:i+29].max()/2; idx=[k for k in range(i-28,i+29) if dev[k]>h]; a,b=min(idx),max(idx)
    return dict(km=float(km),w=(b-a+1)*.1,a=int(a),b=int(b),sc=float(sc),pk=float(pk),noise=float(noise),t=float(t),p=p),im
with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,kms,chunksize=10))
json.dump([r for r,_ in R],open(O+'meas.json','w'))
ok=[r for r,_ in R if r['sc']>3]; w=np.array([r['w'] for r in ok]); print(len(R),'точек, уверенно',len(ok)); print('перцентили 5/25/50/75/95',np.percentile(w,[5,25,50,75,95]).round(1),'>=4 м:',(w>=4).sum())
for lo,hi in ((101,112),(112,122),(122,136),(136,149),(149,160),(160,172)):
    v=[r['w'] for r in ok if lo<=r['km']<hi]; print(lo,hi,len(v),np.percentile(v,[10,50,90]).round(1) if v else '')
for s in range(3):
    S=R[s*8+2::24][:12] if 0 else R[s*94:(s+1)*94:4][:24]; W=Image.new('RGB',(8*250,3*330)); d=ImageDraw.Draw(W)
    for n,(r,im) in enumerate(S):
        A=Image.fromarray(im[150:350,:]).crop((90,0,390,200)); dd=ImageDraw.Draw(A)
        for e in (r['a'],r['b']): dd.line((e-90-100*r['t'],0,e-90+100*r['t'],200),fill=(255,40,40),width=1)
        x,y=n%8*250,n//8*330; W.paste(A.resize((246,164)).resize((246,300)),(x,y+22)); d.text((x+3,y+5),f"{r['km']:g} w={r['w']:.1f} sc={r['sc']:.0f}",fill='white' if r['sc']>3 else 'red')
    W.save(O+f'm{s}.png')
