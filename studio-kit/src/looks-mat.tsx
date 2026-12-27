import * as THREE from "three";

/** The looks that are made with materials and shapes. A setting's own material is never changed: for the moment a frame is drawn each lit material is swapped for the look's
 *  own, which follows its colour, picture and see-through every frame, and is put back afterwards (draw in looks.tsx). Unlit things (a painted face, a sign, a photo, the sun) are kept as they are. */
/** a material whose shader the setting changed itself (a ghost that fades at its hem): it keeps its own drawing in every look */
export const own = (m: any) => !!m && m.onBeforeCompile !== THREE.Material.prototype.onBeforeCompile;
const isLit = (m: any) => !!m && !own(m) && (m.isMeshStandardMaterial || m.isMeshPhongMaterial || m.isMeshLambertMaterial || m.isMeshToonMaterial);
const kept = new WeakMap<object, Map<string, any>>();
const made = <T,>(o: object, key: string, make: () => T): T => { let m = kept.get(o); if (!m) kept.set(o, (m = new Map())); if (!m.has(key)) m.set(key, make()); return m.get(key); };
const SAME = ["map", "alphaMap", "vertexColors", "transparent", "opacity", "alphaTest", "side", "depthWrite", "depthTest", "colorWrite", "visible", "fog", "blending", "polygonOffset", "polygonOffsetFactor", "polygonOffsetUnits"];
const STALE = new Set(["map", "alphaMap", "vertexColors", "transparent", "side", "alphaTest", "fog"]);
const tmp = new THREE.Color(), WHITE = new THREE.Color(1, 1, 1), BLACK = new THREE.Color(0, 0, 0);
/** the look's material takes what the setting's has right now. glow: an unlit one shows the setting's own shine as colour */
const follow = (d: any, o: any, glow = false) => { let stale = false; for (const key of SAME) if (d[key] !== o[key]) { if (STALE.has(key)) stale = true; d[key] = o[key]; }
  d.color.copy(o.color); if (o.emissive) { if (glow) d.color.add(tmp.copy(o.emissive).multiplyScalar(o.emissiveIntensity ?? 1)); else if (d.emissive) { d.emissive.copy(o.emissive); d.emissiveIntensity = o.emissiveIntensity; d.emissiveMap = o.emissiveMap; } }
  if (stale) d.needsUpdate = true; return d; };

/** the one colour of a pattern that is alike all over, or null for a picture, a face, a sign. Kept until the picture is painted anew */
const read = new WeakMap<object, { v: number; tint: THREE.Color | null; holes: boolean }>();
const readOf = (t: THREE.Texture) => { const had = read.get(t); if (had && had.v === t.version) return had; const out = { v: t.version, tint: null as THREE.Color | null, holes: false }; read.set(t, out); const img: any = t.image; if (!img?.width) return out;
  try { const e = document.createElement("canvas"); e.width = e.height = 4; const x = e.getContext("2d", { willReadFrequently: true })!; x.imageSmoothingQuality = "high"; const mid = document.createElement("canvas"); mid.width = mid.height = 64; const y = mid.getContext("2d", { willReadFrequently: true })!; y.imageSmoothingQuality = "high"; y.drawImage(img, 0, 0, 64, 64); x.drawImage(mid, 0, 0, 4, 4);
    const d = x.getImageData(0, 0, 4, 4).data, sum = [0, 0, 0]; let clear = false; for (let i = 0; i < 64; i += 4) { if (d[i + 3] < 250) clear = true; for (const j of [0, 1, 2]) sum[j] += d[i + j] / 16; }
    const all = y.getImageData(0, 0, 64, 64).data, bins = new Map<number, number[]>();  // the colour there is most of: the mean of green leaves and brown ones is mud
    for (let i = 0; i < all.length; i += 4) { const key = (all[i] >> 5) * 64 + (all[i + 1] >> 5) * 8 + (all[i + 2] >> 5), q = bins.get(key) ?? [0, 0, 0, 0]; bins.set(key, q); q[0] += all[i]; q[1] += all[i + 1]; q[2] += all[i + 2]; q[3]++; }
    const most = [...bins.values()].reduce((m, q) => (q[3] > m[3] ? q : m)), main = most.slice(0, 3).map((v) => v / most[3] / 255);
    let far = 0; for (let i = 0; i < 64; i += 4) far = Math.max(far, ...[0, 1, 2].map((j) => Math.abs(d[i + j] - sum[j]))); out.holes = clear; out.tint = clear || far > 34 ? null : new THREE.Color().setRGB(main[0], main[1], main[2], THREE.SRGBColorSpace);
  } catch { /* a picture that cannot be read (raw data, another site's file) is taken as a picture without holes */ } return out; };
