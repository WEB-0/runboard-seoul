// 그리기: 하늘과 빛의 상태, 그림자, 모든 고정물이 함께 쓰는 셰이더, 그리고 화면 후처리(번짐, 속도 흐림, 색 보정)
import * as T from '../lib/three.min.js';
import {clamp,mix,sst} from './route.js';

// ---------- 모두가 나눠 쓰는 값
const V3=(...a)=>new T.Vector3(...a);
export const U={
  uTime:{value:0},uSun:{value:V3(0,1,0)},uSunCol:{value:V3()},uSH:{value:Array.from({length:9},()=>V3())},uGround:{value:V3()},
  tSky0:{value:null},tSky1:{value:null},uSkyMix:{value:0},uSkyE:{value:new T.Vector2(1,1)},tFog:{value:null},uFogV:{value:0},uFog:{value:new T.Vector4(.00035,.004,0,0)},
  uSkyV:{value:1},uNight:{value:0},uLit:{value:0},uWet:{value:0},uMoon:{value:V3(.9,.25,.1).normalize()},
  tSh0:{value:null},tSh1:{value:null},tSh2:{value:null},uShM:{value:[new T.Matrix4(),new T.Matrix4(),new T.Matrix4()]},uShR:{value:V3(16,80,360)},uShC:{value:V3()},uShOn:{value:1},uShTx:{value:V3(.01,.05,.2)},
  tTileA:{value:null},tTileN:{value:null},tFacA:{value:null},tFacN:{value:null},tShop:{value:null},tSign:{value:null},tSignM:{value:null},uTileS:{value:new Float32Array(64)},
  uLamp:{value:new Float32Array(16*4)},uLampC:{value:new Float32Array(16*4)},uLampN:{value:0},
  tPrev:{value:null},tPrevZ:{value:null},uPrevVP:{value:new T.Matrix4()},uNearFar:{value:new T.Vector2(.1,9000)},uRes:{value:new T.Vector2(1,1)},uTunnel:{value:0},uTunS:{value:new T.Vector2()},
};
export const sky={states:[],k:0};
// 해 상태 0..4 사이의 어디든. 색과 세기를 모두 섞는다
export const EXPO=[.205,.47,1.52,7.8,22.];   // 해 상태마다의 노출. 어두워질수록 눈이 적응하듯 밝힌다
export const setSky=k=>{const S=sky.states,a=clamp(Math.floor(k),0,S.length-2),t=clamp(k-a,0,1),A=S[a],B=S[a+1];sky.k=k;
  U.tSky0.value=A.tex;U.tSky1.value=B.tex;U.uSkyMix.value=t;U.uSkyE.value.set(A.scale*EXPO[a],B.scale*EXPO[a+1]);U.uFogV.value=(k+.5)/S.length;
  const el=mix(A.el,B.el,t)*Math.PI/180,az=282*Math.PI/180;U.uSun.value.set(Math.sin(az)*Math.cos(el),Math.sin(el),-Math.cos(az)*Math.cos(el));
  for(let i=0;i<9;i++)for(let c=0;c<3;c++)U.uSH.value[i].setComponent(c,mix(A.sh[i][c]*EXPO[a],B.sh[i][c]*EXPO[a+1],t));
  const sf=sst(-1.4,1.6,mix(A.el,B.el,t)),sc=[0,1,2].map(c=>mix(A.sunT[c]*EXPO[a],B.sunT[c]*EXPO[a+1],t)*20*sf);U.uSunCol.value.set(...sc);U.uShOn.value=sf>.002?1:0;
  const up=U.uSH.value[0].clone().multiplyScalar(.886227).add(U.uSH.value[1].clone().multiplyScalar(1.023327));U.uGround.value.copy(up).multiplyScalar(.17/Math.PI).add(U.uSunCol.value.clone().multiplyScalar(Math.max(0,U.uSun.value.y)*.17/Math.PI));
  U.uNight.value=sst(1.0,2.45,k);U.uLit.value=sst(.85,2.05,k);const sv=[.80,.62,.72,.95,1];U.uSkyV.value=mix(sv[a],sv[a+1],t)};

