import {en,tr as translate,language,ordinal} from './lang.js';
// 런보드 서울의 뼈대: 불러오기, 첫 화면의 시연, 도깨비 셋과의 경주, 홍살문 탈락, 결승. 카메라와 빛도 여기서 옮긴다
import {T,U,setSky,skyMesh,Shadows,Post} from './engine.js';
import * as R from './route.js';
import {buildRoad} from './road.js';
import {loadSky,loadSurfaces,model,count,progress} from './assets.js';
import {build,SWAP} from './world.js';
import {petals} from './nature.js';
import {Rider,GOBLINS,BOARDS} from './rider.js';
import {Things,Flames,RAMPS,GATES,HAECHI,IT} from './things.js';
import {Traffic,KINDS} from './traffic.js';
import {Decals,Skids,Puffs,Fireworks} from './fx.js';
import {Skater,groundAt} from './ride.js';
import {Sound} from './audio.js';
import {UI,Input,STOPS,PLACES,mmss,won} from './ui.js';
const {clamp,mix,sst,at,place,nearest,zoneAt,LEN,FINISH}=R,$=i=>document.getElementById(i),Q=new URLSearchParams(location.search),cv=$('c');
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),ease=(dt,k)=>1-Math.exp(-dt*k),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a)),D=Math.PI/180;
const ui=new UI(),snd=new Sound(),coarse=matchMedia('(pointer:coarse)').matches;
const fail=t=>{$('load').hidden=false;$('load').classList.remove('off');ui.load(0,t)};

// ---------- 화면 준비
let r;try{r=new T.WebGLRenderer({canvas:cv,antialias:false,powerPreference:'high-performance'})}catch(e){fail(en?'WebGL unavailable. Try a recent Chrome or Safari.':'이 브라우저에서는 3차원 화면을 열 수 없습니다. 크롬이나 사파리 최신판으로 열어 주세요.');throw e}
r.outputColorSpace=T.LinearSRGBColorSpace;r.toneMapping=T.NoToneMapping;r.info.autoReset=false;
cv.addEventListener('webglcontextlost',e=>{e.preventDefault();fail(en?'Graphics connection lost. Please reload.':'그래픽 연결이 끊겼습니다. 새로 고침해 주세요.')});
const scene=new T.Scene(),cam=new T.PerspectiveCamera(66,1,.08,14000),post=new Post(r),sh=new Shadows(r),F=post.fin.uniforms;
// 기기 성능에 맞춰 그리는 크기를 스스로 고른다
const RES={k:1,n:0,buf:[],bad:9,wait:0};
const resize=()=>{const w=innerWidth,h=innerHeight;let d=Math.min(devicePixelRatio||1,1.5)*RES.k;if(+Q.get('dpr'))d=+Q.get('dpr');const cap=coarse?1.5e6:2.7e6,px=w*h*d*d;if(px>cap)d*=Math.sqrt(cap/px);const a=Math.max(2,Math.round(w*d)),b=Math.max(2,Math.round(h*d));cam.aspect=w/h;cam.updateProjectionMatrix();if(a===RES.w&&b===RES.h)return;RES.w=a;RES.h=b;r.setPixelRatio(1);r.setSize(a,b,false);post.size(a,b,coarse?2:4)};
const adapt=dt=>{if(+Q.get('dpr'))return;RES.buf.push(dt);if(RES.buf.length<48)return;const m=RES.buf.sort((a,b)=>a-b)[24];RES.buf=[];RES.wait--;if(m>.0212&&RES.k>.46){RES.bad=RES.k;RES.k=Math.max(.45,RES.k*(m>.03?.78:.88));RES.wait=9;resize()}else if(m<.0172&&RES.k<1&&RES.wait<=0){const k=Math.min(1,RES.k*1.12);if(k<RES.bad*.97||m<.0105){RES.k=k;RES.wait=6;resize()}else RES.wait=40}};
addEventListener('resize',resize);resize();

// ---------- 거리마다 달라지는 것: 하늘, 꽃잎, 거리의 소리, 음악의 악기
const KS=[[0,.1],[600,.42],[960,.62],[1100,.70],[1500,1.28],[1822,1.95],[2300,2.6],[2560,2.8],[3050,3.1],[3800,3.55],[4070,3.8],[4844,4]];
const table=(K,s)=>{let i=0;while(i<K.length-2&&s>K[i+1][0])i++;const a=K[i],b=K[i+1];return mix(a[1],b[1],clamp((s-a[0])/(b[0]-a[0]),0,1))};
const PET={namsan:.55,huam:.30,sungnye:.10,sejong:.10,gwanghwamun:.20,yulgok:.40,jongno:.02,tunnel:0,river:.04,yeouido:1,towers:.12,jamsil:.45};
const CITY={namsan:.05,huam:.15,sungnye:.35,sejong:.5,gwanghwamun:.45,yulgok:.3,jongno:.75,tunnel:.1,river:.25,yeouido:.25,towers:.5,jamsil:.5};
const MU=(gy,pad,bass,drum,mel,kk,lp=9500)=>({gy,pad,bass,drum,mel,kk,lp});
const MUS={title:MU(.8,.9,.4,0,0,0,5200),namsan:MU(.9,.3,.75,.75,0,0),huam:MU(.9,.3,.8,.85,0,0),sungnye:MU(.9,.2,.85,.95,.5,0),sejong:MU(.8,.2,.9,1,.95,.35),gwanghwamun:MU(.9,.2,.85,1,.9,.3),yulgok:MU(1,.4,.75,.75,0,0),jongno:MU(.9,.2,.95,1,.6,.55),tunnel:MU(.6,.5,.9,.85,0,0,620),river:MU(.8,.4,.9,1,1,.3),yeouido:MU(1,.6,.75,.75,.7,0),towers:MU(.85,.2,.95,1,.5,.5),jamsil:MU(.9,.3,1,1,1,.7),end:MU(1,.9,.5,.4,.8,0)};

let W,pet,me,tr,dec,skid,puff,fw,inp,th,fl;const rv=[];   // rv 도깨비 셋. out 이면 떨어진 것이다
const alive=()=>rv.filter(q=>!q.out),NAME=q=>translate(GOBLINS[q.i].name);
const S={mode:'load',from:0,time:0,pts:0,mul:1,ch:0,slide:0,near:0,falls:0,top:0,seg:0,fade:0,cut:null,slow:0,card:0,T:0,n:0,den:0,shot:0,shotT:0,auto:Q.has('auto'),fin:0,boom:0,fire:0,hold:0,gi:0,rank:1,rc:0,ru:0,coins:0,roofs:0,turns:0,poofs:0,out:false};
const keep=(k,v)=>{try{if(v===undefined)return JSON.parse(localStorage.getItem('dokkaebi.'+k));localStorage.setItem('dokkaebi.'+k,JSON.stringify(v))}catch(e){return null}};
// 모은 엽전, 가진 판, 찾은 해치는 이 브라우저에 남는다
function loadBag(){
  const coins=keep('nyang'),owned=keep('has'),selected=keep('board'),found=keep('hae');
  const has=BOARDS.filter(b=>b.id==='pine'||(Array.isArray(owned)&&owned.includes(b.id))).map(b=>b.id);
  const hae=Array.isArray(found)?[...new Set(found.filter(i=>Number.isInteger(i)&&i>=0&&i<HAECHI.length))]:[];
  return {nyang:Number.isSafeInteger(coins)&&coins>=0?coins:0,has,board:has.includes(selected)?selected:'pine',hae};
}
const bag=loadBag(),B0=()=>BOARDS.find(b=>b.id===bag.board)||BOARDS[0];let sel=bag.board;
const shop=()=>ui.shop(BOARDS,{nyang:bag.nyang,has:bag.has,sel,hae:bag.hae.length});
// 화면을 잠깐 어둡게 했다가 바꾼다
const cut=(fn,t=.2)=>{S.cut=fn;S.ft=t};

