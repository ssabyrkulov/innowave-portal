import numpy as np, json, sys, glob
D,GD,OUT=sys.argv[1:4]; L=np.load(D+'/line.npz'); S,r=L['s'],L['road']; hw,md=L['h'],L['md']; t=np.gradient(r[:,:2],axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; n=np.stack([t[:,1],-t[:,0]],1)
P=np.load(GD+'/place.npz'); C=np.load(GD+'/schema.npz'); st=P['st']; A,B,sch,br=C['L'],C['R'],C['sch'],P['bridge']; near={}
def gz(x,y,d):
    k=(int(x//500),int(y//500))
    if k not in near:
        try: near[k]=np.load(f'{D}/near/{k[0]}_{k[1]}.npz')['Z']
        except FileNotFoundError: near[k]=None
    Z=near[k]
    if Z is None: return d
    u,v=(x-k[0]*500)/5,(y-k[1]*500)/5; a,b=min(int(u),99),min(int(v),99); u-=a; v-=b; return float(Z[b,a]*(1-u)*(1-v)+Z[b,a+1]*u*(1-v)+Z[b+1,a]*(1-u)*v+Z[b+1,a+1]*u*v)
I=lambda s,a:np.interp(s,S,a)
def pt(s,o): return I(s,r[:,0])+I(s,n[:,0])*o, I(s,r[:,1])+I(s,n[:,1])*o
# линия: шаг 5 м
f=np.arange(-600,70706,5.); rows=[]
at=lambda s: int(np.clip(round(s/25),0,len(st)-1))
for s in f:
    i=at(s); h=float(I(s,hw)); z=float(I(s,r[:,2])); nx,ny=I(s,n[:,0]),I(s,n[:,1]); e=[]
    for g in (-1,1):
        for o in (h+.9,h+4.2): x,y=pt(s,g*o); e.append(z if br[i] else max(gz(x,y,z),z-3.5))
    ok=0<=s<70700; rows.append([s,float(I(s,r[:,0])),float(I(s,r[:,1])),z,nx,ny,h,float(I(s,md)),*e,int(A[i]) if ok else -1,int(B[i]) if ok else -1,int(sch[i]) if ok else -1,0])
np.array(rows,'f4').tofile(OUT+'/line.bin')
# опоры
lab=np.r_[0,np.cumsum(np.diff(sch)!=0)]; main={k:-1 if A[lab==k].mean()>=B[lab==k].mean() else 1 for k in range(lab.max()+1)}; po=[]; alt=1
for s in np.arange(12.5,70700,25):
    i=at(s); c=sch[i]
    if c==3 and not br[i]: continue
    alt=-alt; h=float(I(s,hw)); z=float(I(s,r[:,2])); g=alt if c in (0,4) else main[lab[i]]; q=A[i] if g<0 else B[i]
    if q==0 and not br[i] and c in (1,2): o=B[i] if g<0 else A[i]; (g,q)=(-g,o) if o>0 else (g,q)
    if q==0 and not br[i]: continue
    o=h+(.35 if br[i] else 2.6); x,y=pt(s,g*o); zz=z if br[i] else gz(x,y,z); zz=min(max(zz,z-2.5),z+1.5); tx,ty=I(s,t[:,0]),I(s,t[:,1]); po.append([x,y,zz,np.arctan2(-g*I(s,n[:,1]),-g*I(s,n[:,0])),s,2 if br[i] else 0 if q==2 else 1])
po=np.array(po,'f4'); po.tofile(OUT+'/poles.bin'); print('опор',len(po),np.bincount(po[:,5].astype(int)))
# деревья по квадратам, дома, рельсы
R=r[::8,:2]; T=[]; tl=[]; rng=np.random.default_rng(1)
for i,j in L['near']:
    a=np.load(f'{D}/near/{i}_{j}.npz')['trees']
    q=R[(abs(R[:,0]-i*500-250)<800)&(abs(R[:,1]-j*500-250)<800)]
    if len(a) and len(q): d=np.min(np.hypot(a[:,None,0]-q[None,:,0],a[:,None,1]-q[None,:,1]),1); a=a[(d<420)&(d>17)]
    else: a=a[:0]
    if len(a): tl.append([int(i),int(j),sum(map(len,T)),len(a)]); T.append(np.c_[a[:,:3],rng.uniform(.75,1.35,len(a))*np.where(rng.random(len(a))<.25,1.5,1)])
T=np.concatenate(T).astype('f4'); T.tofile(OUT+'/trees.bin'); H=np.load(D+'/houses.npy').astype('f4'); H=H[:,[0,1,2,3,4,5,6]]; H.tofile(OUT+'/houses.bin')
rl,rs=L['rail'],L['rs']; k=np.arange(0,len(rl),1); rl[k].astype('f4').tofile(OUT+'/rail.bin'); g=np.hypot(*np.diff(rl[:,:2],axis=0).T); print('рельсы шаг',g.mean(),g.max()); rs.astype('f4').tofile(OUT+'/rails.bin')
json.dump(dict(trees=tl,sch=[int(v) for v in sch],L=[int(v) for v in A],R=[int(v) for v in B],br=[int(v) for v in br]),open(OUT+'/obj.json','w')); print('деревьев',len(T),'домов',len(H))
