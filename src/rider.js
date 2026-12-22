// 라이더: 관절 자리로 뼈 행렬을 만들어 몸과 옷을 움직인다. 자세는 목표값의 묶음이고, 상황에 따라 섞는다
// 몸 좌표: 앞 +z, 위 +y, 왼쪽 +x. 왼발이 앞이므로 가슴은 -x(오른쪽)를 본다. 발끝 쪽이 오른쪽, 뒤꿈치 쪽이 왼쪽이다
import {T,U,worldMat,depthMat,SKINV,DEPTH} from './engine.js';
import {lin} from './batch.js';
import {clamp,mix,sst} from './route.js';
import {head} from './shapes.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),D=Math.PI/180,X1=V(1,0,0),Y1=V(0,1,0),Z1=V(0,0,1);
const B={pel:0,spine:1,chest:2,neck:3,uL:4,eL:5,fL:6,hL:7,uR:8,eR:9,fR:10,hR:11,tL:12,kL:13,sL:14,aL:15,tR:16,kR:17,sR:18,aR:19},NB=20;
const basis=(o,y,n,M=new T.Matrix4())=>{const z=n.clone().addScaledVector(y,-n.dot(y)).normalize(),x=V().crossVectors(y,z);return M.makeBasis(x,y,z).setPosition(o)};
const dir=(a,b)=>V().subVectors(b,a).normalize();
// 두 마디 팔다리: 어깨 a 와 목표 c 사이에서 굽는 쪽(pole)으로 가운데 관절을 놓는다
const ik=(a,c,l1,l2,pole)=>{const u=V().subVectors(c,a);let L=u.length();const mx=(l1+l2)*.997,mn=Math.abs(l1-l2)*1.05;if(L>mx){u.multiplyScalar(mx/L);L=mx}if(L<mn){u.multiplyScalar(mn/Math.max(L,1e-4));L=mn}c=V().addVectors(a,u);u.divideScalar(L);const x=(l1*l1-l2*l2+L*L)/(2*L),h=Math.sqrt(Math.max(l1*l1-x*x,0)),p=pole.clone().addScaledVector(u,-pole.dot(u));if(p.lengthSq()<1e-6)p.set(-1,.01,.02);p.normalize();return{m:a.clone().addScaledVector(u,x).addScaledVector(p,h),c,n:V().crossVectors(u,p)}};
// 관절 자리 한 벌 -> 뼈마다의 자세(붙박이 자세와 움직인 자세에 같은 식을 쓴다)
const frames=(j,out)=>{const M=out||Array.from({length:NB},()=>new T.Matrix4()),zc=V().subVectors(j.sL,j.sR),yc=V().subVectors(j.neck,j.chest);zc.normalize();yc.addScaledVector(zc,-yc.dot(zc)).normalize();const zp=V().subVectors(j.hL,j.hR).normalize(),yp=V().subVectors(j.pu,j.pel);yp.addScaledVector(zp,-yp.dot(zp)).normalize();
  basis(j.pel,yp,zp,M[0]);basis(j.chest,yc,zc,M[2]);const q0=new T.Quaternion().setFromRotationMatrix(M[0]),q2=new T.Quaternion().setFromRotationMatrix(M[2]);M[1].compose(V().lerpVectors(j.pel,j.chest,.5),q0.slerp(q2,.5),V(1,1,1));M[3].copy(M[2]).setPosition(j.head);
  const limb=(i,a,m,c,n,e,en)=>{const d1=dir(a,m),d2=dir(m,c);basis(a,d1,n,M[i]);basis(m,V().addVectors(d1,d2).normalize(),n,M[i+1]);basis(m,d2,n,M[i+2]);if(e)basis(c,e,en,M[i+3]);else basis(c,d2,n,M[i+3])};
  limb(B.uL,j.sL,j.eL,j.wL,j.nL,j.dL,j.pL);limb(B.uR,j.sR,j.eR,j.wR,j.nR,j.dR,j.pR);limb(B.tL,j.hL,j.kL,j.aL,j.mL,j.fL,j.uL);limb(B.tR,j.hR,j.kR,j.aR,j.mR,j.fR,j.uR);return M};

