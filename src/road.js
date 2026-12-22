// 길: 아스팔트 띠와 그 위의 차선. 차선, 때운 자국, 바퀴 자국은 (s,u) 자리로 셰이더가 그린다
import {T,U,COMMON} from './engine.js';
import {at,place,LEN,ZONES,Zs,zoneAt,clamp} from './route.js';
// 구역마다: 가운데 선(0 없음, 1 노란 겹선, 2 흰 점선, 3 노란 홑선), 차로 폭, 가장자리 선(1 에 떨어진 꽃잎의 양을 더한다), 이음매 간격
const MARK={namsan:[1,3.4,1.45,0],huam:[3,3.6,1.4,0],sungnye:[1,3.3,1,0],sejong:[1,3.25,1,0],gwanghwamun:[1,3.25,1,0],yulgok:[1,3.5,1.4,0],jongno:[1,3.9,1,0],tunnel:[1,3.4,1,0],river:[1,3.2,1,16],yeouido:[1,3.3,2,0],towers:[1,3.1,1,0],jamsil:[1,3.9,1.6,0]};
export const laneW=name=>MARK[name][1];
export const CROSS=[];   // 횡단보도 가운데의 s
export const buildRoad=(lights,scene,opt)=>{const mat=new T.ShaderMaterial({name:'road',glslVersion:T.GLSL3,uniforms:{...U,uDetail:{value:1}},vertexShader:/*glsl*/`attribute vec4 aSU,aMk,aNgt;attribute float aCs;flat varying float vCs;varying vec3 vP,vN,vNgt;varying vec4 vSU;flat varying vec4 vMk;varying float vZ;void main(){vP=position;vN=normal;vSU=aSU;vMk=aMk;vCs=aCs;vNgt=aNgt.rgb*aNgt.rgb*4.;vec4 v=viewMatrix*vec4(position,1.);vZ=-v.z;gl_Position=projectionMatrix*v;}`,
  fragmentShader:COMMON+/*glsl*/`varying vec3 vP,vN,vNgt;varying vec4 vSU;flat varying vec4 vMk;flat varying float vCs;varying float vZ;out vec4 oC;uniform sampler2DArray tTileA,tTileN;
float ln(float x,float w,float a){return clamp((w*.5+a*.5-abs(x))/a,0.,1.)*min(1.,w/a);}
void main(){float s=vSU.x,u=vSU.y,wl=vSU.z,wr=vSU.w;vec3 V=cameraPosition-vP;float D=length(V);V/=D;vec2 q=vec2(u,s);
 vec4 a=texture(tTileA,vec3(q*.5,15.)),b=texture(tTileA,vec3(q.yx*.171+.37,15.));vec3 n=texture(tTileN,vec3(q*.5,15.)).xyz;vec3 al=mix(a.rgb,b.rgb,.38);
 float mac=fb2(vec2(u*.24+3.,s*.031)),m2=fb2(vec2(u*1.3,s*.6));al*=.66+.52*mac+.18*m2;float ro=n.z*.96;
 float lw=vMk.y,lx=fract(u/lw+(vMk.x>1.5&&vMk.x<2.5?.5:0.));float tr=exp(-sq((abs(lx-.5)-.255)*lw/.30));al*=1.-.16*tr;ro-=.14*tr;float oil=exp(-sq((lx-.5)*lw/.45))*vn2(vec2(u,s*.12));al*=1.-.13*oil;
 // 때운 자국
 vec2 pc=vec2(floor(u/lw),floor(s/19.));float ph=h12(pc+vMk.y);if(ph<.30){vec2 r=h22(pc+5.),e=vec2(.30+.18*r.x,.12+.30*r.y);vec2 f=vec2(lx,fract(s/19.))-vec2(.5,.5+.18*(r.x-.5));vec2 dd=(abs(f)-e)*vec2(lw,19.);float md=max(dd.x,dd.y);float pm=smoothstep(.03,-.03,md);al*=mix(1.,.62+.62*h12(pc+9.),pm);float tar=smoothstep(.05,.0,abs(md)-.02);al*=1.-.5*tar;ro-=.25*tar;}
 // 메운 금
 float w1=vn2(vec2(u*.95+s*.05+1.6*vn2(vec2(s*.9,u*.7)),s*.055)),cr=abs(w1-.5);float cl=smoothstep(.010,.003,cr)*smoothstep(.60,.70,vn2(vec2(u*.13+9.,s*.017)))*smoothstep(70.,24.,D);al*=1.-.50*cl;ro-=.05*cl;
 if(vMk.w>1.){float j=abs(mod(s,vMk.w)-vMk.w*.5);float jl=smoothstep(.16,.12,j);al=mix(al,vec3(.05),jl*.8);al*=1.12;}
 // 차선
 float ax=fwidth(u)+1e-4,as=fwidth(s)+1e-4,m=0.,y=0.;if(vMk.z>.5){m=max(ln(u+wl-.42,.14,ax),ln(u-wr+.42,.14,ax));}
 if(vMk.x>.5&&vMk.x<1.5)y=max(ln(u-.16,.13,ax),ln(u+.16,.13,ax));else if(vMk.x>2.5)y=ln(u,.14,ax);else if(vMk.x>1.5){float ds=mod(s,8.);m=max(m,ln(u,.13,ax)*smoothstep(-as,as,ds-0.)*smoothstep(as,-as,ds-3.));}
 float ds=mod(s,8.);float dash=clamp((1.5+as*.5-abs(ds-1.5))/as,0.,1.);dash=mix(dash,.375,clamp(as*.2-.2,0.,1.));for(int i=1;i<4;i++){float k=float(i)*lw;if(k<wr-1.6)m=max(m,ln(u-k,.13,ax)*dash);if(k<wl-1.6)m=max(m,ln(u+k,.13,ax)*dash);}
 // 횡단보도와 정지선
 {float cs=s-vCs,dc=abs(cs);if(dc<9.){float in1=clamp((2.2-dc)/as+.5,0.,1.)*min(1.,4.4/as),pu=(u+wl)/.9,pa=ax/.9;float st=clamp((.25-abs(fract(pu)-.5))/pa+.5,0.,1.)*step(.5,min(u+wl,wr-u));m=max(m*(1.-step(dc,5.)),in1*st);float sl=ln(dc-4.3,.34,as)*step(.4,min(u+wl,wr-u))*(cs<0.?step(.3,u):step(u,-.3));m=max(m,sl);y*=1.-step(dc,4.4);}}
 float wear=smoothstep(.18,.62,fb2(q*vec2(2.6,1.7))+.22-.30*tr)*(.80+.20*a.r*6.);m*=wear;y*=wear;al=mix(al,vec3(.60,.59,.56),m*.92);al=mix(al,vec3(.62,.36,.045),y*.92);ro=mix(ro,.55,max(m,y));
 // 길섶: 먼지와 꽃잎
 float eg=min(u+wl,wr-u);float du=smoothstep(.75,.0,eg-(m2-.4)*.8);al=mix(al,vec3(.135,.12,.10),du*.6);
 float pd=vMk.z-1.;if(pd>.01){float cov=pd*(.62*smoothstep(2.6,.1,eg)+pd*(.045+.08*smoothstep(.50,.8,m2)))*(.25+1.1*smoothstep(.28,.72,fb2(vec2(u*.8+2.,s*.33))));vec3 pcol=mix(vec3(.78,.47,.54),vec3(.86,.70,.74),vn2(q*9.));float pm=0.;if(D<28.)for(int i=0;i<2;i++){vec2 g=q*(i==0?13.:17.)+float(i)*7.3,id=floor(g),r=h22(id+float(i)*31.);float an=r.x*6.283,co=cos(an),si=sin(an);vec2 d=fract(g)-.5-(r-.5)*.5;d=mat2(co,-si,si,co)*d;pm=max(pm,step(h12(id+3.7),cov)*smoothstep(1.,.75,length(d*vec2(4.4,3.1))));}float k=mix(cov*.17,pm,smoothstep(28.,10.,D));al=mix(al,pcol,k*.92);ro=mix(ro,.8,k);}
 vec3 N0=normalize(vN);vec3 nt=vec3(n.xy*2.-1.,1.);nt.xy*=mix(1.,.45,max(m,y))*smoothstep(60.,8.,D)*1.15;vec3 X=normalize(cross(N0,vec3(0,0,1))+vec3(1e-5)),fw=normalize(cross(X,N0));vec3 N=normalize(N0+X*nt.x+fw*nt.y);
 // 젖은 길: 살짝 팬 곳에 물이 고인다
 float wt=uWet;float pud=0.;if(wt>.01){pud=smoothstep(.50,.66,fb2(vec2(u*.42+1.7,s*.085))+tr*.13+(wt-.8)*.4)*wt;al*=mix(1.,.50,wt);ro=mix(ro,.36,wt);ro=mix(ro,.07,pud);N=normalize(mix(N,N0,.45*wt+.52*pud));}
 al*=mix(1.24,1.,uWet);Sf f;f.alb=al;f.N=N;f.emi=vec3(0);f.ngt=vNgt*uNight*2.3;f.rough=clamp(ro,.05,1.);f.metal=0.;f.ao=mix(1.,.72,du);f.coat=0.;
 vec3 c=light(f,vP,V,vZ);
 if(wt>.01){vec3 R=reflect(-V,normalize(N0+(N-N0)*.35));R.y=max(R.y,.01);float fr=.02+.98*pow(1.-max(dot(N0,V),0.),5.);float j=h12(gl_FragCoord.xy+fract(uTime)*91.);vec4 r=ssr(vP,normalize(R),mix(3.6,1.2,pud),j);float k=fr*mix(.62,1.,pud)*wt;c+=r.rgb*r.a*k;}
 oC=vec4(haze(c,vP,V,D),1.);}`});
  const meshes=[],p={},o=[0,0,0],lt=[0,0,0],CH=96;const LAT=[-1,-.93,-.72,-.48,-.24,0,.24,.48,.72,.93,1];
  for(let s0=-120;s0<LEN+160;s0+=CH){const rows=[];for(let s=s0;s<=s0+CH+.01;s+=2)rows.push(s);const nr=rows.length,nl=LAT.length,V=nr*nl,P=new Float32Array(V*3),N=new Int8Array(V*4),SU=new Float32Array(V*4),MK=new Float32Array(V*4),CS=new Float32Array(V),G=new Uint8Array(V*4),I=[];
    rows.forEach((s,r)=>{at(s,p);const z=zoneAt(clamp(s,0,LEN)),mk=MARK[z.name],cx=CROSS.reduce((b,c)=>Math.abs(c-s-1)<Math.abs(b-s-1)?c:b,1e6);LAT.forEach((l,j)=>{const u=l<0?l*p.wl:l*p.wr,crown=-.018*Math.abs(u),k=r*nl+j;place(s,u,crown,o);P.set(o,k*3);const gx=p.fx*p.g,gz=p.fz*p.g,sl=p.b+(u<0?-.018:.018);let nx=gx+p.rx*sl,ny=1,nz=gz+p.rz*sl;const q=1/Math.hypot(nx,ny,nz);N[k*4]=nx*q*127;N[k*4+1]=ny*q*127;N[k*4+2]=nz*q*127;SU.set([s,u,p.wl,p.wr],k*4);MK.set(mk,k*4);CS[k]=cx;lights.at(o[0],o[1],o[2],0,1,0,lt);for(let c=0;c<3;c++)G[k*4+c]=Math.min(255,Math.sqrt(Math.min(lt[c],4)/4)*255)})});
    // 차선 종류처럼 섞이면 안 되는 값은 삼각형의 마지막 꼭짓점 것을 쓴다. 두 삼각형 모두 같은 점(a)으로 끝난다
    for(let r=0;r<nr-1;r++)for(let j=0;j<nl-1;j++){const a=r*nl+j,b=a+1,c=a+nl,d=c+1;I.push(d,c,a, b,d,a)}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('normal',new T.BufferAttribute(N,4,true));g.setAttribute('aSU',new T.BufferAttribute(SU,4));g.setAttribute('aMk',new T.BufferAttribute(MK,4));g.setAttribute('aCs',new T.BufferAttribute(CS,1));g.setAttribute('aNgt',new T.BufferAttribute(G,4,true));g.setIndex(I);g.computeBoundingSphere();const m=new T.Mesh(g,mat);m.userData.s=[s0,s0+CH];meshes.push(m);scene(m,s0+CH/2)}
  return{mat,meshes}};
