// 나무와 꽃: 가지를 뻗어 모양을 만들고, 잎 그림을 붙인 판을 가지 끝마다 단다. 같은 나무를 여러 곳에 놓고 가까운 것만 자세히 그린다
import {T,U,COMMON,depthMat} from './engine.js';
import {rng} from './batch.js';
import {tex} from './assets.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),UPV=V(0,1,0);
export const LU={tLeafA:{value:null},tLeafM:{value:null},uWind:{value:1}};
export const loadLeaves=async()=>{[LU.tLeafA.value,LU.tLeafM.value]=await Promise.all([tex('assets/tex/leaf_a.webp',{srgb:1,an:4}),tex('assets/tex/leaf_m.webp',{an:4})])};
const SWAY=/*glsl*/`
uniform float uTime,uWind;
vec3 sway(vec3 p,float w){float t=uTime*1.25+dot(p.xz,vec2(.11,.07));return p+vec3(sin(t)+.5*sin(t*2.3+p.y),.35*sin(t*1.7+p.x*.9),cos(t*.8+p.z*.3))*w*.055*uWind;}`;
// ---------- 잎과 줄기를 한 번에 그리는 재질
export const leafMat=()=>new T.ShaderMaterial({name:'leaf',glslVersion:T.GLSL3,side:T.DoubleSide,alphaToCoverage:true,uniforms:{...U,...LU},
  vertexShader:/*glsl*/`attribute vec4 aF,aIns;attribute vec3 aInsN;${SWAY}
out vec3 vP,vN,vTint,vNg;out vec2 vUv;out vec4 vF;out float vZ;
void main(){vec4 p=instanceMatrix*vec4(position,1.);float hy=p.y-instanceMatrix[3].y;p.xyz=sway(p.xyz,aF.y*2.);vN=normalize(mat3(instanceMatrix)*normal);vP=p.xyz;vUv=uv;vF=aF;vTint=aIns.rgb;vNg=aInsN*mix(1.25,.35,smoothstep(1.5,9.,hy));vec4 v=viewMatrix*p;vZ=-v.z;gl_Position=projectionMatrix*v;}`,
  fragmentShader:COMMON+/*glsl*/`in vec3 vP,vN,vTint,vNg;in vec2 vUv;in vec4 vF;in float vZ;out vec4 oC;uniform sampler2D tLeafA,tLeafM;uniform sampler2DArray tTileA;
void main(){vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec3 N=normalize(vN),alb;float al=1.,tr=0.,ao=vF.x;
 if(vF.z>.5){alb=texture(tTileA,vec3(vUv,14.)).rgb*1.15;N=normalize(N+(h12(floor(vUv*60.))-.5)*.25);}
 else{vec4 m=texture(tLeafM,vUv);vec2 t=vUv*vec2(textureSize(tLeafM,0));float l=.5*log2(max(max(dot(dFdx(t),dFdx(t)),dot(dFdy(t),dFdy(t))),1e-6));al=m.r*(1.+max(l,0.)*.30);al=clamp((al-.40)/max(fwidth(al),.06)+.5,0.,1.);if(al<.08)discard;
  alb=texture(tLeafA,vUv).rgb*vTint*(.82+.30*vF.w);vec3 q=normalize(cross(N,vec3(0,1,0))+1e-4),r=cross(q,N);N=normalize(N+(q*(m.g*2.-1.)+r*(m.b*2.-1.))*.55);tr=1.;}
 float nl=dot(N,uSun),sh=shadow(vP+uSun*tr*.9,normalize(vN),vZ);float dif=mix(max(nl,0.),max(nl*.62+.38,0.),tr);float bk=tr*(.42*max(-nl,0.)+.95*pow(max(dot(-V,uSun),0.),4.));
 vec3 c=alb*(uSunCol*(sh*(dif+bk*mix(.45,1.,ao))+tr*.055*ao)+irr(N)*ao+irr(-N)*tr*.30*ao)/PI;c*=mix(vec3(1.),vec3(1.16,1.0,.98),tr);c+=alb*vNg*uNight*1.6*(.35+.65*ao);
 oC=vec4(haze(c,vP,V,D),al);}`});