// ---------- 자세. P 골반 자리, p·c 골반과 가슴의 (방향, 옆기울기, 숙임) 도, hL·hR 손목, e·k 팔꿈치와 무릎이 향하는 쪽
// m: [왼손 바닥, 오른손 바닥, 왼발 방향, 오른발 방향, 오른 뒤꿈치 들림, 고개 숙임, 오른발 자유, 그 자리 x, y, z]
const mk=o=>{const a=new Float32Array(37);let i=0;for(const k of['P','p','c','hL','hR','eL','eR','kL','kR'])for(let j=0;j<3;j++)a[i++]=o[k][j];for(let j=0;j<10;j++)a[i++]=(o.m||[])[j]??0;return a};
export const POSE={
  stand:mk({P:[.055,.985,-.02],p:[16,0,9],c:[30,2,15],hL:[-.17,.93,.36],hR:[.02,.92,-.37],eL:[.7,-.5,.3],eR:[.8,-.4,-.3],kL:[-1,0,.35],kR:[-1,0,.10],m:[0,0,14,0,0,2]}),
  ride:mk({P:[.10,.82,-.03],p:[22,0,24],c:[36,3,38],hL:[-.30,.90,.46],hR:[.06,.93,-.52],eL:[.6,-.6,.4],eR:[.7,-.4,-.5],kL:[-1,0,.30],kR:[-1,0,.22],m:[0,0,18,4,0,4]}),
  tuck:mk({P:[.05,.575,-.17],p:[54,0,46],c:[68,0,80],hL:[.17,.80,-.17],hR:[.09,.80,-.27],eL:[.8,.75,.35],eR:[-.35,.9,-.5],kL:[-.75,.35,.8],kR:[-.55,-.25,.95],m:[0,0,34,40,.055,-4]}),
  toe:mk({P:[-.09,.47,-.33],p:[-72,0,42],c:[-58,-8,62],hL:[-.52,.062,-.66],hR:[.06,.062,-.86],eL:[-.6,.7,-.2],eR:[.6,.7,-.1],kL:[-.5,.3,-.9],kR:[.35,.3,-.95],m:[1,1,0,0,0,0]}),
  heel:mk({P:[.21,.385,-.33],p:[92,4,18],c:[118,26,24],hL:[.66,.062,-.60],hR:[-.10,.52,.30],eL:[.7,.55,-.1],eR:[-.8,-.2,-.1],kL:[.35,.85,.55],kR:[-.40,.85,.55],m:[1,0,0,0,0,0]}),
  brake:mk({P:[.045,1.005,-.05],p:[24,0,2],c:[40,0,0],hL:[-.16,1.36,.62],hR:[.14,1.34,-.62],eL:[.6,-.6,.1],eR:[.6,-.6,-.2],kL:[-1,0,.35],kR:[-1,0,.2],m:[0,0,16,0,0,0]}),
  drag:mk({P:[.0,.90,.05],p:[62,0,12],c:[66,0,18],hL:[-.10,1.02,.50],hR:[-.42,1.02,-.28],eL:[.7,-.5,.2],eR:[-.7,-.3,-.7],kL:[-.6,0,1],kR:[-.5,0,1],m:[0,0,44,80,0,2,1,-.235,.115,.0]}),
  cheer:mk({P:[.05,.99,-.02],p:[26,0,2],c:[40,0,-6],hL:[-.06,1.80,.30],hR:[.10,1.80,-.26],eL:[-.3,-.2,1],eR:[.3,-.2,-1],kL:[-1,0,.35],kR:[-1,0,.15],m:[0,0,16,0,0,-10]}),
  // 공중: hop 은 가볍게 뛸 때, grab 은 널에서 높이 뜨거나 돌 때(뒷손으로 판을 잡는다)
  hop:mk({P:[.07,.70,-.05],p:[28,0,26],c:[42,2,34],hL:[-.34,1.20,.66],hR:[.30,1.24,-.60],eL:[.5,-.6,.3],eR:[.7,-.5,-.4],kL:[-1,.1,.42],kR:[-1,.1,-.10],m:[0,0,18,6,0,4]}),
  grab:mk({P:[.10,.52,-.06],p:[34,0,34],c:[46,-8,58],hL:[-.42,1.16,.60],hR:[-.20,.16,-.10],eL:[.4,.2,.8],eR:[-.7,.3,-.7],kL:[-1,.35,.62],kR:[-1,.35,-.46],m:[0,0,20,8,0,-2]}),
  push0:mk({P:[.0,.90,.10],p:[66,0,18],c:[72,0,26],hL:[.16,.98,-.10],hR:[-.42,1.02,.22],eL:[.8,-.2,-.6],eR:[-.7,-.6,-.2],kL:[-.5,0,1],kR:[-.4,0,1],m:[0,0,50,80,0,3,1,-.22,.115,.36]}),
  push1:mk({P:[-.02,.86,.06],p:[66,0,26],c:[70,0,36],hL:[-.10,1.02,.44],hR:[-.40,.94,-.18],eL:[.7,-.5,-.2],eR:[-.8,-.2,-.6],kL:[-.5,0,1],kR:[-.4,0,1],m:[0,0,50,80,.05,3,1,-.23,.12,-.38]}),
  push2:mk({P:[.0,.93,.08],p:[62,0,16],c:[68,0,24],hL:[.0,1.0,.20],hR:[-.42,1.0,.05],eL:[.8,-.4,-.4],eR:[-.8,-.4,-.4],kL:[-.5,0,1],kR:[-.4,0,1],m:[0,0,50,80,.09,3,1,-.20,.33,-.30]}),
};
const PN=37;
// ---------- 색: 주인공은 남색 과잠과 주황 헬멧, 도깨비 셋은 저마다의 저고리 빛깔과 머리
const NAVY=lin('#1c2c4e'),ORG=lin('#d2601f'),PANT=lin('#5b6f8c'),SLV=lin('#e8e2d2');
const q8=v=>clamp(Math.round(Math.sqrt(Math.max(v,0))*255),0,255);
const recolor=(g,c)=>{const a=g.attributes.aCol.array.slice(),d=g.attributes.aDat.array;for(let i=0;i<a.length;i+=4){const r=(a[i]/255)**2,b=(a[i+2]/255)**2,gr=(a[i+1]/255)**2;let t=null,k=1;if(d[i+2]===4&&d[i]===21){t=c.pant;k=r/PANT[0]}else if(b>r*1.7&&b>gr*1.4&&b>.02){t=c.navy;k=b/NAVY[2]}else if(r>gr*2.2&&r>b*5&&r>.12){t=c.org;k=r/ORG[0]}else if((d[i+2]===2||d[i+2]===3)&&r>.35&&c.slv){t=c.slv;k=r/SLV[0]}if(t){a[i]=q8(t[0]*k);a[i+1]=q8(t[1]*k);a[i+2]=q8(t[2]*k)}}const n=g.clone();n.setAttribute('aCol',new T.BufferAttribute(a,4,true));return n};
// 도깨비는 오래 쓰다 버린 살림이 변한 것이라, 이름도 본디 모습 그대로다
export const GOBLINS=[
  {name:'빗자루',ch:'빗',fire:[.10,.45,1.],navy:lin('#8d6420'),slv:lin('#e2c37a'),org:lin('#c63422'),pant:lin('#4b4238'),edge:'#4d2c08',skin:'#3f8f96',dark:'#123238',nose:'#5fb7b8',hair:'#e0b65c'},
  {name:'부지깽이',ch:'부',fire:[1.,.26,.04],navy:lin('#26242b'),slv:lin('#8e2a1a'),org:lin('#ff7a2a'),pant:lin('#2c2b30'),edge:'#1a0a06',skin:'#b8402a',dark:'#2a0c06',nose:'#e0644a',hair:'#1c191b'},
  {name:'절굿공이',ch:'절',fire:[.10,1.,.32],navy:lin('#e4ddc8'),slv:lin('#f2ecdc'),org:lin('#2f8078'),pant:lin('#8f9a86'),edge:'#1f4f49',skin:'#6f9a3e',dark:'#1f3010',nose:'#94bf5a',hair:'#1a1a1c'}];
