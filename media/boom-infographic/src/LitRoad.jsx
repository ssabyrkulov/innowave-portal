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
        {poles.map(([x, y, r, lit, bx, by], i) => {
          if (lit <= 0) return null;
          const s = Math.max(r, 0.6);           // r = высота опоры (10 м) в пикселях
          return (
            <g key={i} opacity={lit}>
              {bx != null && <ellipse cx={bx} cy={by} rx={s*1.1 + 2} ry={s*0.45 + 1} fill="url(#pool)" />}
              <circle cx={x} cy={y} r={s*0.35 + 2.5} fill="url(#halo)" />
              <circle cx={x} cy={y} r={Math.min(s*0.06 + 1, 4)} fill="#fffbe8" />
            </g>
          );
        })}
      </svg>
      {!bg && !video && <div style={{position: 'absolute', right: 24, bottom: 16, color: 'rgba(255,255,255,0.7)', font: '500 20px Inter, sans-serif'}}>Google Earth</div>}
    </AbsoluteFill>
  );
};
