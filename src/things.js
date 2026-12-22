// 길 위의 놀 거리: 엽전, 도깨비불, 널, 도깨비 물건, 해치, 솥뚜껑, 홍살문. 어디에 놓을지와 줍는 일, 그리기를 맡는다
import {T,U,COMMON,worldMat,DEPTH} from './engine.js';
import {at,place,clamp,mix,sst,LEN,FINISH} from './route.js';
import {rng,lin} from './batch.js';
import {inst,onRoad} from './traffic.js';
import {coin,ramp,lid,club,hat,jelly,gate,relic} from './shapes.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),q={},TAU=Math.PI*2;

// ================= 어디에 무엇이 있나
// 널: [자리, 옆자리(0 은 노란 선 위), 세기]
export const RAMPS=[[84,0],[232,0],[405,0],[575,0],[745,0],[905,0],[1090,3.6],[1170,0],[1252,3.35],[1345,0],[1432,6.7],[1668,0],[1862,0],[1945,0],[2050,3.9],[2150,0],[2255,0],[2664,0,.8],[2752,3.3,.8],[2838,0,.8],[2925,6.5,.8],[3006,0,.8],[3180,0],[3318,0],[3466,0],[3618,0],[3838,0],[3905,3.2],[3986,0],[4120,0],[4236,0],[4352,0],[4470,0],[4584,0]].map(([s,u,k=1])=>({s,u,k,l:3.8,w:1.5,h:.95}));
// 도깨비 물건: 두 가지가 나란히 나오면 하나를 골라 줍는다. b 방망이, h 감투, m 메밀묵
export const ITEMS=[[318,2.2,'m'],[660,2.2,'b'],[1016,2.4,'h'],[1210,1.8,'b'],[1210,6.4,'m'],[1545,2.2,'m'],[1730,2.4,'h'],[1905,2.2,'b'],[1905,6.2,'h'],[2110,2.2,'m'],[2500,2.0,'m'],[2705,1.7,'b'],[2705,5.2,'h'],[2890,4.9,'m'],[3110,2.4,'h'],[3390,2.4,'m'],[3700,2.4,'b'],[3880,1.7,'b'],[3880,5,'h'],[4080,2.2,'m'],[4300,2.4,'h'],[4410,2.4,'b'],[4540,2.4,'m']];
// 숨은 해치 일곱: [자리, 옆자리(w 는 왼쪽 길 끝), 높이, 있는 곳]
export const HAECHI=[[502,'w',0,'남산'],[1062,'w',0,'숭례문'],[1365,0,3.4,'세종대로'],[2004,'w',0,'종로'],[2858,0,2.7,'한강대교'],[3560,'w',0,'여의도'],[4490,0,3.5,'잠실']];
// 홍살문: 꼴찌가 떨어지는 곳
export const GATES=[1468,2588];
const lanes=(s,u)=>{at(s,q);return clamp(u,-q.wl+.7,q.wr-.7)};
// 엽전과 도깨비불을 길을 따라 늘어놓는다. 널 뒤에는 날아가는 길을 따라 띄운다
export const layout=()=>{const R=rng(815),C=[],F=[];
  const fly=(v,h,k)=>{const vy=(v*.96*.95/3.8*.80+4.3)*k;return{vy,y:t=>{const tu=vy/15;return t<tu?h+vy*t-7.5*t*t:h+vy*vy/30-10.5*(t-tu)**2}}};
  for(const r of RAMPS){const f=fly(27,.95,r.k);for(let i=0;i<8;i++){const t=.16+i*.135,y=f.y(t);if(y>.7)C.push([r.s+27*t,r.u,y+.55])}F.push([r.s-22,r.u,.0],[r.s-15,r.u,.0])}
  const busy=(a,b)=>RAMPS.some(r=>a<r.s+40&&b>r.s-28)||(b>2300&&a<2420);
  let s=48,side=1;while(s<FINISH-90){const n=7+Math.floor(R()*4),gap=4.2,e=s+n*gap;if(busy(s,e)){s+=12;continue}at(s,q);const w=q.wr,k=Math.floor(R()*4),lo=1.1,hi=w-1.0,a=mix(lo,hi,R()),b=k===0?a:mix(lo,hi,R());
    for(let i=0;i<n;i++){const t=i/(n-1),u=k===1?mix(a,b,t*t*(3-2*t)):k===2?clamp(a+Math.sin(t*TAU)*Math.min(1.6,(hi-lo)*.4),lo,hi):a;C.push([s+i*gap,u,.75])}
    s=e+10+R()*16;if(!busy(s,s+10)&&R()<.62){at(s,q);side=-side;const u=side<0?-mix(1.3,q.wl-1.2,R()):mix(1.3,q.wr-1.2,R());for(let i=0;i<3;i++)F.push([s+i*4,u,0]);s+=22}}
  const by=(a,b)=>a[0]-b[0];return[C.sort(by),F.sort(by)]};