export const tintOf = (t: THREE.Texture): THREE.Color | null => readOf(t).tint;
/** true for a picture with see-through parts: words on a clear sheet, a leaf cut out */
export const holes = (t: THREE.Texture) => readOf(t).holes;

/** flat colours with no light on them: what the shader looks draw from */
export const albedo = (o: any) => (isLit(o) ? follow(made(o, "albedo", () => new THREE.MeshBasicMaterial({ toneMapped: false })), o, true) : null);
/** the same, and a pattern that is alike all over (grass, planks) is one colour: nothing but clean shapes */
export const plainMat = (o: any) => { const d = albedo(o); if (!d) return null; const c = o.map && !o.transparent ? tintOf(o.map) : null; if (c) { if (d.map) { d.map = null; d.needsUpdate = true; } d.color.multiply(c); } return d; };
/** how warm a thing is, as a grey: the living are warm, a lamp or a fire is hot, the rest is as cool as its colour. One material may clothe a person and a chair: each gets its own warmth. A picture, a sign, a face stay readable: their own picture, in the warmth of what carries it */
export const heatMat = (o: any, mesh: any) => { if (!o?.color || own(o)) return null; let alive = false; for (let p = mesh; p; p = p.parent) if (p.userData?.alive) { alive = true; break; }
  const d = made(o, alive ? "heat of the living" : "heat", () => new THREE.MeshBasicMaterial({ toneMapped: false, fog: false })), c = o.color, warm = Math.min(0.5, Math.max(-0.3, c.r - 0.5 * (c.g + c.b))), glow = o.emissive ? Math.max(o.emissive.r, o.emissive.g, o.emissive.b) * (o.emissiveIntensity ?? 1) : 0;
  const picture = o.map && !tintOf(o.map) ? o.map : null, lamp = o.isMeshBasicMaterial && !o.map && c.r > 0.75 && warm > 0.1 ? 0.45 : 0;
  const h = alive ? Math.min(0.97, 0.8 + 0.3 * warm) : picture ? 0.36 : Math.min(0.92, 0.14 + 0.14 * (0.3 * c.r + 0.59 * c.g + 0.11 * c.b) + 0.3 * Math.max(0, warm) + 0.5 * Math.min(1, glow) + lamp);
  d.color.setRGB(h, h, h); const see = picture ? !!o.transparent : !!o.transparent && o.opacity < 0.95; if (d.map !== picture || d.transparent !== see || d.alphaTest !== (picture ? o.alphaTest : 0) || d.side !== o.side) { d.map = picture; d.transparent = see; d.alphaTest = picture ? o.alphaTest : 0; d.side = o.side; d.needsUpdate = true; }
  d.visible = o.visible; d.depthWrite = o.depthWrite; d.depthTest = o.depthTest; d.colorWrite = o.colorWrite; d.opacity = see ? o.opacity : 1; return d; };

