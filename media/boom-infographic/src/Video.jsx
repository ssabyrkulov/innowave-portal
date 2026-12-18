import React from 'react';
import {AbsoluteFill, Series, Sequence, Audio, OffthreadVideo, Img, staticFile, useCurrentFrame, interpolate, Easing, spring, useVideoConfig} from 'remotion';

const C = {bg:'#0E1118', panel:'#171B24', line:'#262B36', y:'#F5C230', g:'#5DBB8A', o:'#E8744C', b:'#4A6E8E', t:'#E8EAED', m:'#8C929C', d:'#353B47'};
const F = 'Inter, "DejaVu Sans", sans-serif';
// озвучка ускорена в 1,35 раза (public/fast/*.mp3, atempo без смены высоты голоса) — тайминги анимаций сжаты так же
const K = 1.35;
const T = (sec) => Math.round(15 + sec * 30 / K);
const ease = Easing.bezier(0.22, 1, 0.36, 1);

const fmt = (v, dec = 0) => {
  const s = v.toFixed(dec);
  const [i, f] = s.split('.');
  const ii = i.replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009');
  return f ? `${ii},${f}` : ii;
};
const prog = (f, a, b) => interpolate(f, [a, b], [0, 1], {extrapolateLeft:'clamp', extrapolateRight:'clamp', easing: ease});
const Counter = ({to, dec = 0, start = 0, dur = 40, style}) => {
  const f = useCurrentFrame();
  return <span style={style}>{fmt(to * prog(f, start, start + dur), dec)}</span>;
};
const Appear = ({at = 0, dy = 24, children, style}) => {
  const f = useCurrentFrame();
  const p = prog(f, at, at + 20);
  return <div style={{opacity: p, transform: `translateY(${(1 - p) * dy}px)`, ...style}}>{children}</div>;
};

// scene wrapper: header like the deck + fade in/out
const Scene = ({dur, label, audio, children}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 12, dur - 12, dur], [0, 1, 1, 0], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
  return (
    <AbsoluteFill style={{background: C.bg, fontFamily: F, color: C.t, opacity: o}}>
      <div style={{position:'absolute', left:90, top:58, letterSpacing:6, fontSize:26}}>
        <span style={{color:C.y}}>BLUE</span> CARBON
        <div style={{fontSize:13, letterSpacing:3, color:C.m, marginTop:6}}>ТРЕЙДИНГ КОМПАНИ</div>
      </div>
      {label && <div style={{position:'absolute', right:90, top:66, fontSize:20, color:C.m}}>{label}</div>}
      <div style={{position:'absolute', left:0, right:0, top:122, height:1, background:C.line}} />
      <div style={{position:'absolute', left:90, bottom:40, fontSize:16, color:'#5d636d'}}>Боомское ущелье · автономное солнечное освещение · км 101 — км 172</div>
      {audio && <Sequence from={15}><Audio src={staticFile('fast/' + audio)} /></Sequence>}
      {children}
    </AbsoluteFill>
  );
};
const Kicker = ({children, color = C.y}) => <div style={{fontSize:18, letterSpacing:4, color, textTransform:'uppercase', marginBottom:18}}>{children}</div>;
const H = ({children, size = 64}) => <div style={{fontSize:size, fontWeight:200, lineHeight:1.12}}>{children}</div>;

