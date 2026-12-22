// 첫 화면의 제목 글씨 '런보드 서울'을 획으로 그려 index.html 의 <symbol id="logo"> 에 넣는다: node tools/제목.mjs
// 글자 한 칸은 가로 100, 세로 110. 획은 [굵기, 점들]. 오른쪽으로 기울이고, '런보드'의 바닥 획 셋을 이어 바퀴 달린 롱보드로 만든다
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const w=17,t=12.5,SK=-.23;
const G={
 서:[[w,[36,6],[31,46],[4,102]],[w,[33,44],[58,100]],[w,[88,-4],[88,116]],[w,[60,44],[88,44]]],
 울:[['o',50,13,16,t+1],[t+1,[-2,48],[102,48]],[t+1,[50,48],[50,66]],[t+.5,[12,66],[86,66],[86,85],[14,85],[14,107],[94,107]]],
 런:[[t+1.5,[8,7],[58,7],[58,30],[11,30],[11,53],[64,53]],[w,[90,-4],[90,78]],[w-1,[68,30],[90,30]],[w,[14,68],[14,102]]],
 보:[[w,[16,0],[16,62]],[w,[86,0],[86,62]],[w-2,[16,27],[86,27]],[w-1,[16,54],[86,54]],[w,[51,55],[51,98]]],
 드:[[w,[92,8],[14,8],[14,58],[94,58]]]};
// 굽은 획의 모서리는 각지게, 끝은 기울기에 맞춰 자른다
const poly=(W,ps)=>{const n=ps.length,L=[],R=[];for(let i=0;i<n;i++){const a=ps[Math.max(0,i-1)],b=ps[i],c=ps[Math.min(n-1,i+1)];let d1=[b[0]-a[0],b[1]-a[1]],d2=[c[0]-b[0],c[1]-b[1]];if(!i)d1=d2;if(i===n-1)d2=d1;const u=d=>{const l=Math.hypot(...d);return[d[0]/l,d[1]/l]};d1=u(d1);d2=u(d2);const m=u([d1[0]+d2[0],d1[1]+d2[1]]),nx=[-m[1],m[0]],k=W/2/Math.max(.35,nx[0]*-d1[1]+nx[1]*d1[0]);L.push([b[0]+nx[0]*k,b[1]+nx[1]*k]);R.push([b[0]-nx[0]*k,b[1]-nx[1]*k])}return[...L,...R.reverse()]};
const f=n=>+n.toFixed(1);
const word=(str,x,y,sc,gap,ex=[])=>{let out='';for(const ch of str){if(ch===' '){x+=46*sc;continue}for(const g of G[ch]){if(g[0]==='o'){const[,cx,cy,r,W]=g,X=p=>[f(x+(p[0]+(p[1]-110)*SK)*sc),f(y+p[1]*sc)];const ring=(q,rev)=>{const a=[];for(let i=0;i<28;i++){const t=(rev?-i:i)/28*6.28318;a.push(X([cx+Math.cos(t)*q,cy+Math.sin(t)*q]))}return'M'+a.map(p=>p.join(' ')).join('L')+'Z'};out+=ring(r+W/2)+ring(r-W/2,1);continue}out+='M'+poly(g[0],g.slice(1)).map(p=>[f(x+(p[0]+(p[1]-110)*SK)*sc),f(y+p[1]*sc)].join(' ')).join('L')+'Z'}x+=((ch==='깨'?122:100)+gap)*sc}
  // 뒤로 끌리는 획: [글자 기준 x, y, 길이, 굵기]
  for(const[a,b,len,W]of ex){const X=(p,q)=>[f(p),f(q)].join(' '),k=SK;out+=`M${X(a+(b-W/2)*0,b-W/2)}L${X(a+k*W,b+W/2)}L${X(a-len,b+W/2)}Z`}return[out,x]};
const Z=2.0,X0=34,Y0=4,P=(x,y)=>[f(X0+(x+(y-110)*SK)*Z),f(Y0+y*Z)],A=word('런보드',X0,Y0,Z,12),B=word('서울',346,277,1.32,12);
// 판: '런'의 ㄴ에서 '보'와 '드'의 가로획까지 한 줄로 잇고 앞코를 살짝 든다
const deck='M'+[[5.5,93.5],[318,93.5],[345,86],[352,93],[328,110.5],[5.5,110.5]].map(q=>P(...q).join(' ')).join('L')+'Z';
// 바퀴: 가운데가 뚫린 동그라미 둘
const ring=(cx,cy,q,rev)=>'M'+Array.from({length:32},(_,i)=>{const a=(rev?-i:i)/32*6.28318;return f(cx+Math.cos(a)*q)+' '+f(cy+Math.sin(a)*q)}).join('L')+'Z',wheels=[[116,246],[640,246]].map(([x,y])=>ring(x,y,21)+ring(x,y,7.5,1)).join('');
// 바람 줄: 왼쪽에서 가늘게 시작해 '서울'에 붙는다. [시작, 가운데 높이, 끝, 굵기]
const wind=[[-330,312,330,19],[60,342,300,6],[-330,372,314,19],[-60,403,280,6]].map(([x,y,x1,W])=>`M${f(x)} ${f(y+W*.5)}L${f(x1+W*.12)} ${f(y-W/2)}L${f(x1-W*.12)} ${f(y+W/2)}Z`).join('');
// 도깨비불: 뒷바퀴에서 뒤로 끌린다. 세운 불꽃 모양을 돌려 쓴다
const FX=86,FY=251,rot=-82/57.2958,fl=s=>{const q=(x,y)=>{x*=s;y*=s;return f(FX+x*Math.cos(rot)-y*Math.sin(rot))+' '+f(FY+x*Math.sin(rot)+y*Math.cos(rot))};return`M${q(-19,8)}C${q(-30,-16)} ${q(-6,-26)} ${q(-2,-62)}C${q(8,-46)} ${q(10,-34)} ${q(9,-26)}C${q(15,-30)} ${q(18,-37)} ${q(18,-46)}C${q(34,-22)} ${q(30,0)} ${q(19,9)}Z`};
const box=[0,-4,770,432];
const sym=`<symbol id="logo" overflow="visible" viewBox="${box.join(' ')}"><path class="wd" d="${wind}"/><path class="fl" d="${fl(1.35)}"/><path class="wh" d="${wheels}"/><path class="tx" d="${A[0]}${B[0]}"/><path class="tx" d="${deck}"/></symbol>`;
const F=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../index.html');let h=fs.readFileSync(F,'utf8');
if(process.argv[2]){fs.writeFileSync(process.argv[2],`<!DOCTYPE html><body style="margin:0;background:#2a2f4a"><svg style="display:none">${sym}</svg><style>.tx{fill:#fff6e6}.wd{fill:#fff6e6}.fl{fill:#54b4ff}.wh{fill:#ff6a35}</style><svg width="960" height="504" style="overflow:visible;margin-left:60px"><use href="#logo"/></svg>`)}
else{if(!/<symbol id="logo".*?<\/symbol>/s.test(h))throw new Error('index.html 에 제목 자리가 없음');h=h.replace(/<symbol id="logo".*?<\/symbol>/s,()=>sym);fs.writeFileSync(F,h);console.log('제목 글씨를 넣었습니다',sym.length)}
