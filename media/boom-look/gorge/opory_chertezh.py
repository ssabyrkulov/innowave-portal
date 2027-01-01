"""Чертёж трёх типов опор в масштабе. python3 opory_chertezh.py <папка>"""
import sys,math
from PIL import Image,ImageDraw,ImageFont
W,H=2400,1500; im=Image.new('RGB',(W,H),'#ffffff'); d=ImageDraw.Draw(im)
F=lambda s,b=0:ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{'SemiBold' if b else 'Regular'}.otf",s)
K='#1b2733';G='#5d6b78';BL='#2f6fb3'
d.text((70,50),'Какие опоры нужны',font=F(56,1),fill=K); d.text((70,122),'Предварительный расчёт: ветер 0,60 кПа с порывами, панели 500 Вт, сталь С345. Высота в масштабе, толщина ствола увеличена в 2 раза.',font=F(26),fill=G)
gy=1060; m=47
def arr(x,y0,y1,t):
    d.line((x,y0,x,y1),fill=BL,width=3)
    for y,s in((y0,1),(y1,-1)): d.polygon([(x,y),(x-7,y+16*s),(x+7,y+16*s)],fill=BL)
    d.text((x-14,(y0+y1)/2),t,font=F(28,1),fill=BL,anchor='rm')
def pole(cx,h,Db,Dt,sets,title,sub,rows):
    top=gy-h*m; b,t=Db/1000*m,Dt/1000*m
    L={12:2.7,15:3.5 if sets==2 else 3.0}[h]; d.rectangle((cx-.4*m,gy,cx+.4*m,gy+min(L,3.5)*m*.55),fill='#c9d0d6')
    d.polygon([(cx-b,gy-6),(cx+b,gy-6),(cx+t,top),(cx-t,top)],fill='#8a98a5'); d.rectangle((cx-b-12,gy-10,cx+b+12,gy),fill=K)
    def panel(y):
        a=math.radians(35); l=.95*m*1.0; 
        x0,y0,x1,y1=cx-l*math.cos(a),y+l*math.sin(a),cx+l*math.cos(a),y-l*math.sin(a); d.line((x0,y0,x1,y1),fill='#16324f',width=13); d.line((cx,y,cx,y+22),fill='#8a98a5',width=10)
    panel(top-20); 
    if sets==2: panel(top+1.75*m)
    for s in range(sets):
        y=top+(1.0 if sets==1 else 3.0+s*.9)*m; d.line((cx,y+14,cx+1.55*m,y-4),fill='#8a98a5',width=8); d.line((cx+1.3*m,y-3,cx+2.4*m,y-12),fill='#e0a320',width=13)
    arr(cx-150,top,gy,f'{h} м')
    d.text((cx,188),title,font=F(34,1),fill=K,anchor='ma'); d.text((cx,232),sub,font=F(25),fill=G,anchor='ma')
    for k,(a,v) in enumerate(rows): y=1180+k*42; d.text((cx-330,y),a,font=F(25),fill=G); d.text((cx+330,y),v,font=F(25,1),fill=K,anchor='ra')
d.line((60,gy,W-60,gy),fill='#b9c2ca',width=3)
pole(440,12,340,140,1,'А. 12 м, один комплект','Место с двух сторон, шахматно',[('Ствол','Ø340 → Ø140, стенка 5 мм'),('Масса ствола','≈ 350 кг'),('Фланец без рёбер','от 30 мм'),('Анкерные болты','8 × М30'),('Момент внизу','≈ 104 кН·м'),('Свая Ø0,8 м в гравии','от 2,7 м')])
pole(1200,15,430,140,1,'Б. 15 м, один комплект','Для сравнения: зимой может не хватить энергии',[('Ствол','Ø430 → Ø140, стенка 5 мм'),('Масса ствола','≈ 520 кг'),('Фланец без рёбер','от 25 мм'),('Анкерные болты','12 × М30'),('Момент внизу','≈ 152 кН·м'),('Свая Ø0,8 м в гравии','от 3,0 м')])
pole(1960,15,470,180,2,'В. 15 м, два комплекта','Место только с одной стороны',[('Ствол','Ø470 → Ø180, стенка 6 мм'),('Масса ствола','≈ 710 кг'),('Фланец без рёбер','от 35 мм'),('Анкерные болты','12 × М36'),('Момент внизу','≈ 265 кН·м'),('Свая Ø0,8 м в гравии','от 3,5 м')])
d.text((70,1450),'Для выбора решения, не для заказа. Нужны данные завода, геология и проверка проектировщика с лицензией. Расположение панелей на опоре В условное.',font=F(23),fill='#b23b2e')
im.save(sys.argv[1]+'/tipy-opor.png')