// ---------- 셰이더 조각
export const COMMON=/*glsl*/`
precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DShadow;
const float PI=3.14159265;
uniform float uTime,uSkyV,uSkyMix,uFogV,uNight,uLit,uWet,uShOn,uTunnel;uniform vec3 uSun,uSunCol,uGround,uMoon,uShR,uShC,uShTx;uniform vec3 uSH[9];uniform vec2 uSkyE,uTunS;uniform vec4 uFog;
uniform sampler2D tSky0,tSky1,tFog;uniform sampler2DShadow tSh0,tSh1,tSh2;uniform mat4 uShM[3];
uniform vec4 uLamp[16];uniform vec4 uLampC[16];uniform int uLampN;
float sq(float x){return x*x;}   // pow 는 음수를 거듭제곱하면 깨지는 기기가 있다
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float vn2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float fb2(vec2 p){return vn2(p)*.5+vn2(p*2.03+7.1)*.27+vn2(p*4.1+3.7)*.15+vn2(p*8.3+1.3)*.08;}
vec2 skyUV(vec3 d){float az=atan(d.x,-d.z),el=degrees(asin(clamp(d.y,-1.,1.)));return vec2(az/6.2831853+.5,pow(clamp((el+2.)/92.,0.,1.),.588235));}
vec3 skyAt(vec3 d,float lod){vec2 u=skyUV(d);vec3 a=textureLod(tSky0,u,lod).rgb,b=textureLod(tSky1,u,lod).rgb;return mix(a*a*uSkyE.x,b*b*uSkyE.y,uSkyMix);}
vec3 fogCol(vec3 d){float az=atan(d.x,-d.z);return texture(tFog,vec2(az/6.2831853+.5,uFogV)).rgb;}
vec3 irr(vec3 n){vec3 e=uSH[0]*.886227+(uSH[1]*n.y+uSH[2]*n.z+uSH[3]*n.x)*1.023327+(uSH[4]*n.x*n.y+uSH[5]*n.y*n.z+uSH[7]*n.x*n.z)*.858086*1.+uSH[6]*(.743125*n.z*n.z-.247708)*1.+uSH[8]*.429043*(n.x*n.x-n.y*n.y);return max(e,vec3(0))+uGround*PI*(.5-.5*n.y)+uSunCol*vec3(.062,.050,.040)*(.62+.38*dot(n,uSun));}
float shTap(int c,vec3 q){return c==0?texture(tSh0,q):c==1?texture(tSh1,q):texture(tSh2,q);}
float shadow(vec3 P,vec3 N,float vz){if(uShOn<.5)return 0.;float ndl=dot(N,uSun);vec3 d=P-uShC;float r=length(d);int c=r<uShR.x*.92?0:r<uShR.y*.92?1:2;if(r>uShR.z*.95)return 1.;
  float tx=c==0?uShTx.x:c==1?uShTx.y:uShTx.z;vec3 p=P+N*tx*(1.6+2.2*(1.-ndl));vec4 q=uShM[c]*vec4(p,1.);vec3 s=q.xyz*.5+.5;if(s.z>1.)return 1.;float ts=c==0?1./2048.:1./2048.;float o=0.;
  for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)o+=shTap(c,vec3(s.xy+vec2(i,j)*ts*(c==0?1.35:1.05),s.z-(c==2?.0006:.00025)));o/=9.;return c==2?mix(o,1.,smoothstep(.7,.95,r/uShR.z)):o;}
// 가까운 가로등들. xyz 자리, w 세기
vec3 lamps(vec3 P,vec3 N){vec3 c=vec3(0);for(int i=0;i<uLampN;i++){vec3 d=uLamp[i].xyz-P;float r=dot(d,d);d*=inversesqrt(r);float dn=max(d.y,0.);c+=uLampC[i].rgb*uLamp[i].w*max(dot(N,d)*.8+.2,0.)*dn*dn/(r+6.);}return c;}
float ggx(float nh,float a){float a2=a*a,d=nh*nh*(a2-1.)+1.;return a2/(PI*d*d);}
vec2 envB(float r,float nv){vec4 c0=vec4(-1,-.0275,-.572,.022),c1=vec4(1,.0425,1.04,-.04),k=r*c0+c1;float a=min(k.x*k.x,exp2(-9.28*nv))*k.x+k.y;return vec2(-1.04,1.04)*a+k.zw;}
// 유리에 비친 도시: 낮은 방향은 건너편 건물이 하늘을 가린다
vec3 envSky(vec3 R,float rough){vec3 r=vec3(R.x,max(R.y,.004),R.z);vec3 s=skyAt(r,rough*7.);float az=atan(R.x,-R.z)*9.;float hgt=.05+.30*h11(floor(az)+3.)*h11(floor(az)+9.);float b=smoothstep(hgt+.02+rough*.3,hgt-.02-rough*.3,R.y);vec3 bl=(irr(vec3(-R.x,.2,-R.z))*.09+uNight*vec3(.05,.042,.034)*step(.62,h12(floor(vec2(az*14.,R.y*90.)))));return mix(s,mix(bl,fogCol(R),.25),b*.8);}
vec3 haze(vec3 c,vec3 P,vec3 V,float d){float f=1.-exp(-pow(d*uFog.x,1.15)-uFog.y*0.);vec3 dir=-V;vec3 fc=fogCol(dir)*uSkyV;float g=pow(max(dot(dir,uSun),0.),10.);fc+=uSunCol*g*.017;float lowm=exp(-max(P.y-uFog.z,0.)*.006);return mix(c,fc,clamp(f*mix(.72,1.,lowm),0.,1.));}
struct Sf{vec3 alb,N,emi,ngt;float rough,metal,ao,coat;};
vec3 light(Sf s,vec3 P,vec3 V,float vz){float nv=max(dot(s.N,V),1e-3),nl=max(dot(s.N,uSun),0.);float sh=nl>0.?shadow(P,s.N,vz):0.;vec3 F0=mix(vec3(.04),s.alb,s.metal),dif=s.alb*(1.-s.metal);
  vec3 c=dif*(uSunCol*nl*sh/PI+irr(s.N)*s.ao/PI*(1.-uTunnel));vec3 H=normalize(V+uSun);float a=max(s.rough*s.rough,.002),nh=max(dot(s.N,H),0.),vh=max(dot(V,H),0.);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
  float k=a*.5+1e-4,vis=.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));c+=min(uSunCol*sh*nl*ggx(nh,a)*vis*F,vec3(24.));
  vec2 eb=envB(s.rough,nv);vec3 R=reflect(-V,s.N);float so=clamp(pow(nv+s.ao,1.5)-1.+s.ao,0.,1.);c+=envSky(R,s.rough)*(F0*eb.x+eb.y)*so*(1.-uTunnel);
  if(s.coat>0.){float cr=.04;float fr=.04+.96*pow(1.-nv,5.);c=c*(1.-fr*s.coat)+envSky(R,cr)*fr*s.coat*so*(1.-uTunnel);c+=min(uSunCol*sh*nl*ggx(nh,.004)*.25*(.04+.96*pow(1.-vh,5.)),vec3(18.))*s.coat;}
  c+=dif*s.ngt+s.emi;
#ifdef DYN
c+=dif*lamps(P,s.N)*(.35+.65*s.ao);
#endif
return c;}
// 지난 화면에서 비친 모습을 찾는다(젖은 길과 강물)
uniform sampler2D tPrev,tPrevZ;uniform mat4 uPrevVP;
vec4 ssrTap(vec2 u,float b,float blur){vec2 e=min(u,1.-u);float f=smoothstep(0.,.08,e.x)*smoothstep(0.,.06,1.-u.y);float l=blur*clamp(b*.05,.35,1.2);vec3 s=textureLod(tPrev,u,l).rgb*.4+(textureLod(tPrev,u+vec2(0.,.012)*l,l).rgb+textureLod(tPrev,u-vec2(0.,.012)*l,l).rgb)*.2+(textureLod(tPrev,u+vec2(0.,.03)*l,l+.6).rgb+textureLod(tPrev,u-vec2(0.,.03)*l,l+.6).rgb)*.1;return vec4(min(s,vec3(14.)),f);}
vec4 ssr(vec3 P,vec3 R,float blur,float jit){float t=.6+jit*.5,pt=0.;int tr=0;for(int i=0;i<26;i++){vec4 c=uPrevVP*vec4(P+R*t,1.);if(c.w<.1)return vec4(0);vec2 u=c.xy/c.w*.5+.5;if(u.x<0.||u.x>1.||u.y>1.||u.y<0.)return vec4(0);float z=textureLod(tPrevZ,u,0.).r;
  if(z<c.w-.05&&z>c.w-max(1.2,t*.30)){float a=pt,b=t,zz=z,ww=c.w;for(int j=0;j<5;j++){float m=(a+b)*.5;vec4 d=uPrevVP*vec4(P+R*m,1.);vec2 e=d.xy/d.w*.5+.5;float zm=textureLod(tPrevZ,e,0.).r;if(zm<d.w-.02){b=m;u=e;zz=zm;ww=d.w;}else a=m;}   // 맞은 자리를 반씩 좁혀 찾고, 물체 뒤를 지난 것이면 버린다
    if(ww-zz<.30+b*.04)return ssrTap(u,b,blur);
    if(++tr>2)break;}
  pt=t;t*=1.24;t+=.12;}
  // 끝내 못 맞히면 그 방향 멀리 보이는 것을 비춘다
  vec4 c=uPrevVP*vec4(R,0.);if(c.w<.05)return vec4(0);vec2 u=c.xy/c.w*.5+.5;if(u.x<0.||u.x>1.||u.y>1.||u.y<0.)return vec4(0);return ssrTap(u,24.,blur);}
`;
const VHEAD=/*glsl*/`
varying vec3 vP,vN;varying vec2 vUv;varying vec4 vCol;flat varying vec4 vDat;varying vec3 vNgt;varying float vZ;flat varying vec4 vIns;
`;
// 관절 변형: 점마다 뼈 네 개까지
export const SKINV=/*glsl*/`attribute vec4 aBI,aBW;uniform mat4 uB[20];mat4 skin(){ivec4 i=ivec4(aBI+.5);return uB[i.x]*aBW.x+uB[i.y]*aBW.y+uB[i.z]*aBW.z+uB[i.w]*aBW.w;}
`;
// ---------- 고정물 셰이더 하나로 건물, 랜드마크, 시설물, 차까지
export const worldMat=(o={})=>new T.ShaderMaterial({name:'world',glslVersion:T.GLSL3,side:o.double?T.DoubleSide:T.FrontSide,defines:{...(o.defines||{}),...(o.dyn?{DYN:1}:{})},uniforms:{...U,uTint:{value:V3(1,1,1)},uBrake:{value:0},uLedC:{value:V3(1,1,1)},uSelf:{value:1},...(o.uniforms||{})},
  vertexShader:/*glsl*/`
attribute vec4 aCol,aDat,aNgt;
#ifdef USE_INSTANCING
attribute vec4 aIns;attribute vec3 aInsN;
#endif
#ifdef SKIN
${SKINV}
#endif
#ifdef RID
out vec3 vB;
#endif
${VHEAD.replace(/varying/g,'out').replace('flat out','flat out')}
uniform float uTime;
void main(){vec4 p=vec4(position,1.);vec3 n=normal;vIns=vec4(1.,1.,1.,0.);
#ifdef RID
vB=position;
#endif
#ifdef SKIN
mat4 sk=skin();p=sk*p;n=normalize(mat3(sk)*n);
#endif
#ifdef HOP
p.y+=max(0.,sin(uTime*(6.+aIns.w*2.)+aIns.w*40.))*.13;
#endif
#ifdef USE_INSTANCING
p=instanceMatrix*p;n=mat3(instanceMatrix)*n;vIns=aIns;
#endif
p=modelMatrix*p;vN=mat3(modelMatrix)*n;vP=p.xyz;vUv=uv;vCol=vec4(aCol.rgb*aCol.rgb,aCol.a);vDat=aDat;vNgt=aNgt.rgb*aNgt.rgb*4.;
#ifdef USE_INSTANCING
vNgt+=aInsN*(.45+.55*max(n.y,0.));
#endif
vec4 v=viewMatrix*p;vZ=-v.z;gl_Position=projectionMatrix*v;}`,
  fragmentShader:COMMON+/*glsl*/`
${VHEAD.replace(/varying/g,'in').replace('flat in','flat in')}
out vec4 oC;uniform sampler2DArray tTileA,tTileN,tFacA,tFacN,tShop;uniform sampler2D tSign,tSignM;uniform vec3 uTint,uLedC;uniform float uBrake,uSelf;
#ifdef RID
in vec3 vB;uniform float uGhost;uniform vec3 uFire;
#endif
#ifdef PATCH
uniform sampler2D tPatch;
#endif
mat3 tbn(vec3 N,vec3 P,vec2 uv){vec3 dp1=dFdx(P),dp2=dFdy(P);vec2 d1=dFdx(uv),d2=dFdy(uv);vec3 p2=cross(dp2,N),p1=cross(N,dp1);vec3 t=p2*d1.x+p1*d2.x,b=p2*d1.y+p1*d2.y;float m=inversesqrt(max(max(dot(t,t),dot(b,b)),1e-20));return mat3(t*m,b*m,N);}
// 켜진 창 하나의 방 안: 뒷벽, 천장등, 커튼
vec3 room(vec2 cell,vec2 f,vec3 vt,float seed,vec2 dim,out float on){float r=h12(cell+seed*17.),r2=h12(cell*1.7+seed*5.+4.);on=r;vec3 c=r2<.55?vec3(1.,.74,.44):r2<.85?vec3(1.,.90,.74):vec3(.80,.92,1.);
  vec3 ro=vec3(f*dim,0.),rd=vec3(vt.xy,-max(abs(vt.z),.08));vec3 ir=1./rd;vec3 lo=vec3(0.,0.,-dim.x*1.1),hi=vec3(dim,0.);vec3 tt=max((lo-ro)*ir,(hi-ro)*ir);float t=min(tt.x,min(tt.y,tt.z));vec3 h=ro+rd*t;vec2 q=h.xy/dim;float back=step(tt.z,min(tt.x,tt.y)+1e-4);float ceilg=smoothstep(.93,1.,q.y);float w=.38+.62*q.y;float furn=back*step(q.y,.18+.34*h12(cell+floor(q.x*3.)+seed));w*=mix(1.,.30,furn);w*=mix(.75,1.,back);c*=w*(.55+.9*r2);c+=ceilg*vec3(1.6,1.45,1.2)*step(.35,fract(q.x*2.+r*3.))*.8;
  float cur=h12(cell+seed*3.+11.);if(cur<.42){float e=cur*1.4;float cv=step(f.x,e*.5)+step(1.-e*.5,f.x);c=mix(c,c*.35+vec3(.20,.16,.11)*(.8+.2*sin(f.x*70.)),min(cv,1.)*.85);}else if(cur<.60){float bl=step(1.-(cur-.42)*4.,f.y);c=mix(c,vec3(.42,.36,.27)*(.75+.25*step(.5,fract(f.y*22.))),bl*.8);}return c;}
void main(){vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;int L=int(vDat.x+.5);float pm=vDat.z;Sf s;s.alb=vCol.rgb;s.rough=.62;s.metal=0.;s.ao=vCol.a;s.coat=0.;s.emi=vec3(0);s.ngt=vNgt*uNight*1.95;s.N=N;float em=vDat.y/255.;vec2 px=fwidth(vUv);
#ifdef USE_INSTANCING
 vec3 insC=vIns.rgb;
#else
 vec3 insC=uTint;
#endif
 if(L<22){vec3 uv=vec3(vUv,float(L));vec4 a=texture(tTileA,uv),n=texture(tTileN,uv);s.alb*=a.rgb;vec3 nt=vec3(n.xy*2.-1.,0.);nt.z=sqrt(max(1.-dot(nt.xy,nt.xy),.05));if(L!=0)s.N=normalize(tbn(N,vP,vUv)*nt);s.rough=n.z;if(L==1||L==19)s.metal=.85;if(L==10)s.metal=.3;
   if(L<3||L==7||L==9)s.alb*=insC;}
 else if(L>=64&&L<80){float bay=pm;vec3 uv=vec3(vUv,float(L-64));vec4 a=texture(tFacA,uv),n=texture(tFacN,uv);float gl=a.a;s.alb*=a.rgb;vec3 nt=vec3(n.xy*2.-1.,0.);nt.z=sqrt(max(1.-dot(nt.xy,nt.xy),.05));mat3 M=tbn(N,vP,vUv);s.N=normalize(M*nt);s.rough=mix(n.z,.06,gl);s.metal=n.w*.6;
   vec2 cu=vUv*4.;vec2 cell=floor(cu);float sd=vDat.w+floor(pm)*.37;if(gl>.02){vec2 tilt=(h22(cell+sd)-.5)*.018;s.N=normalize(mix(s.N,normalize(N+M[0]*tilt.x+M[1]*tilt.y),gl));
     if(uLit>.01){float on;vec3 vt=vec3(dot(-V,M[0]),dot(-V,M[1]),dot(-V,N));vec3 rc=room(cell,fract(cu),vt,sd,vec2(3.4,3.1),on);float rat=(L==64||L==75?.46:L==72||L==73?.44:.36)*uLit;float fl=h12(vec2(cell.y,sd+31.));rat*=.45+1.1*fl;float w=smoothstep(rat+.02,rat-.02,on);float far=clamp(max(px.x,px.y)*4.*1.4-.35,0.,1.);vec3 avg=vec3(1.,.80,.56)*rat*.42;s.emi+=mix(rc*w*mix(.35,1.15,h12(cell*2.3+sd)),avg*.8,far)*gl*.60;s.alb*=1.-gl*.6;}
     s.coat=0.;float fr=.06+.94*pow(1.-max(dot(s.N,V),0.),5.);s.emi+=envSky(reflect(-V,s.N),.05)*fr*gl*s.ao*.9;s.alb*=1.-gl*.35;}}
 else if(L>=80&&L<96){vec4 a=texture(tShop,vec3(vUv,float(L-80)));s.alb*=a.rgb;s.rough=mix(.7,.12,a.a);s.emi+=a.rgb*a.a*(.06+1.55*uLit);}
 else if(L==60){vec4 a=texture(tSign,vUv);float m=texture(tSignM,vUv).r;s.alb=a.rgb*vCol.rgb;s.rough=.5;s.emi+=a.rgb*(m*m*(.10+2.3*uLit*uSelf)+em*.0);}
 else if(L==40||L==41){// 커튼월: 유리판, 멀리언, 층 띠
   vec2 f=fract(vUv),id=floor(vUv);float sp=L==40?.20:.36,mw=.045;vec2 aa=px*.75+1e-4;float mul=1.-smoothstep(mw-aa.x,mw+aa.x,min(f.x,1.-f.x)),spn=1.-smoothstep(sp-aa.y,sp+aa.y,f.y);float fa=clamp(max(px.x,px.y)*1.3-.25,0.,1.);mul=mix(mul,mw*2.,clamp(px.x*1.2,0.,1.));spn=mix(spn,sp,clamp(px.y*1.2,0.,1.));
   mat3 M=tbn(N,vP,vUv);vec2 tl=(h22(id+vDat.w)-.5)*.014*(1.-fa);vec3 gN=normalize(N+M[0]*tl.x+M[1]*tl.y);float gm=(1.-mul)*(1.-spn*.55);s.N=normalize(mix(N,gN,gm));vec3 tint=vCol.rgb;float fr=.16+.84*pow(1.-max(dot(s.N,V),0.),5.);vec3 rf=envSky(reflect(-V,s.N),.045);s.alb=mix(tint*.16,tint*.09+.02,gm)*mix(1.,.75,spn);s.rough=.35;s.emi+=rf*fr*mix(vec3(1),tint*1.7,.65)*gm*s.ao;
   if(uLit>.01){float on;vec2 cell=vec2(floor(id.x/2.),id.y);vec3 vt=vec3(dot(-V,M[0]),dot(-V,M[1]),dot(-V,N));vec3 rc=room(cell,vec2(fract(vUv.x/2.),(f.y-sp)/(1.-sp)),vt,vDat.w,vec2(3.,2.8),on);float rat=pm/255.*uLit*(.4+1.2*h12(vec2(id.y,vDat.w+3.)));float w=smoothstep(rat+.02,rat-.02,on);s.emi+=mix(rc*w*mix(.25,1.15,h12(cell*1.9+vDat.w)),vec3(1.,.83,.60)*rat*.32,fa)*(1.-spn)*(1.-mul)*.52;}}
 else if(L==42){s.alb=vCol.rgb*.06;s.rough=.05;float fr=.06+.94*pow(1.-max(dot(s.N,V),0.),5.);s.emi+=envSky(reflect(-V,s.N),.03)*fr*s.ao;}
 else if(L==48){s.alb=vCol.rgb*insC;s.rough=.42;s.coat=1.;}
 else if(L==49){s.alb=vec3(.012,.014,.016);s.rough=.04;s.coat=1.;}
 else if(L==50){s.alb=vCol.rgb*.028;s.rough=.88;}
 else if(L==51){s.alb=vCol.rgb*vec3(.72,.73,.75);s.rough=.16;s.metal=1.;}
 else if(L==52){s.alb=vec3(.8);s.rough=.08;s.coat=1.;s.emi+=vCol.rgb*vec3(1.,.95,.86)*mix(.25,9.,uLit);}
 else if(L==53){s.alb=vec3(.35,.012,.012);s.rough=.12;s.coat=1.;s.emi+=vec3(1.,.035,.02)*(mix(.10,1.9,uLit)+(uBrake+vIns.w)*5.);}
 else if(L==54){s.alb=vec3(.6,.2,.03);s.rough=.15;s.coat=1.;}
 s.emi+=vCol.rgb*em*mix(.02,1.,uLit)*2.6*uLedC*uSelf;
 float al=1.;
#ifdef RID
 al=2.;if(L==0||L==21){// 옷감: 실의 결과 보풀
   float w=fb2(vB.xy*vec2(52.,44.)+vB.z*37.),f=fb2(vB.zy*190.+vB.x*140.);s.alb=vCol.rgb*(.86+.20*w+.14*(f-.5));s.N=normalize(s.N+(vec3(vn2(vB.yz*31.+3.),vn2(vB.zx*31.+7.),vn2(vB.xy*31.+11.))-.5)*.16);s.rough=.82;
   if(pm==2.||pm==3.){s.rough=.46;s.alb*=.94+.10*vn2(vB.xy*vec2(420.,380.)+vB.z*300.);}   // 소매는 가죽
   else if(pm==4.){// 청바지: 능직, 물 빠진 자리, 뒷주머니와 박음질
     float tw=sin((vB.y*1.0+vB.z*.8+vB.x*.5)*900.);s.alb*=1.+.05*tw*smoothstep(3.5,1.2,D);float fd=vn2(vB.zy*vec2(16.,9.)+vB.x*7.);s.alb=mix(s.alb,s.alb*1.35+.012,smoothstep(.45,.85,fd)*.55);s.rough=.9;
     if(vB.x>.10){vec2 q=vec2(abs(vB.z)-.082,vB.y-.885);q.x+=q.y*.10;vec2 a=abs(q)-vec2(.046,.052);float e=max(a.x,a.y);if(q.y<-.026)e=max(e,(abs(q.x)*.42-(q.y+.074))*.92);float px2=fwidth(e)+.0006;float ln1=smoothstep(.0016+px2,.0016,abs(e+.004));float st=step(.35,fract((q.x+q.y)*150.));s.alb*=mix(1.,.90,smoothstep(px2,-px2,e));s.alb=mix(s.alb,vec3(.50,.27,.10),ln1*mix(.5,st,smoothstep(3.,1.5,D))*.75);s.ao*=1.-.35*smoothstep(.006,.0,abs(e));}
     float mid=smoothstep(.0045+px.x*.0,.0015,abs(vB.z))*step(.78,vB.y)*step(.06,vB.x);s.alb*=1.-.45*mid;}
   s.emi+=vCol.rgb*irr(s.N)*pow(1.-max(dot(s.N,V),0.),3.)*.16*s.ao;}
 // 밤에는 뒤따르는 빛을 조금 보태 라이더가 길에 묻히지 않게 한다
 s.emi+=s.alb*uNight*(1.-uTunnel*.6)*(.10+.30*pow(max(dot(s.N,normalize(V+vec3(0,.7,0))),0.),1.5))*vec3(.92,.88,1.)*s.ao*2.2;
 {float rim=pow(1.-max(dot(s.N,V),0.),2.2);s.emi+=uFire*(rim*1.5+.22*max(0.,.4-s.N.y)+s.alb*.9);if(uGhost>.01){if(h12(gl_FragCoord.xy+fract(uTime)*13.)<uGhost*(.80-.72*rim))discard;s.emi+=vec3(.14,.62,1.)*rim*2.*uGhost;}}
#endif
#ifdef PATCH
 {vec4 a=texture(tPatch,vUv);if(a.a<.02)discard;al=a.a;s.alb=a.rgb*(.88+.2*vn2(vUv*vec2(150.,110.)));s.rough=.9;s.metal=0.;s.emi=vec3(0);}
#endif
#ifdef WETG
 if(L==4||L==15||L==16){float w=uWet;s.alb*=mix(1.,.55,w);s.rough=mix(s.rough,.22,w);}
#endif
 vec3 c=light(s,vP,V,vZ);oC=vec4(haze(c,vP,V,D),al);}`});
