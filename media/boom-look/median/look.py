import sys,json,importlib.util
O='/tmp/claude-0/s/888223475182/scratchpad/sat/'; sys.argv=['x']
sp=importlib.util.spec_from_file_location('chips',O+'chips.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
import numpy as np
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
R=[r for r in json.load(open(O+'meas.json')) if (r['w']>=3.5 or r['sc']<=3 or r['km']<105.6) and r['km']<169]
print(len(R)); ims=list(ThreadPoolExecutor(3).map(lambda r:c.chip(r['km'])[0],R))
N=33
for s in range(0,len(R),N):
    W=Image.new('RGB',(11*230,3*300)); d=ImageDraw.Draw(W)
    for n,(r,im) in enumerate(zip(R[s:s+N],ims[s:s+N])):
        x,y=n%11*230,n//11*300; A=Image.fromarray(im[180:320,110:370]).resize((226,270)); W.paste(A,(x,y+20)); d.text((x+3,y+4),f"{r['km']:g}  auto {r['w']:.1f}",fill='white'); k=226/26
        d.rectangle((x+113-2*k,y+262,x+113+2*k,y+268),fill='red'); [d.line((x+113+v*k,y+20,x+113+v*k,y+26),fill='yellow') for v in range(-12,13)]
    W.save(O+f'l{s//N}.png')
