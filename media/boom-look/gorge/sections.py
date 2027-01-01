"""Три разреза дороги в масштабе. python3 sections.py OUT.png"""
import sys; from PIL import Image, ImageDraw, ImageFont
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans'; f = lambda z, b=0: ImageFont.truetype(B+('-Bold' if b else '')+'.ttf', z); W, H = 2400, 2150; im = Image.new('RGB', (W, H), 'white'); g = ImageDraw.Draw(im); K = 30
g.text((60, 36), 'Три типа мест и где там ставить опору', fill='#1b1f24', font=f(44, 1)); g.text((60, 96), 'Разрезы в масштабе, вид в сторону Балыкчы. Ширина по снимку, склоны примерные.', fill='#555', font=f(25))
def sec(y0, title, text, hw, med, gl, gr, poles, rail=None, water=None, bad=None):
    cx, cy = 1000, y0+440; X = lambda x: cx+x*K; Y = lambda z: cy-z*K
    g.text((60, y0), title, fill='#1b1f24', font=f(30, 1))
    gnd = [(-31, gl(-31+hw)), *[(x/2, gl(x/2+hw)) for x in range(-62, int(-2*hw)+1)], (-hw, 0), (hw, 0), *[(x/2, gr(x/2-hw)) for x in range(int(2*hw)+1, 63)]]; gnd = [(x, max(-3.2, min(z, 11))) for x, z in gnd]
    if water: a, b, z = water; g.rectangle((X(a), Y(z), X(b), Y(-3.2)), fill='#58a9b5'); g.text(((X(a)+X(b))/2, Y(z)-26), 'река', fill='#2c7480', font=f(22), anchor='mm')
    g.polygon([(X(x), Y(z)) for x, z in gnd]+[(X(31), Y(-3.6)), (X(-31), Y(-3.6))], fill='#d9cbb2')
    if water: a, b, z = water; g.rectangle((X(a), Y(z), X(b), Y(-3.2)), fill='#58a9b5')
    g.rectangle((X(-hw), Y(0), X(hw), Y(-.45)), fill='#6b7076'); c = .3
    g.polygon([(X(-c), Y(0)), (X(c), Y(0)), (X(.1), Y(.9)), (X(-.1), Y(.9))], fill='#9aa0a6')
    for x in (-med/2, med/2): g.line((X(x), Y(0)-2, X(x), Y(0)+6), fill='white', width=5)
    for k in (-1, 1): x = k*(med/2+1.9); g.rounded_rectangle((X(x-.9), Y(1.45), X(x+.9), Y(.25)), 8, fill='#4a5563'); g.ellipse((X(x-.75), Y(.5), X(x-.35), Y(0)), fill='#222'); g.ellipse((X(x+.35), Y(.5), X(x+.75), Y(0)), fill='#222')
    if rail: g.polygon([(X(rail-1.9), Y(-.1)), (X(rail+1.9), Y(-.1)), (X(rail+2.6), Y(-.8)), (X(rail-2.6), Y(-.8))], fill='#8b7d6b'); [g.rectangle((X(rail+k*.76)-3, Y(.12), X(rail+k*.76)+3, Y(-.1)), fill='#333') for k in (-1, 1)]; g.text((X(rail), Y(1.0)), 'рельсы', fill='#555', font=f(22), anchor='mm')
    for x, col, z in poles:
        s = 1 if x < 0 else -1; g.line((X(x), Y(z), X(x), Y(12)), fill=col, width=9); g.rectangle((X(x-.6), Y(z), X(x+.6), Y(z-2)), outline=col, width=4); g.line((X(x), Y(11.5), X(x+s*3.2), Y(11.9)), fill=col, width=6); u, v = sorted((X(x+s*2.3), X(x+s*3.6))); g.rectangle((u, Y(11.95), v, Y(11.6)), fill='#f0b429'); g.line((X(x-1.1), Y(12), X(x+1.1), Y(12.7)), fill='#24507d', width=8)
        e = x+s*1.0; g.rectangle((X(x+s*1.15)-4, Y(.8), X(x+s*1.15)+4, Y(-.3)), fill='#c0392b')
    if bad: g.line((X(0), Y(.9), X(0), Y(12)), fill='#d6402b', width=7); g.line((X(-3.3), Y(11.9), X(3.3), Y(11.9)), fill='#d6402b', width=5); [g.line((X(-1.2), Y(6.8 if k else 9.2), X(1.2), Y(9.2 if k else 6.8)), fill='#d6402b', width=8) for k in (0, 1)]
    yy = Y(-3.6)+10; g.line((X(-hw), yy, X(hw), yy), fill='#333', width=2); g.text((X(0), yy+16), f'асфальт около {2*hw:.0f} м, разделитель {str(med).replace(".", ",")} м', fill='#333', font=f(21), anchor='mt')
    for i, t in enumerate(text): g.text((1975, y0+90+i*34), t, fill='#1b1f24' if i else CO, font=f(23, i == 0))
lin = lambda k, flat=3.5: (lambda d: (0 if abs(d) < flat else k*(abs(d)-flat)))
CO = '#2e9e5b'; sec(170, 'Просторно: км 110 и большая часть трассы', ['Ставим по краям', 'Опоры за бровкой, с двух', 'сторон в шахматном', 'порядке. Посередине', 'уже стоит бетонное', 'ограждение, его', 'не трогаем.'], 8.5, 2.8, lin(-.05), lin(-.05), [(-12, '#2b3a4a', 0), (12, '#9aa7b4', 0)])
CO = '#c77f0a'; sec(830, 'Тесно с одной стороны: км 123', ['Один ряд сбоку', 'Опоры со стороны реки,', 'за ограждением, на', 'усиленном основании.', 'Справа склон, и там', 'место только с', 'подрезкой.'], 8.3, 2.0, lin(-.28, 4.5), lin(.5, 1.5), [(-11.2, '#2b3a4a', 0)], water=(-31, -19.5, -2.3))
CO = '#d6402b'; sec(1490, 'Тесно с двух сторон: км 131', ['Обычным способом никак', 'Слева скала, справа', 'рельсы и река.', 'Варианты: ниша в скале,', 'усиленный край дороги', 'или центр, но только', 'с особым согласованием.'], 10.9, 2.4, lin(1.1, .8), lin(-.1, 9), [], rail=17.5, water=(27, 31, -2.2), bad=True)
im.save(sys.argv[1])
