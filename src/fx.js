// 효과: 바닥에 깔리는 그림자와 전조등 빛, 바퀴 자국, 미끄러질 때의 연기와 불티, 결승점의 불꽃놀이
import {T,U,COMMON} from './engine.js';
import {clamp,mix} from './route.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
// 화면의 알파는 흐림 처리의 표시로 쓰므로 어떤 효과도 건드리지 않는다
const keepA=(m,src,dst)=>{m.transparent=true;m.depthWrite=false;m.blending=T.CustomBlending;m.blendEquation=T.AddEquation;m.blendSrc=src;m.blendDst=dst;m.blendSrcAlpha=T.ZeroFactor;m.blendDstAlpha=T.OneFactor;return m};
const instG=(base,attrs,cap)=>{const g=new T.InstancedBufferGeometry();g.setAttribute('position',base.attributes.position);g.setIndex(base.index);const A={};for(const[k,n]of Object.entries(attrs)){const a=new T.InstancedBufferAttribute(new Float32Array(cap*n),n);a.setUsage(T.DynamicDrawUsage);g.setAttribute(k,a);A[k]=a}g.instanceCount=0;return[g,A]};
const PL=new T.PlaneGeometry(2,2);
const flush=(A,n)=>{for(const a of Object.values(A)){a.clearUpdateRanges();a.addUpdateRange(0,n*a.itemSize);a.needsUpdate=true}};

// ---------- 바닥 얼룩: 차 밑의 그늘, 전조등이 비춘 자리
export class Decals{
  constructor(scene,cap=64){const mk=(fs,src,dst,order)=>{const[g,A]=instG(PL,{aM0:4,aM1:4,aM2:4,aS:4},cap);const m=keepA(new T.ShaderMaterial({glslVersion:T.GLSL3,uniforms:U,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-3,vertexShader:`attribute vec4 aM0,aM1,aM2,aS;out vec2 q;out float k;out float w;void main(){q=position.xy;k=aS.z;w=aS.w;vec4 p=vec4(position.x*aS.x,.035,position.y*aS.y+(aS.w>.5?aS.y:0.),1.);if(aS.w>.5)p.z=(position.y*.5+.5)*aS.y;vec3 P=vec3(dot(aM0,p),dot(aM1,p),dot(aM2,p));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`,fragmentShader:fs}),src,dst);const M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=order;scene.add(M);return{g,A,M,n:0}};
    this.b=mk(`precision highp float;in vec2 q;in float k;out vec4 o;void main(){vec2 a=abs(q);float d=length(max(a-vec2(.45,.62),0.)*vec2(1.8,2.6));float s=1.-smoothstep(0.,1.,d);o=vec4(vec3(1.-k*s*s),1.);}`,T.ZeroFactor,T.SrcColorFactor,1);
    this.l=mk(`precision highp float;uniform float uNight;in vec2 q;in float k;out vec4 o;float sq(float x){return x*x;}void main(){float y=clamp(q.y*.5+.5,0.,1.),x=q.x*mix(2.9,1.0,sqrt(y));float a=exp(-sq(abs(x)-.42*(1.-y))*5.5)*smoothstep(0.,.10,y)*pow(1.-y,1.7);float hot=exp(-sq((y-.16)/.13))*exp(-sq((abs(x)-.42)*2.4));o=vec4(vec3(1.,.91,.76)*(a*.55+hot*.45)*k*uNight*.20,1.);}`,T.OneFactor,T.OneFactor,2);this.cap=cap}
  begin(){this.b.n=this.l.n=0}
  put(e,M,sx,sz,k,w){if(e.n>=this.cap)return;const i=e.n++,m=M.elements;e.A.aM0.array.set([m[0],m[4],m[8],m[12]],i*4);e.A.aM1.array.set([m[1],m[5],m[9],m[13]],i*4);e.A.aM2.array.set([m[2],m[6],m[10],m[14]],i*4);e.A.aS.array.set([sx,sz,k,w],i*4)}
  blob(M,sx,sz,k){this.put(this.b,M,sx*1.35,sz*1.18,k,0)}
  beam(M,z0,k,w=1){const e=this.l,i=e.n;this.put(e,M,3.3*w,17,k,1);if(e.n>i){const a=e.A;for(const n of['aM0','aM1','aM2']){const q=a[n].array;q[i*4+3]+=q[i*4+2]*z0}}}
  end(){for(const e of[this.b,this.l]){e.g.instanceCount=e.n;e.M.visible=e.n>0;if(e.n)flush(e.A,e.n)}}
}

