import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';

// Кадры по разным местам трассы в двух стилях:
//  look='silhouette' — силуэты хребтов на тёплом сумеречном небе, камера низко вдоль ущелья, лёгкий крен;
//  look='graphite'   — графитовый «макет»: серый мир, цвет даёт только тёплый свет опор.

const hsh = (x, y) => { const s = Math.sin(x*127.1 + y*311.7)*43758.5453; return s - Math.floor(s); };
const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), fx = x-i, fy = y-j, u = fx*fx*(3-2*fx), v = fy*fy*(3-2*fy);
  const a = hsh(i, j), b = hsh(i+1, j), c = hsh(i, j+1), d = hsh(i+1, j+1); return a + (b-a)*u + (c-a)*v + (a-b-c+d)*u*v; };
const ridged = (x, z) => { let s = 0, a = 0.55, f = 1/650, w = 1;
  for (let o = 0; o < 5; o++) { let r = 1 - Math.abs(2*vn(x*f + o*7.1, z*f - o*3.3) - 1); r *= r; s += a*r*w; w = Math.min(1, r*1.6); a *= 0.5; f *= 2.05; }
  return s; };

const NOISE = `
  float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7)))*43758.5453); }
  float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0-2.0*f);
    return mix(mix(hash(i), hash(i+vec2(1,0)), u.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), u.x), u.y); }
  float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a*vnoise(p); p = p*2.03 + 17.0; a *= 0.5; } return s; }`;

const terrainMat = (look, h0) => new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: {uCam: {value: new THREE.Vector3()}, uH0: {value: h0}},
  vertexShader: `varying vec3 vPos; varying vec3 vN;
    void main(){ vPos = position; vN = normal; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `uniform vec3 uCam; uniform float uH0; varying vec3 vPos; varying vec3 vN; ${NOISE}
    void main(){
      vec3 n = normalize(vN); if (n.y < 0.0) n = -n;
      float d = length(vPos - uCam), alt = vPos.y + uH0, slope = clamp(1.0 - n.y, 0.0, 1.0);
      vec2 p = vPos.xz; float e = 3.0;
      float g0 = fbm(p/9.0), gx = fbm((p + vec2(e, 0.0))/9.0), gz = fbm((p + vec2(0.0, e))/9.0);
      float near = 1.0 - smoothstep(1500.0, 7000.0, d);
      vec3 nd = normalize(n - vec3(gx-g0, 0.0, gz-g0)/e*near*7.0);
      vec3 col;
      ${look === 'graphite' ? `
      // графит: матовый серый, ключевой свет слева-сверху, мелкая «наждачная» зернистость
      vec3 L = normalize(vec3(-0.6, 0.55, 0.45));
      vec3 ns = normalize(n - vec3(gx-g0, 0.0, gz-g0)/e*near*1.2);
      float k = max(dot(ns, L), 0.0), sky = 0.5 + 0.5*ns.y;
      float grain = hash(floor(p*2.0)) - 0.5;
      vec3 alb = vec3(0.44 + 0.05*grain);
      col = alb*(0.07 + 0.16*sky + 1.15*pow(k, 1.2));
      float fog = smoothstep(3000.0, 11000.0, d);
      col = mix(col, vec3(0.16,0.16,0.165), fog);` : `
      // силуэт: почти чёрные склоны, полосы снега наверху, тёплая дымка к дальним хребтам
      vec3 L = normalize(vec3(0.2, 0.35, -0.9));
      float rim = max(dot(nd, L), 0.0);
      float snow = smoothstep(2700.0, 3200.0, alt + (fbm(p/160.0) - 0.5)*700.0) * smoothstep(0.9, 0.4, slope + (fbm(p/40.0) - 0.5)*0.8);
      col = vec3(0.035,0.03,0.032)*(0.6 + 0.8*rim) + vec3(0.30,0.31,0.34)*snow*(0.35 + 0.65*rim);
      float hf = mix(1.0, 0.5, smoothstep(1400.0, 4200.0, alt));
      float fog = 1.0 - exp(-d*hf/14000.0);
      col = mix(col, vec3(0.60,0.53,0.45), clamp(fog, 0.0, 0.9));`}
      gl_FragColor = vec4(col, 1.0);
    }`,
});

export const Still3D = ({place = 'km118', look = 'graphite', s = 0, back = 700, side = 0, h = 150, ahead = 2500, up = 0,
  letterbox = true, roll = 0, fov = 34, reach = 99999, crag = 90, speed = 0, reachSpeed = 0, dRoll = 0, minClear = 120}) => {
  const [data, setData] = useState(null);
  const [handle] = useState(() => delayRender('scene ' + place));
  useEffect(() => { fetch(staticFile(`scene3d-${place}.json`)).then(r => r.json()).then(d => { setData(d); continueRender(handle); }); }, [place]);
  const {width, height, fps} = useVideoConfig(); const f = useCurrentFrame(); const t = f/fps;
  const bg = look === 'graphite'
    ? 'radial-gradient(ellipse at 50% 35%, #34353a 0%, #1f2023 60%, #141416 100%)'
    : 'linear-gradient(#4a423d 0%, #8a7a6a 45%, #a8977f 70%, #b3a089 100%)';
  return (
    <AbsoluteFill style={{background: bg}}>
      {data && <ThreeCanvas width={width} height={height} linear flat>
        <World minClear={minClear} data={data} look={look} s={s + speed*t} back={back} side={side} h={h} ahead={ahead} up={up} roll={roll + dRoll*t} fov={fov} reach={reach + reachSpeed*t} crag={crag} />
      </ThreeCanvas>}
      <AbsoluteFill style={{opacity: 0.1, mixBlendMode: 'overlay', backgroundImage: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' seed='${f % 50}'/></filter><rect width='600' height='600' filter='url(%23n)'/></svg>")`}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.55) 100%)'}} />
      {letterbox && <><div style={{position: 'absolute', left: 0, right: 0, top: 0, height: '12.2%', background: '#000'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: '12.2%', background: '#000'}} /></>}
    </AbsoluteFill>
  );
};

