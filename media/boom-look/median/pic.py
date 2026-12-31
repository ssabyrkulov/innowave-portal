import sys,importlib.util
O='/tmp/claude-0/s/888223475182/scratchpad/sat/'; sys.argv=['x']
sp=importlib.util.spec_from_file_location('chips',O+'chips.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
import json
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b='SemiBold':ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{b}.otf',s)
M={round(r['km'],2):r for r in json.load(open(O+'meas.json'))}
W=Image.new('RGB',(1600,1190),(250,249,246)); d=ImageDraw.Draw(W); d.rectangle((40,34,47,120),fill=(224,134,20)); d.text((66,28),'Полоса по центру дороги уже 4 метров',font=F(46,'Bold'),fill=(28,31,36)); d.text((66,88),'Вид сверху, снимок Esri. Красная мерка = 4 м. Точность около ±0,5 м',font=F(26,'Medium'),fill=(28,31,36))
for n,km in enumerate((106.25,111.25,124.75,149.25,161.25,165.25)):
    r=M[km]; im=c.chip(km)[0]; m=(r['a']+r['b']+1)//2; m=min(max(m,110),370); A=Image.fromarray(im[170:330,m-110:m+110]).resize((500,364),Image.BICUBIC); x,y=40+n%3*510,150+n//3*510; W.paste(A,(x,y)); k=500/22
    d.line((x+250-2*k,y+190,x+250+2*k,y+190),fill=(230,30,30),width=7); [d.line((x+250+v*k,y+176,x+250+v*k,y+204),fill=(230,30,30),width=5) for v in(-2,2)]
    d.text((x,y+374),f"км {km:.2f}".replace('.',','),font=F(26,'Medium'),fill=(90,94,100)); d.text((x,y+406),f"около {r['w']:.1f} м".replace('.',','),font=F(38,'Bold'),fill=(28,31,36))
d.text((40,1155),'Снимок: Esri World Imagery. Замер по снимку, не геодезия.',font=F(20,'Medium'),fill=(120,124,130)); W.save(O+'polosa.jpg',quality=92)