// ---------- 카메라
const C={h:0,k:0,p:V(),a:V(),r:0,f:64,d:0,view:0,new:1,shake:0,intro:0,s:0,dn:0,y:0},VIEWS=[[2.95,1.30,1.16],[4.9,1.95,1.5],[2.3,.62,.92]],q={},q3={};
const UP=V(0,1,0);const wob=(t,s)=>Math.sin(t*1.31+s)*.5+Math.sin(t*2.17+s*2.3)*.3+Math.sin(t*3.71+s*1.7)*.2;
const fov=f=>Math.min(96,Math.max(f,2*Math.atan(Math.tan(25*D)/cam.aspect)/D));
const aim=(p,a,f,roll=0,pan=0,tilt=0)=>{cam.position.copy(p);cam.up.set(0,1,0);cam.lookAt(a);if(pan)cam.rotateOnWorldAxis(UP,pan);if(tilt)cam.rotateX(-tilt);if(roll)cam.rotateZ(roll);f=fov(f);if(Math.abs(cam.fov-f)>.004){cam.fov=f;cam.updateProjectionMatrix()}cam.updateMatrixWorld()};
// 카메라를 길 안쪽, 바닥 위에 둔다
const inside=(p,s,pad=.25)=>{const n=nearest(p.x,p.z,s,26);at(clamp(n.s,-70,LEN+130),q3);const tun=n.s>2334&&n.s<2566?-.15:pad,u=clamp(n.u,-q3.wl-tun,q3.wr+tun);C.s=n.s;if(u!==n.u){p.x+=q3.rx*(u-n.u);p.z+=q3.rz*(u-n.u)}const y=q3.y-u*q3.b-.018*Math.abs(u);if(p.y<y+.32)p.y=y+.32;return p};
const motionPreference=matchMedia('(prefers-reduced-motion: reduce)');
const chase=dt=>{
  const steady=motionPreference.matches;
  const m=me,p=m.p,v=m.v,sk=m.slide,vw=VIEWS[C.view],E=k=>C.new?1:ease(dt,k),t=S.T;C.shake=steady?0:C.shake*Math.exp(-dt*4.2);
  if(m.down>0&&m.r.rag){const g=m.r.rag,c=V().copy(g.p[0]).add(g.o);c.y+=.22;C.a.lerp(c,E(11));const w=C.a.clone().add(V(-Math.sin(C.h)*3.5,1.25,Math.cos(C.h)*3.5));C.p.lerp(inside(w,m.cs??m.s),E(6.5));aim(C.p,C.a,56,C.r*=.95);C.dn=1;return}
  const hd=p.h+m.th*.62,rush=m.boost>0?1:0,big=m.fly&&m.big?1:0;C.y+=(m.y*.62-C.y)*E(m.y*.62>C.y?8:6);C.h=C.new?hd:C.h+wrap(hd-C.h)*E(6.6);at(clamp(m.s+7+v*.75,0,LEN+130),q);C.k+=(clamp(wrap(q.h-p.h),-.8,.8)*.46-C.k)*E(3.4);C.d+=(clamp(m.push*.25+sst(8,32,v)*.6-sk*.36+-rush*.55+big*.9,-.8,2.2)-C.d)*E(rush?4:2.6);C.r+=(-m.lean*.30-C.r)*E(5);C.f+=(59+21*sst(5,33,v)+sk*4+rush*13+big*5-C.f)*E(rush?5:3);
  let a=C.h+C.k*.30,d=vw[0]+C.d,y=vw[1]*(1-.26*sk),ty=vw[2]*(1-.12*sk),L=4.6,yaw=0,pan=0;if(C.intro>0){C.intro=Math.max(0,C.intro-dt/3.0);const e=C.intro*C.intro*(3-2*C.intro);yaw=2.75*e;d=mix(d,4.6,e);y=mix(y,1.05,e);ty=mix(ty,1.05,e);L=mix(L,-1.5,e)}
  if(m.done&&!S.out){const e=sst(.2,5.5,S.T-S.fin);d=mix(d,4.4,e);y=mix(y,.56,e);ty=mix(ty,9.4,e);L=mix(L,14,e);C.f=mix(C.f,90,e);a+=.20*e*Math.sin((S.T-S.fin)*.16);pan=cam.aspect>1.15?.40*sst(3.6,7.2,S.T-S.fin):0}
  const g=p.g,f=V(Math.sin(a+yaw),-g*Math.cos(yaw),-Math.cos(a+yaw)),f2=V(Math.sin(C.h+C.k),-g,-Math.cos(C.h+C.k)),nz=steady?0:.012+.030*(v/28)**2+C.shake*.16+rush*.02,O=m.pos.clone();O.y=m.gy+C.y;const P=O.clone().addScaledVector(f,-d);P.y+=y+wob(t*1.9,1)*nz*.6+Math.sin(t*41)*C.shake*.02;P.x+=wob(t*1.6,4)*nz;P.z+=wob(t*1.7,9)*nz;inside(P,m.s);const A=O.addScaledVector(f2,L);A.y+=ty+C.y*.30+wob(t*2.3,7)*nz*.7;
  C.p.copy(P);C.a.copy(A);aim(P,A,C.f,C.r+(steady?0:wob(t*1.4,3)*.0035)+Math.sin(t*53)*C.shake*.012,pan);C.new=0};
// 첫 화면에서 번갈아 보여 주는 장면: [자리, 초, 찍는 법, 옆자리, 높이, 화각, 도깨비 셋의 [앞뒤, 옆자리]]
const SHOTS=[[1296,8.5,'back',-1.5,1.4,54,[[4.6,-.4],[7,3.6],[9.5,.6]]],[214,7,'front',-1.6,.72,46,[[-4.5,3.3],[-7,.2],[-10,2.6]]],[1880,8,'back',-1.2,.95,58,[[4.4,-.2],[7.5,3.6],[10,.8]]],[2716,8,'side',-3.4,1.0,50,[[-2.2,3.8],[-5,2.6],[3,4.6]]],[3190,8,'front',1.9,.74,44,[[-3.6,.2],[-6,1.6],[-8.5,-.8]]],[4392,8.5,'back',-1.3,1.0,62,[[4.6,-.2],[7.5,3.8],[10,1.0]]]];
// 글이 차지한 자리를 재서, 넓은 화면에서는 주인공을 글 오른쪽에, 세로 화면에서는 제목 위쪽에 둔다
const cine=dt=>{const[,,how,side,h,f]=SHOTS[S.shot],m=me,t=S.shotT,wide=cam.aspect>1.15,R=m.pos;let P,A,pan=0,tilt=0;at(clamp(m.s,0,LEN),q);const uu=clamp(m.u+side,-q.wl+.2,q.wr-.2);
  if(how==='back'){P=V(...place(m.s-5.6+t*.12,uu,h));A=V(...place(m.s+12,m.u*.4,1.7+h*.5))}else if(how==='front'){P=V(...place(m.s+4.3-t*.10,uu,h));A=R.clone();A.y+=.92}else{P=V(...place(m.s+1.3-t*.22,uu,h));A=R.clone();A.y+=.86}
  P.y+=wob(S.T*1.7,2)*.02;P.x+=wob(S.T*1.5,5)*.02;C.p.copy(inside(P,m.s));if(!C.new)A.y=C.a.y+(A.y-C.a.y)*ease(dt,14);C.a.copy(A);
  if(C.new||S.n%30===0){const e=[...$('title').children].filter(e=>e.offsetHeight).map(e=>e.getBoundingClientRect());if(e.length){C.tx=Math.max(...e.map(b=>b.right))/innerWidth;C.ty=e[0].top/innerHeight}}
  const ty=Math.tan(fov(f)*D/2),tx=ty*cam.aspect,yaw=v=>Math.atan2(v.x-C.p.x,v.z-C.p.z);
  if(wide){const w=how==='back'?.07:how==='front'?.10:.14,x=clamp((C.tx??.5)+w,.70,.84)+wob(S.T*.6,3)*.008;pan=wrap(yaw(R)+Math.atan((x*2-1)*tx)-yaw(A))}else tilt=Math.atan((1-2*clamp((C.ty??.45)-(how==='back'?.13:.11),.16,.42))*ty);
  aim(C.p,C.a,f,0,pan,tilt);C.new=0};

// ---------- 라이더 둘레의 가로등 열여섯 개
const lamp=new Map();const lamps=dt=>{const N=U.uNight.value;if(N<.02){U.uLampN.value=0;lamp.clear();return}if(S.n%5===0){const L=[];const seen=new Set();for(const m of[me,...rv]){const P=m.pos;if(!P||!m.r.visible||m.out)continue;const a=W.L.m.get(Math.floor(P.x/12)*4096+Math.floor(P.z/12));if(!a)continue;for(const l of a){const dx=l.x-P.x,dy=l.y-P.y-1,dz=l.z-P.z,d2=dx*dx+dy*dy+dz*dz,up=Math.max(0,dy)/Math.sqrt(d2+.01),w=(l.r+l.g+l.b)*(.05+up*up)/(d2+6)*(m===me?1:.55);if(!seen.has(l)){seen.add(l);L.push([w,l])}}}L.sort((a,b)=>b[0]-a[0]);const want=new Set(L.slice(0,14).map(e=>e[1]));for(const l of want)if(!lamp.has(l)&&lamp.size<16)lamp.set(l,{w:0,on:1});for(const[l,e]of lamp)e.on=want.has(l)?1:0}
  let i=0;const A=U.uLamp.value,B=U.uLampC.value;for(const[l,e]of lamp){e.w+=(e.on-e.w)*ease(dt,7);if(!e.on&&e.w<.02){lamp.delete(l);continue}if(i<16){A.set([l.x,l.y,l.z,e.w*N*1.5],i*4);B.set([l.r,l.g,l.b,0],i*4);i++}}U.uLampN.value=i};

