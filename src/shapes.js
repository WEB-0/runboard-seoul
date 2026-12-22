// 작은 물건의 모양을 코드로 빚는다: 엽전, 널, 홍살문, 솥뚜껑, 방망이, 감투, 메밀묵, 도깨비 머리
// 재질 번호(d 의 첫 수)와 발광(둘째 수)은 tools/규격.md 의 표를 따른다. 앞면은 +z
import {T} from './engine.js';
import {Batch,box,lin} from './batch.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),TAU=Math.PI*2;
export const M4=(x=0,y=0,z=0,rx=0,ry=0,rz=0,sc=1)=>new T.Matrix4().compose(V(x,y,z),new T.Quaternion().setFromEuler(new T.Euler(rx,ry,rz)),typeof sc==='number'?V(sc,sc,sc):V(...sc));
// 재질: 색, 층, 발광
export const mt=(hex,L=0,em=0,p=0)=>({c:lin(hex),d:[L,em,p,0]});
const fr=M=>(a,b,c)=>{const v=V(a,b,c).applyMatrix4(M);return[v.x,v.y,v.z]};
export const bx=(B,M,w,h,d,m,o={})=>box(B,fr(M),-w/2,w/2,o.y0??-h/2,(o.y0??-h/2)+h,-d/2,d/2,m,{faces:o.faces||'fblrtu'});
// 돌림 모양: prof 는 [반지름, 높이] 를 아래에서 위로
export const lathe=(B,M,prof,seg,m,o={})=>{const n=prof.length,N=new T.Matrix3().getNormalMatrix(M),v=V(),w=V(),at=i=>typeof m==='function'?m(i):m;for(let k=0;k<n-1;k++){const[a0,b0]=prof[k],[a1,b1]=prof[k+1];if(Math.abs(a0-a1)+Math.abs(b0-b1)<1e-5)continue;const mm=at(k);B.room((seg+1)*2,seg*6);const s=B.v;
    const nr=q=>{const p=o.flat?k:Math.max(0,q-1),r=o.flat?k+1:Math.min(n-1,q+1),dx=prof[r][0]-prof[p][0],dy=prof[r][1]-prof[p][1],l=Math.hypot(dx,dy)||1;return[dy/l,-dx/l]},N0=nr(k),N1=nr(k+1);
    for(let i=0;i<=seg;i++){const t=i/seg*TAU,c=Math.cos(t),d=Math.sin(t),wb=o.wob?1+o.wob(t,k):1,wb1=o.wob?1+o.wob(t,k+1):1;for(const[r,y,nn]of[[a0*wb,b0,N0],[a1*wb1,b1,N1]]){v.set(c*r,y,d*r).applyMatrix4(M);w.set(c*nn[0],nn[1],d*nn[0]).applyMatrix3(N).normalize();B.vert(v.x,v.y,v.z,w.x,w.y,w.z,i/seg*3,y*3,mm.c,1,mm.d)}}
    for(let i=0;i<seg;i++){const a=s+i*2;B.I[B.k++]=a;B.I[B.k++]=a+1;B.I[B.k++]=a+2;B.I[B.k++]=a+1;B.I[B.k++]=a+3;B.I[B.k++]=a+2}}};
const make=f=>{const B=new Batch(2048);f(B);return B.geometry()};
const ball=(r,h=r,n=6)=>Array.from({length:n+1},(_,i)=>{const a=-Math.PI/2+i/n*Math.PI;return[Math.cos(a)*r+1e-4,Math.sin(a)*h]});

// ---------- 엽전: 둥근 테, 네모 구멍, 네 글자 자리의 돋을새김
export const coin=()=>make(B=>{const m=mt('#e0a53a',51,46),d=mt('#a86f1c',51,26),R=.36,H=.105,W=.034,seg=24,I=M4(),q=(r,t)=>[Math.cos(t)*r,Math.sin(t)*r],sq=t=>{const c=Math.cos(t),s=Math.sin(t),k=H/Math.max(Math.abs(c),Math.abs(s));return[c*k,s*k]};
  for(const z of[1,-1])for(let i=0;i<seg;i++){const a=i/seg*TAU,b=(i+1)/seg*TAU,f=(p,h)=>[p[0]*z,p[1],h*z];const ring=(A0,A1,B0,B1,h0,h1,mm)=>B.quad(f(A0,h0),f(A1,h1),f(B1,h1),f(B0,h0),[[0,0],[1,0],[1,1],[0,1]],mm);ring(q(R*.80,a),q(R,a),q(R*.80,b),q(R,b),W,W,m);ring(sq(a),q(R*.80,a),sq(b),q(R*.80,b),W*.62,W*.62,d)}
  for(let i=0;i<seg;i++){const a=q(R,i/seg*TAU),b=q(R,(i+1)/seg*TAU);B.quad([a[0],a[1],W],[a[0],a[1],-W],[b[0],b[1],-W],[b[0],b[1],W],[[0,0],[1,0],[1,1],[0,1]],m)}
  for(const z of[1,-1])for(const[x,y]of[[0,.205],[0,-.205],[.205,0],[-.205,0]])for(const o of[-.028,.012,.046])bx(B,M4(x,y+o,z*W*.72),.085,.018,.014,m,{faces:'fblrtu'})});

