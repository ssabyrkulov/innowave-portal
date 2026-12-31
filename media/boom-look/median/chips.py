import sys,os,math,urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
O='/tmp/claude-0/s/888223475182/scratchpad/sat/'; os.makedirs(O+'t',exist_ok=True)
os.chdir('/home/user/innowave-portal/media/boom-flyover'); ns={}; exec(open('make_tour.py').read().split('# когда загорается')[0],ns); at,K0,cum=ns['at'],ns['K0'],ns['cum']
R=6371008.8; LO,LA=75.98,42.605; kx=math.radians(1)*R*math.cos(math.radians(LA)); ky=math.radians(1)*R; Z=18; m=2**Z*256
HW=24.; L=50.; st=.1
o=np.arange(-HW,HW,st); s=np.arange(-L/2,L/2,st)
bad=[]
def get(a):
    p=f'{O}t/{Z}_{a[0]}_{a[1]}.jpg'
    try:
        if not os.path.exists(p):
            b=urllib.request.urlopen(urllib.request.Request(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{a[1]}/{a[0]}',headers={'User-Agent':'map-client'}),timeout=20).read(); open(p,'wb').write(b)
        return a,np.asarray(Image.open(p).convert('RGB')).astype(float)
    except Exception as e: bad.append((a,str(e))); return a,np.zeros((256,256,3))
def chip(km):
    c=K0+(km-101)*1000; q=np.array([at(min(max(c+v,0),cum[-1])) for v in (-20,0,20)]); e=(q[:,0]-LO)*kx; n=(q[:,1]-LA)*ky
    ux,uy=e[2]-e[0],n[2]-n[0]; l=math.hypot(ux,uy); ux/=l; uy/=l
    E=e[1]+s[:,None]*ux+uy*o; N=n[1]+s[:,None]*uy-ux*o; lo,la=LO+E/kx,np.radians(LA+N/ky)
    X=(lo+180)/360*m; Y=(1-np.log(np.tan(la)+1/np.cos(la))/math.pi)/2*m
    ks=np.unique(np.stack([X//256,Y//256],-1).reshape(-1,2).astype(int),axis=0); T=dict(map(get,[tuple(k) for k in ks.tolist()]))
    im=np.zeros(X.shape+(3,),np.uint8); xi,yi=X.astype(int),Y.astype(int)
    for k,t in T.items(): w=(xi//256==k[0])&(yi//256==k[1]); im[w]=t[yi[w]%256,xi[w]%256]
    return im[::-1],(LO+e[1]/kx,LA+n[1]/ky)
if __name__=='__main__':
    kms=[float(v) for v in sys.argv[2].split(',')] if ',' in sys.argv[2] else list(np.arange(*map(float,sys.argv[2].split(':'))))
    with ThreadPoolExecutor(12) as ex: C=list(ex.map(chip,kms))
    n=6; r=-(-len(C)//n); W=Image.new('RGB',(n*486,r*526),'black'); d=ImageDraw.Draw(W)
    for i,(im,p) in enumerate(C):
        x,y=i%n*486,i//n*526; W.paste(Image.fromarray(im),(x,y+20)); d.text((x+4,y+4),f'km {kms[i]:g}   {p[1]:.5f},{p[0]:.5f}',fill='white')
        for v in range(-20,21,5): d.line((x+(v+24)*10,y+20,x+(v+24)*10,y+(32 if v%10 else 40)),fill='yellow',width=2)
    W.save(sys.argv[1]); print(len(C),'точек, не скачалось плиток:',len(bad),bad[:2])