// ---------- 점수: 엽전으로 센다. 배수(mul)는 재주를 이을 때마다 오르고, 끊기면 1로 돌아간다
const gain=p=>{S.pts+=p*S.mul},add=(p,t,kind='')=>{gain(p);ui.note(t,`${won(p*S.mul)}냥`,kind)},bump=()=>{S.mul=Math.min(5,S.mul+1);S.ch=5},lose=()=>{S.mul=1;S.ch=0;S.seg=0};
// 질주하는 동안에는 불이 거의 모이지 않는다
const heat=k=>{if(me.boost>0)k*=.25;const was=Math.floor(S.fire);S.fire=Math.min(3,S.fire+k*(bag.board==='dan'?1.5:1));if(Math.floor(S.fire)>was)snd.full()};
const WITH={taxi:'택시',sedan:'차',suv:'차',bus:'버스',truck:'트럭',scooter:'오토바이'},TURN=['한 바퀴','두 바퀴','세 바퀴','네 바퀴','다섯 바퀴'];
const pick=l=>l[Math.floor(Math.random()*l.length)];
// 도깨비가 하는 말
const SAY={start:['김서방, 내기 한판 하세!','잠실까지일세!','꼴찌는 국물도 없네!'],pass:['먼저 가네!','김서방, 졸았나?','길 좀 비키게!','뒤만 보게나!'],passed:['어이쿠!','거기 서게!','제법이구먼!','아니, 벌써!'],muk:['묵이다, 묵!','이 맛이지!','한 입만 더!'],lid:['이것 좀 받게!','솥뚜껑이요!'],crash:['저런, 아프겠네!','쯧쯧쯧!'],rush:['불 들어간다!','비켜라, 비켜!'],near:['다 왔네, 다 왔어!']};
const say=(q,k,ms=1700)=>{if(!q||q.out)return;q.say=pick(SAY[k]);q.sayT=ms/1000};
// 차가 펑 하고 엽전으로 바뀐다
const poofCar=(c,n=10)=>{c.dead=1;S.poofs++;const p=V(c.x,c.y,c.z);if(!c.x&&!c.z)return;for(let i=0;i<13;i++){const a=Math.random()*6.283,k=1+Math.random()*3.5;puff.smoke(V(p.x+Math.cos(a)*1.1,p.y+.3+Math.random()*1.3,p.z+Math.sin(a)*1.1),V(Math.cos(a)*k+me.fwd.x*me.v*.35,1+Math.random()*2.4,Math.sin(a)*k+me.fwd.z*me.v*.35),{a:.62,r:.55,g:1.9+Math.random(),l:.55+Math.random()*.4})}for(let i=0;i<5;i++)fl.spawn(V(p.x+(Math.random()-.5)*2,p.y+.2,p.z+(Math.random()-.5)*2),V(me.fwd.x*me.v*.5,2.5+Math.random()*2,me.fwd.z*me.v*.5),{l:.55,r:.8,c:[1,.62,.14],a:1.1});th.burst(p,me.fwd.clone().multiplyScalar(me.v),n);snd.poof()};
const events=(e,d)=>{const live=S.mode==='ride'&&!me.done;switch(e){
  case'near':if(!live)break;S.near++;add(d.opp?400:200,(en?d.opp?'Oncoming near miss':'Near miss':`${d.opp?'마주 오는 ':''}${WITH[d.c.k]} 스치기`));bump();heat(d.opp?.25:.16);snd.chime(S.mul-1);C.shake=Math.max(C.shake,.25);break;
  case'over':if(live){add(300,(en?`${translate(WITH[d.k])} jump`:`${WITH[d.k]} 뛰어넘기`));bump();heat(.14);snd.chime(S.mul-1)}break;
  case'roof':S.rc++;S.roofs++;C.shake=Math.max(C.shake,.35);snd.roof(S.rc);if(live){add(300*S.rc,S.rc>1?(en?`Roof bounce ×${S.rc}`:`지붕 딛기 ${S.rc}번째`):'지붕 딛기','hot');bump();heat(.18)}break;
  case'jump':if(S.mode!=='title')snd.jump();break;case'ramp':if(S.mode!=='title')snd.ramp();C.shake=Math.max(C.shake,.3);break;
  case'turn':if(live){S.turns++;add(200*d,TURN[Math.min(d,5)-1],'hot');bump();heat(.12);snd.turn(d)}break;
  case'land':S.rc=0;if(S.mode!=='title')snd.land(clamp(d.v/16,0,1));C.shake=Math.max(C.shake,Math.min(.8,d.v*.045));for(let i=0;i<(d.big?8:3);i++)puff.smoke(me.pos,V((Math.random()-.5)*4+me.fwd.x*me.v*.4,.5,(Math.random()-.5)*4+me.fwd.z*me.v*.4),{a:.22,r:.12,g:1.1,l:.5});break;
  case'smash':poofCar(d);if(live){add(200,(en?'Turned to gold!':`${WITH[d.k]}${d.k==='truck'?'이':'가'} 엽전으로`),'hot');S.ch=Math.max(S.ch,2)}C.shake=Math.max(C.shake,.6);break;
  case'through':if(live){gain(150);snd.chime(2)}break;
  case'lid':snd.lidhit();C.shake=1;if(live){if(me.boost>0||me.ghost>0)add(200,'솥뚜껑 날리기');else{lose();ui.note('솥뚜껑에 걸렸습니다','','bad')}}break;
  case'lidover':if(live){add(300,'솥뚜껑 넘기');bump()}break;
  case'scrape':snd.scrape(clamp(d/5,0,1));C.shake=Math.max(C.shake,Math.min(1,d*.2));sparks(d);if(live&&d>2.4&&S.mul>1&&me.boost<=0){lose();ui.note('난간에 긁혔습니다','','bad')}break;
  case'crash':if(G.log)G.log.push([me.s|0,+me.u.toFixed(1),d.v*3.6|0,d.c?d.c.k+(d.c.dir>0?'+':'-')+(d.c.v*3.6|0)+' u'+d.c.u.toFixed(1):'벽',+me.th.toFixed(2),+me.sl.toFixed(2)]);snd.crash(!!d.c);C.shake=1.4;S.slow=.4;S.rc=0;if(live){S.falls++;lose();ui.note(d.c?(en?`${translate(WITH[d.c.k])} collision`:`${WITH[d.c.k]}에 부딪혔습니다`):'난간에 부딪혔습니다','','bad',1500);const q=alive().filter(q=>Math.abs(q.s-me.s)<50)[0];say(q,'crash')}break;
  case'thud':snd.thud(d);break;case'up':tr.room(me.s);break;case'tap':if(S.T-(S.tapT||-9)>.5){snd.thud(clamp(d*.5,1.5,4));snd.scrape(.3);if(live&&S.mul>1){lose();ui.note('차에 닿았습니다','','bad')}}S.tapT=S.T;C.shake=Math.max(C.shake,.5);break;case'joint':if(S.mode!=='title')snd.joint(me.v);break}};
// 길에서 주운 것
const found=(e,d)=>{const live=S.mode==='ride'&&!me.done;if(!live)return;
  if(e==='coin'){S.coins++;gain(10);heat(.004);snd.coin(d)}else if(e==='fire'){heat(.18);snd.fire(Math.floor(S.fire*3)%6);for(let i=0;i<4;i++)fl.spawn(me.pos.clone().add(V((Math.random()-.5)*.6,.3+Math.random()*.6,(Math.random()-.5)*.6)),me.fwd.clone().multiplyScalar(me.v*.9).add(V(0,2,0)),{l:.35,r:.34,c:[.1,.42,1]})}
  else if(e==='haechi'){bag.hae=[...new Set([...bag.hae,d])];keep('hae',bag.hae);snd.haechi();add(5000,(en?`Haechi found ${bag.hae.length} / 7`:`해치를 찾았습니다 ${bag.hae.length} / 7`),'hot');S.found=(S.found||0)+1}
  else if(e==='item'){snd.item(d);if(d==='h'){me.ghost=7.5;ui.note(IT.h,'차를 그대로 지나갑니다','hot',1700)}
    else if(d==='b'){ui.note('금 나와라, 뚝딱!','','hot',1500);const L=tr.cars.filter(c=>c.s>me.s-4&&c.s<me.s+125&&!c.dead).sort((a,b)=>a.s-b.s).slice(0,12);S.zap=L.map((c,i)=>[S.T+.12+i*.075,c])}
    else{const L=alive(),q=L.filter(q=>q.s>me.s).sort((a,b)=>a.s-b.s)[0]||L.sort((a,b)=>b.s-a.s)[0];if(q){q.eat=3.8;q.boost=0;say(q,'muk',3400);ui.note('메밀묵이다!',(en?`${NAME(q)} stopped for a snack`:`${NAME(q)}가 먹느라 멈췄습니다`),'hot',1800)}}}};
