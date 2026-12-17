import React, {useMemo, useEffect} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

// Детальная модель опоры для кадров 8–11 раскадровки.
// Опора по оси дороги: мачта 12 м, панель 500 Вт (≈2,2 × 1,1 м) с наклоном 40° на юг,
// две консоли по 1,5 м на высоте 11,3 м, светильники светят вниз тёплым светом. Шаг опор 25 м.
const SPACING = 25, H = 12, ARM = 1.5, ARM_Y = 11.3;

const canvasTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };

const cellsTex = () => canvasTex(1024, 512, (g, w, h) => {
  g.fillStyle = '#0d1a33'; g.fillRect(0, 0, w, h);
  const cols = 12, rows = 6, cw = w/cols, ch = h/rows;
  for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
    const x = i*cw + 3, y = j*ch + 3; const gr = g.createLinearGradient(x, y, x + cw, y + ch);
    gr.addColorStop(0, '#1d3561'); gr.addColorStop(1, '#14264a'); g.fillStyle = gr; g.fillRect(x, y, cw - 6, ch - 6);
    g.strokeStyle = 'rgba(190,205,230,0.35)'; g.lineWidth = 1.2;
    for (let k = 1; k < 4; k++) { g.beginPath(); g.moveTo(x + k*(cw - 6)/4, y); g.lineTo(x + k*(cw - 6)/4, y + ch - 6); g.stroke(); }
  }
});
const asphaltTex = () => canvasTex(512, 512, (g, w, h) => {
  g.fillStyle = '#2a2b2e'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 9000; i++) { const v = 30 + Math.random()*40; g.fillStyle = `rgb(${v},${v},${v+2})`; g.fillRect(Math.random()*w, Math.random()*h, 1.5, 1.5); }
});
const labelTex = (text) => canvasTex(512, 128, (g, w, h) => {
  g.clearRect(0, 0, w, h); g.font = '700 76px Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#ffb658'; g.shadowColor = 'rgba(0,0,0,0.8)'; g.shadowBlur = 12; g.fillText(text, w/2, h/2);
});

const SkyDome = ({top, mid, bottom}) => {
  const mat = useMemo(() => new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false,
    uniforms: {uTop: {value: new THREE.Color()}, uMid: {value: new THREE.Color()}, uBot: {value: new THREE.Color()}},
    vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `uniform vec3 uTop, uMid, uBot; varying vec3 vP; void main(){ float y = vP.y;
      vec3 c = y > 0.0 ? mix(uMid, uTop, pow(clamp(y, 0.0, 1.0), 0.6)) : mix(uMid, uBot, clamp(-y*4.0, 0.0, 1.0)); gl_FragColor = vec4(c, 1.0); }`}), []);
  mat.uniforms.uTop.value.set(top); mat.uniforms.uMid.value.set(mid); mat.uniforms.uBot.value.set(bottom);
  return <mesh material={mat} renderOrder={-1}><sphereGeometry args={[400, 32, 16]} /></mesh>;
};

const Env = ({intensity}) => {
  const {gl, scene} = useThree();
  useEffect(() => { const pm = new THREE.PMREMGenerator(gl); const t = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environment = t; return () => t.dispose(); }, [gl, scene]);
  scene.environmentIntensity = intensity;
  return null;
};

