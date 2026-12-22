// 코스: 남산 꼭대기에서 잠실까지 이어지는 길 하나. 길 위의 자리는 s(출발점부터 간 거리)와 u(가운데 선에서 오른쪽으로 몇 m)로 적는다.
// 좌표는 x 동쪽, y 위, z 남쪽. 방위각은 북쪽이 0, 시계 방향으로 는다.
export const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t,sst=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const D=Math.PI/180;
// [길이 m, 꺾는 각(오른쪽 +), 내리막 %, 왼쪽 폭, 오른쪽 폭, 구역 이름]  폭은 가운데 선에서 연석까지
const SEG=[
  [120,   0,  7.0, 4.3,4.3,'namsan'],
  [ 90, -52,  9.5],
  [ 45,   0, 10.5],
  [112,  96, 11.0],
  [ 85,   0, 11.5],
  [ 96, -76, 11.0],
  [ 50,   0, 11.0],
  [118, 100, 11.0],
  [ 70,  -8, 10.0],
  [ 60,  20,  9.0, 4.6,4.6,'huam'],
  [ 64, -34,  9.0],
  [ 56,  24,  8.0],
  [ 40,  30,  6.0, 6.5,7.0,'sungnye'],
  [ 52, -62,  5.0],
  [ 46,  32,  4.5, 9.5,9.8],
  [400,   0,  4.6,10.2,10.2,'sejong'],
  [ 72,  90,  3.6,10.2,10.2,'gwanghwamun'],
  [112,   0,  4.0, 7.6,7.6,'yulgok'],
  [ 58,  78,  4.2],
  [ 76,   4,  4.4, 7.4,7.4],
  [ 58, -82,  4.2, 8.4,8.4,'jongno'],
  [120,   9,  4.4],
  [130, -18,  4.4],
  [120,   9,  4.4],
  [ 60,  84,  5.0, 6.6,6.6],
  [ 34,   0,  6.0, 4.6,4.6,'tunnel'],
  [110,  20,  8.4, 4.3,4.3],
  [110, -12,  8.0],
  [ 40,   0,  3.0, 6.0,6.0,'river'],
  [448,   0,  0.9,10.0,10.0],
  [ 40,   0,  1.0, 7.5,7.5,'yeouido'],
  [ 98,  88,  1.4, 6.0,6.0],
  [ 96,  30,  1.1],
  [104, -52,  1.0],
  [100,  46,  1.0],
  [110, -58,  0.9],
  [ 84, -40,  0.8],
  [120,-104,  0.8, 7.0,7.0],
  [260,   0,  0.6, 9.6,9.6,'towers'],
  [120,   8,  0.6, 8.2,8.2,'jamsil'],
  [150, -16,  0.5],
  [150,  14,  0.5],
  [200,  -6,  0.4],
  [160,   0,  0.3],
];
export const ZONES=[],START_Y=196;
const L0=SEG.reduce((a,s)=>a+s[0],0);export const LEN=Math.floor(L0),N=LEN+1;
const F=()=>new Float32Array(N);
export const X=F(),Y=F(),Z=F(),H=F(),K=F(),G=F(),B=F(),WL=F(),WR=F();
{// 구간표를 1 m 간격으로 펴고, 굽이와 물매와 폭이 갑자기 바뀌지 않게 앞뒤로 섞는다
  const k0=new Float64Array(N),g0=new Float64Array(N),l0=new Float64Array(N),r0=new Float64Array(N);let at=0,wl=4,wr=4;
  for(const[len,turn,gr,a,b,name]of SEG){if(a)wl=a;if(b)wr=b;if(name)ZONES.push({name,s:at});for(let i=Math.round(at);i<Math.min(N,Math.round(at+len));i++){k0[i]=turn*D/len;g0[i]=gr/100;l0[i]=wl;r0[i]=wr}at+=len}
  k0[N-1]=k0[N-2];g0[N-1]=g0[N-2];l0[N-1]=l0[N-2];r0[N-1]=r0[N-2];
  const blur=(a,w)=>{const o=new Float64Array(N),S=new Float64Array(N+1);for(let i=0;i<N;i++)S[i+1]=S[i]+a[i];for(let i=0;i<N;i++){let sum=0,n=2*w+1;const lo=i-w,hi=i+w;sum=S[Math.min(N,hi+1)]-S[Math.max(0,lo)];if(lo<0)sum+=a[0]*-lo;if(hi>=N)sum+=a[N-1]*(hi-N+1);o[i]=sum/n}return o};
  const k=blur(blur(k0,9),9),g=blur(blur(g0,16),16),l=blur(blur(l0,7),7),r=blur(blur(r0,7),7);
  let x=0,y=START_Y,z=0,h=287*D;
  for(let i=0;i<N;i++){X[i]=x;Y[i]=y;Z[i]=z;H[i]=h;K[i]=k[i];G[i]=g[i];WL[i]=l[i];WR[i]=r[i];B[i]=clamp(k[i]*3.2,-.075,.075);const hm=h+k[i]/2;x+=Math.sin(hm);z-=Math.cos(hm);y-=g[i];h+=k[i]}
}
ZONES.forEach((z,i)=>z.e=i+1<ZONES.length?ZONES[i+1].s:LEN);
export const Zs=Object.fromEntries(ZONES.map(z=>[z.name,z]));
export const zoneAt=s=>{let z=ZONES[0];for(const q of ZONES)if(q.s<=s)z=q;return z};
export const FINISH=LEN-95;
const lerp=(A,i,t)=>A[i]+(A[i+1]-A[i])*t;
// 길 위 한 점의 모든 것. 시작 전과 끝난 뒤는 곧게 이어 간다
export const at=(s,o={})=>{const q=clamp(s,0,LEN-1e-3),i=Math.floor(q),t=q-i,e=s-q;o.s=s;o.h=lerp(H,i,t);o.k=lerp(K,i,t);o.g=lerp(G,i,t);o.b=lerp(B,i,t);o.wl=lerp(WL,i,t);o.wr=lerp(WR,i,t);const sn=Math.sin(o.h),cs=Math.cos(o.h);o.x=lerp(X,i,t)+sn*e;o.y=lerp(Y,i,t)-o.g*e;o.z=lerp(Z,i,t)-cs*e;o.fx=sn;o.fz=-cs;o.rx=cs;o.rz=sn;return o};
// (s,u,위로 h) -> 세계 좌표
const tmp={};
export const place=(s,u=0,h=0,o=[0,0,0])=>{const p=at(s,tmp);o[0]=p.x+p.rx*u;o[1]=p.y+h-u*p.b;o[2]=p.z+p.rz*u;return o};
// 세계 좌표 -> 가장 가까운 (s,u). hint 둘레만 찾는다
export const nearest=(x,z,hint=-1,span=60)=>{let best=1e18,bi=0;const a=hint<0?0:Math.max(0,Math.floor(hint-span)),b=hint<0?N:Math.min(N,Math.ceil(hint+span)),st=hint<0?4:1;for(let i=a;i<b;i+=st){const dx=X[i]-x,dz=Z[i]-z,d=dx*dx+dz*dz;if(d<best){best=d;bi=i}}
  if(st>1){const c=bi;for(let i=Math.max(0,c-4);i<Math.min(N,c+5);i++){const dx=X[i]-x,dz=Z[i]-z,d=dx*dx+dz*dz;if(d<best){best=d;bi=i}}}
  const dx=x-X[bi],dz=z-Z[bi],h=H[bi];return{s:bi+dx*Math.sin(h)-dz*Math.cos(h),u:dx*Math.cos(h)+dz*Math.sin(h),d:Math.sqrt(best),i:bi}};