const World = ({minClear, data, look, s, back, side, h, ahead, up, roll, fov, reach, crag}) => {
  const {camera} = useThree();
  const n = data.grid, step = 40, half = (n-1)/2*step;
  const R = data.road, m = data.roadDist.length;
  const center = (k) => { k = Math.max(0, Math.min(m-1, k)); return [0, 1, 2].map(i => (R[6*k+i] + R[6*k+3+i])/2); };
  const atS = (d) => { let k = data.roadDist.findIndex(x => x >= d); if (k < 0) k = m-1; return k; };

  const built = useMemo(() => {
    // рельеф + скалы (у дороги без изменений)
    const mask = new Float32Array(n*n).fill(1);
    for (let k = 0; k < m; k++) {
      const [cx, , cz] = center(k), ci = Math.round((cx+half)/step), cj = Math.round((-cz+half)/step);
      for (let j = cj-8; j <= cj+8; j++) for (let i = ci-8; i <= ci+8; i++) {
        if (i < 0 || j < 0 || i >= n || j >= n) continue;
        const dd = Math.hypot((-half + i*step) - cx, (half - j*step) - cz), t = Math.min(1, Math.max(0, (dd-60)/240));
        mask[j*n+i] = Math.min(mask[j*n+i], t*t*(3-2*t));
      }
    }
    const cragged = (pos, nn, st, msk, amp) => {
      const out = Float32Array.from(pos), hh = (i, j) => pos[3*(j*nn+i)+1];
      for (let j = 1; j < nn-1; j++) for (let i = 1; i < nn-1; i++) {
        const k = 3*(j*nn+i), sl = Math.hypot(hh(i+1, j)-hh(i-1, j), hh(i, j+1)-hh(i, j-1))/(2*st), w = msk ? msk[j*nn+i] : 1;
        if (w > 0) out[k+1] += (ridged(pos[k], pos[k+2]) - 0.35)*amp*(0.35 + Math.min(1, sl*1.3))*w;
      }
      return out;
    };
    const grid = (pos, nn) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      const ix = []; for (let j = 0; j < nn-1; j++) for (let i = 0; i < nn-1; i++) { const a = j*nn+i; ix.push(a, a+nn, a+1, a+1, a+nn, a+nn+1); }
      g.setIndex(ix); g.computeVertexNormals(); return g; };
    const inner = cragged(data.terrain, n, step, mask, crag);
    const tg = grid(inner, n), og = data.ogrid ? grid(cragged(data.outer, data.ogrid, 250, null, crag*1.5), data.ogrid) : null;
    const tm = terrainMat(look, data.h0);
    // дорога: верх ленты + боковые стенки (у «макета» лента приподнята, как на подиуме)
    const lift = look === 'graphite' ? 2.5 : 1.0;
    const top = new THREE.BufferGeometry(), wall = new THREE.BufferGeometry();
    const tp = [], ts = [], td = [], wp = [];
    for (let k = 0; k < m; k++) {
      const L = R.slice(6*k, 6*k+3), Rr = R.slice(6*k+3, 6*k+6);
      tp.push(L[0], L[1]+lift, L[2], Rr[0], Rr[1]+lift, Rr[2]); ts.push(-1, 1); td.push(data.roadDist[k], data.roadDist[k]);
      wp.push(L[0], L[1]+lift, L[2], L[0], L[1]-25, L[2], Rr[0], Rr[1]+lift, Rr[2], Rr[0], Rr[1]-25, Rr[2]);
    }
    top.setAttribute('position', new THREE.Float32BufferAttribute(tp, 3));
    top.setAttribute('side', new THREE.Float32BufferAttribute(ts, 1));
    top.setAttribute('dist', new THREE.Float32BufferAttribute(td, 1));
    const ti = []; for (let k = 0; k < m-1; k++) { const a = 2*k; ti.push(a, a+2, a+1, a+1, a+2, a+3); } top.setIndex(ti);
    wall.setAttribute('position', new THREE.Float32BufferAttribute(wp, 3));
    const wi = []; for (let k = 0; k < m-1; k++) for (const o of [0, 2]) { const a = 4*k+o, b = a+4; wi.push(a, b, a+1, a+1, b, b+1); } wall.setIndex(wi);
    const roadMat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: {uReach: {value: reach}, uPhase: {value: data.poles[0][4]}},
      vertexShader: `attribute float side; attribute float dist; varying float vS; varying float vD;
        void main(){ vS = side; vD = dist; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
      fragmentShader: `uniform float uReach, uPhase; varying float vS; varying float vD;
        void main(){
          float on = smoothstep(uReach, uReach - 60.0, vD);
          float x = fract((vD - uPhase)/25.0 + 0.5) - 0.5; float pool = 0.55 + 0.45*exp(-x*x*18.0);
          ${look === 'graphite' ? `
          float a = abs(vS), lane = smoothstep(0.035, 0.0, abs(a - 0.80)) + smoothstep(0.035, 0.0, abs(a - 0.70));
          vec3 off = vec3(0.50) + vec3(0.35)*lane;
          vec3 lit = mix(vec3(0.95,0.68,0.36), vec3(1.0,0.90,0.70), lane) * (1.0 - 0.3*a*a) * pool;
          gl_FragColor = vec4(mix(off, lit, on), 1.0);` : `
          gl_FragColor = vec4(mix(vec3(0.05,0.045,0.045), vec3(1.0,0.72,0.36)*(1.0 - 0.3*vS*vS), on), 1.0);`}
        }`,
    });
    const wallMat = new THREE.MeshBasicMaterial({color: look === 'graphite' ? '#2a2a2d' : '#0b0a0a', side: THREE.DoubleSide});
    // опоры: мачта 12 м, две консоли по 1,5 м, панель сверху; огни — тёплые точки
    const P = data.poles, N = P.length;
    const mast = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.28, 12, 6), new THREE.MeshBasicMaterial({color: look === 'graphite' ? '#c9c9cc' : '#151313'}), N);
    const arm = new THREE.InstancedMesh(new THREE.BoxGeometry(3.0, 0.15, 0.15), mast.material, N);
    const panel = new THREE.InstancedMesh(new THREE.BoxGeometry(2.0, 0.08, 1.1), new THREE.MeshBasicMaterial({color: look === 'graphite' ? '#4a4d57' : '#121216'}), N);
    const M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
    const lamps = [], lampOn = [];
    P.forEach(([x, y, z, hd, d], i) => {
      const yaw = -THREE.MathUtils.degToRad(hd);
      const top0 = y + lift;
      q.setFromEuler(new THREE.Euler(0, yaw, 0)); M4.compose(new THREE.Vector3(x, top0 + 6, z), q, one); mast.setMatrixAt(i, M4);
      M4.compose(new THREE.Vector3(x, top0 + 11.5, z), q, one); arm.setMatrixAt(i, M4);
      q.setFromEuler(new THREE.Euler(-0.7, yaw, 0, 'YXZ')); M4.compose(new THREE.Vector3(x, top0 + 12.4, z), q, one); panel.setMatrixAt(i, M4);
      const rx = Math.cos(yaw), rz = -Math.sin(yaw);
      for (const sg of [-1, 1]) { lamps.push(x + sg*1.5*rx, top0 + 11.3, z + sg*1.5*rz); lampOn.push(d); }
    });
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lamps, 3)); lg.setAttribute('on', new THREE.Float32BufferAttribute(lampOn, 1));
    const lampMat = new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: {uReach: {value: 0}},
      vertexShader: `uniform float uReach; attribute float on; varying float vOn; void main(){ vOn = on < uReach ? 1.0 : 0.0; float on2 = vOn; vec4 mv = modelViewMatrix*vec4(position,1.0);
        gl_PointSize = on2*clamp(9000.0/(-mv.z), 2.0, 40.0); gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `varying float vOn; void main(){ float r = length(gl_PointCoord - 0.5)*2.0; float a = pow(max(0.0, 1.0 - r), 2.2)*vOn;
        gl_FragColor = vec4(vec3(1.0,0.72,0.35)*a, 1.0); }`});
    return {tg, og, tm, top, wall, roadMat, wallMat, mast, arm, panel, lg, lampMat};
  }, [data, look, crag]);
  built.roadMat.uniforms.uReach.value = reach; built.lampMat.uniforms.uReach.value = reach;

  // камера: точка дороги s, сзади на back м по самой дороге, сбоку side м, высота h над дорогой (не ниже рельефа + 60 м)
  const k0 = atS(s), kb = atS(s - back), ka = atS(s + ahead);
  const base = center(kb), nxt = center(Math.min(m-1, kb+3)), prv = center(Math.max(0, kb-3));
  const dir = new THREE.Vector3(nxt[0]-prv[0], 0, nxt[2]-prv[2]).normalize(), rgt = new THREE.Vector3(-dir.z, 0, dir.x);
  const cam = new THREE.Vector3(base[0], base[1] + h, base[2]).addScaledVector(rgt, side);
  const gi = (cam.x + half)/step, gj = (-cam.z + half)/step, i0 = Math.floor(gi), j0 = Math.floor(gj);
  if (i0 >= 0 && j0 >= 0 && i0 < n-1 && j0 < n-1) {
    let g = -1e9; for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) g = Math.max(g, data.terrain[3*((j0+b)*n + i0+a)+1]);
    cam.y = Math.max(cam.y, g + minClear);
  }
  const tgt = center(ka); void k0;
  camera.position.copy(cam); camera.up.set(0, 1, 0);
  camera.lookAt(tgt[0], tgt[1] + up, tgt[2]);
  camera.rotateZ(THREE.MathUtils.degToRad(roll));
  camera.fov = fov; camera.near = 3; camera.far = 90000; camera.updateProjectionMatrix();
  built.tm.uniforms.uCam.value.copy(cam);
  return <>
    <mesh geometry={built.tg} material={built.tm} />
    {built.og && <mesh geometry={built.og} material={built.tm} />}
    <mesh geometry={built.wall} material={built.wallMat} />
    <mesh geometry={built.top} material={built.roadMat} />
    <primitive object={built.mast} /><primitive object={built.arm} /><primitive object={built.panel} />
    <points geometry={built.lg} material={built.lampMat} />
  </>;
};
