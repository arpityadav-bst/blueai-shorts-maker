import * as THREE from "three";

/** The voxel look: every thing in the picture is rebuilt from small cubes that sit on one grid of the world, frame by frame.
 *  A thing takes the cells its surface passes through. A cube has the colour of the thing there: its material, its painted picture, its vertex colours.
 *  The cube is a fixed part of what the shot frames (about 88 of them from top to bottom at the distance of what the shot is about), so a face in a close shot is still a face.
 *  Left as they are: what is far larger than the picture (the ground, water, hills), grass by the thousand, glows and smoke, and whatever is outside the picture. */
const PER = 88;
type Cells = { sig: string; at: Int32Array; col: Float32Array; whole: boolean };
const done = new WeakMap<object, Cells>(), pictures = new WeakMap<object, { v: number; pic: { w: number; h: number; d: Uint8ClampedArray } | null }>(), cubes = new WeakMap<THREE.Scene, THREE.InstancedMesh>();
const lin = (v: number) => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
const pictureOf = (t: THREE.Texture) => { const img: any = t.image; if (!img?.width) return null; if (pictures.get(t)?.v !== t.version) { const w = Math.min(96, img.width), h = Math.min(96, img.height), c = document.createElement("canvas"); c.width = w; c.height = h;
  const x = c.getContext("2d", { willReadFrequently: true })!; let d: Uint8ClampedArray | null = null; try { x.drawImage(img, 0, 0, w, h); d = x.getImageData(0, 0, w, h).data; } catch { d = null; } pictures.set(t, { v: t.version, pic: d ? { w, h, d } : null }); } return pictures.get(t)!.pic; };

const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), Q = new THREE.Vector3(), tint = new THREE.Color();
/** the cells one thing fills, with their colours. Kept until the thing moves or changes colour */
const cellsOf = (o: any, m: any, vs: number): Cells => { const g: THREE.BufferGeometry = o.geometry, e = o.matrixWorld.elements, glow = m.emissive ? (m.emissiveIntensity ?? 1) : 0;
  const sig = `${vs}|${g.uuid}.${(g.attributes.position as any).version}|${m.color.getHex()}|${m.map ? m.map.uuid + "." + m.map.version : ""}|${glow ? m.emissive.getHex() + "*" + glow : ""}|` + Array.from(e, (n: number) => n.toFixed(4)).join(","), had = done.get(o); if (had && had.sig === sig) return had;
  const pos = g.attributes.position as THREE.BufferAttribute, idx = g.index ? (g.index.array as ArrayLike<number>) : null, count = idx ? idx.length : pos.count, uv = g.attributes.uv as THREE.BufferAttribute | undefined, vc = m.vertexColors ? (g.attributes.color as THREE.BufferAttribute | undefined) : undefined;
  const pic = m.map && uv ? pictureOf(m.map) : null, rep = m.map?.repeat, off = m.map?.offset, flip = m.map?.flipY !== false, base = [m.color.r + (glow ? m.emissive.r * glow : 0), m.color.g + (glow ? m.emissive.g * glow : 0), m.color.b + (glow ? m.emissive.b * glow : 0)];
  const cell = new Map<number, number>(), at: number[] = [], col: number[] = []; let whole = true;
  const put = (p: THREE.Vector3, u: number, v: number, r: number, gg: number, b: number) => { const ix = Math.floor(p.x / vs), iy = Math.floor(p.y / vs), iz = Math.floor(p.z / vs), key = ix + 4096 + (iy + 4096) * 8192 + (iz + 4096) * 67108864; if (cell.has(key)) return; cell.set(key, at.length / 3); at.push(ix, iy, iz);
    let cr = base[0] * r, cg = base[1] * gg, cb = base[2] * b; if (pic) { let s = u * (rep?.x ?? 1) + (off?.x ?? 0), t = v * (rep?.y ?? 1) + (off?.y ?? 0); s -= Math.floor(s); t -= Math.floor(t); if (flip) t = 1 - t; const i = (Math.min(pic.h - 1, Math.floor(t * pic.h)) * pic.w + Math.min(pic.w - 1, Math.floor(s * pic.w))) * 4; cr *= lin(pic.d[i] / 255); cg *= lin(pic.d[i + 1] / 255); cb *= lin(pic.d[i + 2] / 255); }
    col.push(cr, cg, cb); };
  g.computeBoundingSphere(); const sc = Math.max(Math.hypot(e[0], e[1], e[2]), Math.hypot(e[4], e[5], e[6]), Math.hypot(e[8], e[9], e[10]));
  if (g.boundingSphere!.radius * sc < vs * 0.65) put(Q.copy(g.boundingSphere!.center).applyMatrix4(o.matrixWorld), 0.5, 0.5, 1, 1, 1);  // smaller than a cube (an eye, a button): exactly one cube
  else for (let i = 0; i < count; i += 3) { const a = idx ? idx[i] : i, b = idx ? idx[i + 1] : i + 1, c = idx ? idx[i + 2] : i + 2; A.fromBufferAttribute(pos, a).applyMatrix4(o.matrixWorld); B.fromBufferAttribute(pos, b).applyMatrix4(o.matrixWorld); C.fromBufferAttribute(pos, c).applyMatrix4(o.matrixWorld);
    const n = Math.max(1, Math.ceil(Math.max(A.distanceTo(B), B.distanceTo(C), C.distanceTo(A)) / (vs * 0.5))); if (n > 260) { whole = false; break; }  // a face larger than the picture: this thing is a wall or a ground and stays as it is
    for (let j = 0; j <= n; j++) for (let q = 0; q <= n - j; q++) { const wb = j / n, wc = q / n, wa = 1 - wb - wc; Q.set(A.x * wa + B.x * wb + C.x * wc, A.y * wa + B.y * wb + C.y * wc, A.z * wa + B.z * wb + C.z * wc);
      put(Q, uv ? uv.getX(a) * wa + uv.getX(b) * wb + uv.getX(c) * wc : 0, uv ? uv.getY(a) * wa + uv.getY(b) * wb + uv.getY(c) * wc : 0, vc ? vc.getX(a) * wa + vc.getX(b) * wb + vc.getX(c) * wc : 1, vc ? vc.getY(a) * wa + vc.getY(b) * wb + vc.getY(c) * wc : 1, vc ? vc.getZ(a) * wa + vc.getZ(b) * wb + vc.getZ(c) * wc : 1); } }
  const out = { sig, at: Int32Array.from(at), col: Float32Array.from(col), whole }; done.set(o, out); return out; };

