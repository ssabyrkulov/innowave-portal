import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, interpolate} from 'remotion';
import data from '../public/poles-shot3-km166.json';

// Кадр Earth Studio + сумерки + огни опор, загорающиеся волной вдаль.
// bg: шаблон имени кадров в public/ (например 'shots/shot3/shot3_{n}.jpeg'), без него — схематичный фон.
export const LitRoad = ({bg, pad = 3, still, video}) => {
  const f = useCurrentFrame();
  const poles = data.frames[Math.min(f, data.frames.length - 1)];
  const road = data.road[Math.min(f, data.road.length - 1)];
  const dusk = interpolate(f, [0, 30], [0.25, 1], {extrapolateRight: 'clamp'});
  const pts = road.filter(Boolean).map(p => p.join(',')).join(' ');
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {video ? (
        <OffthreadVideo src={staticFile(video)} muted
             style={{width: '100%', height: '100%', filter: `brightness(${1 - 0.5*dusk}) saturate(${1 - 0.4*dusk}) contrast(1.05)`}} />
      ) : bg ? (
        <Img src={staticFile(still || bg.replace('{n}', String(f).padStart(pad, '0')))}
             style={{width: '100%', height: '100%', filter: `brightness(${1 - 0.5*dusk}) saturate(${1 - 0.4*dusk}) contrast(1.05)`}} />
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
      {/* огни */}
      <svg width={1920} height={1080} style={{position: 'absolute', mixBlendMode: 'screen'}}>
        <defs>
          <radialGradient id="halo"><stop offset="0" stopColor="#fff4d0" stopOpacity="1" />
            <stop offset="0.25" stopColor="#ffc95a" stopOpacity="0.55" /><stop offset="1" stopColor="#ff9a2a" stopOpacity="0" /></radialGradient>
          <radialGradient id="pool"><stop offset="0" stopColor="#ffd27a" stopOpacity="0.5" />
            <stop offset="1" stopColor="#ffb040" stopOpacity="0" /></radialGradient>
        </defs>
        {poles.map(([[x0, y0, x1, y1], r, lit, lamps, pools], i) => {
          const s = Math.max(r, 0.6);           // r = высота опоры (12 м) в пикселях
          return (
            <g key={i}>
              {/* мачта по разделительной и две консоли */}
              <line x1={x0} y1={y0} x2={x1} y2={y1} stroke="#8a8f99" strokeOpacity={0.55} strokeWidth={Math.max(s*0.03, 1)} />
              {lamps.map(([lx, ly], k) => <line key={k} x1={x1} y1={y1} x2={lx} y2={ly} stroke="#8a8f99" strokeOpacity={0.55} strokeWidth={Math.max(s*0.025, 0.8)} />)}
              <g opacity={lit}>
                {pools.map(([px, py], k) => <ellipse key={k} cx={px} cy={py} rx={s*0.75 + 2} ry={s*0.32 + 1} fill="url(#pool)" />)}
                {lamps.map(([lx, ly], k) => <g key={k}>
                  <circle cx={lx} cy={ly} r={s*0.25 + 2} fill="url(#halo)" />
                  <circle cx={lx} cy={ly} r={Math.min(s*0.05 + 0.9, 3.5)} fill="#fffbe8" />
                </g>)}
              </g>
            </g>
          );
        })}
      </svg>
      {!bg && !video && <div style={{position: 'absolute', right: 24, bottom: 16, color: 'rgba(255,255,255,0.7)', font: '500 20px Inter, sans-serif'}}>Google Earth</div>}
    </AbsoluteFill>
  );
};