// ---- winding road with poles lighting up
const roadY = (x) => 820 + 55 * Math.sin(x / 210) + 25 * Math.sin(x / 90 + 1);
const Road = ({litFrom = 0, litDur = 90, opacity = 1}) => {
  const f = useCurrentFrame();
  const pts = [];
  for (let x = -20; x <= 1940; x += 10) pts.push(`${x},${roadY(x).toFixed(1)}`);
  const d = 'M' + pts.join(' L');
  const poles = [];
  for (let x = 60; x < 1920; x += 75) poles.push(x);
  return (
    <svg width={1920} height={1080} style={{position:'absolute', inset:0, opacity}}>
      <defs>
        <radialGradient id="glow"><stop offset="0" stopColor={C.y} stopOpacity="0.55"/><stop offset="1" stopColor={C.y} stopOpacity="0"/></radialGradient>
      </defs>
      <path d={d} stroke="#1F2430" strokeWidth={70} fill="none" />
      <path d={d} stroke="#2A303C" strokeWidth={58} fill="none" />
      <path d={d} stroke="#4a505c" strokeWidth={2} strokeDasharray="22 18" fill="none" transform="translate(0,-14)" />
      <path d={d} stroke="#4a505c" strokeWidth={2} strokeDasharray="22 18" fill="none" transform="translate(0,14)" />
      {poles.map((x, i) => {
        const p = prog(f, litFrom + (i / poles.length) * litDur, litFrom + (i / poles.length) * litDur + 14);
        const y = roadY(x);
        return (
          <g key={x}>
            <ellipse cx={x} cy={y - 14} rx={60} ry={22} fill="url(#glow)" opacity={p} />
            <ellipse cx={x} cy={y + 14} rx={60} ry={22} fill="url(#glow)" opacity={p} />
            <circle cx={x} cy={y} r={5} fill={p > 0.05 ? C.y : '#666'} />
          </g>
        );
      })}
    </svg>
  );
};


