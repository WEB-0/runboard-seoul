// 파일 불러오기: 하늘, 재질 텍스처, 간판, 모델. 아직 없는 파일은 단색으로 대신한다
import {T,U,sky,loadMesh,EXPO as E} from './engine.js';
export const BASE=[[1,1,1],[1,1,1],[.8,.8,.8],[.62,.58,.52],[.55,.53,.5],[.16,.165,.17],[.1,.33,.27],[.8,.8,.8],[.42,.17,.11],[.8,.8,.8],[.8,.8,.8],[.45,.43,.4],[.2,.15,.1],[.16,.24,.07],[.2,.15,.12],[.1,.1,.1],[.46,.44,.42],[.42,.39,.35],[.8,.8,.8],[.8,.8,.8],[.85,.86,.85],[.8,.8,.8]];
// ---------- 파일 받기. 진행 막대는 끝난 파일 수에 받고 있는 파일의 비율을 더해 움직인다
let done=0,total=1;const part=new Map();export const progress={say:null},count=n=>{total=n;done=0};
const tell=()=>{let p=done;for(const v of part.values())p+=v;progress.say?.(Math.min(1,p/total))};
const get=async n=>{const r=await fetch(n);if(!r.ok)throw new Error(r.status+' '+n);const L=+r.headers.get('content-length')||0;if(!L||!r.body)return r.arrayBuffer();
  const rd=r.body.getReader(),B=[];let g=0;for(;;){const{done:end,value:v}=await rd.read();if(end)break;B.push(v);g+=v.length;part.set(n,Math.min(1,g/L));tell()}
  const o=new Uint8Array(g);let a=0;for(const b of B){o.set(b,a);a+=b.length}return o.buffer};
// 한 파일로 묶은 판(런보드 서울.html)에서는 같은 쪽 안에 글자로 담겨 온 것을 푼다
const pack=n=>{const e=document.getElementById(n);if(!e)return null;const t=atob(e.textContent.trim());e.remove();const o=new Uint8Array(t.length);for(let i=0;i<t.length;i++)o[i]=t.charCodeAt(i);return o.buffer};
export const bytes=async n=>{for(let t=0;;t++)try{let b=pack(n);if(b)await new Promise(f=>setTimeout(f,0));else b=await get(n);part.delete(n);done++;tell();return b}catch(e){part.delete(n);if(t>1||/404/.test(e.message))throw e;await new Promise(f=>setTimeout(f,500*(t+1)))}};
const bitmap=async(n,o={})=>createImageBitmap(new Blob([await(typeof n==='string'?bytes(n):n)]),{premultiplyAlpha:'none',colorSpaceConversion:'none',...o});
const canvas=(w,h)=>typeof OffscreenCanvas!=='undefined'?new OffscreenCanvas(w,h):Object.assign(document.createElement('canvas'),{width:w,height:h});
const read=(im,x,y,w,h,W=w,H=h)=>{const c=canvas(W,H),g=c.getContext('2d',{willReadFrequently:true});g.imageSmoothingQuality='high';g.drawImage(im,x,y,w,h,0,0,W,H);return g.getImageData(0,0,W,H).data};
const read2=(im,q)=>{const c=canvas(q,q),g=c.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0,q,q);return g.getImageData(0,0,q,q).data};
const srgb8=v=>Math.round(255*(v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055));
// 격자로 묶은 그림(왼쪽 위부터 가로로) -> 배열 텍스처. 마스크 그림의 R 을 알파에 넣는다. 그림은 위가 먼저이므로 세로를 뒤집는다
// 휴대전화에서는 그래픽 메모리를 아끼려고 그림을 가로세로 절반으로 줄여 올린다
const HALF=matchMedia('(pointer:coarse)').matches?.5:1;
const strip=async(name,mask,w,h,n,o)=>{const W=w*HALF,H=h*HALF,D=new Uint8Array(W*H*4*n);let im=null,mk=null,c;try{im=await bitmap(name);c=Math.round(im.width/w)}catch(e){console.warn('임시 재질',name)}if(im&&mask)try{mk=await bitmap(mask)}catch(e){console.warn('임시 재질',mask)}
  for(let i=0;i<n;i++){const at=i*W*H*4,X=(i%c)*w,Y=Math.floor(i/c)*h;if(im&&Y+h<=im.height){const a=read(im,X,Y,w,h,W,H),m=mk?read(mk,X,Y,w,h,W,H):null;for(let y=0;y<H;y++){const s=(H-1-y)*W*4,t=at+y*W*4;if(!m)D.set(a.subarray(s,s+W*4),t);else for(let x=0;x<W*4;x+=4){D[t+x]=a[s+x];D[t+x+1]=a[s+x+1];D[t+x+2]=a[s+x+2];D[t+x+3]=m[s+x+(o.mc||0)]}}}
    else{const c=o.flat?o.flat(i):[128,128,160,255];for(let k=0;k<W*H;k++){D[at+k*4]=c[0];D[at+k*4+1]=c[1];D[at+k*4+2]=c[2];D[at+k*4+3]=c[3]}}}
  im?.close?.();mk?.close?.();const t=new T.DataArrayTexture(D,W,H,n);t.format=T.RGBAFormat;t.type=T.UnsignedByteType;t.colorSpace=o.srgb?T.SRGBColorSpace:T.NoColorSpace;t.wrapS=t.wrapT=o.clamp?T.ClampToEdgeWrapping:T.RepeatWrapping;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.generateMipmaps=true;t.anisotropy=o.an||8;t.needsUpdate=true;return t};