// ================= 불꽃: 도깨비불, 질주할 때의 꼬리, 물건 위의 빛기둥
export class Flames{
  constructor(scene,cap=260){this.cap=cap;this.p=[];const pl=new T.PlaneGeometry(2,2),g=this.g=new T.InstancedBufferGeometry();g.setAttribute('position',pl.attributes.position);g.setIndex(pl.index);const mk=(k,n)=>{const a=new T.InstancedBufferAttribute(new Float32Array(cap*n),n);a.setUsage(T.DynamicDrawUsage);g.setAttribute(k,a);return a};this.A={a:mk('aP',4),b:mk('aC',4),c:mk('aS',4)};g.instanceCount=0;
    const m=new T.ShaderMaterial({name:'flame',glslVersion:T.GLSL3,uniforms:U,transparent:true,depthWrite:false,blending:T.CustomBlending,blendEquation:T.AddEquation,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,
      // aP 자리와 크기, aC 빛깔과 세기, aS 모양(0 불꽃, 1 빛기둥, 2 둥근 빛)·씨앗·세로 늘임·기울기
      vertexShader:`attribute vec4 aP,aC,aS;out vec2 q;out vec4 c;flat out vec4 k;void main(){q=position.xy;c=aC;k=aS;vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),u=aS.x>1.5?vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]):vec3(0.,1.,0.);vec3 P=aP.xyz+r*(position.x*aP.w+aS.w*(position.y+1.)*aP.w)+u*(aS.x>1.5?position.y:position.y+.82)*aP.w*aS.z;vec4 e=viewMatrix*vec4(P,1.);c.a*=aS.x>.5?1.:smoothstep(1.6,4.2,-e.z);gl_Position=projectionMatrix*e;}`,
      fragmentShader:COMMON+`in vec2 q;in vec4 c;flat in vec4 k;out vec4 o;void main(){vec3 col;
        if(k.x>1.5){float d=length(q);float a=exp(-d*d*4.5)*smoothstep(1.,.6,d);col=c.rgb*a;}
        else if(k.x>.5){float y=q.y*.5+.5;float a=exp(-sq(q.x*2.6))*pow(1.-y,1.6)*smoothstep(1.,.7,abs(q.x));a*=.75+.25*sin(y*22.-uTime*7.+k.y*9.);col=c.rgb*a;}
        else{float y=q.y*.5+.5,t=uTime*1.9+k.y*17.;float n=fb2(vec2(q.x*1.5+k.y*31.,y*1.9-t))-.5,n2=fb2(vec2(q.x*3.1-k.y*13.,y*3.4-t*1.7))-.5;float x=q.x+(n*1.15+n2*.5)*(.15+y);float w=.60*smoothstep(-.02,.20,y)*pow(max(1.-y,0.),.62)+.02;float d=abs(x)/w;float a=smoothstep(1.,.25,d+max(0.,n2)*.9)*smoothstep(1.,.72,y);float h=smoothstep(.75,.0,d)*smoothstep(.70,.05,y);
          col=c.rgb*a*(1.05+.9*h)+mix(c.rgb,vec3(1.),.72)*h*h*1.1;}
        col*=c.a;if(max(col.r,max(col.g,col.b))<.004)discard;o=vec4(col*mix(1.35,1.,uNight),1.);}`});
    const M=this.M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=11;scene.add(M);this.n=0}
  begin(){this.n=0}
  put(x,y,z,r,c,a=1,kind=0,seed=0,tall=1.7,lean=0){if(this.n>=this.cap)return;const i=this.n++*4;this.A.a.array.set([x,y,z,r],i);this.A.b.array.set([c[0],c[1],c[2],a],i);this.A.c.array.set([kind,seed,tall,lean],i)}
  // 흩날리는 불꽃 한 점
  spawn(p,v,o={}){if(this.p.length>150)this.p.shift();this.p.push({x:p.x,y:p.y,z:p.z,vx:v.x,vy:v.y,vz:v.z,t:0,l:o.l||.4,r:o.r||.3,c:o.c||[.1,.45,1],a:o.a||1,k:o.k||0,n:Math.random(),h:o.h||1.7})}
  update(dt){for(let i=this.p.length-1;i>=0;i--){const e=this.p[i];e.t+=dt;if(e.t>e.l){this.p.splice(i,1);continue}const f=Math.exp(-dt*2.2);e.vx*=f;e.vz*=f;e.x+=e.vx*dt;e.y+=e.vy*dt;e.z+=e.vz*dt}for(const e of this.p){const t=e.t/e.l;this.put(e.x,e.y,e.z,e.r*(1-.55*t),e.c,e.a*(1-t),e.k,e.n,e.h)}}
  end(){this.g.instanceCount=this.n;this.M.visible=this.n>0;for(const a of Object.values(this.A)){a.clearUpdateRanges();a.addUpdateRange(0,this.n*4);a.needsUpdate=true}}
}

