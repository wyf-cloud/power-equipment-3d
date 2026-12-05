const {chromium}=require('playwright-core'), fs=require('node:fs'), p=require('node:path'), http=require('node:http'), cp=require('node:child_process'), assert=require('node:assert/strict');
const root=p.resolve(__dirname,'..'), out=p.join(root,'有声样片'), cache=p.join(root,'制作缓存','样片帧');fs.mkdirSync(out,{recursive:true});fs.mkdirSync(cache,{recursive:true});
const server=http.createServer((q,r)=>{let a=new URL(q.url,'http://localhost').pathname;if(a==='/')a='/index.html';if(!/^\/(index\.html|(?:GLB|PRINCIPLE|VOICE)\/[\w-]+\.(?:mp3|glb))$/.test(a)){r.writeHead(404).end();return;}const f=p.join(root,'web',a);if(!fs.existsSync(f)){r.writeHead(404).end();return;}r.writeHead(200,{'Content-Type':a.endsWith('.html')?'text/html; charset=utf-8':'application/octet-stream','Content-Length':fs.statSync(f).size});fs.createReadStream(f).pipe(r);});
(async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r)); const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--use-angle=d3d11']});let frames=[],errors=[];
try {const pg=await b.newPage({viewport:{width:1280,height:720},deviceScaleFactor:1});pg.setDefaultTimeout(45000);pg.on('pageerror',e=>errors.push(e.message)); await pg.goto(`http://127.0.0.1:${server.address().port}/?verify=1`,{waitUntil:'domcontentloaded'});
 const ready=k=>pg.waitForFunction(k=>window.transformerVerification?.state().model===k&&document.querySelector('#loading').hidden&&!document.querySelector('#principle-toggle').disabled,k);
 await ready('dry'); await pg.locator('[data-model-choice="kyn28"]').click();await ready('kyn28');
 await pg.addStyleTag({content:`.stage.capture {position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;min-height:0!important;aspect-ratio:auto!important;border:0!important;border-radius:0!important;z-index:100000!important} .capture .principle-actions,.capture [data-state=finished] .principle-replay{display:none!important}.capture .principle-credits{margin-left:auto}.capture .principle-edition{letter-spacing:.1em}.capture .principle-pin{font-size:13px}`} );
 await pg.evaluate(()=>{document.querySelector('.stage').classList.add('capture');document.querySelector('.principle-edition').textContent='KYN28-12 高压开关柜';});
 const cdp=await pg.context().newCDPSession(pg);cdp.on('Page.screencastFrame',x=>{cdp.send('Page.screencastFrameAck',{sessionId:x.sessionId}).catch(()=>{});if(x.metadata.timestamp!==undefined)frames.push([x.metadata.timestamp,Buffer.from(x.data,'base64')]);});
 await cdp.send('Page.startScreencast',{format:'jpeg',quality:88,maxWidth:1280,maxHeight:720,everyNthFrame:1});
 await pg.locator('#principle-toggle').click();
 const trace=await pg.evaluate(()=>new Promise((resolve,reject)=>{
  const started=performance.now();let z=null, prev=null, rows=[];
  function watch(){const q=principleVerification.state(), now=performance.timeOrigin+performance.now();
   if(performance.now()-started>65000){reject(Error('playback deadline'));return;}
   if(q.phase==='playing'&&q.audioActive&&q.audioClock>=0){if(z===null)z=now/1000-q.audioClock;if(prev!==q.title){prev=q.title;rows.push({title:q.title,t:q.t,audio:q.audioClock});}}
   if(q.phase==='finished'){resolve({zero:z,t:q.t,chapters:rows,ended:now/1000});return;}requestAnimationFrame(watch);
  }watch();}));
 assert.deepEqual(errors,[]);assert.equal(trace.t,43);assert.equal(trace.chapters.length,5);assert(trace.zero!==null&&trace.ended-trace.zero<44);
 await pg.waitForTimeout(270);await cdp.send('Page.stopScreencast');
 const first=frames.filter(([t])=>t>=trace.zero).at(0);assert(first&&first[0]-trace.zero<.6);const chosen=frames.filter(([t])=>t>=first[0]&&t<=trace.zero+43.15);assert(chosen.length>600,chosen.length);
 const stash=[];for(let i=0;i<chosen.length;i++){const path=`f${String(i).padStart(5,'0')}.jpg`;fs.writeFileSync(p.join(cache,path),chosen[i][1]);const here=(i===0?trace.zero:chosen[i][0]),end=i+1<chosen.length?chosen[i+1][0]:trace.zero+43.28;stash.push(`file '${path}'`,`duration ${Math.max(.001,end-here).toFixed(6)}`);if(i+1===chosen.length)stash.push(`file '${path}'`);}
 fs.writeFileSync(p.join(cache,'frames.ffconcat'),'ffconcat version 1.0\n'+stash.join('\n')+'\n');
 const mp4=p.join(out,'KYN28-12 工作原理 · 有声样片.mp4'); const ff=cp.spawnSync('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i','frames.ffconcat','-i',p.join(root,'web','VOICE','kyn28.mp3'),'-vf','fps=30,format=yuv420p','-c:v','libx264','-crf','18','-preset','fast','-c:a','aac','-b:a','128k','-t','43','-movflags','+faststart',mp4],{cwd:cache,encoding:'utf8'});if(ff.status!==0)throw Error(ff.stderr||String(ff.error));
 const data=JSON.parse(cp.execFileSync('ffprobe',['-v','error','-show_streams','-show_format','-of','json',mp4],{encoding:'utf8'}));assert.equal(data.streams.length,2);assert.equal(data.streams[0].width,1280);assert.equal(data.streams[0].height,720);assert.equal(data.streams[1].codec_name,'aac');assert(Math.abs(+data.format.duration-43)<.1);
 fs.writeFileSync(p.join(root,'验收','KYN完整实时播放.json'),JSON.stringify({key:'kyn28',duration:trace.t,wallTime:trace.ended-trace.zero,frameCount:chosen.length,chapters:trace.chapters,preview:{width:1280,height:720,video:'H.264',audio:'AAC',seconds:Number(data.format.duration)},errors},null,2));console.log('PREVIEW_OK',mp4,chosen.length,JSON.stringify(trace.chapters));
 } finally {await b.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1});