// ---------- 널: 짚단에 걸친 널빤지. 끝이 s=0, 다가오는 쪽이 +z 로 len 만큼. 화살 무늬는 밤에 빛난다
export const ramp=(len=3.8,w=1.5,h=.95)=>make(B=>{const wd=mt('#b98a52',7),dk=mt('#6f4a28',7),th=.07,a=Math.atan2(h,len),L=Math.hypot(h,len),P=M4(0,h/2-th/2,len/2,a,0,0),str=mt('#d9b25c',7);bx(B,P,w,th,L,wd);
  for(const x of[-w/2+.05,w/2-.05])bx(B,P.clone().multiply(M4(x,th*.7,0)),.09,.05,L,mt('#b3291e',0,60));
  for(let i=0;i<3;i++)for(const e of[-1,1])bx(B,P.clone().multiply(M4(e*.24,th*.52+.004,L*.30-i*L*.27,0,-e*.72,0)),.70,.012,.17,mt(['#ffd36a','#ffb13c','#ff8a2a'][i],0,235),{faces:'t'});
  // 짚단
  const S=M4(0,h*.42,.50,0,0,Math.PI/2);lathe(B,S,[[.001,-w*.62],[.36,-w*.60],[.33,-w*.3],[.36,0],[.33,w*.3],[.36,w*.60],[.001,w*.62]],14,str,{wob:(t,k)=>.05*Math.sin(t*9+k)});for(const y of[-w*.3,w*.3])lathe(B,S,[[.345,y-.03],[.37,y],[.345,y+.03]],14,mt('#8a6428',7));
  for(const x of[-w*.38,w*.38])bx(B,M4(x,h*.28,.10),.10,h*.62,.10,dk)});

// ---------- 솥뚜껑
export const lid=()=>make(B=>{const m=mt('#3a3d42',1),g=mt('#7fd8ff',0,120);lathe(B,M4(),[[.62,.02],[.64,.06],[.60,.09],[.42,.17],[.20,.215],[.001,.225]],26,m);lathe(B,M4(),[[.655,.015],[.665,.045],[.645,.065]],26,g);lathe(B,M4(0,.22,0),[[.055,0],[.05,.05],[.10,.075],[.10,.11],[.001,.125]],12,m);for(let i=0;i<4;i++)bx(B,M4(Math.cos(i*1.5708)*.40,.175,Math.sin(i*1.5708)*.40,0,-i*1.5708,-.36),.17,.018,.035,m)});

// ---------- 도깨비 물건 셋
export const club=()=>make(B=>{const w=mt('#7a4a22',7),g=mt('#f0b63c',51,70),r=mt('#d23a24',0,70);const K=M4(0,0,0,0,0,-.62);const P=[[.001,-.62],[.055,-.60],[.05,-.50],[.052,-.30],[.075,-.05],[.13,.22],[.165,.42],[.15,.56],[.09,.63],[.001,.65]];lathe(B,K,P,14,w);for(const y of[-.46,-.12])lathe(B,K,[[.058,y-.025],[.085,y],[.058,y+.025]],14,g);
  for(let j=0;j<4;j++)for(let i=0;i<6;i++){const t=(i+j*.5)/6*TAU,y=.16+j*.125,R=[.115,.152,.155,.115][j];lathe(B,K.clone().multiply(M4(Math.cos(t)*R,y,Math.sin(t)*R,0,-t,-1.5708)),[[.036,0],[.026,.045],[.001,.075]],6,g)}
  bx(B,K.clone().multiply(M4(0,-.72,0,0,.4,0)),.02,.2,.02,r);lathe(B,K.clone().multiply(M4(0,-.90,0)),[[.05,-.12],[.045,0],[.015,.09]],8,r)});