// ---------- 바퀴 자국: 미끄러지는 동안 바퀴 넷이 지나간 띠
export class Skids{
  constructor(scene,cap=1400){this.cap=cap;this.i=0;this.n=0;const g=this.g=new T.BufferGeometry();this.P=new Float32Array(cap*4*3);this.K=new Float32Array(cap*4*2);const I=new Uint16Array(cap*6);for(let i=0;i<cap;i++){const a=i*4;I.set([a,a+1,a+2,a,a+2,a+3],i*6)}g.setAttribute('position',new T.BufferAttribute(this.P,3).setUsage(T.DynamicDrawUsage));g.setAttribute('aK',new T.BufferAttribute(this.K,2).setUsage(T.DynamicDrawUsage));g.setIndex(new T.BufferAttribute(I,1));
    const m=keepA(new T.ShaderMaterial({glslVersion:T.GLSL3,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,vertexShader:`attribute vec2 aK;out vec2 k;void main(){k=aK;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,fragmentShader:`precision highp float;in vec2 k;out vec4 o;void main(){float e=smoothstep(1.,.35,abs(k.y));o=vec4(vec3(1.-k.x*e),1.);}`}),T.ZeroFactor,T.SrcColorFactor);const M=this.M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=1;scene.add(M);this.last=new Map()}
  // id 마다 이어지는 띠. p 자리, w 폭, k 짙기(0 이면 끊는다)
  add(id,p,w,k){const L=this.last.get(id);if(k<=.01){this.last.delete(id);return}if(!L){this.last.set(id,{x:p.x,y:p.y,z:p.z,k,a:null});return}const dx=p.x-L.x,dz=p.z-L.z,d=Math.hypot(dx,dz);if(d<.16)return;if(d>3){this.last.delete(id);return}const nx=-dz/d*w,nz=dx/d*w,b=[p.x+nx,p.y+.012,p.z+nz,p.x-nx,p.y+.012,p.z-nz],a=L.a||[L.x+nx,L.y+.012,L.z+nz,L.x-nx,L.y+.012,L.z-nz],i=this.i;this.P.set([a[0],a[1],a[2],a[3],a[4],a[5],b[3],b[4],b[5],b[0],b[1],b[2]],i*12);this.K.set([L.k,1,L.k,-1,k,-1,k,1],i*8);const q=this.g.attributes;q.position.addUpdateRange(i*12,12);q.position.needsUpdate=true;q.aK.addUpdateRange(i*8,8);q.aK.needsUpdate=true;this.i=(i+1)%this.cap;this.n=Math.min(this.cap,this.n+1);this.g.setDrawRange(0,this.n*6);Object.assign(L,{x:p.x,y:p.y,z:p.z,k,a:b})}
  frame(){for(const k of['position','aK'])this.g.attributes[k].clearUpdateRanges()}
}

// ---------- 연기와 먼지, 불티
export class Puffs{
  constructor(scene,cap=220){this.cap=cap;this.p=[];const[g,A]=instG(PL,{aP:4,aC:4},cap);this.g=g;this.A=A;const m=keepA(new T.ShaderMaterial({glslVersion:T.GLSL3,uniforms:U,vertexShader:`attribute vec4 aP,aC;out vec2 q;out vec4 c;out vec3 vP;out float s;void main(){q=position.xy;c=aC;s=aC.w;vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),u=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);float a=aC.z*6.28,co=cos(a),si=sin(a);vec2 e=mat2(co,si,-si,co)*position.xy;vP=aP.xyz+(r*e.x+u*e.y)*aP.w;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,fragmentShader:COMMON+`in vec2 q;in vec4 c;in vec3 vP;in float s;out vec4 o;void main(){float d=length(q);float n=fb2(q*1.7+c.z*19.);float a=smoothstep(1.,.15,d+(n-.5)*.9)*c.x;if(a<.004)discard;vec3 V=normalize(cameraPosition-vP);float ph=pow(max(dot(-V,uSun),0.),6.);vec3 L=irr(vec3(0,1,0))/PI*1.1+uSunCol*(.10+.9*ph)*.30+lamps(vP,vec3(0,1,0))*uNight*.35;vec3 al=mix(vec3(.80,.79,.77),vec3(.42,.36,.30),c.y);o=vec4(al*L,a);}`}),T.SrcAlphaFactor,T.OneMinusSrcAlphaFactor);const M=this.M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=8;scene.add(M);
    // 불티
    const[g2,A2]=instG(PL,{aP:4,aV:4},160);this.g2=g2;this.A2=A2;this.s=[];const m2=keepA(new T.ShaderMaterial({glslVersion:T.GLSL3,vertexShader:`attribute vec4 aP,aV;out vec2 q;out float k;void main(){q=position.xy;k=aV.w;vec4 v=viewMatrix*vec4(aP.xyz,1.),w=viewMatrix*vec4(aP.xyz-aV.xyz*(.007+.009*fract(aP.x*7.+aP.z*13.)),1.);vec2 d=v.xy-w.xy;float l=length(d);d=l>1e-4?d/l:vec2(0,1);vec2 n=vec2(d.y,-d.x);vec4 c=mix(w,v,position.y*.5+.5);c.xy+=n*position.x*aP.w+d*position.y*aP.w;gl_Position=projectionMatrix*c;}`,fragmentShader:`precision highp float;in vec2 q;in float k;out vec4 o;void main(){float a=(1.-q.x*q.x)*k*(.35+.65*smoothstep(-1.,.7,q.y));o=vec4(mix(vec3(1.,.20,.03),vec3(1.,.66,.26),k*k)*a*4.2,1.);}`}),T.OneFactor,T.OneFactor);const M2=this.M2=new T.Mesh(g2,m2);M2.frustumCulled=false;M2.renderOrder=9;scene.add(M2)}
  smoke(p,v,o={}){if(this.p.length>=this.cap)this.p.shift();this.p.push({x:p.x,y:p.y,z:p.z,vx:v.x,vy:v.y,vz:v.z,r:o.r||.10,g:o.g||.9,a:o.a||.4,t:0,l:o.l||1.1,d:o.d||0,n:Math.random()})}
  spark(p,v,l=.35){if(this.s.length<160)this.s.push({x:p.x,y:p.y,z:p.z,vx:v.x,vy:v.y,vz:v.z,t:0,l})}
  update(dt,ground){let n=0;for(let i=this.p.length-1;i>=0;i--){const q=this.p[i];q.t+=dt;if(q.t>q.l){this.p.splice(i,1);continue}const f=Math.exp(-dt*2.4);q.vx*=f;q.vz*=f;q.vy=q.vy*f+.35*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;q.z+=q.vz*dt}
    for(const q of this.p){const t=q.t/q.l,i=n++;this.A.aP.array.set([q.x,q.y,q.z,q.r+q.g*Math.pow(t,.6)],i*4);this.A.aC.array.set([q.a*Math.min(1,t*9)*(1-t)*(1-t),q.d,q.n,0],i*4)}this.g.instanceCount=n;this.M.visible=n>0;if(n)flush(this.A,n);
    let m=0;for(let i=this.s.length-1;i>=0;i--){const q=this.s[i];q.t+=dt;if(q.t>q.l){this.s.splice(i,1);continue}q.vy-=9.8*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;q.z+=q.vz*dt;const y=ground?ground(q.x,q.z,q.y):-1e9;if(q.y<y+.02){q.y=y+.02;q.vy=Math.abs(q.vy)*.35}}for(const q of this.s){const i=m++;this.A2.aP.array.set([q.x,q.y,q.z,.0032],i*4);this.A2.aV.array.set([q.vx,q.vy,q.vz,1-q.t/q.l],i*4)}this.g2.instanceCount=m;this.M2.visible=m>0;if(m)flush(this.A2,m)}
}