export const leafDepth=()=>depthMat(/*glsl*/`attribute vec4 aF;${SWAY}
out vec2 vUv;out float vB;void main(){vec4 p=instanceMatrix*vec4(position,1.);p.xyz=sway(p.xyz,aF.y*2.);vUv=uv;vB=aF.z;gl_Position=projectionMatrix*viewMatrix*p;}`,{uniforms:{uTime:U.uTime,uWind:LU.uWind,tLeafM:LU.tLeafM},fs:`precision mediump float;in vec2 vUv;in float vB;uniform sampler2D tLeafM;out vec4 o;void main(){if(vB<.5&&texture(tLeafM,vUv).r<.38)discard;o=vec4(1);}`});

// ---------- 모양 쌓기
class Geo{constructor(){this.P=[];this.N=[];this.UV=[];this.F=[];this.I=[]}
  tube(pts,rad,sides,sw=[0,0]){const n=pts.length,b=this.P.length/3;let ref=Math.abs(pts[1].clone().sub(pts[0]).normalize().y)>.9?V(1,0,0):V(0,1,0),len=0;for(let i=0;i<n;i++){const d=pts[Math.min(n-1,i+1)].clone().sub(pts[Math.max(0,i-1)]).normalize(),a=d.clone().cross(ref).normalize(),c=a.clone().cross(d);if(i)len+=pts[i].distanceTo(pts[i-1]);const w=sw[0]+(sw[1]-sw[0])*i/(n-1);
      for(let k=0;k<=sides;k++){const t=k/sides*6.2832,q=a.clone().multiplyScalar(Math.cos(t)).addScaledVector(c,Math.sin(t)),p=pts[i].clone().addScaledVector(q,rad[i]);this.P.push(p.x,p.y,p.z);this.N.push(q.x,q.y,q.z);this.UV.push(k/sides*Math.max(1,Math.round(rad[0]*6.28)),len);this.F.push(.55+.45*Math.min(1,p.y/3),w,1,.5)}}
    const W=sides+1;for(let i=0;i<n-1;i++)for(let k=0;k<sides;k++){const p=b+i*W+k;this.I.push(p,p+W+1,p+W, p,p+1,p+W+1)}}
  // 잎 판: o 뿌리, d 뻗는 쪽, r 폭 방향, 크기, 그림 칸. ctr 과 R 은 나무갓의 가운데와 크기(둥근 법선과 안쪽 그늘에 쓴다)
  card(o,d,r,w,h,cell,ctr,R,rnd,sw=.5,round=.8,sub=[0,0,1,1],low=-9){if(o.y+d.y*h<low||o.y<low)return;const b=this.P.length/3,cx=cell%4/4,cy=1-(Math.floor(cell/4)+1)/4,e=.004,flip=rnd>.5,nn=r.clone().cross(d).normalize();
    for(const[x,y]of[[-.5,0],[.5,0],[.5,1],[-.5,1]]){const p=o.clone().addScaledVector(r,x*w).addScaledVector(d,y*h),q=p.clone().sub(ctr);const rr=Math.min(1,Math.hypot(q.x/R.x,q.y/R.y,q.z/R.z)),n=V(q.x/R.x,q.y/R.y+.18,q.z/R.z).normalize().multiplyScalar(round).addScaledVector(nn.dot(q)<0?nn.clone().negate():nn,1-round).normalize();this.P.push(p.x,p.y,p.z);this.N.push(n.x,n.y,n.z);const fx=flip?.5-x:x+.5;this.UV.push(cx+e+(.25-2*e)*(sub[0]+fx*(sub[2]-sub[0])),cy+e+(.25-2*e)*(sub[1]+y*(sub[3]-sub[1])));this.F.push(Math.min(1,.30+.62*rr**1.6+.12*Math.max(0,q.y/R.y)),sw*(.4+.6*y),0,rnd*17%1)}
    this.I.push(b,b+1,b+2,b,b+2,b+3)}
  done(){const g=new T.BufferGeometry(),n=this.P.length/3;g.setAttribute('position',new T.BufferAttribute(new Float32Array(this.P),3));const N=new Int8Array(n*4);for(let i=0;i<n;i++)for(let c=0;c<3;c++)N[i*4+c]=this.N[i*3+c]*127;g.setAttribute('normal',new T.BufferAttribute(N,4,true));g.setAttribute('uv',new T.BufferAttribute(new Float32Array(this.UV),2));g.setAttribute('aF',new T.BufferAttribute(new Uint8Array(this.F.map(v=>Math.max(0,Math.min(255,v*255)))),4,true));g.setIndex(this.I);g.computeBoundingSphere();return g}}
