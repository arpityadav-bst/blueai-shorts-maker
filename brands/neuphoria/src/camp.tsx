import React from 'react'
import {AbsoluteFill} from 'remotion'
import {Part,G,V3,Cam} from './core'
import {Bob,Cactus} from './cast'
import {Tree,Logs,Pine,Label,Tower} from './world'
import {Board,Dust} from './reel'
import {YS,DAY,NIGHT,DAWN} from './yt'
export {Part,G,Bob,Cactus,Tree,Logs,Pine,Label,Tower,Board,Dust,YS,DAY,NIGHT,DAWN}
export type {V3,Cam}
export const {sin,cos,PI,abs,min,max,pow}=Math
export const range=(n:number)=>Array.from({length:n},(_,i)=>i)
export const e=(t:number,a=0,b=1)=>{const x=min(1,max(0,(t-a)/(b-a)));return x*x*(3-2*x)}
export const jump=(t:number,a:number,b:number)=>sin(PI*e(t,a,b))
export const hit=(t:number,a:number,l=.32)=>sin(PI*min(1,max(0,(t-a)/l)))
export function cam(x:number,y:number,z:number,width:number,angle=.13,turn=0):Cam{
 const r=width*2.58
 return {pos:[x+r*sin(turn)*cos(angle),y+r*sin(angle),z+r*cos(turn)*cos(angle)],at:[x,y,z],fov:38}
}
export function Words({text,accent=false}:{text:string,accent?:boolean}){
 const lines=text.split('|')
 return <AbsoluteFill style={{alignItems:'center',top:222,height:270,pointerEvents:'none'}}>
 {lines.map((s,i)=><div key={i} style={{fontFamily:'BalooL',fontSize:min(91,1480/s.length),fontWeight:800,lineHeight:1.04,WebkitTextStroke:'16px #25182A',paintOrder:'stroke fill',color:(i===1||accent)?'#FFDE51':'#ffffff',letterSpacing:-1.7,filter:'drop-shadow(0px 7px 0px #15122180)',whiteSpace:'nowrap'}}>{s}</div>)}
 </AbsoluteFill>
}
export function Log({p,r=[0,0,0],l=2,h=.23}:{p:V3,r?:V3,l?:number,h?:number}){
 return <group position={p} rotation={r}>
 <Part g={G.cyl} s={[h,l,h]} r={[0,0,PI/2]} c="#92411F"/>
 {[-1,1].map(i=><group key={i} position={[i*l*.503,0,0]}>
 <Part g={G.cyl} s={[h*.85,.024,h*.85]} r={[0,0,PI/2]} c="#FFCD7B" o={0}/>
 <Part g={G.cyl} s={[h*.43,.029,h*.43]} r={[0,0,PI/2]} c="#DA8045" o={0}/></group>)}
 <Part g={G.cap} s={[h*.25,l*.28,h*.12]} r={[0,0,PI/2]} p={[.08*l,.37*h,.92*h]} c="#EB9151" o={0}/>
 </group>
}
export function Spark({t,at,p}:{t:number,at:number,p:V3}){
 const h=(t-at)/.47
 if(h<=0||h>=1)return null
 return <group position={p}>{range(9).map(i=><Part key={i} g={G.cap} p={[(.24+.9*h)*sin(i*.7),(.24+.9*h)*cos(i*.7),0]} r={[0,0,-i*.7]} c={i%2?'#FFE76F':'#FFFFFF'} s={[.11,.16,.08].map(x=>x*sin(PI*h)) as V3} glow="#FFF188" gi={.56} o={.009}/>)}</group>
}
export function Spruce({t,s=.47,x=0,z=-2}:{t:number,s?:number,x?:number,z?:number}){
 return <group position={[x,0,z]} scale={s}><Tree f={t*30} sway={.012*sin(t*3)}/><group position={[0,8.85,0]} rotation={[0,.22*sin(3*t),0]}>
 {range(5).map(i=><group rotation={[0,0,i*PI*.4]} key={i}><Part g={G.cone} p={[0,.32,0]} c="#FFBD19" s={[.36,.9,.21]} glow="#FFAF00" gi={.75} o={.018}/></group>)}
 <Part g={G.low} c="#FFE427" s={.44} glow="#FFBB00" gi={.65} o={0}/></group></group>
}
export function Hut({p,s=1,roof='#FE6142',warm=false}:{p:V3,s?:number,roof?:string,warm?:boolean}){
 return <group position={p} scale={s}>
 <Part g={G.box} p={[0,.7,0]} s={[1.95,1.4,1.6]} c="#FFE1A0"/>
 <Part g={G.cone} p={[0,1.82,0]} s={[1.66,1.17,1.58]} c={roof} r={[0,PI/4,0]}/>
 <Part g={G.box} p={[-.38,.47,.82]} s={[.61,.96,.1]} c="#8B4224"/>
 <Part g={G.low} p={[-.21,.52,.91]} s={.07} c="#FFBE19" o={.01}/>
 <Part g={G.box} p={[.42,.8,.84]} s={[.56,.56,.11]} c={warm?'#FFDD76':'#63CDFF'} glow={warm?'#FF9D00':'#00A2FF'} gi={warm?1.1:.1}/>
 <Part g={G.box} p={[.42,.8,.91]} s={[.045,.56,.04]} c="#744624" o={0}/>
 <Part g={G.box} p={[.42,.8,.91]} s={[.56,.045,.04]} c="#744624" o={0}/>
 <Part g={G.box} p={[.63,1.99,-.28]} s={[.36,.75,.4]} c="#964F36"/>
 </group>
}
export function Chop({t,impulses,hat=false,p=[0,0,0]}:{hat?:boolean,t:number,impulses:number[],p?:V3}){
 const a=impulses.reduce((x,k)=>abs(t-k)<abs(t-x)?k:x)
 const swing=e(t,a-.27,a)-e(t,a+.055,a+.37)
 const squash=hit(t,a,.22)
 return <group position={p}>
 <Bob hat={hat?"red":"none"} pos={[-.84,0,0]} ry={.14} pose={{armL:[-.3,0,-.55-swing*.61],armR:[0,0,2.77-1.23*swing],squash:1-.095*squash,mouth:.22+.45*swing,lean:[0,0,-.095*swing]}}
 hold={<group rotation={[0,0,-PI+.16]}><Part g={G.cyl} s={[.067,1.21,.067]} p={[0,.33,0]} c="#7D3C1A" o={.016}/><Part g={G.box} s={[.66,.33,.17]} p={[.12,.85,0]} c="#ACC6D4"/><Part g={G.box} s={[.12,.41,.18]} p={[.42,.85,0]} c="#FAFEFF" o={.012}/></group>}/>
 <Part g={G.cyl} p={[.94,.265,0]} s={[.55,.54,.54]} c="#803918"/>
 <Part g={G.cyl} p={[.94,.54,0]} s={[.51,.05,.51]} c="#FDCF84" o={.01}/>
 <Log p={[.94,.755-.06*squash,0]} l={1.25} h={.21} r={[0,1.25,0]}/>
 <Spark t={t} at={a} p={[.86,.9,.31]}/>
 {range(8).map(i=>{const u=(t-a)/.56
 return u>0&&u<1?<Part key={i} g={G.box} p={[.88+sin(i*7)*u*1.3,.78+4*u*(1-u)*(.47+i*.09),u*cos(i*3)]} r={[5*u,i,4*u]} s={[.13,.09,.07]} c="#FFC564" o={.01}/>:null})}
 </group>
}
export function Valley({t}:{t:number}){
 return <>
 {range(12).map(i=><group key={i} position={[-30+i*5,-.6,-21+cos(i*6)]}>
 <Part g={G.cone} p={[0,2.1,0]} c={i%2?'#DA8858':'#DB7856'} s={[6,5+3*sin(i*8),6]} o={0} shadow={false}/>
 <Part g={G.low} p={[2,1,4]} c="#FFAF6B" s={[3,1.46,3]} o={0} shadow={false}/>
 </group>)}
 {range(8).map(i=><group key={i} position={[-28+i*8+1.2*sin(t*.2),6+(i%4)*2.4,-20]}>
 {range(3).map(j=><Part key={j} g={G.low} c="#FFF4E0" s={[1.74,j==1?1.05:.68,1]} p={[j*1.56,j==1?.41:0,0]} o={0} shadow={false}/>)}</group>)}
 {range(36).map(i=><Part key={i} g={G.low} c={i%2?'#D99648':'#FFD39B'} p={[sin(i*42.17)*2,.009,.2+(i*1.67)%6]} s={[.115+.04*cos(i),.007,.066]} o={0} shadow={false}/>)}
 </>
}