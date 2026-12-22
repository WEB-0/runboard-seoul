// 땅: 남산의 비탈, 도시 바닥, 둘레의 산, 강
import {T,U,COMMON} from './engine.js';
import {rng} from './batch.js';
import {at,clamp,mix,sst,X,Z,H,LEN,N} from './route.js';
const tmp={};
export const near=(x,z,a,b)=>{let best=1e18,bi=0;a=Math.max(0,a|0);b=Math.min(N-1,b|0);for(let i=a;i<=b;i+=6){const dx=X[i]-x,dz=Z[i]-z,d=dx*dx+dz*dz;if(d<best){best=d;bi=i}}const c=bi;for(let i=Math.max(a,c-6);i<=Math.min(b,c+6);i++){const dx=X[i]-x,dz=Z[i]-z,d=dx*dx+dz*dz;if(d<best){best=d;bi=i}}const dx=x-X[bi],dz=z-Z[bi],h=H[bi];return{s:bi,u:dx*Math.cos(h)+dz*Math.sin(h),d:Math.sqrt(best)}};
// 값 잡음
const hsh=(x,y)=>{let n=Math.imul(x|0,374761393)+Math.imul(y|0,668265263)|0;n=Math.imul(n^n>>>13,1274126177);return((n^n>>>16)>>>0)/4294967296};
export const vn=(x,y)=>{const i=Math.floor(x),j=Math.floor(y);let f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);return mix(mix(hsh(i,j),hsh(i+1,j),f),mix(hsh(i,j+1),hsh(i+1,j+1),f),g)};
export const fbm=(x,y,o=4)=>{let a=.5,s=0,n=0;for(let i=0;i<o;i++){s+=a*vn(x,y);n+=a;a*=.5;x=x*2.03+17.1;y=y*2.03+9.7}return s/n};
export const ridge=(x,y,o=5)=>{let a=.5,s=0,n=0,w=1;for(let i=0;i<o;i++){let v=1-Math.abs(vn(x,y)*2-1);v*=v;s+=a*v*w;n+=a;w=clamp(v*1.8,0,1);a*=.5;x=x*2.07+31.3;y=y*2.07+11.9}return s/n};
// ---------- 남산. 산 모양은 하나의 언덕이고, 길 둘레만 깎거나 돋운다
export const groundA=(x,z)=>clamp(75+(z+950)*.045-(x+660)*.05,34,104);
export const moundA=(x,z)=>{const g=groundA(x,z),r=Math.hypot(x+10,z+5)/420;return g+(198-g)*Math.exp(-r*r)+(fbm(x*.012,z*.012,3)-.5)*16*Math.exp(-r*r*.5)*sst(.12,.5,r)};
// 난간 너머로 도시가 보이게 비워 두는 곳: [쪽, s0, s1]
export const VISTA=[[1,-130,92],[-1,218,338],[1,372,520],[-1,585,700]];
export const vista=(s,d)=>{let v=0;for(const[q,a,b]of VISTA)if(q===d)v=Math.max(v,sst(a-16,a+10,s)*sst(b+16,b-10,s));return v};
const UPS={};   // 길 옆이 산 쪽인지 골짜기 쪽인지(m)
export const upside=(s,d)=>{const i=Math.round(s/4),k=d*10000+i;if(UPS[k]!==undefined)return UPS[k];let v=0,n=0;for(let j=-4;j<=4;j++){const q=(i+j)*4;at(q,tmp);const u=d*((d>0?tmp.wr:tmp.wl)+14),x=tmp.x+tmp.rx*u,z=tmp.z+tmp.rz*u;v+=moundA(x,z)-tmp.y;n++}v/=n;v=mix(v,-7,vista(i*4,d));return UPS[k]=v};
export const wallH=(s,d)=>clamp(upside(s,d)*.42,0,2.5);
// (s, 연석에서의 거리 e) -> 땅 높이
export const sideH=(s,d,e,M)=>{at(s,tmp);const y=tmp.y,up=upside(s,d),w=wallH(s,d);const v=vista(s,d);M=M-v*18*sst(2,26,e);const hi=y+(up>1.2?w+(Math.max(0,e-2.1))*.62:.05+Math.max(0,e-3)*.35),lo=y-.12-Math.max(0,e-2.0)*.62;return clamp(M,lo,hi)};
export const terrA=(x,z)=>{const M=moundA(x,z),q=near(x,z,0,1010);at(q.s,tmp);const d=q.u>0?1:-1,w=d>0?tmp.wr:tmp.wl,e=q.d-w;const edgeS=(q.s<=0||q.s>=1010);if(q.d>150||edgeS&&q.d>60)return{h:M,e,s:q.s,d};const h=sideH(q.s,d,Math.max(e,0),M);return{h:mix(h,M,sst(70,150,q.d)),e,s:q.s,d}};