// 그림을 뒤집어 받지 못하는 브라우저(사파리 16 이하)인지 한 번 본다. 그런 곳과 줄여 올릴 때는 캔버스에서 뒤집는다
const flips=(async()=>{try{const c=canvas(1,2),g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,1,1);const b=c.convertToBlob?await c.convertToBlob():await new Promise(f=>c.toBlob(f)),im=await createImageBitmap(b,{imageOrientation:'flipY'});return read(im,0,0,1,2)[0]<128}catch(e){return false}})();
const image=async(n,o={})=>{let im;if(HALF===1&&await flips)im=await bitmap(n,{imageOrientation:'flipY'});else{const b=await bitmap(n);im=canvas(b.width*HALF,b.height*HALF);const g=im.getContext('2d');g.imageSmoothingQuality='high';g.translate(0,im.height);g.scale(1,-1);g.drawImage(b,0,0,im.width,im.height);b.close?.()}
  const t=new T.Texture(im);t.flipY=false;t.colorSpace=o.srgb?T.SRGBColorSpace:T.NoColorSpace;t.wrapS=o.wrap?T.RepeatWrapping:T.ClampToEdgeWrapping;t.wrapT=o.wrapT?T.RepeatWrapping:T.ClampToEdgeWrapping;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.generateMipmaps=true;t.anisotropy=o.an||4;t.needsUpdate=true;return t};
export const tex=image;
export let SIGNS=null;const rects=[];
export const loadSky=async()=>{const J=JSON.parse(new TextDecoder().decode(await bytes('assets/tex/sky.json')));sky.states=await Promise.all(J.map(async(s,i)=>({...s,tex:await image(`assets/tex/sky_${i}.jpg`,{wrap:true})})));
  const hf=T.DataUtils.toHalfFloat,F=new Uint16Array(36*J.length*4);J.forEach((s,j)=>s.hor.forEach((c,i)=>{const k=(j*36+i)*4;for(let q=0;q<3;q++)F[k+q]=hf(c[q]*E[j]);F[k+3]=hf(1)}));const t=new T.DataTexture(F,36,J.length,T.RGBAFormat,T.HalfFloatType);t.wrapS=T.RepeatWrapping;t.minFilter=t.magFilter=T.LinearFilter;t.needsUpdate=true;U.tFog.value=t};
