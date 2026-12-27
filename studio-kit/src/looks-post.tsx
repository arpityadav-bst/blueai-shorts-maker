import type { Plan } from "./looks-pass";

/** The looks that are one shader over the whole picture. Each is a Plan for looks-pass.tsx. Paper, print dots, screen lines and pixels belong to the sheet or the screen and stay where they are.
 *  What a hand draws (strokes, washes, wobbling lines) is drawn anew for every held picture: `seed` counts them, so nothing slides like a pane of glass over people who move. */
const WOB = (f: string, a: string) => `vec2 p=vUv*res; vec2 wob=(vec2(vnoise(p*${f}+seed*7.3),vnoise(p*${f}+31.+seed*7.3))-.5)*${a}/res; vec2 uv=vUv+wob;`;

const KUW = `
vec3 kuw(vec2 uv,float ks){
  const int R=5; float n=36.;
  vec3 m0=vec3(0.),m1=vec3(0.),m2=vec3(0.),m3=vec3(0.),s0=vec3(0.),s1=vec3(0.),s2=vec3(0.),s3=vec3(0.);
  for(int j=0;j<=R;j++)for(int i=0;i<=R;i++){
    vec2 o=vec2(float(i),float(j))*ks/res; vec3 c;
    c=col(uv-o); m0+=c; s0+=c*c;
    c=col(uv+o*vec2(1.,-1.)); m1+=c; s1+=c*c;
    c=col(uv+o*vec2(-1.,1.)); m2+=c; s2+=c*c;
    c=col(uv+o); m3+=c; s3+=c*c;
  }
  m0/=n; m1/=n; m2/=n; m3/=n;
  float v0=dot(abs(s0/n-m0*m0),vec3(1.)), v1=dot(abs(s1/n-m1*m1),vec3(1.)), v2=dot(abs(s2/n-m2*m2),vec3(1.)), v3=dot(abs(s3/n-m3*m3),vec3(1.));
  vec3 r=m0; float v=v0; if(v1<v){v=v1;r=m1;} if(v2<v){v=v2;r=m2;} if(v3<v){r=m3;}
  return r;
}`;

/** colour kept, a little richer, darker corners: the finish of the looks that are made with materials */
export const GRADE = `uniform float uSat, uVig; uniform vec3 uTint;
void main(){ vec3 c=sat(col(vUv),uSat)*uTint; vec2 d=vUv-.5; c*=mix(1.,smoothstep(.95,.35,length(d)),uVig); gl_FragColor=vec4(c,1.); }`;
export const grade = (s = 1, v = 0.3, t: [number, number, number] = [1, 1, 1]) => ({ uSat: s, uVig: v, uTint: t });

