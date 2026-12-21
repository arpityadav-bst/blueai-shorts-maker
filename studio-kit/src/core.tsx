import React, { useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { interpolate, Easing } from "remotion";

export type V3 = [number, number, number];
export const W = 1080, H = 1920;
export const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
/** eased value between two frames, clamped */
export const k = (f: number, a: number, b: number, from = 0, to = 1, e: (n: number) => number = Easing.inOut(Easing.cubic)) =>
  interpolate(f, [a, b], [from, to], { ...cl, easing: e });
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const mixV = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
/** a quick pop: 0 before, overshoots, settles at 1 */
export const pop = (f: number, at: number, len = 10) => k(f, at, at + len, 0, 1, Easing.out(Easing.back(2.6)));
/** one bump 0..1..0 */
export const bump = (f: number, at: number, len = 10) => (f < at || f > at + len ? 0 : Math.sin(((f - at) / len) * Math.PI));
export const mixC = (a: string, b: string, t: number) => "#" + new THREE.Color(a).lerp(new THREE.Color(b), t).getHexString();

/** dark toon outline: the same shape, pushed out along its normals, drawn inside out */
const outlines = new Map<string, THREE.Material>();
const outline = (w: number, c: string) => {
  const key = w + c;
  if (!outlines.has(key)) {
    const m = new THREE.MeshBasicMaterial({ color: c, side: THREE.BackSide });
    m.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace("#include <begin_vertex>",
        `vec3 transformed = position; vec3 wn = normalize(normalMatrix * normal); float sc = length((modelMatrix * vec4(normalize(normal), 0.0)).xyz); transformed += normalize(normal) * ${w.toFixed(4)} / max(sc, 0.05);`);
    };
    m.customProgramCacheKey = () => key;
    outlines.set(key, m);
  }
  return outlines.get(key)!;
};

/** one toy-like part: glossy material, soft shadow, outline */
export const Part: React.FC<{
  g: THREE.BufferGeometry; c?: string; p?: V3; r?: V3; s?: V3 | number; o?: number; oc?: string; rough?: number; glow?: string; gi?: number;
  vc?: boolean; shadow?: boolean; metal?: number; children?: React.ReactNode;
}> = ({ g, c = "#fff", p, r, s = 1, o = 0.03, oc = "#33201A", rough = 0.5, glow, gi = 1, vc, shadow = true, metal = 0, children }) => (
  <group position={p} rotation={r} scale={s as number}>
    <mesh geometry={g} castShadow={shadow} receiveShadow>
      <meshStandardMaterial color={vc ? "#fff" : c} vertexColors={vc} roughness={rough} metalness={metal} emissive={glow ?? "#000"} emissiveIntensity={glow ? gi : 0} />
    </mesh>
    {o > 0 && <mesh geometry={g} material={outline(o, oc)} />}
    {children}
  </group>
);

export const G = {
  ball: new THREE.SphereGeometry(1, 36, 26),
  low: new THREE.SphereGeometry(1, 14, 10),
  cyl: new THREE.CylinderGeometry(1, 1, 1, 24),
  cone: new THREE.ConeGeometry(1, 1, 20),
  box: new THREE.BoxGeometry(1, 1, 1),
  cap: new THREE.CapsuleGeometry(0.5, 1, 8, 16),
  tor: new THREE.TorusGeometry(1, 0.16, 12, 36),
};

/** fit = [zoom, lift]: keeps characters out of the strip the YouTube and Instagram buttons cover (bottom 25%, right 14% of the lower half) */
export type Fit = [number, number];
export type Cam = { pos: V3; at: V3; fov?: number; roll?: number; fit?: Fit };
export const Rig: React.FC<{ cam: Cam }> = ({ cam }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  useMemo(() => {
    camera.position.set(...cam.pos); camera.fov = cam.fov ?? 34; camera.near = 0.1; camera.far = 200; camera.up.set(0, 1, 0);
    camera.lookAt(...cam.at); if (cam.roll) camera.rotateZ(cam.roll);
    const [z, up] = cam.fit ?? [1, 0]; camera.zoom = z; camera.setViewOffset(W, H, 0, up * H, W, H);
    camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  }, [cam.pos.join(), cam.at.join(), cam.fov, cam.roll, cam.fit?.join()]);
  return null;
};
/** camera shake that dies out */
export const shake = (f: number, at: number, amp: number, len = 12): V3 => {
  if (f < at || f > at + len) return [0, 0, 0];
  const a = amp * (1 - (f - at) / len);
  return [Math.sin(f * 2.9) * a, Math.cos(f * 3.7) * a, 0];
};
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

/** soft studio reflections, so shiny things look shiny */
const Env: React.FC<{ night: number }> = ({ night }) => {
  const { gl, scene } = useThree();
  useMemo(() => {
    const s = new THREE.Scene(), add = (c: string, i: number, p: V3, q: V3) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...q), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(...p); s.add(m); };
    s.background = new THREE.Color("#7FB9E8");
    add("#E2A860", 0.9, [0, -8, 0], [60, 1, 60]); add("#ffffff", 7, [6, 9, 8], [5, 0.5, 5]); add("#ffffff", 5, [12, 5, -2], [0.5, 7, 3]); add("#ffffff", 3, [-12, 5, 3], [0.5, 6, 3]);
    const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(s, 0.02).texture; scene.environmentIntensity = 0.42 * (1 - night * 0.6);
  }, [gl, scene]);
  return null;
};

export const Lights: React.FC<{ night?: number; at?: V3 }> = ({ night = 0, at = [0, 0, 4] }) => (
  <>
    <Env night={night} />
    <hemisphereLight args={[mixC("#EAF6FF", "#5B6FC8", night), mixC("#E8B878", "#2B2B52", night), lerp(2.1, 1.1, night)]} />
    <directionalLight position={[at[0] + 9, 19, at[2] + 11]} target-position={at} intensity={lerp(3.3, 1.1, night)} color={mixC("#FFF3DA", "#9DB4FF", night)} castShadow
      shadow-mapSize={[2048, 2048]} shadow-camera-left={-17} shadow-camera-right={17} shadow-camera-top={20} shadow-camera-bottom={-17} shadow-camera-far={70} shadow-bias={-0.0006} shadow-normalBias={0.03} />
  </>
);