// 그림자 지도에 깊이만 적는 재질
export const depthMat=(vs,o={})=>new T.ShaderMaterial({name:'depth',glslVersion:T.GLSL3,side:T.DoubleSide,colorWrite:false,uniforms:o.uniforms||{},defines:o.defines||{},vertexShader:vs||/*glsl*/`void main(){vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
gl_Position=projectionMatrix*viewMatrix*modelMatrix*p;}`,fragmentShader:o.fs||`precision mediump float;out vec4 o;void main(){o=vec4(1);}`});
export const DEPTH=depthMat();

// ---------- 하늘 반구
export const skyMesh=()=>{const g=new T.PlaneGeometry(2,2),m=new T.ShaderMaterial({name:'sky',glslVersion:T.GLSL3,depthWrite:false,depthFunc:T.LessEqualDepth,uniforms:{...U,uInv:{value:new T.Matrix4()}},vertexShader:`out vec3 vD;uniform mat4 uInv;void main(){vec4 p=uInv*vec4(position.xy,1.,1.);vD=p.xyz/p.w-cameraPosition;gl_Position=vec4(position.xy,1.,1.);}`,
  fragmentShader:COMMON+/*glsl*/`in vec3 vD;out vec4 o;void main(){vec3 d=normalize(vD);vec3 c=skyAt(d,0.);c=mix(c,fogCol(d),smoothstep(.030,-.012,d.y))*uSkyV;
  float cs=dot(d,uSun),el=smoothstep(-.012,.004,uSun.y);float disc=smoothstep(.99990,.99996,cs);c+=uSunCol*(disc*60.+pow(max(cs,0.),900.)*3.2+pow(max(cs,0.),90.)*.22)*el;
  // 별 몇 개와 보름달
  if(uNight>.4){vec2 q=vec2(atan(d.x,-d.z)*90.,d.y*110.);vec2 i=floor(q);vec2 r=h22(i);float st=smoothstep(.10,.0,length(fract(q)-.2-r*.6))*step(.955,h12(i+3.));c+=vec3(.75,.82,1.)*st*(uNight-.4)*.22*smoothstep(.12,.5,d.y)*(.6+.4*sin(uTime*3.+r.x*40.));
   float m=dot(d,uMoon);float md=smoothstep(.99985,.99990,m);if(m>.9990){vec3 a=normalize(cross(uMoon,vec3(0,1,0)));vec2 mu=vec2(dot(d,a),dot(d,cross(a,uMoon)))*70.;float mr=fb2(mu*2.2+4.);c=mix(c,vec3(1.,.93,.80)*(1.15-.55*smoothstep(.42,.62,mr)),md*smoothstep(.4,.9,uNight));}c+=vec3(.9,.85,.8)*(pow(max(m,0.),2600.)*.10+pow(max(m,0.),160.)*.022)*uNight;}
  o=vec4(c*(1.-uTunnel),1.);}`});const M=new T.Mesh(g,m);M.frustumCulled=false;M.renderOrder=1000;M.onBeforeRender=(r,s,c)=>{m.uniforms.uInv.value.copy(c.matrixWorld).multiply(c.projectionMatrixInverse);m.uniformsNeedUpdate=true};return M};