// 휘는 가지: 시작점, 방향, 길이, 마디 수, 위로 휘는 정도, 흔들림
const limb=(r,o,d,len,n,lift,wob)=>{const p=[o.clone()],v=d.clone().normalize();for(let i=1;i<=n;i++){v.addScaledVector(UPV,lift*(1-i/n*1.5)).add(V(r.r(-wob,wob),r.r(-wob,wob)*.6,r.r(-wob,wob))).normalize();p.push(p[i-1].clone().addScaledVector(v,len/n))}return p};
const alongOf=(p,t)=>{const f=t*(p.length-1),i=Math.min(p.length-2,Math.floor(f));return[p[i].clone().lerp(p[i+1],f-i),p[i+1].clone().sub(p[i]).normalize()]};
const side=(r,d)=>{const a=V(r.r(-1,1),r.r(-1,1),r.r(-1,1)).cross(d);return a.lengthSq()<1e-4?V(1,0,0):a.normalize()};
// 벚나무: 짧은 줄기에서 굵은 가지가 옆으로 넓게 벌어진다
const cherry=(seed,lod)=>{const r=rng(seed),g=new Geo(),H=r.r(2.2,2.8),lean=V(r.r(-.12,.12),1,r.r(-.12,.12)),tr=limb(r,V(0,-.3,0),lean,H+.3,4,0,.10);const R=V(4.7,2.9,4.7),C=V(tr[4].x,H+2.5,tr[4].z);if(lod<2)g.tube(tr,[.34,.25,.22,.21,.22],lod?5:9);
  const nl=r.i(5,6),a0=r()*6.28;for(let i=0;i<nl;i++){const a=a0+i/nl*6.283+r.r(-.3,.3),el=i===0?1.15:r.r(.50,.88),d=V(Math.cos(a)*Math.cos(el),Math.sin(el),Math.sin(a)*Math.cos(el)),L=r.r(3.7,4.9)*(i===0?.8:1),st=alongOf(tr,r.r(.78,1))[0],p=limb(r,st,d,L,5,.10,.16);if(lod<2)g.tube(p,[.13,.10,.075,.052,.034,.014],lod?3:6,[0,.35]);
    const ns=lod?5:8;for(let k=0;k<ns;k++){const t=.22+.78*(k+r())/ns,[q,v]=alongOf(p,Math.min(.99,t)),s=side(r,v),e=v.clone().multiplyScalar(.55).addScaledVector(s,.8).addScaledVector(UPV,r.r(-.05,.40)).normalize(),sl=r.r(1.1,2.0)*(1.12-t*.35),b=limb(r,q,e,sl,3,-.03,.18);if(!lod)g.tube(b,[.035,.024,.015,.006],3,[.25,.7]);
      const nc=lod?2:5;for(let j=0;j<nc;j++){const[c,w]=alongOf(b,Math.min(.98,(j+.2+r()*.6)/nc)),dd=w.clone().multiplyScalar(.7).add(V(r.r(-.8,.8),r.r(-.35,.75),r.r(-.8,.8))).normalize(),sz=lod?r.r(1.9,2.5):r.r(1.15,1.65);g.card(c.addScaledVector(dd,-.22*sz),dd,side(r,dd),sz,sz,r()<.80?r.i(0,1):2,C,R,r(),.6,.8,[0,0,1,1],2.05)}}}
  // 나무갓 위쪽을 메운다
  const nf=lod?34:92;for(let i=0;i<nf;i++){const a=r()*6.283,u=Math.sqrt(r()),y=Math.sqrt(1-u*u*.94)*r.r(.45,1),p=V(C.x+Math.cos(a)*u*R.x*.88,C.y+(y-.32)*R.y*.88,C.z+Math.sin(a)*u*R.z*.88),d=V(Math.cos(a)*u+r.r(-.5,.5),r.r(-.1,.9),Math.sin(a)*u+r.r(-.5,.5)).normalize(),sz=lod?r.r(2.1,2.7):r.r(1.25,1.8);g.card(p.addScaledVector(d,-sz*.5),d,side(r,d),sz,sz,r.i(0,1),C,R,r(),.6)}
  return g.done()};