// ---------- 땅 재질: 풀, 흙, 바위, 도시 바닥을 섞는다
export const groundMat=()=>new T.ShaderMaterial({name:'ground',glslVersion:T.GLSL3,uniforms:{...U},vertexShader:/*glsl*/`attribute vec4 aK;out vec3 vP,vN;out vec4 vK;out float vZ;void main(){vP=position;vN=normal;vK=aK;vec4 v=viewMatrix*vec4(position,1.);vZ=-v.z;gl_Position=projectionMatrix*v;}`,
  fragmentShader:COMMON+/*glsl*/`in vec3 vP,vN;in vec4 vK;in float vZ;out vec4 oC;uniform sampler2DArray tTileA,tTileN;
void main(){vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec3 N=normalize(vN);vec2 q=vP.xz;float n1=fb2(q*.05),n2=fb2(q*.31+5.);
 vec3 lawn=mix(texture(tTileA,vec3(q/2.,13.)).rgb,texture(tTileA,vec3(q.yx/7.3,13.)).rgb,.5)*(.55+.9*n1),soil=mix(texture(tTileA,vec3(q/3.,12.)).rgb,texture(tTileA,vec3(q.yx/8.7,12.)).rgb,.4)*(.6+.8*n2),rock=texture(tTileA,vec3((abs(N.x)>abs(N.z)?vP.zy:vP.xy)/5.,17.)).rgb*(.7+.6*n2);
 float st=1.-N.y;vec3 a=mix(soil,lawn*vec3(1.05,1.,.9),smoothstep(.42,.60,n2+(.5-vK.y)*.6));a=mix(a,rock,smoothstep(.30,.48,st+n2*.18-.08)*vK.w);
 // 떨어진 꽃잎
 float pt=0.;if(D<60.){vec2 c=q*9.;vec2 i=floor(c);vec2 r=h22(i);float e=length((fract(c)-.25-.5*r)*vec2(1.,1.5));pt=smoothstep(.24,.16,e)*step(h12(i+7.),.55*vK.z)*smoothstep(60.,20.,D);}a=mix(a,vec3(.86,.70,.74),max(pt*.9,vK.z*.16*n2));
 vec3 city=texture(tTileA,vec3(q/5.,2.)).rgb*(.10+.13*n1);a=mix(a,city,vK.x);
 Sf f;f.alb=a;f.N=N;f.emi=vec3(0);f.ngt=vec3(0.);f.rough=.95;f.metal=0.;f.ao=vK.x>.5?.65:.82;f.coat=0.;vec3 c=light(f,vP,V,vZ);
 // 밤에 멀리서 보이는 골목 불빛
 c+=vK.x*uNight*vec3(1.,.62,.30)*.05*smoothstep(.45,.75,fb2(q*.03));
 oC=vec4(haze(c,vP,V,D),1.);}`});