// ---------- 판: 엽전을 모아 바꿔 탄다. 빛깔과 함께 불꽃 빛과 재주가 달라진다
export const BOARDS=[
  {id:'pine',name:'소나무 판',cost:0,say:'처음 타는 판',fire:[.10,.45,1.]},
  {id:'dan',name:'단청 판',cost:50000,say:'도깨비불이 더 빨리 찬다',fire:[.10,1.,.42]},
  {id:'jagae',name:'자개 판',cost:150000,say:'더 높이 뛴다',fire:[1.,.24,.72]},
  {id:'gold',name:'방망이 판',cost:300000,say:'질주가 더 오래 간다',fire:[1.,.55,.08]}];
const DAN=['#1f7a5c','#c8372a','#1f56b0','#e8b23a','#f1ead8'].map(lin),JG=['#e9b7e6','#a8f0e2','#b9c9ff','#f6e3b8'].map(lin);
const paint=(g,id)=>{const n=g.clone(),p=g.attributes.position.array,c=g.attributes.aCol.array.slice(),d=g.attributes.aDat.array.slice(),nm=g.attributes.normal.array,h=(x,y)=>{const s=Math.sin(x*127.1+y*311.7)*43758.5;return s-Math.floor(s)};for(let i=0,k=0;i<p.length;i+=3,k+=4){const x=p[i],z=p[i+2],up=nm[k+1]>90,z1=Math.abs(z);let t=null,L=0,em=0;if(id==='dan'){if(!up||z1>.27){t=DAN[Math.floor(z1*30+(up?0:2))%5];em=up?20:60}}else if(id==='jagae'){const r=h(Math.floor(x*60),Math.floor(z*60));if(r>.62){t=JG[Math.floor(r*97)%4];L=51;em=70}else if(!up)t=lin('#17131c')}else if(id==='gold'){if(!up||z1>.30||Math.abs(x)>.085){t=lin('#f0b43a');L=51;em=70}}
    if(t){for(let j=0;j<3;j++)c[k+j]=q8(t[j]);d[k]=L;d[k+1]=em}}n.setAttribute('aCol',new T.BufferAttribute(c,4,true));n.setAttribute('aDat',new T.BufferAttribute(d,4,false));return n};
// 등판과 가슴의 글자
const letter=(text,o={})=>{const c=document.createElement('canvas');c.width=o.w||512;c.height=o.h||352;const g=c.getContext('2d'),f=o.font||'"SeoulNamsan","Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif';g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';const put=(t,x,y,px,out)=>{g.font=`800 ${px}px ${f}`;const w=g.measureText(t).width,k=Math.min(1,(c.width*.90)/w);g.save();g.translate(x,y);g.scale(k,1);g.lineWidth=out;g.strokeStyle=o.edge;g.strokeText(t,0,0);g.lineWidth=out*.35;g.strokeStyle=o.fill;g.strokeText(t,0,0);g.fillStyle=o.fill;g.fillText(t,0,0);g.restore()};
  for(const l of text)put(l[0],c.width/2,c.height*l[1],l[2],l[3]);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;return t};

