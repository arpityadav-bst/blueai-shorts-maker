import * as THREE from "three";
import { fluff, isInk, soft } from "./looks";
import { lightOf } from "./looks-pass";

/** Light laid over a finished picture (switch "light"). The scene is drawn exactly as it always is; then, from which way every surface faces and how far away it is, three things are laid on it:
 *  shade where things touch or nearly touch, a shine round fire, lamps and lit windows at night, and, only where a shot asks for it (Cam.soft), a soft background behind one close face.
 *  Where nothing is added the picture is the same as without it. A film in one of the looks never gets this (Rig in core.tsx). The captions are not in this picture. */
const VERT = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`;
const HEAD = `precision highp float; varying vec2 vUv; uniform sampler2D tGeo, tDepth, tAux, tShot, tOver; uniform mat4 unproject; uniform vec2 reach, px, dir; uniform float near_, far_, by, edge_, soft_, night_, wideA, wideB;
float dist(vec2 uv){ float d=texture2D(tDepth,uv).x; return near_*far_/(far_-d*(far_-near_)); }
bool empty(vec2 uv){ return texture2D(tDepth,uv).x>=1.; }
vec3 at3(vec2 uv){ vec4 p=unproject*vec4(uv*2.-1.,texture2D(tDepth,uv).x*2.-1.,1.); return p.xyz/p.w; }
`;
/** 24 looks round each point, along the way its surface faces: every second one close by (a foot on the ground, a cup on a table), the others wider (a corner, an arm over a shirt).
 *  The pattern turns within every 4 x 4 points and the smoothing after it takes exactly that away: nothing is left that could flicker */
const SHADE = `void main(){ float z=dist(vUv); vec4 g=texture2D(tGeo,vUv); vec3 n=g.rgb*2.-1.; if(empty(vUv)||z>60.||n.z<-.2||g.a<.02){ gl_FragColor=vec4(1.,min(z,99.),0.,1.); return; }
  n=normalize(n); vec3 p=at3(vUv); vec2 cell=mod(floor(gl_FragCoord.xy),4.), s=vec2(0.); float turn=6.2832*(cell.x*4.+cell.y)/16.*7., full=z/reach.y;
  for(int i=0;i<24;i++){ bool near=mod(float(i),2.)<.5; float wide=near?clamp(.11*full,.05,.4):clamp(.3*full,.12,1.2), k=(float(i)+.5)/24., a=turn+float(i)*2.39996; vec2 q=vUv+vec2(cos(a),sin(a))*sqrt(k)*wide*.5*reach/z; if(empty(q)||texture2D(tGeo,q).a<.02) continue; vec3 v=at3(q)-p; float solid=min(1.,texture2D(tGeo,q).a/.3); float l=length(v)+1e-4;
    float hit=max(0.,dot(v/l,n)-.14)*(1.-smoothstep(wide*.15,wide*1.25,l))*solid; if(near) s.x+=hit; else s.y+=hit; }
  s/=12.; float a=1.-clamp(max(0.,s.x-.03)*4.+max(0.,s.y-.03)*1.9,0.,1.)*(1.-smoothstep(35.,60.,z)); gl_FragColor=vec4(mix(1.,a,g.a),min(z,99.),0.,1.); }`;
const EVEN = `void main(){ vec2 c=texture2D(tAux,vUv).rg; float s=c.r, w=1.; for(int i=1;i<=4;i++) for(int k=0;k<2;k++){ vec2 q=texture2D(tAux,vUv+dir*float(i)*(k==0?1.:-1.)).rg; float g=exp(-abs(q.g-c.g)*6./max(c.g*.12,.15))*(i==4?.5:1.); s+=q.r*g; w+=g; } gl_FragColor=vec4(s/w,c.g,0.,1.); }`;
/** laid on by multiplying: the shade is never grey, it has the colour of the air */
const LAY = `void main(){ float a=texture2D(tAux,vUv).r; vec3 c=mix(vec3(.54,.47,.46),vec3(.42,.39,.47),night_); gl_FragColor=vec4(mix(c,vec3(1.),a),1.); }`;
/** a lamp stronger than white counts as white, or it would burn itself away */
const SPREAD = `vec3 c(vec2 q){ return min(texture2D(tAux,q).rgb,vec3(1.)); }
void main(){ gl_FragColor=vec4(c(vUv)*.227+(c(vUv+dir)+c(vUv-dir))*.1946+(c(vUv+dir*2.)+c(vUv-dir*2.))*.1216+(c(vUv+dir*3.)+c(vUv-dir*3.))*.0541+(c(vUv+dir*4.)+c(vUv-dir*4.))*.0162,1.); }`;
/** the shine falls on walls and things. Somebody who stands before it, and what they wear or hold, gets a third of it, so a face never fogs: how much, is softened over a few points, or their outline would show it */
const SHINE = `float somebody(vec2 q){ float g=texture2D(tGeo,q).a; return smoothstep(.02,.28,g)*(1.-smoothstep(.62,.9,g)); }
void main(){ float s=0.; for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++) s=max(s,somebody(vUv+vec2(float(x),float(y))*px*2.)*(1.-.12*float(x*x+y*y))); vec3 a=texture2D(tAux,vUv).rgb, b=texture2D(tShot,vUv).rgb; gl_FragColor=vec4((a*wideA+b*wideB)*by*(1.-.67*s),1.); }`;

/** what stands behind one close face, softer the farther it is. Colour and see-through together, so the sky of the page shows through as before. Nothing of the person runs into it. A far strip seen through a gap has too few of its own kind around it: it takes the colour of all that is behind */
const FAR = `void main(){ float z=empty(vUv)?far_:dist(vUv), r=13.*soft_*clamp((z-edge_)/(edge_*.8),0.,1.); if(r<.6) discard; vec4 s=vec4(0.), any=vec4(0.); float w=0., n=0.;
  for(int i=0;i<44;i++){ float k=(float(i)+.5)/44., a=float(i)*2.39996; vec2 q=vUv+vec2(cos(a),sin(a))*sqrt(k)*r*px*(1./(1080.*px.x)); float d=empty(q)?far_:dist(q); if(d<edge_) continue; vec4 c=texture2D(tOver,q); any+=c; n+=1.; if(d<z*.8) continue; s+=c; w+=1.; }
  if(w<8.){ s=any; w=n; } if(w<1.) discard; gl_FragColor=s/w; }`;

/** every surface is seen from the same side as in the film: a wall that is open from behind stays open */
const first = (o: any) => (Array.isArray(o.material) ? o.material[0] : o.material), sideOf = (o: any): THREE.Side => first(o)?.side ?? THREE.FrontSide;
/** how much of a thing is there: 1 when solid, less while it fades away, in steps of a twentieth */
const left = (o: any) => { const m = first(o); return m?.transparent ? Math.round(Math.min(1, Math.max(0, ((m.opacity ?? 1) - 0.5) / 0.4)) * 20) / 20 : 1; };
const blacks = new Map<string, THREE.MeshBasicMaterial>(), black = (o: any, a: number) => { const side = sideOf(o), key = a + "|" + side; if (!blacks.has(key)) blacks.set(key, new THREE.MeshBasicMaterial({ color: 0, side, transparent: a < 1, opacity: a })); return blacks.get(key)!; };
/** which way a surface faces, and how strongly it takes shade (in the fourth number): somebody alive less than a thing, so a face stays clean, and a lamp or a flat sheet drawn without light (a thought bubble, a screen) none at all, nor does it throw any. What fades away takes and throws less and less */
const faces = new Map<string, THREE.MeshNormalMaterial>(), THING = 1, HELD = 0.6, BODY = 0.3, LAMP = 0;
const facing = (o: any, much: number) => { const a = Math.round(much * left(o) * 20) / 20, side = sideOf(o), key = a + "|" + side;
  if (!faces.has(key)) faces.set(key, new THREE.MeshNormalMaterial({ side, opacity: a, blending: THREE.NoBlending })); return faces.get(key)!; };
/** drawn by nobody: a thing that only keeps others from showing through a ghost */
const unseen = (o: any) => { const m = first(o); return !!m && (m.colorWrite === false || m.visible === false); };
/** how far the nearest painted words are from the picture, 0 when some are in it: words are never drawn soft (a clear sheet of them would go soft with the wall behind it), and nothing jumps when a sign comes near */
const clearOf = (words: any[], cam: THREE.PerspectiveCamera) => { let near = 1; const p = new THREE.Vector3(), s = new THREE.Vector3(), e = cam.projectionMatrix.elements;
  for (const o of words) { o.geometry.boundingSphere ?? o.geometry.computeBoundingSphere(); o.getWorldScale(s); const r = o.geometry.boundingSphere.radius * Math.max(s.x, s.y, s.z), z = -p.setFromMatrixPosition(o.matrixWorld).applyMatrix4(cam.matrixWorldInverse).z; if (z + r < cam.near) continue;
    p.setFromMatrixPosition(o.matrixWorld).project(cam); near = Math.min(near, Math.max(0, (Math.max(Math.abs(p.x) - (r * e[0]) / Math.max(z, 0.1), Math.abs(p.y) - (r * e[5]) / Math.max(z, 0.1)) - 1) / 0.25)); } return near; };
const has = (o: any, what: "alive" | "held"): boolean => { for (let e = o; e; e = e.parent) if (e.userData[what]) return true; return false; };
/** a flame, a lamp, a lit window: bright and warm by itself, with no picture on it and not part of somebody. Words, a phone and a white wall are none */
export const lamp = (o: any) => { const m = first(o); if (!o.isMesh || !m || m.map || isInk(o)) return false; const c = m.isMeshBasicMaterial ? m.color : m.emissive && m.emissiveIntensity > 0.3 ? m.emissive : null;
  return !!c && (m.opacity ?? 1) > 0.3 && c.r > 0.6 && c.r - c.b > 0.15 && !has(o, "alive"); };

type RT = THREE.WebGLRenderTarget;
class Over {
  w = 0; h = 0; geo!: RT; a!: RT; b!: RT; g1!: RT; g2!: RT; g3!: RT; g4!: RT; copy!: THREE.FramebufferTexture; scene = new THREE.Scene(); cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); mats = new Map<string, THREE.ShaderMaterial>(); common: Record<string, any> = {};
  constructor() { this.quad.frustumCulled = false; this.scene.add(this.quad); }
  size(gl: THREE.WebGLRenderer) { const v = gl.getDrawingBufferSize(new THREE.Vector2()); if (v.x === this.w && v.y === this.h) return; for (const t of [this.geo, this.a, this.b, this.g1, this.g2, this.g3, this.g4]) t?.dispose(); this.w = v.x; this.h = v.y;
    const mk = (n: number, o: any = {}) => new THREE.WebGLRenderTarget(Math.max(1, Math.round(v.x / n)), Math.max(1, Math.round(v.y / n)), { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
    this.geo = mk(1, { type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.geo.depthTexture = new THREE.DepthTexture(this.geo.width, this.geo.height); this.a = mk(2); this.b = mk(2); this.g1 = mk(4); this.g2 = mk(4); this.g3 = mk(16); this.g4 = mk(16); this.copy?.dispose(); this.copy = new THREE.FramebufferTexture(v.x, v.y); this.copy.minFilter = this.copy.magFilter = THREE.LinearFilter; }
  /** one shader over the whole picture. lay: how it is put on what is there. The see-through part of the canvas (the sky is the page behind it) is never touched */
  pass(gl: THREE.WebGLRenderer, frag: string, uniforms: Record<string, any>, target: RT | null, lay?: "times" | "screen") { let m = this.mats.get(frag); const now: Record<string, any> = { ...this.common, ...uniforms };
    if (!m) { m = new THREE.ShaderMaterial({ uniforms: Object.fromEntries(Object.keys(now).map((k) => [k, { value: null }])), vertexShader: VERT, fragmentShader: HEAD + frag, depthTest: false, depthWrite: false, transparent: !!lay, blending: lay ? THREE.CustomBlending : THREE.NoBlending,
      ...(lay ? { blendSrc: lay === "times" ? THREE.DstColorFactor : THREE.OneMinusDstColorFactor, blendDst: lay === "times" ? THREE.ZeroFactor : THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}) }); this.mats.set(frag, m); }
    for (const k in now) m.uniforms[k] ? (m.uniforms[k].value = now[k]) : (m.uniforms[k] = { value: now[k] });
    this.quad.material = m; gl.setRenderTarget(target); gl.render(this.scene, this.cam); }
}
const overs = new WeakMap<THREE.WebGLRenderer, Over>();

/** Rig calls it in place of the usual drawing. Whatever happens on the way, the scene gets back what was its own */
export const lightly = ({ gl, scene, camera }: { gl: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.Camera }) => {
  gl.setRenderTarget(null); gl.render(scene, camera);  // today's picture
  let P = overs.get(gl); if (!P) overs.set(gl, (P = new Over())); P.size(gl);
  const cam = camera as THREE.PerspectiveCamera, back: (() => void)[] = [], auto = gl.autoClear, shadows = gl.shadowMap.autoUpdate, bg = scene.background, fog = scene.fog, was = new THREE.Color(), wasA = gl.getClearAlpha(); gl.getClearColor(was);
  const mood = lightOf(scene).mood, l = 0.299 * mood.x + 0.587 * mood.y + 0.114 * mood.z, dark = 1 - Math.min(1, Math.max(0, (l - 0.4) / 0.45)), lamps: any[] = [], bright = new Set<any>(), rest: any[] = [], words: any[] = [], put = (o: any, m: any) => { const had = o.material; o.material = m; back.push(() => { o.material = had; }); };
  try { gl.shadowMap.autoUpdate = false; scene.background = null; scene.fog = null; gl.setClearColor(0x000000, 0); gl.autoClear = true;
    scene.traverseVisible((o: any) => { if (o.userData.words) words.push(o); if (o.isMesh || o.isSprite || o.isPoints || o.isLine) (o.isMesh && lamp(o) ? lamps : rest).push(o); });
    // the shine first, while everything still has its own material: what shines is drawn as it is, the rest black, so that a wall hides the lamp behind it
    const hide = (o: any) => { o.visible = false; back.push(() => { o.visible = true; }); }, shine = dark > 0.05 && lamps.length > 0;
    for (const o of lamps) bright.add(o); for (const o of rest) if (!o.isMesh || unseen(o) || (soft(o) && !isInk(o))) hide(o);
    if (shine) { const undo: (() => void)[] = []; for (const o of rest) if (o.visible) { const had = o.material; o.material = black(o, left(o)); undo.push(() => { o.material = had; }); } try { gl.setRenderTarget(P.g1); gl.render(scene, camera); } finally { for (const u of undo) u(); } }
    // then which way everything faces. A blade of grass is left out: a shade on every one is only noise. An outline keeps its own material, which gives it its width, or the edge of a near face would count as far away; only its colour is black meanwhile, which faces away and takes no shade
    for (const o of [...lamps, ...rest]) { if (!o.visible) continue; if (isInk(o)) { for (const m of Array.isArray(o.material) ? o.material : [o.material]) if (m.color) { const had = m.color.clone(); m.color.set(0); back.push(() => m.color.copy(had)); } continue; } if (fluff(o, cam) || (bright.has(o) && soft(o))) { hide(o); continue; } const m = first(o); if (m?.side === THREE.BackSide && m.map) { hide(o); continue; } put(o, facing(o, bright.has(o) || m?.isMeshBasicMaterial ? LAMP : has(o, "alive") ? BODY : has(o, "held") ? HELD : THING)); }
    gl.setRenderTarget(P.geo); gl.render(scene, camera);
    for (const u of back.splice(0).reverse()) u(); gl.autoClear = false;
    const e = cam.projectionMatrix.elements, edge = (cam.userData.edge as number) || 5, much = (cam.userData.soft as number) || 0, blur = much > 0.01 ? much * clearOf(words, cam) : 0; P.common = { tGeo: P.geo.texture, tDepth: P.geo.depthTexture, tAux: null, tShot: null, tOver: null, unproject: cam.projectionMatrixInverse, reach: new THREE.Vector2(e[0], e[5]), px: new THREE.Vector2(1 / P.w, 1 / P.h), dir: new THREE.Vector2(), near_: cam.near, far_: cam.far, by: 1, edge_: edge, soft_: blur, night_: dark, wideA: 0, wideB: 0 };
    const dir = (x: number, y: number, t: RT) => new THREE.Vector2(x / t.width, y / t.height);
    P.pass(gl, SHADE, {}, P.a); P.pass(gl, EVEN, { tAux: P.a.texture, dir: dir(1, 0, P.a) }, P.b); P.pass(gl, EVEN, { tAux: P.b.texture, dir: dir(0, 1, P.a) }, P.a); P.pass(gl, LAY, { tAux: P.a.texture }, null, "times");
    if (shine) { P.pass(gl, SPREAD, { tAux: P.g1.texture, dir: dir(1, 0, P.g1) }, P.g2); P.pass(gl, SPREAD, { tAux: P.g2.texture, dir: dir(0, 1, P.g1) }, P.g1); P.pass(gl, SPREAD, { tAux: P.g1.texture, dir: dir(1, 0, P.g3) }, P.g3); P.pass(gl, SPREAD, { tAux: P.g3.texture, dir: dir(0, 1, P.g3) }, P.g4);
      P.pass(gl, SPREAD, { tAux: P.g4.texture, dir: dir(1.6, 0, P.g3) }, P.g3); P.pass(gl, SPREAD, { tAux: P.g3.texture, dir: dir(0, 1.6, P.g3) }, P.g4); P.pass(gl, SHINE, { tAux: P.g1.texture, tShot: P.g4.texture, by: dark, wideA: 0.28, wideB: 0.75 }, null, "screen"); }
    if (P.common.soft_ > 0.01) { gl.copyFramebufferToTexture(P.copy); P.pass(gl, FAR, { tOver: P.copy }, null); }
  } finally { for (const u of back.reverse()) u(); scene.background = bg; scene.fog = fog; gl.autoClear = auto; gl.shadowMap.autoUpdate = shadows; gl.setClearColor(was, wasA); gl.setRenderTarget(null); }
};
