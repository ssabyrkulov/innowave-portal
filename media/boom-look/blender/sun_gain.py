# относительная выработка: прямое солнце + рассеянный свет, доля рассеянного 45 % зимой, 38 % за год; широта 42,47; горы не учтены
import numpy as np
R=np.radians; la=R(42.47)
def day(n,tilt,az,kd,track=0):
    de=R(23.45)*np.sin(2*np.pi*(284+n)/365); h=R(np.arange(-120,120,1.)); sz=np.sin(la)*np.sin(de)+np.cos(la)*np.cos(de)*np.cos(h); up=sz>.03
    S=np.stack([-np.cos(de)*np.sin(h),np.cos(la)*np.sin(de)-np.sin(la)*np.cos(de)*np.cos(h),sz]); am=1/np.maximum(sz,.05); dn=np.where(up,.75**(am**.68),0); b=(dn*sz).sum(); dn=dn*(1-kd)
    t,a=R(tilt),R(180+az); N=np.array([np.sin(t)*np.sin(a),np.sin(t)*np.cos(a),np.cos(t)]); c=np.maximum(N@S,0) if not track else np.ones(len(h))
    return (dn*c).sum()+kd*b*(1+np.cos(t))/2+.2*b*(1-np.cos(t))/2
dec=lambda t,a,k=0: day(349,t,a,.45,k); yr=lambda t,a,k=0: sum(day(n,t,a,.38,k) for n in range(15,365,30))
d0,y0=dec(18,0),yr(18,0); print('100% = 18° на юг. декабрь | год')
for t in (18,35,45,55,65): print(t,[(a,round(100*dec(t,a)/d0),round(100*yr(t,a)/y0)) for a in (0,15,30,45,60,90,180)])
print('трекер',round(100*dec(0,0,1)/d0),round(100*yr(0,0,1)/y0))
