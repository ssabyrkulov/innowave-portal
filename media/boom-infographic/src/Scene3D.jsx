import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import d3 from '../public/scene3d-shot3-km166.json';
import d2 from '../public/scene3d-shot2-km136.json';
import dg from '../public/scene3d-gorge-high.json';
const SCENES = {'shot3-km166': d3, 'shot2-km136': d2, 'gorge-high': dg};
let data = d2;

// Стилизованная ночная модель Боома: рельеф по карте высот, изолинии, дорога и опоры.
const terrainMat = new THREE.ShaderMaterial({
  uniforms: {uFogNear: {value: 3000}, uFogFar: {value: 16000}, uStyle: {value: 0}, uH0: {value: 1400}, uCam: {value: new THREE.Vector3()}, uDusk: {value: 0}},
  vertexShader: `
    varying vec3 vPos; varying vec3 vN; varying float vDepth;
    void main(){ vPos = position; vN = normal;
      vec4 mv = modelViewMatrix*vec4(position,1.0); vDepth = -mv.z; gl_Position = projectionMatrix*mv; }`,
  fragmentShader: `
    uniform float uFogNear, uFogFar, uH0, uDusk; uniform int uStyle; uniform vec3 uCam;
    varying vec3 vPos; varying vec3 vN; varying float vDepth;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7)))*43758.5453); }
    float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0-2.0*f);
      return mix(mix(hash(i), hash(i+vec2(1,0)), u.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), u.x), u.y); }
    float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a*vnoise(p); p = p*2.03 + 17.0; a *= 0.5; } return s; }
    // «эрозия»: шум, вытянутый вдоль линии стока склона
    float rock(vec2 p, vec2 g){ vec2 q = vec2(dot(p, vec2(-g.y, g.x))/5.0, dot(p, g)/38.0);
      float r = 1.0 - abs(2.0*fbm(p/60.0) - 1.0); return fbm(q)*0.35 + fbm(p/14.0)*0.25 + r*r*0.4; }
    vec3 cinema(vec3 n){
      float slope = clamp(1.0 - n.y, 0.0, 1.0);
      vec2 g = length(n.xz) > 1e-3 ? normalize(n.xz) : vec2(0.0, 1.0);
      vec2 p = vPos.xz; float e = 4.0;
      float d = length(vPos - uCam);
      float near = 1.0 - smoothstep(2500.0, 9000.0, d);
      float h0 = rock(p, g), hx = rock(p + vec2(e, 0.0), g), hz = rock(p + vec2(0.0, e), g);
      float bump = (0.5 + 2.2*smoothstep(0.05, 0.5, slope))*near;
      vec3 nd = normalize(n - vec3(hx-h0, 0.0, hz-h0)/e*bump*6.0);
      float alt = vPos.y + uH0;
      float tone = 0.5 + 1.1*(h0 - 0.5) + 0.35*(fbm(p/600.0) - 0.5);
      vec3 alb = mix(vec3(0.075,0.08,0.085), vec3(0.24,0.24,0.235), clamp(tone, 0.0, 1.0));
      alb = mix(alb, vec3(0.16,0.155,0.13), (1.0 - smoothstep(0.12, 0.4, slope))*smoothstep(2700.0, 1600.0, alt)*0.5);
      float snow = smoothstep(3000.0, 3400.0, alt + (fbm(p/180.0) - 0.5)*600.0) * smoothstep(0.85, 0.35, slope + (h0 - 0.5)*0.6);
      alb = mix(alb, vec3(0.78,0.80,0.83), snow);
      vec3 L = normalize(vec3(-0.8, 0.38, 0.3));
      float sun = max(dot(nd, L), 0.0), sun0 = max(dot(n, L), 0.0), sky = 0.5 + 0.5*nd.y;
      sun = sun*smoothstep(0.0, 0.25, sun0);            // мягкая «тень» на склонах от солнца
      vec3 day = alb*(0.32*sky*vec3(0.9,0.95,1.0) + 1.45*sun*vec3(1.0,0.97,0.92));
      vec3 dusk = alb*(0.55*sky*vec3(0.55,0.68,1.0) + 0.75*sun*vec3(0.55,0.68,1.0));
      vec3 col = mix(day, dusk, uDusk);
      float hf = mix(1.0, 0.35, smoothstep(1300.0, 4200.0, alt));
      float fog = 1.0 - exp(-d*hf/(uDusk > 0.5 ? 16000.0 : 12000.0));
      vec3 fogC = mix(vec3(0.58,0.62,0.66), vec3(0.11,0.14,0.20), uDusk);
      return mix(col, fogC, clamp(fog, 0.0, 0.95));
    }
    void main(){
      vec3 n = normalize(vN); if (n.y < 0.0) n = -n;
      float moon = max(dot(n, normalize(vec3(-0.6, 0.45, 0.65))), 0.0);
      float sun = max(dot(n, normalize(vec3(-0.5, 0.7, 0.5))), 0.0);
      float slope = clamp(1.0 - n.y, 0.0, 1.0);
      float y = vPos.y; float w = fwidth(y);
      float l1 = 1.0 - smoothstep(0.0, w*1.1, abs(fract(y/20.0 + 0.5) - 0.5)*20.0);
      float l2 = 1.0 - smoothstep(0.0, w*1.4, abs(fract(y/100.0 + 0.5) - 0.5)*100.0);
      vec2 q = vPos.xz / 120.0; vec2 wq = fwidth(q);
      vec2 g2 = 1.0 - smoothstep(vec2(0.0), wq*1.0, abs(fract(q + 0.5) - 0.5));
      float wire = max(g2.x, g2.y);
      float hN = clamp((y + 100.0) / 1300.0, 0.0, 1.0);
      vec3 col; vec3 fogC;
      if (uStyle == 0) {            // A: ночная топокарта
        col = mix(vec3(0.012,0.017,0.034), vec3(0.20,0.25,0.38), pow(moon, 1.6));
        col += vec3(0.02,0.03,0.05)*slope + vec3(0.08,0.16,0.32)*(0.35*l1 + 0.9*l2);
        fogC = vec3(0.008,0.012,0.022);
      } else if (uStyle == 1) {     // B: голограмма / каркас
        col = vec3(0.0,0.01,0.02) + vec3(0.0,0.05,0.07)*moon;
        col += vec3(0.05,0.65,0.85)*0.55*wire*(0.4 + 0.6*moon);
        fogC = vec3(0.0,0.0,0.01);
      } else if (uStyle == 2) {     // C: макет из гипса (день)
        col = vec3(0.80,0.81,0.83)*(0.45 + 0.6*sun);
        col -= vec3(0.10)*l2*0.6;
        fogC = vec3(0.86,0.88,0.91);
      } else if (uStyle == 3) {     // D: лунный реализм
        vec3 low = vec3(0.10,0.12,0.08), mid = vec3(0.16,0.13,0.10), top = vec3(0.55,0.58,0.65);
        vec3 base = hN < 0.6 ? mix(low, mid, hN/0.6) : mix(mid, top, (hN-0.6)/0.4);
        col = base*(0.25 + 1.5*pow(moon, 1.2))*vec3(0.8,0.9,1.2);
        fogC = vec3(0.02,0.03,0.06);
      } else if (uStyle == 5) {     // F: кино-реализм
        gl_FragColor = vec4(cinema(n), 1.0); return;
      } else {                      // E: золото на чёрном
        col = vec3(0.012)*(0.5 + moon);
        col += vec3(0.85,0.62,0.25)*(0.18*l1 + 0.75*l2)*(0.35 + 0.65*moon);
        fogC = vec3(0.0);
      }
      float fog = smoothstep(uFogNear, uFogFar, vDepth);
      col = mix(col, fogC, fog);
      gl_FragColor = vec4(col, 1.0);
    }`,
  side: THREE.DoubleSide,
});

