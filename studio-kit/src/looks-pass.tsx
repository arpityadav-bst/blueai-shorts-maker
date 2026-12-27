import * as THREE from "three";

/** The full-screen pass of a look. The scene is drawn into pictures nobody sees (its colours with depth, at twice the size; which way every surface faces; its light alone),
 *  then one small shader writes the finished picture from them. A look names what it needs: see Plan. Patterns are measured on a picture of 720 x 1280 and grow with the real one.
 *  The sky of a setting is a CSS background behind a see-through canvas: it is read from the page and painted in, so a look reaches the sky too. */
export const VW = 720, VH = 1280, SS = 2;

const VERT = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`;
/** what every look's shader may use. Colours come back as the eye sees them (gamma applied) */
export const HEADER = `precision highp float;
uniform sampler2D tColor, tDepth, tNormal, tLight, tGlow, tAux, tSky;
uniform vec2 res, real; uniform float seed, aces, gain, zA, zB, far; uniform vec3 mood; uniform mat3 toWorld; uniform mat4 unproject;
varying vec2 vUv;
vec3 fit(vec3 v){ vec3 a=v*(v+.0245786)-.000090537, b=v*(.983729*v+.432951)+.238081; return a/b; }
vec3 film(vec3 c){ if(aces>0.){ c*=aces/.6; c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c; c=fit(c); c=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c; } return clamp(c,0.,1.); }
float cover(vec2 uv){ return clamp(texture2D(tColor,uv).a,0.,1.); }
vec3 lin(vec2 uv){ vec4 c=texture2D(tColor,uv); return clamp(film(c.rgb)+texture2D(tSky,uv).rgb*(1.-clamp(c.a,0.,1.)),0.,1.); }  // the sky is a colour of the page: it is laid in after the lens, as on the page
vec3 shown(vec3 c){ return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); }
vec3 col(vec2 uv){ return shown(lin(uv)); }
float lum(vec3 c){ return dot(c,vec3(.299,.587,.114)); }
vec3 dusk(float k){ return mix(vec3(1.),mood,k); }
float night(){ return 1.-smoothstep(.35,.9,lum(mood)); }
vec3 sat(vec3 c,float s){ return clamp(mix(vec3(lum(c)),c,s),0.,1.); }
float lit(vec2 uv){ return pow(clamp(lum(texture2D(tLight,uv).rgb)*gain,0.,1.),.4545); }
float rawz(vec2 uv){ return zA+zB*texture2D(tDepth,uv).x; }
vec3 nrm(vec2 uv){ return texture2D(tNormal,uv).rgb*2.-1.; }
vec3 wnrm(vec2 uv){ return toWorld*nrm(uv); }
vec3 wpos(vec2 uv){ vec4 p=unproject*vec4(uv*2.-1.,texture2D(tDepth,uv).x*2.-1.,1.); return p.xyz/p.w; }
float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p*=2.03; a*=.5; } return s; }
float edgeD(vec2 uv,float w){ vec2 px=w/res; float z=rawz(uv);
  float l=abs(rawz(uv+vec2(px.x,0.))+rawz(uv-vec2(px.x,0.))-2.*z)+abs(rawz(uv+vec2(0.,px.y))+rawz(uv-vec2(0.,px.y))-2.*z);
  return smoothstep(.0004,.0014,l); }
float edgeN(vec2 uv,float w){ vec2 px=w/res;
  vec3 a=nrm(uv+vec2(px.x,0.))-nrm(uv-vec2(px.x,0.)); vec3 b=nrm(uv+vec2(0.,px.y))-nrm(uv-vec2(0.,px.y));
  return smoothstep(.45,.9,length(a)+length(b)); }
float edge(vec2 uv,float w){ return max(edgeD(uv,w),edgeN(uv,w)); }
vec3 cellCol(vec2 uv0,vec2 size){ vec3 s=vec3(0.);
  for(int j=0;j<4;j++)for(int i=0;i<4;i++){ s+=col(uv0+(vec2(float(i),float(j))+.5)*.25*size); } return s/16.; }
