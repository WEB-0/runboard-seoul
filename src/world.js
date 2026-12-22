// 구간마다 무엇을 어디에 놓을지. 1막(남산에서 터널까지)과 2막(강에서 잠실까지)은 터널 안에서 바뀐다
import {T,U,worldMat,DEPTH} from './engine.js';
import {City,pt,edge,E,facing,along,mtx,C,CELL,frame,box,lin,rng} from './city.js';
import {at,place,LEN,Zs,clamp,mix,sst,FINISH} from './route.js';
import {makeNature,forest,Pool,loadLeaves} from './nature.js';
import {terrA,moundA,groundA,sideH,upside,wallH,vista,near,groundMat,groundMesh,grid,hills,hillMat,waterMat,fbm} from './terrain.js';
import {buildRoad,CROSS} from './road.js';
import {model,signRect,SIGNS} from './assets.js';
CROSS.push(1200,1296,1410,1846,1970,2078,2230,3830,3940,4056);   // 신호등이 선 자리에 횡단보도를 그린다
export const SWAP=2452;   // 이 거리에서 1막과 2막을 바꾼다
const tmp={},G=h=>lin(h);
export const build=async(scene,sh,say=()=>{})=>{
  await loadLeaves();const c=new City(),L=c.L,r=c.r,nat=makeNature(),groups={1:new T.Group(),2:new T.Group()};scene.add(groups[1],groups[2]);const mat=worldMat({double:true,defines:{WETG:1}}),leds=[],movers=[],W={L,nat,groups,mat,city:c};
  const breathe=()=>new Promise(f=>setTimeout(f,0));
  const names=['gwanghwamun','sungnyemun','yi_statue','sejong_statue','gung_wall','dongsipjagak','haechi','bosingak','hanok_a','hanok_b','hanok_c','palace_back','lotte','namsan_tower','b63','assembly','parc1','ifc','lgtwin','fki','hangang_span','jongno_tower','cityhall','sejongcenter','kyobo','cablecar','tunnel_portal','cruise','bridge_far','street','people'];
  const M={};await Promise.all(names.map(async n=>{M[n]=await model(n)}));say('도시를 쌓는 중');
  // 큰 모델 하나를 놓는다
  const put=(act,n,x,y,z,h,o={})=>{const m=M[n];if(!m)return null;const g=new T.Group();g.position.set(x,y,z);g.rotation.y=h;g.scale.set((o.sc||1)*(o.mx||1),o.sc||1,o.sc||1);for(const[k,q]of Object.entries(m.parts)){if(o.only&&!o.only.includes(k))continue;let mt=mat;if(k==='led'){mt=worldMat({double:true});leds.push([n,mt])}const a=new T.Mesh(q,mt);if(o.shadow!==0)sh.add(a,o.lv||[0,1,2]);g.add(a)}groups[act].add(g);g.updateMatrixWorld(true);g.userData={s:o.s,act};return g};
  const part=(n,k='main')=>M[n]?.parts[k]||null;
  const S=k=>part('street',k);
  // 거리 시설물을 묶음에 굽는다
  const prop=(act,s,k,u,o={})=>{const g=S(k);if(!g)return;const p=pt(s,u,o.h??.16);c.b(act,s).add(g,mtx(p[0],p[1],p[2],o.r??facing(s,u>0?1:-1),o.sc||1),{tint:o.tint});return p};
  const propAt=(act,s,k,x,y,z,h,sc=1,o={})=>{const g=S(k);if(g)c.b(act,s).add(g,mtx(x,y,z,h,sc),o)};
  const signSwap=(g,id)=>{// 안내표지 그림 바꾸기: 16번 자리에 있는 uv 를 옮긴다
    if(!g)return null;const a=signRect(16),b=signRect(id),n=g.clone(),u=n.attributes.uv.clone(),d=n.attributes.aDat.array;for(let i=0;i<u.count;i++)if(d[i*4]===60&&d[i*4+2]===16)u.setXY(i,b[0]+(u.getX(i)-a[0])/a[2]*b[2],b[1]+(u.getY(i)-a[1])/a[3]*b[3]);n.setAttribute('uv',u);return n};
  const road=(act,s,id,d=1,x=1.2)=>{const g=signSwap(S('roadsign'),id);if(!g)return;const p=pt(s,E(s,d,x),.1);c.b(act,s).add(g,mtx(p[0],p[1],p[2],along(s)))};
  const tree=(act,kind,s,u,sc,o={})=>{const p=pt(s,u,o.h??0),t=o.t||[r.r(.86,1.06),r.r(.86,1.04),r.r(.86,1.04)];nat.put(kind,r,p[0],p[1],p[2],r()*6.28,sc,t,{act,sy:o.sy||r.r(.92,1.12),cy:o.cy??4})};
  const treeXZ=(act,kind,x,y,z,sc,o={})=>{const q=r.r(.80,1.08);nat.put(kind,r,x,y,z,r()*6.28,sc,o.t||[q,q*r.r(.95,1.03),q*r.r(.92,1.03)],{act,sy:o.sy||r.r(.9,1.15),cy:o.cy??4})};
  W.M=M;W.put=put;

  // ================= 1막 =================
  const gmat=groundMat(),hmat=hillMat();
  {// ---- 남산 비탈
    const T1=grid(-840,190,-520,250,5,(x,z)=>{const t=terrA(x,z),e=t.e;let h=t.h;if(e<13)h-=mix(3.4,.4,sst(3,13,Math.max(0,e)));if(e<3){at(t.s,tmp);h=Math.min(h,tmp.y-.9)}if(t.s>905)h-=11*sst(905,950,t.s);const g=groundA(x,z);return[h,sst(9,3,moundA(x,z)-g),.55,.35+.4*fbm(x*.02,z*.02,2),1]},gmat);groups[1].add(T1);T1.receiveShadow=false;
    // 도시 바닥(성긴 격자). 길 둘레는 길보다 낮춘다
    const T2=grid(-3400,2300,-3700,2300,57,(x,z)=>{let h=groundA(x,z);const q=near(x,z,0,2562);if(q.d<190){at(q.s,tmp);h=mix(Math.min(h,tmp.y-7),h,sst(120,190,q.d))}const m=moundA(x,z)-groundA(x,z);const tq=x>-840&&x<190&&z>-520&&z<250?terrA(x,z):null;if(tq&&tq.s<=930)h=Math.min(h,tq.h-9);else h+=Math.max(0,m);if(q.s>2250&&q.d<190){at(q.s,tmp);h=mix(Math.min(h,tmp.y-7),h,sst(120,190,q.d))}return[h,sst(9,3,m),.4,.1,1]},gmat);groups[1].add(T2);
    const z0=-150,z1=966;
    // 길섶, 돌담, 비탈
    for(const d of[-1,1]){const eN=970,wl=s=>wallH(s,d)*sst(990,930,s),isW=s=>wallH(s,d)>.45;
      const near1=(s,x)=>sideH(s,d,x,(()=>{at(s,tmp);const u=d*((d>0?tmp.wr:tmp.wl)+x);return moundA(tmp.x+tmp.rx*u,tmp.z+tmp.rz*u)})())-(at(s,tmp),tmp.y);
      // 배수로가 있는 길섶
      c.flat(1,z0,eN,d,0,1.15,-.02,-.04,{c:[.62,.60,.56],d:[2]},{step:4,ts:3,ao:[.9,.7]});
      c.flat(1,z0,eN,d,1.15,1.9,-.04,.05,{c:[.8,.75,.65],d:[12]},{step:4,ts:3,ao:[.7,.8]});
      // 돌로 쌓은 옹벽: 산 쪽
      for(let s=z0;s<eN;s+=4)if(isW(s+2)){c.wall(1,s,s+4,d,1.9,-.1,q=>wl(q),{c:[1.05,1.0,.92],d:[11]},{x1:2.12,step:4,ts:3,ao:[.55,1]});c.flat(1,s,s+4,d,2.12,2.5,q=>wl(q),q=>wl(q)+.02,{c:[.62,.6,.55],d:[2]},{step:4,ts:3})}
      // 길 가까운 비탈: 격자보다 촘촘하게
      const xs=[1.9,3.4,5.5,8.5,12.5,17];const strip={P:[],K:[],I:[]};let n=0;for(let s=z0;s<=eN;s+=4){xs.forEach((x,i)=>{const xx=i===0&&isW(s)?2.4:x;let h=near1(s,xx);if(i===0)h=isW(s)?wl(s)-.05:0;if(i===5)h-=2.2;const p=pt(s,E(s,d,xx),0);at(s,tmp);strip.P.push(p[0],tmp.y+h,p[2]);strip.K.push(sst(800,930,s)*.7,.62,.75*(1-i*.12),1)});if(n)for(let i=0;i<5;i++){const a=(n-1)*6+i,b=a+1,e=n*6+i,f=e+1;if(d>0)strip.I.push(a,b,e, b,f,e);else strip.I.push(a,e,b, b,e,f)}n++}
      groups[1].add(groundMesh(strip.P,strip.K,strip.I,gmat));
      // 가드레일: 골짜기 쪽
      let run=0;for(let s=-40;s<800;s+=2){const on=!isW(s+1);if(on){const m={c:[.62,.63,.63],d:[1]},x=.75;for(const[h0,h1,a,b]of[[.42,.50,.0,.045],[.50,.57,.045,.0],[.57,.63,.0,.0],[.63,.70,.0,.045],[.70,.78,.045,.0]])c.wall(1,s,s+2,d,x+a,h0,h1,m,{x1:x+b,step:2,ts:2});c.wall(1,s,s+2,d,x+.05,.42,.78,{c:[.30,.30,.30],d:[1]},{out:1,step:2,ts:2});if((run++)%2===0){const p=pt(s,E(s,d,x+.14),-.1),F=frame(p[0],p[1],p[2],facing(s,d)),B=c.b(1,s);box(B,F,-.07,.07,0,.80,-.07,.07,{c:[.5,.5,.5],d:[1]});box(B,F,-.05,.05,.80,.92,-.02,.02,{c:d>0?[.9,.45,.02]:[.85,.85,.85],d:[0,40]},{faces:'fblr'})}}}
      // 나무. 벚나무는 길가에, 뒤로 소나무와 새잎 돋은 나무
      for(let s=z0+20;s<930;s+=r.r(6.2,8.8)){const v=vista(s,d),up=upside(s,d);if(v>.2){if(r()<.5){const x=r.r(10,16);tree(1,'cherry',s,E(s,d,x),r.r(.55,.8),{h:near1(s,x)-.6})}continue}if(s>760&&r()<.35)continue;const x=up>1.2?r.r(3.0,4.4):r.r(2.6,3.8);tree(1,r()<.86?'cherry':'street',s,E(s,d,x),r.r(.92,1.28),{h:near1(s,x)-.2})}
      for(let s=z0;s<900;s+=r.r(3.0,5.2)){const v=vista(s,d);const x=r.r(8,30),h=near1(s,x);if(v>.15)continue;tree(1,r.pick(['pine','pine','cherry','street']),s,E(s,d,x),r.r(.8,1.25),{h:h-.4})}
      // 개나리는 담 위에서 늘어지고, 진달래와 덤불은 비탈에
      for(let s=-60;s<900;s+=r.r(1.7,3.4)){const wv=wallH(s,d);if(vista(s,d)>.3&&r()<.6)continue;const k=fbm(s*.018+d*9,3.3,2);if(wv>.6){const kind=k>.46?'gaenari':r()<.3?'jindal':'shrub';const x=r.r(2.5,3.5);tree(1,kind,s,E(s,d,x),r.r(.75,1.25),{h:wl(s)-.15,t:[1,1,1],cy:.5})}else if(r()<.55)tree(1,r()<.4?'gaenari':'shrub',s,E(s,d,r.r(1.9,4.5)),r.r(.6,1.0),{h:near1(s,2.6)-.1,t:[1,1,1],cy:.5})}
      for(let s=-60;s<800;s+=r.r(.55,1.1)){const wv=isW(s),x=wv?r.r(2.4,6):r.r(1.4,5.5);tree(1,r()<.45?'dry':'grass',s,E(s,d,x),r.r(.7,1.35),{h:near1(s,x)-.03,t:[1,1,1],cy:.3})}
    }
    // 숲: 산을 덮는 먼 나무
    const F1=[],F2=[],F3=[];const R2=rng(9);for(let i=0;i<9000;i++){const x=R2.r(-880,560),z=R2.r(-560,560),m=moundA(x,z)-groundA(x,z);if(m<7+R2()*8)continue;const t=terrA(x,z);if(t.e<26||(t.e<70&&vista(t.s,t.d)>.3&&t.h>-99&&R2()<.72))continue;const k=fbm(x*.008+3,z*.008,3),q=R2.r(.75,1.1),rec=[x,t.h-.5,z,R2.r(.8,1.25),R2()*6.28,q];(k>.54?F1:k>.44&&R2()<.6?F3:F2).push(...rec)}
    for(const[l,a,w,h]of[[F1,12,9.6,8.4],[F2,13,7.6,9.6],[F3,14,7.4,9.2]])if(l.length){const m=forest(l,a,w,h,nat.mat);groups[1].add(m);sh.add(m,[2],nat.dm)}
    // N서울타워와 출발 광장
    {const p=pt(-84,-34,0);const y=moundA(p[0],p[2])+1.2;put(1,'namsan_tower',p[0],y-.5,p[2],facing(-60,-1)+.3,{s:0});
      c.flat(1,-120,-18,-1,2.2,30,.1,1.0,{c:C.one,d:[4]},{step:8,ts:2.4});c.flat(1,-120,6,1,2.0,9,.05,.05,{c:C.one,d:[4]},{step:8,ts:2.4})}
    if(S('gate')){const p=pt(26,0,0);c.b(1,26).add(S('gate'),mtx(p[0],p[1],p[2],along(26)))}
    // 케이블카
    if(M.cablecar){const a=[-245,moundA(-245,-330)+2,-330],b=[8,205,-28],P=part('cablecar','pylon');const ln=(o,n=26)=>{let p=null;for(let i=0;i<=n;i++){const t=i/n,q=[mix(a[0],b[0],t)+o,mix(a[1],b[1],t)+18-26*t*(1-t),mix(a[2],b[2],t)+o];if(p)c.wire(c.b(1,300),p,q,0,.035,1);p=q}};ln(-2.4);ln(2.4);const hd=Math.atan2(b[0]-a[0],b[2]-a[2]);
      for(const o of[-2.4,2.4]){const g=put(1,'cablecar',0,0,0,hd,{only:['main'],lv:[1,2]});movers.push(t=>{let k=((t*.0062*(o<0?1:-1)+(o<0?.55:.35))%1+1)%1;g.position.set(mix(a[0],b[0],k)+o,mix(a[1],b[1],k)+18-26*k*(1-k),mix(a[2],b[2],k)+o)})}}
    // 표지
    road(1,150,34,1,1.0);road(1,352,34,-1,1.0);road(1,548,35,1,1.0);road(1,745,31,1,1.0);road(1,60,30,-1,1.2);
  }
  await breathe();
  {// ---- 멀리 보이는 산
    const H1=hills([[-690,-2620,330,470,1.15],[-560,-2900,250,520,1.3],[-1050,-3000,220,480,1.3],[-1980,-1680,300,430,1.2],[-2250,-2150,250,520,1.3],[-1800,-1300,170,330,1.4]],-3300,600,-3900,-900,42,58,hmat,3,.75);groups[1].add(H1);
    const H2=hills([[-900,-7600,760,900,1.05],[-300,-7900,690,700,1.0],[-1900,-8000,600,1000,1.15],[900,-8300,610,1100,1.1],[2600,-7600,560,1300,1.2],[-3700,-7800,430,1500,1.3],[4600,-6800,420,1500,1.3]],-7000,7000,-9600,-5800,150,50,hmat,11,.9);groups[1].add(H2);
    const H3=hills([[-6200,2600,330,1500,1.3],[-5200,5600,520,1500,1.15],[-3000,7600,560,1700,1.15],[-7600,-900,260,1700,1.3],[-7200,-3200,240,1500,1.3]],-9600,0,-5200,9600,220,40,hmat,23,.5);groups[1].add(H3);
  }
  {// ---- 내려다보이는 도시: 상자 수천 개
    const R=rng(4242),B=c.b(1,-300),RAY=[1130,1206,1296,1400,1462,1530].map(s=>{const p=pt(s,0);return[p[0],p[2]]}),deny=(x,z)=>{if(moundA(x,z)-groundA(x,z)>5.5)return 1;const q=near(x,z,760,2420);if(q.d<(q.s>1090&&q.s<1520?92:q.s>1500&&q.s<1830?70:52))return 1;if(x>-920&&x<-470&&z<-1000&&z>-1650)return 1;for(const[a,b]of RAY){const dx=x-a,dz=z-b,f=-dx*.978-dz*.208,u=dx*-.208+dz*.978;if(f>0&&f<620&&Math.abs(u)<24)return 1}return 0};
    const cell=(x,z,sp,far)=>{x+=R.r(-.18,.18)*sp;z+=R.r(-.18,.18)*sp;if(deny(x,z))return;const g=groundA(x,z),dc=Math.hypot(x+560,z+780),core=Math.exp(-dc*dc/(620*620)),apt=fbm(x*.0016+5,z*.0016,2)>.57&&core<.4;const h=(apt?R.r(38,68):R.r(7,18)+core*R.r(0,1)**2*95+(R()<.05?R.r(20,60):0)),w=(apt?R.r(34,58):sp*R.r(.42,.80)),d=apt?12:sp*R.r(.40,.75),west=x<-735&&z>-1300&&z<-520,st=apt?R.i(8,9):h>45?R.pick([0,11,2,10,1]):R.pick([3,4,6,7,2,5,10]),ro=(fbm(x*.0012,z*.0012,2)-.5)*2.6+R.r(-.05,.05)+(R()<.5?1.571:0),F=frame(x,g-2,z,ro),[cw,ch]=CELL[st],nf=west?R.i(1,2):Math.max(1,Math.round(h/ch)),H=nf*ch+2,t=R.r(.75,1.15),m={c:[t,t*R.r(.95,1.02),t*R.r(.88,1.02)],d:[64+st,0,0,R.i(0,255)]};
      for(const[a,b,e,f]of[[-w/2,d/2,w/2,d/2],[w/2,d/2,w/2,-d/2],[w/2,-d/2,-w/2,-d/2],[-w/2,-d/2,-w/2,d/2]]){const n=Math.max(1,Math.round(Math.hypot(e-a,f-b)/cw));B.quad(F(a,0,b),F(e,0,f),F(e,H,f),F(a,H,b),[[0,0],[n/4,0],[n/4,nf/4],[0,nf/4]],m,null,[.5,.5,1,1])}
      const g2=R(),rc=g2<.55?C.greenroof.map(v=>v*R.r(.7,1.25)):g2<.8?[.28,.28,.27]:[.38,.36,.33];B.quad(F(-w/2,H,d/2),F(w/2,H,d/2),F(w/2,H,-d/2),F(-w/2,H,-d/2),[[0,0],[w/3,0],[w/3,d/3],[0,d/3]],{c:rc,d:[2]});if(!far&&R()<.8){const a=w*R.r(.12,.24),b=d*R.r(.12,.26),x0=R.r(-.22,.22)*w,z0=R.r(-.22,.22)*d;box(B,F,x0-a,x0+a,H,H+R.r(2.4,4),z0-b,z0+b,{c:[.42,.40,.37],d:[9]},{ts:4,top:{c:rc,d:[2]}})}};
    for(let x=-1700;x<420;x+=29)for(let z=-1900;z<700;z+=29)cell(x,z,29,0);for(let x=-3300;x<1500;x+=62)for(let z=-2600;z<2200;z+=62)if(x<-1700||x>420||z<-1900||z>700)cell(x,z,62,1);
    // 남서쪽 멀리 여의도와 강
    const f=(n,x,z,h)=>{const g=put(1,n,x,18,z,h,{shadow:0})};f('b63',-2300,1650,.9);f('parc1',-2700,1500,.6);f('ifc',-2640,1330,.6);f('lgtwin',-2780,1720,.7);f('fki',-2560,1450,.6);
  }
  await breathe();
  {// ---- 후암동: 벽돌 빌라가 늘어선 비탈
    for(const d of[-1,1]){c.walk(1,800,966,d,1.9,{braille:false});let s=812;while(s<952){const w=r.r(9,13.5);if(!(d<0&&s>925)){const st=r.pick([6,6,6,7,7,4]),nf=r.i(2,4),b=r()<.35;const q=c.shops(1,s+w/2,d,r.r(2.0,2.6),w,r.r(9,12),nf,st,b?{dens:.18,glow:.6}:{shop:undefined,dens:0,nosign:1,glow:.4});if(!b){/* 필로티 주차장이나 대문 */}}s+=w+r.r(.8,2.2)}
      for(let s=822;s<950;s+=26){const u=E(s,d,.5);const p=d>0?prop(1,s,'pole',u,{h:.1}):null}
    }
    // 전선
    let prev=null;for(let s=822;s<950;s+=26){const u=E(s,1,.5),now=[];for(const[o,h]of[[-.8,9.6],[0,9.7],[.8,9.6],[.25,8.2],[.2,7.7],[.3,7.3]])now.push(pt(s,u+o,h));if(prev)now.forEach((q,i)=>c.wire(c.b(1,s),prev[i],q,r.r(.5,1.0)));if(r()<.8){const q=pt(s+8,E(s+8,-1,2.2),7);c.wire(c.b(1,s),now[3],q,.5)}prev=now}
    for(let s=830;s<940;s+=r.r(12,24))tree(1,'cherry',s,E(s,-1,r.r(1.0,1.6)),r.r(.62,.82));
  }
  {// ---- 숭례문
    const s0=966,s1=1104,gx=-664,gz=-484;at(1031,tmp);const gy=tmp.y-.1;put(1,'sungnyemun',gx,gy,gz,.12,{s:1030});
    c.walk(1,966,1104,1,s=>mix(2.2,6.5,sst(966,1000,s)));c.walk(1,966,1104,-1,s=>mix(2.2,3.6,sst(966,1000,s)));
    // 문을 둘러싼 돌 마당과 잔디
    for(const d of[-1,1])c.flat(1,936,968,d,1.8,30,.16,.12,{c:C.one,d:[2]},{step:4,ts:3});c.flat(1,968,1104,-1,3.4,26,.18,.10,{c:C.one,d:[4]},{step:4,ts:2.4});c.flat(1,984,1090,-1,26,74,.10,-.1,{c:C.one,d:[4]},{step:6,ts:2.4});c.flat(1,960,1104,1,6.4,34,.2,.2,{c:C.one,d:[4]},{step:4,ts:2.4});
    for(const[a,b]of[[-31,10],[-34,-4],[-24,-19],[4,-20],[26,-17]])treeXZ(1,'pine',gx+a,gy,gz+b,r.r(.75,.95));for(let i=0;i<34;i++){const a=i/34*6.28;treeXZ(1,'box',gx+Math.cos(a)*r.r(34,37),gy,gz+Math.sin(a)*r.r(22,25),.9,{t:[1,1,1],cy:.5})}
    for(let i=0;i<9;i++){const x=gx-12+i*3;L.add(x,gy+.4,gz+11,[1,.72,.42],9,{nx:0,nz:-1,ny:.6,reach:18})}
    // 둘레 건물
    c.office(1,978,1,14,30,26,13,2);c.office(1,1022,1,13,38,30,21,-1,{glass:G('#5f7f8c')});c.office(1,1070,1,13,34,30,17,1);c.office(1,1102,1,14,24,28,24,11);
    for(const[x,z,h,w,d,nf,st]of[[-742,-452,1.35,40,26,18,0],[-752,-508,1.5,42,30,24,-1],[-722,-556,1.0,36,26,14,2],[-712,-408,2.2,34,24,12,3],[-676,-392,2.9,26,18,7,5]])c.office(1,1010,-1,0,w,d,nf,st,{p:[x,0,z],y:gy-.6,h});
  }
  await breathe();
  {// ---- 세종대로: 시청, 광장, 동상, 세종문화회관
    const a=1104,b=1506;c.walk(1,a,b,1,7.5);c.flat(1,a,b,1,7.4,46,.28,.2,{c:C.one,d:[4]},{step:12,ts:2.4});c.walk(1,a,b,-1,3.2);c.flat(1,a,1196,-1,3.1,40,.2,.15,{c:C.one,d:[16]},{step:12,ts:1.2});c.flat(1,1196,b,-1,3.1,30,.2,.2,{c:[1.12,1.1,1.06],d:[4]},{step:12,ts:2.4});c.flat(1,1196,b,-1,30,62,.2,.2,{c:[.85,.84,.82],d:[4]},{step:12,ts:2.4});
    // 오른쪽
    {const p=pt(1136,E(1136,1,44),.2);put(1,'cityhall',p[0],p[1],p[2],facing(1136,1),{s:1136});c.flat(1,1108,1166,1,9,36,.30,.30,{c:[1,1,1],d:[13]},{step:8,ts:2});for(const s of[1106,1118,1130,1142,1154,1166])tree(1,'pine',s,E(s,1,8.6),.8)}
    {const p=pt(1230,E(1230,1,46),.2);put(1,'kyobo',p[0],p[1],p[2],facing(1230,1),{s:1230})}
    c.office(1,1192,1,12,36,30,18,1);c.office(1,1290,1,11,42,32,14,1,{stone:[.62,.60,.55]});c.office(1,1336,1,11,38,30,20,0);c.office(1,1384,1,11,44,34,12,-2,{glass:G('#6c7f86')});c.office(1,1432,1,12,38,30,15,2);c.office(1,1476,1,16,34,30,9,1);
    for(const[s,x,nf]of[[1200,64,22],[1270,78,26],[1330,70,24],[1400,76,18],[1450,70,20],[1160,92,28]])c.office(1,s,1,x,38,28,nf,r.pick([0,11,-1,10]));
    // 왼쪽: 덕수궁 돌담, 세종문화회관, 관공서
    {const g=part('gung_wall');if(g)for(let s=1114;s<1192;s+=10){const p=pt(s+5,E(s+5,-1,5.4),.1);c.b(1,s).add(g,mtx(p[0],p[1],p[2],facing(s+5,-1)))}for(let s=1112;s<1194;s+=r.r(6,9))tree(1,r()<.5?'cherry':'street',s,E(s,-1,r.r(9,13)),r.r(.9,1.15));for(let i=0;i<14;i++)tree(1,r.pick(['pine','street','cherry']),r.r(1108,1192),E(1150,-1,r.r(16,36)),r.r(.8,1.2))}
    for(const[s,x,nf,st]of[[1120,52,13,11],[1164,70,11,0]])c.office(1,s,-1,x,40,28,nf,st);
    {const p=pt(1338,E(1338,-1,60),.2);put(1,'sejongcenter',p[0],p[1],p[2],facing(1338,-1),{s:1338})}
    c.office(1,1256,-1,38,38,30,13,-1,{glass:G('#54707d')});c.office(1,1434,-1,38,46,30,10,1,{stone:[.6,.58,.54]});c.office(1,1482,-1,40,34,30,7,2);for(const[s,x,nf]of[[1244,84,7],[1440,96,6]])c.office(1,s,-1,x,40,28,nf,r.pick([0,11,10,-1]));
    // 동상
    {const p=pt(1236,E(1236,-1,13),.2);put(1,'yi_statue',p[0],p[1],p[2],along(1236),{s:1236});const q=pt(1378,E(1378,-1,14),.2);put(1,'sejong_statue',q[0],q[1],q[2],along(1378),{s:1378});for(const[P,s]of[[p,1236],[q,1378]])for(const u of[-6,6]){const w=pt(s-9,E(s-9,-1,13)+u,.6);L.add(w[0],w[1],w[2],[1,.80,.52],14,{reach:16})}}
    // 가로수, 가로등, 소품
    for(let s=1114;s<1498;s+=9.5){if(s<1200||s>1222)tree(1,'street',s,E(s,1,2.4),r.r(.92,1.1));if(s>1204)tree(1,'street',s+3,E(s,-1,1.8),r.r(.80,1.0));if(s>1200&&s<1490&&r()<.7)tree(1,r()<.4?'cherry':'street',s,E(s,-1,r.r(22,28)),r.r(.7,1.0))}
    for(let s=1112;s<1505;s+=32)for(const d of[-1,1]){prop(1,s,'lamp_big',E(s,d,.75));c.lamp(s,E(s,d,-1.2),9.6,70)}
    for(const s of[1200,1296,1410])for(const d of[-1,1]){const p=pt(s-5.2,E(s-5.2,d,.6),.15);propAt(1,s,'signal',p[0],p[1],p[2],along(s)+(d<0?Math.PI:0));if(d>0)propAt(1,s,'signal_green',p[0],p[1],p[2],along(s))}
    road(1,1118,18,1,1.4);road(1,1400,19,1,1.4);
    for(const s of[1212,1300,1415])for(const d of[-1,1])prop(1,s,'parasol',E(s,d,2.6));for(let s=1120;s<1500;s+=38){prop(1,s,'bench',E(s,1,5.8));prop(1,s+9,'planter',E(s,-1,5.0))}prop(1,1322,'busstop',E(1322,1,2.0));prop(1,1182,'subway',E(1182,1,4.6),{r:along(1182)});prop(1,1260,'bikes',E(1260,1,3.6),{r:facing(1260,1)});
  }
  await breathe();
  // ---- 광화문
  {const s=1504;at(s,tmp);const fx=tmp.fx,fz=tmp.fz,rx=tmp.rx,rz=tmp.rz,h=along(s),D0=80,gx=tmp.x+fx*D0,gz=tmp.z+fz*D0,gy=tmp.y-3.4,off=(a,b)=>[gx+rx*a+fx*b,gz+rz*a+fz*b];
    put(1,'gwanghwamun',gx,gy,gz,h,{s:1504,sc:1.25});put(1,'palace_back',gx,gy,gz,h,{s:1504});const B=c.b(1,1520),W1=part('gung_wall');W.gate=[gx,gy,gz,h];
    // 문 앞 바닥
    const F=frame(gx,gy,gz,h);B.quad(F(-150,.02,34),F(26,.02,34),F(26,.02,-6),F(-150,.02,-6),[[0,0],[73,0],[73,17],[0,17]],{c:C.one,d:[4]},[24,4]);
    B.quad(F(-13,.75,22),F(13,.75,22),F(13,.75,8),F(-13,.75,8),[[0,0],[10.8,0],[10.8,5.8],[0,5.8]],{c:[1.05,1.02,.97],d:[4]},[6,4]);box(B,F,-13,13,0,.75,8,22,{c:[1,1,1],d:[3]},{faces:'flr',ts:4});
    for(const x of[-17.5,17.5]){const p=F(x,0,24);put(1,'haechi',p[0],p[1],p[2],h+(x<0?.2:-.2),{s:1504,sc:1.35,mx:x>0?-1:1})}
    if(W1){for(let i=0;i<11;i++){const p=off(35.2+i*12.5,0);B.add(W1,mtx(p[0],gy-i*.05,p[1],h,1.25))}for(let i=0;i<16;i++){const p=off(-35.2-i*12.5,0);B.add(W1,mtx(p[0],gy,p[1],h,1.25))}for(let i=0;i<20;i++){const p=off(166,6+i*12.5);B.add(W1,mtx(p[0],gy-.5,p[1],h+Math.PI/2,1.25))}}
    {const p=off(166,-8);put(1,'dongsipjagak',p[0],gy-1.2,p[1],h,{s:1690})}
    // 궁 안의 나무와 뒤쪽
    for(let i=0;i<150;i++){const a=r.r(-200,155),b=r.r(12,240);if(Math.abs(a)<64&&b<240)continue;const p=off(a,b);treeXZ(1,r.pick(['cherry','cherry','pine','street','street']),p[0],gy-.3,p[1],r.r(.8,1.35))}for(let i=0;i<30;i++){const a=(r()<.5?-1:1)*r.r(28,150),p=off(a,r.r(5,10));treeXZ(1,r()<.6?'cherry':'pine',p[0],gy-.3,p[1],r.r(.9,1.25))}
    // 투광등
    for(let x=-150;x<160;x+=6)if(Math.abs(x)>26){const p=off(x,-3.4);L.add(p[0],gy+.4,p[1],[1,.70,.38],3.2,{reach:9})}for(let i=0;i<9;i++){const p=off(-18+i*4.5,-12);L.add(p[0],gy+1,p[1],[1,.74,.44],10,{reach:14})}
    // 왼쪽으로 이어지는 사직로
    const J=(a,b,y)=>{const p=off(a,b);return[p[0],gy+y,p[1]]};B.quad(J(-190,-46,.06),J(-13,-46,.10),J(-13,-24,.10),J(-190,-24,.06),[[0,0],[88,0],[88,11],[0,11]],{c:C.one,d:[15]},[20,3]);for(let x=-186;x<-16;x+=8)for(const y of[-39,-31])B.quad(J(x,y-.07,.09),J(x+3,y-.07,.09),J(x+3,y+.07,.09),J(x,y+.07,.09),[[0,0],[1,0],[1,1],[0,1]],{c:[.75,.74,.7],d:[0]});for(const y of[-35.2,-34.8])B.quad(J(-186,y-.07,.09),J(-16,y-.07,.09),J(-16,y+.07,.09),J(-186,y+.07,.09),[[0,0],[1,0],[1,1],[0,1]],{c:[.70,.40,.05],d:[0]});
    c.walk(1,1506,1580,1,s=>mix(7.5,4.5,sst(1506,1560,s)));c.flat(1,1506,1576,1,4.4,30,.22,.2,{c:C.one,d:[4]},{step:4,ts:2.4});c.walk(1,1512,1580,-1,s=>mix(3.2,5,sst(1506,1560,s)));c.flat(1,1512,1580,-1,3.2,17,.15,-.05,{c:C.one,d:[4]},{step:4,ts:2.4});
    c.office(1,1536,1,22,34,26,11,1);for(const s of[1508,1540,1572]){prop(1,s,'lamp_big',E(s,-1,.75));c.lamp(s,E(s,-1,-1.2),9.6,70)}for(let s=1512;s<1580;s+=3)prop(1,s,'bollard',E(s,-1,.6));
    L.add(...pt(1545,0,10),C.lamp,60,{down:1});
  }
  {// ---- 율곡로와 안국동: 왼쪽은 궁 담장, 오른쪽은 한옥과 낮은 건물
    c.walk(1,1576,1822,1,4.2);c.walk(1,1576,1822,-1,5);c.flat(1,1576,1700,-1,4.9,17,.24,.1,{c:C.one,d:[16]},{step:6,ts:1.2});c.flat(1,1700,1822,-1,4.9,22,.24,.2,{c:C.one,d:[2]},{step:4,ts:3});c.flat(1,1576,1822,1,4.1,24,.22,.2,{c:C.one,d:[2]},{step:4,ts:3});
    for(let s=1584;s<1700;s+=8.5)tree(1,'cherry',s,E(s,-1,1.6),r.r(.95,1.2));for(let s=1590;s<1820;s+=11)tree(1,'street',s,E(s,1,1.3),r.r(.7,.9));
    let i=0;for(const[s,k]of[[1592,'hanok_a'],[1610,'hanok_c'],[1629,'hanok_b'],[1660,'hanok_a'],[1676,'hanok_b']]){const g=part(k);const p=pt(s,E(s,1,9.2),.1);if(g){c.b(1,s).add(g,mtx(p[0],p[1],p[2],facing(s,1)));for(const o of[-3,0,3]){const q=pt(s+o,E(s+o,1,3.8),2.2);L.add(q[0],q[1],q[2],[1,.70,.38],6,{reach:9})}}}
    c.shops(1,1644,1,4.4,11,12,3,3,{dens:.4});for(const[s,w,nf,st]of[[1692,14,4,5],[1707,13,5,2]])c.shops(1,s,1,4.6,w,14,nf,st,{dens:.35});
    // 굽이 안쪽과 바깥쪽
    for(const[s,w,nf,st]of[[1716,18,5,1],[1738,17,6,7],[1758,17,5,5]])c.shops(1,s,-1,7.5,w,14,nf,st,{dens:.4});for(const[s,w,nf,st,d]of[[1772,14,5,3,1],[1788,13,6,4,1],[1803,14,7,2,1],[1777,15,6,4,-1],[1794,15,5,3,-1],[1811,15,7,5,-1]])c.shops(1,s,d,4.6,w,15,nf,st,{dens:.6});
    for(const[s,d,x,nf]of[[1610,1,34,12],[1650,1,38,16],[1690,1,40,14],[1740,-1,38,15],[1790,1,34,18],[1800,-1,36,16]])c.office(1,s,d,x,30,24,nf,r.pick([0,2,10,11,1]));
    for(let s=1592;s<1820;s+=30)for(const d of[-1,1]){prop(1,s,'lamp_big',E(s,d,.7));c.lamp(s,E(s,d,-1),9.6,62)}road(1,1598,21,1,1.0);
  }
  await breathe();
  {// ---- 종로: 간판의 거리
    const a=1822,b=2312;c.walk(1,a,2300,1,s=>mix(4.4,5.2,sst(1822,1850,s))*mix(1,.62,sst(2230,2260,s)));c.walk(1,a,2300,-1,s=>5.2*mix(1,.62,sst(2230,2260,s)));
    {const p=pt(1872,E(1872,-1,42),.2);put(1,'jongno_tower',p[0],p[1],p[2],facing(1872,-1)+.35,{s:1872});c.flat(1,1826,1912,-1,5.1,34,.28,.25,{c:C.one,d:[4]},{step:4,ts:2.4})}
    {const p=pt(1886,E(1886,1,22),.4);put(1,'bosingak',p[0],p[1],p[2],facing(1886,1),{s:1886});c.flat(1,1850,1916,1,5.1,40,.28,.4,{c:C.one,d:[4]},{step:4,ts:2.4});for(const s of[1862,1868,1904,1910])tree(1,'pine',s,E(s,1,r.r(9,13)),.75);const h=facing(1886,1);if(part('gung_wall'))for(const s of[1858,1914]){}}
    // 상가: 네 층에서 일곱 층, 틈 없이
    for(const d of[-1,1]){let s=d>0?1918:1914;while(s<2246){const first=s<1920,w=r.r(7.5,14.5),nf=r.i(3,7),st=r.pick([3,3,4,4,2,5,7,10]);if(!(d>0&&s>2196&&s<2204))c.shops(1,s+w/2,d,5.4,w,r.r(13,17),nf,st,{dens:.92,glow:1.15,blank:first?false:undefined});s+=w+(r()<.14?r.r(2.5,4):.12)}
      c.flat(1,1912,2250,d,5.1,7,.25,.25,{c:C.one,d:[16]},{step:8,ts:1.2});
      for(let s=1930;s<2240;s+=r.r(30,46))c.office(1,s,d,r.r(24,34),r.r(24,34),22,r.i(9,20),r.pick([0,2,3,10,11,1]),{lob:6})}
    for(const[s,d,w,nf,st]of[[1838,1,14,6,4],[2256,1,9,4,3],[2268,1,8,3,4],[2252,-1,16,6,2],[2272,-1,18,5,5],[2292,-1,15,4,4]])c.shops(1,s,d,3.4,w,13,nf,st,{dens:.9,blank:false});
    for(let s=1836;s<2300;s+=27)for(const d of[-1,1]){prop(1,s+(d>0?0:13),'lamp_big',E(s,d,.7));c.lamp(s+(d>0?0:13),E(s,d,-1),9.6,56)}
    for(let s=1930;s<2240;s+=13.5)for(const d of[-1,1])if(r()<.75)tree(1,'street',s+d*3,E(s,d,1.25),r.r(.58,.76));
    for(let s=2096;s<2200;s+=9.5){prop(1,s,'pojangmacha',E(s,1,2.4));const p=pt(s,E(s,1,2.0),2.0);L.add(p[0],p[1],p[2],[1,.55,.22],22,{reach:13})}
    prop(1,1990,'busstop',E(1990,-1,2.0));prop(1,1850,'subway',E(1850,1,3.4),{r:along(1850)+Math.PI});for(let s=1925;s<2240;s+=r.r(8,17)){const d=r()<.5?-1:1;prop(1,s,r.pick(['utilbox','bin','bench','planter','kiosk','cone','bikes']),E(s,d,r.r(.8,1.3)))}
    for(const s of[1846,1970,2078,2230])for(const d of[-1,1]){const p=pt(s-5.2,E(s-5.2,d,.6),.15);propAt(1,s,'signal',p[0],p[1],p[2],along(s)+(d<0?Math.PI:0));if(d>0){propAt(1,s,'signal_green',p[0],p[1],p[2],along(s));L.add(...pt(s-5.6,2,5.6),[.1,1,.55],7,{reach:12})}}
    // 길을 가로지르는 현수막과 전선
    for(const[s,q]of[[1950,49],[2052,56],[2150,63]]){if(!signRect(q))continue;const p=pt(s,0,6.3),F=frame(p[0],p[1],p[2],along(s));c.sign(c.b(1,s),F,q,0,0,0,7,{th:.02,back:1,lit:0});for(const d of[-1,1]){c.wire(c.b(1,s),pt(s,E(s,d,5.4),7.6),F(d*3.5*(1),.9,0),.1);c.wire(c.b(1,s),pt(s,E(s,d,5.4),6.2),F(d*3.5,.1,0),.1)}}
    road(1,1935,20,1,1.0);road(1,2188,22,1,1.0);
  }
  {// ---- 남산3호터널
    const s=2336,p=pt(s,0,-.05);put(1,'tunnel_portal',p[0],p[1],p[2],along(s),{s});c.walk(1,2300,2334,1,2.2,{braille:false});c.walk(1,2300,2334,-1,2.2,{braille:false});for(const d of[-1,1])c.flat(1,2296,2336,d,2.1,26,.2,.5,{c:C.one,d:[2]},{step:4,ts:3});
    // 입구 위의 산
    at(s,tmp);const cx=tmp.x+tmp.fx*95,cz=tmp.z+tmp.fz*95,by=tmp.y;const T3=grid(cx-170,cx+170,cz-105,cz+150,8.5,(x,z)=>{const dx=x-tmp.x,dz=z-tmp.z,f=dx*tmp.fx+dz*tmp.fz,u=Math.abs(dx*tmp.rx+dz*tmp.rz);let h=by-6+62*sst(4,115,f)*Math.exp(-((u/125)**2))+(fbm(x*.02,z*.02,3)-.5)*14*sst(5,60,f);if(u<34&&f>3&&f<46)h=Math.max(h,by+12.4);else if(f<=3)h=by-7;return[h,sst(0,-5,h-by),.5,.3,1]},gmat,(x,z)=>{const dx=x-tmp.x,dz=z-tmp.z;return dx*tmp.fx+dz*tmp.fz<9&&Math.abs(dx*tmp.rx+dz*tmp.rz)<40});groups[1].add(T3);
    const FL=[];const R=rng(5);for(let i=0;i<700;i++){const f=R.r(30,210),u=R.r(-150,150);const x=tmp.x+tmp.fx*f+tmp.rx*u,z=tmp.z+tmp.fz*f+tmp.rz*u,h=by-6+62*sst(4,115,f)*Math.exp(-((u/125)**2));if(h<by+8)continue;FL.push(x,h-.6,z,R.r(.8,1.2),R()*6.28,R.r(.7,1))}const m=forest(FL,13,7.6,9.6,nat.mat);groups[1].add(m);
    for(let s=2300;s<2336;s+=16)for(const d of[-1,1]){prop(1,s,'lamp_big',E(s,d,.7));c.lamp(s,E(s,d,-1),9.6,56)}road(1,2316,32,1,.9);
  }
  await breathe();

  // ================= 2막 =================
  const wmat=waterMat();W.water=wmat;const YW=-3;   // 강물 높이
  const groundB=(x,z)=>z<-566?18+(-566-z)*.02:z<-105?-16:z<-60?mix(-9,10,sst(-105,-62,z)):clamp(12-(x+300)*.008,2.2,12);
  {// ---- 땅과 강
    const N2=(x,z)=>near(x,z,2500,LEN);const lake=(x,z)=>sst(180,210,x)*sst(560,520,x)*sst(22,34,z)*sst(118,106,z);
    const T4=grid(-3000,3000,-2600,2600,44,(x,z)=>{let h=groundB(x,z);const q=N2(x,z);if(q.d<150&&!(q.s>2600&&q.s<3056)){at(q.s,tmp);h=mix(Math.min(h,tmp.y-6),h,sst(80,150,q.d))}return[h,z>-60||z<-566?1:.2,.6,.2,.6]},gmat);groups[2].add(T4);
    const g=new T.PlaneGeometry(9000,470,1,1).rotateX(-Math.PI/2);const w=new T.Mesh(g,wmat);w.position.set(0,YW,-333);w.renderOrder=2;groups[2].add(w);
    // 석촌호수
    const g2=new T.PlaneGeometry(400,92,1,1).rotateX(-Math.PI/2),w2=new T.Mesh(g2,wmat);w2.position.set(370,-1.2,70);w2.renderOrder=2;groups[2].add(w2);
    // 강변 비탈과 둔치
    const T5=grid(-1500,700,-118,-44,7.4,(x,z)=>{const q=N2(x,z);at(q.s,tmp);const e=q.d-tmp.wr,rd=q.s>3070&&q.s<3640;const top=rd?tmp.y-.35:mix(9,11,.5);let h=z<-98?-5:z<-84?-1.0+(z+98)*.05:mix(-.3,top,sst(-84,-52,z));if(rd){const k=tmp.y-.2-Math.max(0,e-2.2)*.42;h=Math.max(Math.min(h,k),z<-98?-5:-1.0)}if(q.d<tmp.wr+2.2)h=Math.min(h,tmp.y-1.5);if(q.s>2990&&q.s<3080&&q.d<14)h=Math.min(h,tmp.y-3);return[h,0,.9,.35,.4]},gmat);groups[2].add(T5);
  }
  {// ---- 터널 속: 흰 타일 벽, 둥근 천장, 줄지은 등
    const a=2334,b=2566,R0=5.0;const B=s=>c.b(s<SWAP?1:2,s);const prof=[];const n=9;prof.push([-1.05-4.3,.0]);const sec=s=>{at(s,tmp);const w=Math.max(tmp.wl,4.2)+.95,o=[[-w,.12],[-w,2.6]];for(let i=1;i<8;i++){const t=Math.PI*(1-i/8);o.push([Math.cos(t)*w,2.6+Math.sin(t)*3.7])}o.push([w,2.6],[w,.12]);return o};
    for(let act=1;act<=2;act++){const s0=act===1?a:SWAP-40,s1=act===1?SWAP+30:b;for(let s=s0;s<s1-.1;s+=3.5){const e=Math.min(s1,s+3.5),p=sec(s),q=sec(e),bt=c.b(act,s);for(let i=0;i<p.length-1;i++){const low=i===0||i===p.length-2,m=low?{c:[1,1,1],d:[20]}:{c:[.36,.35,.33],d:[2]},ts=low?1:3;const dn=pt(s,...p[i]),up=pt(s,...p[i+1]),un=pt(e,...q[i+1]),d2=pt(e,...q[i]);
          bt.quad(dn,d2,un,up,[[s/ts,low?p[i][1]:i],[e/ts,low?p[i][1]:i],[e/ts,low?p[i+1][1]:i+1],[s/ts,low?p[i+1][1]:i+1]],m,null,.0)}
        for(const d of[-1,1]){c.wall(act,s,e,d,0,-.05,.22,{c:[.6,.58,.54],d:[2]},{step:4,ts:3,ao:[0,0]});c.flat(act,s,e,d,0,1.0,.22,.22,{c:[.55,.53,.5],d:[2]},{step:4,ts:3,ao:[0,0]})}}
      for(let s=s0+3;s<s1;s+=7)for(const u of[-1.7,1.7]){const p=pt(s,u,6.02),F=frame(p[0],p[1],p[2],along(s));box(c.b(act,s),F,-.16,.16,-.1,0,-1.5,1.5,{c:[1,.80,.52],d:[0,255]},{faces:'fblru'})}}
    for(let s=a+3;s<b;s+=7)for(const u of[-1.7,1.7]){const p=pt(s,u,5.6);L.add(p[0],p[1],p[2],[1,.80,.55],15,{reach:10.5})}
    for(const s of[2380,2440,2500])for(const d of[-1]){const p=pt(s,0,5.2),F=frame(p[0],p[1],p[2],along(s));c.sign(c.b(s<SWAP?1:2,s),F,32,3.1,-.6,0,.9,{th:.06,lit:.4})}
    // 나오는 쪽 입구
    {const s=2566,p=pt(s,0,-.05);const h=along(s)+Math.PI;put(2,'tunnel_portal',p[0],p[1],p[2],h,{s});at(s,tmp);const by=tmp.y,F0={...tmp};const T3=grid(-760,760,-1180,-566,17,(x,z)=>{const dx=x-F0.x,dz=z-F0.z,f=-(dx*F0.fx+dz*F0.fz),u=dx*F0.rx+dz*F0.rz;const r1=Math.hypot(x-40,z+920)/300;let h=by-5+150*Math.exp(-r1*r1)*sst(0,60,f)+(fbm(x*.014,z*.014,3)-.5)*16*sst(10,70,f);if(Math.abs(u)<34&&f>3&&f<46)h=Math.max(h,by+12.4);else if(f<=4)h=by-8;return[h,sst(12,4,h-by),.5,.3,1]},gmat,(x,z)=>{const dx=x-F0.x,dz=z-F0.z;return -(dx*F0.fx+dz*F0.fz)<17&&Math.abs(dx*F0.rx+dz*F0.rz)<40});groups[2].add(T3);
      const FL=[],FC=[],R=rng(6);for(let i=0;i<4200;i++){const x=R.r(-560,640),z=R.r(-1170,-572),f=-((x-F0.x)*F0.fx+(z-F0.z)*F0.fz),r1=Math.hypot(x-40,z+920)/300,h=by-5+150*Math.exp(-r1*r1)*sst(0,60,f);if(h<by+13||f<26)continue;(R()<.3?FC:FL).push(x,h-.6,z,R.r(.8,1.25),R()*6.28,R.r(.7,1))}for(const[l,ce,w,hh]of[[FL,13,7.6,9.6],[FC,12,9.6,8.4]]){const m=forest(l,ce,w,hh,nat.mat);groups[2].add(m)}
      put(2,'namsan_tower',40,by+142,-920,.6,{lv:[2]})}
    for(const d of[-1,1]){c.walk(2,2566,2606,d,2.6,{braille:false});c.flat(2,2566,2608,d,2.5,30,.2,-1.,{c:C.one,d:[2]},{step:5,ts:3});prop(2,2580,'lamp_big',E(2580,d,.7));c.lamp(2580,E(2580,d,-1),9.6,60)}road(2,2574,23,1,.9);
  }
  await breathe();
  {// ---- 한강 다리
    const g=part('hangang_span'),rl=part('hangang_span','rail');for(let i=0;i<7;i++){const s=2636+i*64,p=pt(s,0,-.02);at(s,tmp);if(g){const m=mtx(p[0],p[1],p[2],along(s));const pit=new T.Matrix4().makeRotationX(-Math.atan(tmp.g));c.b(2,s).add(g,m.multiply(pit))}}
    for(const d of[-1,1]){c.wall(2,2604,3052,d,0,-.02,.2,{c:[.62,.60,.56],d:[2]},{step:16,ts:3});c.flat(2,2604,3052,d,0,3.6,.2,.2,{c:[.8,.8,.8],d:[16]},{step:16,ts:1.2});if(rl)for(let s=2606;s<3052;s+=4){const p=pt(s,E(s,d,3.4),.2);c.b(2,s).add(rl,mtx(p[0],p[1],p[2],along(s)))}}
    for(let s=2620;s<3052;s+=32)for(const d of[-1,1]){const p=pt(s,E(s,d,.4),.2),F=frame(p[0],p[1],p[2],facing(s,d)),B=c.b(2,s);box(B,F,-.07,.07,0,8.6,-.07,.07,{c:[.22,.24,.25],d:[1]},{faces:'fblr'});box(B,F,-.06,.06,8.5,8.62,0,1.7,{c:[.22,.24,.25],d:[1]},{faces:'lrtu'});box(B,F,-.16,.16,8.40,8.50,.9,1.8,{c:[1,.78,.50],d:[0,255]},{faces:'fblru'});c.lamp(s,E(s,d,-1.1),8.6,62,[1,.74,.44])}
    // 다른 다리, 유람선
    for(const[x,z,h]of[[-1050,-333,1.571],[-1900,-340,1.571],[820,-330,1.571],[1750,-335,1.571]])put(2,'bridge_far',x,16,z,h,{shadow:0});
    for(const[x,z,h,v]of[[-240,-300,1.3,2.2],[330,-250,-1.75,-1.8]]){const m=put(2,'cruise',x,YW,z,h,{shadow:0});if(m){const b=[x,z];movers.push(t=>{const k=((t*v)%1400+1400)%1400-(v>0?500:900);m.position.set(b[0]+Math.sin(h)*0+k,YW+Math.sin(t*.7)*.06,b[1])});m.rotation.y=v>0?1.571:-1.571;L.add(x,4,z,[1,.8,.5],40)}}
  }
  {// ---- 강 건너와 먼 도시: 밤 불빛
    const R=rng(777),B=c.b(2,8000),bx=(x,z,w,d,h,st,ro,y)=>{const F=frame(x,y-3,z,ro),[cw,ch]=CELL[st],nf=Math.max(2,Math.round(h/ch)),H=nf*ch+3,t=R.r(.7,1.05),m={c:[t,t,t*R.r(.9,1.02)],d:[64+st,0,0,R.i(0,255)]};for(const[a,b,e,f]of[[-w/2,d/2,w/2,d/2],[w/2,d/2,w/2,-d/2],[w/2,-d/2,-w/2,-d/2],[-w/2,-d/2,-w/2,d/2]]){const n=Math.max(1,Math.round(Math.hypot(e-a,f-b)/cw));B.quad(F(a,0,b),F(e,0,f),F(e,H,f),F(a,H,b),[[0,0],[n/4,0],[n/4,nf/4],[0,nf/4]],m,null,[.5,.5,1,1])}B.quad(F(-w/2,H,d/2),F(w/2,H,d/2),F(w/2,H,-d/2),F(-w/2,H,-d/2),[[0,0],[w/3,0],[w/3,d/3],[0,d/3]],{c:C.greenroof.map(v=>v*R.r(.6,1.2)),d:[2]})};
    // 북쪽 강변
    for(let x=-2600;x<2600;x+=R.r(34,70))for(let k=0;k<4;k++){const z=-610-k*R.r(60,95);if(Math.abs(x-20)<(k<1?70:380)&&k<4&&z>-1200)if(Math.abs(x-20)<60||k>0)continue;const apt=R()<.55;bx(x+R.r(-12,12),z,apt?R.r(34,54):R.r(18,34),apt?12:R.r(16,30),apt?R.r(34,66):R.r(12,44)+(R()<.12?R.r(30,90):0),apt?R.i(8,9):R.pick([0,1,2,10,11,5]),R.r(-.12,.12)+(R()<.3?1.57:0),18+k*3)}
    // 남쪽: 여의도 안쪽과 그 뒤
    const deny=(x,z)=>{const q=near(x,z,3040,LEN);if(q.d<62)return 1;if(z<20&&x<150)return 1;if(x<-20&&x>-470&&z>-10&&z<130)return 1;if(z<200&&z>-90&&x>-100&&x<760)return 1;if(Math.abs(x-748)<120&&Math.abs(z-150)<130)return 1;if(z<330&&x>-520&&x<-140)return 1;return 0};
    for(let x=-2400;x<2600;x+=52)for(let z=-40;z<1500;z+=56){if(R()<(z>800?.35:.12))continue;const X=x+R.r(-10,10),Z=z+R.r(-10,10);if(deny(X,Z))continue;const apt=R()<.5;bx(X,Z,apt?R.r(36,56):R.r(20,34),apt?12:R.r(18,30),apt?R.r(40,86):R.r(14,48)+(R()<.10?R.r(40,120):0),apt?R.i(8,9):R.pick([0,1,2,10,11,3]),R.r(-.1,.1)+(R()<.25?1.57:0),groundB(X,Math.max(Z,0)))}
    const H4=hills([[-1200,5200,600,1000,1.1],[-300,5600,480,900,1.2],[-2600,5600,420,1100,1.2],[900,5900,430,1200,1.2],[2600,5700,380,1100,1.2]],-5200,5200,3800,7600,150,10,hmat,31,.8);groups[2].add(H4);
    const H5=hills([[-900,-6400,740,900,1.05],[-300,-6700,680,700,1.0],[900,-7000,590,1100,1.1],[2600,-6600,540,1300,1.2],[-2900,-6700,420,1500,1.3],[4600,-5600,420,1500,1.3]],-7000,7000,-8300,-4700,170,20,hmat,11,.9);groups[2].add(H5);
    put(2,'b63',112,9,-6,.35,{s:3200});
  }
  await breathe();
  {// ---- 여의도 벚꽃길
    const a=3052,b=3812;c.walk(2,a,b,1,3.2,{c:[1.05,.98,.92]});c.walk(2,a,b,-1,3.4,{c:[1.05,.98,.92]});c.flat(2,a,b,-1,3.3,11,.2,-.3,{c:[.9,1,.8],d:[13]},{step:5,ts:2});c.flat(2,a,3640,1,3.1,6.4,.2,-1.4,{c:[.9,1,.8],d:[13]},{step:5,ts:2});c.flat(2,3640,b,1,3.1,16,.2,.1,{c:C.one,d:[4]},{step:5,ts:2.4});
    // 두 줄로 겹친 나무가 길 위에서 맞닿는다
    for(const d of[-1,1])for(let s=3072;s<3806;s+=7.2){if(d>0&&s>3650&&r()<.5)continue;const q=r.r(1.18,1.42);tree(2,'cherry',s+(d>0?3.4:0)+r.r(-.6,.6),E(s,d,r.r(1.7,2.3)),q,{t:[r.r(.96,1.08),r.r(.93,1.02),r.r(.95,1.04)],sy:r.r(.92,1.02)});if(r()<.6)tree(2,r()<.75?'cherry':'pine',s+r.r(0,4),E(s,d,r.r(6.5,10)),r.r(.9,1.2),{h:d>0?-2.4:-.3})}
    for(let s=3066;s<3810;s+=22)for(const d of[-1,1]){const q=s+(d>0?11:0);prop(2,q,'lamp_small',E(q,d,.8));c.lamp(q,E(q,d,.3),4.6,46,[1,.74,.45]);
      const p=pt(q+7,E(q+7,d,2.2),.3);L.add(p[0],p[1],p[2],[1,.70,.74],34,{nx:0,ny:1,nz:0,reach:15})}
    for(let s=3090;s<3640;s+=4){const g=S('rail');if(g){const p=pt(s,E(s,1,3.1),.16);c.b(2,s).add(g,mtx(p[0],p[1],p[2],facing(s,1)))}}
    for(let s=3084;s<3800;s+=44){prop(2,s,'bench',E(s,-1,2.7));const g=S('banner_pole');if(g){const n=(()=>{const k=g.clone();return k})();const p=pt(s+20,E(s+20,1,.9),.15);c.b(2,s).add(n,mtx(p[0],p[1],p[2],along(s+20)))}}
    // 국회의사당: 왼쪽으로 크게 도는 굽이 안
    {const g=part('assembly');put(2,'assembly',-352,groundB(-352,60)-1.4,56,-1.32,{s:3600});for(let i=0;i<46;i++){const x=r.r(-460,-30),z=r.r(2,118);const q=near(x,z,3060,LEN);if(q.d<17||Math.hypot((x+352)/82,(z-56)/60)<1)continue;treeXZ(2,r.pick(['pine','cherry','street']),x,groundB(x,z)-1.6,z,r.r(.9,1.3))}}
    c.flat(2,3480,3800,-1,10.8,44,-.3,-.9,{c:[.9,1,.8],d:[13]},{step:8,ts:2});
    for(const[s,x,nf,st]of[[3672,34,16,2],[3706,30,19,0],[3742,28,15,10],[3776,34,22,11]])c.office(2,s,1,x,34,28,nf,st);
    road(2,3066,25,1,1.0);road(2,3440,26,-1,1.0);road(2,3760,27,1,1.0);prop(2,3120,'bikes',E(3120,1,1.9));
  }
  {// ---- 여의도 고층 빌딩 사이
    const a=3804,b=4066;c.walk(2,a,b,1,6);c.walk(2,a,b,-1,6);for(const d of[-1,1])c.flat(2,a,b,d,5.9,40,.28,.2,{c:C.one,d:[4]},{step:12,ts:2.4});
    const P=(n,s,d,x,h=0)=>{const p=pt(s,E(s,d,x),.2);put(2,n,p[0],p[1],p[2],facing(s,d)+h,{s})};P('ifc',3858,1,60);P('parc1',4014,1,50);P('lgtwin',3996,-1,42);P('fki',3936,1,150);
    c.office(2,3916,-1,16,26,24,15,1);c.office(2,3936,1,88,40,30,30,-1);c.office(2,4074,-1,15,30,26,13,0);
    for(let s=3816;s<4060;s+=11)for(const d of[-1,1])tree(2,'street',s,E(s,d,1.9),r.r(.8,1.0));for(let s=3812;s<4064;s+=27)for(const d of[-1,1]){prop(2,s,'lamp_big',E(s,d,.75));c.lamp(s,E(s,d,-1.2),9.6,72,C.cool)}
    for(const s of[3830,3940,4056])for(const d of[-1,1]){const p=pt(s-5.2,E(s-5.2,d,.6),.15);propAt(2,s,'signal',p[0],p[1],p[2],along(s)+(d<0?Math.PI:0));if(d>0)propAt(2,s,'signal_green',p[0],p[1],p[2],along(s))}
    prop(2,3900,'busstop',E(3900,1,2.0));road(2,3990,28,1,1.2);
  }
  await breathe();
  {// ---- 잠실: 석촌호수 벚꽃과 롯데월드타워
    const a=4064,b=LEN+150;c.walk(2,a,b,1,4.6);c.walk(2,a,b,-1,3.6);c.flat(2,a,4830,-1,3.5,9,.22,.1,{c:C.one,d:[4]},{step:12,ts:2.4});c.flat(2,a,b,1,4.5,42,.24,.2,{c:C.one,d:[16]},{step:12,ts:1.2});
    for(let s=4076;s<4826;s+=7.6){tree(2,'cherry',s,E(s,-1,r.r(1.8,2.6)),r.r(1.12,1.34),{t:[r.r(.98,1.1),r.r(.93,1.02),r.r(.95,1.04)]});if(r()<.7)tree(2,'cherry',s+3,E(s,-1,r.r(7.5,11)),r.r(1.0,1.25),{h:-.6});if(s<4780)tree(2,r()<.6?'cherry':'street',s+2,E(s,1,2.0),r.r(.85,1.08))}
    for(let s=4076;s<LEN+80;s+=22)for(const d of[-1,1]){const q=s+(d>0?11:0);prop(2,q,d<0?'lamp_small':'lamp_big',E(q,d,.8));if(d<0){c.lamp(q,E(q,d,.3),4.6,46,[1,.74,.45]);const p=pt(q+8,E(q+8,d,2.4),.3);L.add(p[0],p[1],p[2],[1,.68,.76],34,{ny:1,reach:15})}else c.lamp(q,E(q,d,-1),9.6,60,C.cool)}
    // 아파트 단지
    for(let s=4140;s<4700;s+=58){const y0=0;for(const[x,nf]of[[30,r.i(16,24)],[66,r.i(20,30)]]){const p=pt(s+r.r(-6,6),E(s,1,x),.2);c.office(2,s,1,0,46,13,nf,8,{p,y:p[1],h:facing(s,1)+r.r(-.06,.06),lob:3,fins:false,stone:[.66,.65,.62],tint:[1.08,1.06,1.02]})}}
    for(let s=4126;s<4700;s+=29)c.shops(2,s,1,8,r.r(18,24),12,2,5,{dens:.5,glow:.7});
    // 호수 건너편 나무와 건물
    for(let x=186;x<556;x+=6.5){treeXZ(2,'cherry',x+r.r(-2,2),groundB(x,0)-2.2,18+r.r(-4,3),r.r(1.0,1.3),{t:[1.05,.97,1]});if(r()<.35)L.add(x,2.4,24,[1,.62,.70],14,{reach:14})}
    for(let x=206;x<570;x+=44)c.office(2,4200,-1,0,r.r(26,36),24,r.i(8,22),r.pick([0,1,10,11,2]),{p:[x,0,-16-r.r(0,16)],y:groundB(x,0)-2,h:0});
    // 롯데월드타워
    const p=pt(LEN+150,0,0);W.lotte=put(2,'lotte',p[0]+6,p[1]-.2,p[2],along(LEN+150),{s:LEN});c.flat(2,LEN,LEN+150,-1,3.5,60,.22,.2,{c:C.one,d:[4]},{step:12,ts:2.4});c.flat(2,LEN-60,LEN+150,1,41,70,.2,.2,{c:C.one,d:[4]},{step:12,ts:2.4});
    if(S('gate')){const g=S('gate').clone(),n=g.attributes,u=n.uv.clone(),A=signRect(40),Z=signRect(41),d=n.aDat.array;for(let i=0;i<u.count;i++)if(d[i*4]===60&&d[i*4+2]===40)u.setXY(i,Z[0]+(u.getX(i)-A[0])/A[2]*Z[2],Z[1]+(u.getY(i)-A[1])/A[3]*Z[3]);g.setAttribute('uv',u);const q=pt(FINISH,0,0);c.b(2,FINISH).add(g,mtx(q[0],q[1],q[2],along(FINISH),1.28))}
    for(const d of[-1,1])for(let k=0;k<6;k++){const q=pt(FINISH-20+k*9,E(FINISH,d,1.5),5);L.add(q[0],q[1],q[2],[1,.85,.65],34,{down:1})}
    for(let s=FINISH-60;s<LEN+40;s+=2.2)for(const d of[-1,1])prop(2,s,'barrier',E(s,d,.35));road(2,4180,29,-1,1.0);road(2,4420,28,1,1.0);
  }
  await breathe();
  {// ================= 사람들 =================
    const pm=worldMat({double:true}),hm=worldMat({double:true,defines:{HOP:1}}),PP={},Q=rng(31);for(const[k,g]of Object.entries(M.people?.parts||{})){const hop=/cheer/.test(k);PP[k]=new Pool([[g,hop?130:88,hop?64:24,[0]]],hop?hm:pm,DEPTH)}W.crowd=Object.values(PP);
    const who=(act,k,s,u,h,y=.17)=>{const p=pt(s,u,y),q=Q.r(.82,1.12);PP[k]?.add(p[0],p[1],p[2],h,Q.r(.95,1.04),[q*Q.r(.95,1.04),q,q*Q.r(.95,1.04)],{act,seed:Q()})};
    // 걷는 이는 길을 따라, 서 있는 이는 길이나 볼거리를 본다
    const W_=['walk_a','walk_b','walk_c','student','pair'],S_=['phone','photo','pair','phone'],HB=['hanbok_w1','hanbok_w2','hanbok_m'];
    const line=(act,a,b,d,x0,x1,gap,kinds,st=.25,sk=S_,y)=>{for(let s=a+Q()*gap;s<b;s+=gap*Q.r(.35,1.7)){const u=E(s,d,Q.r(x0,x1));if(Q()<st)who(act,Q.pick(sk),s,u,facing(s,d)+Q.r(-1.3,1.3),y);else who(act,Q.pick(kinds),s,u,along(s)+(Q()<.5?0:Math.PI)+Q.r(-.18,.18),y)}};
    line(1,-60,-6,-1,3.0,9,4.5,W_,.7,['photo','pair','phone','student'],.35);line(1,-40,6,1,2.6,6.5,6,W_,.6,['photo','pair'],.22);for(const d of[-1,1])for(let s=14;s<44;s+=2.6)who(1,Q.pick(['cheer_a','cheer_b','photo','pair']),s+Q.r(-.6,.6),E(s,d,d<0?1.4:1.5),facing(s,d)+Q.r(-.3,.3),.0);
    line(1,820,950,1,.7,1.6,17,W_,.2);line(1,966,1100,1,1.8,5.6,9,W_,.2);line(1,968,1100,-1,2.2,14,8,W_,.5,['photo','pair','phone']);
    line(1,1106,1500,1,1.9,6.4,6.4,W_,.16);line(1,1200,1500,-1,2.0,6,8,[...W_,...HB],.35,['photo','pair',...HB]);line(1,1206,1498,-1,9,24,8,['walk_a','walk_c','pair',...HB],.55,['photo','pair','phone',...HB]);
    for(const s of[1200,1296,1410])for(let i=0;i<7;i++)who(1,Q.pick(['phone','student','walk_b','pair']),s+Q.r(-2.4,2.4),E(s,1,Q.r(.6,2.2)),facing(s,1)+Q.r(-.3,.3));
    {const[gx,gy,gz,h]=W.gate,F=frame(gx,gy+.78,gz,h);for(let i=0;i<26;i++){const p=F(Q.r(-12,12),0,Q.r(9,21));const k=Q()<.55?Q.pick(HB):Q.pick(['photo','pair','walk_a']);PP[k]?.add(p[0],p[1],p[2],h+Q.r(-3.1,3.1),1,[1,1,1],{act:1,seed:Q()})}}
    line(1,1512,1580,-1,2,14,6,[...W_,...HB],.4,['photo',...HB]);line(1,1580,1822,1,1.7,3.6,7,[...W_,...HB],.22);line(1,1580,1822,-1,2.4,4.4,9,W_,.25);
    for(const d of[-1,1])line(1,1830,2296,d,1.7,4.5,3.3,W_,.24,['phone','student','pair']);for(let s=2094;s<2202;s+=9.5)for(let i=0;i<3;i++)who(1,'sit',s+Q.r(-2.2,2.2),E(s,1,3.6+Q.r(-.2,.4)),facing(s,1)+Math.PI+Q.r(-.4,.4));for(const s of[1846,1970,2078,2230])for(const d of[-1,1])for(let i=0;i<5;i++)who(1,Q.pick(['phone','student','walk_b','pair','walk_a']),s+Q.r(-2.4,2.4),E(s,d,Q.r(.5,1.9)),facing(s,d)+Q.r(-.3,.3));
    for(const d of[-1,1]){line(2,2620,3050,d,1.4,2.8,30,W_,.3,['photo','pair'],.2);line(2,3060,3806,d,1.0,2.8,6.6,['pair','walk_a','walk_c','pair','student'],.5,['photo','pair','photo','phone']);line(2,3808,4064,d,1.8,5.4,8,W_,.2);line(2,4066,4740,d,1.2,3.2,7,W_,.4,['photo','pair','phone'])}
    for(const d of[-1,1])for(let s=FINISH-58;s<LEN+36;s+=1.35)for(let i=0;i<2;i++)who(2,Q()<.72?Q.pick(['cheer_a','cheer_b']):Q.pick(['photo','pair','phone']),s+Q.r(-.4,.4),E(s,d,1.05+i*.85+Q.r(-.15,.15)),facing(s,d)+Q.r(-.35,.35))}
  W.finish=()=>{say('불을 켜는 중');W.meshes=c.finish(scene,sh,mat,groups);nat.bake(L);nat.freeze();nat.into(scene,sh);for(const p of W.crowd){p.bake(L);p.freeze();p.into(scene,sh)}};
  W.set=act=>{W.act=act;groups[1].visible=act===1;groups[2].visible=act===2};W.leds=leds;
  W.update=(t,cam,fwd,n)=>{for(const f of movers)f(t);if(n%6===0||W.dirty){nat.refresh(cam.position,fwd,W.act);for(const p of W.crowd)p.refresh(cam.position,fwd,W.act);W.dirty=0}};
  return W};