// ---------- 붙박이 자세에서 점마다 뼈 가중치 구하기
const weigh=(g,j)=>{const p=g.attributes.position.array,d=g.attributes.aDat.array,n=p.length/3,I=new Uint8Array(n*4),W=new Uint8Array(n*4),v=V(),al=(a,b)=>{const q=V().subVectors(b,a);return V().subVectors(v,a).dot(q)/q.lengthSq()};
  const nb=(a,m,c)=>V().addVectors(dir(a,m),dir(m,c)).normalize(),bend=(m,nn,w)=>{const a=V().subVectors(v,m).dot(nn),f=sst(-.01,w,a),u=1-sst(-w,.01,a);return[u,Math.max(0,1-f-u),f]};
  const NL=nb(j.sL,j.eL,j.wL),NR=nb(j.sR,j.eR,j.wR),ML=nb(j.hL,j.kL,j.aL),MR=nb(j.hR,j.kR,j.aR);
  for(let i=0;i<n;i++){v.set(p[i*3],p[i*3+1],p[i*3+2]);const tag=d[i*4+2];let e=[];const arm=(S,E,b,N,ch)=>{const[u,h,f]=bend(E,N,.085);e=[[B.chest,ch],[b,u*(1-ch)],[b+1,h*(1-ch)],[b+2,f*(1-ch)]]};
    if(tag===2)arm(j.sL,j.eL,B.uL,NL,.72*(1-sst(-.30,.42,al(j.sL,j.eL))));else if(tag===3)arm(j.sR,j.eR,B.uR,NR,.72*(1-sst(-.30,.42,al(j.sR,j.eR))));
    else if(tag===4){const sd=sst(-.055,.055,v.z),L=v.z>0,H=L?j.hL:j.hR,K0=L?j.kL:j.kR,t=al(H,K0),b=L?B.tL:B.tR,[u,h,f]=bend(K0,L?ML:MR,.10);let wp=1-sst(-.12,.40,t);wp=Math.max(wp,.55*(1-sst(.02,.11,Math.abs(v.z)))*(1-sst(.2,.7,t)));if(t>.55)e=[[b,u],[b+1,h],[b+2,f]];else e=[[B.pel,wp],[B.tL,(1-wp)*sd],[B.tR,(1-wp)*(1-sd)]]}
    else if(tag===5)e=[[B.aL,1]];else if(tag===6)e=[[B.aR,1]];else if(tag===7)e=[[B.hL,1]];else if(tag===8)e=[[B.hR,1]];else if(tag===10)e=[[B.chest,.6],[B.neck,.4]];else if(tag===11)e=[[B.kL,1]];else if(tag===12)e=[[B.kR,1]];
    else{const t=al(j.pel,j.chest),wp=1-sst(.0,.60,t),wc=sst(.30,1.02,t);let ua=0,ub=B.uL;for(const[S,b]of[[j.sL,B.uL],[j.sR,B.uR]]){const q=.42*(1-sst(.05,.17,v.distanceTo(S)));if(q>ua){ua=q;ub=b}}e=[[B.pel,wp*(1-ua)],[B.spine,Math.max(0,1-wp-wc)*(1-ua)],[B.chest,wc*(1-ua)],[ub,ua]]}
    e.sort((a,b)=>b[1]-a[1]);let s=0;for(const q of e)s+=q[1];let left=255;for(let k=0;k<4;k++){const q=e[k]||[0,0];I[i*4+k]=q[0];const w=k===3||k===e.length-1?left:Math.min(left,Math.round(q[1]/s*255));W[i*4+k]=Math.max(0,w);left-=W[i*4+k]}}
  g.setAttribute('aBI',new T.BufferAttribute(I,4,false));g.setAttribute('aBW',new T.BufferAttribute(W,4,true));return g};

let BIND=null;
const bindOf=meta=>{if(BIND)return BIND;const g=a=>V(a[0],a[2],-a[1]),j=Object.fromEntries(Object.entries(meta.joints).map(([k,v])=>[k,g(v)]));const nrm=(a,m,c)=>{const u=dir(a,c),p=V().subVectors(m,a);p.addScaledVector(u,-p.dot(u)).normalize();return V().crossVectors(u,p)};
  j.tilt=Math.atan2(-(j.chest.x-j.pel.x),j.chest.y-j.pel.y);j.pu=j.pel.clone().add(V(0,.15,0).applyAxisAngle(Z1,j.tilt*.5));j.nL=nrm(j.sL,j.eL,j.wL);j.nR=nrm(j.sR,j.eR,j.wR);j.mL=nrm(j.hL,j.kL,j.aL);j.mR=nrm(j.hR,j.kR,j.aR);
  const palm=d=>{const q=V(.12,-1,0);return q.addScaledVector(d,-q.dot(d)).normalize()};j.dL=dir(j.eL,j.wL);j.dR=dir(j.eR,j.wR);j.pL=palm(j.dL);j.pR=palm(j.dR);j.fL=g(meta.FL).normalize();j.fR=g(meta.FR).normalize();j.uL=V(0,1,0);j.uR=V(0,1,0);
  const M=frames(j);j.inv=M.map(m=>m.clone().invert());const un=(q,o,a)=>V().subVectors(o,a).applyQuaternion(q.clone().invert()),qc=new T.Quaternion().setFromAxisAngle(Z1,j.tilt),qp=new T.Quaternion().setFromAxisAngle(Z1,j.tilt*.5),qm=new T.Quaternion().setFromAxisAngle(Z1,j.tilt*.75);
  j.o={chest:un(qm,j.chest,j.pel),neck:un(qc,j.neck,j.chest),sL:un(qc,j.sL,j.chest),sR:un(qc,j.sR,j.chest),head:un(qc,j.head,j.neck),hL:un(qp,j.hL,j.pel),hR:un(qp,j.hR,j.pel)};j.l={a1:j.sL.distanceTo(j.eL),a2:j.eL.distanceTo(j.wL),b1:j.hL.distanceTo(j.kL),b2:j.kL.distanceTo(j.aL),c1:j.sR.distanceTo(j.eR),c2:j.eR.distanceTo(j.wR)};
  // 손목에서 손끝까지는 손뼈 좌표로: 바닥을 짚을 때 손바닥 높이를 맞춘다
  return BIND=j};
