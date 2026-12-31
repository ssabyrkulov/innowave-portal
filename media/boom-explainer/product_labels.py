from PIL import Image, ImageDraw, ImageFont
import json, math
F=lambda s,b='SemiBold':ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{b}.otf',s)
INK,AM=(28,31,36),(224,134,20)
def title(d,t,s,x=80,y=690,dark=False):
    b1,b2=d.textbbox((x+28,y),t,font=F(54,'Bold')),d.textbbox((x+28,y+74),s,font=F(28,'Medium')); w=max(b1[2],b2[2])
    if not dark: d.rounded_rectangle((x-20,y-18,w+28,b2[3]+20),18,fill=(250,249,246))
    c=(255,255,255) if dark else INK; d.rectangle((x,y+4,x+7,b2[3]+2),fill=AM); d.text((x+28,y),t,font=F(54,'Bold'),fill=c); d.text((x+28,y+74),s,font=F(28,'Medium'),fill=c)
def pill(d,x,y,t,p=None):
    f=F(26); b=d.textbbox((x,y),t,font=f)
    if p: e=(b[0]-16 if p[0]<b[0] else b[2]+16,(b[1]+b[3])/2); d.line((*p,*e),fill=(70,74,80),width=2); d.ellipse((p[0]-6,p[1]-6,p[0]+6,p[1]+6),fill=AM,outline='white',width=2)
    d.rounded_rectangle((b[0]-18,b[1]-12,b[2]+18,b[3]+12),26,fill='white'); d.text((x,y),t,font=f,fill=INK)
def op(n): im=Image.open(f'G_{n}.png').convert('RGB'); P=json.load(open(f'G_{n}.json')); return im,ImageDraw.Draw(im),lambda k:(P[k][0]*1600,(1-P[k][1])*900)
def save(im,i): im.save(f'P{i}.jpg',quality=92)
im,d,p0=op('build'); bg=im.getpixel((5,5)); im2=Image.new('RGB',im.size,bg); im2.paste(im,(170,0)); im=im2; d=ImageDraw.Draw(im); p=lambda k:(p0(k)[0]+170,p0(k)[1]); [pill(d,1250,y,t,p(k) if k!='lamp' else (1172,640)) for k,y,t in (('panel',120,'4 солнечные панели'),('bat',215,'4 блока аккумулятора'),('fac',375,'Крепления завода'),('beam',500,'Поворотная балка'),('lamp',620,'2 светильника'))]; title(d,'Одна опора','Своя электростанция, свой запас, свой свет',x=60,y=735); save(im,1)
im,d,p=op('layers'); [pill(d,1340,y,t,p(k)) for k,y,t in (('glass',90,'Стекло'),('cells',200,'48 полуячеек'),('back',310,'Задняя стенка'),('frame',470,'Рама'))]; title(d,'400 Вт','две такие панели на каждый светильник',y=715); save(im,2)
im,d,p=op('plug'); title(d,'Один щелчок','позолоченные контакты, защита от замыкания'); save(im,3)
im,d,p=op('xray'); A,B=p('A'),p('B'); pill(d,A[0]-240,A[1]+20,'Блок A'); pill(d,B[0]+140,B[1]+20,'Блок B'); title(d,'2 560 Вт·ч','два блока вместе: около 3 ночей без солнца',x=60,y=330); save(im,4)
im,d,p=op('swap'); a,b=p('from'),p('to'); n=9
for i in range(n): t=i/n; d.line((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[0]+(b[0]-a[0])*(t+.55/n),a[1]+(b[1]-a[1])*(t+.55/n)),fill=AM,width=6)
pill(d,1290,640,'Снимаем один блок'); title(d,'Меняем только блок','панель и светильник остаются на месте',x=60,y=40); save(im,5)
im,d,p=op('final'); title(d,'Свет всю ночь','от солнца, 71 километр Боомского ущелья',x=800,y=60,dark=True); save(im,6)
W=Image.new('RGB',(1610,1374),'white'); [W.paste(Image.open(f'P{i+1}.jpg').resize((800,450)),(i%2*810,i//2*462)) for i in range(6)]; W.save('Pall.jpg',quality=92)