const ramp = (() => { const vals = [110, 185, 255], d = new Uint8Array(vals.length * 4); vals.forEach((v, i) => { d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = v; d[i * 4 + 3] = 255; });
  const t = new THREE.DataTexture(d, vals.length, 1, THREE.RGBAFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
/** three steps of light and no more */
export const toonMat = (o: any) => (isLit(o) && !o.isMeshToonMaterial ? follow(made(o, "toon", () => new THREE.MeshToonMaterial({ gradientMap: ramp })), o) : null);

/** the setting's own material with other light: `body` is GLSL that sets outgoingLight from normal, diffuseColor and vViewPosition */
const patched = (o: any, key: string, body: string, set?: (d: any) => void, vert?: string) => { if (!o?.isMeshStandardMaterial || own(o)) return null;
  const d = follow(made(o, key, () => { const m = o.clone(); m.onBeforeCompile = (s: any) => { if (body) s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", body + "\n#include <opaque_fragment>");
    if (vert) s.vertexShader = s.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\n" + vert); }; m.customProgramCacheKey = () => key; return m; }), o); set?.(d); return d; };
const SHOWN = "vec3 uC=pow(diffuseColor.rgb,vec3(.4545));";
export const goochMat = (o: any) => patched(o, "gooch", `{ ${SHOWN} vec3 gL=normalize(vec3(-.5,.7,.5)); float gt=dot(normal,gL)*.5+.5;
  vec3 cool=vec3(.05,.1,.5)*.6+.3*uC, warm=vec3(.55,.42,.05)*.55+.75*uC; vec3 gc=mix(cool,warm,gt);
  gc+=pow(max(dot(reflect(-gL,normal),normalize(vViewPosition)),0.),40.)*.5; outgoingLight=pow(clamp(gc,0.,1.),vec3(2.2))+totalEmissiveRadiance; }`);
export const isoMat = (o: any) => patched(o, "iso", `{ ${SHOWN} vec3 wn=normalize(inverseTransformDirection(normal,viewMatrix)); vec3 w=pow(abs(wn),vec3(4.)); w/=(w.x+w.y+w.z);
  float s=w.y*(wn.y>0.?1.06:.5)+w.x*(wn.x>0.?.8:.6)+w.z*(wn.z>0.?.62:.5); outgoingLight=pow(clamp(uC*s,0.,1.),vec3(2.2))+totalEmissiveRadiance; }`);
export const lowMat = (o: any) => patched(o, "low", "", (d) => { d.flatShading = true; d.roughness = Math.max(o.roughness, 0.9); d.metalness = 0; });
export const paperMat = (o: any) => patched(o, "paper", "", (d) => { d.flatShading = true; d.roughness = 1; d.metalness = 0; d.color.lerp(WHITE, 0.3); });
/** every corner jumps to a coarse grid on the screen, as on an old game console */
export const ps1Mat = (o: any) => patched(o, "ps1", "", (d) => { d.roughness = 1; d.metalness = 0; d.envMapIntensity = 0; }, "gl_Position.xy=floor(gl_Position.xy/gl_Position.w*vec2(90.,160.))/vec2(90.,160.)*gl_Position.w;");

const FUZZ = `varying vec3 vFuzz;
float fuzz1(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); vec4 a=vec4(0.,1.,57.,58.)+dot(i,vec3(1.,57.,113.)); vec4 b=a+113.;
  vec4 x=fract(sin(a)*43758.5453), y=fract(sin(b)*43758.5453), z=mix(x,y,f.z); vec2 w=mix(z.xz,z.yw,f.x); return mix(w.x,w.y,f.y); }
`;
/** felt: a dull cloth with a soft bright rim, and fine fluff that sits on the thing itself, so it moves with it */
export const velvetMat = (o: any) => { if (!o?.isMeshStandardMaterial || own(o)) return null;
  const d = follow(made(o, "velvet", () => { const m = new THREE.MeshPhysicalMaterial({ roughness: 1, sheen: 1, sheenRoughness: 0.28 });
    m.onBeforeCompile = (s: any) => { s.vertexShader = "varying vec3 vFuzz;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvFuzz = position * vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz));");
      s.fragmentShader = FUZZ + s.fragmentShader.replace("#include <dithering_fragment>", `{ vec3 fp=vFuzz*170.; float fade=clamp(1.5-length(fwidth(fp))*.9,0.,1.); float fz=mix(.5,fuzz1(fp),fade);
        float rimF=pow(1.-abs(dot(normal,normalize(vViewPosition))),2.2); gl_FragColor.rgb=gl_FragColor.rgb*(.8+.4*fz)+rimF*.3*diffuseColor.rgb; }
        #include <dithering_fragment>`); }; m.customProgramCacheKey = () => "velvet"; return m; }), o);
  d.sheenColor.copy(o.color).lerp(WHITE, 0.75); d.color.lerp(BLACK, 0.2); return d; };

// ---- fewer corners
const lows = new WeakMap<THREE.BufferGeometry, Map<number, { v: number; g: THREE.BufferGeometry }>>();
const areaOf = (p: ArrayLike<number>, tri: ArrayLike<number> | null, count: number) => { let sum = 0; const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < count; i += 3) { const x = tri ? tri[i] : i, y = tri ? tri[i + 1] : i + 1, z = tri ? tri[i + 2] : i + 2; a.set(p[x * 3], p[x * 3 + 1], p[x * 3 + 2]); b.set(p[y * 3], p[y * 3 + 1], p[y * 3 + 2]); c.set(p[z * 3], p[z * 3 + 1], p[z * 3 + 2]); sum += b.sub(a).cross(c.sub(a)).length() / 2; } return sum; };
/** The same shape from few flat faces: the corners that fall into one cell of a coarse grid become one corner. n = cells along each side of the shape.
 *  A shape that would fall apart (a thin ring, a sheet) gets a finer grid, and stays as it is when that does not help. Small shapes, and grass by the thousand, are left alone */
export const lowGeo = (g: THREE.BufferGeometry, n: number): THREE.BufferGeometry => { const pos = g.attributes.position as THREE.BufferAttribute, v = pos?.version ?? 0; let per = lows.get(g);
  if (!per) { lows.set(g, (per = new Map())); const mine = per; g.addEventListener("dispose", () => { for (const x of mine.values()) if (x.g !== g) x.g.dispose(); mine.clear(); }); }
  const had = per.get(n); if (had && had.v === v) return had.g; if (had && had.g !== g) had.g.dispose();  // a shape whose corners were moved in place is counted anew
  let out = g;
  if (pos && pos.count >= 60 && g.groups.length < 2 && !g.morphAttributes.position && !(pos as any).isInterleavedBufferAttribute) {
    const P = pos.array as ArrayLike<number>, idx = g.index ? (g.index.array as ArrayLike<number>) : null, count = idx ? idx.length : pos.count, uv = g.attributes.uv as THREE.BufferAttribute | undefined, col = g.attributes.color as THREE.BufferAttribute | undefined;
    g.computeBoundingBox(); const box = g.boundingBox!, size = box.getSize(new THREE.Vector3()), whole = areaOf(P, idx, count);
    for (let cells = n, tries = 0; tries < 3 && out === g; tries++, cells *= 1.7) { const step = [0, 1, 2].map((i) => Math.max(size.getComponent(i) / cells, 1e-6)), ids = new Map<number, number>(), of = new Int32Array(pos.count), sum: number[] = [], uvs: number[] = [], cols: number[] = [], many: number[] = [];
      for (let i = 0; i < pos.count; i++) { const key = Math.min(1023, Math.floor((P[i * 3] - box.min.x) / step[0])) + 1024 * Math.min(1023, Math.floor((P[i * 3 + 1] - box.min.y) / step[1])) + 1048576 * Math.min(1023, Math.floor((P[i * 3 + 2] - box.min.z) / step[2]));
        let id = ids.get(key); if (id === undefined) { id = many.length; ids.set(key, id); many.push(0); sum.push(0, 0, 0); if (uv) uvs.push(0, 0); if (col) cols.push(0, 0, 0); }
        of[i] = id; many[id]++; sum[id * 3] += P[i * 3]; sum[id * 3 + 1] += P[i * 3 + 1]; sum[id * 3 + 2] += P[i * 3 + 2]; if (uv) { uvs[id * 2] += uv.getX(i); uvs[id * 2 + 1] += uv.getY(i); } if (col) { cols[id * 3] += col.getX(i); cols[id * 3 + 1] += col.getY(i); cols[id * 3 + 2] += col.getZ(i); } }
      for (let id = 0; id < many.length; id++) { for (const j of [0, 1, 2]) { sum[id * 3 + j] /= many[id]; if (col) cols[id * 3 + j] /= many[id]; } if (uv) { uvs[id * 2] /= many[id]; uvs[id * 2 + 1] /= many[id]; } }
      const tri: number[] = [], seen = new Set<string>();
      for (let i = 0; i < count; i += 3) { const a = of[idx ? idx[i] : i], b = of[idx ? idx[i + 1] : i + 1], c = of[idx ? idx[i + 2] : i + 2]; if (a === b || b === c || a === c) continue; const low = Math.min(a, b, c), key = low === a ? `${a},${b},${c}` : low === b ? `${b},${c},${a}` : `${c},${a},${b}`; if (!seen.has(key)) { seen.add(key); tri.push(a, b, c); } }
      if (tri.length < 12 || many.length > pos.count * 0.7 || areaOf(sum, tri, tri.length) < whole * 0.6) continue;
      out = new THREE.BufferGeometry(); out.setAttribute("position", new THREE.Float32BufferAttribute(sum, 3)); if (uv) out.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2)); if (col) out.setAttribute("color", new THREE.Float32BufferAttribute(cols, 3));
      out.setIndex(tri); out.computeVertexNormals(); out.computeBoundingSphere(); out.computeBoundingBox(); } }
  per.set(n, { v, g: out }); return out; };