const rush=()=>{if(S.mode!=='ride'||me.done||me.down>0||S.hold>0)return;if(S.fire<1){if(S.T-(S.rt||-9)>1.2&&me.boost<=0){S.rt=S.T;ui.note('도깨비불이 모자랍니다','','',700)}return}S.fire-=1;me.boost=Math.max(me.boost,0)+(bag.board==='gold'?4.2:3.0);me.v=Math.max(me.v,Math.min(34,me.v+6));C.shake=.5;snd.rush();ui.note('질주!','','hot',700)};
const wp=V();const sparks=k=>{const m=me;if(!m.r.base)return;for(let i=0;i<10+k*4;i++){wp.set((Math.random()-.5)*.2,.04,(Math.random()-.5)*.7).applyMatrix4(m.r.base);puff.spark(wp,m.fwd.clone().multiplyScalar(m.v*.7).add(V((Math.random()-.5)*3,Math.random()*2.4,(Math.random()-.5)*3)),.25+Math.random()*.3)}};
// 미끄러질 때: 바퀴 자국, 연기, 장갑에서 튀는 불티
const slideFx=(m,id,dt)=>{const sk=m.slide*(m.down>0||m.fly?0:1),b=m.r.base;if(!b)return;const on=sk>.3&&m.v>4.5,wet=U.uWet.value;for(let i=0;i<4;i++){wp.set(i%2?.105:-.105,0,i<2?.335:-.335).applyMatrix4(b);skid.add(id+i,wp,.024,on?.62*sst(.3,.8,sk)*(1-.75*wet):0);if(on&&Math.random()<dt*(20+m.v)*(.4+wet*.6)){const v=m.fwd.clone().multiplyScalar(m.v*.24).add(V((Math.random()-.5)*.9,.35+Math.random()*.5,(Math.random()-.5)*.9));puff.smoke(wp,v,{a:(wet>.5?.16:.30)*sk*sst(5,14,m.v),r:.07,g:.75+Math.random()*.5,l:.7+Math.random()*.7})}}
  if(on)for(const h of m.r.hand)if(h.y<m.pos.y+.17){if(Math.random()<dt*34)puff.spark(V(h.x,m.pos.y+.03,h.z),m.fwd.clone().multiplyScalar(m.v*.62).add(V((Math.random()-.5)*1.6,.6+Math.random()*1.7,(Math.random()-.5)*1.6)),.18+Math.random()*.22);if(Math.random()<dt*22)puff.smoke(V(h.x,m.pos.y+.03,h.z),m.fwd.clone().multiplyScalar(m.v*.3).add(V(0,.4,0)),{a:.16,r:.04,g:.4,l:.5,d:.4})}};

// ---------- 결승점의 불꽃: 탑 양옆에서 층층이 뿜는 줄기와 하늘에서 터지는 꽃불
const GOLD=[1,.42,.07],PAL=[GOLD,[1,.07,.04],[.10,.26,1],[.10,1,.20],[1,.12,.46],[1,.70,.42]];
// 롯데월드타워 옆구리까지의 거리(높이마다)
const TW=[[0,36],[120,36],[200,34.7],[280,31.9],[350,28.5],[420,24.2],[470,20.4],[515,15.6],[556,8.5]];
const rows=(kind,c,c2)=>{const L=W.lotte.position;for(let i=0;i<10;i++){const y=92+i*45,d=kind===0?i*.10:kind===1?(9-i)*.10:kind===2?Math.abs(i-4.5)*.12:0;for(const e of[-1,1]){const w=table(TW,y),up=.30+.25*Math.random();fw.jet(V(L.x+q.rx*w*e-q.fx*12,L.y+y,L.z+q.rz*w*e-q.fz*12),V(q.rx*e-q.fx*.25,up,q.rz*e-q.fz*.25).normalize(),{n:coarse?20:42,sp:125+Math.random()*45,c,c2,d,on:.5,r:1.05})}}};
const show=dt=>{const L=W.lotte.position,far=S.T-S.fin;at(LEN,q);
  S.jet=(S.jet??.25)-dt;if(S.jet<=0){const n=S.jn=(S.jn||0)+1,c=n%3===1?GOLD:PAL[Math.floor(Math.random()*PAL.length)];rows(n%4,c,PAL[5]);S.jet=far<14?2.1+Math.random()*.5:3.6+Math.random()*2;for(let i=0;i<3;i++)setTimeout(()=>{if(me.done)snd.boom(210,.30)},i*260)}
  S.boom-=dt;if(S.boom>0)return;const big=far>4.5&&far<10;S.boom=(big?.22:.55)+Math.random()*(far>20?1.3:.5);const e=Math.random()<.5?-1:1,u=e*(95+Math.random()*175),h=170+Math.random()*260,z=-60+Math.random()*130,p=V(L.x+q.rx*u+q.fx*z,L.y+h,L.z+q.rz*u+q.fz*z),k=Math.random(),c=PAL[Math.floor(Math.random()*PAL.length)];
  fw.burst(p,k<.24?{n:coarse?120:210,sp:120,c:GOLD,c2:PAL[5],l:3.5,r:.7}:k<.42?{n:coarse?70:110,sp:165,c,ring:true,l:2.1}:{n:coarse?130:250,sp:135+Math.random()*50,c,c2:Math.random()<.5?PAL[5]:PAL[Math.floor(Math.random()*PAL.length)],l:2.2+Math.random()*.6});snd.boom(p.distanceTo(cam.position),.5+Math.random()*.4)};

// ---------- 장면 바꾸기
const place3=(s,gaps,v)=>rv.forEach((q,i)=>{const g=gaps[i];if(!g){q.out=true;q.r.visible=false;return}q.out=false;q.r.visible=true;q.reset(Math.max(1,s+g[0]),g[1],v+(g[0]>0?1:0));Object.assign(q,{cheer:0,say:'',sayT:0,cd:6+i*3+Math.random()*4,lidT:12+i*5+Math.random()*6,past:0,ahead:g[0]>0})});
const jump=(s,u,v,gaps)=>{me.reset(s,u,v);me.cheer=0;place3(s,gaps,v);tr.clear();skid.last.clear();C.new=1;C.y=0;S.slow=0;W.dirty=1;sh.n=0;lamp.clear();th.back(s)};
// A scenery cut can be interrupted, but a chosen starting section must survive the fade.
let starting=false;
function routeBest(i){
  const value=keep('best'+i);
  return Number.isFinite(value)&&value>0?value:null;
}
function refreshRecords(){
  ui.li.forEach((li,i)=>{
    const time=routeBest(i);
    if(time===null){
      li.removeAttribute('title');
      li.removeAttribute('aria-label');
      return;
    }
    li.title=(en?'Best ':'최고 기록 ')+mmss(time);
    li.setAttribute('aria-label',li.textContent+' · '+li.title);
  });
}
const title=()=>{if(starting)return;cut(()=>{S.mode='title';S.out=false;me.ai=true;S.shot=0;S.shotT=0;fw.clear();S.jet=.25;S.jn=0;th.reset(0,bag.hae);sel=bag.board;me.r.board(sel);const q=SHOTS[0];jump(q[0],2,18,q[6]);ui.mode('title');refreshRecords();shop();$('go').focus({preventScroll:true})})};
const GRID=[[3.2,-2.0],[6.4,1.7],[9.6,-1.5]],ROLL=[[24,2.4],[13,-1.6],[-9,2.6]];
const start=(i,back)=>{
  if(starting)return;
  starting=true;
  snd.start();cv.focus({preventScroll:true});S.from=i;S.at=i;cut(()=>{starting=false;Object.assign(S,{mode:'ride',time:0,pts:0,mul:1,ch:0,slide:0,near:0,falls:0,top:0,seg:0,fin:0,boom:0,hint:0,fire:bag.board==='gold'?3:1,hold:0,out:false,rc:0,ru:0,coins:0,roofs:0,turns:0,poofs:0,found:0,zap:null,win:false,res:null,rl:null,said:0,perf:0});sel=bag.board;me.r.board(sel);me.leap=bag.board==='jagae'?1.16:1;me.ai=false;th.reset(0,bag.hae);const s=STOPS[i][2];S.gi=GATES.filter(g=>g<s+4).length;const n=3-S.gi;if(i===0){jump(4,1.7,0,GRID);C.intro=1;S.hold=3.3;S.beat=3}else jump(s,1.6,16,ROLL.slice(0,n));let k=0;PLACES.forEach((p,j)=>{if(p[0]<=me.s+34)k=j+1});S.card=k;fw.clear();S.jet=.25;S.jn=0;
  if(back){C.intro=0;S.hold=0;const{s,u,gaps,...o}=back;Object.assign(S,o);jump(s,u,12,gaps);S.card=PLACES.filter(p=>p[0]<=s).length;S.hint=HINTS.length}S.rank=1+alive().filter(q=>q.s>me.s).length;ui.last.r=0;ui.mode('ride');S.pc=PLACES[Math.max(0,k-1)];if(back)pause(true);else if(i)setTimeout(()=>{if(S.mode==='ride')ui.card(S.pc,me.s)},400)},.24)};
