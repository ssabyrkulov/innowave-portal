# Запрос документов на завод: EN + 中文 для отправки, RU для нас
import sys
from docx import Document
from docx.shared import Pt,Cm
from docx.oxml.ns import qn
def new():
    D=Document(); st=D.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(10); st.element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft YaHei'); st.paragraph_format.space_after=Pt(4)
    for s in D.sections: s.left_margin=s.right_margin=Cm(1.8); s.top_margin=s.bottom_margin=Cm(1.6)
    return D
D=new()
# (EN, 中文, RU, что есть у нас)
DOCS=[
('Installation and user manual, wiring diagram, remote control instructions with all lighting modes','安装及使用说明书、接线图、遥控器说明（含全部照明模式）','Инструкция по монтажу и работе, схема подключения, описание пульта и всех режимов','нет'),
('Full specification for each version: 1 panel + 1 battery (as in Dongguan Town, Rizhao), 2 panels + 2 batteries, 3 or 4 panels if available','各配置完整规格书：1板1电池（如日照市东莞镇项目）、2板2电池，如有3板或4板请一并提供','Полные характеристики каждой версии: 1 панель и 1 батарея, 2 и 2, 3 или 4 панели','паспорт без подробностей'),
('IES or LDT photometric files for each lens, with the LM-79 test report','每种透镜的IES或LDT配光文件及LM-79检测报告','Файлы света IES или LDT по каждой линзе и протокол LM-79','нет'),
('LED lifetime: LM-80 / TM-21 report. The data sheet states both 100,000 and 10,000 hours','LED寿命：LM-80/TM-21报告。规格书中同时写有100,000小时和10,000小时，请确认','Срок службы диодов, протокол LM-80/TM-21','в паспорте 100 000 и 10 000 ч'),
('IP and IK test reports: lamp, battery box, controller, connectors','灯具、电池箱、控制器、接头的IP及IK检测报告','Протоколы защиты от воды, пыли и ударов (IP, IK)','нет'),
('CE and RoHS certificates with test reports that name BCT-SESM-1.0. EAEU declarations, if you have them','注明BCT-SESM-1.0型号的CE、RoHS证书及检测报告；如有欧亚经济联盟（EAEU）合格声明请提供','Сертификаты CE и RoHS именно на эту модель, декларации ЕАЭС, если есть','только слова на сайте'),
('Solar panel: data sheet, dimensions, IEC 61215 / 61730 certificate','太阳能板：规格书、尺寸、IEC 61215/61730证书','Панель: характеристики, размеры, сертификат','размеры из паспорта'),
('Battery: data sheet, IEC 62619, UN38.3, MSDS, cycle life, capacity at −16 °C, charging limits below 0 °C','电池：规格书、IEC 62619、UN38.3、MSDS、循环寿命、−16℃时容量、0℃以下充电限制','Батарея: характеристики, сертификаты, число циклов, работа и зарядка в мороз','только 24 В, 100 А·ч'),
('Controller: data sheet, type (MPPT or PWM), maximum panel power, low temperature protection','控制器：规格书、类型（MPPT或PWM）、最大光伏功率、低温保护','Контроллер: тип, сколько панелей тянет, защита в мороз','нет'),
('Drawings (PDF and DWG or STEP): panel bracket, pole sleeve with inner diameter and insertion depth, lamp arm connection (65 mm?), tilt range, steel grade, bolts','图纸（PDF及DWG或STEP）：电池板支架、灯杆套筒内径及插入深度、灯臂接口（是否65 mm？）、倾角范围、钢材牌号、螺栓','Чертежи: рама, стакан на опору (внутренний диаметр и глубина), труба светильника, наклон, сталь, болты','нет'),
('Wind load calculation or test report, maximum allowed wind speed for the lamp, panels and bracket','抗风计算书或检测报告，灯具、电池板及支架允许最大风速','Расчёт или испытание на ветер','нет'),
('Weight of each part: lamp, panel, battery with box, bracket. Packing list','各部件重量：灯具、电池板、电池及电池箱、支架；装箱单','Вес каждой части, упаковочный лист','нет'),
('Warranty terms, separately for lamp, panel, battery and controller','质保条款：请分别列出灯具、电池板、电池、控制器','Условия гарантии отдельно на каждую часть','на сайте «10 лет»'),
('Dongguan Town (Rizhao) project: pole height and spacing, drawings, lighting settings in winter, lux measurements, acceptance document','日照市东莞镇项目：灯杆高度、间距、图纸、冬季照明设置、照度实测值、验收文件','Проект в Дунгуане: высота, шаг, чертежи, зимний режим, люксы, акт приёмки','3 фото'),
('Night test in the yard that you sent us (photo and 10 s video): lux readings with a plan of points, height, tilt, output in W, battery or mains, date','贵方发来的院内夜间测试（照片及10秒视频）：照度数据及测点图、高度、倾角、实际功率、电池或市电供电、日期','Ночной тест во дворе: люксы со схемой, высота, наклон, мощность, питание, дата','фото и видео'),
]
Q=[
('Can one 12 m pole carry 3 panels of 200 W and 3 batteries with one lamp? Will the controller accept it?','一根12 m灯杆能否安装3块200 W电池板、3块电池配1盏灯？控制器是否支持？','Можно ли на опору 12 м три панели и три батареи с одним светильником'),
('Can one 15 m pole carry 4 panels, 4 batteries and 2 lamps?','一根15 m灯杆能否安装4块电池板、4块电池和2盏灯？','Можно ли на опору 15 м четыре панели, четыре батареи и два светильника'),
('Is a 250 W panel (500 W for two) available for the same bracket?','同一支架是否可选250 W电池板（两块共500 W）？','Есть ли панели по 250 Вт на ту же раму'),
('Measured power and luminous flux at 100, 50 and 30 % output','100%、50%、30%输出时的实测功率和光通量','Мощность и световой поток при 100, 50 и 30 %'),
('Can the lamp run 9 h at a set level and then 5.5 h at half of it? Does it dim by itself when the battery is low?','能否设定9小时按设定亮度、之后5.5小时减半？电量低时能否自动降低亮度？','Можно ли 9 часов на заданной яркости и 5,5 часа на половине, убавляет ли сам при слабой батарее'),
('How can we set about 2,600 lamps at once: group remote control, factory preset or remote monitoring?','约2,600盏灯如何统一设置：群控遥控器、出厂预设还是远程监控？','Как настроить сразу около 2 600 светильников'),
('Colour temperature and CRI options. Glare data (TI or G class)','色温及显色指数选项；眩光数据（TI或G等级）','Цвет света, цветопередача, ослепление'),
('What stops the panel from turning on the pole in strong wind: only the clamp screws, or also a through bolt?','强风时如何防止电池板绕灯杆转动：仅靠紧定螺栓，还是另有贯穿螺栓？','Что не даёт панели провернуться на ветру'),
]
def table(cols,rows,w):
    t=D.add_table(rows=1,cols=len(cols)); t.style='Light Grid Accent 1'; t.autofit=False
    for c,x in zip(t.rows[0].cells,cols): c.text=x
    for k,r in enumerate(rows,1):
        for c,x in zip(t.add_row().cells,(str(k),)+tuple(r)): c.text=x
    for r in t.rows:
        for c,x in zip(r.cells,w): c.width=Cm(x)
        for c in r.cells:
            for p in c.paragraphs: p.paragraph_format.space_after=Pt(1)
        pr=r._tr.get_or_add_trPr(); e=pr.makeelement(qn('w:cantSplit'),{}); pr.append(e)
    for c,x in zip(t.columns,w): c.width=Cm(x)
    D.add_paragraph()