// 소나무: 붉은 줄기가 비스듬히 오르고, 잎은 위쪽에 층층이 모인다
const pine=(seed,lod)=>{const r=rng(seed),g=new Geo(),H=r.r(7.5,10.5),tr=limb(r,V(0,-.4,0),V(r.r(-.22,.22),1,r.r(-.22,.22)),H,7,0,.13);if(lod<2)g.tube(tr,[.24,.21,.19,.165,.14,.11,.08,.04],lod?4:7,[0,.15]);const top=tr[7],C=V(top.x*.8,H*.72,top.z*.8),R=V(3.1,3.2,3.1);
  const nb=lod?7:11;for(let i=0;i<nb;i++){const t=.45+.53*(i+r()*.5)/nb,[o]=alongOf(tr,t),a=i*2.4+r()*.8,L=r.r(1.6,3.2)*(1.35-t*.75),p=limb(r,o,V(Math.cos(a),r.r(.05,.45),Math.sin(a)),L,3,.06,.14);if(lod<1)g.tube(p,[.06,.045,.03,.012],4,[.1,.5]);
    const nc=lod?3:8;for(let j=0;j<nc;j++){const[c]=alongOf(p,Math.min(.99,.3+.7*(j+r())/nc)),d=V(Math.cos(a)*.7+r.r(-.8,.8),r.r(.12,.75),Math.sin(a)*.7+r.r(-.8,.8)).normalize(),sz=lod?r.r(1.9,2.5):r.r(1.05,1.6);g.card(c.addScaledVector(d,-sz*.35),d,side(r,d),sz*1.1,sz,r.i(4,5),C,R,r(),.35)}}
  return g.done()};
// 가로수(은행, 느티): 곧은 줄기에 새잎이 돋은 둥근 갓
const street=(seed,lod,cell=6)=>{const r=rng(seed),g=new Geo(),H=r.r(2.6,3.2),T1=r.r(8.2,9.6),tr=limb(r,V(0,-.2,0),V(0,1,0),T1*.8,6,0,.04);if(lod<2)g.tube(tr,[.19,.165,.15,.12,.085,.05,.02],lod?4:7,[0,.2]);const C=V(0,H+(T1-H)*.48,0),R=V(2.6,(T1-H)*.55,2.6);
  const nb=lod?8:15;for(let i=0;i<nb;i++){const t=(H+(T1*.8-H)*(i+r()*.6)/nb)/(T1*.8),[o]=alongOf(tr,Math.min(.97,t)),a=i*2.4+r(),L=r.r(1.6,2.6)*(1.25-t*.7),p=limb(r,o,V(Math.cos(a),.75,Math.sin(a)),L,3,.05,.10);if(!lod)g.tube(p,[.045,.03,.02,.008],3,[.1,.6]);
    const nc=lod?3:8;for(let j=0;j<nc;j++){const[c]=alongOf(p,.25+.74*(j+r()*.9)/nc),d=V(Math.cos(a)+r.r(-.9,.9),r.r(.1,1.2),Math.sin(a)+r.r(-.9,.9)).normalize(),sz=lod?r.r(1.7,2.3):r.r(.95,1.45);g.card(c.addScaledVector(d,-sz*.3),d,side(r,d),sz,sz,cell,C,R,r(),.55)}}
  return g.done()};
