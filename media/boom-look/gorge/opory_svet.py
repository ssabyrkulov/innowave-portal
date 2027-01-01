import numpy as np
# Синтетические КСС (НЕ заводские). C: азимут, 0 = поперёк дороги (к дороге), 90 = вдоль
PHI=36000.
def raw(kind,Cx,g):
    # Cx: угол в плане от направления "поперёк", рад; g: от вертикали, рад
    d=np.degrees(g); sm=lambda x,a,b:1/(1+np.exp((x-a)/b))
    gm,w,bk={'средняя':(62,15,.35),'широкая':(66,13,.35),'узкая':(50,18,.45)}[kind]
    along=np.abs(np.sin(Cx)); front=np.cos(Cx)
    lim=np.where(front>0,1,bk)
    gmax=(38+ (gm-38)*along**1.2)        # максимум: вдоль дороги дальний, поперёк ближний
    peak=1+1.6*along**2
    I=(1+(peak)*np.exp(-((d-gmax)/w)**2)*1.1)*sm(d,gmax+13,3.2)
    return I*lim
def make(kind):
    g=np.radians(np.linspace(.5,89.5,180)); C=np.radians(np.arange(1,360,2)); G,CC=np.meshgrid(g,C)
    F=(raw(kind,CC,G)*np.sin(G)).sum()*np.radians(1.)*np.radians(89/179)*np.radians(2)/np.radians(1.)
    return lambda C_,g_: raw(kind,C_,g_)*PHI/F
def field(I,poles,H,tilt,xs,ys):
    E=np.zeros((len(ys),len(xs)))
    X,Y=np.meshgrid(xs,ys)
    for px,py,s in poles:       # s=+1 светит к +y
        dx=X-px; dy=(Y-py)*s
        # поворот на наклон tilt вверх от горизонта к дороге
        t=np.radians(tilt); z=H; dyr=dy*np.cos(t)-z*np.sin(t)*1.0; zr=z*np.cos(t)+dy*np.sin(t)
        r=np.sqrt(dx**2+dy**2+z**2); g=np.arccos(np.clip(zr/r,-1,1)); C=np.arctan2(dx,dyr)
        E+=np.where(zr>0,I(C,g),0)*(z/r)/r**2
    return E
def scheme(I,name,H,S,med,tilt=10,n=1,lane=3.75,off=2.5,arm=2.0):
    W=2*lane; yc=off-arm        # центр светильника: -yc от кромки
    L=2*W+med
    y1=(np.arange(8)+.5)*W/8; y2=W+med+y1
    poles=[]
    R=range(-6,8)
    if name=='шахматная': per=2*S; poles=[(k*per,-yc,1) for k in R]+[(k*per+S,L+yc,-1) for k in R]
    if name=='одна сторона': per=S; poles=[(k*per,-yc,1) for k in R]
    if name=='напротив': per=S; poles=[(k*per,-yc,1) for k in R]+[(k*per,L+yc,-1) for k in R]
    xs=(np.arange(20)+.5)*per/20
    out=[]
    for y in(y1,y2): 
        E=field(I,poles,H,tilt,xs,y)*n; out.append((E.mean(),E.min()/E.mean()))
    return out
if __name__=='__main__':
    for kind in('узкая','средняя','широкая'):
        I=make(kind); g=np.radians(np.linspace(.5,89.5,180)); C=np.radians(np.arange(1,360,2)); G,CC=np.meshgrid(g,C)
        print('##',kind,'поток',round((I(CC,G)*np.sin(G)).sum()*np.radians(89/179)*np.radians(2)))
        for nm,H,S,t in(('шахматная',12,25,5),('шахматная',12,20,5),('шахматная',10,25,5),('шахматная',15,25,5),('напротив',12,25,5),('одна сторона',12,25,5),('одна сторона',12,25,15),('одна сторона',15,25,5),('одна сторона',15,25,15),('одна сторона',15,20,15)):
            r=scheme(I,nm,H,S,3,t); need=10/min(a for a,b in r)/.7*200   # Вт при MF .7, чтобы ХУДШАЯ половина дала 10 лк
            print(f'{nm:13} H{H} S{S} t{t}: ближ {r[0][0]*.7:5.1f}лк U0 {r[0][1]:.2f} | даль {r[1][0]*.7:5.1f}лк {r[1][1]:.2f} | Вт на светильник для 10 лк {need:.0f} ночь14.5ч {need*14.5:.0f} Вт·ч')