// ---------- 불꽃놀이: 알갱이마다 태어난 때와 속도만 주고 움직임은 셰이더가 계산한다
export class Fireworks{
  constructor(scene,cap=9000){this.cap=cap;this.i=0;const[g,A]=instG(PL,{aO:4,aD:4,aC:4},cap);this.g=g;this.A=A;A.aO.array.fill(-1e6);g.instanceCount=cap;const u=this.u={uT:{value:0}};
    const m=keepA(new T.ShaderMaterial({glslVersion:T.GLSL3,uniforms:u,vertexShader:`attribute vec4 aO,aD,aC;uniform float uT;out vec2 q;out vec3 c;
      vec3 at(float t){float k=1.55;return aO.xyz+aD.xyz*(1.-exp(-k*t))/k+vec3(0.,-3.1*t*t,0.);}
      void main(){float t=uT-aO.w,L=aD.w;q=position.xy;if(t<0.||t>L){gl_Position=vec4(2.);c=vec3(0);return;}
        float a=1.-t/L;vec4 v=viewMatrix*vec4(at(t),1.),w=viewMatrix*vec4(at(max(0.,t-.03-.085*L)),1.);vec2 d=v.xy-w.xy;float l=length(d);d=l>1e-3?d/l:vec2(0,1);vec2 n=vec2(d.y,-d.x);
        float r=aC.w*(.5+.5*a)*max(1.,-v.z*.0022);vec4 p=mix(w,v,position.y*.5+.5);p.xy+=n*position.x*r+d*position.y*r;
        float tw=.45+.55*sin(uT*46.+aO.x*13.+aD.x*7.);c=aC.rgb*pow(a,1.2)*(a<.42?tw:1.)+vec3(1.,.95,.85)*exp(-t*12.)*.9;gl_Position=projectionMatrix*p;}`,
      fragmentShader:`precision highp float;in vec2 q;in vec3 c;out vec4 o;void main(){float d=max(0.,1.-q.x*q.x)*smoothstep(-1.,.8,q.y)*smoothstep(1.,.86,q.y);o=vec4(c*d*3.1,1.);}`}),T.OneFactor,T.OneFactor);
    const M=this.M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=20;M.visible=false;scene.add(M);this.last=0;this.glow=[0,0,0];this.due=[]}
  // 알갱이 하나: 자리 p, 속도 v, 사는 시간 l, 빛깔 c, 굵기 r, d 초 뒤에 나온다
  one(p,v,l,c,r,d=0){const i=this.i,t=this.u.uT.value+d;this.A.aO.array.set([p.x,p.y,p.z,t],i*4);this.A.aD.array.set([v.x,v.y,v.z,l],i*4);this.A.aC.array.set([c[0],c[1],c[2],r],i*4);for(const a of Object.values(this.A)){a.addUpdateRange(i*4,4);a.needsUpdate=true}this.i=(i+1)%this.cap;this.last=Math.max(this.last,t+l);this.M.visible=true}
  // 터진 빛이 둘레를 비춘다. frame 에서 스러진다
  light(c,k,d=0){this.due.push([this.u.uT.value+d,c,k])}
  // 하늘에서 터지는 꽃불. 겉껍질은 c, 속심은 c2
  burst(p,o={}){const n=o.n||230,sp=o.sp||150,c=o.c||[1,.42,.07],c2=o.c2||c,e=V();for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,a=i*2.39996,s=Math.sqrt(1-y*y),core=!o.ring&&i%4===0,k=sp*(core?.38+Math.random()*.12:.95+Math.random()*.1);e.set(Math.cos(a)*s*k,y*k+6,Math.sin(a)*s*k);this.one(p,e,(o.l||2.4)*(.80+Math.random()*.34),core?c2:c,o.r||.85,o.d||0)}this.light(c,.075,o.d||0)}
  // 탑 옆구리에서 뿜는 줄기. 짧은 동안 이어서 나온다
  jet(p,d,o={}){const n=o.n||30,e=V(),sp=o.sp||120;for(let i=0;i<n;i++){const k=sp*(.55+Math.random()*.5),w=sp*.10;e.set(d.x*k+(Math.random()-.5)*w,d.y*k+(Math.random()-.5)*w,d.z*k+(Math.random()-.5)*w);this.one(p,e,1.0+Math.random()*.9,Math.random()<.3?(o.c2||[1,.70,.40]):(o.c||[1,.42,.07]),o.r||.8,(o.d||0)+Math.random()*(o.on||.4))}this.light(o.c||[1,.42,.07],.012,o.d||0)}
  update(dt){const t=this.u.uT.value+=dt,g=this.glow,f=Math.exp(-dt*3.6);for(let i=0;i<3;i++)g[i]*=f;this.due=this.due.filter(([d,c,k])=>{if(t<d)return true;for(let i=0;i<3;i++)g[i]+=c[i]*k;return false});if(this.M.visible&&t>this.last)this.M.visible=false}
  frame(){for(const a of Object.values(this.A))a.clearUpdateRanges()}
  clear(){this.A.aO.array.fill(-1e6);for(const a of Object.values(this.A)){a.clearUpdateRanges();a.needsUpdate=true}this.due=[];this.glow=[0,0,0];this.last=0;this.M.visible=false}
}