// 떨기나무(개나리, 진달래, 회양목)와 풀 포기
const bush=(seed,cell,w,h,n,lean=.5)=>{const r=rng(seed),g=new Geo(),C=V(0,h*.35,0),R=V(w*.6,h*.8,w*.6);for(let i=0;i<n;i++){const a=i/n*6.283+r()*.7,q=r()*w*.28,d=V(Math.cos(a)*lean+r.r(-.2,.2),1,Math.sin(a)*lean+r.r(-.2,.2)).normalize(),s=r.r(.8,1.15);const rt=V(-Math.sin(a)+r.r(-.4,.4),r.r(-.1,.1),Math.cos(a)).cross(d).cross(d).normalize();g.card(V(Math.cos(a)*q,-.12*h,Math.sin(a)*q),d,rt,w*.62*s,h*1.1*s,cell,C,R,r(),.3)}return g.done()};
const tuft=(seed,cell,w,h)=>{const r=rng(seed),g=new Geo();for(let i=0;i<3;i++){const a=i*1.05+r()*.4;g.card(V(r.r(-.15,.15),-.06,r.r(-.15,.15)),V(r.r(-.12,.12),1,r.r(-.12,.12)).normalize(),V(Math.cos(a),0,Math.sin(a)),w,h,cell,V(0,-h*.4,0),V(w,h*1.4,w),r(),.5,.75)}return g.done()};
// 멀리 있는 나무: 나무 한 그루 그림을 세 장 엇갈려 세운다
const crossed=(cell,w,h,sub)=>{const g=new Geo();for(let i=0;i<3;i++){const a=i/3*Math.PI+.3;g.card(V(0,-.2,0),UPV,V(Math.cos(a),0,Math.sin(a)),w,h,cell,V(0,h*.52,0),V(w*.5,h*.5,w*.5),i*.31+.1,.2,.85,sub)}return g.done()};
export const plain=(cell,w,h)=>{const g=new Geo();g.card(V(0,-.3,0),UPV,V(1,0,0),w,h,cell,V(0,h*.45,-w*.35),V(w*.6,h*.6,w*.6),.3,0,.95);return g.done()};