function syncPadSide(){
  const right=document.body.classList.contains('pad-right');
  $('padSide').hidden=!document.body.classList.contains('tap');
  $('padSide').textContent=en?(right?'Steering on right':'Steering on left'):(right?'조향 오른쪽':'조향 왼쪽');
}
document.body.classList.toggle('pad-right',keep('rightPad')===true);
$('padSide').onclick=()=>{
  keep('rightPad',document.body.classList.toggle('pad-right'));
  syncPadSide();
};
function syncCameraLabel(){
  $('cameraView').textContent=(en?'Camera ':'시점 ')+(C.view+1)+' / '+VIEWS.length;
}
function nextCamera(){
  C.view=(C.view+1)%VIEWS.length;
  keep('view',C.view);
  syncCameraLabel();
}
$('cameraView').onclick=nextCamera;
const pause=b=>{if(starting)return;if(b&&S.mode==='ride'){S.mode='pause';syncPadSide();syncCameraLabel();ui.mode('pause');$('resume').focus({preventScroll:true});snd.pause(true)}else if(!b&&S.mode==='pause'){inp.resetControls();S.mode='ride';ui.mode('ride');snd.pause(false);cv.focus({preventScroll:true})}};
// 지금 자리에서 가장 가까운 앞 구간
const here=()=>{let k=S.from;STOPS.forEach((q,i)=>{if(me.s>=q[2]-6)k=Math.max(k,i)});return k};
const sums=(t0)=>[['걸린 시간',mmss(S.time),t0],['주운 엽전',S.coins+'닢'],['지붕 딛기',S.roofs+'번'],['공중돌기',S.turns+'바퀴'],['스친 차',S.near+'대'],['엽전이 된 차',S.poofs+'대'],['넘어진 횟수',S.falls+'번'],['가장 빨랐을 때',Math.round(S.top*3.6)+' km/h'],['번 엽전',won(S.pts)+'냥']].filter(q=>!/^0[가-힣]/.test(q[1])).map(q=>q.filter(v=>v!==undefined&&v!==''));
const pay=()=>{bag.nyang+=Math.round(S.pts);keep('nyang',bag.nyang);const nx=BOARDS.find(b=>!bag.has.includes(b.id));if(en)return `${won(bag.nyang)} coins`+(nx?bag.nyang>=nx.cost?` · ${translate(nx.name)} available in Boards`:` · ${won(nx.cost-bag.nyang)} more for ${translate(nx.name)}`:'');return`가진 엽전 ${won(bag.nyang)}냥`+(nx?bag.nyang>=nx.cost?`. 첫 화면에서 ${nx.name}으로 바꿀 수 있습니다.`:`. ${nx.name}까지 ${won(nx.cost-bag.nyang)}냥 남았습니다.`:'')};
const finish=()=>{const first=alive().filter(q=>q.done)[0],win=!first;S.win=win;S.at=S.from;if(win)S.pts+=10000;const bk='best'+S.from,old=routeBest(S.from),best=win&&(old===null||old===undefined||S.time<old);if(best)keep(bk,S.time);const lead=alive().map(q=>(FINISH-q.s)/Math.max(9,q.v)).sort((a,b)=>a-b)[0]??0;
  S.res=en?[
    win?'You win!':`${NAME(first)} wins!`,
    win?`You took Jamsil by ${Math.max(.1,lead).toFixed(1)}s and won 10,000 coins.`:
        `Just ${(S.time-first.fin).toFixed(1)}s behind. Save a boost for the final straight.`,
    sums(best?(old?`Previous ${mmss(old)}`:'First finish'):old?`Best ${mmss(old)}`:'')
  ]:[win?'내기에 이겼습니다':`${NAME(first)}가 이겼습니다`,win?`${NAME(alive().sort((a,b)=>b.s-a.s)[0]||rv[0])}보다 ${Math.max(.1,lead).toFixed(1)}초 먼저 잠실에 닿아 10,000냥을 땄습니다.`:`${(S.time-first.fin).toFixed(1)}초 늦었습니다. 마지막 곧은 길에서 쓸 도깨비불을 남겨 두면 뒤집을 수 있습니다.`,sums(best?(old?`이전 기록 ${mmss(old)}`:'첫 기록'):old?`최고 ${mmss(old)}`:'')];if(win){snd.gate(1);snd.cheer(4,1.3);setTimeout(()=>snd.cheer(3.4,.9),1500)}else{snd.lose();snd.cheer(2.4,.6)}ui.note(win?'내기에 이겼습니다':'2위로 들어왔습니다',win?'10,000냥':'',win?'hot':'',2600)};
const dropped=()=>{S.out=true;me.done=true;S.fin=S.T;S.at=here();S.slow=.7;snd.lose();ui.note('꼴찌로 떨어졌습니다','','bad',2400);const k=S.gi===0?'광화문':'한강';S.res=['꼴찌로 떨어졌습니다',en?`Last through the ${translate(k)} gate. Use jelly to slow a rival or boost before the gate.`:`${k} 홍살문을 마지막으로 지났습니다. 메밀묵으로 앞선 도깨비를 멈추거나, 홍살문 앞에서 질주를 쓰면 따라잡을 수 있습니다.`,sums('')]};
const HINTS=[[14,'[← →] 로 방향을 바꿉니다','[← →] 버튼으로 방향을 바꿉니다'],[52,'노란 선 위의 [널]을 밟으면 날아오릅니다','노란 선 위의 [널]을 밟으면 날아오릅니다'],[128,'날아 있는 동안 [← →] 를 누르고 있으면 돕니다','공중에서 [← →] 버튼을 길게 누르면 돕니다'],[200,'[스페이스] 로 뛰어 차 지붕을 딛고 또 뜁니다','[점프]로 차 지붕을 딛고 또 뜁니다'],[300,'푸른 불이 한 칸 차면 [↑] 로 질주합니다','푸른 불이 한 칸 차면 [질주]를 누릅니다'],[430,'급한 굽이에서는 [Shift] 로 미끄러집니다','급한 굽이에서는 [슬라이드]를 길게 누릅니다']];

// ---------- 한 걸음
// 홍살문이 가까우면 맨 뒤의 도깨비는 힘이 빠져, 부지런히 달린 사람은 따라잡을 수 있다
// 도깨비의 실력. TIRE 를 키우면 셋 다 약해지고, 앞의 수들은 저마다 나보다 얼마나 앞서 있으려 하는지(m)이다
const envMe={ramps:RAMPS},envR=[0,1,2].map(()=>({ramps:RAMPS})),TIRE=[.0,.10],WANT=[[26,9],[13,1],[4,-12]],NOPE={steer:0,tuck:false,brake:true,slide:false,jump:false,rush:false};
const mind=(q,j,dt)=>{const gap=q.s-me.s,pr=clamp(me.s/FINISH,0,1),w=mix(WANT[q.i][0],WANT[q.i][1],sst(.02,.5,pr))+7*Math.sin(S.T*.13+q.i*2.1)-(S.gi<2&&GATES[S.gi]-q.s<420&&!alive().some(o=>o.s<q.s)?(S.gi?28:42):0),free=q.s>FINISH-520;let pc=-(TIRE[0]+TIRE[1]*pr);
  if(!free)pc+=gap>w?-clamp((gap-w)/45,0,1)*1.15:clamp((w-gap)/60,0,1)*1.0+clamp((-gap-50)/90,0,1)*1.7;else if(gap<-25)pc+=.9;if(gap>90)pc-=.8;if(me.down>0)pc=Math.min(pc,-.9);
  q.cd-=dt;q.lidT-=dt;if(q.eat<=0&&q.down<=0&&!q.done&&S.time>9){if(q.cd<=0&&gap<(free?-40:-5)){q.boost=gap<-60?3.2:gap<-30?2.4:1.5;q.cd=(gap<-60?6:13)+Math.random()*9;if(gap>-26)say(q,'rush')}
    if(q.lidT<=0&&gap>27&&gap<72&&S.gi<3){th.drop(q.s-1.5,clamp(me.u+(Math.random()-.5)*1.1,-q.p.wl+1,q.p.wr-1),0);q.lidT=10+Math.random()*8;say(q,'lid')}}
  if(q.sayT>0){q.sayT-=dt;if(q.sayT<=0)q.say=''}
  const ah=gap>1.5?true:gap<-1.5?false:q.ahead;if(ah!==q.ahead){q.ahead=ah;if(S.time>2&&!me.done){if(ah)say(q,'pass');else{say(q,'passed');if(S.T-(q.pt||-99)>9){q.pt=S.T;gain(500);bump();heat(.15);ui.note((en?`Passed ${NAME(q)}`:`${NAME(q)}를 앞질렀습니다`),`${won(500*S.mul)}냥`)}}}}return pc};
const out=q=>{q.out=true;q.boost=0;const p=q.pos;if(p){for(let i=0;i<16;i++){const a=Math.random()*6.283,k=1+Math.random()*3;puff.smoke(V(p.x,p.y+.3+Math.random()*1.4,p.z),V(Math.cos(a)*k,1+Math.random()*2,Math.sin(a)*k),{a:.7,r:.5,g:1.8,l:.7+Math.random()*.4})}}th.relic(q.i,q.s,q.u);q.r.visible=false;snd.poof();ui.note((en?`${NAME(q)} is out`:`${NAME(q)} 탈락`),'본디 모습으로 돌아갔습니다','',2200)};
const gates=()=>{if(S.gi>=GATES.length||S.out)return;const g=GATES[S.gi],L=[me,...alive()],on=L.filter(q=>q.s>=g);if(me.s>=g&&me.past<=S.gi){me.past=S.gi+1;const k=on.length;snd.gate(k);heat(1);gain([3000,2000,1000][k-1]||1000);if(k<L.length)ui.note((en?`Gate · ${k}${ordinal(k)}`:`홍살문 ${k}위 통과`),`${won(([3000,2000,1000][k-1]||1000)*S.mul)}냥`,'hot',1800)}
  if(on.length===L.length-1){const x=L.find(q=>q.s<g);if(x===me)dropped();else{out(x);S.gi++}}else if(on.length===L.length)S.gi++};