// процедурные скалы поверх реальной карты высот (только для стиля F); у дороги — без изменений
const hsh = (x, y) => { const s = Math.sin(x*127.1 + y*311.7)*43758.5453; return s - Math.floor(s); };
const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), fx = x-i, fy = y-j, u = fx*fx*(3-2*fx), v = fy*fy*(3-2*fy);
  const a = hsh(i, j), b = hsh(i+1, j), c = hsh(i, j+1), d = hsh(i+1, j+1); return a + (b-a)*u + (c-a)*v + (a-b-c+d)*u*v; };
const ridged = (x, z) => { let s = 0, a = 0.55, f = 1/650, w = 1;
  for (let o = 0; o < 5; o++) { let r = 1 - Math.abs(2*vn(x*f + o*7.1, z*f - o*3.3) - 1); r *= r; s += a*r*w; w = Math.min(1, r*1.6); a *= 0.5; f *= 2.05; }
  return s; };
const crag = (pos, n, step, mask, amp) => {
  const h = (i, j) => pos[3*(j*n+i)+1], out = Float32Array.from(pos);
  for (let j = 1; j < n-1; j++) for (let i = 1; i < n-1; i++) {
    const k = 3*(j*n+i), sl = Math.hypot(h(i+1, j)-h(i-1, j), h(i, j+1)-h(i, j-1))/(2*step);
    const m = mask ? mask[j*n+i] : 1; if (m <= 0) continue;
    out[k+1] += (ridged(pos[k], pos[k+2]) - 0.35)*amp*(0.35 + Math.min(1, sl*1.3))*m;
  }
  return out;
};
const roadMask = (n, step, half) => {
  const m = new Float32Array(n*n).fill(1), R = data.road;
  for (let k = 0; k < R.length/6; k++) {
    const cx = (R[6*k] + R[6*k+3])/2, cz = (R[6*k+2] + R[6*k+5])/2, ci = Math.round((cx+half)/step), cj = Math.round((-cz+half)/step);
    for (let j = cj-8; j <= cj+8; j++) for (let i = ci-8; i <= ci+8; i++) {
      if (i < 0 || j < 0 || i >= n || j >= n) continue;
      const d = Math.hypot((-half + i*step) - cx, (half - j*step) - cz), t = Math.min(1, Math.max(0, (d-60)/240));
      m[j*n+i] = Math.min(m[j*n+i], t*t*(3-2*t));
    }
  }
  return m;
};
let cragOn = false;
const Terrain = () => {
  const geo = useMemo(() => {
    const n = data.grid, g = new THREE.BufferGeometry();
    const step = 40, half = (n-1)/2*step;
    g.setAttribute('position', new THREE.Float32BufferAttribute(cragOn ? crag(data.terrain, n, step, roadMask(n, step, half), 110) : data.terrain, 3));
    const idx = [];
    for (let j = 0; j < n-1; j++) for (let i = 0; i < n-1; i++) {
      const a = j*n+i, b = a+1, c = a+n, d = c+1; idx.push(a, c, b, b, c, d);
    }
    g.setIndex(idx); g.computeVertexNormals();
    let o = null;
    if (data.ogrid) {
      const m = data.ogrid; o = new THREE.BufferGeometry();
      o.setAttribute('position', new THREE.Float32BufferAttribute(cragOn ? crag(data.outer, m, 250, null, 160) : data.outer, 3));
      const ix = [];
      for (let j = 0; j < m-1; j++) for (let i = 0; i < m-1; i++) { const a = j*m+i, b = a+1, c = a+m, d = c+1; ix.push(a, c, b, b, c, d); }
      o.setIndex(ix); o.computeVertexNormals();
    }
    return {g, o};
  }, [cragOn]);
  return <><mesh geometry={geo.g} material={terrainMat} />{geo.o && <mesh geometry={geo.o} material={terrainMat} />}</>;
};

