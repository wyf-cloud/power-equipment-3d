const {chromium}=require('playwright-core');
const assert=require('node:assert/strict'),fs=require('node:fs'),p=require('node:path'),http=require('node:http'),{pathToFileURL}=require('node:url');
const out=p.resolve(__dirname,'..'), audit=p.join(out,'验收'), shots=p.join(audit,'截图');fs.mkdirSync(shots,{recursive:true});
const manifest=JSON.parse(fs.readFileSync(p.join(__dirname,'manifest.generated.js'),'utf8').split('\n')[0].trim().replace('export const products=','').slice(0,-1));
const server=http.createServer((req,res)=>{const route=new URL(req.url,'http://localhost').pathname;if(route==='/'||/^\/(?:GLB|PRINCIPLE|VOICE)\/[\w-]+\.(?:glb|mp3)$/.test(route)){const f=p.join(out,'web',route==='/'?'index.html':route);if(fs.existsSync(f)){res.writeHead(200,{'Content-Type':route==='/'?'text/html; charset=UTF-8':route.endsWith('.mp3')?'audio/mpeg':'model/gltf-binary','Content-Length':fs.statSync(f).size});fs.createReadStream(f).pipe(res);return;}}res.writeHead(404);res.end();});
const SW='#principle-toggle', L='#principle-layer', note='.principle-note';
const rows=[], regressions=[], errors=[];const json=p.join(audit,'网页自动验收.json');
const persist=browser=>fs.writeFileSync(json,JSON.stringify({browser,rows,regressions,errors},null,2));
const frames=Object.fromEntries(Object.entries(manifest).map(([k,s])=>[k,s.beats.map((b,i)=>b.t+(i===0?3.5:4.3)).concat(k==='dry'?[s.beats[2].t+1.19,s.beats[2].t+3.29,s.beats[3].t+1.20]:k==='kyn28'?[s.beats[2].t+.60,s.beats[4].t+1.32]:[])]));
async function circuit(page,k,s){
 const b=s.beats.map(x=>x.t), probe=async(t,prefix)=>page.evaluate(([at,id])=>{principleVerification.seek(at);return principleVerification.probe(id);},[t,prefix]);
 const live=nodes=>nodes.filter(x=>x.scale>.50);const distinct=nodes=>nodes.map(x=>x.name);
 if(k==='dry'||k==='oil'){
  const begin=(k==='dry'?b[2]+.13:b[1]+1.45), all=await probe(begin+1.05,'磁通｜'), opp=await probe(begin+3.15,'磁通｜');
  assert.equal(all.length,28);assert.equal(opp.length,28);
  const a=distinct(all.filter(x=>x.scale>.30)),v=distinct(opp.filter(x=>x.scale>.30));assert(a.length>=8&&v.length>=8&&a.every(x=>!v.includes(x)),k+' signed flux reversal');
  if(k==='dry'){assert.equal(live(await probe(b[3]+1,'信号｜负载引出')).length,0);assert.equal(live(await probe(b[3]+4.3,'信号｜负载引出')).length,3);assert.equal(live(await probe(b[3]+1,'信号｜感应电压')).length,1);}
  else{const nodes=await probe(b[4]+1,'油流｜');assert.equal(nodes.length,10);assert.equal(live(nodes).length,10);}
 }
 if(k==='kyn28'){
  const p='信号｜A 固定侧至主母排';assert.equal(live(await probe(b[2]+.60,p)).length,0);
  assert.equal(live(await probe(b[2]+3,p)).length,1);assert.equal(live(await probe(b[4]+1.32,p)).length,0);
  const moving='B 真空灭弧室｜动触桥';const a=await probe(b[2]+.60,moving),v=await probe(b[2]+3,moving),c=await probe(b[4]+1.40,moving);
  assert(Math.abs(v[0].position[1]-a[0].position[1]-.112)<.005&&Math.abs(a[0].position[1]-c[0].position[1])<.005);
 }
 if(k==='blokset'||k==='mns'){
  const p='信号｜A 端子至负载线缆';assert.equal(live(await probe(b[2]+.48,p)).length,0);assert.equal(live(await probe(s.length-.25,p)).length,1);
  if(k==='blokset'){const a=(await probe(b[3]+1,'电机｜转子慢放')).length;assert.equal(a,1);}
 }
 if(k==='mdmax'){
  assert.equal(live(await probe(b[2]+3.1,'信号｜A F08 出线至负载')).length,1);assert.equal(live(await probe(b[2]+3.1,'信号｜A 补偿投切至电容')).length,0);assert.equal(live(await probe(b[3]+3.1,'信号｜A 补偿投切至电容')).length,1);
 }
 if(k==='substation'){
  {const q=live(await probe(b[2]+1,'信号｜出线 '));assert.equal(q.length,0,JSON.stringify(q));}assert.equal(live(await probe(b[3]+3.1,'信号｜出线 ')).length,12);
 }
 if(k.startsWith('dc-')){
  assert.equal(live(await probe(b[1]+3.1,'信号｜DC')).length,0);
  const a=await probe(b[4]+1,'信号｜模块');assert.equal(live(a).filter(n=>n.name.includes('转换状态')).length,s.modules.length);
  for(const gun of ['A','B']){
   const prefix=`信号｜${gun} 路 DC`;
   const check=async(t,want)=>{const names=distinct(live(await probe(t,prefix)));for(const [fragment,count] of Object.entries(want))assert.equal(names.filter(n=>n.includes(fragment)).length,count,`${k} ${gun} ${t} ${fragment}: ${names}`);assert.equal(names.length,Object.values(want).reduce((a,b)=>a+b,0));};
   await check(b[3]+.5,{'汇流分接':2,'输出保护 已闭合':0,'电缆与枪体导体':0});
   await check(b[3]+1.38,{'汇流分接':2,'输出保护 已闭合':gun==='A'?2:0,'电缆与枪体导体':gun==='A'?2:0});
   await check(b[3]+3.1,{'汇流分接':2,'输出保护 已闭合':2,'电缆与枪体导体':2});
  }
 }
}