// ---------- 그림자: 해 쪽에서 본 깊이 세 장(가까이, 중간, 멀리)
export class Shadows{
  constructor(r){this.r=r;this.cams=[];this.rts=[];for(let i=0;i<3;i++){const d=new T.DepthTexture(2048,2048,T.UnsignedIntType);d.compareFunction=T.LessEqualCompare;d.minFilter=d.magFilter=T.LinearFilter;const rt=new T.WebGLRenderTarget(2048,2048,{depthTexture:d,format:T.RedFormat,type:T.UnsignedByteType});this.rts.push(rt);const c=new T.OrthographicCamera(-1,1,1,-1,1,100);c.layers.set(1+i);this.cams.push(c);U['tSh'+i].value=d}this.n=0;this.list=[]}
  // 그림자를 드리우는 것: 어느 단계(0 가까이, 1 중간, 2 멀리)에 그릴지와 깊이 재질
  add(m,levels=[0,1,2],mat=DEPTH){for(const l of levels)m.layers.enable(1+l);this.list.push([m,mat,null]);return m}
  render(scene,focus,ahead){this.n++;if(!U.uShOn.value&&this.n>3)return;const R=U.uShR.value,sun=U.uSun.value,f=V3(),up=V3(0,1,0),n=this.n;U.uShC.value.copy(focus);const todo=[0];if(n<4||n%2===0)todo.push(1);if(n<4||n%6===1)todo.push(2);
    for(const q of this.list){q[2]=q[0].material;q[0].material=q[1]}
    for(const i of todo){const r=R.getComponent(i),c=this.cams[i];f.copy(focus).addScaledVector(ahead,i===0?r*.2:r*.5);const tx=2*r/2048;U.uShTx.value.setComponent(i,tx);
      // 칸 단위로 맞춰, 움직일 때 그림자 가장자리가 떨리지 않게 한다
      c.position.copy(sun).multiplyScalar(i===2?900:300).add(f);c.up.copy(up);c.lookAt(f);c.updateMatrixWorld();c.matrixWorldInverse.copy(c.matrixWorld).invert();const o=V3(0,0,0).applyMatrix4(c.matrixWorldInverse),dx=o.x-Math.round(o.x/tx)*tx,dy=o.y-Math.round(o.y/tx)*tx;c.position.add(V3(dx,dy,0).applyQuaternion(c.quaternion));
      c.left=c.bottom=-r;c.right=c.top=r;c.near=1;c.far=i===2?2200:700;c.updateProjectionMatrix();c.updateMatrixWorld();c.matrixWorldInverse.copy(c.matrixWorld).invert();U.uShM.value[i].multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);this.r.setRenderTarget(this.rts[i]);this.r.clear();this.r.render(scene,c)}
    for(const q of this.list)q[0].material=q[2];this.r.setRenderTarget(null)}
}

