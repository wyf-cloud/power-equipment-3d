const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const p = require('node:path');
const http = require('node:http');
const {pathToFileURL} = require('node:url');
const out = p.resolve(__dirname, '..');
const audit = p.join(out, '验收');
const offlineFile = p.join(out, '配电设备3D展示_原理复检_离线版.html');
const keys = ['dry','oil','kyn28','blokset','mns','mdmax','substation','dc-charger-120','dc-charger-180'];
const screen = '#fullscreen-toggle', demo = '#principle-toggle', stage = '#viewer-stage';
const server = http.createServer((req, res) => {
  const route = new URL(req.url, 'http://localhost').pathname;
  if (route === '/' || /^\/(?:GLB|PRINCIPLE|VOICE)\/[\w-]+\.(?:glb|mp3)$/.test(route)) {
    const f = p.join(out, 'web', route === '/' ? 'index.html' : route);
    if (fs.existsSync(f)) {
      res.writeHead(200, {'Content-Type': route === '/' ? 'text/html; charset=UTF-8' : route.endsWith('.mp3') ? 'audio/mpeg' : 'model/gltf-binary', 'Content-Length': fs.statSync(f).size});
      fs.createReadStream(f).pipe(res); return;
    }
  }
  res.writeHead(404); res.end();
});
const resumeSpecial = process.argv.includes('--resume-special');
const allVariants = ['desktop','compact','offline'];
const partial = Boolean(process.env.FULLSCREEN_VARIANTS || process.env.FULLSCREEN_MODELS);
assert(!resumeSpecial || !partial, 'Choose either a filtered run or --resume-special');
const variants = resumeSpecial ? [] : process.env.FULLSCREEN_VARIANTS?.split(',') ?? allVariants;
const models = process.env.FULLSCREEN_MODELS?.split(',') ?? keys;
const reportFile = p.join(audit, partial ? '全屏调试.json' : '全屏验收.json');
const report = resumeSpecial ? JSON.parse(fs.readFileSync(reportFile, 'utf8')) : {browser: '', rows: [], regressions: [], offlineHttpRequests: null, errors: []};
if (resumeSpecial) {
  assert.deepEqual(report.rows.map(({variant, model}) => `${variant}/${model}`).sort(), allVariants.flatMap(v => keys.map(k => `${v}/${k}`)).sort());
  assert(report.rows.every(r => r.escape && r.switch && r.continuousVoice && r.originalPanel && r.adjustmentControls));
  assert.equal(report.offlineHttpRequests, 0);
  assert.deepEqual(report.errors, []);
  report.regressions = [];
}
const persist = () => fs.writeFileSync(reportFile, JSON.stringify(report, null, 2));
const reading = pg => pg.evaluate(() => principleVerification.state());
const waitMode = (pg, mode) => pg.waitForFunction(mode => {
  const s = document.querySelector('#workbench'), b = document.querySelector('#fullscreen-toggle');
  return (s.dataset.fullscreen ?? '') === mode && b.getAttribute('aria-checked') === (mode ? 'true' : 'false') && !b.hasAttribute('aria-busy');
}, mode);
function checkClock(before, after) {
  assert.equal(after.id, before.id);
  assert(after.phase === 'playing' && after.audioActive && after.voiceOn);
  assert(after.t >= before.t - .01 && Math.abs(after.t - after.audioClock) < 1.25, JSON.stringify({before, after}));
}
async function checkSize(pg, mode, animated) {
  return pg.evaluate(({mode, animated}) => {
    const s = document.querySelector('#viewer-stage'), wb = document.querySelector('#workbench');
    const {left:x, top:y, width:w, height:h} = s.getBoundingClientRect();
    const outer = wb.getBoundingClientRect(), panel = document.querySelector('.controls');
    const box = q => document.querySelector(q).getBoundingClientRect();
    const b = box('#fullscreen-toggle'), c = box('#principle-toggle'), t = box('.principle-meta');
    const inside = r => r.left >= x-1 && r.right <= x+w+1 && r.top >= y-1 && r.bottom <= y+h+1;
    const overlaps = (a,b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
    const canvas = document.querySelector(animated ? '.principle-art canvas' : '#viewport canvas');
    const cb = canvas.getBoundingClientRect();
    const dock = animated ? box('.principle-dock') : null;
    const p = panel.getBoundingClientRect(), title = box('#panel-title'), stage = s.getBoundingClientRect();
    const note = box('.fullscreen-panel-note button');
    return {
      dimensions: [outer.width,outer.height],
      fills: Math.abs(outer.left)<1 && Math.abs(outer.top)<1 && Math.abs(outer.width-innerWidth)<=1 && Math.abs(outer.height-innerHeight)<=1,
      panel: !panel.inert && wb.contains(panel) && title.height > 0 && p.width>0 && p.height>0 && p.left >= -1 && p.right <= innerWidth+1 && p.top >= -1 && p.bottom <= innerHeight+1 && !overlaps(p,stage),
      adjustments: animated ? note.height > 0 && document.querySelector('.master').inert : !document.querySelector('.master').inert,
      native: document.fullscreenElement===wb,
      buttons: inside(b) && inside(c) && !overlaps(b,c) && (!animated || (!overlaps(b,t) && !overlaps(c,t))),
      hit: !!document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)?.closest('#fullscreen-toggle'),
      art: inside(cb) && Math.abs(cb.width-w)<=1 && canvas.width>=Math.floor(cb.width) && canvas.height>=Math.floor(cb.height) && (!dock || (inside(dock) && cb.bottom <= dock.top+2)),
      sizes: [w,h,cb.width,cb.height,canvas.width,canvas.height],
      outsideLocked: mode!=='window' || (document.querySelector('.masthead').inert && document.querySelector('#product-specs').inert)
    };
  }, {mode, animated});
}
// Wait for both Three.js ResizeObservers to repaint at the committed size.
const afterPaint = pg => pg.evaluate(() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
async function assertLayout(pg, mode, animated) {
  await afterPaint(pg);
  const layout = await checkSize(pg, mode, animated);
  assert.equal(layout.native, mode === 'native');
  assert(layout.fills && layout.buttons && layout.hit && layout.art && layout.panel && layout.adjustments && layout.outsideLocked, JSON.stringify(layout));
  return layout.dimensions;
}
async function inPageLayout(pg) {
  await afterPaint(pg);
  const result = await pg.evaluate(() => {
    const s = document.querySelector('#viewer-stage'), side = document.querySelector('.controls');
    const r = s.getBoundingClientRect(), w = document.querySelector('#workbench').getBoundingClientRect();
    const css = getComputedStyle(s);
    return {
      sameStage: s === beforeFull.stage,
      sameCanvas: document.querySelector('#viewport canvas') === beforeFull.canvas,
      position: css.position,
      sideLocked: side.inert || document.querySelector('.masthead').inert || document.querySelector('#product-specs').inert,
      samePanel: side === beforeFull.panel && document.querySelector('#total') === beforeFull.total,
      w: r.width, h: r.height,
      x: r.left - w.left, y: r.top - w.top,
      viewportWidth: document.documentElement.clientWidth,
      windowModeClass: document.documentElement.classList.contains('viewer-window-fullscreen')
    };
  });
  assert(result.sameStage && result.sameCanvas && result.samePanel && result.position === 'relative' && !result.sideLocked && !result.windowModeClass && result.x >= 0 && result.x <= 2 && result.y >= 0 && result.y <= 2 && result.w > 0 && result.h > 0, JSON.stringify(result));
  return result;
}
function checkRestored(before, after, label) {
  for (const k of ['w','h','x','y','viewportWidth']) assert(Math.abs(before[k]-after[k]) <= 1, `${label}: ${k}; ${JSON.stringify({before, after})}`);
}
(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const local = `http://127.0.0.1:${server.address().port}/`;
  const browser = await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  try {
    if (resumeSpecial) assert.equal(browser.version(), report.browser);
    report.browser = browser.version();
    for (const variant of variants) {
      const offline = variant === 'offline', compact = variant === 'compact';
      const expected = compact ? 'window' : 'native';
      const ctx = await browser.newContext({offline, viewport: compact?{width:320,height:720}:{width:1390,height:860}, isMobile:compact, hasTouch:compact, deviceScaleFactor:1});
      if (compact) await ctx.addInitScript(() => {Object.defineProperty(Document.prototype,'fullscreenEnabled',{get:()=>false});});
      const pg = await ctx.newPage(); pg.setDefaultTimeout(25000);
      pg.on('pageerror', e => report.errors.push(`${variant}: ${e.message}`));
      const requests = []; pg.on('request', req => requests.push(req.url()));
      await pg.goto((offline ? pathToFileURL(offlineFile).href : local)+'?verify=1',{waitUntil:'domcontentloaded',timeout:65000});
      for (const k of models) {
        if (k !== 'dry') await pg.locator(k === 'dc-charger-180' ? '[data-dc-variant="dc-charger-180"]' : `[data-model-choice="${k==='dc-charger-120'?'dc-charger':k}"]`).click();
        await pg.waitForFunction(k => window.transformerVerification?.state().model === k && document.querySelector('#loading').hidden && !document.querySelector('#principle-toggle').disabled, k);
        await pg.locator(screen).scrollIntoViewIfNeeded();
        assert.equal(await pg.locator(screen).getAttribute('aria-checked'),'false');
        assert.equal((await reading(pg)).phase,'off');
        await pg.evaluate(() => {window.beforeFull={stage:document.querySelector('#viewer-stage'), canvas:document.querySelector('#viewport canvas'), panel:document.querySelector('.controls'), total:document.querySelector('#total')};});
        const normalModel = await inPageLayout(pg);
        await pg.locator(screen).click(); await waitMode(pg,expected);
        const dimensions = await assertLayout(pg,expected,false);
        if (k === 'dry' && !partial) await pg.screenshot({path:p.join(audit, `全屏展开设置-${variant}.png`)});
        const beforeSettings = await pg.evaluate(()=>transformerVerification.state().values);
        await pg.locator('#assemble').click();
        await pg.waitForFunction(()=>transformerVerification.state().values[0] === 0);
        await pg.locator('#explode').click();
        await pg.waitForFunction(()=>transformerVerification.state().values[0] === 100);
        await pg.locator('#total').focus(); await pg.keyboard.press('ArrowLeft');
        await pg.waitForFunction(()=>transformerVerification.state().values[0] === 99);
        await pg.locator('#upper').focus(); await pg.keyboard.press('Home');
        await pg.waitForFunction(()=>transformerVerification.state().values[1] === 0);
        if(compact) assert(await pg.locator('.controls').evaluate(p=>p.scrollTop>0), 'small-screen panel must scroll to the group sliders');
        await pg.locator('#reset-groups').click();
        await pg.waitForFunction(()=>transformerVerification.state().values[1] === 100);
        await pg.locator(demo).click();
        await pg.waitForFunction(k => {const a = principleVerification.state();return a.id===k&&a.phase==='playing'&&a.t>=.25&&a.audioActive;},k);
        await assertLayout(pg,expected,true);
        const before = await reading(pg);
        await pg.locator(screen).click(); await waitMode(pg,''); checkClock(before,await reading(pg));
        // The desktop right panel becomes shorter while the demo is on. Compare like-for-like states.
        const normalDemo = await inPageLayout(pg);
        await pg.locator(screen).click(); await waitMode(pg,expected); checkClock(before,await reading(pg));
        await pg.keyboard.press('Escape'); await waitMode(pg,''); checkClock(before,await reading(pg));
        checkRestored(normalDemo,await inPageLayout(pg),`${variant} ${k} while playing`);
        if(k==='dry' && !partial) {
          await pg.locator(screen).click(); await waitMode(pg,expected);
          await pg.locator('.principle-pause').click();
          await pg.evaluate(t => principleVerification.seek(t), compact ? 9 : 16);
          await pg.screenshot({path:p.join(audit, `全屏-${variant}.png`)});
          await pg.locator('.fullscreen-panel-note button').click();
          assert.equal((await reading(pg)).phase,'off');
          assert.equal(await pg.locator('#total').inputValue(),'99');
          await pg.locator(screen).click(); await waitMode(pg,'');
        }
        if ((await reading(pg)).phase !== 'off') await pg.locator(demo).click(); assert.equal((await reading(pg)).phase,'off');
        assert.equal(await pg.locator('#total').inputValue(),'99');
        await pg.evaluate(values=>transformerVerification.setValues(values),beforeSettings);
        checkRestored(normalModel,await inPageLayout(pg),`${variant} ${k} after stopping`);
        report.rows.push({variant,model:k,mode:expected,dimensions,escape:true,switch:true,continuousVoice:true,originalPanel:true,adjustmentControls:true});
        console.log('PASS',variant,k,dimensions.join('x'));persist();
      }
      if(offline) {
        report.offlineHttpRequests = requests.filter(x=>/^https?:/.test(x)).length;
        assert.equal(report.offlineHttpRequests,0);
      }
      await ctx.close();
    }
    if (partial) {assert.deepEqual(report.errors,[]); return;}
    const pg = await browser.newPage({viewport:{width:1170,height:780}});
    pg.on('pageerror',e=>report.errors.push(`special: ${e.message}`));
    await pg.addInitScript(() => {Element.prototype.requestFullscreen = () => Promise.reject(new TypeError('Host denied fullscreen'));});
    await pg.goto(local+'?verify=1'); await pg.waitForFunction(()=>window.transformerVerification);
    const selected = await pg.evaluate(() => {transformerVerification.setValues([12,29,37,48,59]);return transformerVerification.state().values;});
    await pg.locator('#show-parts').click(); await pg.locator(screen).click(); await waitMode(pg,'window');
    await assertLayout(pg,'window',false);
    await pg.locator(demo).click(); await pg.waitForFunction(()=>principleVerification.state().t>.5);
    await pg.locator('.principle-pause').click();const paused=await reading(pg);assert.equal(paused.phase,'paused');
    await pg.keyboard.press('Escape'); await waitMode(pg,'');assert.equal((await reading(pg)).t,paused.t);assert.equal((await reading(pg)).phase,'paused');
    await pg.keyboard.press('Escape'); assert.equal((await reading(pg)).phase,'off');
    assert.deepEqual(await pg.evaluate(()=>transformerVerification.state().values), selected);
    assert.equal(await pg.locator('#show-parts').getAttribute('aria-checked'),'true');
    report.regressions.push('Full screen request denied → window mode; Escape exits fullscreen first; paused time, explosion state and labels are preserved.');
    await pg.close();
    const nativePage=await browser.newPage({viewport:{width:1280,height:800}});
    nativePage.on('pageerror',e=>report.errors.push(`native-event: ${e.message}`));
    await nativePage.goto(local+'?verify=1');await nativePage.waitForFunction(()=>window.transformerVerification);
    await nativePage.locator(screen).click();await waitMode(nativePage,'native');
    await nativePage.evaluate(()=>document.exitFullscreen());await waitMode(nativePage,'');
    assert.equal(await nativePage.locator(screen).getAttribute('aria-checked'),'false');
    report.regressions.push('Native fullscreenchange synchronizes the switch when fullscreen ends outside the viewer.');
    await nativePage.locator(screen).click();await waitMode(nativePage,'native');
    await nativePage.locator('.product-spec-jump').click();await waitMode(nativePage,'');
    await nativePage.waitForFunction(()=>location.hash==='#product-specs' && document.querySelector('#product-specs').getBoundingClientRect().top < innerHeight);
    report.regressions.push('Basic parameters link exits fullscreen and scrolls to the product specifications.');
    await nativePage.close();
    const cabinet=await browser.newPage({viewport:{width:720,height:390},hasTouch:true});
    cabinet.on('pageerror',e=>report.errors.push(`landscape: ${e.message}`));
    await cabinet.addInitScript(()=>Object.defineProperty(Document.prototype,'fullscreenEnabled',{get:()=>false}));
    await cabinet.goto(local+'?verify=1');
    await cabinet.locator('[data-model-choice="mns"]').click();
    await cabinet.waitForFunction(()=>window.transformerVerification?.state().model==='mns' && document.querySelector('#loading').hidden);
    await cabinet.locator(screen).click();await waitMode(cabinet,'window');await assertLayout(cabinet,'window',false);
    const feederDrawer = 'mns_drawer_09';
    await cabinet.locator('#explore-mode').click();await cabinet.locator(`#drawer-list [data-id="${feederDrawer}"]`).click();
    await cabinet.waitForFunction(id=>transformerVerification.explore()?.phase==='detail' && transformerVerification.explore().drawer===id, feederDrawer);
    await cabinet.keyboard.press('Escape');await waitMode(cabinet,'');
    assert.equal(await cabinet.evaluate(()=>transformerVerification.explore().drawer),feederDrawer);
    report.regressions.push('Touch landscape: the panel remains operable and MNS F09 drawer exploration stays open after exiting fullscreen.');
    await cabinet.locator('[data-model-choice="dc-charger"]').click();
    await cabinet.waitForFunction(()=>window.transformerVerification?.state().model==='dc-charger-120' && document.querySelector('#loading').hidden);
    await cabinet.locator(screen).click();await waitMode(cabinet,'window');
    await cabinet.locator('[data-dc-variant="dc-charger-180"]').click();
    await cabinet.waitForFunction(()=>window.transformerVerification?.state().model==='dc-charger-180' && document.querySelector('#loading').hidden);
    await assertLayout(cabinet,'window',false);
    report.regressions.push('Fullscreen charging settings can switch from 120 kW to 180 kW without exiting fullscreen.');
    await cabinet.close();
    assert.deepEqual(report.errors,[]); console.log('VERIFIED',report.rows.length,report.regressions.length);
  } finally { await browser.close(); server.close(); persist(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
