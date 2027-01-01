import numpy as np; from scipy import ndimage as ndi
R=np.load('fit.npy'); PL=np.load('pl.npy'); fine=np.arange(-13,13.001,.05); N=len(PL)
rd=PL-ndi.uniform_filter1d(PL,45,axis=1,mode='nearest'); rd=ndi.gaussian_filter1d(rd,2,axis=1); rd/=np.abs(rd[:,60:-60]).mean(1,keepdims=True); rd=np.clip(rd,-2.5,3)
LW=np.array([3.5,3.6,3.7,3.8]); MM=np.arange(.8,3.65,.1); CC=np.arange(-4.5,4.51,.1)
S=np.full((N,len(CC),len(MM)),-99.); LA=np.zeros(S.shape,np.int8); c=CC[:,None]; h=MM/2
for i in range(N):
    g=lambda x: np.interp(x,fine,rd[i],left=-1,right=-1)
    for k,lw in enumerate(LW):
        inn=g(c-h)+g(c+h); w=np.where(MM<1.5,.55,1.15); bar=np.where(MM>=1.5,.5*np.abs(g(c+0*h)),0)
        s=w*inn+bar+.6*(g(c-h-lw)+g(c+h+lw))+1.1*(g(c-h-2*lw)+g(c+h+2*lw))-.6*(g(c-h-lw/2)+g(c+h+lw/2)+g(c-h-1.5*lw)+g(c+h+1.5*lw))
        b=s>S[i]; S[i][b]=s[b]; LA[i][b]=k
# динамика по дороге: разделитель меняется плавно, редкие скачки возможны; центр свободнее
def sm(J):   # максимум J(c',m') - штраф
    a=J.copy()
    for ax,p,n in((0,.5,45),(1,.9,30)):
        for d in(1,-1):
            for _ in range(n if ax==0 else n): a=np.maximum(a,np.roll(a,d,ax)-p*(1 if ax else 1))if False else a
            # последовательная линейная диффузия
            r=range(1,a.shape[ax]) if d==1 else range(a.shape[ax]-2,-1,-1)
            for q in r:
                if ax==0: a[q]=np.maximum(a[q],a[q-d]-p)
                else: a[:,q]=np.maximum(a[:,q],a[:,q-d]-p)
    return np.maximum(a,J.max()-7)
F=np.zeros_like(S); B=np.zeros_like(S); F[0]=S[0]
for i in range(1,N): F[i]=S[i]+sm(F[i-1])
B[-1]=S[-1]
for i in range(N-2,-1,-1): B[i]=S[i]+sm(B[i+1])
T=F+B-S; out=[]
for i in range(N):
    a,b=np.unravel_index(T[i].argmax(),T[i].shape); mm=T[i].max(0); ok=MM[mm>mm.max()-2.5]; out.append((R[i,0],S[i,a,b],CC[a],LW[LA[i,a,b]],MM[b],ok.min(),ok.max()))
out=np.array(out); np.save('median.npy',out); np.save('fit.npy',out[:,:5])
for km in range(101,172):
    q=out[(out[:,0]>=(km-101)*1000)&(out[:,0]<(km-100)*1000)]; print(km,'сила',np.median(q[:,1]).round(1),'полоса',np.median(q[:,3]).round(2),'разд',np.percentile(q[:,4],[10,50,90]).round(1),'край-край',np.median(q[:,4]+4*q[:,3]).round(1),end=' | ' if km%2 else '\n')