const sim=dt=>{const m=me,cars=tr.cars,ride=S.mode==='ride',auto=!ride||S.auto||(m.done&&!S.out);if(!dt)return;const R=alive();
  // 출발 전: 북 세 번을 세고 나서 달린다. 출발에 맞춰 질주를 누르면 불 없이 튀어 나간다
  if(ride&&S.hold>0){S.hold-=dt;const k=Math.ceil(S.hold/.78);if(k<S.beat&&k>=0&&S.hold<2.4){S.beat=k;if(k>0){ui.count(['하나','둘','셋'][3-k]);snd.count(0)}}const i=inp.read(dt);if(i.rush&&!S.rw)S.rp=S.hold;S.rw=i.rush;if(S.hold<2.9&&!S.said){S.said=1;R.forEach((q,i)=>{q.say=SAY.start[q.i];q.sayT=2.6})}if(S.hold<=0){S.beat=9;ui.count('출발!');snd.count(1);for(const q of[m,...R])q.v=q===m?12:11.5;if(i.rush&&S.rp<.5){m.boost=1.7;m.v=19;snd.rush();S.pts+=1000;ui.note('불꽃 출발','1,000냥','hot',1300)}}for(const q of R){if(q.sayT>0)q.sayT-=dt;else q.say=''}for(const q of[m,...R])at(q.s,q.p);tr.o={block:[],far:340,off:0};return}
  if(S.zap){for(const e of S.zap)if(e[0]<=S.T&&!e[1].dead)poofCar(e[1],8);S.zap=S.zap.filter(e=>e[0]>S.T);if(!S.zap.length)S.zap=null}
  const pc=R.map((q,j)=>{const gap=q.s-m.s;if(ride&&!m.done)return mind(q,j,dt);if(S.mode==='title')return clamp((SHOTS[S.shot][6][q.i][0]-gap)/4,-1,1)*1.9;if(m.done&&q.done)return clamp((1.1+j*1.4-gap)*.8,-2,2.2);return clamp((9-gap)/20,-1,1)*1.2});
  envMe.end=1.0;envMe.cars=cars;envMe.push=0;envMe.other=R[0];envMe.pace=0;envMe.lids=ride?th.lids:null;envMe.showy=S.mode==='title'&&!S.auto;const save=m.ai;if(auto)m.ai=true;const raw=S.out?NOPE:auto?m.drive(dt,envMe):inp.read(dt),b=R.map((q,j)=>{const e=envR[j];e.cars=cars;e.other=m;e.pace=pc[j];e.slow=0;e.end=2.75+j*1.2;e.showy=envMe.showy;return q.drive(dt,e)});if(ride&&S.auto)m.ai=false;
  if(ride&&!auto){if(raw.rush&&!S.rw)rush();S.rw=raw.rush}
  const n=Math.max(1,Math.ceil(dt/.0085)),h=dt/n,all=[m,...R];for(let i=0;i<n;i++){m.step(h,raw,envMe);R.forEach((q,j)=>q.step(h,b[j],envR[j]));
    for(let i=0;i<all.length;i++)for(let j=i+1;j<all.length;j++){const A=all[i],Z=all[j];if(A.down>0||Z.down>0||Math.abs(A.y-Z.y)>1)continue;const ds=Z.s-A.s,du=Z.u-A.u;if(Math.abs(ds)<1.5&&Math.abs(du)<.78){const k=(.78-Math.abs(du))*.5,g=Math.sign(du||1);Z.u+=k*g;A.u-=k*g*(A===m?.5:1);if(A===m&&m.boost>0&&!Z.done){Z.v*=.94;Z.th+=g*.05}}}}m.ai=save;
  tr.o={block:all.map(q=>({s:q.s,u:q.u,v:q.down>0?0:q.v})),far:S.mode==='title'?300:340};
  if(ride){th.collect(m,dt);if(!m.done){S.time+=dt;S.top=Math.max(S.top,m.v)}for(const q of R)if(!q.done&&q.s>=FINISH){q.done=true;q.fin=S.time;q.cheer=1}if(!m.done&&m.s>=FINISH){m.done=true;m.cheer=1;S.fin=S.T;finish()}
    if(!m.done){gates();S.rank=1+alive().filter(q=>q.s>m.s).length;const sk=m.slide;if(sk>.35&&m.v>5&&m.down<=0&&!m.fly){const d=m.v*dt;S.slide+=d;S.seg+=d;gain(d*5);heat(d*.006);S.ch=Math.max(S.ch,2.2);if(Math.floor(S.seg/18)>Math.floor((S.seg-d)/18)){bump();snd.chime(S.mul-1);ui.note((en?`${Math.round(S.seg)} m slide`:`${Math.round(S.seg)} m 미끄러지기`),'','',700)}}else if(sk<.12&&S.seg>0)S.seg=0;if(!m.fly)S.ch-=dt;if(S.ch<=0&&S.mul>1)lose();
      while(S.card<PLACES.length&&m.s>PLACES[S.card][0]){if(S.card||S.from)ui.card(PLACES[S.card],m.s);S.card++}if(S.from===0&&S.hint<HINTS.length&&m.s>HINTS[S.hint][0]&&(keep('seen')||0)<2){ui.hint(HINTS[S.hint][inp.touch?2:1],3300);S.hint++;if(S.hint===HINTS.length)keep('seen',(keep('seen')||0)+1)}}
    else if(S.T-S.fin>(S.out?1.9:4.6)&&S.res){S.mode='end';const p=pay();$('re').textContent=en?(S.out?`Retry from ${translate(STOPS[S.at][0])}`:'Retry'):S.out?`${STOPS[S.at][0]}부터 다시`:'다시 타기';$('r0').hidden=S.at===0;ui.end(...S.res,p);ui.mode('end');S.res=null}}
  // 차 뒤에 막혀 서 있으면 앞을 터 준다
  if(ride&&!m.done){S.st=m.v<4.5&&m.down<=0&&!raw.brake?(S.st||0)+dt:0;if(S.st>2.6){S.st=0;m.th*=.2;m.inv=1.5;for(const c of cars)if(!c.dead&&Math.abs(c.s-m.s)<16&&Math.abs(c.u-m.u)<2.6)poofCar(c,4)}}
  // 옆을 스치는 차 소리
  for(const c of cars){const d=c.s-m.s;if(c.d0!==undefined&&c.d0*d<0&&Math.abs(c.u-m.u)<8&&S.mode!=='title')snd.pass((c.u-m.u)/3,c.dir<0,clamp(1.3-Math.abs(c.u-m.u)/8,.2,1)*clamp((m.v-c.v*c.dir)/18,.2,1.2));c.d0=d}
  if(m.push>.5&&m.down<=0){const a=m.ph%1;if(m.ph0!==undefined&&m.ph0<.08&&a>=.08&&S.mode!=='title')snd.foot();m.ph0=a}};
// 불꽃: 도깨비 바퀴 뒤에 붙은 불과 질주할 때의 꼬리
const wq=V(),blaze=(q,c,dt)=>{const b=q.r.base;if(!b||q.down>0||!q.r.visible)return;const on=q.boost>0;q.r.glow(q===me&&q.ghost>0?(q.ghost<1.6&&Math.sin(q.ghost*22)>0?.25:.9):0,c,on?(q===me?.42:.7):q===me?0:.20);
  if(q!==me&&!on){wq.set(0,.10,-.46).applyMatrix4(b);fl.put(wq.x,wq.y,wq.z,.20,c,.95,0,q.i*.31+.1,1.7)}
  if(on){q.ft=(q.ft||0)+dt*(q===me?70:46);while(q.ft>1){q.ft--;for(const x of[-.10,.10]){wq.set(x+(Math.random()-.5)*.10,.06,-.40-Math.random()*.30).applyMatrix4(b);fl.spawn(wq,q.fwd.clone().multiplyScalar(q.v*.62).add(V((Math.random()-.5)*1.6,.3+Math.random()*.7,(Math.random()-.5)*1.6)),{l:.18+Math.random()*.24,r:.12+Math.random()*.13,c,a:.8,h:1.25})}}wq.set(0,.25,-.5).applyMatrix4(b);fl.put(wq.x,wq.y,wq.z,1.0,c,.22,2,0,1)}};

