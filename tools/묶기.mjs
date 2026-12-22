// 게임을 파일 하나로 묶는다: node tools/묶기.mjs → 런보드 서울.html (두 번 눌러 열면 바로 된다)
// 글자체만 인터넷에서 받아 온다. 연결이 없으면 컴퓨터에 있는 글자체로 나온다
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {execFileSync} from 'node:child_process';
const G=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),ES=[process.env.ESBUILD,path.join(G,'node_modules/.bin/esbuild'),path.join(G,'../.check/node_modules/.bin/esbuild'),'esbuild'].find(p=>p&&(p==='esbuild'||fs.existsSync(p)));
const js=execFileSync(ES,[path.join(G,'src/main.js'),'--bundle','--format=esm','--minify-syntax','--charset=utf8','--legal-comments=inline','--log-level=warning'],{maxBuffer:1<<28}).toString().replace(/<\/script/gi,'<\\/script').replace(/<!--/g,'<\\!--');
let h=fs.readFileSync(path.join(G,'index.html'),'utf8');const css=fs.readFileSync(path.join(G,'src/style.css'),'utf8');
const files=['tex','mesh'].flatMap(d=>fs.readdirSync(path.join(G,'assets',d)).filter(f=>/\.(webp|jpg|png|json)$/.test(f)).map(f=>`assets/${d}/${f}`));
const put=(a,b)=>{if(!h.includes(a))throw new Error('index.html 에서 찾지 못함: '+a);h=h.replace(a,()=>b)};
put('<link rel="stylesheet" href="src/style.css">',`<style>\n${css}</style>`);
put('<script type="module" src="src/main.js"></script>',files.map(f=>`<script type="text/plain" id="${f}">${fs.readFileSync(path.join(G,f)).toString('base64')}</script>`).join('\n')+`\n<script type="module">\n${js}</script>`);
const out=path.join(G,'런보드 서울.html');fs.writeFileSync(out,h);console.log(path.basename(out),(fs.statSync(out).size/1e6).toFixed(1)+' MB, 자산',files.length,'개');