const Pole = ({z = 0, on = 0, mats, showDims, castLights}) => {
  const tilt = THREE.MathUtils.degToRad(8);
  const lamp = (sx) => {
    const ax = sx*ARM*Math.cos(tilt), ay = ARM_Y + ARM*Math.sin(tilt);
    return <group key={sx}>
      <mesh position={[sx*ARM*Math.cos(tilt)/2, ARM_Y + ARM*Math.sin(tilt)/2, 0]} rotation={[0, 0, sx*tilt - Math.PI/2]} material={mats.steel} castShadow>
        <cylinderGeometry args={[0.035, 0.045, ARM, 12]} /></mesh>
      <group position={[ax + sx*0.22, ay - 0.02, 0]} rotation={[0, 0, sx*0.06]}>
        <mesh material={mats.housing} castShadow><boxGeometry args={[0.62, 0.09, 0.3]} /></mesh>
        <mesh position={[0, -0.05, 0]} rotation={[Math.PI/2, 0, 0]} material={on > 0.02 ? mats.lensOn : mats.lensOff}><planeGeometry args={[0.5, 0.22]} /></mesh>
        <mesh position={[-sx*0.26, 0.02, 0]} material={mats.housing}><boxGeometry args={[0.16, 0.11, 0.2]} /></mesh>
      </group>
      {castLights && on > 0 && <spotLight position={[ax + sx*0.22, ay - 0.12, 0]} angle={1.08} penumbra={0.75} decay={1.6} distance={45}
        intensity={on*700} color="#ffc27a" castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.0004}
        onUpdate={(l) => { l.target.position.set(ax + sx*5.0, 0, z); l.target.updateMatrixWorld(); }} />}
    </group>;
  };
  return <group position={[0, 0, z]}>
    <mesh position={[0, 0.12, 0]} material={mats.concrete} receiveShadow castShadow><cylinderGeometry args={[0.45, 0.5, 0.25, 24]} /></mesh>
    <mesh position={[0, 0.27, 0]} material={mats.steel} castShadow><boxGeometry args={[0.42, 0.04, 0.42]} /></mesh>
    {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b], i) => <mesh key={i} position={[a*0.16, 0.31, b*0.16]} material={mats.steel}><cylinderGeometry args={[0.018, 0.018, 0.06, 8]} /></mesh>)}
    <mesh position={[0, 0.29 + H/2, 0]} material={mats.steel} castShadow><cylinderGeometry args={[0.075, 0.115, H, 20]} /></mesh>
    <mesh position={[0, ARM_Y, 0]} material={mats.steel} castShadow><cylinderGeometry args={[0.1, 0.1, 0.25, 16]} /></mesh>
    {lamp(-1)}{lamp(1)}
    {/* кронштейн и панель 500 Вт: 2,2 × 1,1 м, наклон 40° на юг (+z) */}
    <mesh position={[0, H + 0.45, 0]} material={mats.steel} castShadow><cylinderGeometry args={[0.05, 0.06, 0.5, 12]} /></mesh>
    <group position={[0, H + 0.78, 0]} rotation={[THREE.MathUtils.degToRad(40), 0, 0]}>
      <mesh material={mats.frame} castShadow><boxGeometry args={[2.24, 0.045, 1.14]} /></mesh>
      <mesh position={[0, 0.024, 0]} rotation={[-Math.PI/2, 0, 0]} material={mats.cells}><planeGeometry args={[2.18, 1.08]} /></mesh>
      <mesh position={[0, -0.06, 0]} material={mats.steel}><boxGeometry args={[0.08, 0.08, 0.9]} /></mesh>
    </group>
    {showDims && <Dims mats={mats} which={showDims} />}
  </group>;
};

// размерные линии: 2 × 1,5 м над консолями и 12 м вдоль мачты
const Dims = ({mats, which}) => {
  const y = ARM_Y + 0.75;
  const bar = (x0, x1, yy) => <mesh position={[(x0 + x1)/2, yy, 0]} material={mats.dim}><boxGeometry args={[Math.abs(x1 - x0), 0.025, 0.025]} /></mesh>;
  const tick = (x, yy) => <mesh position={[x, yy, 0]} material={mats.dim}><boxGeometry args={[0.025, 0.25, 0.025]} /></mesh>;
  return <group>
    {which === 'arms' && <>{bar(-ARM, 0, y)}{bar(0, ARM, y)}{tick(-ARM, y)}{tick(0, y)}{tick(ARM, y)}</>}{which === 'arms' && <>
    <sprite position={[-ARM/2, y + 0.28, 0]} scale={[1.2, 0.3, 1]} material={mats.l15} />
    <sprite position={[ARM/2, y + 0.28, 0]} scale={[1.2, 0.3, 1]} material={mats.l15} /></>}
    {which === 'mast' && <><mesh position={[1.4, 0.29 + H/2, 0.3]} material={mats.dim}><boxGeometry args={[0.03, H, 0.03]} /></mesh>
    {tick(1.4, 0.29)}{tick(1.4, H + 0.29)}
    <sprite position={[2.3, 6.3, 0.3]} scale={[2.4, 0.6, 1]} material={mats.l12} /></>}
  </group>;
};