const YXZ=(y,x,z,q=new T.Quaternion())=>q.setFromEuler(new T.Euler(x*D,y*D,z*D,'YXZ'));

export class Rider{
  constructor(M,scene,sh,o={}){const m=M.meta,j=this.b=bindOf(m);this.meta=m;this.uB=new Float32Array(NB*16);this.J={};this.F=Array.from({length:NB},()=>new T.Matrix4());this.root=new T.Matrix4();this.g=new T.Group();this.g.matrixAutoUpdate=false;scene.add(this.g);const u={uB:{value:this.uB}},pal=o.pal,col=g=>pal?recolor(g,pal):g;
    if(!M.w){M.w=1;for(const k of['main','patch','chest'])weigh(M.parts[k],j)}
    this.uG={value:0};this.uF={value:V()};const gu={uGhost:this.uG,uFire:this.uF},skin=worldMat({double:true,dyn:1,defines:{SKIN:1,RID:1},uniforms:{...u,...gu}}),hard=worldMat({double:true,dyn:1,defines:{RID:1},uniforms:gu}),dm=depthMat(`${SKINV}void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*(skin()*vec4(position,1.));}`,{uniforms:u});this.mats=[skin,hard];
    const add=(k,mat,d,lv=[0,1])=>{const q=new T.Mesh(col(M.parts[k]),mat);q.frustumCulled=false;q.matrixAutoUpdate=false;this.g.add(q);if(d)sh.add(q,lv,d);return q};this.body=add('main',skin,dm);
    const pat=(k,tx)=>{const pm=worldMat({double:true,dyn:1,defines:{SKIN:1,PATCH:1},uniforms:{...u,tPatch:{value:tx}}});pm.transparent=true;pm.depthWrite=false;pm.polygonOffset=true;pm.polygonOffsetFactor=-2;pm.blending=T.CustomBlending;pm.blendSrc=T.SrcAlphaFactor;pm.blendDst=T.OneMinusSrcAlphaFactor;pm.blendSrcAlpha=T.ZeroFactor;pm.blendDstAlpha=T.OneFactor;const q=new T.Mesh(M.parts[k],pm);q.frustumCulled=false;q.matrixAutoUpdate=false;q.renderOrder=3;this.g.add(q);this.pt.push(q);this.mats.push(pm)};
    const cr=pal&&o.kind===2?'#2f5f5a':'#efe6d0',ed=pal?(o.kind===2?'#fbf6ea':pal.edge):'#d2601f',nm=pal?pal.name:'김서방';this.pt=[];pat('patch',letter([[nm,.46,nm.length>3?178:212,30]],{fill:cr,edge:ed}));pat('chest',letter([[nm[0],.52,230,26]],{w:256,h:256,fill:cr,edge:ed}));
    if(pal){const q=this.helmet=new T.Mesh(head(o.kind,pal),hard);q.frustumCulled=false;q.matrixAutoUpdate=false;this.g.add(q);sh.add(q,[0,1],DEPTH)}else this.helmet=add('helmet',hard,DEPTH);this.dk0=M.parts.deck;this.dks={};this.deck=add('deck',hard,DEPTH);this.trk=[add('truck',hard,DEPTH,[0]),add('truck',hard,null)];this.whl=[0,1,2,3].map(()=>add('wheel',hard,DEPTH,[0]));this.spin=0;
    this.x=POSE.stand.slice();this.v=new Float32Array(PN);this.w={stand:1};this.q=new Float32Array(PN);this.t=Math.random()*9;this.foot=[V(),V()];this.hand=[V(),V()];this.headM=new T.Matrix4();this.rag=null;this.D=new T.Matrix4();this.lookY=0}
  board(id){this.deck.geometry=id==='pine'?this.dk0:this.dks[id]=this.dks[id]||paint(this.dk0,id)}
  // 감투를 쓰면 비쳐 보이고, 불꽃 곁에서는 그 빛이 옷에 어린다
  glow(gh,c,k){this.uG.value=gh;this.uF.value.set(c[0]*k,c[1]*k,c[2]*k);for(const q of this.pt)q.visible=gh<.3}
  set visible(v){this.g.visible=v}
  get visible(){return this.g.visible}
  // st: pos 바퀴가 닿는 자리, f 나아가는 쪽, up, yaw 판이 돌아간 각, roll 판 기울기, lean 몸 기울기, v 빠르기, w 자세의 무게, ph 발 구르기 위상, look 고개 방향, bump
  update(dt,st){const j=this.b,J=this.J,x=this.x,q=this.q,w=this.w;this.t+=dt;if(this.rag){this.ragStep(dt);return}
    let sum=0;const want=st.w;for(const k in want)if(!(k in w))w[k]=0;for(const k in w){const t=want[k]||0,r=(k==='toe'||k==='heel')?(t>w[k]?11:7):6.5;w[k]+=(t-w[k])*(1-Math.exp(-dt*r));if(w[k]<.001&&!t){delete w[k];continue}sum+=w[k]}
    q.fill(0);for(const k in w){let p=POSE[k];if(k==='push'){const a=st.ph%1,A=a<.34?[POSE.push0,POSE.push1,a/.34]:a<.62?[POSE.push1,POSE.push2,(a-.34)/.28]:[POSE.push2,POSE.push0,(a-.62)/.38],s=A[2]*A[2]*(3-2*A[2]);p=this.pp=this.pp||new Float32Array(PN);for(let i=0;i<PN;i++)p[i]=mix(A[0][i],A[1][i],s)}const f=w[k]/sum;for(let i=0;i<PN;i++)q[i]+=p[i]*f}
    // 목표를 용수철처럼 따라가면 손과 허리가 조금 늦게 와서 살아 보인다
    const n=Math.min(4,Math.max(1,Math.ceil(dt/.008))),h=dt/n;for(let k=0;k<n;k++)for(let i=0;i<PN;i++){const om=i<9?17:i<15?13:22,z=i<9?.82:i<15?.66:.9;this.v[i]+=((q[i]-x[i])*om*om-2*z*om*this.v[i])*h;x[i]+=this.v[i]*h}
    const rv=st.v||0,sh=Math.min(1,rv/22),nz=(f,a)=>Math.sin(this.t*f)*a+Math.sin(this.t*f*1.71+a*90)*a*.6,lean=st.lean||0;
    const ql=new T.Quaternion().setFromAxisAngle(Z1,lean),slide=Math.min(1,(w.toe||0)+(w.heel||0)),P=V(x[0]+nz(7.1,.0035)*sh,x[1]+nz(11.3,.005)*sh+(st.bump||0),x[2]).applyQuaternion(ql);
    const qp=ql.clone().multiply(YXZ(x[3],x[4],x[5])),qc=ql.clone().multiply(YXZ(x[6]+nz(2.3,.9),x[7],x[8]+nz(5.7,.7)*sh)),qm=qp.clone().slerp(qc,.5),R=(o,q,a)=>o.clone().applyQuaternion(q).add(a);
    J.pel=P;J.pu=V(0,.15,0).applyQuaternion(qp).add(P);J.chest=R(j.o.chest,qm,P);J.neck=R(j.o.neck,qc,J.chest);J.sL=R(j.o.sL,qc,J.chest);J.sR=R(j.o.sR,qc,J.chest);J.hL=R(j.o.hL,qp,P);J.hR=R(j.o.hR,qp,P);
    // 고개: 나아가는 쪽을 보되 목이 돌아가는 만큼만
    const face=x[6]-90,cl=clamp((st.look||0)/D,face-78,face+78);this.lookY+=(cl-this.lookY)*(1-Math.exp(-dt*9));const qh=YXZ(this.lookY,(st.pitch||0)+x[32],0),qn=qc.clone().slerp(YXZ(x[6],0,0),.55);qh.premultiply(ql.clone().slerp(new T.Quaternion(),.55));J.head=R(j.o.head,qn,J.neck);this.headM.compose(J.head,qh,V(1,1,1));
    // 판과 발
    const Dm=this.D.makeRotationY(st.yaw||0).multiply(new T.Matrix4().makeTranslation(0,.075,0)).multiply(new T.Matrix4().makeRotationZ(st.roll||0)).multiply(new T.Matrix4().makeTranslation(0,-.075+(st.hop||0),0)),qd=new T.Quaternion().setFromRotationMatrix(Dm);
    J.aL=j.aL.clone().applyMatrix4(Dm);const ql2=qd.clone().multiply(YXZ(x[29],0,0));J.fL=j.fL.clone().applyQuaternion(ql2);J.uL=Y1.clone().applyQuaternion(ql2);
    const lift=x[31],fw=clamp(x[33],0,1),qr=qd.clone().multiply(YXZ(x[30]*(1-fw),0,0)),free=YXZ(84,0,0).multiply(new T.Quaternion().setFromAxisAngle(Z1,lift*2.2));qr.slerp(free,fw);J.aR=j.aR.clone().add(V(-lift*.35,lift,0)).applyMatrix4(Dm).lerp(V(x[34],x[35],x[36]),fw);if(fw<.5&&lift>0)qr.multiply(new T.Quaternion().setFromAxisAngle(Z1,lift*4.2));J.fR=j.fR.clone().applyQuaternion(qr);J.uR=Y1.clone().applyQuaternion(qr);
    const kq=slide>.4?new T.Quaternion():ql,pol=(i)=>V(x[i],x[i+1],x[i+2]).applyQuaternion(kq);let r=ik(J.hL,J.aL,j.l.b1,j.l.b2,pol(21));J.kL=r.m;J.aL=r.c;J.mL=r.n;r=ik(J.hR,J.aR,j.l.b1,j.l.b2,pol(24));J.kR=r.m;J.aR=r.c;J.mR=r.n;
    // 손
    const hand=(i,f,S,e,l1,l2,s)=>{const t=V(x[i],x[i+1],x[i+2]),g=t.clone().applyQuaternion(ql).add(V(nz(3.1+s,.008),nz(4.3-s,.008)+sh*nz(13+s,.003),nz(2.7+s,.008)));g.lerp(V(t.x,.066,t.z),clamp(f,0,1));return ik(S,g,l1,l2,V(x[e],x[e+1],x[e+2]).applyQuaternion(ql))};
    const fl=clamp(x[27],0,1),fr=clamp(x[28],0,1),pd=(d,n0,f,side)=>{const q=V(.12,-1,0);q.addScaledVector(d,-q.dot(d)).normalize();return q};r=hand(9,fl,J.sL,15,j.l.a1,j.l.a2,0);J.eL=r.m;J.wL=r.c;J.nL=r.n;r=hand(12,fr,J.sR,18,j.l.c1,j.l.c2,1);J.eR=r.m;J.wR=r.c;J.nR=r.n;
    const palm=(E,W,n,nb,db,pb,f)=>{// 손바닥은 팔뚝을 따라 돌다가 땅에 닿으면 땅을 본다
      const d=dir(E,W),m0=basis(V(),db,nb),m1=basis(V(),d,n),q=pb.clone().applyMatrix4(m0.invert()).applyMatrix4(m1);if(f>0){const g=V(d.x,0,d.z);if(g.lengthSq()<.02)g.set(0,0,1);g.normalize();d.lerp(g,f).normalize();q.lerp(V(0,-1,0),f)}q.addScaledVector(d,-q.dot(d)).normalize();return[d,q]};
    [J.dL,J.pL]=palm(J.eL,J.wL,J.nL,j.nL,j.dL,j.pL,fl);[J.dR,J.pR]=palm(J.eR,J.wR,J.nR,j.nR,j.dR,j.pR,fr);
    // 자리 잡기
    const f=st.f,up=st.up,lx=V().crossVectors(up,f).normalize(),ff=V().crossVectors(lx,up);this.root.makeBasis(lx,up,ff).setPosition(st.pos);this.pose();
    this.spin+=rv*Math.cos(st.yaw||0)*dt/.0405;const br=new T.Matrix4().makeRotationY(st.yaw||0),tw=(st.roll||0)*.62;this.parts(new T.Matrix4().multiplyMatrices(this.root,br),new T.Matrix4().multiplyMatrices(this.root,this.D),tw)}
  pose(){const F=frames(this.J,this.F),m=new T.Matrix4();for(let i=0;i<NB;i++){m.multiplyMatrices(F[i],this.b.inv[i]);m.toArray(this.uB,i*16)}for(const q of this.g.children)if(q.material.defines?.SKIN||q===this.body){q.matrix.copy(this.root);q.matrixWorldNeedsUpdate=true}this.helmet.matrix.multiplyMatrices(this.root,this.headM);this.helmet.matrixWorldNeedsUpdate=true;
    const h=(i,k)=>this.hand[i].copy(this.J[k]).applyMatrix4(this.root);h(0,'wL');h(1,'wR')}
  // base: 바퀴가 닿는 면, dk: 기울어진 판
  parts(base,dk,tw){this.deck.matrix.copy(dk);const W=this.meta.wheels,m=new T.Matrix4(),s=new T.Matrix4().makeRotationX(this.spin);[1,-1].forEach((e,i)=>{const t=new T.Matrix4().makeTranslation(0,.04,.335*e).multiply(m.makeRotationY((e>0?tw:-tw)+(e>0?0:Math.PI)));this.trk[i].matrix.multiplyMatrices(base,t);const t2=new T.Matrix4().makeTranslation(0,.04,.335*e).multiply(new T.Matrix4().makeRotationY(e>0?tw:-tw));[-1,1].forEach((x,k)=>{this.whl[i*2+k].matrix.multiplyMatrices(base,t2).multiply(m.makeTranslation(.105*x,0,0)).multiply(s)})});for(const q of[this.deck,...this.trk,...this.whl])q.matrixWorldNeedsUpdate=true;this.base=base}
  // ---------- 넘어짐: 관절마다 점 하나, 뼈 길이를 지키며 구른다
  crash(vel,ground,o={}){const J=this.J,R=this.root,c=V().setFromMatrixPosition(R);this.rag={};const r=this.rag;r.o=c;r.ground=ground;const K=['pel','chest','neck','head','sL','sR','eL','eR','wL','wR','hL','hR','kL','kR','aL','aR'];r.K=K;r.p=K.map(k=>J[k].clone().applyMatrix4(R).sub(c));r.q=r.p.map((p,i)=>p.clone().addScaledVector(V(vel.x+(Math.random()-.5)*1.4,vel.y+1.0+Math.random()*1.2+p.y*.5,vel.z+(Math.random()-.5)*1.4).addScaledVector(vel,(p.y-.6)*.36),-1/90));const id=k=>K.indexOf(k),ln=(a,b,s=1)=>[id(a),id(b),this.b[a].distanceTo(this.b[b]),s];
    r.c=[ln('pel','chest'),ln('chest','neck'),ln('neck','head'),ln('neck','sL'),ln('neck','sR'),ln('sL','sR'),ln('chest','sL'),ln('chest','sR'),ln('pel','hL'),ln('pel','hR'),ln('hL','hR'),ln('hL','chest'),ln('hR','chest'),ln('sL','eL'),ln('eL','wL'),ln('sR','eR'),ln('eR','wR'),ln('hL','kL'),ln('kL','aL'),ln('hR','kR'),ln('kR','aR'),ln('head','chest')];
    r.min=[[id('sL'),id('wL'),.22],[id('sR'),id('wR'),.22],[id('hL'),id('aL'),.34],[id('hR'),id('aR'),.34],[id('kL'),id('kR'),.16],[id('wL'),id('pel'),.24],[id('wR'),id('pel'),.24],[id('head'),id('pel'),.40],[id('kL'),id('chest'),.32],[id('kR'),id('chest'),.32]];r.rad={head:.165,pel:.13,chest:.14,sL:.09,sR:.09,hL:.11,hR:.11,kL:.07,kR:.07,eL:.055,eR:.055,wL:.05,wR:.05,aL:.085,aR:.085,neck:.09};r.acc=0;r.t=0;r.hq=new T.Quaternion().setFromRotationMatrix(this.headM);r.hq.premultiply(new T.Quaternion().setFromRotationMatrix(R));r.hit=0;
    r.nL=J.nL.clone().transformDirection(R);r.nR=J.nR.clone().transformDirection(R);r.mL=J.mL.clone().transformDirection(R);r.mR=J.mR.clone().transformDirection(R);
    // 판은 따로 날아간다
    r.bp=V().setFromMatrixPosition(this.base);r.bp.y+=.08;r.bv=vel.clone().multiplyScalar(1.12).add(V((Math.random()-.5)*2,2.0+Math.random()*1.4,(Math.random()-.5)*2));r.bq=new T.Quaternion().setFromRotationMatrix(this.base);r.bw=V((Math.random()-.5)*14,(Math.random()-.5)*10,(Math.random()-.5)*14);this.root.makeTranslation(c.x,c.y,c.z)}
  ragStep(dt){const r=this.rag,h=1/90,K=r.K;r.t+=dt;r.acc=Math.min(r.acc+dt,.06);r.hit=0;const g=this.g0=this.g0||{};while(r.acc>=h){r.acc-=h;r.p.forEach((p,i)=>{const q=r.q[i],vx=p.x-q.x,vy=p.y-q.y,vz=p.z-q.z;q.copy(p);p.x+=vx*.9985;p.y+=vy*.9985-9.8*h*h;p.z+=vz*.9985});
      for(let it=0;it<7;it++){for(const[a,b,L]of r.c){const A=r.p[a],Bp=r.p[b],d=V().subVectors(Bp,A),l=d.length()||1e-4;d.multiplyScalar((l-L)/l*.5);A.add(d);Bp.sub(d)}for(const[a,b,L]of r.min){const A=r.p[a],Bp=r.p[b],d=V().subVectors(Bp,A),l=d.length()||1e-4;if(l<L){d.multiplyScalar((l-L)/l*.5);A.add(d);Bp.sub(d)}}
        r.p.forEach((p,i)=>{const y=r.ground(p.x+r.o.x,p.z+r.o.z,p.y+r.o.y)-r.o.y+(r.rad[K[i]]||.06);if(p.y<y){const q=r.q[i],vy=p.y-q.y;if(vy<-.03)r.hit=Math.max(r.hit,-vy/h);p.y=y;q.x+=(p.x-q.x)*.10;q.z+=(p.z-q.z)*.10;q.y=p.y+Math.max(0,-vy)*-.18}})}
      // 판
      r.bv.y-=9.8*h;r.bp.addScaledVector(r.bv,h);const y=r.ground(r.bp.x,r.bp.z,r.bp.y)+.07;if(r.bp.y<y){r.bp.y=y;if(r.bv.y<-.6){r.bw.add(V((Math.random()-.5)*7,(Math.random()-.5)*5,(Math.random()-.5)*7)).multiplyScalar(.7);r.bv.y*=-.34}else r.bv.y=0;const fr=Math.exp(-h*1.5);r.bv.x*=fr;r.bv.z*=fr;r.bw.multiplyScalar(Math.exp(-h*4))}const wl=r.bw.length();if(wl>1e-3)r.bq.premultiply(new T.Quaternion().setFromAxisAngle(r.bw.clone().divideScalar(wl),wl*h)).normalize()}
    const J=this.J,at=k=>r.p[K.indexOf(k)];for(const k of K)J[k]=at(k).clone();J.pu=V().lerpVectors(J.pel,J.chest,.5);const nn=(a,m,c,old)=>{const n=V().crossVectors(V().subVectors(m,a),V().subVectors(c,m));if(n.lengthSq()>4e-5){n.normalize();if(n.dot(old)<0&&n.dot(old)>-.5)n.negate();old.lerp(n,.35).normalize()}return old};
    J.nL=nn(J.sL,J.eL,J.wL,r.nL);J.nR=nn(J.sR,J.eR,J.wR,r.nR);J.mL=nn(J.hL,J.kL,J.aL,r.mL);J.mR=nn(J.hR,J.kR,J.aR,r.mR);J.dL=J.dR=null;const b=this.b;const ft=(k,a,m,db,f0,u0)=>{const d=dir(J[k],J[a]),M0=basis(V(),dir(b[k],b[a]),b[db]),M1=basis(V(),d,m),q=new T.Matrix4().multiplyMatrices(M1,M0.invert());return[f0.clone().applyMatrix4(q),u0.clone().applyMatrix4(q)]};[J.fL,J.uL]=ft('kL','aL',J.mL,'mL',b.fL,b.uL);[J.fR,J.uR]=ft('kR','aR',J.mR,'mR',b.fR,b.uR);
    // 머리는 목 방향을 따라 돈다
    const up=dir(J.neck,J.head),cu=Y1.clone().applyQuaternion(r.hq),dq=new T.Quaternion().setFromUnitVectors(cu,up);r.hq.premultiply(dq).normalize();this.headM.compose(J.head,r.hq,V(1,1,1));this.pose();const m=new T.Matrix4().compose(r.bp,r.bq,V(1,1,1)).multiply(new T.Matrix4().makeTranslation(0,-.08,0));this.parts(m,m,0)}
  stand(){this.rag=null;this.v.fill(0);this.x.set(POSE.stand);this.w={stand:1}}
}
