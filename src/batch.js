// 고정물 묶음: 면을 쌓아 큰 메시 하나로 만들고, 둘레의 가로등과 간판 빛을 꼭짓점에 굽는다
import {T} from './engine.js';
export const rng=seed=>{let a=seed>>>0;const f=()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296};f.r=(a,b)=>a+(b-a)*f();f.i=(a,b)=>Math.floor(f.r(a,b+1));f.pick=l=>l[Math.floor(f()*l.length)];return f};
export const lin=h=>[1,3,5].map(i=>{const c=parseInt(h.slice(i,i+2),16)/255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4});
const grow=(a,n)=>{const b=new a.constructor(Math.max(n,a.length*2));b.set(a);return b};
// ---- 밤에 빛나는 것들. 12 m 칸으로 나눠 찾는다
export class Lights{constructor(){this.m=new Map();this.n=0;this.all=[]}
  add(x,y,z,c,pw,o={}){const l={x,y,z,r:c[0]*pw,g:c[1]*pw,b:c[2]*pw,nx:o.nx||0,ny:o.ny||0,nz:o.nz||0,down:o.down||0,reach:o.reach||Math.min(34,Math.sqrt(pw)*4.2)};this.all.push(l);const R=l.reach;for(let i=Math.floor((x-R)/12);i<=Math.floor((x+R)/12);i++)for(let k=Math.floor((z-R)/12);k<=Math.floor((z+R)/12);k++){const q=i*4096+k;let a=this.m.get(q);if(!a)this.m.set(q,a=[]);a.push(l)}this.n++}
  at(x,y,z,nx,ny,nz,o){o[0]=o[1]=o[2]=0;const a=this.m.get(Math.floor(x/12)*4096+Math.floor(z/12));if(!a)return o;for(let i=0;i<a.length;i++){const l=a[i],dx=l.x-x,dy=l.y-y,dz=l.z-z,d2=dx*dx+dy*dy+dz*dz;if(d2>l.reach*l.reach)continue;const d=Math.sqrt(d2)+1e-4;let w=(nx*dx+ny*dy+nz*dz)/d;w=w*.86+.14;if(w<=0)continue;if(l.down){const c=dy/d;if(c<=0)continue;w*=c*c}else if(l.nx||l.nz||l.ny){const c=-(l.nx*dx+l.ny*dy+l.nz*dz)/d;if(c<=-.1)continue;w*=c*.9+.1}
      const f=1-d2/(l.reach*l.reach);w*=f*f/(d2+1.4);o[0]+=l.r*w;o[1]+=l.g*w;o[2]+=l.b*w}return o}}