const Road = ({mats}) => <group>
  <mesh rotation={[-Math.PI/2, 0, 0]} position={[0, 0, 0]} material={mats.asphalt} receiveShadow><planeGeometry args={[22, 400]} /></mesh>
  <mesh rotation={[-Math.PI/2, 0, 0]} position={[0, -0.05, 0]} material={mats.ground} receiveShadow><planeGeometry args={[800, 800]} /></mesh>
  {/* разделительная полоса с бордюром и разметка */}
  <mesh position={[0, 0.09, 0]} material={mats.curb} receiveShadow castShadow><boxGeometry args={[1.2, 0.18, 400]} /></mesh>
  {[-10.6, 10.6].map(x => <mesh key={x} position={[x, 0.005, 0]} rotation={[-Math.PI/2, 0, 0]} material={mats.paint}><planeGeometry args={[0.15, 400]} /></mesh>)}
  {[-5.3, 5.3].flatMap(x => Array.from({length: 60}, (_, i) => <mesh key={x + '_' + i} position={[x, 0.006, -150 + i*6]} rotation={[-Math.PI/2, 0, 0]} material={mats.paint}><planeGeometry args={[0.12, 3]} /></mesh>))}
</group>;

const SHOTS = {
  // 8: панель днём, макро сверху, солнце идёт по дуге
  panel: {mood: 'day', poles: [0], cam: (x) => ({p: [2.4 - 1.2*x, H + 2.6 - 0.3*x, 2.6 + 0.6*x], t: [0, H + 0.7, 0.1], fov: 34}), sun: (x) => [Math.cos(0.4 + 1.6*x)*30, 28, 18 + Math.sin(0.4 + 1.6*x)*14]},
  // 9: проезд вниз по мачте
  mast: {mood: 'dusk', poles: [0, -25, 25], dims: 'mast', cam: (x) => { const y = interpolate(x, [0, 1], [H + 1.2, 1.4], {easing: Easing.inOut(Easing.cubic)}); return {p: [3.6, y, 3.2], t: [0, y - 0.6, 0], fov: 40}; }},
  // 10: консоли снизу, медленный поворот
  arms: {mood: 'dusk', poles: [0], dims: 'arms', cam: (x) => { const a = 0.35 + 0.5*x; return {p: [Math.sin(a)*3.4, 7.6 + 0.6*x, Math.cos(a)*3.4], t: [0, ARM_Y + 0.2, 0], fov: 50}; }},
  // 11: сумерки → включение, облёт трёх опор, пятна света перекрываются
  on: {mood: 'night', poles: [-25, 0, 25, 50], light: (f) => f < 18 ? 0 : f < 20 ? 0.6 : f < 21 ? 0.1 : Math.min(1, 0.6 + (f - 21)/10),
       cam: (x) => { const a = -0.9 + 1.1*x; return {p: [Math.sin(a)*19, 8.5 - 1.5*x, Math.cos(a)*19 + 4], t: [0, 3.2, 6], fov: 42}; }},
  // герой: вся опора, разворот
  hero: {mood: 'dusk', poles: [0, 25], light: () => 1, cam: (x) => { const a = 2.4 + 0.8*x; return {p: [Math.sin(a)*11, 4.5 + 1.5*x, Math.cos(a)*11], t: [0, 6.3, 0], fov: 50}; }},
};
const MOODS = {
  day:   {sky: ['#3f78c4', '#a9c6e6', '#8fa3b5'], hemi: ['#dfe9f5', '#5d5a52', 1.1], sun: ['#fff4e0', 3.2], env: 0.9, ground: '#6b6450', exp: 1.0},
  dusk:  {sky: ['#1b2a4a', '#c98a5e', '#4a3a36'], hemi: ['#8ea2c9', '#2b2420', 0.7], sun: ['#ffb27a', 1.6], env: 0.45, ground: '#3c352d', exp: 1.0},
  night: {sky: ['#05080f', '#1c2740', '#0d0f14'], hemi: ['#3b4f7a', '#0d0c0b', 0.35], sun: ['#9fb4e6', 0.35], env: 0.15, ground: '#1e1c19', exp: 1.15},
};

