from PIL import Image,ImageDraw,ImageFont
import json
F=lambda s,b='SemiBold':ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{b}.otf',s)
INK,AM,RED=(28,31,36),(224,134,20),(205,45,40)
def title(d,t,s,x,y):
    b1,b2=d.textbbox((x+28,y),t,font=F(48,'Bold')),d.textbbox((x+28,y+66),s,font=F(26,'Medium')); d.rounded_rectangle((x-20,y-18,max(b1[2],b2[2])+28,b2[3]+20),18,fill=(250,249,246)); d.rectangle((x,y+4,x+7,b2[3]+2),fill=AM); d.text((x+28,y),t,font=F(48,'Bold'),fill=INK); d.text((x+28,y+66),s,font=F(26,'Medium'),fill=INK)
def pill(d,x,y,t,p=None,c=INK):
    f=F(24); b=d.textbbox((x,y),t,font=f)
    if p: e=((b[0]-16 if p[0]<b[0] else b[2]+16) if not b[0]<p[0]<b[2] else p[0],(b[1]+b[3])/2 if not b[0]<p[0]<b[2] else (b[3]+10 if p[1]>b[3] else b[1]-10)); d.line((*p,*e),fill=(70,74,80),width=2); d.ellipse((p[0]-6,p[1]-6,p[0]+6,p[1]+6),fill=AM,outline='white',width=2)
    d.rounded_rectangle((b[0]-16,b[1]-11,b[2]+16,b[3]+11),24,fill='white'); d.text((x,y),t,font=f,fill=c)
def op(n): im=Image.open(f'vb_{n}.png').convert('RGB'); P=json.load(open(f'vb_{n}.json')); return im,ImageDraw.Draw(im),lambda k:(P[k][0]*1600,(1-P[k][1])*900)
def dim(d,a,b,t,dy=36,c=INK):
    (x1,y1),(x2,y2)=a,b; y1+=dy; y2+=dy; d.line((x1,y1,x2,y2),fill=c,width=4); [d.line((x,y-10,x,y+10),fill=c,width=4) for x,y in((x1,y1),(x2,y2))]; f=F(24,'Bold'); w=d.textlength(t,font=f); mx,my=(x1+x2)/2,(y1+y2)/2; d.text((mx-w/2,my+12),t,font=f,fill=c)
def dims(d,p,mid=True):
    dim(d,p('cl'),p('ml'),'6,75 м'); dim(d,p('mr'),p('cr'),'6,75 м')
    a,b=p('ml'),p('mr'); 
    if mid: dim(d,a,b,'3 м',36,RED)
im,d,p=op('A'); title(d,'1. По центру','опора внутри ограждения',1060,40); dims(d,p,False); a,b=p('ml'),p('mr'); d.line((a[0],a[1]+36,b[0],b[1]+36),fill=RED,width=4); [d.line((x,y+26,x,y+46),fill=RED,width=4) for x,y in(a,b)]
pill(d,500,745,'полоса 3 м',(a[0],a[1]+38),RED); pill(d,900,765,'Узкий глубокий фундамент',p('fA')); pill(d,1080,250,'Опора внутри бетона',p('bar')); d.rounded_rectangle((12,858,752,896),10,fill=(250,249,246)); d.text((24,866),'Схема. Размеры дороги по спутнику, расчёта фундамента и света ещё нет',font=F(19,'Medium'),fill=(60,64,70)); im.save('V1.jpg',quality=92)
im,d,p=op('B'); title(d,'2. Один ряд сбоку','центр дороги не трогаем',50,40); dims(d,p); pill(d,700,150,'Длинный кронштейн',p('arm')); pill(d,150,330,'Здесь света меньше',p('farl')); pill(d,1215,795,'Обычный фундамент',p('fB')); d.rounded_rectangle((12,858,752,896),10,fill=(250,249,246)); d.text((24,866),'Схема. Размеры дороги по спутнику, расчёта фундамента и света ещё нет',font=F(19,'Medium'),fill=(60,64,70)); im.save('V2.jpg',quality=92)
im,d,p=op('C'); title(d,'3. Смешанно','где как позволяет ширина',50,40); print({k:p(k) for k in('wid','nar','m1','s1')}); pill(d,170,425,'Полоса 3 м: опоры по центру',p('m1')); pill(d,1080,300,'Полоса 2 м: опоры сбоку',p('s1')); d.rounded_rectangle((12,858,752,896),10,fill=(250,249,246)); d.text((24,866),'Схема. Размеры дороги по спутнику, расчёта фундамента и света ещё нет',font=F(19,'Medium'),fill=(60,64,70)); im.save('V3.jpg',quality=92)
W=Image.new('RGB',(1000,1706),'white'); [W.paste(Image.open(f'V{i}.jpg').resize((1000,562)),(0,(i-1)*572)) for i in(1,2,3)]; W.save('Vall.jpg',quality=92)