// ---------- 화면 한 장
let last=performance.now();const fd=V(),ndc=V();
const frame=now=>{requestAnimationFrame(frame);const rd=Math.min(.1,(now-last)/1000);last=now;if(document.hidden)return;inp.pollStart(document.hasFocus());S.n++;adapt(rd);let dt=Math.min(.05,rd);if(S.mode==='pause')dt=0;if(S.slow>0){S.slow-=dt;dt*=.34}
  if(S.cut){S.fade-=rd/S.ft;if(S.fade<=0){S.fade=0;const f=S.cut;S.cut=null;f()}}else if(S.fade<1)S.fade=Math.min(1,S.fade+rd/.42);
  S.T+=dt;U.uTime.value+=dt;if(S.mode==='title'){if(previewUntil&&now>=previewUntil)preview(false);S.shotT+=dt;if(S.shotT>SHOTS[S.shot][1]&&!S.cut)cut(()=>{S.shot=(S.shot+1)%SHOTS.length;S.shotT=0;const q=SHOTS[S.shot];jump(q[0],q[2]==='back'?1.9:2.1,18,q[6])},.24)}
  sim(dt);if(me.down>0&&me.down<.24&&!S.dip){S.dip=1;ui.shade(true)}else if(S.dip&&me.down<=0){S.dip=0;C.new=1;ui.shade(false);skid.last.clear()}
  dec.begin();me.show(dt);for(const q of rv)if(!q.out)q.show(dt);S.mode==='title'&&!previewUntil?cine(dt):chase(dt);const cs=C.s;if(G.eye)G.eye(cam,me,rv[0]);for(const q of rv){const d=q.pos&&!q.out?q.pos.distanceToSquared(cam.position):1e9;q.r.visible=!q.out&&d<9e4&&!(S.mode!=='title'&&d<1.5)}
  fl.begin();th.draw(dt,me.s,cam.position,cs<SWAP?1:2,fl,me);blaze(me,(BOARDS.find(b=>b.id===sel)||BOARDS[0]).fire,dt);for(const q of rv)if(!q.out)blaze(q,GOBLINS[q.i].fire,dt);fl.update(dt);fl.end();
  setSky(G.sky??table(KS,cs));if(fw.glow[0]+fw.glow[1]+fw.glow[2]>.002){const e=U.uSH.value[0],g=fw.glow;e.x+=g[0];e.y+=g[1];e.z+=g[2]}U.uWet.value=sst(1780,1840,cs)*sst(2330,2300,cs)*.9+sst(2560,2600,cs)*.3;U.uTunnel.value=sst(2338,2372,cs)*sst(2566,2536,cs);U.uFog.value.z=at(clamp(cs,0,LEN),q).y-20;W.set(cs<SWAP?1:2);
  if(S.mode==='title'&&SHOTS[S.shot][2]!=='back')tr.room(me.s,-12,80,SHOTS[S.shot][2]==='front'?1:0);   // 카메라가 지나는 차선을 비운다
  tr.update(dt,{s:me.s,v:me.v},W.act,cam.position,tr.o||{});for(const m of[me,...rv])if(m.r.visible&&m.down<=0&&m.r.base){const M=m.r.base.clone();M.elements[13]-=m.y;const k=1+m.y*.16;dec.blob(M,(.24+.10*m.slide)*k,.52*k,.58/(1+m.y*.35))}dec.end();
  slideFx(me,0,dt);for(const q of rv)if(!q.out)slideFx(q,10+q.i*10,dt);puff.update(dt,(x,z)=>me.pos?me.gy-.4:0);if(me.done&&!S.out&&(S.mode==='ride'||S.mode==='end'))show(dt);fw.update(dt);lamps(dt);
  const zn=zoneAt(clamp(cs,0,LEN)).name;S.den+=(PET[zn]-S.den)*ease(dt,1.1);pet.u.uDen.value=S.den;pet.mesh.visible=S.den>.01;cam.getWorldDirection(fd);pet.u.uOff.value.set(fd.x*10,4,fd.z*10);W.update(U.uTime.value,cam,fd,S.n);
  r.info.reset();sh.render(scene,cam.position,fd);const bl=motionPreference.matches||S.fade<.06||C.new?0:clamp(.0115/Math.max(rd,.004),.25,1.5)*(S.slow>0?.5:1);F.fade.value=S.fade;S.ru+=((me.boost>0&&S.mode!=='title'?1:S.mode==='ride'?.38*sst(27,36,me.v):0)-S.ru)*ease(dt,me.boost>0?9:4);F.rush.value=S.ru;{const c=B0().fire;F.rushC.value.set(.25+c[0]*.75,.25+c[1]*.75,.25+c[2]*.75)}post.render(scene,cam,null,{blur:bl,keep:U.uWet.value>.02||W.act===2,sunVis:.9});skid.frame();fw.frame();
  if(G.cap){const f=G.cap;G.cap=null;cv.toBlob(f,'image/jpeg',.9)}
  // 글자와 소리
  if(S.mode==='ride'){const n=1+alive().length,g=S.gi<GATES.length?GATES[S.gi]-me.s:FINISH-me.s,last=S.rank===n&&n>1,gt=S.gi<GATES.length;ui.hud({v:me.down>0?0:me.v,pts:S.pts,mul:S.mul,ch:S.ch/6,s:me.s,rs:rv.map(q=>q.out?null:q.s),rank:S.rank,n,past:S.gi,fire:S.fire,rush:me.boost>0,firet:S.fire>=1&&me.boost<=0&&!inp.touch?(en?'↑ Boost':'↑ 질주'):'',buff:me.ghost>0?(en?`Ghost ${Math.ceil(me.ghost)}s`:`감투 ${Math.ceil(me.ghost)}초`):'',hot:gt&&last&&g<420&&g>0,gate:me.done||S.hold>0?'':en?(gt?g>0?`${last&&g<420?'Last out! · ':''}Gate ${Math.round(g)} m`:'Gate cleared':`Finish ${Math.max(0,Math.round(g))} m`):gt?g>0?last&&g<420?`꼴찌는 탈락. 홍살문까지 ${Math.round(g)} m`:`홍살문까지 ${Math.round(g)} m`:'홍살문 통과':`결승점까지 ${Math.max(0,Math.round(g))} m`});
    const L=rv.map(q=>[q.pos&&!q.out?q.pos.distanceTo(cam.position):1e9,q]).sort((a,b)=>a[0]-b[0]),put=[];let one=false;
    for(const[d,q]of L){const sy=q.say&&!one?q.say:'';let on=d<(sy?120:80)&&d>2.4&&!me.done;if(on){ndc.copy(q.pos);ndc.y+=2.12;ndc.project(cam);on=ndc.z<1&&Math.abs(ndc.x)<1.05&&ndc.y<1.1;if(on&&!sy&&me.pos){const x=ndc.x,y=ndc.y;ndc.copy(me.pos);ndc.y+=.9;ndc.project(cam);on=!(Math.abs(x-ndc.x)*cam.aspect<.24&&Math.abs(y-ndc.y)<.5);ndc.x=x;ndc.y=y}}
      // 이름표가 겹치면 가까운 쪽만 남기고, 말은 한 번에 하나만 보인다
      let x=0,y=0;if(on){x=(ndc.x*.5+.5)*innerWidth;y=Math.max(64,(-ndc.y*.5+.5)*innerHeight);const w=sy?90:44;for(const o of put)if(Math.abs(o[0]-x)<o[2]+w&&Math.abs(o[1]-y)<44){if(sy)y=o[1]-46;else on=false}if(on){put.push([x,y,w]);if(sy)one=true}}ui.tag(q.i,NAME(q),sy,x,y,on)}}else for(let i=0;i<3;i++)ui.tag(i,'','',0,0,false);
  const tl=S.mode==='title',m=me;snd.frame({v:tl?0:m.v,slide:tl?0:m.slide,tuck:m.tk>.5,lean:m.lean,ground:!tl&&m.down<=0&&!m.fly,rush:!tl&&m.boost>0,hush:S.hold>0&&S.mode==='ride',wet:U.uWet.value,city:tl?.1:CITY[zn],tunnel:tl?0:U.uTunnel.value,mus:tl||S.hold>0&&S.mode==='ride'?MUS.title:m.done?MUS.end:MUS[zn]});
  C.new=0;G.fps=G.fps?G.fps*.95+.05/Math.max(rd,.001):60};