const Scene = ({shot}) => {
  const S = SHOTS[shot], M = MOODS[S.mood];
  const f = useCurrentFrame(); const {durationInFrames} = useVideoConfig(); const x = f/Math.max(1, durationInFrames - 1);
  const {camera, gl} = useThree();
  gl.toneMappingExposure = M.exp; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
  const mats = useMemo(() => {
    const asphalt = asphaltTex(); asphalt.wrapS = asphalt.wrapT = THREE.RepeatWrapping; asphalt.repeat.set(6, 100);
    return {
      steel: new THREE.MeshStandardMaterial({color: '#a9adb3', metalness: 0.85, roughness: 0.38}),
      housing: new THREE.MeshStandardMaterial({color: '#3b3f46', metalness: 0.6, roughness: 0.45}),
      frame: new THREE.MeshStandardMaterial({color: '#c4c8cc', metalness: 0.9, roughness: 0.3}),
      cells: new THREE.MeshPhysicalMaterial({map: cellsTex(), metalness: 0.2, roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.05}),
      lensOff: new THREE.MeshStandardMaterial({color: '#cfd3d8', roughness: 0.2, metalness: 0.1}),
      lensOn: new THREE.MeshStandardMaterial({color: '#ffffff', emissive: '#ffcf8a', emissiveIntensity: 6}),
      concrete: new THREE.MeshStandardMaterial({color: '#9a968d', roughness: 0.95}),
      curb: new THREE.MeshStandardMaterial({color: '#5e5c58', roughness: 0.9}),
      asphalt: new THREE.MeshStandardMaterial({map: asphalt, roughness: 0.92}),
      paint: new THREE.MeshStandardMaterial({color: '#e8e6df', roughness: 0.7}),
      ground: new THREE.MeshStandardMaterial({color: '#555', roughness: 1}),
      dim: new THREE.MeshBasicMaterial({color: '#ffb658'}),
      l15: new THREE.SpriteMaterial({map: labelTex('1,5 м'), depthTest: false, transparent: true}),
      l12: new THREE.SpriteMaterial({map: labelTex('12 м'), depthTest: false, transparent: true}),
    };
  }, []);
  mats.ground.color.set(M.ground);
  const on = S.light ? S.light(f) : 0;
  mats.lensOn.emissiveIntensity = 1 + 7*on;
  const c = S.cam(x);
  camera.position.set(...c.p); camera.lookAt(...c.t); camera.fov = c.fov; camera.near = 0.05; camera.far = 1000; camera.updateProjectionMatrix();
  const sunPos = S.sun ? S.sun(x) : (S.mood === 'dusk' ? [-40, 9, -30] : [-20, 30, -40]);
  return <>
    <Env intensity={M.env} />
    <SkyDome top={M.sky[0]} mid={M.sky[1]} bottom={M.sky[2]} />
    <hemisphereLight args={[M.hemi[0], M.hemi[1], M.hemi[2]]} />
    <directionalLight position={sunPos} color={M.sun[0]} intensity={M.sun[1]} castShadow shadow-mapSize={[2048, 2048]}
      shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} shadow-bias={-0.0003} />
    <Road mats={mats} />
    {S.poles.map(z => <Pole key={z} z={z} on={on} mats={mats} showDims={z === 0 ? S.dims : null} castLights={on > 0} />)}
    {S.mood !== 'day' && <fog attach="fog" args={[M.sky[2], 30, 160]} />}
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