const q8=v=>Math.max(0,Math.min(255,Math.round(v*255))),s8=v=>Math.max(-127,Math.min(127,Math.round(v*127)));
export class Batch{
  constructor(n=4096){this.v=0;this.k=0;this.P=new Float32Array(n*3);this.Nn=new Int8Array(n*4);this.UV=new Float32Array(n*2);this.C=new Uint8Array(n*4);this.D=new Uint8Array(n*4);this.G=new Uint8Array(n*4);this.I=new Uint32Array(n*2)}
  room(v,i){const n=this.v+v;if(n*3>this.P.length){const m=Math.max(n,this.P.length/3*2);for(const[k,s]of[['P',3],['Nn',4],['UV',2],['C',4],['D',4],['G',4]])this[k]=grow(this[k],m*s)}if(this.k+i>this.I.length)this.I=grow(this.I,this.k+i)}
  vert(x,y,z,nx,ny,nz,u,v,c,ao,d){const i=this.v++;this.P[i*3]=x;this.P[i*3+1]=y;this.P[i*3+2]=z;this.Nn[i*4]=s8(nx);this.Nn[i*4+1]=s8(ny);this.Nn[i*4+2]=s8(nz);this.UV[i*2]=u;this.UV[i*2+1]=v;const j=i*4;this.C[j]=q8(Math.sqrt(c[0]));this.C[j+1]=q8(Math.sqrt(c[1]));this.C[j+2]=q8(Math.sqrt(c[2]));this.C[j+3]=q8(ao);this.D[j]=d[0];this.D[j+1]=d[1]||0;this.D[j+2]=d[2]||0;this.D[j+3]=d[3]||0;return i}
  // 네 점(바깥에서 보아 반시계). uv: 네 개의 [u,v]. ao: 수 하나 또는 네 개. div: [가로, 세로]로 잘게
  quad(a,b,c,d,uv,m,div,ao=1){const e1=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],e2=[d[0]-a[0],d[1]-a[1],d[2]-a[2]];let nx=e1[1]*e2[2]-e1[2]*e2[1],ny=e1[2]*e2[0]-e1[0]*e2[2],nz=e1[0]*e2[1]-e1[1]*e2[0];let l=Math.hypot(nx,ny,nz)||1;nx/=l;ny/=l;nz/=l;const nu=div?div[0]:1,nv=div?div[1]:1;this.room((nu+1)*(nv+1),nu*nv*6);const A=ao.length?ao:[ao,ao,ao,ao],col=m.c||[1,1,1],dat=m.d;const s=this.v;
    for(let j=0;j<=nv;j++)for(let i=0;i<=nu;i++){const x=i/nu,y=j/nv,w0=(1-x)*(1-y),w1=x*(1-y),w2=x*y,w3=(1-x)*y,f=k=>a[k]*w0+b[k]*w1+c[k]*w2+d[k]*w3;this.vert(f(0),f(1),f(2),nx,ny,nz,uv[0][0]*w0+uv[1][0]*w1+uv[2][0]*w2+uv[3][0]*w3,uv[0][1]*w0+uv[1][1]*w1+uv[2][1]*w2+uv[3][1]*w3,col,A[0]*w0+A[1]*w1+A[2]*w2+A[3]*w3,dat)}
    const w=nu+1;for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const p=s+j*w+i;this.I[this.k++]=p;this.I[this.k++]=p+1;this.I[this.k++]=p+w+1;this.I[this.k++]=p;this.I[this.k++]=p+w+1;this.I[this.k++]=p+w}}
  // 불러온 모델을 자리에 맞춰 더한다. o.tint 색, o.scale
  add(g,M,o={}){const p=g.attributes.position.array,n=g.attributes.normal.array,u=g.attributes.uv.array,c=g.attributes.aCol.array,d=g.attributes.aDat.array,gt=g.attributes.aNgt.array,ix=g.index.array,N=p.length/3,s=this.v,e=M.elements;this.room(N,ix.length);const t=o.tint,k=t?[Math.sqrt(t[0]),Math.sqrt(t[1]),Math.sqrt(t[2])]:null,nl=1/Math.hypot(e[0],e[1],e[2]);
    for(let i=0;i<N;i++){const x=p[i*3],y=p[i*3+1],z=p[i*3+2],a=n[i*4]*nl,b=n[i*4+1]*nl,f=n[i*4+2]*nl,q=s+i;this.P[q*3]=e[0]*x+e[4]*y+e[8]*z+e[12];this.P[q*3+1]=e[1]*x+e[5]*y+e[9]*z+e[13];this.P[q*3+2]=e[2]*x+e[6]*y+e[10]*z+e[14];this.Nn[q*4]=e[0]*a+e[4]*b+e[8]*f;this.Nn[q*4+1]=e[1]*a+e[5]*b+e[9]*f;this.Nn[q*4+2]=e[2]*a+e[6]*b+e[10]*f;this.UV[q*2]=u[i*2];this.UV[q*2+1]=u[i*2+1];const j=i*4,h=q*4;const L=d[j];const tk=k&&(o.all||L===0||L===48);this.C[h]=tk?c[j]*k[0]:c[j];this.C[h+1]=tk?c[j+1]*k[1]:c[j+1];this.C[h+2]=tk?c[j+2]*k[2]:c[j+2];this.C[h+3]=c[j+3];this.D[h]=L;this.D[h+1]=d[j+1];this.D[h+2]=d[j+2];this.D[h+3]=o.seed||0;this.G[h]=gt[j];this.G[h+1]=gt[j+1];this.G[h+2]=gt[j+2]}
    for(let i=0;i<ix.length;i++)this.I[this.k+i]=ix[i]+s;this.k+=ix.length;this.v+=N}
  // 밤 조명 굽기
  bake(L,amb=[0,0,0]){const o=[0,0,0];for(let i=0;i<this.v;i++){const j=i*4;L.at(this.P[i*3],this.P[i*3+1],this.P[i*3+2],this.Nn[j]/127,this.Nn[j+1]/127,this.Nn[j+2]/127,o);for(let c=0;c<3;c++){const was=this.G[j+c]/255,v=was*was*4+o[c]+amb[c];this.G[j+c]=q8(Math.sqrt(Math.min(v,4)/4))}}return this}
  geometry(){const g=new T.BufferGeometry(),n=this.v;g.setAttribute('position',new T.BufferAttribute(this.P.slice(0,n*3),3));g.setAttribute('normal',new T.BufferAttribute(this.Nn.slice(0,n*4),4,true));g.setAttribute('uv',new T.BufferAttribute(this.UV.slice(0,n*2),2));g.setAttribute('aCol',new T.BufferAttribute(this.C.slice(0,n*4),4,true));g.setAttribute('aDat',new T.BufferAttribute(this.D.slice(0,n*4),4,false));g.setAttribute('aNgt',new T.BufferAttribute(this.G.slice(0,n*4),4,true));
    const I=n<65536?new Uint16Array(this.I.subarray(0,this.k)):this.I.slice(0,this.k);g.setIndex(new T.BufferAttribute(I,1));g.computeBoundingSphere();g.computeBoundingBox();return g}
}
// 자리(원점, 도는 각)에 놓인 상자. 앞면은 +z. faces: 'f 앞 b 뒤 l 왼 r 오른 t 위'
export const frame=(x,y,z,h)=>{const c=Math.cos(h),s=Math.sin(h);return(a,b,d)=>[x+a*c+d*s,y+b,z-a*s+d*c]};
export const box=(B,F,x0,x1,y0,y1,z0,z1,m,o={})=>{const w=x1-x0,h=y1-y0,d=z1-z0,ts=o.ts||1,f=o.faces||'fblrt',u=(a,b)=>[[0,0],[a/ts,0],[a/ts,b/ts],[0,b/ts]],ao=o.ao??1,dv=o.div;
  if(f.includes('f'))B.quad(F(x0,y0,z1),F(x1,y0,z1),F(x1,y1,z1),F(x0,y1,z1),u(w,h),m,dv,ao);if(f.includes('b'))B.quad(F(x1,y0,z0),F(x0,y0,z0),F(x0,y1,z0),F(x1,y1,z0),u(w,h),m,dv,ao);
  if(f.includes('r'))B.quad(F(x1,y0,z1),F(x1,y0,z0),F(x1,y1,z0),F(x1,y1,z1),u(d,h),m,dv,ao);if(f.includes('l'))B.quad(F(x0,y0,z0),F(x0,y0,z1),F(x0,y1,z1),F(x0,y1,z0),u(d,h),m,dv,ao);
  if(f.includes('t'))B.quad(F(x0,y1,z1),F(x1,y1,z1),F(x1,y1,z0),F(x0,y1,z0),u(w,d),o.top||m,null,1);if(f.includes('u'))B.quad(F(x0,y0,z0),F(x1,y0,z0),F(x1,y0,z1),F(x0,y0,z1),u(w,d),m,null,.5)};