// ---------- 후처리
const FSQ=`out vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`;
const pass=(fs,uniforms,o={})=>new T.ShaderMaterial({glslVersion:T.GLSL3,depthTest:false,depthWrite:false,uniforms,vertexShader:FSQ,fragmentShader:'precision highp float;in vec2 v;out vec4 o;\n'+fs,...o});
export class Post{
  constructor(r){this.r=r;this.scene=new T.Scene();this.cam=new T.OrthographicCamera(-1,1,1,-1,0,1);this.q=new T.Mesh(new T.PlaneGeometry(2,2));this.q.frustumCulled=false;this.scene.add(this.q);this.prev=new T.Matrix4();this.mips=[];
    this.down=pass(`uniform sampler2D t;uniform vec2 p;uniform float first;vec3 g(vec2 q){vec3 c=min(texture(t,q).rgb,vec3(40.));return c;}float w(vec3 c){return 1./(1.+max(c.r,max(c.g,c.b)));}
      void main(){vec3 a=g(v+p*vec2(-1,-1)),b=g(v+p*vec2(1,-1)),c=g(v+p*vec2(-1,1)),d=g(v+p*vec2(1,1)),e=g(v);if(first>.5){float wa=w(a),wb=w(b),wc=w(c),wd=w(d),we=w(e)*2.;vec3 s=(a*wa+b*wb+c*wc+d*wd+e*we)/(wa+wb+wc+wd+we);o=vec4(s,1);}else{vec3 s=e*.25+(a+b+c+d)*.125+(g(v+p*vec2(-2,0))+g(v+p*vec2(2,0))+g(v+p*vec2(0,-2))+g(v+p*vec2(0,2)))*.0625;o=vec4(s,1);}}`,{t:{value:null},p:{value:new T.Vector2()},first:{value:0}});
    this.up=pass(`uniform sampler2D t;uniform vec2 p;uniform float k;void main(){vec3 s=texture(t,v).rgb*4.;s+=(texture(t,v+p*vec2(1,0)).rgb+texture(t,v+p*vec2(-1,0)).rgb+texture(t,v+p*vec2(0,1)).rgb+texture(t,v+p*vec2(0,-1)).rgb)*2.;s+=texture(t,v+p).rgb+texture(t,v-p).rgb+texture(t,v+p*vec2(1,-1)).rgb+texture(t,v+p*vec2(-1,1)).rgb;o=vec4(s/16.*k,1);}`,{t:{value:null},p:{value:new T.Vector2()},k:{value:1}},{blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendEquation:T.AddEquation});
    // 햇살: 해를 중심으로 하늘빛을 바깥으로 끌어낸다
    this.shaft=pass(`uniform sampler2D t,z;uniform vec2 c;uniform float on;void main(){if(on<.01){o=vec4(0);return;}vec2 d=(c-v)*.9/24.;vec2 q=v;float s=0.,w=1.,n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2)))*43758.5);q+=d*n;vec3 a=vec3(0);for(int i=0;i<24;i++){q+=d;float sk=step(.99999,texture(z,q).r);vec3 k=min(texture(t,q).rgb,vec3(7.))*sk;float r=length((q-c)*vec2(1.7,1.));a+=k*w*exp(-r*2.6);w*=.955;}o=vec4(a/24.*on,1);}`,{t:{value:null},z:{value:null},c:{value:new T.Vector2()},on:{value:0}});
    this.lin=pass(`uniform sampler2D z;uniform vec2 nf;void main(){float d=texture(z,v).r*2.-1.;o=vec4(2.*nf.x*nf.y/(nf.y+nf.x-d*(nf.y-nf.x)),0,0,1);}`,{z:{value:null},nf:{value:new T.Vector2()}});this.cop=pass(`uniform sampler2D t;void main(){o=min(texture(t,v),vec4(30.));}`,{t:{value:null}});
    this.fin=pass(/*glsl*/`uniform sampler2D t,z,b,s;uniform mat4 inv,pv;uniform vec2 res,sunP;uniform float blur,time,vig,sunOn,fade,night,flash,sat,kb,rush;uniform vec3 sunC,rushC;
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      vec3 agx(vec3 c){const mat3 A=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);const mat3 B=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);c=A*max(c,vec3(1e-6));c=clamp((log2(c)+12.47393)/16.5,0.,1.);vec3 x2=c*c,x4=x2*x2;c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+.4298*x2+.1191*c-.00232;
        float l=dot(c,vec3(.2126,.7152,.0722));c=pow(max(c,vec3(0)),vec3(1.34));l=dot(c,vec3(.2126,.7152,.0722));c=l+(c-l)*1.36*sat;return clamp(B*c,0.,1.);}
      void main(){vec4 c0=texture(t,v);float d=texture(z,v).r;vec4 w=inv*vec4(v*2.-1.,d*2.-1.,1.);w/=w.w;vec4 q=pv*vec4(w.xyz,1.);vec2 pu=q.xy/q.w*.5+.5;vec2 vel=(v-pu)*blur;float own=c0.a>1.5?0.:1.;vel*=own;vec2 rd=v-vec2(.5,.46);float rr=length(rd*vec2(res.x/res.y,1.));vel+=rd*rush*.16*smoothstep(.16,.85,rr)*own;float L=length(vel);if(L>.055)vel*=.055/L;
        vec3 c=c0.rgb;if(L*res.y>.7){float j=h(gl_FragCoord.xy+fract(time)*61.)-.5,n=1.;const int N=11;for(int i=0;i<N;i++){float k=(float(i)+.5+j)/float(N)-.5;vec4 a=texture(t,v+vel*k);float ok=a.a>1.5?0.:1.;c+=min(a.rgb,vec3(30.))*ok;n+=ok;}c/=n;}
        {vec4 e=inv*vec4(v*2.-1.,-1.,1.);float far=distance(w.xyz,e.xyz/e.w);c=c*(1.-kb*2.2)+texture(b,v).rgb*kb+texture(s,v).rgb*mix(.10,1.,smoothstep(3.,90.,far));}
        // 렌즈에 어리는 빛
        float sv=0.;if(sunOn>.01&&sunC.r+sunC.g>.01){vec2 lim=min(sunP,1.-sunP);if(min(lim.x,lim.y)>-.02)for(int i=0;i<9;i++){vec2 k=vec2(float(i%3)-1.,float(i/3)-1.)*vec2(.0045*res.y/res.x,.0045);sv+=step(.99999,texture(z,clamp(sunP+k,.001,.999)).r)/9.;}sv*=sunOn*smoothstep(-.02,.03,min(lim.x,lim.y));}
        if(sv>.01){vec2 a=vec2(res.x/res.y,1.),e=(v-sunP)*a;float r=length(e),an=atan(e.y,e.x);float ry=pow(abs(sin(an*3.+.55)),90.)*.55+pow(abs(sin(an*3.+1.6)),140.)*.35;c+=sunC*sv*(ry*exp(-r*7.5)*.42+exp(-r*17.)*.55);vec2 g=(vec2(.5)-sunP)*a;for(int i=0;i<4;i++){float f=float(i)*.42+.55;vec2 q=(v-vec2(.5))*a-g*f;float rr=length(q),sz=.035+.03*float(i%3);c+=sunC*sv*vec3(.9,.6+.1*float(i),.5+.13*float(i))*smoothstep(sz,sz*.86,rr)*.010*(.4+rr/sz);}}
        if(rush>.02){float an=atan(rd.y,rd.x*res.x/res.y),st=0.;for(int i=0;i<2;i++){float n=i==0?74.:131.,id=floor(an*n/6.2831853*2.),sd=h(vec2(id,floor(time*(i==0?15.:21.))+float(i)*7.));float w=abs(fract(an*n/6.2831853*2.)-.5);st+=smoothstep(.90,1.,sd)*smoothstep(.5,.05,w)*smoothstep(.40+.35*h(vec2(id,3.)),1.05,rr);}c+=mix(rushC,vec3(1.),.35)*st*rush*(own*.5+.5)*.85;c+=rushC*rush*.10*smoothstep(.45,1.1,rr);}
        vec2 e=v-.5;c*=1.-vig*dot(e,e)*vec2(1.25).x;c=agx(c*1.18);
        // 색 보정: 그늘은 살짝 푸르게, 밝은 곳은 따뜻하게
        float l=dot(c,vec3(.3,.6,.1));c+=mix(vec3(-.006,.002,.014),vec3(.012,.004,-.010),smoothstep(.12,.7,l))*(1.-night*.4);c=mix(c,c*c*(3.-2.*c),.14);
        float n=h(gl_FragCoord.xy+fract(time*7.3)*173.)+h(gl_FragCoord.xy*1.3+fract(time*3.1)*97.)-1.;c+=n*mix(.022,.010,l);c=mix(c,vec3(1.,.97,.90),flash);c*=fade;o=vec4(c,1);}`,
      {t:{value:null},z:{value:null},b:{value:null},s:{value:null},inv:{value:new T.Matrix4()},pv:{value:new T.Matrix4()},res:{value:new T.Vector2()},sunP:{value:new T.Vector2()},sunOn:{value:0},sunC:{value:V3()},blur:{value:1},time:{value:0},vig:{value:.85},fade:{value:1},night:{value:0},flash:{value:0},sat:{value:1},kb:{value:.016},rush:{value:0},rushC:{value:V3(.2,.5,1)}});
  }
  size(w,h,samples=4){for(const t of[this.main,this.rays,this.pc,this.pz,...this.mips])t?.dispose();const o={type:T.HalfFloatType,format:T.RGBAFormat,minFilter:T.LinearFilter,magFilter:T.LinearFilter,generateMipmaps:false};const d=new T.DepthTexture(w,h,T.UnsignedIntType);this.main=new T.WebGLRenderTarget(w,h,{...o,samples,depthTexture:d});this.w=w;this.h=h;U.uRes.value.set(w,h);
    this.mips=[];let a=w>>1,b=h>>1;for(let i=0;i<7&&Math.min(a,b)>4;i++){this.mips.push(new T.WebGLRenderTarget(a,b,{...o,type:T.HalfFloatType,depthBuffer:false}));a>>=1;b>>=1}this.rays=new T.WebGLRenderTarget(w>>2,h>>2,{...o,depthBuffer:false});this.pc=new T.WebGLRenderTarget(w>>1,h>>1,{...o,depthBuffer:false,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter});this.pz=new T.WebGLRenderTarget(w>>1,h>>1,{...o,format:T.RedFormat,type:this.r.extensions.has('EXT_color_buffer_float')?T.FloatType:T.HalfFloatType,minFilter:T.NearestFilter,magFilter:T.NearestFilter,depthBuffer:false})}
  draw(m,rt){this.q.material=m;this.r.setRenderTarget(rt);this.r.render(this.scene,this.cam)}
  render(scene,cam,out=null,o={}){const r=this.r;r.setRenderTarget(this.main);r.clear();r.render(scene,cam);const M=this.mips,D=this.down.uniforms,P=this.up.uniforms;
    let src=this.main;for(let i=0;i<M.length;i++){D.t.value=src.texture;D.p.value.set(1/src.width,1/src.height);D.first.value=i?0:1;this.draw(this.down,M[i]);src=M[i]}
    r.autoClear=false;for(let i=M.length-2;i>=0;i--){P.t.value=M[i+1].texture;P.p.value.set(1/M[i+1].width,1/M[i+1].height);P.k.value=.92;this.draw(this.up,M[i])}
    // 여러 크기의 번짐을 더한 것에서 원래 그림 몫을 뺀 만큼만 얹는다
    r.autoClear=true;const s=V3().copy(U.uSun.value).multiplyScalar(1e4).add(cam.position).project(cam),facing=U.uSun.value.dot(cam.getWorldDirection(V3()));const S=this.shaft.uniforms;S.t.value=M[0].texture;S.z.value=this.main.depthTexture;S.c.value.set(s.x*.5+.5,s.y*.5+.5);S.on.value=facing>.15?U.uShOn.value*sst(.15,.5,facing)*(o.shaft??.20):0;this.draw(this.shaft,this.rays);
    const F=this.fin.uniforms;F.t.value=this.main.texture;F.z.value=this.main.depthTexture;F.b.value=M[0].texture;F.s.value=this.rays.texture;F.res.value.set(this.w,this.h);const vp=new T.Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);F.inv.value.copy(vp).invert();F.pv.value.copy(this.prev);F.time.value=U.uTime.value;F.sunP.value.set(s.x*.5+.5,s.y*.5+.5);F.sunC.value.copy(U.uSunCol.value).multiplyScalar(.22);F.sunOn.value=facing>.1?(o.sunVis??0)*U.uShOn.value:0;F.night.value=U.uNight.value;F.blur.value=o.blur??1;
    this.draw(this.fin,out);if(o.keep){this.lin.uniforms.z.value=this.main.depthTexture;this.lin.uniforms.nf.value.set(cam.near,cam.far);this.draw(this.lin,this.pz);this.cop.uniforms.t.value=this.main.texture;this.draw(this.cop,this.pc);U.tPrev.value=this.pc.texture;U.tPrevZ.value=this.pz.texture;U.uPrevVP.value.copy(vp)}this.prev.copy(vp);r.setRenderTarget(null)}
}