// ---------- 여러 곳에 놓기: 카메라 가까이부터 자세한 모양으로 골라 그린다
export class Pool{
  constructor(lods,mat,dm,o={}){this.lods=lods.map(([g,far,cap,lv],i)=>{const G=g.clone();const m=new T.InstancedMesh(G,mat,cap);m.instanceMatrix.setUsage(T.DynamicDrawUsage);m.frustumCulled=false;m.count=0;const a=new T.InstancedBufferAttribute(new Float32Array(cap*4),4),n=new T.InstancedBufferAttribute(new Float32Array(cap*3),3);a.setUsage(T.DynamicDrawUsage);n.setUsage(T.DynamicDrawUsage);G.setAttribute('aIns',a);G.setAttribute('aInsN',n);return{m,far,cap,a,n,lv:lv||[]}});this.dm=dm;this.M=[];this.I=[];this.N=[];this.p=[];this.g=[];this.n=0;this.o=o}
  into(scene,sh){for(const l of this.lods){scene.add(l.m);if(l.lv.length)sh.add(l.m,l.lv,this.dm)}return this}
  add(x,y,z,rot,sc,tint=[1,1,1],o={}){const c=Math.cos(rot),s=Math.sin(rot),sy=sc*(o.sy||1),lx=o.lx||0,lz=o.lz||0;this.M.push(c*sc,0,-s*sc,0, lx*sy,sy,lz*sy,0, s*sc,0,c*sc,0, x,y,z,1);this.I.push(tint[0],tint[1],tint[2],o.seed||0);this.N.push(0,0,0);this.p.push(x,y+(o.cy??2)*sy,z);this.g.push(o.act||0);this.n++}
  // 밤 불빛: 나무 아래쪽에 닿는 가로등 빛
  bake(L,h=2.5){const o=[0,0,0],q=[0,0,0];for(let i=0;i<this.n;i++){const x=this.p[i*3],y=this.p[i*3+1],z=this.p[i*3+2];q[0]=q[1]=q[2]=0;for(const[a,b,c]of[[1,0,0],[-1,0,0],[0,0,1],[0,0,-1],[0,1,0],[0,-1,0]]){L.at(x+a*1.4,y+b,z+c*1.4,a,b,c,o);for(let k=0;k<3;k++)q[k]+=o[k]/6*1.6}for(let k=0;k<3;k++)this.N[i*3+k]=Math.min(4,q[k])}return this}
  freeze(){this.M=new Float32Array(this.M);this.I=new Float32Array(this.I);this.N=new Float32Array(this.N);this.p=new Float32Array(this.p);return this}
  refresh(c,f,act){const L=this.lods,nl=L.length,far=L[nl-1].far;for(const l of L)l.c=0;const p=this.p;for(let i=0;i<this.n;i++){if(this.g[i]&&this.g[i]!==act)continue;const dx=p[i*3]-c.x,dy=p[i*3+1]-c.y,dz=p[i*3+2]-c.z,d2=dx*dx+dy*dy+dz*dz;if(d2>far*far)continue;const d=Math.sqrt(d2);if(d>26&&(dx*f.x+dy*f.y+dz*f.z)<d*.05-12)continue;let k=0;while(k<nl-1&&d>L[k].far)k++;while(k<nl&&L[k].c>=L[k].cap)k++;if(k>=nl)continue;const l=L[k],j=l.c++,A=l.m.instanceMatrix.array;for(let q=0;q<16;q++)A[j*16+q]=this.M[i*16+q];for(let q=0;q<4;q++)l.a.array[j*4+q]=this.I[i*4+q];for(let q=0;q<3;q++)l.n.array[j*3+q]=this.N[i*3+q]}
    for(const l of L){l.m.count=l.c;l.m.visible=l.c>0;if(l.c){l.m.instanceMatrix.clearUpdateRanges();l.m.instanceMatrix.addUpdateRange(0,l.c*16);l.m.instanceMatrix.needsUpdate=true;l.a.clearUpdateRanges();l.a.addUpdateRange(0,l.c*4);l.a.needsUpdate=true;l.n.clearUpdateRanges();l.n.addUpdateRange(0,l.c*3);l.n.needsUpdate=true}}}
}
// 종류마다 놓을 자리들
export const makeNature=()=>{const m=leafMat(),d=leafDepth(),P={};const three=(f,a,b,c,cap)=>[[f(a,0),38,60,[0,1]],[f(a,1),150,220,[1,2]],[c,b,cap,[2]]];
  const fc=crossed(12,9.6,8.4),fp=crossed(13,7.6,9.6,[.12,0,.88,1]),fs=crossed(14,7.4,9.2);
  P.cherry=[11,23,37,58].map(s=>new Pool(three(cherry,s,1100,fc,420),m,d));P.pine=[3,8,21].map(s=>new Pool(three(pine,s,1200,fp,700),m,d));P.street=[5,14].map(s=>new Pool(three((a,l)=>street(a,l,6),s,900,fs,300),m,d));
  P.gaenari=[new Pool([[bush(2,8,2.3,1.5,9,.75),130,260,[0]]],m,d)];P.jindal=[new Pool([[bush(6,9,1.7,1.4,8,.55),130,260,[0]]],m,d)];P.shrub=[new Pool([[bush(9,7,1.6,1.1,8,.55),120,420,[0]]],m,d)];P.box=[new Pool([[bush(12,15,1.9,1.0,7,.35),140,420,[0]]],m,d)];
  P.dry=[new Pool([[tuft(4,10,1.5,.72),62,900]],m,d)];P.grass=[new Pool([[tuft(7,11,1.4,.50),52,900]],m,d)];
  const all=Object.values(P).flat();return{P,all,mat:m,dm:d,into:(s,h)=>all.forEach(p=>p.into(s,h)),bake:L=>all.forEach(p=>p.bake(L)),freeze:()=>all.forEach(p=>p.freeze()),refresh:(c,f,a)=>all.forEach(p=>p.refresh(c,f,a)),put(kind,r,...a){P[kind][Math.floor(r()*P[kind].length)].add(...a)}}};
// 멀리 산을 덮는 숲: 자리가 고정된 묶음 하나
export const forest=(list,cell,w,h,mat)=>{const g=plain(cell,w,h);const gg=crossed(cell,w,h,cell===13?[.12,0,.88,1]:[0,0,1,1]);const n=list.length/6,m=new T.InstancedMesh(gg,mat,n),a=new Float32Array(n*4),b=new Float32Array(n*3),M=new T.Matrix4(),q=new T.Quaternion(),e=V(),s=V();for(let i=0;i<n;i++){const k=i*6,z=list[k+3];M.compose(e.set(list[k],list[k+1],list[k+2]),q.setFromAxisAngle(UPV,list[k+4]),s.set(z,z,z));m.setMatrixAt(i,M);const t=list[k+5];a.set([t,t,t,0],i*4)}gg.setAttribute('aIns',new T.InstancedBufferAttribute(a,4));gg.setAttribute('aInsN',new T.InstancedBufferAttribute(b,3));m.computeBoundingSphere();return m};

