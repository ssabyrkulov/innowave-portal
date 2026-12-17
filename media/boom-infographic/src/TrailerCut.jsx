import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Img, Sequence, staticFile, useCurrentFrame, interpolate, Easing} from 'remotion';

// Черновой трейлер «Боом» — монтаж по таймингам разобранного референса (120 BPM, склейки на удар).
// Все времена в секундах, как в ref/trailer-reference-breakdown.md.
export const FPS = 30, TRAILER_LEN = 61;
const F = 'Inter, "DejaVu Sans", sans-serif';
const fr = (s) => Math.round(s*FPS);
const ease = Easing.bezier(0.45, 0, 0.55, 1);

const Clip = ({src, from = 0, filter, rate = 1}) => (
  <OffthreadVideo src={staticFile(src)} startFrom={from} muted playbackRate={rate}
    style={{width: '100%', height: '100%', objectFit: 'cover', filter}} />
);
const Night = ({from}) => (   // тот же дневной кадр Earth Studio, «погашенный» в ночь
  <AbsoluteFill>
    <Clip src="shot3-km166.mp4" from={from} filter="brightness(0.24) saturate(0.2) contrast(1.25)" />
    <AbsoluteFill style={{background: '#0b1a33', mixBlendMode: 'multiply', opacity: 0.55}} />
  </AbsoluteFill>
);
const Smoke = ({warm, dur}) => {
  const f = useCurrentFrame(); const x = f/dur;
  return <AbsoluteFill style={{overflow: 'hidden', background: '#050506'}}>
    <Img src={staticFile(warm ? 'tr/smoke-warm.jpg' : 'tr/smoke.jpg')} style={{position: 'absolute', width: 2400, height: 1400, left: -240 - 120*x, top: -160 + 30*x, transform: `scale(${1 + 0.06*x})`, opacity: 0.9}} />
  </AbsoluteFill>;
};
// текст с «живой» разрядкой букв: sp0 → sp1 (em) за длину эпизода
const Spaced = ({text, dur, size = 44, weight = 300, sp0 = 0.3, sp1 = 0.3, y = 50, color = '#fff', fadeIn = 0, sub}) => {
  const f = useCurrentFrame(); const x = Math.min(1, f/Math.max(1, dur));
  const sp = sp0 + (sp1 - sp0)*ease(x);
  const o = fadeIn ? interpolate(f, [0, fadeIn], [0, 1], {extrapolateRight: 'clamp'}) : 1;
  return <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
    <div style={{position: 'absolute', top: `${y}%`, transform: 'translateY(-50%)', width: '100%', textAlign: 'center', fontFamily: F, fontWeight: weight,
      fontSize: size, letterSpacing: `${sp}em`, paddingLeft: `${sp}em`, color, opacity: o, textTransform: 'uppercase', whiteSpace: 'nowrap', textShadow: '0 2px 18px rgba(0,0,0,0.75)'}}>{text}</div>
    {sub}
  </AbsoluteFill>;
};
const Black = ({children}) => <AbsoluteFill style={{background: '#000'}}>{children}</AbsoluteFill>;

// эпизоды: [начало, конец, что показать]
const S = [];
const add = (a, b, el) => S.push([a, b, el]);
// --- вступление: слова на чёрном ---
add(0.00, 0.40, (d) => <Black><Spaced text="Blue Carbon" dur={d} size={40} sp0={0.32} sp1={0.42} /></Black>);
add(0.56, 0.80, (d) => <Black><Spaced text="Trading" dur={d} size={40} sp0={0.2} sp1={0.25} /></Black>);
add(1.04, 1.16, (d) => <Black><Spaced text="Trading" dur={d} size={40} sp0={0.25} sp1={0.25} color="#999" /></Black>);
add(1.36, 1.56, (d) => <Black><Spaced text="Company" dur={d} size={40} sp0={0.2} sp1={0.25} /></Black>);
add(1.68, 1.80, (d) => <Black><Spaced text="Company" dur={d} size={40} sp0={0.25} sp1={0.25} color="#999" /></Black>);
add(2.04, 3.64, (d) => <Black><Spaced text="представляет" dur={d} size={46} weight={400} sp0={0.55} sp1={0.18} /></Black>);
// --- титр на дыму: разрядка ×1,9 ---
add(3.64, 10.88, (d) => <><Smoke dur={d} /><Spaced text="Боомское ущелье" dur={d} size={46} weight={500} sp0={0.25} sp1={0.75}
  sub={<Sequence from={fr(2.4)}><Spaced text="автономное солнечное освещение · км 101–172" dur={d} size={22} weight={400} sp0={0.3} sp1={0.42} y={58} color="#b9c4c6" fadeIn={45} /></Sequence>} /></>);