/** builds the cubes for this frame and hides what they stand for. Returns how to put everything back */
export const voxelize = (scene: THREE.Scene, camera: THREE.Camera, skip: (o: any) => boolean): (() => void) => {
  const cam = camera as THREE.PerspectiveCamera, D = (cam.userData.grain as number) || (cam.userData.focus as number) || 5,  // grain: the same through a whole shot, so the cubes do not change size while the camera moves in
     tall = (2 * D * Math.tan(((cam.fov ?? 34) * Math.PI) / 360)) / (cam.zoom || 1);
  const vs = Math.pow(Math.SQRT2, Math.round(Math.log(tall / PER) / Math.log(Math.SQRT2))), view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), box = new THREE.Box3(), size = new THREE.Vector3();
  let list: { o: any; m: any; big: number; c?: Cells }[] = [];
  scene.traverse((o: any) => { if (!o.isMesh || !o.visible || o.isInstancedMesh || o.userData.cubes || !o.geometry?.attributes?.position || skip(o)) return; for (let p = o.parent; p; p = p.parent) if (!p.visible) return;
    const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!m?.color) return; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); if (!view.intersectsObject(o)) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld).getSize(size); const big = Math.max(size.x, size.y, size.z); if (big > tall * 1.3) return; list.push({ o, m, big }); });
  list.sort((a, b) => b.big - a.big);  // small things last: an eye wins its cell from the head it sits on
  const all = new Map<number, number>(), at: number[] = [], col: number[] = [];
  for (const one of list) one.c = cellsOf(one.o, one.m, vs); list = list.filter((x) => x.c!.whole);
  for (const { c: c_ } of list) { const c = c_!; for (let i = 0; i < c.at.length; i += 3) { const key = c.at[i] + 4096 + (c.at[i + 1] + 4096) * 8192 + (c.at[i + 2] + 4096) * 67108864; let n = all.get(key); if (n === undefined) { n = at.length / 3; all.set(key, n); at.push(c.at[i], c.at[i + 1], c.at[i + 2]); col.push(0, 0, 0); } col[n * 3] = c.col[i]; col[n * 3 + 1] = c.col[i + 1]; col[n * 3 + 2] = c.col[i + 2]; } }
  let im = cubes.get(scene); const need = at.length / 3;
  if (!im || im.instanceMatrix.count < need) { if (im) { scene.remove(im); im.dispose(); } im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: 0.85 }), Math.ceil(need * 1.5) + 64); im.userData.cubes = true; im.castShadow = im.receiveShadow = true; im.frustumCulled = false; cubes.set(scene, im); }
  const M = new THREE.Matrix4(), s = vs * 0.95; for (let i = 0; i < need; i++) { M.makeScale(s, s, s).setPosition((at[i * 3] + 0.5) * vs, (at[i * 3 + 1] + 0.5) * vs, (at[i * 3 + 2] + 0.5) * vs); im.setMatrixAt(i, M); im.setColorAt(i, tint.setRGB(col[i * 3], col[i * 3 + 1], col[i * 3 + 2])); }
  im.count = need; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; im.visible = true; if (im.parent !== scene) scene.add(im);
  for (const { o } of list) o.visible = false;
  return () => { for (const { o } of list) o.visible = true; scene.remove(im!); }; };