const Road = ({reach, flash}) => {
  const {geo, glow} = useMemo(() => {
    const m = data.roadDist.length, R = data.road;
    const mk = (scale) => {
      const g = new THREE.BufferGeometry(), pos = [], side = [], dist = [];
      for (let k = 0; k < m; k++) {
        const L = R.slice(6*k, 6*k+3), Rr = R.slice(6*k+3, 6*k+6);
        const c = [0, 1, 2].map(i => (L[i] + Rr[i]) / 2), d = [0, 1, 2].map(i => (Rr[i] - L[i]) / 2);
        for (const sg of [-1, 1]) { pos.push(...[0, 1, 2].map(i => c[i] + sg*d[i]*scale + (i === 1 ? 3 : 0))); side.push(sg); dist.push(data.roadDist[k]); }
      }
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('side', new THREE.Float32BufferAttribute(side, 1));
      g.setAttribute('dist', new THREE.Float32BufferAttribute(dist, 1));
      const idx = []; for (let k = 0; k < m-1; k++) { const a = 2*k; idx.push(a, a+2, a+1, a+1, a+2, a+3); }
      g.setIndex(idx); return g;
    };
    return {geo: mk(1), glow: mk(9)};
  }, []);
  const vs = `attribute float dist; attribute float side; varying float vD; varying float vS;
    void main(){ vD = dist; vS = side; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} `;
  const mat = useMemo(() => new THREE.ShaderMaterial({
    uniforms: {uReach: {value: 0}, uFlash: {value: 0}}, vertexShader: vs, side: THREE.DoubleSide,
    fragmentShader: `uniform float uReach, uFlash; varying float vD;
      void main(){ float on = 1.0 - smoothstep(uReach - 60.0, uReach, vD);
        vec3 off = vec3(0.16,0.17,0.22); vec3 lit = vec3(1.0,0.74,0.34)*(1.0 + 0.5*uFlash);
        gl_FragColor = vec4(mix(off, lit, on), 1.0);}`,
    polygonOffset: true, polygonOffsetFactor: -4,
  }), []);
  const gmat = useMemo(() => new THREE.ShaderMaterial({
    uniforms: {uReach: {value: 0}, uFlash: {value: 0}}, vertexShader: vs, side: THREE.DoubleSide,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    fragmentShader: `uniform float uReach, uFlash; varying float vD; varying float vS;
      void main(){ float on = 1.0 - smoothstep(uReach - 60.0, uReach, vD);
        float a = pow(1.0 - abs(vS), 2.0) * on * (0.35 + 0.4*uFlash);
        gl_FragColor = vec4(vec3(1.0,0.62,0.25)*a, 1.0);}`,
  }), []);
  mat.uniforms.uReach.value = gmat.uniforms.uReach.value = reach;
  mat.uniforms.uFlash.value = gmat.uniforms.uFlash.value = flash;
  return <><mesh geometry={geo} material={mat} /><mesh geometry={glow} material={gmat} /></>;
};

