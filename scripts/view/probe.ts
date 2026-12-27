// A map of who is where in a picture (scripts/batch_sight.py). Laid into a build of its own, never into the build a film is rendered from.
// Every mesh is drawn once more in a flat colour that says whose it is, small, with the scenery and the dark outlines, from the film's own camera.
// So it sees what the shot list alone cannot know: a roof, a trunk or a hill of the setting that stands in the way.
import * as THREE from "three";
const PW = 108, PH = 192, buf = new Uint8Array(PW * PH * 4), mats = new Map<string, THREE.ShaderMaterial>(); let target: THREE.WebGLRenderTarget | null = null;
const vert = `uniform float wide; void main(){ vec3 q = position;
 if (wide > 0.0) { float sc = length((modelMatrix * vec4(normalize(normal), 0.0)).xyz); q += normalize(normal) * wide / max(sc, 0.05); }
 vec4 p = vec4(q, 1.0);
#ifdef USE_INSTANCING
 p = instanceMatrix * p;
#endif
 gl_Position = projectionMatrix * modelViewMatrix * p; }`;
const frag = `uniform vec3 who; void main(){ gl_FragColor = vec4(who, 1.0); }`;
const first = (m: any) => (Array.isArray(m) ? m[0] : m);
/** how far the dark outline of the kit is drawn outside its shape: from inside a thing the outline is all there is to see */
const hull = (m: any) => { const w = parseFloat(String(m.customProgramCacheKey?.() ?? "")); return isFinite(w) && w > 0 && w < 0.5 ? w : 0.03; };
export const probe = (s: any, f: number) => {
  const P = (globalThis as any).__SIGHT; if (!P || P.f !== f) return; const { gl, scene } = s, camera = s.camera as THREE.PerspectiveCamera, ids: string[] = P.ids;
  target ??= new THREE.WebGLRenderTarget(PW, PH, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, colorSpace: THREE.NoColorSpace } as any); scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);
  const list: { m: any; id: number; n: number; mat: any }[] = [], aside: any[] = [];
  const walk = (o: any, id: number) => { if (!o.visible) return; const mine = o.userData?.sight !== undefined ? ids.indexOf(o.userData.sight) + 2 : id;
    if (o.isMesh) { const m = first(o.material); if ((m.transparent && (m.opacity ?? 1) < 0.55) || m.blending === THREE.AdditiveBlending) aside.push(o); else list.push({ m: o, id: mine, n: list.length + 1, mat: o.material }); } // what can be seen through hides nothing
    else if (o.isSprite || o.isPoints || o.isLine) aside.push(o);
    for (const c of o.children) walk(c, mine); };
  walk(scene, 1); const were = aside.map((o) => o.layers.mask); aside.forEach((o) => o.layers.set(31));
  for (const q of list) { const side = first(q.mat).side, key = `${q.id}|${q.n}|${side}`; let m = mats.get(key);
    if (!m) { m = new THREE.ShaderMaterial({ uniforms: { wide: { value: side === THREE.BackSide ? hull(first(q.mat)) : 0 }, who: { value: new THREE.Vector3(q.id / 255, (q.n % 256) / 255, Math.floor(q.n / 256) / 255) } }, vertexShader: vert, fragmentShader: frag, side, blending: THREE.NoBlending, toneMapped: false }); mats.set(key, m); }
    q.m.material = m; }
  const kept = { bg: scene.background, fog: scene.fog, shadow: gl.shadowMap.enabled, colour: new THREE.Color(), alpha: gl.getClearAlpha(), auto: gl.autoClear }; gl.getClearColor(kept.colour);
  scene.background = null; scene.fog = null; gl.shadowMap.enabled = false; gl.setClearColor(0x000000, 0); gl.autoClear = true;
  const shoot = () => { gl.setRenderTarget(target); gl.clear(); gl.render(scene, camera); gl.readRenderTargetPixels(target, 0, 0, PW, PH, buf); gl.setRenderTarget(null); };
  shoot(); const all = new Uint8Array(buf), one = new Map<number, number>(); let theirs = 0;
  for (let i = 0; i < PW * PH; i++) { const id = all[i * 4], n = all[i * 4 + 1] + 256 * all[i * 4 + 2]; if (!id) continue; one.set(n, (one.get(n) ?? 0) + 1); if (id > 1) theirs++; }
  const big = [...one.entries()].sort((a, b) => b[1] - a[1])[0], owner = big ? list[big[0] - 1] : undefined;
  const view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), seen: any[] = [];
  /** a box that faces the camera, as [left, right, top, bottom] of the picture, 0 to 1 from the top */
  const rect = (b: any) => { const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1); let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
    for (const i of [-1, 1]) for (const j of [-1, 1]) { const v = new THREE.Vector3(...(b.c as [number, number, number])).addScaledVector(right, (i * b.w) / 2).addScaledVector(up, (j * b.h) / 2).project(camera); if (v.z > 1) return null; x0 = Math.min(x0, (v.x + 1) / 2); x1 = Math.max(x1, (v.x + 1) / 2); y0 = Math.min(y0, (1 - v.y) / 2); y1 = Math.max(y1, (1 - v.y) / 2); }
    return [x0, x1, y0, y1]; };
  for (const th of P.things) { const id = ids.indexOf(th.id) + 2, mine = list.filter((q) => q.id === id); if (!mine.length) continue; const box = new THREE.Box3(); mine.forEach((q) => box.expandByObject(q.m)); if (!view.intersectsBox(box)) continue;
    const rest = list.filter((q) => q.id !== id).map((q) => [q.m, q.m.layers.mask] as const); rest.forEach(([m]) => m.layers.set(31)); shoot(); rest.forEach(([m, k]) => (m.layers.mask = k));
    const count = (r: number[] | null) => { let full = 0, vis = 0; if (r) for (let y = Math.max(0, Math.floor((1 - r[3]) * PH)); y <= Math.min(PH - 1, Math.ceil((1 - r[2]) * PH)); y++) for (let x = Math.max(0, Math.floor(r[0] * PW)); x <= Math.min(PW - 1, Math.ceil(r[1] * PW)); x++) { const i = (y * PW + x) * 4; if (buf[i] === id) { full++; if (all[i] === id) vis++; } } return { full, vis }; };
    const whole = count([0, 1, 0, 1]); if (whole.full < 40) continue; const at = th.face ? rect(th.face) : null, face = at ? count(at) : null; seen.push({ id: th.id, alive: th.alive, ...whole, ...(face && face.full > 5 ? { face: { ...face, at: at!.map((v) => Math.round(v * 1000) / 1000) } } : {}) }); }
  for (const q of list) q.m.material = q.mat; aside.forEach((o, i) => (o.layers.mask = were[i])); scene.background = kept.bg; scene.fog = kept.fog; gl.shadowMap.enabled = kept.shadow; gl.setClearColor(kept.colour, kept.alpha); gl.autoClear = kept.auto;
  const part = (n: number) => Math.round((n / (PW * PH)) * 1000) / 1000; console.log("SIGHT " + JSON.stringify({ f, shot: P.shot, flat: big ? part(big[1]) : 0, of: owner ? (owner.id === 1 ? "" : ids[owner.id - 2]) : "", theirs: part(theirs), seen: seen.map((x) => ({ ...x, full: part(x.full), vis: part(x.vis), ...(x.face ? { face: { at: x.face.at, full: part(x.face.full), vis: part(x.face.vis) } } : {}) })) }));
};