export const hat=()=>make(B=>{const k=mt('#20222a',21,0),e=mt('#7fe9ff',0,170),I=M4(0,-.2,0);// 감투: 말총으로 뜬 턱진 모자
  lathe(B,I,[[.30,0],[.31,.22],[.24,.25],[.23,.50],[.16,.56],[.001,.57]],18,k);lathe(B,I,[[.312,.0],[.33,.03],[.312,.06]],18,e);lathe(B,I,[[.312,.19],[.322,.215],[.312,.235]],18,e)});
export const jelly=()=>make(B=>{const j=mt('#8d7f74',0,16),w=mt('#8c3f1e',7,8),y=mt('#f3c03a',0,40),g=mt('#4f9a3c',0,30);bx(B,M4(0,-.10,0),.86,.05,.62,w);bx(B,M4(0,-.055,0),.90,.03,.66,mt('#5f2812',7,8),{faces:'fblr'});for(const x of[-.36,.36])for(const z of[-.24,.24])bx(B,M4(x,-.24,z),.05,.26,.05,w);
  for(let i=0;i<5;i++)bx(B,M4(-.26+i*.13,.065,0,0,0,-.10),.105,.24,.40,j);for(const[x,z]of[[-.16,.05],[0,-.06],[.14,.07]])bx(B,M4(x,.205,z,0,x*9,0),.13,.02,.035,x?g:y)});

// ---------- 홍살문: 붉은 기둥 둘, 가로대 둘, 그 위로 솟은 살과 가운데 태극
export const gate=(w,H=7.4)=>make(B=>{const r=mt('#b5301f',7,34),r2=mt('#d8452a',7,64),st=mt('#8f8a80',2),W=w+.7;for(const x of[-W,W]){lathe(B,M4(x,0,0),[[.24,0],[.21,H*.5],[.19,H+.5],[.10,H+.75],[.001,H+.95]],14,r);lathe(B,M4(x,0,0),[[.46,0],[.44,.42],[.28,.5]],10,st)}
  for(const y of[H-1.15,H-.15])bx(B,M4(0,y,0),W*2+1.5,.20,.16,r2);const n=Math.round(W*2/.5);for(let i=0;i<=n;i++){const x=-W+i*W*2/n;if(i&&i<n){bx(B,M4(x,H-.35,0),.055,2.15,.055,r);lathe(B,M4(x,H+.72,0),[[.028,0],[.085,.10],[.001,.42]],4,r2,{flat:1})}}
  // 태극: 붉은 쪽과 푸른 쪽
  const R=.62,Y=H+.75,sg=30;for(const z of[1,-1]){for(let i=0;i<sg;i++){const a=i/sg*TAU,b=(i+1)/sg*TAU,q=(t,k)=>[Math.cos(t)*R*k*z,Y+Math.sin(t)*R*k,.09*z],up=(a+b)/2<Math.PI;B.quad(q(a,.02),q(a,1),q(b,1),q(b,.02),[[0,0],[1,0],[1,1],[0,1]],up?mt('#e2372a',0,150):mt('#1f57c8',0,150))}for(const[cx,m]of[[-.5,mt('#e2372a',0,150)],[.5,mt('#1f57c8',0,150)]])for(let i=0;i<16;i++){const a=i/16*TAU,b=(i+1)/16*TAU,q=(t,k)=>[(cx*R+Math.cos(t)*R*.5*k)*z,Y+Math.sin(t)*R*.5*k,.096*z];B.quad(q(a,.02),q(a,1),q(b,1),q(b,.02),[[0,0],[1,0],[1,1],[0,1]],m)}}
  lathe(B,M4(0,Y,-.09,Math.PI/2,0,0),[[R,0],[R+.05,.09],[R,.18]],30,mt('#f0b63c',51,40));for(const x of[-W,W])lathe(B,M4(x,H+.55,0),[[.30,0],[.34,.10],[.22,.16]],12,mt('#f0b63c',51,40))});

// ---------- 내기에 져서 돌아간 모습: 빗자루, 부지깽이, 절굿공이. 길에 누운 채로 놓는다
export const relic=k=>make(B=>{const R=M4(0,.10,0,Math.PI/2,0,0);if(k===0){lathe(B,R,[[.02,-.2],[.022,.9]],8,mt('#8a5a2c',7));lathe(B,R,[[.17,-.85],[.15,-.6],[.05,-.22],[.03,-.15]],14,mt('#d8ae58',7),{wob:(t)=>.16*Math.sin(t*11)});lathe(B,R,[[.058,-.27],[.066,-.24],[.05,-.2]],10,mt('#c63422',0,30))}
  else if(k===1){lathe(B,R,[[.03,-.8],[.028,.8]],8,mt('#6d4526',7));lathe(B,R,[[.001,-1.0],[.034,-.94],[.032,-.72]],8,mt('#ff6a1c',0,255))}
  else{lathe(B,R,[[.001,-.72],[.10,-.69],[.115,-.5],[.10,-.22],[.05,-.1],[.045,.1],[.05,.2],[.10,.3],[.115,.56],[.10,.74],[.001,.77]],12,mt('#c69a62',7))}});

