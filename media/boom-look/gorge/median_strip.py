# выпрямленная дорога: центр по разметке, усреднение вдоль 10 м; каждая колонка = 1 км, поперёк ±15 м
import numpy as np; from PIL import Image,ImageDraw
T=np.load('trace.npz'); S='gs/'
print('шаг s',np.diff(T['s'])[:4],T['s'][[0,-1]],'md',np.percentile(T['md'],[0,50,100]))
off=np.arange(-15,15.01,.25); P={}
for km in range(101,172):
    a=np.load(f'{S}n{km}.npy').astype(np.float32); n=len(a)//10*10; out=np.zeros((n//10,len(off),3),np.float32)
    s=(km-101)*1000+np.arange(n)+.5; c=np.interp(s,T['s'],T['c'])
    for i in range(n):
        x=(c[i]+off+150)*2; j=np.clip(x.astype(int),0,598); f=(x-j)[:,None]; out[i//10]+=a[i,j]*(1-f)+a[i,j+1]*f
    P[km]=out/10
np.savez('./prof.npz',**{str(k):v for k,v in P.items()})
for g in range(3):
    K=list(range(101+g*24,min(101+(g+1)*24,172))); W=Image.new('RGB',(len(K)*82,1020)); d=ImageDraw.Draw(W)
    for i,km in enumerate(K):
        im=P[km]; lo,hi=np.percentile(im,2),np.percentile(im,98); W.paste(Image.fromarray(np.clip((im-lo)/(hi-lo)*255,0,255).astype(np.uint8)).transpose(Image.FLIP_TOP_BOTTOM).resize((79,1000)),(i*82,20)); d.text((i*82+4,4),str(km),fill='yellow')
    W.save(f'./s{g}.png')
