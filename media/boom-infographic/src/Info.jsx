import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame, interpolate, Easing} from 'remotion';

// Карточки-цифры трейлера (кадры 13–16 раскадровки). Цифры — из предпроектной проработки (src/Video.jsx).
// Каждая карточка рассчитана на 0,2–1 с: цифра впечатывается на ударе, графика рисуется за 6–15 кадров.
const F = 'Inter, "DejaVu Sans", sans-serif';
const W = '#ffb658', INK = '#f2f1ee', MUTE = '#a7abb2', LINE = '#4a4e56';
const out = Easing.out(Easing.cubic);
const k = (f, a, b) => interpolate(f, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: out});
const num = (v, dec = 0) => v.toFixed(dec).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '\u2009');

const Bg = () => <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, #24262b 0%, #141518 55%, #0a0a0c 100%)'}} />;
const Punch = ({children, y = 44}) => {
  const f = useCurrentFrame();
  const s = f < 5 ? 1.16 - 0.16*k(f, 0, 5) : 1 + 0.0025*(f - 5);
  return <div style={{position: 'absolute', left: 0, right: 0, top: `${y}%`, transform: `translateY(-50%) scale(${s})`, textAlign: 'center', fontFamily: F}}>{children}</div>;
};
const Big = ({children, color = INK, size = 200}) => <div style={{fontSize: size, fontWeight: 800, color, lineHeight: 1, letterSpacing: '-0.02em'}}>{children}</div>;
const Label = ({children, color = MUTE, size = 34}) => <div style={{fontSize: size, fontWeight: 500, color, marginTop: 14, letterSpacing: '0.04em'}}>{children}</div>;

// 13 · 2 840 опор, 5 680 светильников: ряд опор загорается слева направо
const Poles = () => {
  const f = useCurrentFrame(); const n = 2840*k(f, 0, 14);
  const N = 34;
  return <AbsoluteFill><Bg />
    <svg viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}>
      {Array.from({length: N}, (_, i) => {
        const x = 140 + i*(1640/(N - 1)), h = 120, y = 820, on = k(f, 2 + i*0.35, 4 + i*0.35);
        return <g key={i}>
          <ellipse cx={x} cy={y + 4} rx={34} ry={9} fill={W} opacity={0.35*on} />
          <path d={`M${x} ${y}v-${h}M${x - 16} ${y - h + 8}h32`} stroke={LINE} strokeWidth={4} />
          <rect x={x - 13} y={y - h - 8} width={26} height={7} fill="#55607a" transform={`rotate(-14 ${x} ${y - h})`} />
          <circle cx={x - 16} cy={y - h + 10} r={5} fill={on > 0.5 ? W : '#3a3d44'} />
          <circle cx={x + 16} cy={y - h + 10} r={5} fill={on > 0.5 ? W : '#3a3d44'} />
        </g>;
      })}
    </svg>
    <Punch y={38}><Big>{num(n)}</Big><Label>опор по оси трассы</Label>
      <div style={{opacity: k(f, 8, 14), marginTop: 10}}><Label color={W} size={40}>5 680 светильников</Label></div></Punch>
  </AbsoluteFill>;
};