const Poles = ({reach}) => {
  const {mast, panel} = useMemo(() => {
    const mast = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.4, 0.5, 12, 6), new THREE.MeshBasicMaterial({color: '#9aa3b5'}), data.poles.length);
    const panel = new THREE.InstancedMesh(new THREE.BoxGeometry(2.0, 0.15, 1.1), new THREE.MeshBasicMaterial({color: '#3d6bd1'}), data.poles.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion();
    data.poles.forEach(([x, y, z], i) => {
      m.makeTranslation(x, y + 6, z); mast.setMatrixAt(i, m);
      q.setFromEuler(new THREE.Euler(-0.7, 0, 0)); m.compose(new THREE.Vector3(x, y + 12.6, z), q, new THREE.Vector3(1, 1, 1)); panel.setMatrixAt(i, m);
    });
    return {mast, panel};
  }, []);
  return <><primitive object={mast} /><primitive object={panel} /></>;
};

const Cam = ({f, fov}) => {
  const {camera} = useThree();
  const c = data.cams[Math.min(f, data.cams.length - 1)];
  const [px, py, pz, rx, ry, rz, dx, dy, dz, fx, fy, fz] = c;
  camera.position.set(px, py, pz);
  const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(rx, ry, rz), new THREE.Vector3(-dx, -dy, -dz), new THREE.Vector3(-fx, -fy, -fz));
  camera.quaternion.setFromRotationMatrix(m);
  terrainMat.uniforms.uCam.value.set(px, py, pz);
  camera.fov = fov; camera.near = 5; camera.far = 80000; camera.updateProjectionMatrix();
  return null;
};

const reachAt = (t, beats, reach, r0) => {   // на каждом ударе свет «прыгает» до следующей отметки
  let r = r0;
  beats.forEach((b, i) => { const x = Math.min(1, Math.max(0, (t - b) / 0.15)); if (x > 0) r = (i ? reach[i-1] : r0) + (reach[i] - (i ? reach[i-1] : r0)) * x; });
  return r;
};
export const Scene3D = ({shot = 'gorge-high', fov = 30, beats = [], reach = [], r0 = -99999, audio, style = 0, dusk = 0, letterbox = false}) => {
  data = SCENES[shot]; terrainMat.uniforms.uStyle.value = style; terrainMat.uniforms.uH0.value = data.h0 || 1400; terrainMat.uniforms.uDusk.value = dusk; cragOn = style === 5;
  const bgs = ['linear-gradient(#020409, #0a1020)', 'linear-gradient(#000, #001018)', 'linear-gradient(#dfe5ee, #c9d2df)', 'linear-gradient(#03060f, #0d1630)', '#000', dusk ? 'linear-gradient(#05080f 0%, #141c2b 55%, #1c2535 100%)' : 'linear-gradient(#7d858d 0%, #9ba2a9 55%, #a6adb3 100%)'];
  const f = useCurrentFrame(); const {width, height} = useVideoConfig(); const t = f / 30;
  const r = beats.length ? reachAt(t, beats, reach, r0) : 99999;
  let flash = 0; for (const b of beats) { const x = t - b; if (x >= 0 && x < 0.5) flash = Math.max(flash, 1 - x/0.5); }
  return (
    <AbsoluteFill style={{background: bgs[style]}}>
      {audio && <Audio src={staticFile(audio)} volume={(fr) => Math.min(1, Math.max(0, (450 - fr)/30))} />}
      <ThreeCanvas width={width} height={height} linear flat>
        <Cam f={f} fov={fov} />
        <Terrain />
        <Road reach={r} flash={flash} />
        <Poles />
      </ThreeCanvas>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.6) 100%)'}} />
      {style === 5 && <AbsoluteFill style={{opacity: 0.09, mixBlendMode: 'overlay', backgroundImage: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' seed='${f % 50}'/></filter><rect width='600' height='600' filter='url(%23n)'/></svg>")`}} />}
      {letterbox && <><div style={{position: 'absolute', left: 0, right: 0, top: 0, height: '12.2%', background: '#000'}} /><div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: '12.2%', background: '#000'}} /></>}
    </AbsoluteFill>
  );
};
