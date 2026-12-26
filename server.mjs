import http from 'node:http';
import fs from 'node:fs/promises';
const root=new URL('./',import.meta.url), port=Number(process.env.PORT||4173);
const files=new Map([['index.html','text/html'],['style.css','text/css'],['assets/rainline-hero.jpg','image/jpeg'],['assets/rainline-loop.webp','image/webp'],['sw.js','text/javascript'],['src/app.mjs','text/javascript'],['src/core.mjs','text/javascript'],['src/i18n.mjs','text/javascript'],['assets/night-shift.svg','image/svg+xml'],['assets/icons.svg','image/svg+xml'],['assets/favicon.svg','image/svg+xml']]);
if (!Number.isInteger(port)||port<1||port>65535) throw new Error('PORT must be 1..65535');
http.createServer(async(req,res)=>{
  let path;try{path=new URL(req.url,'http://127.0.0.1/').pathname.slice(1)||'index.html';}catch{res.writeHead(400).end();return;}
  if (!['GET','HEAD'].includes(req.method)){res.writeHead(405,{'Allow':'GET, HEAD'}).end();return;}
  if (!files.has(path)){res.writeHead(404).end('Not found');return;}
  try{const data=await fs.readFile(new URL(path,root));res.writeHead(200,{'Content-Type':files.get(path)+'; charset=utf-8','Content-Length':data.length,'X-Content-Type-Options':'nosniff','Cache-Control':'no-cache'});res.end(req.method==='HEAD'?undefined:data);}catch{res.writeHead(500).end();}
}).listen(port,'127.0.0.1',()=>console.log('ClipForge Studio → http://127.0.0.1:'+port));