add(10.88, 11.44, () => <Black><Sequence from={fr(0.12)}><Spaced text="71 километр" dur={17} size={64} weight={600} sp0={0.12} sp1={0.16} /></Sequence></Black>);
// --- акт 1 ---
add(11.44, 17.24, (d) => <><Clip src="tr/sil104.mp4" /><Sequence from={fr(1.5)}><Spaced text="км 101 — 172" dur={d} size={26} weight={400} sp0={0.4} sp1={0.55} y={80} color="#d8c8b0" fadeIn={30} /></Sequence></>);
const B = (from) => () => <Clip src="shot3-km166.mp4" from={from} />;
const N = (from, word) => (d) => <><Night from={from} />{word && <Spaced text={word} dur={d} size={54} weight={600} sp0={0.12} sp1={0.2} />}</>;
add(17.24, 18.08, B(0));        add(18.56, 19.56, B(40));
add(20.04, 20.60, N(70, 'ночь')); add(21.08, 21.56, B(120));
add(22.04, 22.60, N(150, 'горы')); add(23.04, 23.56, B(200));
add(23.80, 24.08, N(230));      add(24.56, 25.08, N(250, 'селевые зоны'));
add(25.48, 25.64, N(270));      add(25.80, 26.20, N(285, 'без света'));
add(26.44, 26.64, N(300));      add(26.84, 27.04, N(315));
add(27.20, 27.44, N(330));
add(27.44, 31.08, () => <Clip src="tr/gorgeF.mp4" from={0} />);
// --- акт 2: макет ---
add(31.08, 31.52, () => <Clip src="tr/pole-panel.mp4" from={30} />);
add(31.60, 32.52, () => <Clip src="tr/pole-mast.mp4" from={20} />);
add(32.56, 33.48, () => <Clip src="tr/pole-arms.mp4" from={30} />);
add(33.52, 34.00, (d) => <><Clip src="tr/pole-on.mp4" from={10} /><Spaced text="автономно" dur={d} size={50} weight={300} sp0={0.5} sp1={0.6} y={30} /></>);
add(34.04, 34.56, (d) => <><Clip src="tr/pole-hero.mp4" from={40} /><Spaced text="от солнца" dur={d} size={50} weight={300} sp0={0.5} sp1={0.6} y={30} /></>);
add(34.56, 35.60, (d) => <Black><Spaced text="опора 12 м · каждые 25 м" dur={d} size={24} weight={300} sp0={0.35} sp1={0.45} /></Black>);
const Card = (from, big, small) => (d) => <><Clip src="tr/graIgnite.mp4" from={from} />
  <Spaced text={big} dur={d} size={120} weight={800} sp0={0.02} sp1={0.04} y={46} color="#ffd9a0"
    sub={<Spaced text={small} dur={d} size={28} weight={500} sp0={0.25} sp1={0.3} y={60} color="#fff" />} /></>;
add(35.60, 36.56, Card(0, '12 м', 'высота опоры'));
add(36.64, 37.60, Card(30, '2 × 1,5 м', 'консоли, два светильника'));
add(37.68, 38.52, Card(60, '25 м', 'шаг — без тёмных пятен'));
add(38.60, 39.00, Card(86, '71 км', 'вся трасса'));
add(39.08, 39.28, Card(98, '0 кВт·ч', 'из сети'));
add(39.36, 39.52, Card(104, '100%', 'солнце'));
add(39.60, 41.56, (d) => <><Clip src="tr/gorgeF.mp4" from={80} />
  <Sequence from={fr(0.4)} durationInFrames={fr(0.9)}><Spaced text="свет" dur={27} size={56} weight={300} sp0={0.6} sp1={0.75} /></Sequence>
  <Sequence from={fr(1.4)}><Spaced text="в каждом метре" dur={17} size={56} weight={300} sp0={0.45} sp1={0.55} /></Sequence></>);
