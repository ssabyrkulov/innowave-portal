import React, {useMemo, useEffect} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

// Опора по паспорту Blue Carbon BCT-SESM-1.0 (24 В, «Municipal Street Light»), поставленная по оси дороги:
//  • голова светильника 1117,8 × 323,8 × 109,4 мм, 480 LED в 4 модулях, радиатор с продольными рёбрами;
//  • сверху сдвоенная панель 1670 × 1212 мм, под ней отсеки аккумулятора LiFePO₄ 24 В / 100 А·ч;
//  • мачта 12 м, два изогнутых кронштейна вылетом 1,5 м (по проекту — два светильника на опоре), шаг 25 м.
// Освещение дороги считается аналитически (E = I(γ,C)·cos³γ / h²), чтобы картина между опорами была честной.
const SPACING = 25, H = 12, ARM = 1.5, ARM_Y = 11.3;
const LH = {L: 1.118, W: 0.324, T: 0.109};
const WARM = new THREE.Color('#ffc78a');
const ease = Easing.inOut(Easing.cubic);
const k01 = (f, a, b, e = ease) => interpolate(f, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: e});

const canvasTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };

// монокристаллические ячейки 6 × 10 на каждой из двух панелей
const cellsTex = () => canvasTex(512, 768, (g, w, h) => {
  g.fillStyle = '#d8dde3'; g.fillRect(0, 0, w, h);
  const cols = 6, rows = 10, m = 10, cw = (w - 2*m)/cols, ch = (h - 2*m)/rows;
  for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
    const x = m + i*cw + 2, y = m + j*ch + 2; const gr = g.createLinearGradient(x, y, x + cw, y + ch);
    gr.addColorStop(0, '#16203a'); gr.addColorStop(1, '#0b1226'); g.fillStyle = gr;
    g.beginPath(); g.moveTo(x + 6, y); g.lineTo(x + cw - 10, y); g.lineTo(x + cw - 4, y + 6); g.lineTo(x + cw - 4, y + ch - 10); g.lineTo(x + cw - 10, y + ch - 4);
    g.lineTo(x + 6, y + ch - 4); g.lineTo(x, y + ch - 10); g.lineTo(x, y + 6); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(170,185,210,0.28)'; g.lineWidth = 1;
    for (let k = 1; k < 5; k++) { g.beginPath(); g.moveTo(x + k*(cw - 4)/5, y); g.lineTo(x + k*(cw - 4)/5, y + ch - 4); g.stroke(); }
  }
});
// LED-модуль: 10 × 12 = 120 светодиодов, 4 модуля = 480
const ledTex = (on) => canvasTex(300, 384, (g, w, h) => {
  g.fillStyle = on ? '#000' : '#e9e7e0'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 10; i++) for (let j = 0; j < 12; j++) {
    const x = 22 + i*28.5, y = 24 + j*30.5;
    if (on) { const r = g.createRadialGradient(x, y, 0, x, y, 13); r.addColorStop(0, '#fff'); r.addColorStop(0.35, '#ffe2b0'); r.addColorStop(1, 'rgba(255,190,120,0)'); g.fillStyle = r; g.fillRect(x - 14, y - 14, 28, 28); }
    else { g.fillStyle = '#c9cbcf'; g.fillRect(x - 9, y - 9, 18, 18); g.fillStyle = '#f2d77a'; g.beginPath(); g.arc(x, y, 6.5, 0, 7); g.fill(); }
  }
});
const asphaltTex = () => canvasTex(512, 512, (g, w, h) => {
  g.fillStyle = '#3a3b3e'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 12000; i++) { const v = 40 + Math.random()*50; g.fillStyle = `rgb(${v},${v},${v + 2})`; g.fillRect(Math.random()*w, Math.random()*h, 1.5, 1.5); }
});
const labelTex = (text, color = '#ffb658', size = 64) => canvasTex(1024, 128, (g, w, h) => {
  g.clearRect(0, 0, w, h); g.font = `600 ${size}px Inter, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = color; g.shadowColor = 'rgba(0,0,0,0.85)'; g.shadowBlur = 14; g.fillText(text, w/2, h/2);
});
const glowTex = () => canvasTex(128, 128, (g, w, h) => { const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(255,230,190,1)'); r.addColorStop(0.25, 'rgba(255,190,120,0.45)'); r.addColorStop(1, 'rgba(255,170,90,0)'); g.fillStyle = r; g.fillRect(0, 0, w, h); });

// ---------- фотометрия: общий кусок GLSL для дороги и обочин
const MAXL = 24;
const LAMP_GLSL = `
uniform vec4 uLamps[${MAXL}]; uniform int uNL; uniform float uOn, uGain, uHeat; uniform vec3 uWarm;
float lampE(vec3 p){
  float E = 0.0;
  for (int i = 0; i < ${MAXL}; i++) { if (i >= uNL) break;
    vec4 L = uLamps[i]; float h = L.y - p.y; float dx = (p.x - L.x) * L.w; float dz = p.z - L.z;
    float rho = length(vec2(dx, dz)); float g = atan(rho, h); float C = atan(abs(dx), abs(dz));
    float cut = smoothstep(radians(78.0), radians(66.0), g);
    float sg = sin(g); float f = 0.55 + 1.6*sg*sg*cos(C)*cos(C) + 0.35*sg*sg*sin(C)*sin(C);
    f *= dx < 0.0 ? 0.45 : 1.0; float cg = cos(g);
    E += f * cut * cg*cg*cg / (h*h); }
  return E * 85.0;
}
vec3 heat(float e){ e = clamp(e, 0.0, 1.0);
  vec3 c = mix(vec3(0.05,0.10,0.35), vec3(0.10,0.55,0.75), smoothstep(0.0, 0.35, e));
  c = mix(c, vec3(0.35,0.80,0.45), smoothstep(0.35, 0.6, e)); c = mix(c, vec3(1.0,0.85,0.30), smoothstep(0.6, 0.85, e));
  return mix(c, vec3(1.0,0.55,0.25), smoothstep(0.85, 1.0, e)); }
`;
const withLamps = (mat, U) => { mat.onBeforeCompile = (sh) => {
  Object.assign(sh.uniforms, U);
  sh.vertexShader = 'varying vec3 vWP;\n' + sh.vertexShader.replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWP = (modelMatrix*vec4(transformed,1.0)).xyz;');
  sh.fragmentShader = 'varying vec3 vWP;\n' + LAMP_GLSL + sh.fragmentShader
    .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nfloat lE = lampE(vWP); reflectedLight.directDiffuse += diffuseColor.rgb * uWarm * lE * uOn * uGain;')
    .replace('#include <dithering_fragment>', '#include <dithering_fragment>\nif (uHeat > 0.0 && abs(vWP.x) < 10.8 && abs(vWP.x) > 0.62) { float e = lampE(vWP); vec3 hc = heat(e); float iso = abs(fract(e*10.0) - 0.5); hc *= 0.82 + 0.18*smoothstep(0.0, 0.08, iso); gl_FragColor.rgb = mix(gl_FragColor.rgb, hc, uHeat*0.85); }');
}; mat.customProgramCacheKey = () => 'lamps'; return mat; };

const SkyDome = ({top, mid, bottom}) => {
  const mat = useMemo(() => new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {uTop: {value: new THREE.Color()}, uMid: {value: new THREE.Color()}, uBot: {value: new THREE.Color()}},
    vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `uniform vec3 uTop, uMid, uBot; varying vec3 vP; void main(){ float y = vP.y;
      vec3 c = y > 0.0 ? mix(uMid, uTop, pow(clamp(y, 0.0, 1.0), 0.6)) : mix(uMid, uBot, clamp(-y*4.0, 0.0, 1.0)); gl_FragColor = vec4(c, 1.0); }`}), []);
  mat.uniforms.uTop.value.set(top); mat.uniforms.uMid.value.set(mid); mat.uniforms.uBot.value.set(bottom);
  return <mesh material={mat} renderOrder={-1}><sphereGeometry args={[900, 32, 16]} /></mesh>;
};
const Env = ({intensity}) => {
  const {gl, scene} = useThree();
  useEffect(() => { const pm = new THREE.PMREMGenerator(gl); const t = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environment = t; return () => t.dispose(); }, [gl, scene]);
  scene.environmentIntensity = intensity;
  return null;
};

// склоны ущелья: два хребта вдоль дороги
const Mountains = ({color}) => {
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry(); const pos = [], idx = []; const NZ = 120, NX = 40;
    const n = (x, z) => Math.sin(x*0.013 + z*0.007)*0.5 + Math.sin(z*0.021 - x*0.004 + 1.3)*0.35 + Math.sin(z*0.057 + x*0.03)*0.15;
    for (const side of [-1, 1]) { const base = pos.length/3;
      for (let i = 0; i <= NZ; i++) for (let j = 0; j <= NX; j++) {
        const z = -900 + i*15, d = 30 + j*12, x = side*d;
        const y = Math.max(-1, (d - 40)*1.1*(0.75 + 0.45*n(x, z)) + 25*n(z, x)*(d > 60 ? 1 : 0)) - 0.4;
        pos.push(x, y, z); }
      for (let i = 0; i < NZ; i++) for (let j = 0; j < NX; j++) { const a = base + i*(NX + 1) + j, b = a + NX + 1;
        side > 0 ? idx.push(a, b, a + 1, a + 1, b, b + 1) : idx.push(a, a + 1, b, a + 1, b + 1, b); } }
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; }, []);
  return <mesh geometry={geo}><meshStandardMaterial color={color} roughness={1} flatShading side={THREE.DoubleSide} /></mesh>;
};

// ---------- голова светильника (локально: длина по +x от крепления, LED смотрят вниз)
const LampHead = ({mats, on = [0, 0, 0, 0], ex = 0, glow = 0, stub = false}) => {
  const body = useMemo(() => {
    const s = new THREE.Shape(); const L = LH.L, w = LH.W/2, r1 = 0.15, r0 = 0.05, x0 = 0.18;
    s.moveTo(x0 + r0, -w); s.lineTo(L - r1, -w); s.quadraticCurveTo(L, -w, L, -w + r1); s.lineTo(L, w - r1); s.quadraticCurveTo(L, w, L - r1, w);
    s.lineTo(x0 + r0, w); s.quadraticCurveTo(x0, w, x0, w - r0); s.lineTo(x0, -w + r0); s.quadraticCurveTo(x0, -w, x0 + r0, -w);
    const mk = (d, b) => { const g = new THREE.ExtrudeGeometry(s, {depth: d, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 3, curveSegments: 16}); g.rotateX(Math.PI/2); return g; };
    const t = new THREE.Shape(); t.moveTo(0, -0.055); t.lineTo(0.12, -0.065); t.quadraticCurveTo(0.17, -0.1, 0.22, -0.13); t.lineTo(0.22, 0.13); t.quadraticCurveTo(0.17, 0.1, 0.12, 0.065); t.lineTo(0, 0.055); t.closePath();
    const tail = new THREE.ExtrudeGeometry(t, {depth: 0.06, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 2}); tail.rotateX(Math.PI/2); tail.translate(0, 0.03, 0);
    return {low: mk(0.045, 0.008), top: mk(0.03, 0.012), tail};
  }, []);
  const up = 0.3*ex, dn = 0.25*ex, dn2 = 0.55*ex;
  return <group>
    <mesh geometry={body.tail} material={mats.frame} castShadow />
    {[-0.03, 0.03].map(z => <mesh key={z} position={[0.07, 0.035, z]} material={mats.bolt}><cylinderGeometry args={[0.009, 0.009, 0.02, 8]} /></mesh>)}
    {stub && <mesh position={[-0.1, 0, 0]} rotation={[0, 0, Math.PI/2]} material={mats.pole}><cylinderGeometry args={[0.03, 0.03, 0.42, 16]} /></mesh>}
    {[-1, 1].map(s => <mesh key={s} position={[0.66, -0.035, s*0.158]} material={mats.rail}><boxGeometry args={[0.84, 0.03, 0.012]} /></mesh>)}
    <mesh geometry={body.low} position={[0, 0.0, 0]} material={mats.frame} castShadow />
    <group position={[0, up, 0]}>
      <mesh geometry={body.top} position={[0, 0.045, 0]} material={mats.radiator} castShadow />
      {Array.from({length: 11}, (_, i) => <mesh key={i} position={[0.62, 0.075, -0.13 + i*0.026]} material={mats.radiator} castShadow><boxGeometry args={[0.76, 0.036, 0.006]} /></mesh>)}
      {[0.32, 0.6, 0.88].map(x => <mesh key={x} position={[x, 0.06, 0]} material={mats.radiator}><boxGeometry args={[0.012, 0.03, 0.27]} /></mesh>)}
    </group>
    <group position={[0, -dn, 0]}>
      {[0, 1, 2, 3].map(i => <group key={i} position={[0.33 + i*0.2, -0.062, 0]}>
        <mesh rotation={[Math.PI/2, 0, Math.PI/2]} material={on[i] > 0.5 ? mats.ledOn[i] : mats.ledOff}><planeGeometry args={[0.23, 0.18]} /></mesh>
        <mesh position={[0, 0.004, 0]} material={mats.frame}><boxGeometry args={[0.195, 0.006, 0.245]} /></mesh></group>)}
    </group>
    <mesh position={[0.63, -0.072 - dn2, 0]} rotation={[Math.PI/2, 0, 0]} material={mats.lens}><planeGeometry args={[0.86, 0.27]} /></mesh>
    {glow > 0 && <sprite position={[0.63, -0.25, 0]} scale={[2.6*glow, 1.6*glow, 1]} material={mats.glow} />}
  </group>;
};

// кронштейн: основная дуга и подкос, вылет 1,5 м
const armCurves = () => ({
  main: new THREE.CatmullRomCurve3([new THREE.Vector3(0, 9.9, 0), new THREE.Vector3(0.12, 10.45, 0), new THREE.Vector3(0.45, 10.95, 0), new THREE.Vector3(0.95, 11.22, 0), new THREE.Vector3(1.5, 11.3, 0)]),
  brace: new THREE.CatmullRomCurve3([new THREE.Vector3(0, 9.35, 0), new THREE.Vector3(0.08, 9.9, 0), new THREE.Vector3(0.3, 10.55, 0), new THREE.Vector3(0.62, 11.03, 0)]),
});

const Pole = ({z = 0, on = 0, mats, showDims, glow = 0, geo}) => {
  const tilt = THREE.MathUtils.degToRad(8), pt = THREE.MathUtils.degToRad(18);
  const ons = [on, on, on, on];
  return <group position={[0, 0, z]}>
    <mesh position={[0, 0.12, 0]} material={mats.concrete} receiveShadow castShadow><cylinderGeometry args={[0.45, 0.5, 0.25, 24]} /></mesh>
    <mesh position={[0, 0.27, 0]} material={mats.pole} castShadow><boxGeometry args={[0.44, 0.04, 0.44]} /></mesh>
    {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b], i) => <mesh key={i} position={[a*0.17, 0.31, b*0.17]} material={mats.bolt}><cylinderGeometry args={[0.02, 0.02, 0.07, 8]} /></mesh>)}
    <mesh position={[0, 0.29 + H/2, 0]} material={mats.pole} castShadow><cylinderGeometry args={[0.07, 0.12, H, 24]} /></mesh>
    {[-1, 1].map(s => <group key={s} rotation={[0, s > 0 ? 0 : Math.PI, 0]}>
      <mesh geometry={geo.main} material={mats.pole} castShadow />
      <mesh geometry={geo.brace} material={mats.pole} castShadow />
      <group position={[1.42, ARM_Y + 0.02, 0]} rotation={[0, 0, tilt]}><LampHead mats={mats} on={ons} glow={glow} /></group>
    </group>)}
    <mesh position={[0, H + 0.42, 0]} material={mats.pole} castShadow><cylinderGeometry args={[0.05, 0.065, 0.3, 16]} /></mesh>
    <group position={[0, H + 0.62, 0]} rotation={[pt, 0, 0]}>
      <mesh position={[0, -0.03, 0]} material={mats.frame} castShadow><boxGeometry args={[0.36, 0.025, 1.0]} /></mesh>
      {[-1, 1].map(s => <group key={s} position={[s*0.42, 0, 0]}>
        <mesh material={mats.alu} castShadow><boxGeometry args={[0.825, 0.035, 1.212]} /></mesh>
        <mesh position={[0, 0.019, 0]} rotation={[-Math.PI/2, 0, 0]} material={mats.cells}><planeGeometry args={[0.8, 1.19]} /></mesh>
        <mesh position={[s*0.05, -0.075, 0.12]} material={mats.battery} castShadow><boxGeometry args={[0.56, 0.1, 0.3]} /></mesh>
        <mesh position={[s*0.05, -0.075, -0.3]} material={mats.battery} castShadow><boxGeometry args={[0.3, 0.07, 0.18]} /></mesh>
      </group>)}
    </group>
    {showDims && <Dims mats={mats} which={showDims} />}
  </group>;
};

const Dims = ({mats, which}) => {
  const y = ARM_Y + 0.75;
  const bar = (x0, x1, yy) => <mesh position={[(x0 + x1)/2, yy, 0]} material={mats.dim}><boxGeometry args={[Math.abs(x1 - x0), 0.025, 0.025]} /></mesh>;
  const tick = (x, yy) => <mesh position={[x, yy, 0]} material={mats.dim}><boxGeometry args={[0.025, 0.25, 0.025]} /></mesh>;
  return <group>
    {which === 'arms' && <>{bar(-ARM, 0, y)}{bar(0, ARM, y)}{tick(-ARM, y)}{tick(0, y)}{tick(ARM, y)}
      <sprite position={[-ARM/2, y + 0.35, 0]} scale={[4, 0.5, 1]} material={mats.l15} />
      <sprite position={[ARM/2, y + 0.35, 0]} scale={[4, 0.5, 1]} material={mats.l15} /></>}
    {which === 'mast' && <><mesh position={[1.4, 0.29 + H/2, 0.3]} material={mats.dim}><boxGeometry args={[0.03, H, 0.03]} /></mesh>
      {tick(1.4, 0.29)}{tick(1.4, H + 0.29)}
      <sprite position={[2.6, 6.3, 0.3]} scale={[4.8, 0.6, 1]} material={mats.l12} /></>}
  </group>;
};

// размер «25 м» на обочине между двумя опорами
const SpanDim = ({mats, z0, a = 1, air}) => air ? <group>
  <mesh position={[0, 13.4, z0 + SPACING/2]} material={mats.dim}><boxGeometry args={[0.08, 0.08, SPACING*a]} /></mesh>
  {[z0, z0 + SPACING].map(z => <mesh key={z} position={[0, 13.4, z]} scale={[1, a, 1]} material={mats.dim}><boxGeometry args={[0.08, 0.8, 0.08]} /></mesh>)}
  <sprite position={[0, 14.5, z0 + SPACING/2]} scale={[16, 2, 1]} material={mats.l25} />
</group> : <group>
  <mesh position={[11.4, 0.04, z0 + SPACING/2]} material={mats.dim}><boxGeometry args={[0.1, 0.02, SPACING*a]} /></mesh>
  {[z0, z0 + SPACING].map(z => <mesh key={z} position={[11.4, 0.04, z]} scale={[a, 1, 1]} material={mats.dim}><boxGeometry args={[1.2, 0.02, 0.1]} /></mesh>)}
  <sprite position={[13.5, 2.0, z0 + SPACING/2]} scale={[26, 3.25, 1]} material={mats.l25} />
</group>;

const Road = ({mats}) => <group>
  <mesh rotation={[-Math.PI/2, 0, 0]} material={mats.asphalt} receiveShadow><planeGeometry args={[22, 1800, 1, 1]} /></mesh>
  <mesh rotation={[-Math.PI/2, 0, 0]} position={[0, -0.05, 0]} material={mats.ground} receiveShadow><planeGeometry args={[80, 1800]} /></mesh>
  <mesh position={[0, 0.09, 0]} material={mats.curb} receiveShadow castShadow><boxGeometry args={[1.2, 0.18, 1800]} /></mesh>
  {[-10.6, 10.6].map(x => <mesh key={x} position={[x, 0.005, 0]} rotation={[-Math.PI/2, 0, 0]} material={mats.paint}><planeGeometry args={[0.15, 1800]} /></mesh>)}
  {[-5.3, 5.3].flatMap(x => Array.from({length: 120}, (_, i) => <mesh key={x + '_' + i} position={[x, 0.006, -360 + i*6]} rotation={[-Math.PI/2, 0, 0]} material={mats.paint}><planeGeometry args={[0.12, 3]} /></mesh>))}
</group>;

const row = (a, b) => { const r = []; for (let z = a; z <= b; z += SPACING) r.push(z); return r; };
const flick = (f, t) => f < t ? 0 : f < t + 2 ? 0.7 : f < t + 3 ? 0.1 : Math.min(1, 0.6 + (f - t - 3)/8);

export const SHOTS = {
  // ---- светильник крупно (студия)
  'lamp-orbit': {dur: 120, studio: true, lamp: (f) => ({on: [0, 1, 2, 3].map(i => flick(f, 58 + i*6)), ex: 0}),
    cam: (x) => { const el = interpolate(x, [0, 1], [0.95, -0.75], {easing: ease}), az = -0.9 + 1.0*x, r = 1.75;
      return {p: [0.6 + Math.sin(az)*r*Math.cos(el), Math.sin(el)*r, Math.cos(az)*r*Math.cos(el)], t: [0.6, 0, 0], fov: 38}; }},
  'lamp-macro': {studio: true, lamp: (f) => ({on: [0, 1, 2, 3].map(i => flick(f, 6 + i*4)), ex: 0}),
    cam: (x) => ({p: [0.25 + 0.7*x, -0.42, 0.55], t: [0.35 + 0.6*x, -0.07, 0], fov: 34})},
  'lamp-explode': {dur: 120, studio: true, labels: true, lamp: (f) => ({on: [0, 1, 2, 3].map(i => flick(f, 78 + i*3)), ex: k01(f, 12, 50)}),
    cam: (x) => { const az = 0.55 + 0.35*x; return {p: [0.6 + Math.sin(az)*2.3, -1.05 + 0.1*x, Math.cos(az)*2.3], t: [0.6, -0.2, 0], fov: 42}; }},
  // ---- панель и аккумулятор
  'panel-under': {mood: 'dusk', poles: [0], bat: true,
    cam: (x) => { const a = -0.6 + 0.7*x; return {p: [Math.sin(a)*2.6, H - 0.9 + 0.2*x, Math.cos(a)*2.6], t: [0, H + 0.45, 0], fov: 46}; }},
  panel: {mood: 'day', poles: [0], cam: (x) => ({p: [2.6 - 1.4*x, H + 2.4 - 0.3*x, 2.9 + 0.6*x], t: [0, H + 0.55, 0.1], fov: 34}), sun: (x) => [Math.cos(0.4 + 1.6*x)*30, 28, 18 + Math.sin(0.4 + 1.6*x)*14]},
  // ---- опора
  mast: {mood: 'dusk', poles: [0, -25, 25], dims: 'mast', cam: (x) => { const y = interpolate(x, [0, 1], [H + 1.2, 1.4], {easing: ease}); return {p: [3.6, y, 3.2], t: [0, y - 0.6, 0], fov: 40}; }},
  arms: {mood: 'dusk', poles: [0], dims: 'arms', cam: (x) => { const a = 0.35 + 0.5*x; return {p: [Math.sin(a)*4.4, 8.4 + 0.6*x, Math.cos(a)*4.4], t: [0, ARM_Y - 0.1, 0], fov: 50}; }},
  hero: {mood: 'dusk', poles: [0, 25, -25], light: () => 1, cam: (x) => { const a = 2.4 + 0.8*x; return {p: [Math.sin(a)*12, 4.5 + 1.5*x, Math.cos(a)*12], t: [0, 6.6, 0], fov: 50}; }},
  on: {mood: 'night', poles: row(-50, 75), light: (f) => flick(f, 18),
       cam: (x) => { const a = -0.9 + 1.1*x; return {p: [Math.sin(a)*19, 8.5 - 1.5*x, Math.cos(a)*19 + 4], t: [0, 3.2, 6], fov: 42}; }},
  // ---- шаг 25 м: свет посередине пролёта
  'span-top': {dur: 120, mood: 'night', poles: row(-50, 100), light: (f) => flick(f, 6), heat: (f) => k01(f, 60, 85), span: (f) => k01(f, 30, 50), z0: 0,
    cam: (x) => ({p: [-7 + 2*x, 50 - 4*x, 14.5 + 2*x], t: [0, 0, 12.5], fov: 44})},
  'span-drive': {dur: 120, mood: 'night', poles: row(-100, 400), light: () => 1,
    cam: (x) => { const z = 40 - 38*x; return {p: [5.3, 1.35, z], t: [4.2, 3.6, z - 30], fov: 52}; }},
  'span-side': {mood: 'night', poles: row(-75, 100), light: () => 1, span: (f) => k01(f, 10, 34), z0: 0, air: true,
    cam: (x) => ({p: [36 - 3*x, 7, 12.5 + 3*x], t: [0, 7.6, 12.5], fov: 40})},
  // ---- ряд опор крупно
  'row-dolly': {dur: 120, mood: 'dusk', poles: row(-100, 250), light: (f) => k01(f, 20, 45), glowK: 1,
    cam: (x) => { const z = 6 - 58*x; return {p: [-2.6, 3.0 + 0.8*x, z], t: [0, 7.5, z - 14], fov: 55}; }},
  'row-tele': {mood: 'night', poles: row(0, 500), light: () => 1, glowK: 1,
    cam: (x) => ({p: [7.5, 7.5, -30 + 10*x], t: [0, 8.5, 200], fov: 13})},
  'row-low': {mood: 'dusk', poles: row(-25, 300), light: () => 1, glowK: 1,
    cam: (x) => { const z = -12 + 30*x; return {p: [9.8, 0.9, z], t: [-1, 9.5, z + 22], fov: 62}; }},
};
const MOODS = {
  day:    {sky: ['#3f78c4', '#a9c6e6', '#8fa3b5'], hemi: ['#dfe9f5', '#5d5a52', 1.1], sun: ['#fff4e0', 3.2], env: 0.9, ground: '#6b6450', mtn: '#7d7466', exp: 1.0, gain: 0},
  dusk:   {sky: ['#1b2a4a', '#c98a5e', '#4a3a36'], hemi: ['#8ea2c9', '#2b2420', 0.7], sun: ['#ffb27a', 1.6], env: 0.45, ground: '#3c352d', mtn: '#2c2a2c', exp: 1.0, gain: 2.2},
  night:  {sky: ['#04070d', '#18223a', '#0a0c11'], hemi: ['#3b4f7a', '#0d0c0b', 0.12], sun: ['#9fb4e6', 0.15], env: 0.06, ground: '#1c1a17', mtn: '#0d0f13', exp: 1.15, gain: 3.8},
  studio: {sky: ['#0b0d12', '#1e232c', '#07080a'], hemi: ['#c9d4e6', '#1a1a1d', 0.5], sun: ['#ffffff', 2.4], env: 0.9, exp: 1.0},
};

const Scene = ({shot}) => {
  const S = SHOTS[shot], M = MOODS[S.studio ? 'studio' : S.mood];
  const f = useCurrentFrame(); const {durationInFrames} = useVideoConfig(); const x = f/Math.max(1, durationInFrames - 1);
  const {camera, gl} = useThree();
  gl.toneMappingExposure = M.exp; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
  const U = useMemo(() => ({uLamps: {value: Array.from({length: MAXL}, () => new THREE.Vector4())}, uNL: {value: 0}, uOn: {value: 0}, uGain: {value: 0}, uHeat: {value: 0}, uWarm: {value: WARM.clone()}}), []);
  const {mats, geo} = useMemo(() => {
    const asphalt = asphaltTex(); asphalt.wrapS = asphalt.wrapT = THREE.RepeatWrapping; asphalt.repeat.set(6, 500);
    const c = armCurves();
    const ledOnTex = ledTex(true), ledOffTex = ledTex(false);
    return {geo: {main: new THREE.TubeGeometry(c.main, 40, 0.042, 12), brace: new THREE.TubeGeometry(c.brace, 30, 0.026, 10)}, mats: {
      pole: new THREE.MeshStandardMaterial({color: '#e4e6e8', metalness: 0.35, roughness: 0.35}),
      radiator: new THREE.MeshStandardMaterial({color: '#cfd3d8', metalness: 0.85, roughness: 0.32}),
      frame: new THREE.MeshStandardMaterial({color: '#8e9298', metalness: 0.55, roughness: 0.45}),
      alu: new THREE.MeshStandardMaterial({color: '#d5d8dc', metalness: 0.8, roughness: 0.3}),
      rail: new THREE.MeshPhysicalMaterial({color: '#e8f0ff', transparent: true, opacity: 0.45, roughness: 0.08, clearcoat: 1}),
      bolt: new THREE.MeshStandardMaterial({color: '#777b80', metalness: 0.9, roughness: 0.3}),
      battery: new THREE.MeshStandardMaterial({color: '#eef0f2', metalness: 0.15, roughness: 0.55}),
      cells: new THREE.MeshPhysicalMaterial({map: cellsTex(), metalness: 0.2, roughness: 0.16, clearcoat: 1, clearcoatRoughness: 0.05}),
      ledOff: new THREE.MeshStandardMaterial({map: ledOffTex, roughness: 0.5}),
      ledOn: [0, 1, 2, 3].map(() => new THREE.MeshStandardMaterial({color: '#111', emissive: '#ffd9a8', emissiveMap: ledOnTex, emissiveIntensity: 3})),
      lens: new THREE.MeshPhysicalMaterial({color: '#ffffff', transparent: true, opacity: 0.18, roughness: 0.05, metalness: 0, clearcoat: 1, depthWrite: false}),
      glow: new THREE.SpriteMaterial({map: glowTex(), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false}),
      concrete: new THREE.MeshStandardMaterial({color: '#9a968d', roughness: 0.95}),
      curb: withLamps(new THREE.MeshStandardMaterial({color: '#6a6862', roughness: 0.9}), U),
      asphalt: withLamps(new THREE.MeshStandardMaterial({map: asphalt, roughness: 0.92}), U),
      paint: withLamps(new THREE.MeshStandardMaterial({color: '#e8e6df', roughness: 0.7}), U),
      ground: withLamps(new THREE.MeshStandardMaterial({color: '#555', roughness: 1}), U),
      dim: new THREE.MeshBasicMaterial({color: '#ffb658', toneMapped: false, fog: false}),
      l15: new THREE.SpriteMaterial({map: labelTex('1,5 м'), depthTest: false, transparent: true}),
      l12: new THREE.SpriteMaterial({map: labelTex('12 м'), depthTest: false, transparent: true}),
      l25: new THREE.SpriteMaterial({map: labelTex('25 м', '#ffb658', 96), depthTest: false, transparent: true, fog: false}),
      lb: ['радиатор · алюминий', '480 LED · 36 000 лм', 'линза PC'].map(t => new THREE.SpriteMaterial({map: labelTex(t, '#ffffff', 54), depthTest: false, transparent: true})),
      lbat: new THREE.SpriteMaterial({map: labelTex('аккумулятор LiFePO₄ 24 В · 100 А·ч', '#ffffff', 52), depthTest: false, transparent: true}),
    }};
  }, [U]);
  const on = S.light ? S.light(f) : 0;
  const c = S.cam(x);
  camera.position.set(...c.p); camera.lookAt(...c.t); camera.fov = c.fov; camera.near = 0.02; camera.far = 2000; camera.updateProjectionMatrix();

  if (S.studio) {
    const L = S.lamp(f);
    L.on.forEach((v, i) => { mats.ledOn[i].emissiveIntensity = 0.4 + 3.2*v; });
    const lab = S.labels ? k01(f, 48, 66) : 0; mats.lb.forEach(m => { m.opacity = lab; });
    return <>
      <Env intensity={M.env} />
      <SkyDome top={M.sky[0]} mid={M.sky[1]} bottom={M.sky[2]} />
      <hemisphereLight args={[M.hemi[0], M.hemi[1], M.hemi[2]]} />
      <directionalLight position={[2, 4, 3]} intensity={M.sun[1]} />
      <directionalLight position={[-3, -1, -2]} intensity={1.2} color="#9fb7ff" />
      <pointLight position={[0.6, -0.6, 0]} intensity={Math.max(...L.on)*2.5} color="#ffc78a" distance={3} />
      <LampHead mats={mats} on={L.on.map(v => v > 0.05 ? 1 : 0)} ex={L.ex} stub />
      {S.labels && <>
        <sprite position={[0.7, 0.5, 0]} scale={[1.6, 0.2, 1]} material={mats.lb[0]} />
        <sprite position={[0.7, -0.42, 0.05]} scale={[1.6, 0.2, 1]} material={mats.lb[1]} />
        <sprite position={[0.7, -0.76, 0]} scale={[1.6, 0.2, 1]} material={mats.lb[2]} /></>}
    </>;
  }

  // аналитическое освещение: ближайшие к камере опоры, по два светильника (центр головы ≈1,96 м от оси)
  const near = S.poles.slice().sort((a, b) => Math.abs(a - c.p[2]) - Math.abs(b - c.p[2])).slice(0, MAXL/2);
  U.uNL.value = 0; near.forEach(z => [-1, 1].forEach(s => { U.uLamps.value[U.uNL.value++].set(s*1.96, ARM_Y + 0.06, z, s); }));
  U.uOn.value = on; U.uGain.value = M.gain; U.uHeat.value = S.heat ? S.heat(f) : 0;
  mats.ground.color.set(M.ground);
  mats.ledOn.forEach(m => { m.emissiveIntensity = 0.5 + 4.5*on; });
  const sp = S.span ? S.span(f) : 0; mats.l25.opacity = sp;
  mats.lbat.opacity = S.bat ? k01(f, 25, 45) : 0;
  const sunPos = S.sun ? S.sun(x) : (S.mood === 'dusk' ? [-40, 9, -30] : [-20, 30, -40]);
  const glow = S.glowK ? on : on*0.6;
  return <>
    <Env intensity={M.env} />
    <SkyDome top={M.sky[0]} mid={M.sky[1]} bottom={M.sky[2]} />
    <hemisphereLight args={[M.hemi[0], M.hemi[1], M.hemi[2]]} />
    <directionalLight position={sunPos} color={M.sun[0]} intensity={M.sun[1]} castShadow shadow-mapSize={[2048, 2048]}
      shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} shadow-bias={-0.0003} />
    <Road mats={mats} />
    <Mountains color={M.mtn} />
    {S.poles.map(z => <Pole key={z} z={z} on={on} mats={mats} showDims={z === 0 ? S.dims : null} glow={glow} geo={geo} />)}
    {on > 0 && near.slice(0, 3).map(z => <pointLight key={z} position={[0, ARM_Y - 1.2, z]} intensity={on*6} distance={6} color="#ffc78a" decay={2} />)}
    {S.span && <SpanDim mats={mats} z0={S.z0} a={sp} air={S.air} />}
    {S.bat && <sprite position={[0, H - 0.3, 0.9]} scale={[1.9, 0.24, 1]} material={mats.lbat} />}
    <fog attach="fog" args={[M.sky[2], S.mood === 'day' ? 200 : 40, S.mood === 'day' ? 1400 : 420]} />
  </>;
};

export const PoleModel = ({shot = 'hero', letterbox = false}) => {
  const {width, height} = useVideoConfig();
  return <AbsoluteFill style={{background: '#000'}}>
    <ThreeCanvas width={width} height={height} shadows gl={{antialias: true}}>
      <Scene shot={shot} />
    </ThreeCanvas>
    {letterbox && <><div style={{position: 'absolute', left: 0, right: 0, top: 0, height: '12.2%', background: '#000'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: '12.2%', background: '#000'}} /></>}
  </AbsoluteFill>;
};

export const poleMeta = ({props}) => ({durationInFrames: SHOTS[props.shot || 'hero'].dur || 90});
