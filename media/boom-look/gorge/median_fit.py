import numpy as np; from scipy import ndimage as ndi; from PIL import Image,ImageDraw,ImageFont
P=np.load('prof.npz'); off=np.arange(-15,15.01,.25); N=5; fine=np.arange(-13,13.001,.05)
def ridge(a): l=a.mean(1); return l-ndi.uniform_filter1d(l,9,mode='nearest')       # яркая линия шириной ~1 пикс на фоне ±1 м
LW=np.arange(3.2,4.01,.1); MM=np.arange(.6,6.6,.1)
R=[]; prof={}
for km in range(101,172):
    A=P[str(km)]; r=np.stack([ridge(x) for x in A]); rw=np.clip(r/(np.abs(r).mean()+1e-3),-2,4); lum=A.mean(2)
    for b in range(0,len(A)-N+1,N):   # окна 50 м... объединяем по 100 м ниже
        b0=max(0,b-3); b1=min(len(A),b+N+3); w=rw[b0:b1]; L=lum[b0:b1]
        # выравнивание строк друг по другу
        ref=w.mean(0); sh=np.zeros(len(w))
        for it in range(3):
            acc=[]
            for i,x in enumerate(w):
                ss=np.arange(-1.5,1.51,.1); c=[ (np.interp(off+s,off,x)*ref)[16:-16].sum() for s in ss]; sh[i]=ss[int(np.argmax(c))]; acc.append(np.interp(off+sh[i],off,x))
            ref=np.mean(acc,0)
        pr=np.mean([np.interp(fine+sh[i],off,w[i]) for i in range(len(w))],0); pl=np.mean([np.interp(fine+sh[i],off,L[i]) for i in range(len(w))],0)
        best=(-9,)
        g=lambda x: np.interp(x,fine,pr,left=-1,right=-1)
        C=np.arange(-4,4.01,.1)[:,None]
        for lw in LW:
            h=MM/2; s=(g(C-h)+g(C+h))*1.2+.8*(g(C-h-lw)+g(C+h+lw))+(g(C-h-2*lw)+g(C+h+2*lw)) - .5*(g(C-h-lw/2)+g(C+h+lw/2)+g(C-h-1.5*lw)+g(C+h+1.5*lw))
            i,j=np.unravel_index(s.argmax(),s.shape)
            if s[i,j]>best[0]: best=(s[i,j],C[i,0],lw,MM[j])
        R.append(((km-101)*1000+b*10+25,*best)); prof[len(R)-1]=(pr,pl)
R=np.array(R); np.save('fit.npy',R); np.save('pl.npy',np.array([prof[i][1] for i in range(len(R))])); np.save('pr.npy',np.array([prof[i][0] for i in range(len(R))]))
for km in range(101,172):
    q=R[(R[:,0]>=(km-101)*1000)&(R[:,0]<(km-100)*1000)]; print(km,'сила',np.median(q[:,1]).round(1),'полоса',np.median(q[:,3]).round(2),'разделитель',np.percentile(q[:,4],[10,50,90]).round(1))
