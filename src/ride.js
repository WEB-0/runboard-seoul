// 달리기: 한 사람의 움직임(물매, 조향, 미끄러지기, 부딪힘)과 스스로 타는 운전(나루와 시연 장면)
import {T} from './engine.js';
import {at,place,nearest,clamp,mix,sst,LEN,FINISH} from './route.js';
// PULL 진짜 물매보다 빨리 붙게 한다. DRAG 줄이면 끝까지 더 빨라지고, GRIP 키우면 더 급히 꺾인다. RUSH 질주할 때의 빠르기(m/s)
export const PULL=2.1,DRAG=.58,GRIP=1.45,RUSH=40;
const G=9.8,V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),ease=(dt,k)=>1-Math.exp(-dt*k),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
const q={},q2={};
// 평지에서도 흐름이 끊기지 않게 내리막을 조금 보탠다
export const slope=s=>{at(clamp(s,0,LEN),q);return Math.max(q.g,mix(.07,.084,sst(700,1000,s)))};
export const groundAt=(x,z,hint)=>{const n=nearest(x,z,hint,40);const o=[0,0,0];place(n.s,n.u,-.018*Math.abs(clamp(n.u,-q.wl,q.wr)),o);const w=n.u>0?at(clamp(n.s,0,LEN),q).wr:at(clamp(n.s,0,LEN),q).wl;return o[1]+(Math.abs(n.u)>w?.16:0)};
export class Skater{
  constructor(rider,o={}){this.r=rider;this.leap=1;this.past=0;this.ai=!!o.ai;this.p={};this.on=o.on||(()=>{});this.reset(4,1.5,0)}
  reset(s,u,v){Object.assign(this,{s,u,v,th:0,om:0,st:0,tk:0,bk:0,sl:0,sd:1,slT:0,was:false,lean:0,al:0,ph:0,push:0,down:0,inv:1,done:false,uT:u,slM:0,scr:0,bump:0,jit:0,hold:0,cheer:0,near:null,y:0,vy:0,fly:false,air:0,spin:0,sv:0,turns:0,big:false,jb:0,wasJ:false,ramp:null,boost:0,ghost:0,eat:0});at(clamp(s,-60,LEN+100),this.p);if(this.r)this.r.stand()}
  get slide(){return sst(.25,.80,Math.abs(this.sl))}
  // inp: steer -1..1, tuck, brake, slide, jump   env: cars, ramps, lids, pace, other
  step(dt,inp,env){const p=at(clamp(this.s,-80,LEN+140),this.p);this.inv=Math.max(0,this.inv-dt);this.ghost=Math.max(0,this.ghost-dt);this.eat=Math.max(0,this.eat-dt);
    if(this.down>0){this.down-=dt;const g=this.r.rag;if(g){const c=g.p[0],n=nearest(c.x+g.o.x,c.z+g.o.z,this.s,30);this.cs=n.s;this.cu=n.u;if(g.hit>2.2&&this.down>.3)this.on('thud',g.hit)}if(this.down<=0){const s=Math.max(this.s,Math.min(this.cs??this.s,this.s+26)),gh=this.ghost,dn=this.done;this.reset(s,this.ai?this.u:clamp(this.u,1.2,p.wr-1.2),15);this.inv=2.4;this.ghost=gh;this.done=dn;this.on('up')}return}
    const rush=this.boost>0,fly=this.fly;if(rush){this.boost-=dt;if(this.boost<=0){this.inv=Math.max(this.inv,.9);this.on('rushend')}}
    this.st+=(clamp(inp.steer,-1,1)-this.st)*ease(dt,Math.abs(inp.steer)>Math.abs(this.st)?9:12);const v=this.v;this.tk+=((inp.tuck&&!inp.slide&&!inp.brake&&!this.done&&!this.eat?1:0)-this.tk)*ease(dt,5);this.bk+=((inp.brake||this.eat>0?1:0)-this.bk)*ease(dt,6);
    // 미끄러지기: 짧게 누르면 판이 비스듬히 돌며 급히 꺾이고, 오래 누르면 옆으로 완전히 돌아 느려진다
    const sl=inp.slide&&!fly;if(sl&&!this.was){this.sd=Math.abs(this.st)>.18?Math.sign(this.st):Math.abs(p.k)>.003?Math.sign(p.k):this.sd;this.slT=0;this.slM=0;if(v>5)this.on('slide',this.sd)}this.was=!!sl;
    if(sl&&v>3.5){this.slT+=dt;if(Math.abs(this.st)>.5&&Math.sign(this.st)!==this.sd&&this.slT>.25){this.sd=Math.sign(this.st);this.slT=.1}this.sl+=(this.sd*(.98+.44*Math.min(1,this.slT/.6))-this.sl)*ease(dt,10)}else this.sl+=(0-this.sl)*ease(dt,fly?12:5.6);
    const S=Math.abs(this.sl),sk=this.slide,cap=GRIP*mix(mix(mix(7.7,5.6,this.tk),6.4,this.bk),12.6,sk)*(rush?1.45:1)*(fly?.62:1),vv=Math.max(v,4.5);
    let om=clamp(this.st*cap/vv,-1.7,1.7)+this.sd*sk*(3.0*GRIP/vv);const help=fly?p.k*v:clamp(p.k*v*(this.ai?1:rush?.92:.68),-cap*.82/vv,cap*.82/vv);om=fly?om+help:clamp(om+help,-cap*1.10/vv,cap*1.10/vv);if(!this.ai&&Math.abs(this.st)<.12&&sk<.2)om-=this.th*2.3;this.om+=(om-this.om)*ease(dt,sk>.3?11:8.5);
    const cs=Math.cos(this.th),sn=Math.sin(this.th),ds=v*cs/Math.max(.4,1-this.u*p.k),s0=this.s;this.th=clamp(this.th+(this.om-p.k*ds)*dt,-.95,.95);this.u+=v*sn*dt;this.s+=ds*dt;this.al+=(this.om*v-this.al)*ease(dt,9);
    // 빠르기
    const low=v<7.5&&!inp.brake&&sk<.1&&!this.done&&!fly&&!this.eat;this.push+=((low?1:0)-this.push)*ease(dt,5);if(this.push>.05)this.ph+=dt*1.18;let a=PULL*(G*slope(this.s)*(this.done?.0:1)-.13-v*v*DRAG*mix(mix(.00168,.00102,this.tk),.0046,this.bk))-Math.abs(this.al)*.022-sk*(2.1+3.9*sst(1.05,1.40,S))*sst(0,5,v)-this.bk*(v<10?2.4:.9)+(low?3.2:0)+(env.pace||0);if(v>29)a-=(v-29)*1.1;if(v<15&&v>5&&!this.done&&!inp.brake&&sk<.1)a+=1.7;if(fly)a*=.35;if(rush)a=(RUSH*(this.ai?.92:1)-v)*2.1;if(this.eat>0)a=(3.2-v)*2.4;if(this.done)a-=2.4+Math.max(0,v-9)*.25;this.v=Math.max(0,v+a*dt);
    // 뛰기와 널(발판): 널을 밟고 떠나는 순간 앞으로 튀어 오른다
    if(inp.jump&&!this.wasJ)this.jb=.16;this.wasJ=!!inp.jump;this.jb-=dt;let ry=0,on=null;
    if(env.ramps&&this.y<1.3)for(const r of env.ramps){const d=this.s-r.s+r.l;if(d<0||s0>r.s||Math.abs(this.u-r.u)>r.w/2+.24)continue;ry=r.h*Math.min(1,d/r.l);on=r;break}
    if(on&&this.y<=ry+.05&&(!fly||this.vy<=0)){this.y=ry;this.ramp=on;this.fly=false;if(this.s>=on.s){this.vy=(v*cs*on.h/on.l*.80+4.3+(this.jb>0?2.4:0))*this.leap*(on.k||1);this.jb=0;this.lift(true);this.on('ramp',on)}}
    else if(!fly&&this.ramp){this.ramp=null;if(this.y>.05){this.vy=1;this.lift(false)}}
    if(this.jb>0&&!this.fly&&!on&&!this.done&&v>2){this.jb=0;this.vy=7.7*this.leap;this.lift(false);this.on('jump')}
    if(this.fly){this.air+=dt;this.vy-=(this.vy>0?15:21)*dt;this.y+=this.vy*dt;const left=this.vy>0?this.vy/15+Math.sqrt(2*(this.y+this.vy*this.vy/30)/21):(this.vy+Math.sqrt(this.vy*this.vy+42*Math.max(0,this.y)))/21,W=11;
      // 돌기: 남은 시간 안에 한 바퀴를 마칠 수 있을 때만 돈다
      if(!this.ai){if(!this.sv&&Math.abs(inp.steer)>.5&&left>.62)this.sv=Math.sign(inp.steer)*W;if(this.sv){this.spin+=this.sv*dt;if(Math.abs(this.spin)>=6.2832){this.turns++;this.on('turn',this.turns);if(inp.steer*this.sv>.5&&left>.60)this.spin-=Math.sign(this.spin)*6.2832;else this.spin=this.sv=0}}}
      if(this.y<=0&&this.vy<0){this.y=0;this.fly=false;this.spin=this.sv=0;this.bump=-.03;this.jit=Math.min(.7,-this.vy*.05);this.on('land',{v:-this.vy,turns:this.turns,air:this.air,big:this.big});this.vy=0;this.turns=0}}
    // 길 가장자리
    const w=this.u>0?p.wr:p.wl,e=Math.abs(this.u)-(w-.34);this.scr=Math.max(0,this.scr-dt*4);if(e>0){const d=Math.sign(this.u),vn=v*sn*d;this.u-=d*e;if(this.fly&&this.y>1){if(this.th*d>0)this.th*=.4}else{if(vn>12&&v>15&&this.inv<=0&&!this.ai&&!rush){this.fall(env,d);return}if(vn>.25){this.th=-this.th*.30-d*.02;this.om*=.3;this.v*=1-Math.min(rush?.08:.18,.02+vn*.028);if(vn>.8)this.on('scrape',vn);this.scr=1;this.jit=Math.min(1,vn*.3)}else if(this.th*d>0)this.th*=.6}}
    // 노면의 떨림과 이음매
    this.jit*=Math.exp(-dt*5);if(this.s>2604&&this.s<3052&&!this.fly){const j=Math.floor(this.s/16+.5);if(j!==this.jo&&v>4){this.jo=j;this.on('joint');this.bump=.018}}this.bump*=Math.exp(-dt*12);
    // 도깨비가 던져 놓은 솥뚜껑
    if(env.lids&&!this.ai)for(const l of env.lids){if(l.hit||Math.abs(l.s-this.s)>.7+v*dt)continue;const du=Math.abs(l.u-this.u);if(this.y>.42){if(du<1.1){l.hit=2;this.on('lidover',l)}}else if(du<.82&&this.inv<=0){l.hit=1;if(!rush&&!(this.ghost>0)){this.v*=.55;this.jit=1;this.th+=(Math.random()-.5)*.24}this.on('lid',l)}}
    // 차
    if(env.cars)for(const c of env.cars){const dc=c.s-this.s;if(c.dead||dc<-14||dc>14)continue;const du=c.u-this.u,rel=v*cs-c.v*c.dir,lx=c.l/2+.45,lu=c.w/2+.22,inx=Math.abs(dc)<lx&&Math.abs(du)<lu;
      if(inx&&this.inv<=0){
        // 위에서 내려오면 지붕을 딛고 다시 뛰고, 더 높이 있으면 그대로 넘어간다
        if(this.y>c.h-.45){if(this.vy<=0&&this.y<c.h+.06){this.y=c.h;this.vy=8.3*this.leap;this.lift(false,1);c.ov=3;this.on('roof',c)}else if(!c.ov)c.ov=1;continue}
        if(rush&&!this.ai){c.dead=1;this.on('smash',c);continue}if(this.ghost>0){if(!c.gh){c.gh=1;this.on('through',c)}continue}
        if(this.ai){this.u-=Math.sign(du||1)*dt*3;continue}const rear=c.dir>0&&Math.abs(dc)>c.l/2-.25;
        // 앞차 꽁무니에 살짝 닿거나 옆구리를 스치면 넘어지지 않고 빠르기만 잃는다
        if(rear&&rel<10){if(rel>1.2)this.on('tap',rel);this.v=Math.max(3,c.v*.86);this.s=Math.min(this.s,c.s-lx);this.jit=.8;continue}if(!rear&&Math.abs(v*sn-(c.vu||0))<6&&Math.abs(du)>lu*.42){const d=Math.sign(du||1);this.u=c.u-d*lu;this.th=-d*.10;this.v*=.93;this.jit=.8;this.on('tap',3);continue}this.fall(env,-Math.sign(du||1),c);return}
      if(!this.ai){if(c.ov===1&&Math.abs(dc)>lx){c.ov=2;c.pass=1;this.on('over',c)}const g=Math.abs(du)-lu;if(Math.abs(dc)<lx+.3&&g>-.05&&g<1.25&&rel>5.5&&this.y<c.h&&c.pass!==1){c.gap=Math.min(c.gap??9,g);c.pass=2}else if(c.pass===2&&Math.abs(dc)>lx+.3){c.pass=1;if(!c.ov)this.on('near',{gap:Math.max(.05,c.gap),opp:c.dir<0,side:Math.sign(du),c})}}}
    if(sk>.35){this.slM+=this.v*dt}
    this.lean+=(clamp(Math.atan(this.al/(G*GRIP))*.92,-.66,.66)*(1-.55*sk)*(this.fly?.4:1)-this.lean)*ease(dt,9)}
  lift(big,hop=0){this.fly=true;this.ramp=null;this.big=big||(hop&&this.big);if(!hop){this.air=0;this.turns=0}this.spin=this.sv=0;this.y=Math.max(this.y,.01)}
  fall(env,d=1,c=null){const f=this.fwd||V(0,0,1),vel=f.clone().multiplyScalar(c?this.v*(c.dir>0?.45:.18)+(c.dir>0?c.v*.5:0):this.v*.86);vel.y+=c?1.8:.8;vel.addScaledVector(this.rt||V(1,0,0),c?d*2.2:d*1.0);const hint=this.s;this.r.crash(vel,(x,z)=>groundAt(x,z,hint));this.down=1.7;this.boost=0;this.fly=false;this.y=0;this.cs=this.s;this.cu=this.u;this.on('crash',{v:this.v,c});this.v=0;this.th=0;this.sl=0}
  // 세계 좌표와 자세
  show(dt,o={}){const p=at(clamp(this.s,-80,LEN+140),this.p),r=this.r;if(this.down>0){r.update(dt,{});return}const pos=place(this.s,this.u,-.018*Math.abs(this.u),[0,0,0]),sp=this.th+this.spin,F=V(p.fx,-p.g,p.fz).normalize(),R=V(p.rx,-p.b+(this.u>0?-.018:.018),p.rz).normalize(),up=V().crossVectors(R,F).normalize(),f=F.clone().multiplyScalar(Math.cos(this.th)).addScaledVector(R,Math.sin(this.th)).normalize();this.gy=pos[1];this.pos=V(pos[0],pos[1]+this.y,pos[2]);this.fwd=f;const f2=this.spin?F.clone().multiplyScalar(Math.cos(sp)).addScaledVector(R,Math.sin(sp)).normalize():f;this.rt=R;this.up=up;
    const sk=this.slide,rest=1-sk,v=this.v,w={};w[this.sl>0?'toe':'heel']=sk;const ch=this.cheer?1:0,ar=this.fly&&!ch?sst(.04,.16,this.air):0,pu=this.push*rest*(1-ch),bk=this.bk*rest*(1-pu),tk=this.tk*rest*(1-pu)*(1-bk)*(1-.5*sst(.15,.5,Math.abs(this.lean))),left=Math.max(0,rest-pu-bk-tk-ch),up1=sst(5,13,v);if(ar>0){for(const k in w)w[k]*=1-ar;w[this.big||this.sv?'grab':'hop']=ar;w.stand=1-ar;r.update(dt,{pos:this.pos,f:f2,up,yaw:-this.sl,roll:clamp(this.lean*.5,-.3,.3),lean:this.lean,v,w,ph:this.ph,look:0,pitch:clamp(this.vy*1.6,-10,14),bump:0,hop:0});return}w.push=pu;w[v>8?'brake':'drag']=bk;w.tuck=tk;w.cheer=ch*rest;w.ride=left*Math.max(up1,sst(.1,.3,Math.abs(this.lean)));w.stand=left-w.ride;
    const L=clamp(v*.75,4,20);at(clamp(this.s+L,-80,LEN+140),q2);const d=wrap(q2.h-(p.h+this.th));r.update(dt,{pos:this.pos,f:f2,up,yaw:-this.sl,roll:clamp(this.lean*.52+(sk>.2?this.sl*.10:0),-.32,.32),lean:this.lean,v,w,ph:this.ph,look:clamp(-d*.95,-1.1,1.1),pitch:-4+clamp(p.g*60,0,8),bump:this.bump+Math.random()*this.jit*.02,hop:0})}
  // ---------- 스스로 타기
  drive(dt,env){const s=this.s,v=this.v,p=this.p;let km=0;for(let d=5;d<10+v*1.9;d+=6){const k=at(clamp(s+d,0,LEN),q2).k;if(Math.abs(k)>Math.abs(km))km=k}const kn=at(clamp(s+v*.30,0,LEN),q2).k,ka=at(clamp(s+v*.8,0,LEN),q2),wl=ka.wl,wr=ka.wr,bend=Math.abs(km)>.007;
    const pf=Math.abs(ka.k)<.004?Math.min(wr*.5,2.4):ka.k>0?wr-1.4:.9;let best=1e9,bu=this.uT,near=1e9;const cars=env.cars||[];
    for(let c=-wl+1.0;c<=wr-.85;c+=.6){let J=.10*(c-this.u)**2+.07*(c-pf)**2+(c<.5?(bend?4:1.6)+(.5-c)*.45:0)+.05*(c-this.uT)**2;
      for(const e of cars){const dc=e.s-s,rel=v-e.v*e.dir,hl=e.l/2+.9;if(dc<-6||dc>95)continue;const need=e.w/2+.62;if(rel<.4){if(Math.abs(dc)<hl&&Math.abs(c-e.u)<need+.2)J+=45;continue}const t0=Math.max(0,(dc-hl)/rel),t1=(dc+hl)/rel;if(t1<0||t0>3.4)continue;const a=c+(this.u-c)*Math.exp(-t0*1.7)-e.u,b=c+(this.u-c)*Math.exp(-t1*1.7)-e.u,m=(a*b<0?0:Math.min(Math.abs(a),Math.abs(b)))-need;if(m<0)J+=70*(1-t0/3.7)+14;else if(m<.6)J+=6*(1-t0/3.5)*(1-m/.6)}
      if(env.other){const dc=env.other.s-s;if(Math.abs(dc)<5&&Math.abs(c-env.other.u)<1.2)J+=5}if(J<best){best=J;bu=c}}
    for(const e of cars){const dc=e.s-s-e.l/2-.5,rel=v-e.v*e.dir;if(dc>0&&dc<60&&rel>0&&Math.abs(this.u-e.u)<e.w/2+.5)near=Math.min(near,dc/rel)}
    this.uT+=((this.done?env.end??bu:bu)-this.uT)*ease(dt,3.6);const TH=GRIP;const thd=clamp(Math.atan((this.uT-this.u)/(v*.55+3)),-.34,.34),need=v*v*Math.abs(kn),om=(thd-this.th)*3.8,sk=this.slide,cap=GRIP*mix(mix(7.7,5.6,this.tk),12.6,sk),th=(env.showy?5.4:7.4)*TH;
    if(need>th&&this.hold<=0&&v>11)this.hold=env.showy?.75:.42;this.hold-=dt;const slide=this.hold>0||(this.was&&need>th-1.4),stop=near<1.15||(best>40&&near<2.2);return{steer:clamp(om*Math.max(v,4.5)/cap+(slide?Math.sign(kn)*.35:0),-1,1),tuck:v*v*Math.abs(km)<5.6*TH&&near>2.2,brake:stop||(env.slow||0)>0,slide:slide&&v>8&&!stop}}
}
