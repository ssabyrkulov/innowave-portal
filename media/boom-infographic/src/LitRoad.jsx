import React from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, staticFile, useCurrentFrame, interpolate} from 'remotion';
import data from '../public/poles-shot3-km166.json';

// Кадр Earth Studio + сумерки + огни опор, загорающиеся волной вдаль.
// bg: шаблон имени кадров в public/ (например 'shots/shot3/shot3_{n}.jpeg'), без него — схематичный фон.
// Включение под музыку: на каждом ударе beats[i] (с) загорается следующий участок трассы до reach[i] м от старта.
const litBy = (d, t, beats, reach) => {
  if (!beats) return null;
  for (let i = 0; i < beats.length; i++) {
    if (d <= reach[i]) { const x = (t - beats[i]) / 0.12; return x <= 0 ? 0 : Math.min(1, x); }
  }
  return 0;
};
const flashOf = (t, beats) => {           // короткая вспышка яркости на ударе
  if (!beats) return 0;
  let v = 0; for (const b of beats) { const x = t - b; if (x >= 0 && x < 0.5) v = Math.max(v, 1 - x/0.5); }
  return v;
};
export const LitRoad = ({bg, pad = 3, still, video, beats, reach, audio}) => {
  const f = useCurrentFrame();
  const t = f / 30;
  const poles = data.frames[Math.min(f, data.frames.length - 1)].map(p => {
    const on = litBy(p.d, t, beats, reach); return on === null ? p : {...p, on};
  });
  const flash = flashOf(t, beats);
  const road = data.road[Math.min(f, data.road.length - 1)];
  const dusk = interpolate(f, [0, 30], [0.25, 1], {extrapolateRight: 'clamp'});
  const pts = road.filter(Boolean).map(p => p.join(',')).join(' ');
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {audio && <Audio src={staticFile(audio)} volume={(fr) => Math.min(1, Math.max(0, (360 - fr)/25))} />}
      {video ? (
        <OffthreadVideo src={staticFile(video)} muted
             style={{width: '100%', height: '100%', filter: `brightness(${1 - 0.62*dusk}) saturate(${1 - 0.5*dusk}) contrast(1.05)`}} />
      ) : bg ? (
        <Img src={staticFile(still || bg.replace('{n}', String(f).padStart(pad, '0')))}
             style={{width: '100%', height: '100%', filter: `brightness(${1 - 0.62*dusk}) saturate(${1 - 0.5*dusk}) contrast(1.05)`}} />
      ) : (
        <AbsoluteFill style={{background: 'linear-gradient(#1b2a44 0%, #2a3550 28%, #3a3a3f 30%, #232428 100%)'}}>
          <svg width={1920} height={1080}>
            <polyline points={pts} fill="none" stroke="#6b6f78" strokeWidth={6} strokeLinejoin="round" />
          </svg>
        </AbsoluteFill>
      )}
      {/* синие сумерки + виньетка */}
      <AbsoluteFill style={{background: '#14284d', mixBlendMode: 'multiply', opacity: 0.5*dusk}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(0,0,0,0.55) 100%)'}} />
      {/* освещённая дорога: тот же кадр, но светлый и холодный, показан только там, куда светят опоры (маска) */}
      {video && (() => {
        const polys = poles.filter(p => p.on > 0).flatMap(p => p.q.map(q =>
          `<polygon points='${q.map(v => v.join(',')).join(' ')}' fill='white' fill-opacity='${p.on}'/>`)).join('');
        const spots = poles.filter(p => p.on > 0).flatMap(p => p.p.map(([x, y]) =>
          `<ellipse cx='${x}' cy='${y}' rx='${p.k*16}' ry='${p.k*10}' fill='url(%23g)' opacity='${p.on}'/>`)).join('');
        const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='1920' height='1080'><defs>` +
          `<filter id='b'><feGaussianBlur stdDeviation='3.5'/></filter>` +
          `<radialGradient id='g'><stop offset='0' stop-color='white' stop-opacity='0.35'/><stop offset='1' stop-color='white' stop-opacity='0'/></radialGradient>` +
          `</defs><g filter='url(%23b)'>${polys}${spots}</g></svg>`;
        const mask = `url("data:image/svg+xml;utf8,${svg}")`;
        return (
          <AbsoluteFill style={{filter: `brightness(${1 + 0.18*flash})`, WebkitMaskImage: mask, maskImage: mask, WebkitMaskSize: '100% 100%', maskSize: '100% 100%'}}>
            <OffthreadVideo src={staticFile(video)} muted style={{width: '100%', height: '100%', filter: 'brightness(0.85) sepia(0.65) saturate(1.1) contrast(1.05)'}} />
            <AbsoluteFill style={{background: '#ffb347', mixBlendMode: 'overlay', opacity: 0.3}} />
          </AbsoluteFill>
        );
      })()}
      {/* опоры: мачта, консоли, светильники (сверху не светят), солнечная панель */}
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        {poles.map((p, i) => {
          const [x0, y0, x1, y1] = p.m, w = Math.max(p.k*0.25, 0.8);
          return (
            <g key={i}>
              <line x1={x0} y1={y0} x2={x1} y2={y1} stroke="#b9c0cc" strokeOpacity={0.7} strokeWidth={w} />
              {p.l.map(([lx, ly], k) => <g key={k}>
                <line x1={x1} y1={y1} x2={lx} y2={ly} stroke="#b9c0cc" strokeOpacity={0.7} strokeWidth={w*0.8} />
                <circle cx={lx} cy={ly} r={Math.max(p.k*0.35, 0.7)} fill="#d7dce4" fillOpacity={0.8} />
              </g>)}
              <polygon points={p.pn.map(v => v.join(',')).join(' ')} fill="#20345e" stroke="#8fa6cf" strokeWidth={Math.max(p.k*0.08, 0.4)} strokeOpacity={0.8} />
            </g>
          );
        })}
      </svg>
      {!bg && !video && <div style={{position: 'absolute', right: 24, bottom: 16, color: 'rgba(255,255,255,0.7)', font: '500 20px Inter, sans-serif'}}>Google Earth</div>}
    </AbsoluteFill>
  );
};