export const BLUE=[.10,.42,1.0],GLOW={b:[1,.58,.10],h:[.25,.85,1],m:[.95,.85,.55]};
export const IT={b:'도깨비방망이',h:'도깨비감투',m:'메밀묵'};
const REACH=150;
export class Things{
  constructor(scene,sh,W,haechi){this.scene=scene;this.W=W;const mat=this.mat=worldMat({double:true,dyn:1});[this.C,this.F]=layout();this.on=()=>{};
    const I=(g,cap,shadow=1)=>{const e=inst(g,mat,cap);scene.add(e.m);if(shadow)sh.add(e.m,[0,1],DEPTH);return e};
    this.k={coin:I(coin(),130,0),ramp:I(ramp(),8),lid:I(lid(),8),b:I(club(),4),h:I(hat(),4),m:I(jelly(),4),r0:I(relic(0),2),r1:I(relic(1),2),r2:I(relic(2),2)};
    if(haechi){const g=haechi.clone(),c=g.attributes.aCol.array.slice(),d=g.attributes.aDat.array.slice(),gold=lin('#f0b43a').map(Math.sqrt);for(let i=0;i<c.length;i+=4){const l=(c[i]+c[i+1]+c[i+2])/765;for(let j=0;j<3;j++)c[i+j]=Math.min(255,gold[j]*255*(.45+.75*l));d[i]=51;d[i+1]=54;d[i+2]=0}g.setAttribute('aCol',new T.BufferAttribute(c,4,true));g.setAttribute('aDat',new T.BufferAttribute(d,4,false));g.computeBoundingBox();const b=g.boundingBox;this.hs=1.15/(b.max.y-b.min.y);this.hy=b.min.y;this.k.hae=I(g,2)}
    // 홍살문
    this.G=GATES.map((s,i)=>{at(s,q);const w=Math.max(q.wl,q.wr),m=new T.Mesh(gate(w),worldMat({double:true})),M=onRoad(new T.Matrix4(),s,0,-1),a=s<2452?1:2;m.matrixAutoUpdate=false;at(s,q);const h=Math.atan2(-q.fx,-q.fz);m.matrix.makeRotationY(h).setPosition(M.elements[12],M.elements[13],M.elements[14]);m.matrixWorldNeedsUpdate=true;sh.add(m,[0,1,2]);W.groups[a].add(m);const W2=w+.7;return{s,m,tips:[-W2,W2].map(u=>V(...place(s,u,8.1)))}});
    this.reset(0)}
  // 다시 놓기. found 는 이미 찾은 해치
  reset(s0=0,found=[]){this.cg=new Uint8Array(this.C.length);this.fg=new Uint8Array(this.F.length);this.ig=ITEMS.map(()=>0);this.hg=HAECHI.map((_,i)=>found.includes(i)?2:0);this.lids=[];this.fl=[];this.rel=[];this.t=0;this.run=0;this.runT=0;this.ci=this.fi=0}
  drop(s,u,k){this.lids.push({s,u,hit:0,t:0,sp:18+Math.random()*8});if(this.lids.length>8)this.lids.shift()}
  relic(k,s,u){this.rel.push({k,s,u,a:Math.random()*TAU})}
  // 차가 흩어진 자리에서 엽전이 솟았다가 주인에게 날아간다
  burst(p,v,n=12){for(let i=0;i<n;i++)this.fl.push({x:p.x+(Math.random()-.5)*2,y:p.y+.6+Math.random(),z:p.z+(Math.random()-.5)*2,vx:v.x*(.75+Math.random()*.4)+(Math.random()-.5)*9,vy:5+Math.random()*7,vz:v.z*(.75+Math.random()*.4)+(Math.random()-.5)*9,t:0,w:.35+Math.random()*.35,r:Math.random()*6})}
  // m 이 줍는다
  collect(m,dt){const v=m.v,s=m.s,u=m.u,y=m.y+.75,hit=(e,h,du,dy)=>Math.abs(e[1]-u)<du&&Math.abs(h-y)<dy;this.runT-=dt;if(this.runT<=0)this.run=0;if(m.down>0||m.done)return;const a=s-.9,b=s+.9+v*dt;
    while(this.ci<this.C.length&&this.C[this.ci][0]<s-40)this.ci++;for(let i=this.ci;i<this.C.length&&this.C[i][0]<b;i++)if(!this.cg[i]&&this.C[i][0]>a&&hit(this.C[i],this.C[i][2],1.15,1.35)){this.cg[i]=1;this.run++;this.runT=1.6;this.on('coin',this.run)}
    while(this.fi<this.F.length&&this.F[this.fi][0]<s-40)this.fi++;for(let i=this.fi;i<this.F.length&&this.F[i][0]<b;i++)if(!this.fg[i]&&this.F[i][0]>a&&hit(this.F[i],.75,1.2,1.5)){this.fg[i]=1;this.on('fire',this.F[i])}
    ITEMS.forEach((e,i)=>{if(!this.ig[i]&&e[0]>a&&e[0]<b&&hit(e,.9,1.25,1.7)){this.ig[i]=1;this.on('item',e[2])}});
    HAECHI.forEach((e,i)=>{if(this.hg[i]===0&&e[0]>a-.4&&e[0]<b+.4){const eu=e[1]==='w'?-(at(e[0],q).wl-.75):e[1];if(Math.abs(eu-u)<1.35&&Math.abs(e[2]+.6-(y-.1))<1.6){this.hg[i]=1;this.on('haechi',i)}}})}
  back(s){this.ci=this.fi=0}
  // 그리기. fl 은 불꽃 묶음
  draw(dt,s,cam,act,fl,me){this.t+=dt;const t=this.t,k=this.k,M=this.M0=this.M0||new T.Matrix4(),R=this.R0=this.R0||new T.Matrix4(),S=V();for(const e of Object.values(k))e.c=0;const N=U.uNight.value;
    const put=(e,m,tint=[1,1,1],em=0)=>{if(!e||e.c>=e.cap)return;const i=e.c++;m.toArray(e.m.instanceMatrix.array,i*16);e.a.array.set([tint[0],tint[1],tint[2],em],i*4);const n=N*.16;e.n.array.set([n,n*.8,n*.6],i*3)},ok=a=>a>s-9&&a<s+REACH&&(a<2452?1:2)===act;
    const p=[0,0,0];
    for(let i=this.ci;i<this.C.length&&this.C[i][0]<s+REACH;i++){const e=this.C[i];if(this.cg[i]||!ok(e[0]))continue;place(e[0],e[1],e[2]+Math.sin(t*2.4+e[0]*.5)*.05,p);M.makeRotationY(t*3.1-e[0]*.22).setPosition(p[0],p[1],p[2]);put(k.coin,M)}
    // 흩어진 엽전
    for(let i=this.fl.length-1;i>=0;i--){const e=this.fl[i];e.t+=dt;if(e.t<e.w){e.vy-=16*dt;e.x+=e.vx*dt;e.y+=e.vy*dt;e.z+=e.vz*dt}else if(me.pos){const h=1-Math.exp(-dt*(5+(e.t-e.w)*26));e.x+=(me.pos.x-e.x)*h;e.y+=(me.pos.y+.8-e.y)*h;e.z+=(me.pos.z-e.z)*h;if(Math.hypot(e.x-me.pos.x,e.z-me.pos.z)<.7||e.t>2.6){this.fl.splice(i,1);this.run++;this.runT=1.6;this.on('coin',this.run,1);continue}}M.makeRotationY(t*13+e.r).setPosition(e.x,e.y,e.z);put(k.coin,M)}
    for(const r of RAMPS)if(ok(r.s)){onRoad(M,r.s,r.u,-1);put(k.ramp,M)}
    for(const l of this.lids){l.t+=dt;if(!ok(l.s))continue;const h=Math.max(0,.9-l.t*2.6)+(l.hit===1?Math.min(3,l.t2=(l.t2||0)+dt*5):0);onRoad(M,l.s,l.u,-1,h).multiply(R.makeRotationY(l.t*l.sp*Math.exp(-l.t*.5)));if(l.hit===1){M.multiply(R.makeRotationX((l.t2||0)*3));if(l.t2>2.8)continue}put(k.lid,M)}
    for(const e of this.rel)if(ok(e.s)){onRoad(M,e.s,e.u,-1).multiply(R.makeRotationY(e.a));put(k['r'+e.k],M)}
    ITEMS.forEach((e,i)=>{if(this.ig[i]||!ok(e[0]))return;place(e[0],e[1],.95+Math.sin(t*2.1+i)*.10,p);M.makeRotationY(t*1.5+i).scale(S.setScalar(1.18)).setPosition(p[0],p[1],p[2]);put(k[e[2]],M);const c=GLOW[e[2]];fl.put(p[0],p[1]-.75,p[2],.62,c,.55,1,i*.1,5.2);fl.put(p[0],p[1],p[2],1.15,c,.34,2,i*.3,1)});
    HAECHI.forEach((e,i)=>{if(this.hg[i]||!ok(e[0])||!k.hae)return;const u=e[1]==='w'?-(at(e[0],q).wl-.75):e[1];place(e[0],u,e[2]+.12+Math.sin(t*1.8)*.05,p);const sc=this.hs;M.makeRotationY(t*.9+i).scale(S.setScalar(sc)).setPosition(p[0],p[1]-this.hy*sc,p[2]);put(k.hae,M);fl.put(p[0],p[1]+.55,p[2],1.5,[1,.72,.20],.42,2,0,1);fl.put(p[0],p[1]-.05,p[2],.55,[1,.72,.20],.5,1,.4,6)});
    for(let i=this.fi;i<this.F.length&&this.F[i][0]<s+REACH-20;i++){const e=this.F[i];if(this.fg[i]||!ok(e[0]))continue;place(e[0],e[1],.20,p);fl.put(p[0],p[1],p[2],.44,BLUE,1.05,0,(e[0]*.37)%1,1.75);fl.put(p[0],p[1]+.35,p[2],1.0,BLUE,.20,2,0,1)}
    for(const g of this.G)if(ok(g.s)||(g.s-s<320&&g.s>s&&(g.s<2452?1:2)===act))for(const v of g.tips)fl.put(v.x,v.y,v.z,1.0,[1,.42,.08],1.0,0,v.x*.01%1,1.9);
    for(const e of Object.values(k)){const m=e.m;m.count=e.c;m.visible=e.c>0;if(e.c){m.instanceMatrix.clearUpdateRanges();m.instanceMatrix.addUpdateRange(0,e.c*16);m.instanceMatrix.needsUpdate=true;e.a.clearUpdateRanges();e.a.addUpdateRange(0,e.c*4);e.a.needsUpdate=true;e.n.clearUpdateRanges();e.n.addUpdateRange(0,e.c*3);e.n.needsUpdate=true}}}
}