export const POST: Record<string, Plan & { base?: "albedo" }> = {
  moebius: { base: "albedo", light: true, post: `void main(){ ${WOB(".035", "5.")}
      vec3 a=col(uv)*dusk(.55); float L=lit(uv); vec3 c=mix(a,vec3(1.,.96,.88),.22); c*=mix(.86,1.,smoothstep(.6,.8,L));
      vec2 q=uv*res; float h=0.;
      h=max(h,step(.7,fract((q.x+q.y)/8.))*step(L,.84));
      h=max(h,step(.7,fract((q.x-q.y)/8.))*step(L,.68));
      h=max(h,step(.7,fract(q.y/6.))*step(L,.56));
      c=mix(c,vec3(.13,.1,.2),max(edge(uv,1.4),h*.85)); c*=.96+.06*vnoise(p*.8); gl_FragColor=vec4(c,1.); }` },

  sketch: { base: "albedo", light: true, post: `float strokes(vec2 p,float ang,float fr){ vec2 d=vec2(cos(ang),sin(ang)); return smoothstep(.5,.78,vnoise(vec2(dot(p,d)*fr,dot(p,vec2(-d.y,d.x))*.035)+seed*3.7)); }
    void main(){ ${WOB(".05", "4.")}
      vec3 a=col(uv); float tone=mix(1.,pow(lit(uv),mix(1.,.5,night()))*mix(1.,lum(a),.3)*mix(1.,lum(mood),.2)*1.08,cover(uv)); float ink=0.;
      ink+=strokes(p,.8,.55)*smoothstep(.82,.6,tone)*.45;
      ink+=strokes(p,-.75,.5)*smoothstep(.62,.42,tone)*.5;
      ink+=strokes(p,.2,.6)*smoothstep(.45,.25,tone)*.55;
      ink+=strokes(p,1.45,.6)*smoothstep(.3,.12,tone)*.6;
      ink=max(ink,edge(uv,1.2)*(.6+.4*vnoise(p*.15))*.9);
      vec3 paper=vec3(.96,.94,.89)*(.95+.07*fbm(p*.5));
      gl_FragColor=vec4(mix(paper,vec3(.18,.18,.22),clamp(ink,0.,1.)),1.); }` },

  dither: { post: `void main(){ vec2 cell=floor(vUv*res/2.); vec2 cu=(cell+.5)*2./res; float l=smoothstep(.08,.95,pow(lum(col(cu)),mix(1.,.5,night())));
      float v=step(bayer8(cell)+.02,l)*(1.-edge(cu,1.5)); gl_FragColor=vec4(mix(vec3(.08,.07,.1),vec3(.94,.9,.8),v),1.); }` },

  pixel: { post: `void main(){ vec2 cell=floor(vUv*res/8.); vec2 c0=cell*8./res; vec3 c=sat(cellCol(c0,vec2(8.)/res),1.3);
      c=floor(c*8.+(bayer4(cell)-.5)*.6+.5)/8.; c*=mix(1.,.35,edge(c0+4./res,4.)); gl_FragColor=vec4(clamp(c,0.,1.),1.); }` },

  watercolor: { post: KUW + `void main(){ vec2 p=vUv*res; vec2 wob=(vec2(fbm(p*.02+seed*5.1),fbm(p*.02+7.+seed*5.1))-.5)*14./res; vec2 uv=vUv+wob;
      vec3 c=sat(kuw(uv,1.4),1.25); c=mix(c,vec3(1.),.22); c=pow(c,vec3(.75+.5*fbm(p*.03)));
      c=mix(c,c*c*.75,edge(uv,2.2)*.7); c*=.94+.08*vnoise(p*.9);
      float bd=min(min(vUv.x,1.-vUv.x)*res.x,min(vUv.y,1.-vUv.y)*res.y);
      c=mix(vec3(.97,.955,.92),c,smoothstep(28.,70.,bd+(fbm(p*.03)-.5)*70.)); gl_FragColor=vec4(c*vec3(1.,.985,.95),1.); }` },

  oil: { post: KUW + `void main(){ vec2 p=vUv*res; vec2 wob=(vec2(fbm(p*.045+seed*5.1),fbm(p*.045+9.+seed*5.1))-.5)*11./res;
      vec3 c=sat(kuw(vUv+wob,.95),1.35); c*=.86+.26*fbm(vec2(p.x*.14+p.y*.06,p.y*.55));
      c*=.97+.03*sin(p.x*2.1)*sin(p.y*2.1); gl_FragColor=vec4(c,1.); }` },

  halftone: { base: "albedo", light: true, post: `void main(){ vec2 o=vec2(2.5,-1.5)/res; vec3 a=vec3(col(vUv+o).r,col(vUv).g,col(vUv-o).b)*dusk(.55); float L=lit(vUv);
      a=sat(a,1.35); vec3 c=a*mix(.82,1.,step(.86,L));
      float ang=.6; mat2 R=mat2(cos(ang),-sin(ang),sin(ang),cos(ang)); vec2 q=R*(vUv*res)/9.;
      float d=length(fract(q)-.5); float r=clamp((.84-L)*1.9,0.,.62); float dm=1.-smoothstep(r-.06,r+.06,d);
      c=mix(c,a*vec3(.35,.3,.55),dm*step(L,.84)); c=mix(c,vec3(.05,.04,.1),edge(vUv,2.));
      gl_FragColor=vec4(clamp(c,0.,1.),1.); }` },

  crt: { glow: ["c=c*c;", 3], post: `void main(){ vec2 cc=vUv-.5; vec2 uv=vUv+cc*dot(cc,cc)*.1;
      if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.){ gl_FragColor=vec4(0.,0.,0.,1.); return; }
      vec2 ca=cc*.006; vec3 c=vec3(col(uv+ca).r,col(uv).g,col(uv-ca).b); c+=texture2D(tGlow,uv).rgb*.35; c=sat(c,1.25);
      c*=.72+.28*sin(uv.y*res.y*2.0944);
      float m=mod(floor(vUv.x*real.x/2.),3.); vec3 mask=vec3(.78); if(m<1.)mask.r=1.2; else if(m<2.)mask.g=1.2; else mask.b=1.2; c*=mask;
      c*=mix(.35,1.,smoothstep(.85,.25,length(cc*vec2(1.,.8))*1.25))*1.2; c+=(hash(floor(vUv*real)+seed*13.)-.5)*.04; gl_FragColor=vec4(c,1.); }` },

  engrave: { base: "albedo", light: true, post: `void main(){ vec2 p=vUv*res; vec3 a=col(vUv); float dk=smoothstep(.08,.85,clamp(1.-pow(lit(vUv),mix(1.,.4,night()))*mix(1.,lum(a),mix(.6,.45,night()))*mix(1.,lum(mood),.15),0.,1.)); vec3 n=nrm(vUv);
      float v1=abs(fract((p.x*.5+p.y*.866+n.x*22.+n.y*10.)/6.)-.5)*2.; float l1=(1.-smoothstep(dk*1.15-.12,dk*1.15+.12,v1))*smoothstep(0.,.1,dk);
      float d2=clamp((dk-.5)*2.,0.,1.); float v2=abs(fract((p.x*.866-p.y*.5+n.y*22.)/6.)-.5)*2.; float l2=(1.-smoothstep(d2-.12,d2+.12,v2))*step(.01,d2);
      float ink=max(max(l1,l2),edge(vUv,1.3)); vec3 paper=vec3(.95,.93,.85)*(.97+.05*fbm(p*.5));
      gl_FragColor=vec4(mix(paper,vec3(.07,.15,.12),ink),1.); }` },

  sumie: { base: "albedo", light: true, post: `void main(){ vec2 p=vUv*res; vec2 wob=(vec2(fbm(p*.025+seed*5.1),fbm(p*.025+5.+seed*5.1))-.5)*12./res; vec2 uv=vUv+wob;
      vec3 a=col(uv); float tone=pow(lit(uv),mix(1.,.5,night()))*mix(1.,lum(a),mix(.75,.55,night()))*mix(1.,lum(mood),.15)+(fbm(p*.02)-.5)*.1;
      float w=smoothstep(.78,.7,tone)*.22+smoothstep(.56,.48,tone)*.28+smoothstep(.36,.28,tone)*.35; w*=.8+.4*fbm(p*.08);
      float e=edge(uv,1.+2.2*vnoise(p*.012))*smoothstep(.15,.6,vnoise(p*.02+3.)+.25);
      vec3 paper=vec3(.95,.92,.84)*(.95+.07*fbm(p*.35))*(.985+.03*vnoise(vec2(p.x*.02,p.y*1.2)));
      gl_FragColor=vec4(mix(paper,vec3(.09,.09,.11),clamp(max(w,e*.95),0.,1.)),1.); }` },

  chalk: { base: "albedo", light: true, post: `void main(){ ${WOB(".04", "4.")}
      vec3 a=col(uv); float L=lit(uv); vec3 board=vec3(.12,.22,.19)*(.8+.4*fbm(p*.012))+.03*fbm(p*.2);
      float grain=.45+.55*smoothstep(.25,.7,vnoise(p*.9)); float e=edge(uv,1.7)*grain;
      float colour=smoothstep(.12,.3,max(a.r,max(a.g,a.b))-min(a.r,min(a.g,a.b)));
      float fill=smoothstep(.8,.92,L)*smoothstep(.5,.8,vnoise(vec2((p.x+p.y)*.5,(p.x-p.y)*.03)+seed*3.7))*.45*grain*colour;
      gl_FragColor=vec4(mix(board,mix(vec3(1.),sat(a,1.3),.55),clamp(e+fill,0.,1.)*.92),1.); }` },

  noir: { post: `void main(){ float l=pow(lum(col(vUv)),mix(1.,.6,night())); vec3 w=wpos(vUv); float bars=mix(.62,1.,smoothstep(.3,.42,fract(dot(w,vec3(.3,1.,.2))*3.2/far))); l*=mix(1.,bars,cover(vUv)); l=smoothstep(.03,.72,l);
      l*=smoothstep(1.,.3,length(vUv-.5)*1.3); l+=(hash(floor(vUv*real)+seed*13.)-.5)*.09; gl_FragColor=vec4(vec3(l)*vec3(.97,.98,1.02),1.); }` },

  thermal: { light: true, post: `vec3 iron(float t){ t=clamp(t,0.,1.); vec3 c=mix(vec3(.02,0.,.12),vec3(.45,0.,.6),smoothstep(0.,.25,t)); c=mix(c,vec3(.9,.1,.3),smoothstep(.25,.5,t));
      c=mix(c,vec3(1.,.55,.05),smoothstep(.5,.72,t)); c=mix(c,vec3(1.,.95,.3),smoothstep(.72,.9,t)); return mix(c,vec3(1.),smoothstep(.9,1.,t)); }
    float heat(vec2 uv){ vec4 c=texture2D(tColor,uv); return clamp(c.r,0.,1.)+.12*(1.-clamp(c.a,0.,1.)); }
    void main(){ float h=0.; for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){ vec2 o=vec2(float(i),float(j))*2.5/res; h+=heat(vUv+o)*(.82+.18*lit(vUv+o)); }
      h=h/25.+(hash(floor(vUv*real)+seed*13.)-.5)*.03; gl_FragColor=vec4(iron(h),1.); }` },
};