float bayer2(vec2 a){ a=floor(a); return fract(a.x/2.+a.y*a.y*.75); }
#define bayer4(a) (bayer2(.5*(a))*.25+bayer2(a))
#define bayer8(a) (bayer4(.5*(a))*.25+bayer2(a))
`;
export const COPY = `void main(){ gl_FragColor=vec4(col(vUv),1.); }`;
const BLUR = `uniform vec2 dir; void main(){ vec3 s=texture2D(tAux,vUv).rgb*.227;
  s+=(texture2D(tAux,vUv+dir).rgb+texture2D(tAux,vUv-dir).rgb)*.1946;
  s+=(texture2D(tAux,vUv+dir*2.).rgb+texture2D(tAux,vUv-dir*2.).rgb)*.1216;
  s+=(texture2D(tAux,vUv+dir*3.).rgb+texture2D(tAux,vUv-dir*3.).rgb)*.0541;
  s+=(texture2D(tAux,vUv+dir*4.).rgb+texture2D(tAux,vUv-dir*4.).rgb)*.0162;
  gl_FragColor=vec4(s,1.); }`;

/** what a look asks of the pass. normals, light: which extra pictures it reads ("shadow": only where a shadow falls). flat: faces, not round shapes, in the normals.
 *  glow: [what counts as bright (GLSL on vec3 c), how wide, how often]. post: the shader. uniforms: its own numbers. g: how strong the light picture is read */
export type Plan = { normals?: boolean; light?: boolean | "shadow"; flat?: boolean; glow?: [string, number, number?]; post?: string; uniforms?: Record<string, any>; g?: number };

// ---- the sky behind the canvas, painted from its CSS
const parts = (s: string) => { const out: string[] = []; let depth = 0, from = 0; for (let i = 0; i < s.length; i++) { const ch = s[i]; if (ch === "(") depth++; else if (ch === ")") depth--; else if (ch === "," && !depth) { out.push(s.slice(from, i).trim()); from = i + 1; } } out.push(s.slice(from).trim()); return out.filter(Boolean); };
/** the colour stops of a gradient with their places from 0 to 1. A place given in pixels is counted on a picture of `span` pixels; a stop this cannot read is left out */
const stops = (list: string[], span: number) => { const got: [string, number | null][] = [];
  for (const x of list) { const m = x.match(/^(.*?)(?:\s+(-?[\d.]+)(%|px)?)?(?:\s+-?[\d.]+(?:%|px)?)?$/); if (!m || !m[1].trim()) continue; got.push([m[1].trim(), m[2] === undefined ? null : m[3] === "px" ? Number(m[2]) / span : m[3] === "%" ? Number(m[2]) / 100 : Number(m[2]) === 0 ? 0 : null]); }
  if (got.length && got[0][1] === null) got[0][1] = 0; if (got.length && got[got.length - 1][1] === null) got[got.length - 1][1] = 1;
  for (let i = 1; i < got.length - 1; i++) if (got[i][1] === null) { let j = i; while (got[j][1] === null) j++; const a = got[i - 1][1]!, b = got[j][1]!; for (let q = i; q < j; q++) got[q][1] = a + ((b - a) * (q - i + 1)) / (j - i + 1); }
  let last = 0; return got.map(([c, at]) => { last = Math.max(last, Math.min(1, Math.max(0, at!))); return [c, last] as [string, number]; }); };
const layer = (x: CanvasRenderingContext2D, w: number, h: number, css: string) => { const m = css.match(/^(repeating-)?(linear|radial)-gradient\((.*)\)$/s);
  if (!m) { if (/^(#|rgb|hsl|[a-z]+$)/i.test(css) && !/^(none|url)/i.test(css)) { x.fillStyle = css; x.fillRect(0, 0, w, h); } return; }  // a plain colour. Anything else this cannot paint (a picture, a cone of colours) is left out
  const list = parts(m[3]); let g: CanvasGradient;
  if (m[2] === "linear") { let ang = Math.PI; const head = list[0]; const deg = head.match(/^(-?[\d.]+)(deg|rad|turn)$/);
    if (deg) { ang = Number(deg[1]) * (deg[2] === "deg" ? Math.PI / 180 : deg[2] === "turn" ? Math.PI * 2 : 1); list.shift(); }
    else if (head.startsWith("to ")) { ang = ({ "to top": 0, "to right": Math.PI / 2, "to bottom": Math.PI, "to left": -Math.PI / 2 } as any)[head] ?? Math.PI; list.shift(); }
    const dx = Math.sin(ang), dy = -Math.cos(ang), half = (Math.abs(w * dx) + Math.abs(h * dy)) / 2; g = x.createLinearGradient(w / 2 - dx * half, h / 2 - dy * half, w / 2 + dx * half, h / 2 + dy * half); }
  else { let cx = 0.5, cy = 0.5; const head = list[0]; if (/\bat\b|circle|ellipse|closest|farthest/.test(head)) { const at = head.match(/at\s+(-?[\d.]+)%\s+(-?[\d.]+)%/); if (at) { cx = Number(at[1]) / 100; cy = Number(at[2]) / 100; } list.shift(); }
    const px = cx * w, py = cy * h, r = Math.max(Math.hypot(px, py), Math.hypot(w - px, py), Math.hypot(px, h - py), Math.hypot(w - px, h - py)); g = x.createRadialGradient(px, py, 0, px, py, r); }
  try { const all = stops(list, 1920 * (h / 128)); if (all.length < 2) return; for (const [c, at] of all) g.addColorStop(at, c); x.fillStyle = g; x.fillRect(0, 0, w, h); } catch { /* a background this cannot read is left out */ } };
const skyCss = (canvas: HTMLElement) => { for (let e = canvas.parentElement, i = 0; e && i < 8; e = e.parentElement, i++) { const s = getComputedStyle(e);
  if (s.backgroundImage && s.backgroundImage !== "none") return s.backgroundImage + "|" + s.backgroundColor; if (s.backgroundColor && !/rgba\([^)]*,\s*0\)|transparent/.test(s.backgroundColor)) return "|" + s.backgroundColor; } return ""; };

class Pass {
  w = 0; h = 0; rtColor!: THREE.WebGLRenderTarget; rtLight!: THREE.WebGLRenderTarget; rtNormal!: THREE.WebGLRenderTarget; rtA!: THREE.WebGLRenderTarget; rtB!: THREE.WebGLRenderTarget;
  normalMat = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide }); whiteMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, side: THREE.DoubleSide });
  shadowMat = (() => { const m = new THREE.ShadowMaterial({ side: THREE.DoubleSide }); m.transparent = false; m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace(/gl_FragColor = vec4\( color, opacity \* \( 1\.0 - getShadowMask\(\) \) \);/, "gl_FragColor = vec4( vec3( getShadowMask() ), 1.0 );"); }; return m; })();
  qScene = new THREE.Scene(); qCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); mats = new Map<string, THREE.ShaderMaterial>();
  skyCanvas = document.createElement("canvas"); skyTex = new THREE.CanvasTexture(this.skyCanvas); skyWas = "?"; common: Record<string, any> = {};
  constructor() { this.quad.frustumCulled = false; this.qScene.add(this.quad); this.skyCanvas.width = 72; this.skyCanvas.height = 128; this.skyTex.colorSpace = THREE.SRGBColorSpace; this.skyTex.generateMipmaps = false; this.skyTex.minFilter = this.skyTex.magFilter = THREE.LinearFilter; }
  size(gl: THREE.WebGLRenderer) { const v = gl.getDrawingBufferSize(new THREE.Vector2()); if (v.x === this.w && v.y === this.h) return; for (const t of [this.rtColor, this.rtLight, this.rtNormal, this.rtA, this.rtB]) t?.dispose(); this.w = v.x; this.h = v.y;
    const mk = (w: number, h: number, o: any = {}) => new THREE.WebGLRenderTarget(Math.round(w), Math.round(h), { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
    this.rtColor = mk(v.x * SS, v.y * SS); this.rtColor.depthTexture = new THREE.DepthTexture(Math.round(v.x * SS), Math.round(v.y * SS)); this.rtLight = mk(v.x * SS, v.y * SS);
    this.rtNormal = mk(v.x * SS, v.y * SS, { type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.rtA = mk(v.x / 2, v.y / 2, { type: THREE.UnsignedByteType }); this.rtB = mk(v.x / 2, v.y / 2, { type: THREE.UnsignedByteType }); }
  sky(gl: THREE.WebGLRenderer) { const css = skyCss(gl.domElement); if (css === this.skyWas) return; this.skyWas = css; const x = this.skyCanvas.getContext("2d")!, [image, color] = css.split("|"); x.clearRect(0, 0, 72, 128);
    if (color) { x.fillStyle = color; x.fillRect(0, 0, 72, 128); } else if (image) { const any = image.match(/rgba?\([^)]*\)|#[0-9a-f]{3,8}\b/i); x.fillStyle = any ? any[0] : "#9fb4c8"; x.fillRect(0, 0, 72, 128); }  // a background with no colour under its layers: its first colour, so that a layer this cannot paint never leaves a black sky
    for (const one of parts(image || "").reverse()) layer(x, 72, 128, one); this.skyTex.needsUpdate = true; }
  /** one shader over the whole picture. three.js reads a material's uniforms from the object it had when the shader was built, so that object is kept and only its values change */
  post(gl: THREE.WebGLRenderer, frag: string, uniforms: Record<string, any> = {}, target: THREE.WebGLRenderTarget | null = null) { let m = this.mats.get(frag); const now: Record<string, any> = { tAux: null, ...this.common, ...uniforms };
    if (!m) { m = new THREE.ShaderMaterial({ uniforms: Object.fromEntries(Object.keys(now).map((key) => [key, { value: null }])), vertexShader: VERT, fragmentShader: HEADER + frag, depthTest: false, depthWrite: false }); this.mats.set(frag, m); }
    for (const key in now) { if (!m.uniforms[key]) { m.uniforms[key] = { value: null }; m.needsUpdate = true; } m.uniforms[key].value = now[key]; }
    this.quad.material = m; gl.setRenderTarget(target); gl.render(this.qScene, this.qCam); gl.setRenderTarget(null); }
}
const passes = new WeakMap<THREE.WebGLRenderer, Pass>();

/** how strong the scene's light is beside the kit's daylight, and its colour: a night stays a night in a look that draws with flat colours */
const DAY = 2.1 + 0.6 * 3.3;
export const lightOf = (scene: THREE.Scene) => { const sum = new THREE.Color(0, 0, 0), c = new THREE.Color();
  scene.traverse((o: any) => { if (!o.isLight || !o.visible) return; if (o.isHemisphereLight) sum.add(c.copy(o.color).lerp(o.groundColor, 0.5).multiplyScalar(o.intensity)); else if (o.isAmbientLight) sum.add(c.copy(o.color).multiplyScalar(o.intensity)); else if (o.isDirectionalLight && o.castShadow) sum.add(c.copy(o.color).multiplyScalar(o.intensity * 0.6)); });
  const l = 0.299 * sum.r + 0.587 * sum.g + 0.114 * sum.b, level = Math.min(1.15, Math.max(0.3, l / DAY)), k = l > 1e-4 ? 1 / l : 0;
  return { strength: Math.min(4, Math.max(0.5, DAY / Math.max(l, 1e-3))), mood: new THREE.Vector3(level * (0.5 + 0.5 * sum.r * k), level * (0.5 + 0.5 * sum.g * k), level * (0.5 + 0.5 * sum.b * k)) }; };

/** draws one frame. `hide` says which things have no place in the pictures of facing and light (glows, smoke, lines, see-through things, the dark outline) */
export const drawPass = (gl: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera, plan: Plan, seed: number, hide: (o: any) => boolean) => {
  let P = passes.get(gl); if (!P) passes.set(gl, (P = new Pass())); P.size(gl); P.sky(gl);
  const auto = gl.shadowMap.autoUpdate, bg = scene.background, fog = scene.fog, hidden: any[] = [], tinted: [any, any][] = [];
  try { gl.setRenderTarget(P.rtColor); gl.clear(); gl.render(scene, camera); gl.shadowMap.autoUpdate = false;
    scene.traverse((o: any) => { if (o.visible && hide(o)) { o.visible = false; hidden.push(o); } else if (o.isInstancedMesh && o.instanceColor) { tinted.push([o, o.instanceColor]); o.instanceColor = null; } }); scene.fog = null;  // a green blade is not a dark blade: the colour of each piece stays out of facing and light
    if (plan.normals !== false) { P.normalMat.flatShading = !!plan.flat; P.normalMat.needsUpdate = true; scene.overrideMaterial = P.normalMat; scene.background = new THREE.Color(0.5, 0.5, 1); gl.setRenderTarget(P.rtNormal); gl.clear(); gl.render(scene, camera); }
    if (plan.light) { scene.overrideMaterial = plan.light === "shadow" ? P.shadowMat : P.whiteMat; scene.background = new THREE.Color(1, 1, 1); gl.setRenderTarget(P.rtLight); gl.clear(); gl.render(scene, camera); }
  } finally { scene.overrideMaterial = null; scene.background = bg; scene.fog = fog; for (const o of hidden) o.visible = true; for (const [o, c] of tinted) o.instanceColor = c; gl.shadowMap.autoUpdate = auto; gl.setRenderTarget(null); }
  const cam = camera as THREE.PerspectiveCamera, n = cam.near, f = cam.far, F = ((camera.userData.focus as number) || 5) / 5, { strength, mood } = lightOf(scene);
  P.common = { tColor: P.rtColor.texture, tDepth: P.rtColor.depthTexture, tNormal: P.rtNormal.texture, tLight: P.rtLight.texture, tGlow: P.rtA.texture, tSky: P.skyTex,
    res: new THREE.Vector2(VW, VH), real: new THREE.Vector2(P.w, P.h), seed, far: Math.pow(2, Math.round(Math.log2((camera.userData.grain as number) || F * 5))), aces: gl.toneMapping === THREE.ACESFilmicToneMapping ? gl.toneMappingExposure : 0, gain: (plan.g ?? 0.52) * strength, mood,
    zA: (camera as any).isOrthographicCamera ? 0 : 1 - F / n, zB: (camera as any).isOrthographicCamera ? (f - n) / (F * 25) : (F * (f - n)) / (f * n),
    toWorld: new THREE.Matrix3().setFromMatrix4(camera.matrixWorld), unproject: new THREE.Matrix4().multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse) };
  if (plan.glow) { const [extract, radius, iters = 1] = plan.glow; P.post(gl, `void main(){ vec3 c=col(vUv); ${extract} gl_FragColor=vec4(clamp(c,0.,1.),1.); }`, {}, P.rtA);
    for (let i = 0; i < iters; i++) { const r = radius * (i + 1); P.post(gl, BLUR, { tAux: P.rtA.texture, dir: new THREE.Vector2(r / VW, 0) }, P.rtB); P.post(gl, BLUR, { tAux: P.rtB.texture, dir: new THREE.Vector2(0, r / VH) }, P.rtA); } }
  P.post(gl, plan.post || COPY, plan.uniforms || {});
};