// ---------- 불러오기
export const loadMesh=(buf,signs)=>{const dv=new DataView(buf);if(dv.getUint32(0,true)!==0x31524748)throw new Error('mesh 형식이 아님');const hl=dv.getUint32(4,true),H=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,8,hl))),b=8+hl,parts={};
  for(const p of H.parts){const n=p.v,q=new Uint16Array(buf,b+p.o[0],n*4),pos=new Float32Array(n*3);for(let i=0;i<n;i++)for(let k=0;k<3;k++)pos[i*3+k]=p.lo[k]+q[i*4+k]/65535*p.sc[k];const uq=new Uint16Array(buf,b+p.o[2],n*2),uv=new Float32Array(n*2);for(let i=0;i<n;i++)for(let k=0;k<2;k++)uv[i*2+k]=p.ul[k]+uq[i*2+k]/65535*p.us[k];
    const dat=new Uint8Array(buf.slice(b+p.o[4],b+p.o[4]+n*4));
    // 간판 그림은 번호로 자리를 찾아 uv 를 옮긴다
    if(signs)for(let i=0;i<n;i++)if(dat[i*4]===60){const r=signs[dat[i*4+2]];if(r){uv[i*2]=r[0]+clamp(uv[i*2],0,1)*r[2];uv[i*2+1]=r[1]+clamp(uv[i*2+1],0,1)*r[3]}}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(pos,3));g.setAttribute('normal',new T.BufferAttribute(new Int8Array(buf.slice(b+p.o[1],b+p.o[1]+n*4)),4,true));g.setAttribute('uv',new T.BufferAttribute(uv,2));g.setAttribute('aCol',new T.BufferAttribute(new Uint8Array(buf.slice(b+p.o[3],b+p.o[3]+n*4)),4,true));g.setAttribute('aDat',new T.BufferAttribute(dat,4,false));g.setAttribute('aNgt',new T.BufferAttribute(new Uint8Array(buf.slice(b+p.o[5],b+p.o[5]+n*4)),4,true));
    const I=p.w===2?new Uint16Array(buf.slice(b+p.o[6],b+p.o[6]+p.i*2)):new Uint32Array(buf.slice(b+p.o[6],b+p.o[6]+p.i*4));g.setIndex(new T.BufferAttribute(I,1));g.computeBoundingSphere();g.computeBoundingBox();parts[p.name]=g}
  return{name:H.name,parts,meta:H.meta}};
export {T};