const choose=k=>k==='dc-charger-180'?'[data-dc-variant="dc-charger-180"]':`[data-model-choice="${k==='dc-charger-120'?'dc-charger':k}"]`;
async function ready(page,k){await page.waitForFunction(key=>window.transformerVerification?.state().model===key&&document.querySelector('#loading').hidden&&!document.querySelector('#principle-toggle').disabled,k);}
const state=pg=>pg.evaluate(()=>principleVerification.state());
const oldState=pg=>pg.evaluate(()=>{const q=transformerVerification.state(), e=transformerVerification.explore();return {values:q.values,camera:q.camera,nodes:q.nodes,preset:q.preset,explore:e?{phase:e.phase,door:e.door,drawer:e.drawer,desired:e.desired,angles:e.angles}:null,parts:document.querySelector('#show-parts').getAttribute('aria-checked')};});
async function activate(pg){assert.equal(await pg.locator(SW).getAttribute('aria-checked'),'false');await pg.locator(SW).click();await pg.waitForFunction(()=>{const s=principleVerification.state();return s.phase==='playing'&&s.t>.27&&s.primitives>500;});}
async function select(pg,k){await pg.locator(choose(k)).click();await ready(pg,k);}
async function capture(pg,mode,k,t){const stage=pg.locator('.stage');await stage.scrollIntoViewIfNeeded();const b=await stage.boundingBox();const c=await pg.context().newCDPSession(pg);try{const m=await c.send('Page.getLayoutMetrics');const {data}=await c.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:b.x+m.cssVisualViewport.pageX,y:b.y+m.cssVisualViewport.pageY,width:b.width,height:b.height,scale:1}});fs.writeFileSync(p.join(shots,`${mode}-${k}-${t}.png`),Buffer.from(data,'base64'));}finally{await c.detach();}}
(async()=>{await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const local=`http://127.0.0.1:${server.address().port}/`;const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:process.env.PRINCIPLE_HARDWARE==='1'?['--use-angle=d3d11']:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});const ver=browser.version();try{
  for(const mode of (process.argv.slice(2).length?process.argv.slice(2):['desktop','mobile','offline'])){
    const offline=mode==='offline',mobile=mode==='mobile',origin=offline?pathToFileURL(p.join(out,'配电设备3D展示_原理复检_离线版.html')).href:local;
    const context=await browser.newContext({offline,isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,viewport:mobile?{width:390,height:844}:{width:1390,height:860},reducedMotion:'reduce'});
    const pg=await context.newPage(),requests=[];pg.setDefaultTimeout(28000);pg.on('pageerror',e=>errors.push(`${mode}: ${e.message}`));pg.on('request',r=>requests.push(r.url()));
    await pg.goto(origin+'?verify=1',{timeout:65000,waitUntil:'domcontentloaded'});await ready(pg,'dry');
    for(const [k,s] of Object.entries(manifest)){
      if(k!=='dry')await select(pg,k);
      await pg.locator(SW).scrollIntoViewIfNeeded();
      const test={mode,key:k,defaultOff:await pg.locator(L).isHidden(),phaseTitles:[],errors:[]};assert(test.defaultOff);assert(!requests.some(x=>x.includes(`/PRINCIPLE/${k}.glb`)||x.includes(`/VOICE/${k}.mp3`)),`${k} fetched before toggle`);
      const before=await oldState(pg);await activate(pg);const initial=await state(pg);test.autoplay=initial.t;test.voiceLoaded=initial.audioLoaded;test.audioActive=initial.audioActive;assert(initial.audioLoaded&&initial.audioActive&&Math.abs(initial.t-initial.audioClock)<1.25,JSON.stringify(initial));
      if(k==='dry'){const pause=pg.locator('.principle-pause');await pause.click();const hold=await state(pg);assert.equal(hold.phase,'paused');assert(!hold.audioActive);await pg.waitForTimeout(330);assert.equal((await state(pg)).t,hold.t);await pause.click();await pg.waitForFunction(t=>principleVerification.state().t>t+.2,hold.t);const voice=pg.locator('.principle-voice');await voice.click();assert.equal((await state(pg)).voiceOn,false);await voice.click();assert.equal((await state(pg)).voiceOn,true);regressions.push(`${mode}: 暂停冻结音画、继续恢复、配音开关`);}
      for(const b of s.beats){await pg.evaluate(t=>principleVerification.seek(t),b.t+.3);assert.equal((await state(pg)).title,b.title);test.phaseTitles.push(b.title);}
      await circuit(pg,k,s);test.circuitStates=true;
      if(!offline){for(const t of mobile?[k==='dry'?frames[k][2]:frames[k][4]]:frames[k]){await pg.evaluate(t=>principleVerification.seek(t),t);if(t===frames[k][4])assert.equal(await pg.evaluate(()=>principleVerification.labels()),s.beats[4].tags.length,k+' endshot labels');await capture(pg,mode,k,t);}}
      await pg.evaluate(t=>principleVerification.seek(t),s.length);assert.equal((await state(pg)).phase,'finished');await pg.locator(`${L} .principle-replay`).click();await pg.waitForFunction(()=>{const s=principleVerification.state();return s.phase==='playing'&&s.t>.18&&s.t<3});test.replay=true;
      await pg.locator(SW).click();assert.equal((await state(pg)).phase,'off');assert.deepEqual(await oldState(pg),before);test.restored=true;
      const key2=k==='dc-charger-180'?'dc-charger-120':'dry';
      if(k==='oil'||k==='dc-charger-180'){await activate(pg);if(k==='dc-charger-180'){await pg.locator('[data-dc-variant="dc-charger-120"]').click();await ready(pg,key2);}else await select(pg,key2);assert.equal((await state(pg)).phase,'off');test.switchWhilePlaying=true;}
      assert(requests.every(x=>!/^https?:/.test(x)||(!offline&&x.startsWith(local))),`external request: ${requests}`);test.networkRequests=requests.filter(x=>/^https?:/.test(x)).length;
      rows.push(test);persist(ver);console.log('PASS',mode,k);
    }
    if(!offline&&Object.keys(manifest).length===9){
      await select(pg,'dry');let abort=true;
      const rule='**/PRINCIPLE/dry.glb*';const fail=route=>abort?route.abort('failed'):route.continue();await pg.route(rule,fail);
      const before=await oldState(pg);await pg.locator(SW).click();await pg.locator(note).getByText(/载入失败/).waitFor();assert.equal((await state(pg)).phase,'off');assert.deepEqual(await oldState(pg),before);
      abort=false;await activate(pg);await pg.locator(SW).click();await pg.unroute(rule,fail);regressions.push(`${mode}: 资源请求失败、展示状态保留、再次开启成功`);
      let pendingResolve;const pending=new Promise(resolve=>pendingResolve=resolve);const delay=async route=>{await pending;await route.continue().catch(()=>{});};await pg.route(rule,delay);await pg.locator(SW).click();await pg.waitForFunction(()=>principleVerification.state().phase==='loading');await select(pg,'kyn28');pendingResolve();await pg.unroute(rule,delay);await pg.waitForTimeout(220);assert.equal((await state(pg)).phase,'off');regressions.push(`${mode}: 载入期间换机型后，过期加载未覆盖新机型`);
      await select(pg,'dry');await pg.evaluate(()=>transformerVerification.setValues([48,57,89,65,81]));await pg.locator('#show-parts').click();await pg.locator('[data-view="side"]').click();await pg.waitForTimeout(350);const expanded=await oldState(pg);assert(expanded.values.includes(48));assert.equal(expanded.parts,'true');await activate(pg);await pg.keyboard.press('Escape');assert.equal((await state(pg)).phase,'off');assert.deepEqual(await oldState(pg),expanded);regressions.push(`${mode}: 爆炸展开值、侧面视角、部件名称开关恢复；Escape 有效`);
      await pg.locator('#spin').click();assert.equal(await pg.locator('#spin').getAttribute('data-playing'),'true');await activate(pg);assert.equal(await pg.locator('#spin').getAttribute('data-playing'),'false');await pg.locator(SW).click();assert.equal(await pg.locator('#spin').getAttribute('data-playing'),'true');await pg.locator('#spin').click();regressions.push(`${mode}: 自动旋转暂停、恢复`);
      for(const [k,d] of Object.entries({blokset:'bs_drawer_08',mns:'mns_drawer_09',mdmax:'mdmax_feeder_08'})){
        await select(pg,k);await pg.locator('#explore-mode').click();await pg.locator(`#drawer-list [data-id="${d}"]`).click();await pg.waitForFunction(id=>{const e=transformerVerification.explore();return e?.phase==='detail'&&e.drawer===id},d);
        const detail=await oldState(pg);await activate(pg);await pg.locator(SW).click();assert.deepEqual(await oldState(pg),detail);
        await activate(pg);await select(pg,'dry');assert.equal((await state(pg)).phase,'off');regressions.push(`${mode}: ${d} 抽屉探索恢复、演示中可直接换机型`);
      }
    }
    await context.close();persist(ver);
  }
  assert.deepEqual(errors,[]);console.log('VERIFIED',rows.length,regressions.length);
 }finally{await browser.close();server.close();persist(ver);}})().catch(e=>{console.error(e);process.exitCode=1});

