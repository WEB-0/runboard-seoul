import {en,tr,ordinal} from './lang.js';
// 화면 글자와 입력
import {clamp,mix,FINISH} from './route.js';
const $=i=>document.getElementById(i);
export const STOPS=[['남산',0,4],['숭례문',975,930],['광화문',1440,1330],['종로',1850,1800],['한강',2612,2600],['여의도',3075,3056],['잠실',4080,4056]];
// 구역에 들어설 때 뜨는 이름: [s, 이름, 한 줄]
export const PLACES=[[10,'남산','N서울타워 아래에서 내기 시작'],[806,'후암동','남산 서쪽 기슭의 벽돌집 동네'],[958,'숭례문','1398년에 세운 한양의 남쪽 문'],[1112,'세종대로','시청에서 광화문까지 곧은 길'],[1428,'광화문','경복궁의 남쪽 문'],[1588,'안국동','궁 담장과 한옥 사이'],[1826,'종로','간판과 포장마차의 거리'],[2322,'남산터널','산 밑을 지나 한강으로'],[2606,'한강대교','한강에 처음 놓인 인도교'],[3074,'여의도 벚꽃길','국회의사당을 끼고 도는 길'],[3808,'여의도','높은 건물 사이로 난 큰길'],[4074,'잠실','석촌호수를 따라 결승점까지'],[FINISH-330,'롯데월드타워','높이 555미터, 저 앞이 결승점']];
// 달린 거리만큼 해가 진다: 거리 -> 시각(분)
const CLK=[[0,18*60+32],[1450,19*60+4],[1822,19*60+20],[2600,19*60+37],[3800,19*60+58],[4850,20*60+16]];
export const clock=s=>{let i=0;while(i<CLK.length-2&&s>CLK[i+1][0])i++;const a=CLK[i],b=CLK[i+1],m=Math.round(mix(a[1],b[1],clamp((s-a[0])/(b[0]-a[0]),0,1)));return en ? `${Math.floor(m/60)-12}:${String(m%60).padStart(2,"0")} PM` : `오후 ${Math.floor(m/60)-12}시 ${m%60}분`};
export const mmss=t=>{
  const tenths=Math.round(t*10),minutes=Math.floor(tenths/600);
  const seconds=((tenths%600)/10).toFixed(1).padStart(4,'0');
  return en ? `${minutes}:${seconds}` : `${minutes}분 ${seconds}초`;
};
export const won=n=>Math.round(n).toLocaleString('ko-KR');
export class UI{
  constructor(){this.b=document.body;this.spd=$('spd').firstElementChild;this.pts=$('pts').querySelector('b');this.mul=$('mul');this.t={};this.fi=[...$('fire').querySelectorAll('i')];this.ch=$('chain').firstElementChild;const ol=$('stops');STOPS.forEach((s,i)=>{const li=document.createElement('li');li.textContent=tr(s[0]);li.style.left=(i===STOPS.length-1?100:s[1]/FINISH*100)+'%';li.tabIndex=0;li.setAttribute('role','button');const go=()=>{if(this.b.classList.contains('home'))this.onstop?.(i)};li.onclick=go;li.onkeydown=e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||e.isComposing)return;
    if(this.b.classList.contains('home')&&!e.shiftKey){
      const last=this.li.length-1;
      const index={ArrowLeft:Math.max(0,i-1),ArrowRight:Math.min(last,i+1),Home:0,End:last}[e.key];
      if(Number.isInteger(index)){
        e.preventDefault();e.stopPropagation();
        this.li[index].focus({preventScroll:true});return;
      }
    }
    if(e.key==='Enter'||e.key===' '){
    e.preventDefault();e.stopPropagation();if(!e.repeat)go()
  }};ol.append(li)});this.li=[...ol.children];this.last={}}
  load(p,m){
    const percent=Math.round(p*100);
    if(this.last.progress!==percent){
      this.last.progress=percent;
      $('bar').style.transform='scaleX('+percent/100+')';
      $('percent').textContent=percent+'%';
    }
    if(m)this.set('message',$('msg'),en && /[가-힣]/.test(tr(m)) ? tr('서울을 싣는 중') : tr(m));
  }
  ready(){$('load').classList.add('off');this.b.classList.remove('loading');setTimeout(()=>$('load').hidden=true,950)}
  mode(m){if(m!=='ride'){this.onLeaveRide?.();this.b.classList.remove('clean')}for(const k of['pause','end'])this.b.classList.toggle(k,m===k);this.b.classList.toggle('home',m==='title');$('title').hidden=m!=='title';$('hud').hidden=!(m==='ride');$('line').hidden=!(m==='title'||m==='ride');
    this.li.forEach(li=>{
      li.tabIndex=m==='title'?0:-1;
      if(m==='title')li.setAttribute('role','button');else li.removeAttribute('role');
    });
    $('pause').hidden=m!=='pause';$('end').hidden=m!=='end';if(m==='title'){this.li.forEach(l=>l.classList.remove('on'));this.last.n=-1;$('done').style.width='0';this.card(null)}if(m!=='ride'){$('hint').classList.remove('on');$('note').classList.remove('on');$('count').classList.remove('on');this.b.classList.remove('rush')}}
  set(k,el,v){if(this.last[k]!==v){this.last[k]=v;el.textContent=v}}
  cls(k,el,c,v){if(this.last[k]!==v){this.last[k]=v;el.classList.toggle(c,v)}}
  again(e,c){e.classList.remove(c);void e.offsetWidth;e.classList.add(c)}
  // 경주에 나선 도깨비의 이름과 빛깔을 화면에 맞춘다
  cast(L,gates){L.forEach((g,i)=>{const h='rgb('+g.fire.map(v=>Math.round(255*Math.min(1,.25+.8*v))).join(',')+')';$('rv'+i).style.setProperty('--c',h);$('tag'+i).style.setProperty('--c',h)});gates.forEach((s,i)=>$('g'+i).style.left=(s/FINISH*100)+'%')}
  // 매 화면
  hud(o){this.set('v',this.spd,String(Math.round(o.v*3.6)));this.set('p',this.pts,won(o.pts));const m=o.mul>1?`×${o.mul}`:'';if(this.last.m!==m){const up=o.mul>(this.last.mm||1);this.last.m=m;this.last.mm=o.mul;this.mul.textContent=m;if(up){this.mul.classList.add('up');setTimeout(()=>this.mul.classList.remove('up'),170)}}
    this.cls('ch',$('chain'),'on',o.mul>1);const cw=Math.round(clamp(o.ch,0,1)*100);if(this.last.cw!==cw){this.last.cw=cw;this.ch.style.width=cw+'%'}
    // 순위
    if(this.last.r!==o.rank){const r=$('rank'),was=this.last.r;this.last.r=o.rank;r.firstElementChild.textContent=o.rank;r.lastElementChild.textContent=en?ordinal(o.rank):'위';r.classList.remove('up','dn');if(was){void r.offsetWidth;r.classList.add(o.rank<was?'up':'dn')}}this.cls('rl',$('rank'),'last',o.rank===o.n&&o.n>1);this.cls('rt',$('rank'),'top',o.rank===1);
    this.set('gt',$('gate'),o.gate);this.cls('gh',$('gate'),'hot',!!o.hot);
    // 도깨비불 세 칸
    this.fi.forEach((e,i)=>{const f=Math.round(clamp(o.fire-i,0,1)*100);if(this.last['f'+i]!==f){this.last['f'+i]=f;e.style.setProperty('--f',f+'%');e.classList.toggle('full',f===100)}});this.set('ft',$('firet'),o.firet);this.cls('rb',$('rushb'),'on',o.fire>=1);this.cls('ru',this.b,'rush',!!o.rush);this.set('bf',$('buff'),o.buff);
    const f=x=>clamp(x/FINISH*100,0,100).toFixed(2)+'%';$('done').style.width=f(o.s);$('me').style.left=f(o.s);o.rs.forEach((s,i)=>{const e=$('rv'+i);e.style.left=f(s??0);e.style.opacity=s===null?0:1});[0,1].forEach(i=>this.cls('g'+i,$('g'+i),'past',o.past>i));let n=0;STOPS.forEach((q,i)=>{if(o.s>=q[1]-20)n=i});if(this.last.n!==n){this.last.n=n;this.li.forEach((l,i)=>l.classList.toggle('on',i===n))}}
  // 화면 가운데 위의 외침. sub 는 얻은 엽전, kind 는 '' | 'hot' | 'bad'
  note(t,sub='',kind='',ms=1100){const e=$('note');e.firstElementChild.textContent=tr(t);e.lastElementChild.textContent=en?tr(sub).replace(/냥$/,' coins'):sub;e.style.setProperty('--ms',ms+'ms');e.className=kind;this.again(e,'on')}
  count(t){const e=$('count');e.textContent=tr(t);this.again(e,'on')}
  hint(t,ms=3200){const e=$('hint');if(!t){e.classList.remove('on');return}e.replaceChildren(...tr(t).split(/(\[[^\]]+\])/).filter(Boolean).map(q=>q[0]==='['?Object.assign(document.createElement('em'),{textContent:q.slice(1,-1)}):q));e.classList.add('on');clearTimeout(this.t.h);this.t.h=setTimeout(()=>e.classList.remove('on'),ms)}
  card(p,s){const e=$('card');if(!p){e.classList.remove('on');return}e.firstElementChild.textContent=tr(p[1]);e.lastElementChild.textContent=`${clock(s)}, ${tr(p[2])}`;e.classList.add('on');clearTimeout(this.t.c);this.t.c=setTimeout(()=>e.classList.remove('on'),2600)}
  tag(i,name,say,x,y,on){const e=$('tag'+i);if(!on){if(this.last['to'+i]!==0){this.last['to'+i]=0;e.style.opacity=0}return}const k=name+'|'+say;if(this.last['tt'+i]!==k){this.last['tt'+i]=k;const b=document.createElement('b');b.textContent=tr(say);e.replaceChildren(...(say?[b]:[]),name);e.style.color=say?'':'var(--c)'}if(this.last['to'+i]!==1){this.last['to'+i]=1;e.style.opacity=1}e.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-100%)`}
  end(h,s,rows,purse){$('eh').textContent=tr(h);$('es').textContent=s;$('ep').textContent=purse;const t=$('et');t.replaceChildren();for(const q of rows){const r=t.insertRow();for(const v of q)r.insertCell().textContent=en?tr(v).replace(/[닢번대]$|바퀴$/,"").replace(/냥$/," coins"):v}}
  shade(b){$('shade').classList.toggle('on',b)}
  // 첫 화면의 판 고르기. on 은 고른 판, sel 은 들여다보는 판
  shop(L,o){$('purse').textContent=en?`${won(o.nyang)} coins · Haechi ${o.hae} / 7`:`가진 엽전 ${won(o.nyang)}냥, 찾은 해치 ${o.hae} / 7`;$('boards').replaceChildren(...L.map(b=>{const li=document.createElement('li'),e=document.createElement('button');e.textContent=o.has.includes(b.id)?tr(b.name):`${tr(b.name)} ${won(b.cost)}${en ? " coins" : "냥"}`;li.classList.toggle('has',o.has.includes(b.id));li.classList.toggle('on',b.id===o.sel);e.setAttribute('aria-pressed',String(b.id===o.sel));
    e.onclick=()=>{this.onboard?.(b.id);$('boards').querySelector('.on button')?.focus({preventScroll:true})};li.append(e);return li}));const b=L.find(b=>b.id===o.sel),own=o.has.includes(b.id),can=o.nyang>=b.cost;$('say').firstElementChild.textContent=en?tr(b.say)+(own||can?"":` · Need ${won(b.cost-o.nyang)} more coins`):own?`${b.say}.`:can?`${b.say}.`:`${b.say}. ${won(b.cost-o.nyang)}냥이 모자랍니다.`;$('buy').hidden=own||!can;$('buy').textContent=en?`Buy for ${won(b.cost)} coins`:`${won(b.cost)}냥 내고 바꾸기`}
}
// ---------- 입력: 글쇠, 터치, 게임패드를 같은 모양으로
export class Input{
  constructor(el,on){this.k=new Set();this.on=on;this.touch=false;this.tx=null;this.t={st:0,slide:false,brake:false};this.hop=0;this.fire=0;const MAP={ArrowLeft:'l',KeyA:'l',ArrowRight:'r',KeyD:'r',ArrowUp:'u',KeyW:'u',ArrowDown:'d',KeyS:'d',Space:'j',ShiftLeft:'s',ShiftRight:'s',KeyE:'s'};
    // 같은 동작에 연결된 다른 키가 아직 눌려 있을 수 있다.
    const heldCodes=new Set();
    addEventListener('keydown',e=>{
      if($('shop')?.open)return;
      if(e.metaKey||e.ctrlKey||e.altKey||e.isComposing||e.defaultPrevented)return;
      const m=MAP[e.code];if(m){if(e.repeat&&!heldCodes.has(e.code))return;if(e.target.closest?.('button')&&e.code==='Space')return;heldCodes.add(e.code);this.k.add(m);e.preventDefault()}else if(!e.repeat){const q={KeyP:'pause',Escape:'pause',KeyR:'again',KeyM:'mute',KeyC:'cam',KeyH:'hide',Enter:'go',NumpadEnter:'go'}[e.code];if(q&&!(q==='go'&&e.target.closest?.('button,li,a[href]'))){on(q);if(q!=='mute')e.preventDefault()}}});
    addEventListener('keyup',e=>{
      if(!heldCodes.delete(e.code))return;
      const m=MAP[e.code];
      for(const code of heldCodes)if(MAP[code]===m)return;
      this.k.delete(m);
    });
    const P=new Map();
    this.padKeys=new Set();
    const pad=$('pad');
    const held=new Map();
    const syncKeys=()=>{
      this.padKeys.clear();
      for(const button of held.values())this.padKeys.add(button.dataset.key);
      for(const button of pad.querySelectorAll('button')){
        button.classList.toggle('pressed',this.padKeys.has(button.dataset.key));
      }
    };
    if(pad){
      const pulse=key=>{
        if(key==='j')this.hop=.14;
        if(key==='u')this.fire=.12;
      };
      pad.addEventListener('pointerdown',e=>{
        const button=e.target.closest('button');
        if(!button||e.button!==0)return;
        e.preventDefault();
        button.setPointerCapture(e.pointerId);
        held.set(e.pointerId,button);
        pulse(button.dataset.key);
        syncKeys();
      });
      // 캡처는 최초 버튼에 두고, 엄지가 옆 방향키로 넘어갈 때만 방향을 바꾼다.
      pad.addEventListener('pointermove',e=>{
        const current=held.get(e.pointerId);
        if(!current?.closest('.steering'))return;
        const next=document.elementFromPoint(e.clientX,e.clientY)?.closest('.steering button');
        if(next&&next!==current){
          held.set(e.pointerId,next);
          syncKeys();
        }
      });
      for(const type of ['pointerup','pointercancel','lostpointercapture']){
        pad.addEventListener(type,e=>{if(held.delete(e.pointerId))syncKeys()});
      }
      pad.addEventListener('contextmenu',e=>e.preventDefault());
      pad.addEventListener('click',e=>{
        if(e.detail===0)pulse(e.target.closest('button')?.dataset.key);
      });
    }
    this.resetTouch=()=>{
      held.clear();
      if(pad)syncKeys();
      for(const p of P.values())clearTimeout(p.w);
      P.clear();
      this.t={st:0,slide:false,brake:false};
      this.hop=this.fire=0;
    };
    this.resetControls=()=>{heldCodes.clear();this.k.clear();this.resetTouch()};
    addEventListener('blur',this.resetControls);
    el.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse')return;this.touch=true;document.body.classList.add('tap');el.setPointerCapture?.(e.pointerId);
      // Keep the role chosen at touch-down even when a finger crosses the middle.
      const rightPad=document.body.classList.contains('pad-right');
      const steering=(e.clientX>=innerWidth*.5)===rightPad;
      const p={x:e.clientX,y:e.clientY,steering};
      P.set(e.pointerId,p);
      if(!steering)p.w=setTimeout(()=>{if(P.has(e.pointerId)&&!p.done)this.t.slide=true},110);e.preventDefault()});
    el.addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p)return;if(p.steering){const w=Math.min(110,innerWidth*.17);this.t.st=clamp((e.clientX-p.x)/w,-1,1);if(e.clientX-p.x>w*1.25)p.x=e.clientX-w*1.25;if(p.x-e.clientX>w*1.25)p.x=e.clientX+w*1.25}else if(!p.done&&p.y-e.clientY>30){p.done=1;this.t.slide=false;this.hop=.14}else if(!p.done&&e.clientY-p.y>40){p.done=1;this.t.brake=true;this.t.slide=false}});
    const release=e=>{
      const p=P.get(e.pointerId);
      if(!p)return;
      P.delete(e.pointerId);
      if(p.steering){this.t.st=0;return}
      clearTimeout(p.w);
      // 브라우저가 터치를 취소하거나 캡처를 잃은 경우는 탭이 아니다.
      if(e.type==='pointerup'&&!p.done&&!this.t.slide)this.hop=.14;
      this.t.slide=false;
      this.t.brake=false;
    };
    for(const type of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(type,release);
    el.addEventListener('contextmenu',e=>e.preventDefault());if(matchMedia('(any-pointer:coarse)').matches||navigator.maxTouchPoints>0){document.body.classList.add('tap');this.touch=true}}
  down(key){return this.k.has(key)||this.padKeys.has(key)}
  // 한 걸음마다 읽는다. 웅크리기는 크게 꺾지 않는 동안 저절로 된다
  gamepads(){
    try{return navigator.getGamepads?.()||[]}
    catch(e){if(e.name==='SecurityError')return [];throw e}
  }
  // The simulation stops on pause and drives itself on the title screen.
  pollStart(active){
    const held=this.gamepads().some(g=>g?.mapping==='standard'&&g.buttons[9]?.pressed);
    if(active&&held&&!this.gs)this.on('padStart');
    this.gs=held;
  }
  read(dt=.016){const t=this.t;let st=Number(this.down('r'))-Number(this.down('l')),rush=this.down('u'),brake=this.down('d'),slide=this.down('s'),jump=this.down('j');if(!st&&t.st)st=t.st;slide=slide||t.slide;brake=brake||t.brake;if(this.hop>0){this.hop-=dt;jump=true}if(this.fire>0){this.fire-=dt;rush=true}
    for(const g of this.gamepads()){
      if(!g)continue;
      const b=i=>!!g.buttons[i]?.pressed, x=g.axes[0]??0;
      if(g.mapping==='standard'){
        if(!st)st=Number(b(15))-Number(b(14));
        if(b(12))rush=true;
        if(b(13))brake=true;
      }
      if(Math.abs(x)>.14&&!st)st=Math.sign(x)*(Math.abs(x)-.14)/.86;
      if(b(7)||b(2))rush=true;
      if(b(6)||g.axes[1]>.6)brake=true;
      if(b(1)||b(5))slide=true;
      if(b(0))jump=true;
    }
    return{steer:st,tuck:!brake&&!slide&&Math.abs(st)<.35,brake,slide,jump,rush}}
}
