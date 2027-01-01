import numpy as np, sys, json, glob, os
from concurrent.futures import ThreadPoolExecutor as TP
from scipy import ndimage as ndi
D,OUT=sys.argv[1:3]; L=np.load(D+'/line.npz'); nr=[tuple(t) for t in L['near']]; md=[tuple(t) for t in L['mid']]
f=np.load(D+'/far.npz'); c=5.; M=np.array(md); x0,y0=M.min(0)*2000; x1,y1=(M.max(0)+1)*2000; W,H=int((x1-x0)/c)+1,int((y1-y0)/c)+1; print(W,H)
def up(Z,n): return ndi.zoom(Z,((Z.shape[0]-1)*n+1)/Z.shape[0]*0+((Z.shape[0]-1)*n+1)/Z.shape[0],order=1,grid_mode=False) 
gx=(x0+np.arange(W)*c-f['x'][0])/(f['x'][1]-f['x'][0]); gy=(y0+np.arange(H)*c-f['y'][0])/(f['y'][1]-f['y'][0])
def bil(Z,gy,gx):
    i=np.clip(gy.astype(int),0,Z.shape[0]-2); j=np.clip(gx.astype(int),0,Z.shape[1]-2); v=(gy-i)[:,None].astype('f4'); u=(gx-j)[None].astype('f4'); A=Z[i]*(1-v)+Z[i+1]*v; return (A[:,j]*(1-u)+A[:,j+1]*u).astype('f4')
G=bil(f['Z'],gy,gx)
def put(t,st,sub,Z): a=int((t[0]*st-x0)/c); b=int((t[1]*st-y0)/c); G[b:b+Z.shape[0],a:a+Z.shape[1]]=Z
k=np.arange(401)/4.
for t in md: put(t,2000,0,bil(np.load(f'{D}/mid/{t[0]}_{t[1]}.npz')['Z'],k,k))
for t in nr: put(t,500,0,np.load(f'{D}/near/{t[0]}_{t[1]}.npz')['Z'])
def sl(d,n): return (slice(max(0,d),n+min(0,d)),slice(max(0,-d),n-max(0,d)))   # dst, src: dst=idx, src=idx-d... 
def shifted(Z,dy,dx):   # Z(y+dy,x+dx), край повторяем
    h,w=Z.shape; iy=slice(max(0,dy),h+min(0,dy)); ix=slice(max(0,dx),w+min(0,dx)); O=Z.copy(); O[max(0,-dy):h-max(0,dy),max(0,-dx):w-max(0,dx)]=Z[iy,ix]; return O
def bake(Z,c,steps):
    def ao(q):
        a=q*2*np.pi/12; m=np.zeros(Z.shape,'f4')
        for s in steps: m=np.maximum(m,(shifted(Z,round(np.sin(a)*s),round(np.cos(a)*s))-Z)/(s*c))
        return 1/(1+m*m)   # cos^2 горизонта
    def shade(v):
        az,el=v; a=np.radians(90-az); m=np.zeros(Z.shape,bool)
        for s in np.unique(np.round(np.geomspace(1,2600/c,46)).astype(int)): m|=(shifted(Z,round(np.sin(a)*s),round(np.cos(a)*s))-Z)>s*c*np.tan(np.radians(el))+.6
        return (~m).astype('f4')
    with TP(4) as ex: A=sum(ex.map(ao,range(12)))/12; B=sum(ex.map(shade,SUN))/len(SUN)
    gy,gx=np.gradient(Z,c); az,el=map(np.radians,SUN[1]); n=1/np.sqrt(1+gx*gx+gy*gy); d=np.clip((-gx*np.sin(az)*np.cos(el)-gy*np.cos(az)*np.cos(el)+np.sin(el))*n,0,1)
    return A,(d*ndi.uniform_filter(B,3))
SUN=[(232,39),(235,42),(238,45)]
A,B=bake(G,c,[1,2,4,8,16,32,64,128,256]); u8=lambda a:np.clip(a*255,0,255).astype('u1')
A,B=u8(A),u8(B); fa,fb=bake(f['Z'].astype('f4'),100.,[1,2,4,8,16,32]); fa,fb=u8(fa),u8(fb)
b=open(OUT+'/terrain.bin','wb'); o=dict(near=[],mid=[],far={})
ns=set(nr)
for t in nr:
    a,q=int((t[0]*500-x0)/c),int((t[1]*500-y0)/c); d=np.load(f'{D}/near/{t[0]}_{t[1]}.npz'); w=d['sd']<9; wet=bool(w.any())
    o['near'].append([*t,b.tell(),wet,float(d['Z'].min()),float(d['Z'].max())]); b.write(d['Z'].astype('f4').tobytes()); b.write(A[q:q+101,a:a+101].tobytes()); b.write(B[q:q+101,a:a+101].tobytes()); b.write(bytes(2))
    if wet: b.write(np.where(np.isfinite(d['L']),d['L'],0).astype('f4').tobytes()); b.write(u8(np.clip(d['sd']/12,0,1)).tobytes()); b.write(bytes(3))
for t in md:
    a,q=int((t[0]*2000-x0)/c),int((t[1]*2000-y0)/c); Z=np.load(f'{D}/mid/{t[0]}_{t[1]}.npz')['Z']; cut=[[(t[0]*4+u,t[1]*4+v) in ns for u in range(4)] for v in range(4)]
    o['mid'].append([*t,b.tell(),cut,float(Z.min()),float(Z.max())]); b.write(Z.astype('f4').tobytes()); b.write(A[q:q+401:4,a:a+401:4].tobytes()); b.write(B[q:q+401:4,a:a+401:4].tobytes()); b.write(bytes(2))
ms=set(md); cx,cy=np.meshgrid(f['x'][:-1]+50,f['y'][:-1]+50); cut=np.zeros(cx.shape,bool)
for i,j in md: cut|=(cx//2000==i)&(cy//2000==j)
for i,j in nr: cut|=(cx//500==i)&(cy//500==j)
Z=f['Z']; b.write(bytes(-b.tell()%4)); o['far']=dict(o=b.tell(),w=Z.shape[1],h=Z.shape[0],x0=float(f['x'][0]),y0=float(f['y'][0])); b.write(Z.astype('f4').tobytes()); b.write(fa.tobytes()); b.write(fb.tobytes()); b.write(cut.astype('u1').tobytes()); b.close()
json.dump(o,open(OUT+'/terrain.json','w'),default=int); np.savez(OUT+'/g20.npz',Z=ndi.maximum_filter(G,5)[::4,::4],x0=x0,y0=y0)
from PIL import Image; Image.fromarray((A[::-8,::8]*.45+B[::-8,::8]*.55).astype('u1')).save(OUT+'/bake.png'); print(os.path.getsize(OUT+'/terrain.bin')/1e6)
