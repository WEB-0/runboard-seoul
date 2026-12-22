// 차들: 같은 방향과 마주 오는 방향. 앞차와 거리를 지키며 차로를 따라가고, 가까운 차만 자세한 모양으로 그린다
import {T,U,worldMat,DEPTH} from './engine.js';
import {at,place,clamp,mix,sst,LEN,FINISH,zoneAt} from './route.js';
import {lin,rng} from './batch.js';
import {laneW} from './road.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
export const KINDS=['taxi','sedan','suv','bus','truck','scooter'];
// 구역마다: 같은 방향 차 사이 평균 거리, 마주 오는 차 사이, 빠르기(m/s), 차종의 비율
const MIX={namsan:[170,120,12,{taxi:3,sedan:5,suv:3,bus:1,scooter:1}],huam:[130,90,12,{taxi:2,sedan:4,suv:3,truck:2,scooter:2}],sungnye:[56,46,12.5,{taxi:4,sedan:5,suv:3,bus:2,truck:1,scooter:1}],sejong:[30,24,14,{taxi:5,sedan:6,suv:4,bus:3,truck:1,scooter:1}],gwanghwamun:[42,34,12,{taxi:4,sedan:5,suv:3,bus:2}],yulgok:[46,38,12.5,{taxi:4,sedan:5,suv:3,bus:2,scooter:1}],jongno:[40,30,12.5,{taxi:6,sedan:4,suv:3,bus:3,truck:1,scooter:2}],tunnel:[120,60,15,{taxi:3,sedan:5,suv:3,truck:1}],river:[38,32,16.5,{taxi:4,sedan:6,suv:4,bus:2,truck:1}],yeouido:[125,80,13,{taxi:3,sedan:5,suv:3,scooter:1}],towers:[40,34,14.5,{taxi:5,sedan:6,suv:4,bus:2}],jamsil:[56,46,14.5,{taxi:4,sedan:6,suv:4,bus:2,truck:1}]};
const PAINT=['#e9ebec','#e9ebec','#dfe2e4','#a9adb0','#6d7276','#15171a','#15171a','#1c2f55','#6b1a1c','#2f4a43','#8c7a5c'].map(lin),TRK=['#2b4f9a','#e4e6e6','#e4e6e6'].map(lin),SCO=['#c02a20','#e8e8e4','#1a1c20','#2d7f86'].map(lin);
export const inst=(g,mat,cap)=>{const G=g.clone(),m=new T.InstancedMesh(G,mat,cap);m.frustumCulled=false;m.count=0;m.instanceMatrix.setUsage(T.DynamicDrawUsage);const a=new T.InstancedBufferAttribute(new Float32Array(cap*4),4),n=new T.InstancedBufferAttribute(new Float32Array(cap*3),3);a.setUsage(T.DynamicDrawUsage);n.setUsage(T.DynamicDrawUsage);G.setAttribute('aIns',a);G.setAttribute('aInsN',n);return{m,a,n,cap,c:0}};
// 길 위의 자리와 방향 -> 행렬. dir 이 -1 이면 거슬러 온다
const f=V(),r=V(),up=V(),lf=V(),tmp={},o=[0,0,0];
export const onRoad=(M,s,u,dir=1,h=0,yaw=0)=>{at(s,tmp);place(s,u,h-.018*Math.abs(u),o);f.set(tmp.fx,-tmp.g,tmp.fz).normalize();r.set(tmp.rx,-tmp.b+(u>0?-.018:.018),tmp.rz).normalize();up.crossVectors(r,f).normalize();if(yaw){f.addScaledVector(r,Math.tan(yaw)).normalize()}f.multiplyScalar(dir);lf.crossVectors(up,f).normalize();return M.makeBasis(lf,up,f).setPosition(o[0],o[1],o[2])};
export class Traffic{
  constructor(M,scene,sh,L,dec){this.L=L;this.dec=dec;this.cars=[];this.r=rng(5);this.k={};this.n=0;const mat=this.mat=worldMat({double:true});
    for(const k of KINDS){const m=M[k];if(!m)continue;const e={size:m.meta.size,r:m.meta.r||.3,wheels:(m.meta.wheels||[]).map(w=>[w[0],w[2],-w[1]]),body:inst(m.parts.body,mat,8),lod:inst(m.parts.lod,mat,22)};if(m.parts.wheel&&e.wheels.length)e.wheel=inst(m.parts.wheel,mat,32);this.k[k]=e;for(const q of[e.body,e.lod,e.wheel])if(q){scene.add(q.m);sh.add(q.m,q===e.lod?[1]:[0,1],DEPTH)}}}
  room(s,a=-12,b=60,dir=0){for(let i=this.cars.length-1;i>=0;i--){const c=this.cars[i],d=c.s-s;if(dir&&c.dir!==dir)continue;if(d>a&&d<(c.dir>0?b:b*.7))this.cars.splice(i,1)}}
  clear(){this.cars.length=0;this.first=1}
  pick(w){let t=0;for(const k in w)if(this.k[k])t+=w[k];let q=this.r()*t;for(const k in w){if(!this.k[k])continue;q-=w[k];if(q<=0)return k}return'sedan'}
  lane(s,dir,i){at(s,tmp);const w=dir>0?tmp.wr:tmp.wl,lw=laneW(zoneAt(clamp(s,0,LEN)).name),n=Math.max(1,Math.floor((w-.35)/lw+.25));i=Math.min(i,n-1);const wide=Math.min(lw,(w-.3)/n);return[dir*(n===1?Math.min(w*.47,2.0):(i+.5)*wide+.12),n]}
  add(s,dir){const z=zoneAt(clamp(s,0,LEN)).name,M=MIX[z],k=this.pick(M[3]),R=this.r,n=this.lane(s,dir,9)[1];let i=Math.floor(R()*n);if(k==='bus'||k==='truck')i=n-1;const sz=this.k[k].size;for(const c of this.cars)if(c.dir===dir&&c.i===i&&Math.abs(c.s-s)<(c.l+sz[1])/2+9)return null;
    const u=this.lane(s,dir,i)[0],tint=k==='truck'?R.pick(TRK):k==='scooter'?R.pick(SCO):k==='sedan'||k==='suv'?R.pick(PAINT):[1,1,1],c={k,s,u,i,dir,l:sz[1],w:Math.min(sz[0],2.55),h:sz[2],v:0,vf:R.r(.88,1.14)*(k==='scooter'?1.15:k==='bus'?.92:1),tint,brake:0,spin:0,off:k==='scooter'?R.r(-.7,.7):R.r(-.14,.14),lit:[0,0,0],seen:0,id:++this.n};c.v=M[2]*c.vf;this.cars.push(c);return c}
  // p: 달리는 이의 s, v
  update(dt,p,act,cam,o={}){const R=this.r,C=this.cars,far=o.far||340,end=FINISH-330;
    for(let i=C.length-1;i>=0;i--){const c=C[i],d=c.s-p.s;if(c.dead||d<-70||d>far+60||c.s<-60||(c.dir<0&&c.s>LEN+40))C.splice(i,1)}
    // 빈 곳 채우기
    if(!o.off)for(const dir of[1,-1]){const q=dir>0?0:1;if(this.first){for(let s=p.s+(dir>0?46:60);s<p.s+far;){const g=MIX[zoneAt(clamp(s,0,LEN)).name][q];if(s>12&&s<end)this.add(s,dir);s+=g*R.r(.45,1.6)}}
      else{let mx=-1e9;for(const c of C)if(c.dir===dir)mx=Math.max(mx,c.s);const s=p.s+far+R.r(0,30),g=MIX[zoneAt(clamp(s,0,LEN)).name][q];if(mx<s-g*R.r(.7,1.5)&&s<end)this.add(s,dir)}}
    this.first=0;
    // 달리기
    for(const c of C){const z=MIX[zoneAt(clamp(c.s,0,LEN)).name],k=at(clamp(c.s+c.dir*14,0,LEN),tmp).k;let vt=z[2]*c.vf*(1-Math.min(.38,Math.abs(k)*13));let gap=1e9,lead=null;for(const e of C)if(e!==c&&e.dir===c.dir&&Math.abs(e.u-c.u)<1.7){const d=(e.s-c.s)*c.dir;if(d>0&&d<gap){gap=d;lead=e}}
      if(lead){gap-=(lead.l+c.l)/2;const safe=4+c.v*1.1;if(gap<safe)vt=Math.min(vt,Math.max(0,lead.v*(gap/safe)))}
      if(o.block)for(const b of o.block){const d=(b.s-c.s)*c.dir;if(d>0&&d<c.l/2+26&&Math.abs(b.u-c.u)<c.w/2+.55)vt=Math.min(vt,Math.max(0,b.v*.8+(d-c.l/2-5)*.35))}
      if(c.dir>0&&c.s>end)vt=Math.min(vt,Math.max(0,(end+190+(c.id%6)*14-c.s)*.35));
      const a=clamp((vt-c.v)*1.4,-6.5,1.9);c.brake=mix(c.brake,a<-.7||c.v<.4?1:0,1-Math.exp(-dt*9));c.v=Math.max(0,c.v+a*dt);let[ut]=this.lane(c.s+c.dir*4,c.dir,c.i);if(c.dir>0&&c.s>end-40)ut=mix(ut,at(clamp(c.s,0,LEN),tmp).wr-1.2,sst(end-40,end+40,c.s));{const P=at(clamp(c.s,0,LEN),tmp),lone=Math.abs(this.lane(c.s,c.dir,0)[1])===1;let y=0;for(const b of o.block||[]){const d=(c.s-b.s)*c.dir;y=Math.max(y,c.dir>0?sst(62,30,d)*sst(-14,-4,d):sst(70,40,-d)*sst(-12,-4,-d)*sst(-1.6,.2,b.u))}c.yl=mix(c.yl||0,y,1-Math.exp(-dt*2));if(lone&&c.yl>.01){const e=c.dir>0?P.wr-c.w/2-.30:-(P.wl-c.w/2-.30);ut=mix(ut,e,c.yl*.92)}}
      const du=clamp((ut+c.off*(1-(c.yl||0))-c.u)*1.3,-1.9,1.9);c.vu=du;c.u+=du*dt;c.yaw=mix(c.yaw||0,clamp(c.v>1?du/c.v:0,-.2,.2)*c.dir,1-Math.exp(-dt*4));c.s+=c.dir*c.v*dt/(1-c.u*at(clamp(c.s,0,LEN),tmp).k);c.spin+=c.v*dt/this.k[c.k].r}
    // 그리기
    for(const k in this.k){const e=this.k[k];e.body.c=e.lod.c=0;if(e.wheel)e.wheel.c=0}const M=this.M0=this.M0||new T.Matrix4(),W=this.M1=this.M1||new T.Matrix4(),X=this.M2=this.M2||new T.Matrix4(),N=U.uNight.value;this.f=(this.f||0)+1;
    const put=(e,m,c)=>{if(e.c>=e.cap)return false;const i=e.c++;m.toArray(e.m.instanceMatrix.array,i*16);const a=e.a.array,n=e.n.array;a[i*4]=c.tint[0];a[i*4+1]=c.tint[1];a[i*4+2]=c.tint[2];a[i*4+3]=c.brake;n[i*3]=c.lit[0];n[i*3+1]=c.lit[1];n[i*3+2]=c.lit[2];return true};
    C.sort((a,b)=>Math.abs(a.s-p.s)-Math.abs(b.s-p.s));for(const c of C){onRoad(M,c.s,c.u,c.dir,0,(c.yaw||0)*c.dir);const x=M.elements[12],y=M.elements[13],z=M.elements[14];c.x=x;c.y=y;c.z=z;const d=Math.hypot(x-cam.x,z-cam.z),e=this.k[c.k];if(N>.02&&(!c.seen||(this.f+c.id)%7===0)){const q=[0,0,0];this.L.at(x,y+c.h,z,0,1,0,q);const a=[0,0,0];this.L.at(x+tmp.rx*c.w*.6,y+1,z+tmp.rz*c.w*.6,tmp.rx,.1,tmp.rz,a);const b=[0,0,0];this.L.at(x-tmp.rx*c.w*.6,y+1,z-tmp.rz*c.w*.6,-tmp.rx,.1,-tmp.rz,b);for(let i=0;i<3;i++){const t=Math.min(4,q[i]*.55+(a[i]+b[i])*.42);c.lit[i]=c.seen?mix(c.lit[i],t,.5):t}c.seen=1}
      if(d<44&&put(e.body,M,c)){if(e.wheel)for(const w of e.wheels){W.makeRotationX(c.spin*(w[0]<0?-1:1));X.makeRotationY(w[0]<0?Math.PI:0).setPosition(w[0],w[1],w[2]).multiply(W);W.multiplyMatrices(M,X);put(e.wheel,W,c)}}else put(e.lod,M,c);
      if(d<120)this.dec.blob(M,c.w*.62,c.l*.56,.62);if(N>.05&&d<190)this.dec.beam(M,c.l/2,c.k==='scooter'?.6:1,c.k==='bus'||c.k==='truck'?1.1:1)}
    for(const k in this.k){const e=this.k[k];for(const q of[e.body,e.lod,e.wheel])if(q){q.m.count=q.c;q.m.visible=q.c>0;if(q.c){q.m.instanceMatrix.clearUpdateRanges();q.m.instanceMatrix.addUpdateRange(0,q.c*16);q.m.instanceMatrix.needsUpdate=true;q.a.clearUpdateRanges();q.a.addUpdateRange(0,q.c*4);q.a.needsUpdate=true;q.n.clearUpdateRanges();q.n.addUpdateRange(0,q.c*3);q.n.needsUpdate=true}}}}
}