// ---- 3D-вставки без голоса (под музыку): модель опоры по паспорту BCT-SESM-1.0, рендеры src/PoleModel.jsx → public/tr/pm
// src — рендер three.js (tr/pm), video — готовый ролик из public, imgs — фотореалистичные стоп-кадры Blender (real/) с наездом и наплывом
const Clip3D = ({src, video, imgs, from, len}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 6, len - 6, len], [0, 1, 1, 0], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
  const fill = {position:'absolute', inset:0, width:'100%', height:'100%', objectFit:'cover'};
  if (imgs) { const seg = len / imgs.length;
    return <AbsoluteFill style={{opacity:o}}>{imgs.map((im, i) => {
      const a = i === 0 ? 1 : interpolate(f, [i*seg - 8, i*seg + 8], [0, 1], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
      const z = interpolate(f, [i*seg - 8, (i + 1)*seg + 8], [1.0, 1.07], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
      return <Img key={i} src={staticFile(im)} style={{...fill, opacity:a, transform:`scale(${z})`}} />; })}</AbsoluteFill>; }
  return <AbsoluteFill style={{opacity:o}}><OffthreadVideo src={staticFile(video || `tr/pm/${src}.mp4`)} startFrom={from} muted style={{width:'100%', height:'100%', objectFit:'cover'}} /></AbsoluteFill>;
};
const Caption = ({kicker, text, sub, len}) => {
  const f = useCurrentFrame();
  const p = prog(f, 6, 22), q = interpolate(f, [len - 10, len], [1, 0], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
  return <div style={{position:'absolute', left:90, bottom:80, maxWidth:1200, opacity:p*q, transform:`translateY(${(1 - p)*18}px)`}}>
    {kicker && <div style={{fontSize:18, letterSpacing:4, color:C.y, textTransform:'uppercase', marginBottom:12}}>{kicker}</div>}
    <div style={{fontSize:46, fontWeight:300, lineHeight:1.15, color:'#fff'}}>{text}</div>
    {sub && <div style={{fontSize:22, color:'#c3c8cf', marginTop:12}}>{sub}</div>}
  </div>;
};
const ilen = (clips) => clips.reduce((a, c) => a + c.len, 0);
const Interlude = ({clips}) => {
  let t = 0;
  return <AbsoluteFill style={{background:'#000', fontFamily:F, color:C.t}}>
    {clips.map((c, i) => { const from = t; t += c.len;
      return <Sequence key={i} from={from} durationInFrames={c.len}><Clip3D {...c} />
        <AbsoluteFill style={{background:'linear-gradient(180deg, rgba(0,0,0,0.55) 0%, transparent 22%, transparent 62%, rgba(0,0,0,0.7) 100%)'}} />
        {c.text && <Caption kicker={c.kicker} text={c.text} sub={c.sub} len={c.len} />}</Sequence>; })}
    <div style={{position:'absolute', left:90, top:58, letterSpacing:6, fontSize:26}}>
      <span style={{color:C.y}}>BLUE</span> CARBON
      <div style={{fontSize:13, letterSpacing:3, color:'#b9bec6', marginTop:6}}>ТРЕЙДИНГ КОМПАНИ</div>
    </div>
  </AbsoluteFill>;
};
const I1 = [ // после титула: сама опора и светильник
  {video:'real/lamp-turn.mp4', from:24, len:96, kicker:'Светильник', text:'480 светодиодов в четырёх модулях', sub:'Blue Carbon BCT-SESM-1.0 · 36 000 лм'},
  {imgs:['real/lamp_top_0.jpg', 'real/lamp_macro_1.jpg'], len:72, kicker:'Устройство', text:'Алюминиевый радиатор, LED-модули, линза из поликарбоната'},
  {video:'real/road/panel-under.mp4', from:0, len:66, kicker:'Питание', text:'Над светильниками — солнечная панель, под ней аккумулятор', sub:'работает от −40 до +70 °C'},
];
const I2 = [ // после сравнения схем: опора по оси, две консоли
  {video:'real/road/arms.mp4', from:0, len:66, kicker:'Один ряд по оси', text:'Две консоли по 1,5 м: одна опора светит на обе стороны'},
  {video:'real/road/row-dolly.mp4', from:0, len:90, text:'Опора 12 м, светильники по обе стороны оси'},
];
const I3 = [ // после выбора шага: 25 м без провалов посередине
  {video:'real/road/span-top.mp4', from:0, len:78, kicker:'Шаг 25 м', text:'Пятна света перекрываются', sub:'Рендер по упрощённой кривой силы света светильника'},
  {video:'real/road/span-side.mp4', from:0, len:72, kicker:'Шаг 25 м', text:'Посередине пролёта свет не проваливается — тёмных пятен нет'},
  {video:'real/road/span-drive.mp4', from:0, len:84, text:'Так дорогу видит водитель'},
];
const I4 = [ // перед финалом: ряд опор крупно
  {video:'real/road/row-tele.mp4', from:0, len:84, text:'2 840 опор на 71 километре'},
  {video:'real/road/row-low.mp4', from:0, len:66},
];

// ---------------- scenes
const D = {s1:360, s2:370, s3:462, s4:603, s5:322, s6:375, s7:285, s8:199};
export const TOTAL = Object.values(D).reduce((a, b) => a + b, 0) + [I1, I2, I3, I4].reduce((a, c) => a + ilen(c), 0);

const S1 = () => (
  <Scene audio="s1.mp3" dur={D.s1}>
    <Road litFrom={20} litDur={250} />
    <div style={{position:'absolute', left:90, top:250}}>
      <Appear at={5}><Kicker>Предпроектная проработка · декабрь 2026</Kicker></Appear>
      <Appear at={12}><H size={84}>Автономное солнечное<br/>освещение Боомского ущелья</H></Appear>
      <Appear at={24}><div style={{fontSize:28, color:'#b9bec6', marginTop:28}}>Км 101 — км 172 · 71 километр сплошного освещения</div></Appear>
    </div>
    <div style={{position:'absolute', right:90, top:230, textAlign:'right'}}>
      {[[2840, 'опор', 0, C.y], [5680, 'светильников', 0, C.y], [443.0, 'млн сомов', 1, C.t]].map(([v, l, dec, col], i) => (
        <Appear key={l} at={[T(6.6), T(9.2), T(11.4)][i] - 6} style={{marginBottom:28}}>
          <Counter to={v} dec={dec} start={[T(6.6), T(9.2), T(11.4)][i]} dur={45} style={{fontSize:92, fontWeight:200, color:col}} />
          <div style={{fontSize:18, letterSpacing:3, color:C.m, textTransform:'uppercase'}}>{l}</div>
        </Appear>
      ))}
    </div>
  </Scene>
);

const S2 = () => {
  const items = [
    {k:'01 · Электроэнергия', v:7.6, dec:1, u:'млн сомов в год', t:'не будет в счетах: автономное освещение не платит за энергию', c:C.g},
    {k:'02 · Ущелье', v:0, dec:0, u:'км ЛЭП и траншей', t:'ни линии, ни 36 подстанций, ни кабельной траншеи на 71 км', c:C.y},
    {k:'03 · Опоры по оси', v:100.0, dec:1, u:'млн сомов экономии', t:'один ряд опор вместо двух: вдвое меньше опор, на 809 т меньше металла', c:C.t},
  ];
  return (
    <Scene audio="s2.mp3" dur={D.s2} label="Три причины">
      <div style={{position:'absolute', left:90, top:180}}>
        <Appear at={0}><H>Почему это решение,<br/>а не провода вдоль трассы</H></Appear>
      </div>
      <div style={{position:'absolute', left:90, right:90, top:430, display:'flex', gap:60}}>
        {items.map((it, i) => (
          <Appear key={i} at={[T(3.4), T(9.2), T(12.1)][i] - 8} style={{flex:1}}>
            <div style={{height:2, background:it.c, marginBottom:28}} />
            <div style={{fontSize:18, letterSpacing:3, color:C.m, textTransform:'uppercase'}}>{it.k}</div>
            <Counter to={it.v} dec={it.dec} start={[T(3.4), T(9.2), T(12.1)][i]} dur={40} style={{fontSize:130, fontWeight:200, color:it.c, display:'block', marginTop:8}} />
            <div style={{fontSize:28, marginTop:4}}>{it.u}</div>
            <div style={{fontSize:22, color:C.m, marginTop:16, lineHeight:1.4}}>{it.t}</div>
          </Appear>
        ))}
      </div>
    </Scene>
  );
};

const S3 = () => {
  const f = useCurrentFrame();
  const rows = [
    ['Опор на участке', 5680, 2840, 'шт', 0],
    ['Металла', 1982, 1173, 'т', 0],
    ['Бетона', 23004, 18460, 'м³', 0],
    ['Итого по участку', 543.0, 443.0, 'млн сом', 1],
  ];
  return (
    <Scene audio="s3.mp3" dur={D.s3} label="Сравнение схем">
      <div style={{position:'absolute', left:90, top:170}}>
        <Appear><H>Один ряд по оси<br/>против двух рядов по краям</H></Appear>
      </div>
      <div style={{position:'absolute', right:90, top:190, fontSize:22, textAlign:'right', lineHeight:2}}>
        <Appear at={10}><span style={{display:'inline-block', width:18, height:18, background:C.d, marginRight:12, verticalAlign:'middle'}}/>Два ряда по краям</Appear>
        <Appear at={16}><span style={{display:'inline-block', width:18, height:18, background:C.y, marginRight:12, verticalAlign:'middle'}}/>Один ряд по оси · принято</Appear>
      </div>
      <div style={{position:'absolute', left:90, right:90, top:410}}>
        {rows.map(([name, a, b, u, dec], i) => {
          const st = [T(3.6), T(5.4), T(6.5), T(8.0)][i];
          const pa = prog(f, st, st + 35), pb = prog(f, st + 10, st + 45);
          const W = 1100;
          return (
            <div key={name} style={{display:'flex', alignItems:'center', marginBottom:34, opacity: prog(f, st - 8, st + 4)}}>
              <div style={{width:340, fontSize:26, color: i === 3 ? C.t : '#b9bec6'}}>{name}</div>
              <div style={{flex:1}}>
                <div style={{display:'flex', alignItems:'center', height:26}}>
                  <div style={{height:22, width: W * pa, background:C.d}} />
                  <span style={{marginLeft:14, fontSize:22, color:C.m}}>{fmt(a * pa, dec)} {u}</span>
                </div>
                <div style={{display:'flex', alignItems:'center', height:30, marginTop:6}}>
                  <div style={{height:22, width: W * (b / a) * pb, background:C.y}} />
                  <span style={{marginLeft:14, fontSize:24, color:C.y}}>{fmt(b * pb, dec)} {u}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <Appear at={T(13.0)} style={{position:'absolute', left:90, right:90, bottom:100, background:C.y, color:'#111', padding:'26px 40px', fontSize:30}}>
        −100 млн сомов (−18,4 %). Но выбрана схема не ради экономии: двух рядов опор участок физически не допускает.
      </Appear>
    </Scene>
  );
};

const S4 = () => {
  const f = useCurrentFrame();
  const base = 860, scale = 0.62; // px per Wh
  const bar = (x, val, color, st, label, sub) => {
    const p = prog(f, st, st + 35);
    const h = val * scale * p;
    return (
      <div style={{position:'absolute', left:x, top:base - h, width:210, height:h, background:color}}>
        <div style={{position:'absolute', top:-58, width:'100%', textAlign:'center', fontSize:38, fontWeight:300, opacity:p}}>{fmt(val * p)} <span style={{fontSize:22, color:C.m}}>Вт·ч</span></div>
        <div style={{position:'absolute', top:h + 18, width:'100%', textAlign:'center', fontSize:24, opacity:p}}>{label}<div style={{fontSize:19, color:C.m, marginTop:6}}>{sub}</div></div>
      </div>
    );
  };
  const need = 744 * scale;
  const lineP = prog(f, T(8.4), T(9.6));
  const defP = prog(f, T(13.6), T(14.3));
  const okP = prog(f, T(18.6), T(19.2));
  return (
    <Scene audio="s4.mp3" dur={D.s4} label="Энергобаланс">
      <div style={{position:'absolute', left:90, top:170}}>
        <Appear><Kicker color={C.o}>Главный вопрос проекта</Kicker></Appear>
        <Appear at={6}><H size={56}>Хватит ли солнца<br/>в декабрьскую ночь?</H></Appear>
      </div>
      <div style={{position:'absolute', right:90, top:190, width:640, fontSize:24, color:'#b9bec6', lineHeight:1.5}}>
        <Appear at={14}>Ночь 14,5 часа. Светильнику нужно 744 Вт·ч, а декабрьское солнце в ущелье на 25 % закрыто склонами.</Appear>
      </div>
      {bar(420, 744, C.o, T(7.2), 'Нужно за ночь', '14,5 ч × 51,3 Вт')}
      {bar(830, 612, C.b, T(10.6), 'Панель 400 Вт', 'декабрь')}
      {bar(1240, 765, C.y, T(16.3), 'Панель 500 Вт', 'рекомендуемый вариант')}
      {/* need line */}
      <div style={{position:'absolute', left:400, top:base - need, width: 1100 * lineP, borderTop:`3px dashed ${C.o}`}} />
      <div style={{position:'absolute', left:230, top:base - need - 16, fontSize:22, color:C.o, opacity:lineP}}>потребность</div>
      {/* deficit */}
      <div style={{position:'absolute', left:830, top:base - need, width:210, height:(744 - 612) * scale, border:`3px solid ${C.o}`, background:'rgba(232,116,76,0.18)', opacity:defP}} />
      <div style={{position:'absolute', left:1050, top:base - need + 10, fontSize:26, color:C.o, opacity:defP}}>−132 Вт·ч<br/><span style={{fontSize:20}}>18 % не хватает</span></div>
      <div style={{position:'absolute', left:1470, top:base - 765 * scale + 30, fontSize:28, color:C.g, opacity:okP}}>+21 Вт·ч<br/><span style={{fontSize:20}}>запас</span></div>
      <Appear at={T(19.8)} style={{position:'absolute', left:90, right:90, bottom:96, background:C.panel, borderLeft:`5px solid ${C.y}`, padding:'22px 36px', fontSize:27}}>
        Панель 500 Вт вместо 400 закрывает дефицит: <span style={{color:C.y}}>+21,0 млн сомов (+4,7 %)</span>, шаг 25 м и 2 840 опор не меняются.
      </Appear>
    </Scene>
  );
};

const S5 = () => {
  const f = useCurrentFrame();
  const data = [[20,554,14.9],[25,443,11.9],[30,369,9.9],[35,317,8.5],[40,277,7.5],[45,246,6.6],[50,222,6.0]];
  return (
    <Scene audio="s5.mp3" dur={D.s5} label="Выбор шага">
      <div style={{position:'absolute', left:90, top:170}}>
        <Appear><Kicker>Выбор шага опор</Kicker></Appear>
        <Appear at={6}><H size={56}>Норму 10 лк держат все шаги до 48 м.<br/>Шаг выбран по зимней автономности.</H></Appear>
      </div>
      {data.map(([s, cost, night], i) => {
        const sel = s === 25;
        const p = prog(f, 25 + i * 8, 60 + i * 8);
        const h = cost * 0.62 * p;
        const x = 200 + i * 225;
        const hl = sel ? prog(f, T(4.4), T(4.9)) : 0;
        return (
          <div key={s}>
            <div style={{position:'absolute', left:x, top:860 - h, width:150, height:h, background: sel ? interpolate(hl,[0,1],[0,1]) > 0.5 ? C.y : C.d : C.d, transition:'none'}} />
            <div style={{position:'absolute', left:x - 20, width:190, textAlign:'center', top:860 - h - 50, fontSize:30, fontWeight:300, opacity:p}}>{fmt(cost * p)}<span style={{fontSize:16, color:C.m}}> млн</span></div>
            <div style={{position:'absolute', left:x - 20, width:190, textAlign:'center', top:880, fontSize:30, fontWeight: sel ? 600 : 300}}>{s} м</div>
            <div style={{position:'absolute', left:x - 20, width:190, textAlign:'center', top:925, fontSize:22, color: night >= 14.5 ? C.g : sel ? C.y : C.o, opacity:prog(f, T(6.6), T(7.2))}}>{fmt(night,1)} ч</div>
          </div>
        );
      })}
      <div style={{position:'absolute', left:60, top:928, fontSize:18, color:C.m, opacity:prog(f, T(6.6), T(7.2))}}>ночь</div>
    </Scene>
  );
};

const S6 = () => {
  const f = useCurrentFrame();
  const years = 16;
  const p = prog(f, T(1.0), T(10.6));
  const X0 = 200, X1 = 1330, Y0 = 880, Ymax = 170; // Y for 160 mln
  const sx = (y) => X0 + (X1 - X0) * (y / years);
  const sy = (v) => Y0 - (Y0 - 380) * (v / 160);
  const ln = (total) => {
    const n = Math.max(1, Math.floor(p * 160));
    const pts = [];
    for (let i = 0; i <= n; i++) { const t = (i / 160) * years; pts.push(`${sx(t)},${sy(total * t / years)}`); }
    return pts.join(' ');
  };
  const yr = p * years;
  return (
    <Scene audio="s6.mp3" dur={D.s6} label="16 лет работы">
      <div style={{position:'absolute', left:90, top:170}}>
        <Appear><H size={56}>Освещение, которое<br/>ничего не потребляет</H></Appear>
      </div>
      <div style={{position:'absolute', right:90, top:180, textAlign:'right'}}>
        <Appear at={10}><div style={{fontSize:20, color:C.m, letterSpacing:3}}>ГОД РАБОТЫ</div>
          <div style={{fontSize:110, fontWeight:200}}>{Math.min(16, Math.floor(yr) + (p > 0 ? 1 : 0)) || 0}</div></Appear>
      </div>
      <svg width={1920} height={1080} style={{position:'absolute', inset:0}}>
        {[0, 40, 80, 120, 160].map(v => (
          <g key={v}><line x1={X0} x2={X1} y1={sy(v)} y2={sy(v)} stroke={C.line} />
          <text x={X0 - 20} y={sy(v) + 7} fill={C.m} fontSize={20} textAnchor="end" fontFamily={F}>{v}</text></g>
        ))}
        <text x={X0 - 20} y={sy(160) - 30} fill={C.m} fontSize={18} textAnchor="end" fontFamily={F}>млн сом</text>
        <polyline points={ln(158.7)} fill="none" stroke={C.o} strokeWidth={4} />
        <polyline points={ln(122.2)} fill="none" stroke={C.o} strokeWidth={3} strokeDasharray="10 8" opacity={0.7} />
        <polyline points={ln(0)} fill="none" stroke={C.g} strokeWidth={6} />
      </svg>
      <div style={{position:'absolute', left:sx(yr) + 16, top:sy(158.7 * yr / years) - 30, fontSize:30, color:C.o}}>{fmt(158.7 * yr / years, 1)} млн</div>
      <div style={{position:'absolute', left:sx(yr) + 16, top:sy(122.2 * yr / years) - 4, fontSize:22, color:C.o, opacity:0.75}}>{fmt(122.2 * yr / years, 1)}</div>
      <div style={{position:'absolute', left:sx(yr) + 16, top:sy(0) - 44, fontSize:30, color:C.g}}>0 сом</div>
      <div style={{position:'absolute', left:1570, top:420, width:300, fontSize:20, color:'#b9bec6', lineHeight:1.5, opacity:prog(f, 60, 80)}}>
        <div style={{color:C.o}}>━ сетевое, тариф растёт до 6,00</div>
        <div style={{color:C.o, opacity:0.7}}>┅ сетевое, тариф 4,62</div>
        <div style={{color:C.g}}>━ автономное</div>
        <div style={{marginTop:18, color:C.m, fontSize:18}}>Только плата за электроэнергию. Без кабеля, подстанций и замены накопителей.</div>
      </div>
    </Scene>
  );
};

const S7 = () => {
  const f = useCurrentFrame();
  const st = [['Исходные данные','1–2 мес'],['Изыскания','2 мес'],['ПСД и экспертиза','4–5 мес'],['Поставка','3–4 мес'],['Монтаж и сдача','8–10 мес']];
  const p = prog(f, T(1.2), T(9.0));
  return (
    <Scene audio="s7.mp3" dur={D.s7} label="Этапы">
      <div style={{position:'absolute', left:90, top:170}}>
        <Appear><H size={56}>Этапы реализации</H></Appear>
      </div>
      <div style={{position:'absolute', left:90, right:90, top:470, height:4, background:C.line}} />
      <div style={{position:'absolute', left:90, top:470, height:4, width:1740 * p, background:C.y}} />
      {st.map(([n, t], i) => {
        const on = p >= i / 4.0 - 0.001;
        const x = 90 + i * 435;
        return (
          <div key={n} style={{position:'absolute', left: i === 4 ? 1530 : x, top:440, width:300, textAlign: i === 4 ? 'right' : 'left'}}>
            <div style={{width:60, height:60, borderRadius:30, background: on ? C.y : C.bg, border:`3px solid ${on ? C.y : C.d}`, marginLeft: i === 4 ? 'auto' : 0, marginTop:-28, color:'#111', fontSize:28, textAlign:'center', lineHeight:'56px'}}>{i + 1}</div>
            <div style={{fontSize:30, marginTop:30, opacity: on ? 1 : 0.35}}>{n}</div>
            <div style={{fontSize:24, color:C.y, marginTop:10, opacity: on ? 1 : 0.35}}>{t}</div>
          </div>
        );
      })}
      <Appear at={T(4.3)} style={{position:'absolute', left:90, right:90, bottom:100, background:C.panel, borderLeft:`5px solid ${C.y}`, padding:'22px 36px', fontSize:28}}>
        Всего <span style={{color:C.y}}>18–22 месяца</span>. Монтаж захватками по 5–7 км: каждая начинает светить сразу после монтажа.
      </Appear>
    </Scene>
  );
};

const S8 = () => (
  <Scene audio="s8.mp3" dur={D.s8}>
    <Road litFrom={0} litDur={40} />
    <div style={{position:'absolute', left:90, top:280}}>
      <Appear><H size={96}>Ущелье без проводов</H></Appear>
      <Appear at={18}><div style={{fontSize:32, color:'#b9bec6', marginTop:30}}>0 км ЛЭП · 0 подстанций · 0 сом за электроэнергию</div></Appear>
      <Appear at={34}><div style={{fontSize:22, color:C.m, marginTop:50}}>ОсОО «Блю Карбон Трейдинг Компани»</div></Appear>
    </div>
  </Scene>
);

export const Video = () => (
  <Series>
    <Series.Sequence durationInFrames={D.s1}><S1/></Series.Sequence>
    <Series.Sequence durationInFrames={ilen(I1)}><Interlude clips={I1}/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s2}><S2/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s3}><S3/></Series.Sequence>
    <Series.Sequence durationInFrames={ilen(I2)}><Interlude clips={I2}/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s4}><S4/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s5}><S5/></Series.Sequence>
    <Series.Sequence durationInFrames={ilen(I3)}><Interlude clips={I3}/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s6}><S6/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s7}><S7/></Series.Sequence>
    <Series.Sequence durationInFrames={ilen(I4)}><Interlude clips={I4}/></Series.Sequence>
    <Series.Sequence durationInFrames={D.s8}><S8/></Series.Sequence>
  </Series>
);