// ---------- 흩날리는 꽃잎: 카메라 둘레 상자 안을 계속 돈다
export const petals=(n=900)=>{const g=new T.InstancedBufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array([-1,-.8,0, 1,-.8,0, 1.1,.8,.25, -1.1,.8,.25]),3));g.setIndex([0,1,2,0,2,3]);const a=new Float32Array(n*4);const r=rng(77);for(let i=0;i<n*4;i++)a[i]=r();g.setAttribute('aR',new T.InstancedBufferAttribute(a,4));g.instanceCount=n;
  const u={...U,uDen:{value:1},uDrift:{value:V(1,0,0)},uSp:{value:0},uBox:{value:V(15,6,15)},uOff:{value:V(0,4,0)}};const m=new T.ShaderMaterial({name:'petal',glslVersion:T.GLSL3,side:T.DoubleSide,uniforms:u,vertexShader:/*glsl*/`attribute vec4 aR;uniform float uTime,uDen;uniform vec3 uBox,uDrift,uOff;out vec3 vP,vN;out vec2 vQ;out float vS;
mat3 rot(vec3 a,float t){float c=cos(t),s=sin(t);return mat3(c+a.x*a.x*(1.-c),a.x*a.y*(1.-c)+a.z*s,a.x*a.z*(1.-c)-a.y*s,a.x*a.y*(1.-c)-a.z*s,c+a.y*a.y*(1.-c),a.y*a.z*(1.-c)+a.x*s,a.x*a.z*(1.-c)+a.y*s,a.y*a.z*(1.-c)-a.x*s,c+a.z*a.z*(1.-c));}
void main(){float t=uTime*(.7+.6*aR.w);vec3 b=aR.xyz*uBox*2.;vec3 w=uDrift*uTime+vec3(sin(t*1.7+aR.x*40.)*.6,-uTime*(.5+.5*fract(aR.y*91.7+aR.w*13.1)),cos(t*1.3+aR.z*40.)*.6);vec3 c=mod(b+w-cameraPosition-uOff,uBox*2.)-uBox;vec3 eb=abs(c)/uBox;c+=uOff;vec3 q=position*(.017+.013*aR.w);mat3 R=rot(normalize(aR.xyz-.5+vec3(.01)),t*(3.+4.*aR.y)+aR.x*20.);q=R*q;vN=R*vec3(0,0,1);vP=cameraPosition+c+q;vQ=position.xy;vS=aR.w;float d=length(c);float on=step(aR.x*.98+.01,uDen)*smoothstep(1.,.8,max(eb.x,max(eb.y,eb.z)))*smoothstep(.6,1.5,d);vP=mix(cameraPosition+c,vP,on);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);if(on<.01)gl_Position=vec4(2.,2.,2.,1.);}`,
    fragmentShader:COMMON+/*glsl*/`in vec3 vP,vN;in vec2 vQ;in float vS;out vec4 o;void main(){float e=length(vQ*vec2(.95,1.15));if(e>1.)discard;vec3 V=normalize(cameraPosition-vP),N=normalize(vN);if(dot(N,V)<0.)N=-N;vec3 alb=mix(vec3(.86,.55,.62),vec3(.92,.80,.83),vS);float sh=shadow(vP,vec3(0,1,0),0.);float nl=abs(dot(N,uSun));vec3 c=alb*(uSunCol*sh*(nl*.7+.6*pow(max(dot(-V,uSun),0.),4.))+irr(N)+irr(-N)*.5)/PI+alb*(lamps(vP,vec3(0,1,0))*1.7+vec3(.055,.045,.05))*uNight;o=vec4(c,1.);}`});
  const M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=5;return{mesh:M,u}};