// 14 · 0 км ЛЭП: линия электропередачи вдоль трассы перечёркивается, 36 подстанций гаснут
const Lep = () => {
  const f = useCurrentFrame(); const cut = k(f, 4, 11), fade = k(f, 9, 18);
  const towers = [160, 560, 960, 1360, 1760];
  return <AbsoluteFill><Bg />
    <svg viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}>
      <g opacity={1 - 0.65*fade} transform="translate(0 110)">
        {towers.map(x => <path key={x} d={`M${x - 40} 330L${x} 150L${x + 40} 330M${x - 70} 190h140M${x - 55} 235h110`} stroke={LINE} strokeWidth={5} fill="none" />)}
        {[190, 235].map(y => towers.slice(0, -1).map((x, i) => <path key={y + '' + i} d={`M${x + (y === 190 ? 70 : 55)} ${y}Q${x + 200} ${y + 60} ${towers[i + 1] - (y === 190 ? 70 : 55)} ${y}`} stroke={LINE} strokeWidth={3} fill="none" />))}
      </g>
      <line x1={120} y1={450} x2={120 + 1680*cut} y2={450 - 220*cut} stroke="#e0584c" strokeWidth={10} strokeLinecap="round" />
      {Array.from({length: 36}, (_, i) => { const x = 520 + (i % 18)*50, y = 770 + Math.floor(i/18)*50, g = k(f, 6 + i*0.25, 9 + i*0.25);
        return <rect key={i} x={x} y={y} width={34} height={34} rx={4} fill={g > 0.5 ? 'none' : '#6b7079'} stroke="#6b7079" strokeWidth={2} opacity={1 - 0.6*g} />; })}
    </svg>
    <Punch y={53}><Big>0 км</Big><Label>ЛЭП и кабельных траншей</Label></Punch>
    <div style={{position: 'absolute', left: 0, right: 0, top: 865, textAlign: 'center', fontFamily: F, opacity: k(f, 10, 16)}}><Label color={W} size={30}>36 подстанций не нужны</Label></div>
  </AbsoluteFill>;
};

// 15 · 7,6 млн сом в год: счёт за энергию зачёркивается → 0
const Money = () => {
  const f = useCurrentFrame(); const v = 7.6*k(f, 0, 8), strike = k(f, 9, 15), zero = k(f, 13, 19);
  return <AbsoluteFill><Bg />
    <Punch y={40}>
      <div style={{position: 'relative', display: 'inline-block'}}>
        <Big color={strike > 0.5 ? '#8c9098' : INK}>{num(v, 1)} млн</Big>
        <div style={{position: 'absolute', left: '-2%', top: '52%', height: 12, width: `${104*strike}%`, background: '#e0584c', borderRadius: 6}} />
      </div>
      <Label>сом в год за электроэнергию</Label>
    </Punch>
    <div style={{position: 'absolute', left: 0, right: 0, top: '68%', textAlign: 'center', fontFamily: F, opacity: zero, transform: `scale(${1.2 - 0.2*zero})`}}>
      <Big color={W} size={120}>0 сом</Big></div>
  </AbsoluteFill>;
};

// 16 · три быстрые цифры
const Quick = ({big, label, color = INK, icon}) => <AbsoluteFill><Bg />{icon}<Punch><Big color={color}>{big}</Big><Label>{label}</Label></Punch></AbsoluteFill>;
const Metal = () => <Quick big="−809 т" label="металла: один ряд опор вместо двух" />;
const Watt = () => {
  const f = useCurrentFrame(); const g = k(f, 0, 6);
  return <Quick big="500 Вт" label="солнечная панель на каждой опоре" color={INK}
    icon={<svg viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}><circle cx={960} cy={270} r={60 + 30*g} fill={W} opacity={0.18} /><circle cx={960} cy={270} r={40} fill={W} /></svg>} />;
};
const Step = () => {
  const f = useCurrentFrame(); const g = k(f, 0, 5);
  return <Quick big="25 м" label="шаг опор — без тёмных пятен" color={W}
    icon={<svg viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}>
      {[660, 1260].map(x => <path key={x} d={`M${x} 820v-160M${x - 22} 672h44`} stroke={LINE} strokeWidth={5} />)}
      <ellipse cx={660} cy={825} rx={330*g} ry={24} fill={W} opacity={0.3} /><ellipse cx={1260} cy={825} rx={330*g} ry={24} fill={W} opacity={0.3} />
      <path d={`M${960 - 300*g} 880H${960 + 300*g}`} stroke={W} strokeWidth={4} />
      <path d={`M660 865v30M1260 865v30`} stroke={W} strokeWidth={4} opacity={g} />
    </svg>} />;
};

export const INFO = {poles: Poles, lep: Lep, money: Money, metal: Metal, watt: Watt, step: Step};

// Просмотр: каждая карточка по 2 с, чтобы прочитать
export const InfoReel = () => <AbsoluteFill style={{background: '#000'}}>
  {Object.values(INFO).map((C, i) => <Sequence key={i} from={i*60} durationInFrames={60}><C /></Sequence>)}
</AbsoluteFill>;
