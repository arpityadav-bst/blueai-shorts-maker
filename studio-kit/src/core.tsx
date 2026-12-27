import React, { useMemo } from "react";
import * as THREE from "three";
import { useFrame, useThree } from "@react-three/fiber";
import { interpolate, Easing, useCurrentFrame } from "remotion";
import { draw, dressed, glows, takes } from "./looks";
import { lightly } from "./light";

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

/** Marks who is alive: wrap each living being (a person, an animal) in it. Nothing in the picture changes; a look that tells the living from things (the heat camera) reads it. Films from a shot list are marked by the player */
export const Alive: React.FC<{ children: React.ReactNode }> = ({ children }) => <group userData={{ alive: true }}>{children}</group>;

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
/** focus: how far away what the shot is about stands. Left out, it is the distance to `at`. grain: one such distance for the whole shot, also while the camera moves in or out:
 *  a look measures what must not change size in a shot by it (the cubes of the voxel look). Left out, it is the focus */
export type Cam = { pos: V3; at: V3; fov?: number; roll?: number; fit?: Fit; focus?: number; grain?: number;
  /** light only: how soft what stands behind is drawn, 0 to 1, and from which distance on (player.tsx decides it: one close face and nothing else of the story) */
  soft?: number; edge?: number };
export const Rig: React.FC<{ cam: Cam }> = ({ cam }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera, frame = useCurrentFrame(); useFrame((s) => { dressed(s.scene); if (glows()) lightly(s); else draw(s, frame); }, takes() || glows() ? 1 : 0);  // the look of the film, on everything in the scene. A look that draws the frame itself takes the drawing over
  useMemo(() => {
    camera.position.set(...cam.pos); camera.fov = cam.fov ?? 34; camera.near = 0.1; camera.far = 200; camera.up.set(0, 1, 0);
    camera.lookAt(...cam.at); if (cam.roll) camera.rotateZ(cam.roll);
    const [z, up] = cam.fit ?? [1, 0]; camera.zoom = z; camera.setViewOffset(W, H, 0, up * H, W, H);
    camera.updateProjectionMatrix(); camera.updateMatrixWorld(); camera.userData.focus = cam.focus ?? Math.hypot(cam.pos[0] - cam.at[0], cam.pos[1] - cam.at[1], cam.pos[2] - cam.at[2]); camera.userData.grain = cam.grain ?? camera.userData.focus; camera.userData.soft = cam.soft ?? 0; camera.userData.edge = cam.edge ?? 0;
  }, [cam.pos.join(), cam.at.join(), cam.fov, cam.roll, cam.fit?.join(), cam.focus, cam.grain, cam.soft, cam.edge]);
  return null;
};
/** camera shake that dies out */
export const shake = (f: number, at: number, amp: number, len = 12): V3 => {
  if (f < at || f > at + len) return [0, 0, 0];
  const a = amp * (1 - (f - at) / len);
  return [Math.sin(f * 2.9) * a, Math.cos(f * 3.7) * a, 0];
};
/** one hard push of the camera along a blow, gone in 8 frames: add it to both pos and at. `way` = the direction of the blow */
export const jolt = (f: number, at: number, way: V3, amp = 0.16): V3 => { const t = f - at; if (t < 0 || t > 8) return [0, 0, 0]; const a = amp * Math.exp(-t * 0.55) * Math.cos(t * 1.5); return [way[0] * a, way[1] * a, way[2] * a]; };
/** story time that stands still for `hold` frames on each contact, then runs on (a heavy hit is felt because everything stops): const t = stop(f, [[120, 4], [260, 5]]) */
export const stop = (f: number, hits: [number, number][]) => hits.reduce((t, [at, hold]) => (f <= at ? t : f < at + hold ? t - (f - at) : t - hold), f);
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

/** soft studio reflections, so shiny things look shiny */
const Env: React.FC<{ night: number }> = ({ night }) => {
  const { gl, scene } = useThree();
  useMemo(() => {
    const s = new THREE.Scene(), add = (c: string, i: number, p: V3, q: V3) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...q), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(...p); s.add(m); };
    s.background = new THREE.Color("#7FB9E8");
    add("#E2A860", 0.9, [0, -8, 0], [60, 1, 60]); add("#ffffff", 7, [6, 9, 8], [5, 0.5, 5]); add("#ffffff", 5, [12, 5, -2], [0.5, 7, 3]); add("#ffffff", 3, [-12, 5, 3], [0.5, 6, 3]);
    const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(s, 0.02).texture;
  }, [gl, scene]);
  useMemo(() => { scene.environmentIntensity = 0.42 * (1 - night * 0.6); }, [scene, night]);  // of this very frame: several tabs draw one film, each beginning somewhere else
  return null;
};

/** The main light of a shot. Give it a reason in the picture: `from` = where it comes from (a window on the left, a fire low in front), `color`, `key` = how strong, `fill` = how much
 *  the shadows are lifted (1 = bright all over, .3 = one side of a face stays dark). Left out, it is the kit's even daylight. */
export const Lights: React.FC<{ night?: number; at?: V3; from?: V3; color?: string; key_?: number; fill?: number }> = ({ night = 0, at = [0, 0, 4], from = [9, 19, 11], color, key_ = 1, fill = 1 }) => (
  <>
    <Env night={night} />
    <hemisphereLight args={[mixC("#EAF6FF", "#5B6FC8", night), mixC("#E8B878", "#2B2B52", night), lerp(2.1, 1.1, night) * fill]} />
    <directionalLight position={[at[0] + from[0], from[1], at[2] + from[2]]} target-position={at} intensity={lerp(3.3, 1.1, night) * key_} color={color ?? mixC("#FFF3DA", "#9DB4FF", night)} castShadow
      shadow-mapSize={[2048, 2048]} shadow-camera-left={-17} shadow-camera-right={17} shadow-camera-top={20} shadow-camera-bottom={-17} shadow-camera-far={70} shadow-bias={-0.0006} shadow-normalBias={0.03} />
  </>
);

let halo: THREE.Texture | null = null;
/** a soft shine round a lamp, a fire, a spark, an eye: put it where the light is. It always faces the lens */
export const Glow: React.FC<{ p: V3; s: number; c?: string; a?: number }> = ({ p, s, c = "#FFB45E", a = 0.7 }) => {
  if (!halo) { const e = document.createElement("canvas"); e.width = e.height = 128; const x = e.getContext("2d")!, g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.35, "rgba(255,255,255,.35)"); g.addColorStop(1, "rgba(255,255,255,0)"); x.fillStyle = g; x.fillRect(0, 0, 128, 128); halo = new THREE.CanvasTexture(e); }
  return <sprite position={p} scale={[s, s, 1]}><spriteMaterial map={halo} color={c} opacity={a} transparent depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} /></sprite>;
};
/** the finish of the lens over the whole picture, under the captions: darker corners, a breath of colour. dark 0 to 1 */
export const Finish: React.FC<{ dark?: number; tint?: string; tintA?: number }> = ({ dark = 0.35, tint = "#FF9A4A", tintA = 0 }) => (
  <div style={{ position: "absolute", inset: 0, pointerEvents: "none", background: `radial-gradient(ellipse 75% 62% at 50% 46%, rgba(0,0,0,0) 55%, rgba(8,6,20,${dark}) 100%)` }}>
    <div style={{ position: "absolute", inset: 0, background: tint, opacity: tintA, mixBlendMode: "soft-light" }} /></div>
);
