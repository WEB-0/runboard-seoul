// 도시를 쌓는 도구: 길을 따라가는 띠, 보도, 건물, 간판, 전선. 자리는 모두 (s,u) 로 적는다
import {T,U,worldMat} from './engine.js';
import {Batch,Lights,rng,lin,frame,box} from './batch.js';
import {at,LEN,clamp,mix,sst} from './route.js';
import {signRect,SIGNS} from './assets.js';
const tmp={};
// 길 바깥까지 이어지는 자리. 길의 기울기는 연석까지만 따른다
export const pt=(s,u,h=0)=>{const p=at(s,tmp),e=clamp(u,-p.wl,p.wr);return[p.x+p.rx*u,p.y+h-e*p.b-.018*Math.abs(e),p.z+p.rz*u]};
export const edge=(s,d)=>{at(s,tmp);return d>0?tmp.wr:tmp.wl};
// 연석에서 바깥으로 x 만큼 나간 u
export const E=(s,d,x)=>d*(edge(s,d)+x);
// 길을 바라보는 방향(앞면 +z 가 길 쪽)
export const facing=(s,d)=>{at(s,tmp);return Math.atan2(-tmp.rx*d,-tmp.rz*d)};
export const along=s=>{at(s,tmp);return Math.atan2(-tmp.fx,-tmp.fz)};   // 앞면이 다가오는 사람(출발점 쪽)을 본다
export const mtx=(x,y,z,h,sc=1)=>new T.Matrix4().makeRotationY(h).scale(new T.Vector3(sc,sc,sc)).setPosition(x,y,z);
const G=h=>lin(h),f=v=>typeof v==='function'?v:()=>v;
export const C={curb:G('#b9b4aa'),stone:G('#cfc8bb'),dark:G('#3a3d40'),steel:G('#8d9498'),white:G('#e9e6de'),green:G('#4f7a5c'),greenroof:G('#5b8f6e'),yellow:G('#e0ab2b'),asphalt:[1,1,1],one:[1,1,1],warm:[1,.70,.40],lamp:[1,.80,.55],cool:[.86,.93,1.]};
// 외벽 한 칸의 크기(가로, 세로)
export const CELL=[[1.5,4],[3.6,3.8],[4,3.7],[3,3.4],[3.2,3.3],[3.6,3.9],[3.4,2.9],[3.2,2.9],[3.8,2.9],[3.8,2.9],[3.2,3.1],[1.6,3.9]];
const SHOPH=4.6;
export class City{
  constructor(){this.L=new Lights();this.B=new Map();this.r=rng(20260412);this.sg={}; for(const q of SIGNS.items)(this.sg[q.kind]=this.sg[q.kind]||[]).push(q);this.last=[]}
  b(act,s){const i=Math.floor((s+400)/96),k=act*1000+i;let v=this.B.get(k);if(!v){v=new Batch(16384);v.s=i*96-352;v.act=act;this.B.set(k,v)}return v}
  // ---- 길을 따라가는 띠. a, b 는 s -> [u, h]. 진행 방향으로 볼 때 a->b 의 왼쪽이 겉면이다
  ribbon(act,s0,s1,step,a,b,m,o={}){const ts=o.ts||1,ao=o.ao||[1,1];let s=s0,A=a(s0),Q=b(s0),v0=o.v0||0;while(s<s1-1e-3){const e=Math.min(s1,s+step),A1=a(e),Q1=b(e),W=Math.hypot(Q[0]-A[0],Q[1]-A[1]),W1=Math.hypot(Q1[0]-A1[0],Q1[1]-A1[1]);
      this.b(act,s).quad(pt(s,...A),pt(s,...Q),pt(e,...Q1),pt(e,...A1),[[s/ts,v0],[s/ts,v0+W/ts],[e/ts,v0+W1/ts],[e/ts,v0]],m,null,[ao[0],ao[1],ao[1],ao[0]]);s=e;A=A1;Q=Q1}}
  // 바닥: 연석에서 x0..x1 (수나 함수), 높이 h0..h1
  flat(act,s0,s1,d,x0,x1,h0,h1,m,o={}){const p=s=>[E(s,d,f(x0)(s)),f(h0)(s)],q=s=>[E(s,d,f(x1)(s)),f(h1)(s)];this.ribbon(act,s0,s1,o.step||6,d>0?p:q,d>0?q:p,m,{...o,ao:o.ao?(d>0?o.ao:[o.ao[1],o.ao[0]]):null})}
  // 벽: 연석에서 x, 높이 h0..h1. out 이면 길 바깥쪽을 보는 면
  wall(act,s0,s1,d,x,h0,h1,m,o={}){const p=s=>[E(s,d,f(x)(s)),f(h0)(s)],q=s=>[E(s,d,f(o.x1??x)(s)),f(h1)(s)],up=(d>0)!==!!o.out;this.ribbon(act,s0,s1,o.step||6,up?p:q,up?q:p,m,{...o,ao:o.ao?(up?o.ao:[o.ao[1],o.ao[0]]):null})}
  // 낮은 담이나 턱: 앞면, 윗면, 뒷면
  slab(act,s0,s1,d,x0,x1,h0,h1,m,o={}){this.wall(act,s0,s1,d,x0,h0,h1,m,o);if(!o.noback)this.wall(act,s0,s1,d,x1,h0,h1,m,{...o,out:1});this.flat(act,s0,s1,d,x0,x1,h1,h1,o.top||m,{step:o.step,ts:o.ts})}
  // 보도: 화강석 연석, 보도블록, 노란 점자 띠
  walk(act,s0,s1,d,w,o={}){const cb={c:[.62,.60,.56],d:[2]},sw={c:o.c||C.one,d:[16]};const st=o.step||4;this.wall(act,s0,s1,d,0,-.05,.15,cb,{step:st,ts:3,ao:[.55,.9]});this.flat(act,s0,s1,d,0,.22,.15,.155,cb,{step:st,ts:3});const W=f(w);
    if(o.braille===false)this.flat(act,s0,s1,d,.22,W,.155,s=>.155+W(s)*.018,sw,{step:st,ts:1.2,ao:o.ao});else{this.flat(act,s0,s1,d,.22,1.3,.155,.175,sw,{step:st,ts:1.2});this.flat(act,s0,s1,d,1.3,1.6,.175,.18,{c:[.66,.44,.09],d:[16]},{step:st,ts:.9});this.flat(act,s0,s1,d,1.6,W,.18,s=>.155+W(s)*.018,sw,{step:st,ts:1.2,ao:o.ao})}}
  // 가로등 불빛(그림은 street 모형의 부품이 맡고 여기서는 빛만 둔다)
  lamp(s,u,h,pw,c=C.lamp){const p=pt(s,u,h);this.L.add(p[0],p[1],p[2],c,pw,{down:1})}
  // ---- 간판: 가운데 (x,y,z) 에서 면이 h 쪽을 보게. w 는 가로 길이
  sign(B,F,item,cx,y,z,w,o={}){const q=typeof item==='number'?SIGNS.items.find(i=>i.id===item):item;if(!q)return 0;const h=w*q.h/q.w,r=signRect(q.id),th=o.th??.14,x0=cx-w/2,x1=cx+w/2,uv=[[r[0],r[1]],[r[0]+r[2],r[1]],[r[0]+r[2],r[1]+r[3]],[r[0],r[1]+r[3]]],m={c:[1,1,1],d:[60,0,q.id&255,0]},e={c:o.side||[.10,.10,.11],d:[0]};
    B.quad(F(x0,y,z+th),F(x1,y,z+th),F(x1,y+h,z+th),F(x0,y+h,z+th),uv,m);if(o.back)B.quad(F(x1,y,z),F(x0,y,z),F(x0,y+h,z),F(x1,y+h,z),uv,m);if(th)box(B,F,x0,x1,y,y+h,z,z+th,e,{faces:o.back?'lrtu':'lrtu'});
    if(q.c&&o.lit!==0){const k=(o.lit||1)*w*h*7.5,s=q.c[0]+q.c[1]+q.c[2];if(s>.02){const p=F(cx,y+h/2,z+th+.35),n=F(cx,y+h/2,z+th+1.35);this.L.add(p[0],p[1],p[2],q.c,k,{nx:n[0]-p[0],nz:n[2]-p[2],reach:Math.min(15,3+Math.sqrt(k*s)*2.6)})}}return h}
  // 벽에서 옆으로 튀어나온 간판. 양쪽 면이 길을 따라 보인다
  fin(B,F,item,x,y,z,w,o={}){const q=item,h=w*q.h/q.w,r=signRect(q.id),t=.09,m={c:[1,1,1],d:[60,0,q.id&255,0]},e={c:[.09,.09,.10],d:[0]},z1=z+w,uv=[[r[0],r[1]],[r[0]+r[2],r[1]],[r[0]+r[2],r[1]+r[3]],[r[0],r[1]+r[3]]];
    B.quad(F(x+t,y,z1),F(x+t,y,z),F(x+t,y+h,z),F(x+t,y+h,z1),uv,m);B.quad(F(x-t,y,z),F(x-t,y,z1),F(x-t,y+h,z1),F(x-t,y+h,z),uv,m);B.quad(F(x-t,y,z1),F(x+t,y,z1),F(x+t,y+h,z1),F(x-t,y+h,z1),[[0,0],[1,0],[1,1],[0,1]],e);B.quad(F(x-t,y+h,z1),F(x+t,y+h,z1),F(x+t,y+h,z),F(x-t,y+h,z),[[0,0],[1,0],[1,1],[0,1]],e);
    for(const v of[.15,.85])box(B,F,x-.03,x+.03,y+h*v-.03,y+h*v+.03,z-.35,z,{c:[.2,.2,.2],d:[0]},{faces:'lrtu'});
    if(q.c){const k=w*h*6.5,s=q.c[0]+q.c[1]+q.c[2];if(s>.02)for(const g of[-1,1]){const p=F(x+g*.5,y+h/2,z+w/2),n=F(x+g*1.5,y+h/2,z+w/2);this.L.add(p[0],p[1],p[2],q.c,k,{nx:n[0]-p[0],nz:n[2]-p[2],reach:Math.min(14,3+Math.sqrt(k*s)*2.4)})}}return h}
  pick(kind){const l=this.sg[kind]||[];if(!l.length)return null;for(let i=0;i<14;i++){const q=l[Math.floor(this.r()*l.length)];if(!this.last.includes(q.id)){this.last.push(q.id);if(this.last.length>16)this.last.shift();return q}}return l[0]}
  // ---- 외벽 한 면
  side(B,F,x0,z0,x1,z1,y0,nf,st,o={}){const[cw,ch]=CELL[st],w=Math.hypot(x1-x0,z1-z0),nx=Math.max(1,Math.round(w/cw)),H=nf*ch*(o.vs||1),u0=(o.u||0)/4,v0=(o.v||0)/4,uv=[[u0,v0],[u0+nx/4,v0],[u0+nx/4,v0+nf/4],[u0,v0+nf/4]],m={c:o.tint||C.one,d:[64+st,0,0,o.seed||0]};
    const lo=Math.min(nf,2);if(o.ao!==undefined&&nf>2){const y1=y0+H*lo/nf,vm=v0+lo/4;B.quad(F(x0,y0,z0),F(x1,y0,z1),F(x1,y1,z1),F(x0,y1,z0),[uv[0],uv[1],[uv[1][0],vm],[u0,vm]],m,null,[o.ao,o.ao,1,1]);B.quad(F(x0,y1,z0),F(x1,y1,z1),F(x1,y0+H,z1),F(x0,y0+H,z0),[[u0,vm],[uv[1][0],vm],uv[2],uv[3]],m,o.div)}
    else B.quad(F(x0,y0,z0),F(x1,y0,z1),F(x1,y0+H,z1),F(x0,y0+H,z0),uv,m,o.div,o.ao!==undefined?[o.ao,o.ao,1,1]:1);return H}
  // ---- 건물. 앞면 가운데가 (x,y,z), 뒤로 d
  bldg(B,x,y,z,h,w,d,nf,st,o={}){const r=this.r,F=frame(x,y,z,h),x0=-w/2,x1=w/2,seed=r.i(0,255),tint=o.tint||[r.r(.82,1.08),r.r(.82,1.05),r.r(.80,1.05)],ch=CELL[st][1],g=o.shop===undefined?0:SHOPH,base=o.base??1.2;let y1=g;
    const wall=o.wall||{c:[tint[0]*.42,tint[1]*.40,tint[2]*.37],d:[9]};
    if(base)box(B,F,x0,x1,-base,.02,-d,-.01,{c:[.35,.34,.32],d:[2]},{faces:'flr'});
    // 1층
    if(o.shop!==undefined){const n=Math.max(1,Math.round(w/(o.shopw||7.5))),sw=w/n,z=-.35;for(let i=0;i<n;i++){const k=o.shop>=0&&o.shop!==null?o.shop:r.i(0,11),a=x0+i*sw,b=a+sw,us=Math.min(1,sw/10),u0=r()*(1-us);B.quad(F(a+.18,0,z),F(b-.18,0,z),F(b-.18,SHOPH-.7,z),F(a+.18,SHOPH-.7,z),[[u0,0],[u0+us,0],[u0+us,.80],[u0,.80]],{c:[1,1,1],d:[80+k,0,0,seed]},null,[.72,.72,.55,.55]);
          const lc=k===11?[.4,.4,.4]:r.pick([[1,.80,.55],[1,.88,.70],[.92,.96,1],[1,.72,.42]]);{const p=F((a+b)/2,2.6,.2),q=F((a+b)/2,2.6,1.2);this.L.add(p[0],p[1],p[2],lc,(o.glow??1)*r.r(9,20)*sw/7,{nx:q[0]-p[0],nz:q[2]-p[2],ny:-.25,reach:12})}
          for(const c of[a,b-.18])box(B,F,c,c+.18,0,SHOPH-.7,z,0,wall,{faces:'flr',ts:4});
          // 가게 간판
          if(!o.nosign){const q=this.pick('h');if(q){const mw=sw-.5,hh=r.r(.85,1.15),sgw=Math.min(mw,hh*q.w/q.h);const bh=hh+.25;box(B,F,a+.05,b-.05,SHOPH-.95,SHOPH-.95+bh,-.1,.12,{c:r.pick([[.05,.05,.055],[.30,.29,.27],[.14,.09,.06],[.55,.54,.5]]),d:[r.pick([0,10,18])]},{faces:'flrtu',ts:3});this.sign(B,F,q,(a+b)/2+r.r(-.5,.5)*(mw-sgw),SHOPH-.95+.12,.10,sgw,{lit:o.glow??1})}
            if(r()<.42){const aw=sw*.92,c=r.pick([[.40,.03,.03],[.03,.15,.08],[.55,.52,.46],[.05,.08,.22],[.5,.20,.03]]),cx=(a+b)/2,zz=r.r(.9,1.4),yy=SHOPH-1.0;B.quad(F(cx-aw/2,yy-.45,zz),F(cx+aw/2,yy-.45,zz),F(cx+aw/2,yy,.1),F(cx-aw/2,yy,.1),[[0,0],[aw*2,0],[aw*2,2],[0,2]],{c,d:[21]});B.quad(F(cx-aw/2,yy-.65,zz),F(cx+aw/2,yy-.65,zz),F(cx+aw/2,yy-.45,zz),F(cx-aw/2,yy-.45,zz),[[0,0],[aw*2,0],[aw*2,.4],[0,.4]],{c,d:[21]})}}}
      box(B,F,x0,x1,SHOPH-.7,SHOPH,-.35,0,wall,{faces:'fu',ts:4});box(B,F,x0,x1,0,SHOPH,-d,0,wall,{faces:'lr',ts:4,ao:[.6,.6,1,1]});if(r()<.5){/* 가게 앞 물건 */const cx=r.r(x0+1,x1-1),q=this.pick('menu');if(q)this.stand(B,F,q,cx,1.1)}}
    // 위층: 앞은 창, 옆은 창이 있거나 칠벽
    const H=nf*ch,sidest=o.side??st;const op={tint,seed,u:r.i(0,3),v:r.i(0,3)};this.side(B,F,x0,0,x1,0,y1,nf,st,{...op,ao:g?.80:.6});
    const blank=o.blank??(r()<.4);for(const sg of[1,-1]){const a=sg>0?[x1,0,x1,-d]:[x0,-d,x0,0];if(blank)box(B,F,x0,x1,y1,y1+H,-d,0,wall,{faces:sg>0?'r':'l',ts:4,ao:[.7,.7,1,1]});else this.side(B,F,a[0],a[1],a[2],a[3],y1,nf,sidest,{...op,u:r.i(0,3),ao:.62})}
    if(!o.noback)this.side(B,F,x1,-d,x0,-d,y1,nf,sidest,{...op,ao:.62});y1+=H;
    // 옥상
    this.roof(B,F,x0,x1,-d,0,y1,wall,o);return{F,H:y1,x0,x1,seed,tint,wall}}
  stand(B,F,q,x,z){const w=.62,h=w*q.h/q.w,r=signRect(q.id),t=.24,uv=[[r[0],r[1]],[r[0]+r[2],r[1]],[r[0]+r[2],r[1]+r[3]],[r[0],r[1]+r[3]]],m={c:[1,1,1],d:[60,0,0,0]};B.quad(F(x+t,0.2,z+w/2),F(x+t,.2,z-w/2),F(x+.05,h+.2,z-w/2),F(x+.05,h+.2,z+w/2),uv,m);B.quad(F(x-t,.2,z-w/2),F(x-t,.2,z+w/2),F(x-.05,h+.2,z+w/2),F(x-.05,h+.2,z-w/2),uv,m)}
  roof(B,F,x0,x1,z0,z1,y,wall,o={}){const r=this.r,ph=o.ph??r.r(.7,1.2),t=.22,w=x1-x0,d=z1-z0,cap={c:[.42,.41,.39],d:[2]};box(B,F,x0,x1,y,y+ph,z0,z1,wall,{faces:'fblr',ts:4});
    // 난간벽 안쪽과 윗면
    B.quad(F(x0,y+ph,z1),F(x1,y+ph,z1),F(x1-t,y+ph,z1-t),F(x0+t,y+ph,z1-t),[[0,0],[w,0],[w,t],[0,t]],cap);B.quad(F(x1,y+ph,z0),F(x0,y+ph,z0),F(x0+t,y+ph,z0+t),F(x1-t,y+ph,z0+t),[[0,0],[w,0],[w,t],[0,t]],cap);B.quad(F(x1,y+ph,z1),F(x1,y+ph,z0),F(x1-t,y+ph,z0+t),F(x1-t,y+ph,z1-t),[[0,0],[d,0],[d,t],[0,t]],cap);B.quad(F(x0,y+ph,z0),F(x0,y+ph,z1),F(x0+t,y+ph,z1-t),F(x0+t,y+ph,z0+t),[[0,0],[d,0],[d,t],[0,t]],cap);
    for(const[a,b,c,e]of[[x1-t,z0+t,x0+t,z0+t],[x0+t,z1-t,x1-t,z1-t],[x0+t,z0+t,x0+t,z1-t],[x1-t,z1-t,x1-t,z0+t]])B.quad(F(c,y+.1,e),F(a,y+.1,b),F(a,y+ph,b),F(c,y+ph,e),[[0,0],[1,0],[1,1],[0,1]],wall,null,[.5,.5,.9,.9]);
    const rc=o.roofc||(r()<.62?C.greenroof.map(v=>v*r.r(.75,1.2)):[.30,.30,.29].map(v=>v*r.r(.7,1.2)));B.quad(F(x0+t,y+.1,z1-t),F(x1-t,y+.1,z1-t),F(x1-t,y+.1,z0+t),F(x0+t,y+.1,z0+t),[[0,0],[w/3,0],[w/3,d/3],[0,d/3]],{c:rc,d:[2]},null,.9);
    if(o.bare)return;// 옥탑과 설비
    if(w>6&&d>6){const a=r.r(2.6,Math.min(5,w*.5)),b=r.r(2.8,Math.min(5,d*.5)),h=r.r(2.4,3.2),cx=r()<.5?x0+a/2+.4:x1-a/2-.4,cz=z0+b/2+r.r(.3,Math.max(.4,d-b-1));box(B,F,cx-a/2,cx+a/2,y+.1,y+h,cz-b/2,cz+b/2,wall,{ts:4,top:{c:rc,d:[2]},ao:[.6,.6,1,1]});if(r()<.5){const tk=r.pick([[.62,.47,.05],[.03,.16,.40],[.45,.47,.48]]);this.can(B,F,cx+r.r(-.4,.4),y+h,cz,.75,1.3,tk)}}
    const na=o.ac??r.i(1,4);for(let i=0;i<na;i++){const cx=r.r(x0+1,x1-1),cz=r.r(z0+1,z1-.9);box(B,F,cx-.45,cx+.45,y+.15,y+.95,cz-.17,cz+.17,{c:[.62,.62,.59],d:[10]},{ts:2})}}
  can(B,F,x,y,z,R,h,c,n=9){const m={c,d:[0]};for(let i=0;i<n;i++){const a=i/n*6.2832,b=(i+1)/n*6.2832,p=[Math.sin(a)*R,Math.cos(a)*R],q=[Math.sin(b)*R,Math.cos(b)*R];B.quad(F(x+p[0],y,z+p[1]),F(x+q[0],y,z+q[1]),F(x+q[0],y+h,z+q[1]),F(x+p[0],y+h,z+p[1]),[[0,0],[1,0],[1,1],[0,1]],m,null,[.7,.7,1,1]);B.quad(F(x+p[0],y+h,z+p[1]),F(x+q[0],y+h,z+q[1]),F(x+q[0]*.25,y+h*1.14,z+q[1]*.25),F(x+p[0]*.25,y+h*1.14,z+p[1]*.25),[[0,0],[1,0],[1,1],[0,1]],m)}}
  // 간판이 잔뜩 붙은 상가
  shops(act,s,d,x,w,dep,nf,st,o={}){const r=this.r,h=facing(s,d),half=w/2,ya=pt(s-half,E(s-half,d,x),.2)[1],yb=pt(s+half,E(s+half,d,x),.2)[1],p=pt(s,E(s,d,x)),B=this.b(act,s),q=this.bldg(B,p[0],Math.min(ya,yb)-.02,p[2],h,w,dep,nf,st,{shop:-1,...o,base:2}),F=q.F,ch=CELL[st][1];
    // 층마다 가로 간판
    const dens=o.dens??.75;for(let i=0;i<nf;i++){if(r()>dens*(1-i*.10))continue;const g=this.pick('h');if(!g)continue;const H=r.r(.75,1.05),W=Math.min(w-.4,H*g.w/g.h),cx=r.r(-1,1)*(w-W)*.5;this.sign(B,F,g,cx,SHOPH+i*ch-.12,.02,W,{lit:o.glow??1})}
    // 세로로 튀어나온 간판
    const ends=[-half+.25,half-.25];for(const e of ends){if(r()>dens+.12)continue;let y=SHOPH+r.r(-.4,.5);const top=q.H-.4;for(let i=0;i<3&&y<top-2;i++){const g=this.pick(r()<.74?'v':'sq');if(!g)continue;let W=g.kind==='sq'?r.r(.8,1.05):r.r(.78,1.0),H=W*g.h/g.w;if(H>top-y){W*=(top-y)/H;H=top-y}if(W<.5)break;this.fin(B,F,g,e,y,.30,W);y+=H+r.r(.1,.4)}}
    if(o.bb||(r()<.16&&nf>3)){const g=this.pick('bb');if(g){const W=Math.min(w*.9,r.r(7,9.5)),zz=-1.3,y=q.H+.9;for(const e of[-W*.42,0,W*.42])box(B,F,e-.08,e+.08,q.H,y+W*g.h/g.w,zz-.35,zz-.2,{c:[.12,.12,.13],d:[0]},{faces:'fblr'});this.sign(B,F,g,0,y,zz,W,{th:.2,lit:1.4})}}
    // 실외기와 배관
    for(let i=0;i<nf;i++)if(r()<.55){const cx=r.r(-half+.8,half-.8),y=SHOPH+i*ch+ch*.62;box(B,F,cx-.4,cx+.4,y-.30,y+.28,.0,.34,{c:[.60,.60,.57],d:[10]},{faces:'flrtu',ts:2})}
    if(r()<.6){const cx=(r()<.5?-1:1)*(half-.6-r());box(B,F,cx-.05,cx+.05,.2,q.H,.0,.1,{c:[.34,.33,.31],d:[0]},{faces:'flr'})}return q}
  // 고층 사옥: 저층부, 몸통, 옥상 기계실. kind 로 외벽을 고른다
  office(act,s,d,x,w,dep,nf,st,o={}){const r=this.r,h=o.h??facing(s,d),p=o.p||pt(s,E(s,d,x)),B=this.b(act,s),y=o.y??Math.min(pt(s-w/2,E(s,d,x),.2)[1],pt(s+w/2,E(s,d,x),.2)[1]),F=frame(p[0],y,p[2],h),tint=o.tint||[r.r(.85,1.05),r.r(.87,1.05),r.r(.88,1.08)],seed=r.i(0,255),stone={c:o.stone||r.pick([[.55,.53,.49],[.40,.38,.35],[.30,.25,.22],[.62,.60,.57]]),d:[r()<.5?9:10]},lob=o.lob??r.r(5.5,8);
    const x0=-w/2,x1=w/2;box(B,F,x0,x1,-3,.05,-dep,0,{c:[.4,.39,.37],d:[2]},{faces:'flr',ts:3});
    // 로비: 안쪽으로 들어간 유리와 기둥
    const lx=x0+.0,n=Math.max(2,Math.round(w/7.2)),cwid=w/n;B.quad(F(x0+.4,0,-1.8),F(x1-.4,0,-1.8),F(x1-.4,lob,-1.8),F(x0+.4,lob,-1.8),[[0,0],[w/1.8,0],[w/1.8,lob/3.4],[0,lob/3.4]],{c:[.30,.34,.36],d:[40,0,235,seed]},null,[.6,.6,.4,.4]);for(let i=0;i<=n;i++){const c=x0+i*cwid;box(B,F,Math.max(x0,c-.55),Math.min(x1,c+.55),0,lob,-1.8,0,stone,{faces:'flr',ts:3})}
    B.quad(F(x0,lob,-1.8),F(x1,lob,-1.8),F(x1,lob,0),F(x0,lob,0),[[0,0],[w/3,0],[w/3,.6],[0,.6]],{c:[.7,.66,.6],d:[0,30]},null,.5);for(const f2 of['l','r'])box(B,F,x0,x1,0,lob,-dep,0,stone,{faces:f2,ts:3});{const pp=F(0,3,1),q=F(0,3,2);this.L.add(pp[0],pp[1],pp[2],[1,.86,.66],w*2.2,{nx:q[0]-pp[0],nz:q[2]-pp[2],ny:-.2,reach:20})}
    box(B,F,x0-.25,x1+.25,lob,lob+.9,-dep-.2,.3,stone,{faces:'flrtu',ts:3});let y1=lob+.9;const op={tint,seed,u:r.i(0,3),v:r.i(0,3)},cv=st<0;const ff=(a,b,c,e,n,yy,ao)=>{if(cv){const W=Math.hypot(c-a,e-b),mw=o.mod||1.5,fh=o.fh||3.9,H=n*fh;B.quad(F(a,yy,b),F(c,yy,e),F(c,yy+H,e),F(a,yy+H,b),[[0,0],[Math.round(W/mw),0],[Math.round(W/mw),n],[0,n]],{c:o.glass||[.22,.30,.36],d:[st===-1?40:41,0,o.lit??r.i(70,130),seed]},[1,3],[ao,ao,1,1]);return H}return this.side(B,F,a,b,c,e,yy,n,st,{...op,ao})};
    // 몸통. 높으면 위에서 한 번 물린다
    const cut=nf>16&&r()<.6?Math.round(nf*r.r(.62,.86)):nf,ins=r.r(1.4,3.2);let Z0=-dep,Z1=0,X0=x0,X1=x1,left=nf,k=0;for(const n of[cut,nf-cut]){if(n<=0)break;let H=0;H=ff(X0,Z1,X1,Z1,n,y1,k?.8:.7);ff(X1,Z1,X1,Z0,n,y1,.7);ff(X1,Z0,X0,Z0,n,y1,.7);ff(X0,Z0,X0,Z1,n,y1,.7);
      // 세로 핀이나 모서리 기둥
      if(o.fins??(r()<.5)){const step=o.fstep||(w/Math.round(w/r.pick([3,4.5,6])));for(let c=X0;c<=X1+.01;c+=step)box(B,F,Math.max(X0,c-.16),Math.min(X1,c+.16),y1,y1+H,Z1,Z1+.45,stone,{faces:'flr',ts:3});for(let c=Z0;c<=Z1+.01;c+=step)for(const e of['l','r'])box(B,F,e==='l'?X0-.45:X1,e==='l'?X0:X1+.45,y1,y1+H,Math.max(Z0,c-.16),Math.min(Z1,c+.16),stone,{faces:e==='l'?'fbl':'fbr',ts:3})}
      y1+=H;box(B,F,X0-.12,X1+.12,y1,y1+1.1,Z0-.12,Z1+.12,stone,{faces:'fblrt',ts:3,top:{c:[.3,.3,.29],d:[2]}});if(!k&&cut<nf){X0+=ins;X1-=ins;Z1-=ins;Z0+=ins*.5}k++}
    const m={c:[.36,.37,.37],d:[10]};const a=(X1-X0)*.32,b=(Z1-Z0)*.30,cx=(X0+X1)/2,cz=(Z0+Z1)/2;box(B,F,cx-a,cx+a,y1+1,y1+1+r.r(3.5,6),cz-b,cz+b,m,{ts:3});if(nf>12){const q=F(cx,y1+7.5,cz);box(B,F,cx-.35,cx+.35,y1+7,y1+7.5,cz-.35,cz+.35,{c:[1,.05,.03],d:[0,255]},{faces:'fblrt'})}
    return{F,H:y1}}
  // 전봇대 사이의 처진 전선
  wire(B,a,b,sag=.7,R=.016,n=7){const m={c:[.02,.02,.022],d:[0]};let p=a;for(let i=1;i<=n;i++){const t=i/n,q=[mix(a[0],b[0],t),mix(a[1],b[1],t)-sag*4*t*(1-t),mix(a[2],b[2],t)];B.quad([p[0],p[1]-R,p[2]],[q[0],q[1]-R,q[2]],[q[0],q[1]+R,q[2]],[p[0],p[1]+R,p[2]],[[0,0],[1,0],[1,1],[0,1]],m);B.quad([q[0],q[1]-R,q[2]],[p[0],p[1]-R,p[2]],[p[0],p[1]+R,p[2]],[q[0],q[1]+R,q[2]],[[0,0],[1,0],[1,1],[0,1]],m);p=q}}
  // 다 쌓은 뒤: 조명을 굽고 메시로
  finish(scene,sh,mat,groups){const out=[];for(const b of this.B.values()){if(!b.v)continue;b.bake(this.L);const m=new T.Mesh(b.geometry(),mat);m.userData={s:b.s,act:b.act};groups[b.act].add(m);sh.add(m,[0,1,2]);out.push(m);b.P=b.Nn=b.UV=b.C=b.D=b.G=b.I=null}this.B.clear();return out}
}
export {frame,box,lin,rng};