// --- дорога загорается под удары ---
add(41.68, 42.04, () => <Clip src="tr/shot3lit.mp4" from={95} />);
add(42.12, 42.60, () => <Clip src="tr/shot3lit.mp4" from={160} />);
add(42.68, 43.00, () => <Clip src="tr/shot3lit.mp4" from={230} />);
add(43.08, 43.44, () => <Clip src="tr/shot3lit.mp4" from={300} />);
// --- 3D-пролёт с засветом, строб, вспышка ---
const Ramp = ({d}) => { const f = useCurrentFrame(); const x = f/d; return <AbsoluteFill style={{background: '#fff', opacity: 0.45*x*x, mixBlendMode: 'screen'}} />; };
add(43.44, 46.32, (d) => <><Clip src="tr/gorgeF.mp4" from={200} /><Ramp d={d} /></>);
for (const [a, b] of [[46.36, 46.52], [46.56, 46.72], [46.76, 46.84], [46.88, 47.24]])
  add(a, b, () => <><Clip src="tr/gorgeF.mp4" from={fr(a - 43.44) + 200} /><AbsoluteFill style={{background: '#fff', opacity: 0.4, mixBlendMode: 'screen'}} /></>);
const Flash = ({d}) => { const f = useCurrentFrame(); return <AbsoluteFill style={{background: '#fff', opacity: 1 - 0.5*f/d}} />; };
add(47.24, 47.60, (d) => <Flash d={d} />);
// --- главный титр в тишине ---
const Hero = ({d}) => {
  const f = useCurrentFrame();
  const sc = f < 9 ? interpolate(f, [0, 9], [0.62, 1], {easing: Easing.out(Easing.cubic)}) : 1 + 0.07*(f - 9)/(d - 9);
  const fl = interpolate(f, [0, 10], [0.7, 0], {extrapolateRight: 'clamp'});
  return <AbsoluteFill>
    <Clip src="tr/gorgeF.mp4" from={330} filter="brightness(0.75)" />
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', transform: `scale(${sc})`}}>
      <div style={{fontFamily: F, fontWeight: 900, fontSize: 118, color: '#fff', textTransform: 'uppercase', letterSpacing: '0.01em', textAlign: 'center', lineHeight: 1.0,
        textShadow: '0 0 40px rgba(255,180,90,0.45)'}}>Свет на всей<br />трассе</div>
    </AbsoluteFill>
    <AbsoluteFill style={{background: '#fff', opacity: fl}} />
  </AbsoluteFill>;
};
add(47.60, 51.44, (d) => <Hero d={d} />);
// --- концевая карточка ---
add(51.60, 60.20, (d) => <><Smoke warm dur={d} />
  <Spaced text="Blue Carbon" dur={d} size={58} weight={600} sp0={0.25} sp1={0.42} y={44} color="#e9dcc8" fadeIn={40} />
  <Sequence from={fr(1.2)}><Spaced text="Автономное солнечное освещение Боомского ущелья" dur={d} size={26} weight={400} sp0={0.16} sp1={0.22} y={55} color="#cdbfa6" fadeIn={45} /></Sequence>
  <Sequence from={fr(2.0)}><Spaced text="км 101 — 172" dur={d} size={22} weight={400} sp0={0.4} sp1={0.5} y={61} color="#a89b84" fadeIn={45} /></Sequence></>);

const Grain = () => { const f = useCurrentFrame();
  return <AbsoluteFill style={{opacity: 0.08, mixBlendMode: 'overlay', backgroundImage: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' seed='${f % 40}'/></filter><rect width='600' height='600' filter='url(%23n)'/></svg>")`}} />; };

export const TrailerCut = ({letterbox = true, music = 'boom-trailer-music.wav'}) => (
  <AbsoluteFill style={{background: '#000'}}>
    {S.map(([a, b, el], i) => { const from = fr(a), d = Math.max(1, fr(b) - from);
      return <Sequence key={i} from={from} durationInFrames={d}>{el(d)}</Sequence>; })}
    <Grain />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 60%, rgba(0,0,0,0.5) 100%)'}} />
    {letterbox && <><div style={{position: 'absolute', left: 0, right: 0, top: 0, height: '12.2%', background: '#000'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: '12.2%', background: '#000'}} /></>}
    <Audio src={staticFile(music)} />
  </AbsoluteFill>
);
