// 개발용 서버. 게임 폴더를 그대로 내보내고, 게임이 만든 파일(하늘 그림 등)을 POST /save?to=... 로 받아 assets 안에 저장한다
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import {fileURLToPath} from 'node:url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),PORT=+process.env.PORT||5178,SHOT=process.env.SHOT||path.join(os.tmpdir(),'runboard-seoul','shots');
const T={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',mjs:'text/javascript; charset=utf-8',json:'application/json',css:'text/css',png:'image/png',jpg:'image/jpeg',webp:'image/webp',md:'text/plain; charset=utf-8'};
http.createServer((q,r)=>{const u=new URL(q.url,'http://x'),p=decodeURIComponent(u.pathname);
  if(q.method==='POST'&&p==='/save'){const to=u.searchParams.get('to')||'',base=to.startsWith('assets/')?ROOT:SHOT,f=path.resolve(base,to);if(!f.startsWith(path.resolve(base))){r.writeHead(400);return r.end()}
    const parts=[];q.on('data',d=>parts.push(d));q.on('end',()=>{fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,Buffer.concat(parts));r.writeHead(200);r.end('ok '+f)});return}
  let f=path.join(ROOT,p==='/'?'index.html':p);if(!f.startsWith(ROOT)){r.writeHead(403);return r.end()}
  fs.stat(f,(e,s)=>{if(e||!s.isFile()){r.writeHead(404);return r.end('없음 '+p)}
    r.writeHead(200,{'Content-Type':T[path.extname(f).slice(1)]||'application/octet-stream','Content-Length':s.size,'Cache-Control':'no-store'});fs.createReadStream(f).pipe(r)})
}).listen(PORT,()=>console.log('http://localhost:'+PORT));