D.add_heading('BCT-SESM-1.0: request for documents / 技术文件需求清单',1)
D.add_paragraph('Project: solar lighting for a 71 km four-lane mountain road in Kyrgyzstan, poles 12 m and 15 m, about 2,600 poles (preliminary). Please send the files you already have first, and the rest later with a date.')
D.add_paragraph('项目：吉尔吉斯斯坦71公里四车道山区公路太阳能照明，灯杆12 m和15 m，约2,600根（初步估算）。请先发送现有文件，其余文件请告知提供日期。')
D.add_heading('1. Documents / 文件',2); table(('No.','Document','文件'),[(a,b) for a,b,_,_ in DOCS],(1,8.9,7.5))
D.add_heading('2. Questions / 问题',2); table(('No.','Question','问题'),[(a,b) for a,b,_ in Q],(1,8.9,7.5))
D.save(sys.argv[1]+'/zapros-na-zavod.docx'); D=new()
D.add_heading('Для нас: что просим и что уже есть',1)
D.add_paragraph('Перевод запроса zapros-na-zavod.docx, номера совпадают. Заводу этот файл не отправляем.')
D.add_heading('Документы',2); table(('№','Документ','Что есть у нас'),[(c,d) for _,_,c,d in DOCS],(1,11.4,5))
D.add_heading('Вопросы',2); table(('№','Вопрос'),[(c,) for _,_,c in Q],(1,16.4))
D.save(sys.argv[1]+'/zapros-perevod-dlya-nas.docx')
