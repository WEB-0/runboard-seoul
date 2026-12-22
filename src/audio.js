// 소리: 녹음 파일 없이 모두 그 자리에서 합성한다. 바퀴, 바람, 미끄러짐, 다리 이음매, 지나가는 차, 폭죽, 그리고 휘모리장단에 얹은 배경 음악(장구, 북, 꽹과리, 징, 가야금, 태평소)
import {clamp,mix,sst} from './route.js';
const mtof=m=>440*2**((m-69)/12);
export const BPM=136;
export class Sound{
  constructor(){this.on=true;this.ctx=null;this.z={drum:0,mel:0,pad:.6,gy:.8,bass:.5,kk:0,lp:9000};this.rk=0}
  start(){if(this.ctx){this.ctx.resume?.();return}const A=globalThis.AudioContext||globalThis.webkitAudioContext;if(!A)return;let c;try{c=this.ctx=new A({latencyHint:'interactive'})}catch(e){return}
    const g=(v,to)=>{const n=c.createGain();n.gain.value=v;if(to)n.connect(to);return n},bq=(type,f,q,to)=>{const n=c.createBiquadFilter();n.type=type;n.frequency.value=f;n.Q.value=q;if(to)n.connect(to);return n};this.g=g;this.bq=bq;
    const comp=c.createDynamicsCompressor();comp.threshold.value=-14;comp.ratio.value=5;comp.attack.value=.004;comp.release.value=.18;
    // 마지막에 부드러운 천장을 둔다. 넘어질 때처럼 갑자기 커지는 소리도 찢어지지 않는다
    const lim=c.createWaveShaper(),lc=new Float32Array(1025);for(let i=0;i<1025;i++){const x=(i/512-1)*2,a=Math.abs(x);lc[i]=Math.sign(x)*(a<.6?a:.6+.36*Math.tanh((a-.6)/.36))}lim.curve=lc;lim.connect(c.destination);comp.connect(g(.5,lim));
    this.out=g(0,comp);this.out.gain.linearRampToValueAtTime(this.on?.9:0,c.currentTime+1.2);
    // 울림: 평소에는 바깥 공기만큼, 터널에서는 길게
    const ir=(len,dec,lp)=>{const n=Math.floor(c.sampleRate*len),b=c.createBuffer(2,n,c.sampleRate);for(let ch=0;ch<2;ch++){const d=b.getChannelData(ch);let y=0;for(let i=0;i<n;i++){const t=i/n;y+=((Math.random()*2-1)*Math.pow(1-t,dec)-y)*lp;d[i]=y}}return b};this.wet=g(.10,this.out);const cv=c.createConvolver();cv.buffer=ir(2.6,3.2,.42);cv.connect(this.wet);this.fx=g(1,this.out);this.send=g(1,cv);this.fx.connect(this.send);
    const N=c.sampleRate*4,nb=c.createBuffer(1,N,c.sampleRate),nd=nb.getChannelData(0);for(let i=0;i<N;i++)nd[i]=Math.random()*2-1;this.nb=nb;const pb=c.createBuffer(1,N,c.sampleRate),pd=pb.getChannelData(0);let b0=0,b1=0,b2=0;for(let i=0;i<N;i++){const w=nd[i];b0=.99765*b0+w*.0990460;b1=.96300*b1+w*.2965164;b2=.57000*b2+w*1.0526913;pd[i]=(b0+b1+b2+w*.1848)*.16}this.pb=pb;
    const loop=(buf,to,rate=1)=>{const s=c.createBufferSource();s.buffer=buf;s.loop=true;s.playbackRate.value=rate;s.connect(to);s.start(0,Math.random()*3);return s};
    // 바퀴
    this.roll=g(0,this.fx);this.rollF=bq('bandpass',520,.7,this.roll);this.rollS=loop(pb,this.rollF);this.rum=g(0,this.fx);loop(pb,bq('lowpass',110,.8,this.rum),.7);this.hum=g(0,this.fx);this.humO=c.createOscillator();this.humO.type='sawtooth';this.humO.frequency.value=60;this.humO.connect(bq('lowpass',300,1.2,this.hum));this.humO.start();
    // 바람
    const pan=c.createStereoPanner?c.createStereoPanner():null;this.wind=g(0,pan||this.fx);if(pan)pan.connect(this.fx);this.wpan=pan;this.windF=bq('bandpass',700,.55,this.wind);loop(pb,this.windF,.9);this.hiss=g(0,this.fx);loop(nb,bq('bandpass',4600,.5,this.hiss));
    // 미끄러질 때 우레탄이 갈리는 소리
    this.sl=g(0,this.fx);this.slF=bq('bandpass',1500,1.5,this.sl);loop(nb,this.slF);this.sl2=g(0,this.fx);this.slO=c.createOscillator();this.slO.type='sawtooth';this.slO.frequency.value=190;const ws=c.createWaveShaper(),cu=new Float32Array(257);for(let i=0;i<257;i++){const x=i/128-1;cu[i]=Math.tanh(x*3)}ws.curve=cu;this.slF2=bq('bandpass',760,2.2,this.sl2);this.slO.connect(ws);ws.connect(this.slF2);this.slO.start();const vb=c.createOscillator(),vg=g(26);vb.frequency.value=31;vb.connect(vg);vg.connect(this.slO.frequency);vb.start();
    // 도시의 낮은 웅성거림
    this.city=g(0,this.fx);loop(pb,bq('bandpass',360,.4,this.city),.5);this.birds=g(0,this.fx);
    this.roar=g(0,this.fx);this.roarF=bq('bandpass',420,.6,this.roar);loop(pb,this.roarF,1.1);this.roar2=g(0,this.fx);loop(nb,bq('highpass',3800,.5,this.roar2));
    this.mus=g(0,null);this.musF=bq('lowpass',9000,.4,this.out);this.mus.connect(this.musF);this.musS=g(.22,this.send);this.musF.connect(this.musS);this.mus.gain.linearRampToValueAtTime(1.05,c.currentTime+3);this.ly={};for(const k of['gy','bass','drum','mel','pad','kk'])this.ly[k]=g(0,this.mus);this.step=0;this.next=c.currentTime+.4;this.t0=0}
  mute(b){this.on=!b;if(this.ctx)this.out.gain.setTargetAtTime(this.on?.9:0,this.ctx.currentTime,.08)}
  pause(b){if(!this.ctx)return;if(b)this.out.gain.setTargetAtTime(this.on?.18:0,this.ctx.currentTime,.12);else this.out.gain.setTargetAtTime(this.on?.9:0,this.ctx.currentTime,.12)}
  hide(b){if(this.ctx)b?this.ctx.suspend():this.ctx.resume()}
  // 매 화면마다: 빠르기와 미끄러짐, 구역에 맞춰 소리를 옮긴다
  frame(o){const c=this.ctx;if(!c||c.state!=='running')return;const t=c.currentTime,s=(p,v,k=.05)=>p.setTargetAtTime(v,t,k),v=o.v||0,x=clamp(v/28,0,1.2),g=o.ground?1:0;
    s(this.roll.gain,g*(.04+.50*x)*(1-.5*o.slide)*(v>.4?1:0));s(this.rollF.frequency,300+950*x);s(this.rollS.playbackRate,.6+.7*x);s(this.rum.gain,g*.27*x);s(this.hum.gain,g*.045*x*(1-o.slide));s(this.humO.frequency,24+v*3.9);
    s(this.wind.gain,.66*x*x*(o.tuck?.72:1)+.014);s(this.windF.frequency,380+950*x+Math.sin(t*1.7)*90);if(this.wpan)s(this.wpan.pan,clamp(Math.sin(t*.9)*.18+(o.lean||0)*.5,-.6,.6));s(this.hiss.gain,g*(o.wet||0)*.11*x+.0);
    const k=g*o.slide*clamp(v/16,0,1);s(this.sl.gain,k*.62,.025);s(this.slF.frequency,1050+v*46,.03);s(this.sl2.gain,k*.12,.03);s(this.slO.frequency,120+v*5.2,.03);s(this.city.gain,(o.city||0)*.42,.6);
    s(this.wet.gain,mix(.09,.62,o.tunnel||0),.25);const z=this.z;Object.assign(z,o.mus||{});const R=this.rk=o.rush?1:0,q=o.hush?.25:1;s(this.ly.gy.gain,z.gy*q,.5);s(this.ly.bass.gain,(z.bass+R*.25)*q,.3);s(this.ly.drum.gain,Math.max(z.drum,R)*q,.25);s(this.ly.mel.gain,Math.max(z.mel,R*.8)*q,.4);s(this.ly.pad.gain,z.pad,1.2);s(this.ly.kk.gain,Math.max(z.kk||0,R),.12);s(this.musF.frequency,R?12000:z.lp,.3);s(this.roar.gain,R*.55,.08);s(this.roarF.frequency,R?760:260,.3);s(this.roar2.gain,R*.05,.1);this.music(t)}
  // ---------- 짧은 소리
  noise(o){const c=this.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+(o.at||0),s=c.createBufferSource();s.buffer=o.pink?this.pb:this.nb;s.loop=true;const e=this.g(0,null),f=this.bq(o.type||'bandpass',o.f||1000,o.q??.8,e);let out=e;if(o.pan!==undefined&&c.createStereoPanner){const p=c.createStereoPanner();p.pan.setValueAtTime(o.pan,t);if(o.pan1!==undefined)p.pan.linearRampToValueAtTime(o.pan1,t+o.d);e.connect(p);out=p}out.connect(this.fx);if(o.f1)f.frequency.setValueAtTime(o.f,t),f.frequency.exponentialRampToValueAtTime(o.f1,t+o.d);s.connect(f);const a=o.a??.004;e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(o.g,t+a);e.gain.exponentialRampToValueAtTime(.0004,t+o.d);s.start(t,Math.random()*3);s.stop(t+o.d+.05)}
  tone(o){const c=this.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+(o.at||0),s=c.createOscillator(),e=this.g(0,o.to||this.fx);s.type=o.type||'sine';s.frequency.setValueAtTime(o.f,t);if(o.f1)s.frequency.exponentialRampToValueAtTime(o.f1,t+(o.fd||o.d));s.connect(e);e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(o.g,t+(o.a??.004));e.gain.exponentialRampToValueAtTime(.0004,t+o.d);s.start(t);s.stop(t+o.d+.05)}
  joint(v){for(const at of[0,.67/Math.max(v,6)]){this.tone({f:88,f1:46,d:.14,g:.42,at});this.noise({f:900,q:.6,d:.05,g:.20,at})}}
  foot(){this.noise({f:620,q:.6,d:.13,g:.22,pink:1,a:.02});this.tone({f:92,f1:60,d:.08,g:.12})}
  scrape(k){this.noise({f:2600,f1:1300,q:1.6,d:.24,g:.12+.25*k});this.tone({f:170,f1:90,d:.12,g:.25*k,type:'triangle'})}
  thud(k){this.tone({f:120,f1:42,d:.22,g:Math.min(.6,.1*k)});this.noise({f:480,q:.5,d:.16,g:Math.min(.6,.12*k),pink:1})}
  crash(car){this.noise({f:900,q:.4,d:.4,g:.8,pink:1});this.tone({f:150,f1:38,d:.4,g:.42});if(car){this.noise({f:3200,f1:1500,q:2,d:.5,g:.2});for(const f of[392,494])this.tone({f,d:.55,g:.07,at:.18,type:'sawtooth',a:.02})}}
  pass(side,opp,near=1){const p=clamp(side,-1,1)*.8;this.noise({f:opp?1400:900,f1:opp?380:420,q:.7,d:opp?.5:.8,g:.30*near,pink:1,a:opp?.10:.2,pan:p*.6,pan1:p});this.tone({f:opp?165:120,f1:opp?96:92,d:opp?.55:.8,g:.10*near,type:'sawtooth',a:.12})}
  chime(n){const s=[72,74,76,79,81,84,86,88,91];const m=s[clamp(n,0,s.length-1)];this.tone({f:mtof(m),d:.42,g:.085,type:'triangle'});this.tone({f:mtof(m)*2.003,d:.24,g:.028})}
  now(at=0){const c=this.ctx;return c&&c.state==='running'?c.currentTime+at:null}
  // 엽전: 이어 주울수록 높아지는 다섯 음
  coin(n){const s=[69,72,74,76,79,81,84,86,88,91,93],m=s[Math.min(s.length-1,n-1)]+12,t=this.now();if(t===null||t-(this.lc||0)<.028)return;this.lc=t;this.tone({f:mtof(m),d:.20,g:.050});this.tone({f:mtof(m)*2.76,d:.09,g:.022});this.tone({f:mtof(m)*1.5,d:.11,g:.018,type:'triangle'})}
  fire(k=0){this.noise({f:420,f1:1900,q:.9,d:.26,g:.20,pink:1,a:.05});this.tone({f:mtof(64+k*3),f1:mtof(76+k*3),d:.20,g:.07,type:'triangle'})}
  full(){const t=this.now();if(t!==null)[76,81,88].forEach((m,i)=>this.pluck(m,.16,t+i*.07,.5,this.fx))}
  rush(){this.noise({f:260,f1:5200,q:.6,d:.65,g:.55,a:.10});this.tone({f:70,f1:190,d:.5,g:.30,type:'sawtooth'});const t=this.now();if(t===null)return;this.drum('덩',.9,t,this.fx);for(let i=0;i<7;i++)this.kkw(.050+.010*i,i===6?.6:.09,t+i*.052,this.fx);this.piri(81,.42,.11,t+.05,this.fx,-5)}
  jump(){this.tone({f:240,f1:560,d:.15,g:.10,type:'triangle'});this.noise({f:900,f1:1900,q:.8,d:.14,g:.12})}
  ramp(){const t=this.now();if(t!==null)this.drum('덩',.8,t,this.fx);this.noise({f:500,f1:2600,q:.7,d:.42,g:.26,a:.06});this.tone({f:190,f1:640,d:.34,g:.10,type:'triangle'})}
  land(k){this.tone({f:130,f1:44,d:.2,g:.18+.4*k});this.noise({f:700,q:.5,d:.14,g:.12+.3*k,pink:1})}
  roof(n){const t=this.now();if(t!==null)this.drum('덩',.95,t,this.fx);this.noise({f:1500+n*180,q:3,d:.16,g:.22});this.tone({f:mtof(57+Math.min(n,8)*2.5),f1:mtof(69+Math.min(n,8)*2.5),d:.2,g:.13,type:'triangle'})}
  turn(n){this.noise({f:700+n*260,f1:2600+n*300,q:1.4,d:.22,g:.22,a:.06});const t=this.now();if(t!==null)this.pluck(76+n*3,.16,t+.05,.4,this.fx)}
  poof(){this.noise({f:1100,f1:180,q:.4,d:.42,g:.62,pink:1});this.tone({f:320,f1:70,d:.20,g:.34});this.noise({f:5200,q:1.6,d:.18,g:.10,at:.04})}
  item(k){const t=this.now();if(t===null)return;const n={b:[69,76,81,88],h:[88,84,79,76],m:[72,76,72,79]}[k]||[72,76,79];n.forEach((m,i)=>this.pluck(m,.20,t+i*.075,.6,this.fx));if(k==='b')this.drum('덩',1,t+.02,this.fx)}
  lidhit(){this.kkw(.09,.5,this.now(),this.fx);this.tone({f:210,f1:160,d:.6,g:.24});this.tone({f:333,d:.45,g:.10})}
  gate(rank){const t=this.now();if(t===null)return;this.jing(.30,t,this.fx);[[76,0,.14],[79,.15,.14],[81,.30,.55]].forEach(([m,a,d])=>this.piri(m+(rank===1?3:0),d,.13,t+.08+a,this.fx,-2))}
  lose(){const t=this.now();if(t===null)return;this.jing(.34,t,this.fx);[[76,0,.3],[74,.32,.3],[72,.64,.3],[69,.96,1.1]].forEach(([m,a,d])=>this.piri(m,d,.11,t+.1+a,this.fx,2))}
  count(go){const t=this.now();if(t===null)return;if(!go){this.drum('쿵',1.15,t,this.fx);this.drum('쿵',.5,t+.006,this.fx)}else{this.drum('덩',1.3,t,this.fx);this.kkw(.12,.8,t,this.fx);this.jing(.22,t,this.fx);this.piri(81,.7,.12,t+.02,this.fx,-4)}}
  haechi(){const t=this.now();if(t!==null)[69,72,76,81,84,88,93].forEach((m,i)=>this.pluck(m,.17,t+i*.06,.9,this.fx))}
  // ---------- 악기
  pluck(m,g,t,d,to){const c=this.ctx,f=mtof(m),o=c.createOscillator(),o2=c.createOscillator(),lp=this.bq('lowpass',5200,1.4,null),e=this.g(0,to);o.type='sawtooth';o2.type='triangle';for(const x of[o,o2]){x.frequency.setValueAtTime(f*1.018,t);x.frequency.exponentialRampToValueAtTime(f,t+.035)}
    // 농현: 줄을 눌러 흔드는 떨림
    if(d>.35){const v=c.createOscillator(),vg=this.g(0,null);v.frequency.value=6.2;v.connect(vg);vg.connect(o.frequency);vg.connect(o2.frequency);vg.gain.setValueAtTime(0,t+.10);vg.gain.linearRampToValueAtTime(f*.012,t+.24);v.start(t);v.stop(t+d+.05)}
    lp.frequency.setValueAtTime(Math.min(9000,f*9),t);lp.frequency.exponentialRampToValueAtTime(Math.max(300,f*1.4),t+d*.7);const g1=this.g(.5,lp);o.connect(g1);o2.connect(lp);lp.connect(e);e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(g,t+.004);e.gain.exponentialRampToValueAtTime(g*.35,t+.09);e.gain.exponentialRampToValueAtTime(.0004,t+d);o.start(t);o2.start(t);o.stop(t+d+.05);o2.stop(t+d+.05)}
  // 태평소: 아래에서 밀어 올리며 붙고, 끝으로 갈수록 떨린다
  piri(m,d,g,t,to,bend=-1.2){const c=this.ctx,f=mtof(m),e=this.g(0,to),b1=this.bq('bandpass',1250,1.3,e),b2=this.bq('bandpass',2700,2.0,this.g(.55,e)),v=c.createOscillator(),vg=this.g(0,null);v.frequency.value=5.8;v.connect(vg);vg.gain.setValueAtTime(0,t);vg.gain.linearRampToValueAtTime(f*(d>.4?.020:.008),t+d*.9);
    for(const[ty,dt,k]of[['sawtooth',-4,.8],['square',5,.4]]){const o=c.createOscillator(),q=this.g(k,null);o.type=ty;o.detune.value=dt;o.frequency.setValueAtTime(f*2**(bend/12),t);o.frequency.exponentialRampToValueAtTime(f,t+.075);vg.connect(o.frequency);o.connect(q);q.connect(b1);q.connect(b2);o.start(t);o.stop(t+d+.16)}
    e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(g*1.6,t+.03);e.gain.linearRampToValueAtTime(g*1.15,t+.12);e.gain.setTargetAtTime(0,t+d*.88,.035);v.start(t);v.stop(t+d+.2)}
  hitn(type,f,q,g,d,t,to){const c=this.ctx,x=c.createBufferSource(),e=this.g(0,to),k=this.bq(type,f,q,e);x.buffer=this.nb;x.connect(k);e.gain.setValueAtTime(g,t);e.gain.exponentialRampToValueAtTime(.0005,t+d);x.start(t,Math.random()*3);x.stop(t+d+.03)}
  hitt(type,f0,f1,fd,g,d,t,to){const c=this.ctx,o=c.createOscillator(),e=this.g(0,to);o.type=type;o.frequency.setValueAtTime(f0,t);o.frequency.exponentialRampToValueAtTime(f1,t+fd);e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(g,t+.002);e.gain.exponentialRampToValueAtTime(.0005,t+d);o.connect(e);o.start(t);o.stop(t+d+.03)}
  // 장구: 쿵은 북편, 덕은 채편, 덩은 둘을 함께
  drum(k,g,t,to){if(k==='쿵'||k==='덩'){this.hitt('sine',165,74,.07,.50*g,.36,t,to);this.hitt('triangle',250,120,.05,.16*g,.12,t,to);this.hitn('lowpass',700,.6,.16*g,.05,t,to)}if(k==='덕'||k==='덩'){this.hitn('bandpass',2500,1.1,.34*g,.055,t,to);this.hitt('triangle',620,470,.03,.17*g,.075,t,to);this.hitn('highpass',6500,.6,.06*g,.03,t,to)}}
  kkw(g,d,t,to){if(t===null||t===undefined)return;const c=this.ctx,e=this.g(0,to),h=this.bq('highpass',900,.6,e);for(const[f,k]of[[842,1],[1217,.8],[1689,.7],[2310,.55],[3120,.4],[4050,.25]]){const o=c.createOscillator(),q=this.g(k*.5,h);o.type='square';o.frequency.value=f*(1+(Math.random()-.5)*.004);o.connect(q);o.start(t);o.stop(t+d+.03)}e.gain.setValueAtTime(g,t);e.gain.exponentialRampToValueAtTime(g*.4,t+.03);e.gain.exponentialRampToValueAtTime(.0004,t+d)}
  jing(g,t,to){for(const[f,k,d]of[[138,1,3.6],[139.6,.8,3.2],[207,.5,2.6],[277,.45,2.2],[371,.3,1.6],[498,.2,1.1]])this.hitt('sine',f*.985,f,.18,g*k*.5,d,t,to);this.hitn('bandpass',520,.7,g*.5,.25,t,to)}
  tick(){this.tone({f:1250,d:.05,g:.05,type:'triangle'})}
  boom(dist=250,k=1){const at=clamp(dist/343,0,1.4);this.tone({f:70,f1:32,d:.9,g:.55*k,at});this.noise({f:260,q:.4,d:1.3,g:.42*k,pink:1,at,type:'lowpass'});for(let i=0;i<14;i++)this.noise({f:3600+Math.random()*2600,q:2.4,d:.05,g:.05*k*Math.random(),at:at+.35+Math.random()*1.1})}
  // 사람들 함성: 모음 울림을 흉내 낸 여러 목소리
  cheer(d=2.4,k=1){const c=this.ctx;if(!c||c.state!=='running')return;const t=c.currentTime,o=this.g(0,this.fx);o.gain.setValueAtTime(0,t);o.gain.linearRampToValueAtTime(.12*k,t+.35);o.gain.setValueAtTime(.12*k,t+d*.55);o.gain.exponentialRampToValueAtTime(.0005,t+d);const f1=this.bq('bandpass',820,2.4,o),f2=this.bq('bandpass',1250,3.2,o),f3=this.bq('bandpass',2700,3,this.g(.4,o));for(let i=0;i<14;i++){const s=c.createOscillator(),b=170+Math.random()*250;s.type='sawtooth';s.frequency.setValueAtTime(b*.82,t);s.frequency.linearRampToValueAtTime(b*(1.05+Math.random()*.2),t+.4+Math.random()*.3);s.frequency.linearRampToValueAtTime(b*.8,t+d);const g=this.g(.10,null);s.connect(g);g.connect(f1);g.connect(f2);g.connect(f3);const l=c.createOscillator(),lg=this.g(4+Math.random()*6,null);l.frequency.value=4+Math.random()*3;l.connect(lg);lg.connect(s.frequency);const a=t+Math.random()*.25;s.start(a);l.start(a);s.stop(t+d);l.stop(t+d)}this.noise({f:1700,q:.6,d,g:.05*k,a:.4})}
  // ---------- 음악: 휘모리장단 여덟 장단을 되풀이한다. 구역에 따라 악기가 들고 나고, 질주하면 꽹과리와 태평소가 다 붙는다
  music(now){const S=60/BPM/4;while(this.next<now+.22){const n=this.step;this.bar(n,this.next);this.step++;this.next+=S;if(this.next<now-.5)this.next=now+.05}}
  bar(n,t){const b=Math.floor(n/16)%8,s=n%16,L=this.ly,z=this.z,R=this.rk,S=60/BPM/4,root=[33,33,36,38,33,33,29,31][b],hu=.92+Math.random()*.16;
    // 장구와 북
    if(z.drum>.02||R){const J={0:['덩',1],4:['덕',.72],6:['덕',.55],8:['쿵',.86],10:['덕',.66],11:['덕',.30],12:['쿵',.80],14:['덕',.42]}[s];if(J)this.drum(J[0],J[1]*hu,t,L.drum);if(b%4===3&&(s===13||s===15))this.drum('덕',.5,t,L.drum);if(s===4||s===10)this.drum('덕',.22,t-.036>this.ctx.currentTime?t-.036:t,L.drum);
      if((z.drum>.7||R)&&s%4===0){this.hitt('sine',135,45,.09,.46,.24,t,L.drum)}if((z.drum>.8||R)&&s%4===2)this.hitn('highpass',8200,.7,.075,.07,t,L.drum)}
    // 꽹과리: 갠지 갠지 갯
    if((z.kk||0)>.02||R){const k={0:[.075,.34],3:[.030,.07],4:[.045,.10],6:[.060,.20],8:[.040,.08],10:[.065,.24],12:[.040,.08],14:[.050,.12]}[s];if(k)this.kkw(k[0],k[1],t,L.kk)}
    if(s===0&&b%4===0&&(z.drum>.3||R))this.jing(.13,t,L.drum);
    // 낮은 줄
    const bs={0:[0,.24,2.6],3:[0,.15,1],4:[12,.16,1.4],6:[0,.19,1.6],8:[0,.22,1.6],10:[7,.16,1],11:[10,.13,1],12:[12,.18,1.6],14:[10,.15,1.6]}[s];if(bs){const c=this.ctx,f0=mtof(root+bs[0]),o=c.createOscillator(),o2=c.createOscillator(),e=this.g(0,L.bass),f=this.bq('lowpass',900,3.5,e),d=bs[2]*S;o.type='triangle';o2.type='sawtooth';o.frequency.value=o2.frequency.value=f0;f.frequency.setValueAtTime(1500,t);f.frequency.exponentialRampToValueAtTime(320,t+.16);const g2=this.g(.55,f);o2.connect(g2);o.connect(f);e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(bs[1],t+.006);e.gain.setTargetAtTime(0,t+d,.03);o.start(t);o2.start(t);o.stop(t+d+.2);o2.stop(t+d+.2)}
    // 가야금
    const GY=[[[0,81],[3,79],[6,76],[8,79],[10,76],[12,74]],[[0,76],[2,74],[4,72],[6,69],[8,72],[12,74],[14,76]],[[0,81],[3,84],[6,81],[8,79],[10,76],[12,79]],[[0,74],[2,76],[4,74],[6,72],[8,69],[12,64]],[[0,69],[2,72],[4,74],[6,76],[8,79],[10,76],[12,81]],[[0,84],[3,81],[6,79],[8,76],[11,74],[12,72]],[[0,81],[2,79],[4,76],[6,79],[8,76],[10,74],[12,72],[14,74]],[[0,76],[3,74],[6,72],[8,74],[12,79],[14,81]]][b];
    for(const[a,m]of GY)if(a===s){this.pluck(m,.115*hu,t,.62,L.gy);if(s===0)this.pluck(m-12,.085,t,.8,L.gy)}
    if(s===0&&z.pad>.02){const c=this.ctx,d=S*16,C=[[57,64,69],[57,64,72],[60,67,72],[62,69,74],[57,64,69],[57,64,72],[53,60,69],[55,62,71]][b];for(const m of C)for(const dt of[-6,6]){const o=c.createOscillator(),e=this.g(0,L.pad),f=this.bq('lowpass',1300,.5,e);o.type='sawtooth';o.frequency.value=mtof(m);o.detune.value=dt;o.connect(f);e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(.022,t+d*.4);e.gain.linearRampToValueAtTime(0,t+d*1.1);o.start(t);o.stop(t+d*1.15)}}
    // 태평소 가락
    if(z.mel>.02||R){const ML=[[[0,76,6],[6,79,2],[8,81,8]],[[0,84,3],[3,81,3],[6,79,2],[8,76,6],[14,79,2]],[[0,81,6],[6,84,2],[8,86,8]],[[0,88,3],[3,86,3],[6,84,2],[8,81,7]],[[0,88,6],[6,86,2],[8,84,4],[12,86,4]],[[0,81,7],[8,79,4],[12,76,4]],[[0,76,4],[4,79,4],[8,81,4],[12,84,4]],[[0,81,11]]][b];for(const[a,m,l]of ML)if(a===s)this.piri(m,l*S*.94,.075,t,L.mel)}}
}