// ---------- 불러오기
const G=window.G={T,U,R,S,C,cam,scene,r,post,sh,RES,sky:null,setSky,start:i=>start(i),title:()=>title(),get me(){return me},get riv(){return rv[0]},rv,get th(){return th},get fl(){return fl},bag,rush:()=>rush(),get tr(){return tr},get W(){return W},get fw(){return fw},get snd(){return snd},get inp(){return inp},TIRE,WANT,GATES,RAMPS};
// 점검용: 그리지 않고 시간만 빨리 돌린다
G.ff=(sec,until=1e9,h=1/60)=>{const log=[];let t=0;while(t<sec&&me.s<until&&S.mode==='ride'){S.T+=h;S.n++;sim(h);dec.begin();me.show(h);for(const q of rv)if(!q.out)q.show(h);fl.begin();th.draw(h,me.s,cam.position,me.s<SWAP?1:2,fl,me);fl.update(h);tr.update(h,{s:me.s,v:me.v},W.act,cam.position,tr.o||{});dec.end();slideFx(me,0,h);puff.update(h);t+=h;if(G.probe)G.probe(log,t)}C.new=1;W.dirty=1;sh.n=0;return log};
const tick=()=>new Promise(f=>setTimeout(f,0));
(async()=>{count(56);let base='서울을 싣는 중';progress.say=p=>ui.load(Math.min(1,p)*.84,base);const say=t=>{ui.load(.88,t);return tick()};
  await loadSky();await loadSurfaces();scene.add(skyMesh());W=await build(scene,sh,t=>{base=t||base});const[RM,...VM]=await Promise.all([model('rider'),...KINDS.map(model)]);await say('불을 켜는 중');W.finish();await tick();buildRoad(W.L,(m,s)=>{const g=s<SWAP?1:2,[a,b]=m.userData.s;W.groups[g].add(m);if(b>SWAP-45&&a<SWAP+40){const c=new T.Mesh(m.geometry,m.material);W.groups[3-g].add(c)}});pet=petals(coarse?700:1500);scene.add(pet.mesh);
  try{await Promise.race([document.fonts.load('800 80px SeoulNamsan','김서방빗자루부지깽이절굿공'),new Promise(f=>setTimeout(f,2500))])}catch(e){}
  dec=new Decals(scene);skid=new Skids(scene);puff=new Puffs(scene);fw=new Fireworks(scene,coarse?4500:9000);fl=new Flames(scene);th=new Things(scene,sh,W,W.M.haechi?.parts.main);th.on=found;tr=new Traffic(Object.fromEntries(KINDS.map((k,i)=>[k,VM[i]])),scene,sh,W.L,dec);me=new Skater(new Rider(RM,scene,sh),{ai:true,on:events});GOBLINS.forEach((g,i)=>{const q=new Skater(new Rider(RM,scene,sh,{pal:g,kind:i}),{ai:true});q.i=i;rv.push(q)});me.r.board(sel);ui.cast(GOBLINS,GATES);
  const reset=me.reset.bind(me);me.reset=(s,u,v)=>{const was=me.down;reset(s,u,v);if(!(was>-1&&S.mode==='ride'&&S.time>0))me.s0=s};inp=new Input(cv,k=>key(k));ui.onLeaveRide=inp.resetControls;
  // 처음 보일 때 끊기지 않게 곳곳을 한 번씩 미리 그린다
  const spots=[5,820,1296,1880,2400,2716,3190,4392];for(let i=0;i<spots.length;i++){ui.load(.90+.10*i/spots.length,'길을 닦는 중');await tick();const s=spots[i];jump(s,2,12,[[4,.4],[7,3],[10,1]]);me.show(.02);for(const q of rv)q.show(.02);C.s=s;C.new=1;C.view=0;chase(.016);setSky(table(KS,s));W.set(s<SWAP?1:2);W.update(0,cam,cam.getWorldDirection(fd),0);dec.begin();tr.update(.016,{s,v:12},W.act,cam.position,{});dec.end();sh.render(scene,cam.position,fd);fl.begin();th.draw(.016,s,cam.position,s<SWAP?1:2,fl,me);fl.spawn(me.pos,V(),{});fl.update(.01);fl.end();if(i===1)fw.burst(V(...place(s+40,0,20)),{n:4});if(i<2){puff.smoke(me.pos,V(),{});puff.spark(me.pos,V())}puff.update(.01);post.render(scene,cam,null,{blur:0,keep:true})}
  const view=keep('view');
  if(Number.isInteger(view)&&view>=0&&view<VIEWS.length)C.view=view;
  syncCameraLabel();
  const s=+Q.get('s');ui.load(1,'');ui.ready();S.fade=0;S.mode='title';me.ai=true;th.reset(0,bag.hae);jump(SHOTS[0][0],2,18,SHOTS[0][6]);ui.mode('title');refreshRecords();shop();G.ready=1;last=performance.now();requestAnimationFrame(frame);
  // 게시한 쪽이 새 판으로 바뀌며 다시 열리면, 타던 자리에서 멈춘 채로 이어 준다
  try{const hot=window.claude?.hot;hot?.snapshot(()=>(S.mode==='ride'||S.mode==='pause')&&!me.done?{s:me.s,u:me.u,gaps:rv.map(q=>q.out?null:[q.s-me.s,q.u]),gi:S.gi,from:S.from,time:S.time,pts:S.pts,fire:S.fire,near:S.near,falls:S.falls,coins:S.coins,roofs:S.roofs,turns:S.turns,poofs:S.poofs,slide:S.slide,top:S.top}:{});hot?.ready?.(d=>{if(d?.s>0&&S.mode==='title')start(d.from||0,d)})}catch(e){}
  if(Q.has('s')){start(0);setTimeout(()=>{jump(s,1.6,16,ROLL);S.hold=0;S.gi=GATES.filter(g=>g<s).length;tr.clear();C.intro=0;C.new=1;W.dirty=1;sh.n=0},500)}})().catch(e=>{console.error(e);fail(en?'Loading failed. Please reload.':'불러오지 못했습니다. 새로 고침해 주세요. ('+e.message+')')});

// ---------- 단추와 글쇠
const syncSoundLabel=()=>{$('snd').textContent=translate(snd.on?'소리 끄기':'소리 켜기')};
snd.mute(keep('muted')===true);
syncSoundLabel();
const mute=()=>{snd.mute(snd.on);keep('muted',!snd.on);syncSoundLabel();ui.note(snd.on?'소리를 켰습니다':'소리를 껐습니다','','',800)};
$('lang').onclick=()=>{
  if(starting)return;
  language(true);
  ui.li.forEach((li,i)=>li.textContent=translate(STOPS[i][0]));
  refreshRecords();
  syncSoundLabel();
  shop();
  C.new=1;
};
const focusBoard=()=>$('boards').querySelector('.on button')?.focus();
$('garage').onclick=()=>{
  if(starting)return;
  $('shop').showModal();
  focusBoard();
};
// 방향키로는 초점만 옮깁니다. 보드 변경과 구매는 각 단추에서 따로 실행합니다.
$('boards').addEventListener('keydown',event=>{
  if(event.defaultPrevented||event.isComposing||event.metaKey||event.ctrlKey||event.altKey||event.shiftKey)return;
  const buttons=[...$('boards').querySelectorAll('button')];
  const i=buttons.indexOf(event.target);
  if(i<0)return;
  // 두 열로 배치한 목록의 행 경계를 넘지 않습니다.
  let next;
  switch(event.key){
    case 'ArrowLeft': next=i-i%2;break;
    case 'ArrowRight': next=i-i%2+1;break;
    case 'ArrowUp': next=i-2;break;
    case 'ArrowDown': next=i+2;break;
    case 'Home': next=0;break;
    case 'End': next=buttons.length-1;break;
    default: return;
  }
  event.preventDefault();
  buttons[next]?.focus();
});
$('close').onclick=()=>$('shop').close();
$('shop').addEventListener('close',()=>{
  if(sel===bag.board)return;
  sel=bag.board;
  me.r.board(sel);
  shop();
});

// Keep the title simulation running so a preview never earns coins or changes race progress.
let previewUntil=0;
function preview(active){
  previewUntil=active?performance.now()+12000:0;
  document.body.classList.toggle('preview',active);
  C.new=1;
  if(active){
    C.intro=0;
    $('back').focus();
  }else $('preview').focus();
}
$('preview').onclick=()=>{if(!starting)preview(true)};
$('back').onclick=()=>preview(false);
$('demoGo').onclick=()=>{
  if(!previewUntil||starting)return;
  preview(false);
  start(0);
};
const key=k=>{
  if(starting||$('shop').open)return;
  if(k==='padStart')k=S.mode==='ride'?'pause':'go';
  if(previewUntil){if(k==='pause'||k==='go')preview(false);return}
  if(k==='mute')mute();else if(k==='pause')pause(S.mode==='ride');else if(k==='again'){if(S.mode!=='title'){snd.pause(false);start(S.mode==='end'?S.at:here())}}else if(k==='cam'){nextCamera()}else if(k==='hide'&&S.mode==='ride')document.body.classList.toggle('clean');else if(k==='go'){if(S.mode==='title')start(0);else if(S.mode==='pause')pause(false);else if(S.mode==='end')start(S.at)}};
ui.onstop=i=>start(i);$('go').onclick=()=>start(0);$('pz').onclick=()=>pause(true);$('resume').onclick=()=>{snd.start();pause(false)};$('again').onclick=()=>{snd.pause(false);start(here())};$('re').onclick=()=>start(S.at);$('r0').onclick=()=>start(0);
ui.onboard=id=>{sel=id;me.r.board(id);if(bag.has.includes(id)){bag.board=id;keep('board',id)}shop()};$('buy').onclick=()=>{const b=BOARDS.find(b=>b.id===sel);if(!b||bag.has.includes(b.id)||bag.nyang<b.cost)return;bag.nyang-=b.cost;bag.has.push(b.id);bag.board=b.id;keep('nyang',bag.nyang);keep('has',bag.has);keep('board',b.id);snd.start();snd.haechi();shop();focusBoard()};
$('home').onclick=$('eho').onclick=()=>{snd.pause(false);title()};$('snd').onclick=mute;
// 다른 창으로 옮겼을 때도 탭은 보이는 상태일 수 있다. 복귀 후에는 직접 이어 달린다.
window.addEventListener('blur',()=>pause(true));
document.addEventListener('visibilitychange',()=>{if(document.hidden){pause(true);snd.hide(true)}else{snd.hide(false);last=performance.now()}});