export const loadSurfaces=async(q=1)=>{const A='assets/tex/',fm=bytes(A+'fac_m.webp');   // 외벽 마스크는 색과 법선이 함께 쓴다
  const [ta,tn,fa,fn,sh]=await Promise.all([strip(A+'tiles_a.webp',null,512,512,22,{srgb:1,flat:i=>[...BASE[i].map(srgb8),255]}),strip(A+'tiles_n.webp',null,512,512,22,{}),
    strip(A+'fac_a.webp',fm,1024,1024,12,{srgb:1,flat:i=>[150,145,138,90]}),strip(A+'fac_n.webp',fm,1024,1024,12,{mc:1}),strip(A+'shop_a.webp',A+'shop_m.webp',1024,512,12,{srgb:1,flat:i=>[200,170,130,200]})]);
  U.tTileA.value=ta;U.tTileN.value=tn;U.tFacA.value=fa;U.tFacN.value=fn;U.tShop.value=sh;
  try{SIGNS=JSON.parse(new TextDecoder().decode(await bytes(A+'signs.json')));const[a,m]=await Promise.all([image(A+'signs.webp',{srgb:1,an:8}),image(A+'signs_m.webp',{an:4})]);U.tSign.value=a;U.tSignM.value=m;const[W,H]=SIGNS.size;for(const s of SIGNS.items)rects[s.id]=s.r=[(s.x+.5)/W,1-(s.y+s.h-.5)/H,(s.w-1)/W,(s.h-1)/H];
    // 간판마다 내는 빛의 평균 색
    {const q=512,A1=read2(a.image,q),M1=read2(m.image,q),f=q/W;for(const s of SIGNS.items){let n=0,c=[0,0,0];for(let y=Math.floor(s.y*f);y<(s.y+s.h)*f;y++)for(let x=Math.floor(s.x*f);x<(s.x+s.w)*f;x++){const k=((q-1-y)*q+x)*4,g=(M1[k]/255)**2;n++;for(let i=0;i<3;i++)c[i]+=(A1[k+i]/255)**2.2*g}s.c=c.map(v=>v/Math.max(1,n))}}}
  catch(e){console.warn('임시 간판',e.message);const d=new T.DataTexture(new Uint8Array([220,220,215,255]),1,1);d.needsUpdate=true;U.tSign.value=U.tSignM.value=d;SIGNS={size:[1,1],items:[]}}};
export const signRect=id=>rects[id]||[0,0,1,1];
// 모형은 PNG 의 화소 자리에 꼭짓점 숫자를 담아 두었다. 캔버스로 읽으면 값을 조금씩 바꾸는 브라우저가 있어, 압축만 풀어 바이트를 그대로 꺼낸다
const unpng=async b=>{const d=new DataView(b),L=[];let w=0,h=0;for(let a=8;a<b.byteLength;){const n=d.getUint32(a),t=d.getUint32(a+4);if(t===0x49484452){w=d.getUint32(a+8)*3;h=d.getUint32(a+12)}else if(t===0x49444154)L.push(new Uint8Array(b,a+8,n));a+=12+n}
  const o=new Uint8Array(w*h);if(typeof DecompressionStream==='undefined'){const im=await createImageBitmap(new Blob([b]),{colorSpaceConversion:'none'}),p=read(im,0,0,w/3,h);for(let i=0,k=0;k<o.length;i+=4){o[k++]=p[i];o[k++]=p[i+1];o[k++]=p[i+2]}return o.buffer}
  const r=new Uint8Array(await new Response(new Blob(L).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());for(let y=0;y<h;y++)o.set(r.subarray(y*(w+1)+1,(y+1)*(w+1)),y*w);return o.buffer};
export const model=async n=>{try{return loadMesh(await unpng(await bytes(`assets/mesh/${n}.png`)),rects)}catch(e){console.warn('아직 없는 모델',n,e.message);return null}};
