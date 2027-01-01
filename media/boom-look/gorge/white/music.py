# спокойная подложка: аккорды, мягкий бас, редкие ноты, шорох на быстрых пролётах. Всё синтез.
import numpy as np, wave, sys
sr=44100; D=193.; n=int(sr*D); Y=np.zeros((n,2)); rng=np.random.default_rng(3); hz=lambda m:440*2**((m-69)/12)
def add(x,t,g,p=0):
    i=int(t*sr); m=min(len(x),n-i)
    if m>0: Y[i:i+m,0]+=x[:m]*g*np.sqrt(.5-p/2); Y[i:i+m,1]+=x[:m]*g*np.sqrt(.5+p/2)
CH=[(50,57,62,66,69),(47,54,62,66,71),(43,50,59,62,69),(45,52,57,64,71)]; B=8.
for k in range(int(D/B)+1):
    c=CH[k%4]; t=np.arange(int(sr*(B+3)))/sr; e=np.minimum(t/2.5,1)*np.clip((B+3-t)/3,0,1)
    for j,m in enumerate(c):
        for d in (-.05,.05): w=2*np.pi*hz(m+d)*t; add((np.sin(w)+.25*np.sin(2*w)*np.exp(-t/4)+.08*np.sin(3*w))*e,k*B,.045,(j-2)*.3+d*4)
    for b in range(4): u=np.arange(int(sr*1.8))/sr; add(np.sin(2*np.pi*hz(c[0]-12)*u)*np.exp(-u*1.6)*np.minimum(u/.01,1),k*B+b*2,.11)
    for b in range(8):
        if rng.random()<.72: u=np.arange(int(sr*2.2))/sr; m=c[rng.integers(1,5)]+12; x=(np.sin(2*np.pi*hz(m)*u)+.3*np.sin(4*np.pi*hz(m)*u)*np.exp(-u*6))*np.exp(-u*2.6)*np.minimum(u/.006,1); q=rng.uniform(-.6,.6); add(x,k*B+b,.05,q); add(x,k*B+b+.375,.02,-q); add(x,k*B+b+.75,.01,q)
for a,b in ((8,14),(40,48),(81,86),(125.5,138),(149.5,163),(174.5,181)):
    m=int((b-a)*sr); x=rng.normal(size=m); X=np.fft.rfft(x); f=np.fft.rfftfreq(m,1/sr); X*=1/(1+(f/420)**2)*(f>50); x=np.fft.irfft(X,m); x/=np.abs(x).max(); add(x*np.sin(np.linspace(0,np.pi,m))**2,a,.16)
Y/=np.abs(Y).max()/.55; e=np.ones(n); q=int(3*sr); e[:q]=np.linspace(0,1,q); e[-q:]=np.linspace(1,0,q); Y*=e[:,None]
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((Y*32767).astype('<i2').tobytes())
