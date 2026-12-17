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
  uniforms: {uFogNear: {value: 3000}, uFogFar: {value: 16000}},
  vertexShader: `
    varying vec3 vPos; varying vec3 vN; varying float vDepth;
    void main(){ vPos = position; vN = normal;
      vec4 mv = modelViewMatrix*vec4(position,1.0); vDepth = -mv.z; gl_Position = projectionMatrix*mv; }`,
  fragmentShader: `
    uniform float uFogNear, uFogFar;
    varying vec3 vPos; varying vec3 vN; varying float vDepth;
    void main(){
      vec3 n = normalize(vN); if (n.y < 0.0) n = -n;
      float moon = max(dot(n, normalize(vec3(-0.6, 0.45, 0.65))), 0.0);
      float slope = clamp(1.0 - n.y, 0.0, 1.0);
      vec3 col = mix(vec3(0.012,0.017,0.034), vec3(0.20,0.25,0.38), pow(moon, 1.6));
      col += vec3(0.02,0.03,0.05) * slope;
      float y = vPos.y; float w = fwidth(y);
      float l1 = 1.0 - smoothstep(0.0, w*1.1, abs(fract(y/20.0 + 0.5) - 0.5)*20.0);
      float l2 = 1.0 - smoothstep(0.0, w*1.4, abs(fract(y/100.0 + 0.5) - 0.5)*100.0);
      col += vec3(0.08,0.16,0.32) * (0.35*l1 + 0.9*l2);
      float fog = smoothstep(uFogNear, uFogFar, vDepth);
      col = mix(col, vec3(0.008,0.012,0.022), fog);
      gl_FragColor = vec4(col, 1.0);
    }`,
  side: THREE.DoubleSide,
});

const Terrain = () => {
  const geo = useMemo(() => {
    const n = data.grid, g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(data.terrain, 3));
    const idx = [];
    for (let j = 0; j < n-1; j++) for (let i = 0; i < n-1; i++) {
      const a = j*n+i, b = a+1, c = a+n, d = c+1; idx.push(a, c, b, b, c, d);
    }
    g.setIndex(idx); g.computeVertexNormals(); return g;
  }, []);
  return <mesh geometry={geo} material={terrainMat} />;
};

const Road = ({reach, flash}) => {
  const {geo, glow} = useMemo(() => {
    const m = data.roadDist.length, R = data.road;
    const mk = (scale) => {
      const g = new THREE.BufferGeometry(), pos = [], side = [], dist = [];
      for (let k = 0; k < m; k++) {
        const L = R.slice(6*k, 6*k+3), Rr = R.slice(6*k+3, 6*k+6);
        const c = [0, 1, 2].map(i => (L[i] + Rr[i]) / 2), d = [0, 1, 2].map(i => (Rr[i] - L[i]) / 2);
        for (const sg of [-1, 1]) { pos.push(...[0, 1, 2].map(i => c[i] + sg*d[i]*scale + (i === 1 ? 12 : 0))); side.push(sg); dist.push(data.roadDist[k]); }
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
  camera.fov = fov; camera.near = 5; camera.far = 40000; camera.updateProjectionMatrix();
  return null;
};

const reachAt = (t, beats, reach, r0) => {   // на каждом ударе свет «прыгает» до следующей отметки
  let r = r0;
  beats.forEach((b, i) => { const x = Math.min(1, Math.max(0, (t - b) / 0.15)); if (x > 0) r = (i ? reach[i-1] : r0) + (reach[i] - (i ? reach[i-1] : r0)) * x; });
  return r;
};
export const Scene3D = ({shot = 'gorge-high', fov = 30, beats = [], reach = [], r0 = -99999, audio}) => {
  data = SCENES[shot];
  const f = useCurrentFrame(); const {width, height} = useVideoConfig(); const t = f / 30;
  const r = beats.length ? reachAt(t, beats, reach, r0) : 99999;
  let flash = 0; for (const b of beats) { const x = t - b; if (x >= 0 && x < 0.5) flash = Math.max(flash, 1 - x/0.5); }
  return (
    <AbsoluteFill style={{background: 'linear-gradient(#020409, #0a1020)'}}>
      {audio && <Audio src={staticFile(audio)} volume={(fr) => Math.min(1, Math.max(0, (450 - fr)/30))} />}
      <ThreeCanvas width={width} height={height} linear flat>
        <Cam f={f} fov={fov} />
        <Terrain />
        <Road reach={r} flash={flash} />
        <Poles />
      </ThreeCanvas>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.6) 100%)'}} />
    </AbsoluteFill>
  );
};
