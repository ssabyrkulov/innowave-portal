import sys
from docx import Document
from docx.shared import Pt,Cm
D=Document(); D.styles['Normal'].font.name='Calibri'; D.styles['Normal'].font.size=Pt(10.5)
for s in D.sections: s.left_margin=s.right_margin=Cm(2); s.top_margin=s.bottom_margin=Cm(1.8)
def part(h,intro,cols,rows,end):
    D.add_heading(h,1); [D.add_paragraph(x) for x in intro]
    t=D.add_table(rows=1,cols=3); t.style='Light Grid Accent 1'; t.autofit=False
    for c,x in zip(t.rows[0].cells,cols): c.text=x
    for k,(a,b) in enumerate(rows,1):
        for c,x in zip(t.add_row().cells,(str(k),a,b)): c.text=x
    for r in t.rows:
        for c,w in zip(r.cells,(1,9.3,6.7)): c.width=Cm(w)
    for c,w in zip(t.columns,(1,9.3,6.7)): c.width=Cm(w)
    D.add_paragraph(); [D.add_paragraph(x) for x in end]
part('Request for technical data: BCT-SESM-1.0',['Project: solar street lighting for a 71 km four-lane mountain road, Kyrgyzstan. Poles 12 m and 15 m. The data below is needed for the lighting and pole strength calculations.'],('No.','Please send','Why we need it'),[
('IES or LDT photometric file for each available lens type','Lighting level, uniformity, glare, pole spacing'),
('Measured luminous flux and power at 100, 50 and 30 % output','Winter energy balance'),
('Colour temperature (K) and CRI, available options','Road lighting requirements'),
('IP rating test reports: lamp, battery box, controller, connector','Protection from dust and water'),
('Wind test report or the maximum allowed wind speed for the lamp, panels and bracket','Design wind pressure 0.60 kPa before gusts'),
('Weights: each panel, each battery, battery box, panel bracket, lamp','Pole and foundation'),
('Drawing of the panel bracket: profile sizes, steel grade, bolts, pole top diameter it fits, adjustable tilt range','Top joint strength. Our preliminary design moment at the joint is about 5.5 kN·m'),
('500 W panel option: dimensions, weight, compatibility with the same bracket and controller','December energy'),
('Can one pole carry two complete sets (4 panels, 4 batteries, 2 lamps)? Please send a bracket drawing','15 m poles on one side of the road'),
('Battery: usable capacity at −16 °C, charging limits below 0 °C, heating, cycle life','Winter operation'),
('LED lifetime: the data sheet gives different figures in the table and in the LED description. Which one is correct? LM-80 / TM-21 report if available','Service life'),
('Dimming schedule settings: can it run 9 h at 100 % and then 5.5 h at 50 %?','Winter energy balance'),
('Lamp arm: length, tube size, allowed tilt','Lighting and strength'),
('Night test you sent us (photo and 10 s video, yard seen from above): the lux readings with a plan of the points, lamp height, tilt angle, lamp model, output in % or W, battery or mains supply, test date','To check our lighting calculation against a real test')],['Please also confirm the lead time for these documents.'])
D.add_page_break()
part('Перевод для нас: запрос данных по BCT-SESM-1.0',['Проект: автономное освещение четырёхполосной горной дороги, 71 км, Кыргызстан. Опоры 12 и 15 м.'],('№','Что прислать','Зачем'),[
('Файл IES или LDT для каждого варианта линз','Освещённость, равномерность, ослепление, шаг опор'),('Измеренный поток и мощность при 100, 50 и 30 %','Хватит ли энергии зимой'),('Оттенок света (К), цветопередача, варианты','Требования к дорожному свету'),('Протоколы IP: светильник, батарейный бокс, контроллер, разъём','Защита от пыли и воды'),('Испытание на ветер или предельная скорость ветра','Расчётное давление 0,60 кПа без порывов'),('Массы: панель, батарея, бокс, рама, светильник','Ствол и фундамент'),('Чертёж рамы панелей: профили, сталь, болты, посадочный диаметр, наклон','Верхний узел, у нас около 5,5 кН·м'),('Вариант панели 500 Вт: размеры, масса, подходит ли к раме и контроллеру','Энергия в декабре'),('Можно ли на одну опору поставить два комплекта, чертёж рамы','Опоры 15 м с одной стороны'),('Батарея: ёмкость при −16 °C, заряд ниже нуля, подогрев, число циклов','Работа зимой'),('Срок службы диодов: в паспорте разные цифры в таблице и в описании диодов, какая верна','Срок службы'),('Можно ли настроить 9 ч на 100 % и 5,5 ч на 50 %','Энергия зимой'),('Кронштейн светильника: длина, труба, наклон','Свет и прочность'),('Ночной тест во дворе (фото и видео 10 с): замеры в люксах со схемой точек, высота, наклон, модель, мощность в % или Вт, от батареи или сети, дата','Сверить наш расчёт света с реальным тестом')],['Просим сообщить срок, когда пришлют документы.'])
D.save(sys.argv[1]+'/zapros-na-zavod.docx')
