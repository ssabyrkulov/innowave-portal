import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import d3 from '../public/scene3d-shot3-km166.json';
import d2 from '../public/scene3d-shot2-km136.json';
const SCENES = {'shot3-km166': d3, 'shot2-km136': d2};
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
      vec3 n = normalize(vN);
      float moon = max(dot(n, normalize(vec3(-0.55, 0.55, 0.6))), 0.0);
      float slope = 1.0 - n.y;
      vec3 col = mix(vec3(0.015,0.02,0.04), vec3(0.06,0.08,0.13), moon) + vec3(0.01,0.015,0.025)*slope*2.0;
      // изолинии: тонкие каждые 10 м, яркие каждые 50 м
      float y = vPos.y; float w = fwidth(y);
      float l1 = 1.0 - smoothstep(0.0, w*1.2, abs(fract(y/10.0 + 0.5) - 0.5)*10.0);
      float l2 = 1.0 - smoothstep(0.0, w*1.5, abs(fract(y/50.0 + 0.5) - 0.5)*50.0);
      // координатная сетка каждые 500 м
      vec2 q = vPos.xz / 500.0; vec2 wq = fwidth(q);
      vec2 gl = 1.0 - smoothstep(vec2(0.0), wq*1.2, abs(fract(q + 0.5) - 0.5));
      float grid = max(gl.x, gl.y);
      col += vec3(0.05,0.10,0.20) * (0.35*l1 + 0.9*l2) + vec3(0.04,0.07,0.13)*0.6*grid;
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

const Road = ({reach}) => {
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry(), m = data.roadDist.length;
    g.setAttribute('position', new THREE.Float32BufferAttribute(data.road.map((v, i) => i % 3 === 1 ? v + 4 : v), 3));
    const dist = []; data.roadDist.forEach(d => dist.push(d, d));
    g.setAttribute('dist', new THREE.Float32BufferAttribute(dist, 1));
    const idx = []; for (let k = 0; k < m-1; k++) { const a = 2*k; idx.push(a, a+2, a+1, a+1, a+2, a+3); }
    g.setIndex(idx); return g;
  }, []);
  const mat = useMemo(() => new THREE.ShaderMaterial({
    uniforms: {uReach: {value: 0}},
    vertexShader: `attribute float dist; varying float vD; void main(){ vD = dist; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} `,
    fragmentShader: `uniform float uReach; varying float vD;
      void main(){ float on = 1.0 - smoothstep(uReach - 30.0, uReach, vD);
        vec3 off = vec3(0.10,0.11,0.14); vec3 lit = vec3(1.0,0.72,0.32);
        gl_FragColor = vec4(mix(off, lit, on), 1.0);}`,
    polygonOffset: true, polygonOffsetFactor: -4, side: THREE.DoubleSide,
  }), []);
  mat.uniforms.uReach.value = reach;
  return <mesh geometry={geo} material={mat} />;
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

const Cam = ({f}) => {
  const {camera} = useThree();
  const c = data.cams[Math.min(f, data.cams.length - 1)];
  const [px, py, pz, rx, ry, rz, dx, dy, dz, fx, fy, fz] = c;
  camera.position.set(px, py, pz);
  const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(rx, ry, rz), new THREE.Vector3(-dx, -dy, -dz), new THREE.Vector3(-fx, -fy, -fz));
  camera.quaternion.setFromRotationMatrix(m);
  camera.fov = data.fov; camera.near = 5; camera.far = 40000; camera.updateProjectionMatrix();
  return null;
};

export const Scene3D = ({shot = 'shot2-km136'}) => {
  data = SCENES[shot];
  const f = useCurrentFrame(); const {width, height} = useVideoConfig();
  const reach = 250 + f * 12;
  return (
    <AbsoluteFill style={{background: '#0b0f18'}}>
      <ThreeCanvas width={width} height={height} linear flat>
        <color attach="background" args={['#0b0f18']} />
        <Cam f={f} />
        <Terrain />
        <Road reach={reach} />
        <Poles reach={reach} />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