const mesh=(P,K,I,mat)=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(P),3));g.setAttribute('aK',new T.BufferAttribute(new Uint8Array(K.map(v=>clamp(v,0,1)*255)),4,true));g.setIndex(I);g.computeVertexNormals();g.computeBoundingSphere();return new T.Mesh(g,mat)};
export const grid=(x0,x1,z0,z1,st,fn,mat,skip)=>{const nx=Math.round((x1-x0)/st),nz=Math.round((z1-z0)/st),P=[],K=[],I=[];for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){const x=x0+i*st,z=z0+j*st,r=fn(x,z);P.push(x,r[0],z);K.push(r[1],r[2],r[3],r[4])}for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){if(skip&&skip(x0+(i+.5)*st,z0+(j+.5)*st))continue;const a=j*(nx+1)+i,b=a+1,c=a+nx+1,d=c+1;I.push(a,c,b, b,c,d)}return mesh(P,K,I,mat)};
export {mesh as groundMesh};
// ---------- 먼 산: 숲이 덮인 능선과 드러난 화강암
export const hillMat=()=>new T.ShaderMaterial({name:'hill',glslVersion:T.GLSL3,uniforms:{...U},vertexShader:/*glsl*/`attribute vec4 aK;out vec3 vP,vN;out vec4 vK;void main(){vP=position;vN=normal;vK=aK;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,fragmentShader:COMMON+/*glsl*/`in vec3 vP,vN;in vec4 vK;out vec4 oC;void main(){vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec3 N=normalize(vN);float n=fb2(vP.xz*.045),m=fb2(vP.xz*.011+3.);
 vec3 a=mix(vec3(.030,.048,.022),vec3(.062,.085,.030),n);a=mix(a,vec3(.16,.13,.115),smoothstep(.60,.75,m)*.45);a=mix(a,vec3(.27,.25,.22)*(.75+.5*n),smoothstep(.35,.7,vK.x+n*.25-.12));N=normalize(N+vec3(n-.5,0.,vn2(vP.zx*.09)-.5)*.7);
 Sf f;f.alb=a;f.N=N;f.emi=vec3(0);f.ngt=vec3(0);f.rough=1.;f.metal=0.;f.ao=.85;f.coat=0.;float nl=max(dot(N,uSun),0.);vec3 c=a*(uSunCol*nl+irr(N)*.85)/PI;oC=vec4(haze(c,vP,V,D),1.);}`});
// peaks: [x,z,높이,반지름,뾰족함]. 바닥 높이 base
export const hills=(peaks,x0,x1,z0,z1,st,base,mat,seed=0,rock=.5)=>{const nx=Math.round((x1-x0)/st),nz=Math.round((z1-z0)/st),P=[],K=[],I=[],h=(x,z)=>{let m=0;for(const[a,b,H,R,p]of peaks){const r=Math.hypot(x-a,z-b)/R;m=Math.max(m,H*Math.exp(-Math.pow(r,p)))}const e=Math.min(1,m/60);return base+m*(.72+.5*ridge(x*.0021+seed,z*.0021,5))+e*18*(ridge(x*.009+seed,z*.009,3)-.4)-14};const hh=[];for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++)hh.push(h(x0+i*st,z0+j*st));
  for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){const k=j*(nx+1)+i,y=hh[k],a=hh[k+(i<nx?1:0)],b=hh[k+(j<nz?nx+1:0)],sl=Math.hypot(a-y,b-y)/st;P.push(x0+i*st,y,z0+j*st);K.push(clamp((sl-.55)*1.4,0,1)*rock*2*sst(base+90,base+260,y),0,0,0)}for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i,b=a+1,c=a+nx+1,d=c+1;if(Math.max(hh[a],hh[b],hh[c],hh[d])<base-6)continue;I.push(a,c,b, b,c,d)}return mesh(P,K,I,mat)};
// ---------- 강
export const waterMat=()=>new T.ShaderMaterial({name:'water',glslVersion:T.GLSL3,uniforms:{...U,uAmp:{value:1}},vertexShader:/*glsl*/`out vec3 vP;out float vZ;void main(){vP=(modelMatrix*vec4(position,1.)).xyz;vec4 v=viewMatrix*vec4(vP,1.);vZ=-v.z;gl_Position=projectionMatrix*v;}`,
  fragmentShader:COMMON+/*glsl*/`in vec3 vP;in float vZ;out vec4 oC;uniform float uAmp;
float wv(vec2 p){float t=uTime;return vn2(p*.16+vec2(t*.20,t*.11))*.55+vn2(p*vec2(.42,.55)-vec2(t*.31,-t*.17))*.30+vn2(p*1.4+vec2(t*.6,t*.5))*.11+vn2(p*3.3-vec2(t*.9,t*.7))*.05;}
void main(){vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec2 p=vP.xz;float e=.22+D*.004;float h=wv(p),hx=wv(p+vec2(e,0.)),hz=wv(p+vec2(0.,e));float k=uAmp*.62/(1.+D*.0055);vec3 N=normalize(vec3((h-hx)/e*k,1.,(h-hz)/e*k));float fr=.02+.98*pow(1.-max(dot(N,V),0.),5.);
 vec3 R=reflect(-V,N);R.y=abs(R.y)+.012;R=normalize(R);vec3 sk=skyAt(R,3.2);
 // 건너편 도시가 물에 비친 모습: 낮은 쪽은 건물에 가려 어둡고, 불빛은 길게 늘어진다
 {float az=atan(R.x,-R.z);float hg=.05+.10*vn2(vec2(az*26.,1.))+.10*pow(vn2(vec2(az*9.,7.)),3.);float b=smoothstep(hg+.05,hg-.05,R.y);vec3 bl=irr(vec3(-R.x,.2,-R.z))*.05;float st=pow(vn2(vec2(az*95.,5.)),5.)*1.5+pow(vn2(vec2(az*37.,2.)),6.)*1.6;bl+=mix(vec3(1.,.66,.36),vec3(.75,.85,1.),step(.62,vn2(vec2(az*61.,9.))))*st*uLit*.75;sk=mix(sk,bl,b*.86);}vec3 deep=(uSunCol*.010+irr(vec3(0,1,0))*vec3(.012,.020,.022));
 vec3 rf=sk;float j=h12(gl_FragCoord.xy+fract(uTime)*71.);vec4 r=ssr(vP,R,2.4,j);rf=mix(rf,r.rgb,r.a);
 vec3 c=mix(deep,rf,clamp(fr*1.05,0.,1.));c+=uSunCol*pow(max(dot(R,uSun),0.),420.)*2.2*uShOn;oC=vec4(haze(c,vP,V,D),1.);}`});