// ---------- 도깨비 머리: 얼굴빛, 부릅뜬 눈, 주먹코, 엄니. 저마다 다른 머리 모양이 뒤에서도 눈에 띈다
export const head=(k,o)=>make(B=>{const s=mt(o.skin,0,10),dk=mt(o.dark,0,0),ey=mt('#fff1b0',0,255),pu=mt('#1a0d08',0),th=mt('#fff6e0',0,40),hr=mt(o.hair,7,0),I=M4(0,.0,0);
  lathe(B,I,ball(.142,.172,12).map(([r,y])=>[r*(y<0?1+.10*Math.sin(-y*14):1),y]),22,s);
  for(const x of[-1,1]){lathe(B,M4(x*.056,.030,.122,1.45,0,0),ball(.036,.020,6),12,ey);lathe(B,M4(x*.054,.030,.140,1.45,0,0),ball(.013,.010,4),8,pu);bx(B,M4(x*.060,.078,.128,-.2,0,x*.42),.092,.026,.036,dk);lathe(B,M4(x*.142,.005,0,0,0,-x*1.3),[[.045,0],[.030,.05],[.001,.11]],8,s);lathe(B,M4(x*.040,-.092,.124,.12,0,0),[[.014,0],[.010,.025],[.001,.052]],6,th)}
  lathe(B,M4(0,-.018,.146,.2,0,0),ball(.040,.036,6),12,mt(o.nose,0,16));bx(B,M4(0,-.092,.120,-.12,0,0),.125,.022,.03,mt('#3a0f0c',0));
  if(k===0){// 빗자루: 짚 다발 같은 머리를 붉은 끈으로 묶었다
    lathe(B,M4(0,.03,-.02),[[.156,-.04],[.158,.05],[.11,.13],[.060,.185]],18,hr,{wob:t=>.05*Math.sin(t*13)});lathe(B,M4(0,.20,-.025,-.22,0,0),[[.052,0],[.060,.05],[.13,.24],[.205,.40],[.17,.41],[.001,.36]],20,hr,{wob:(t,i)=>i>1?.14*Math.sin(t*12):0});lathe(B,M4(0,.225,-.03,-.22,0,0),[[.062,-.02],[.078,0],[.062,.025]],14,mt('#d2321e',0,60))}
  else if(k===1){// 부지깽이: 끝에 불씨가 남은 뾰족한 상투
    lathe(B,M4(0,.03,-.02),[[.156,-.05],[.158,.05],[.115,.125],[.05,.17]],18,hr);lathe(B,M4(0,.18,-.02,-.12,0,0),[[.050,0],[.036,.08],[.044,.12],[.034,.30],[.028,.40]],10,hr);lathe(B,M4(0,.18,-.02,-.12,0,0),[[.030,.39],[.036,.45],[.022,.52],[.001,.57]],10,mt('#ff6418',0,255));lathe(B,M4(0,.265,-.03,-.12,0,0),[[.045,-.012],[.056,0],[.045,.014]],10,mt('#e8b040',51,40))}
  else{// 절굿공이: 넓은 갓
    lathe(B,M4(0,.02,-.02),[[.155,-.05],[.157,.05],[.12,.12]],18,hr);const g=mt('#14161c',21,0);lathe(B,M4(0,.118,-.012,-.06,0,0),[[.33,-.012],[.335,0],[.13,.024],[.115,.03],[.098,.215],[.088,.222],[.001,.224]],28,g);lathe(B,M4(0,.118,-.012,-.06,0,0),[[.001,-.004],[.33,-.014]],28,g);lathe(B,M4(0,.15,-.012,-.06,0,0),[[.114,0],[.120,.012],[.112,.026]],24,mt('#c8322a',0,50));for(const x of[-1,1])for(let i=0;i<7;i++)lathe(B,M4(x*(.135-.006*i),.06-.045*i,.045+.008*i),ball(.011,.011,4),6,mt(i%2?'#f1c24a':'#2f8f86',0,60))}});
export {ball};
