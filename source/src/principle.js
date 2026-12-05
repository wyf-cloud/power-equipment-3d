import {installFullscreen} from './fullscreen.js';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {products,styles} from './manifest.generated.js';

const $=s=>document.querySelector(s), el=(n,c)=>Object.assign(document.createElement(n),{className:c||''});
const wb=$('#workbench'), stage=$('.stage'), tools=$('.scene-tools'), spin=$('#spin');
const motion=matchMedia('(prefers-reduced-motion: reduce)');
const key=()=>wb.dataset.activeModel;
const V=([x,y,z])=>new T.Vector3(x,z,-y);
const toggle=el('button','principle-toggle');toggle.id='principle-toggle';toggle.type='button';toggle.setAttribute('role','switch');toggle.setAttribute('aria-checked','false');toggle.setAttribute('aria-controls','principle-layer');toggle.setAttribute('aria-label','工作原理演示');toggle.disabled=true;
toggle.innerHTML='<span class="switch-track" aria-hidden="true"></span><span>工作原理演示</span>';
tools.prepend(toggle);
const fullscreenToggle=installFullscreen(wb, stage, toggle);
const fullscreenPanelNote=el('div','fullscreen-panel-note');
fullscreenPanelNote.innerHTML='<p>演示中保留当前展开度。</p><button type="button">返回结构视图调整</button>';
fullscreenPanelNote.querySelector('button').addEventListener('click',()=>{
 toggle.click();
 const total=$('#total');
 if(total.getClientRects().length&&!total.disabled)total.focus();
 else toggle.focus({preventScroll:true});
});
$('.controls').append(fullscreenPanelNote);
const layer=el('section','principle-layer');layer.id='principle-layer';layer.hidden=true;layer.setAttribute('aria-label','工作原理演示画面');
layer.innerHTML='<div class="principle-art"></div><svg class="principle-leaders" aria-hidden="true"></svg><div class="principle-pins" aria-hidden="true"></div><div class="principle-meta"><span class="principle-edition">原理复检</span><span class="principle-clock" aria-hidden="true"></span></div><div class="principle-dock"><div class="principle-scale" aria-hidden="true"><i></i></div><div class="principle-copy"><span class="principle-step" aria-hidden="true"></span><div class="principle-text" role="status" aria-atomic="true"><strong></strong><p></p></div></div><div class="principle-footer"><div class="principle-actions"><button class="principle-pause" type="button" aria-label="暂停演示">暂停</button><button class="principle-voice" type="button" aria-label="旁白" aria-pressed="true">配音开</button><button class="principle-replay" type="button" hidden>重播</button></div><div class="principle-credits"><span>功能剖视 · 非接线图</span></div></div><ul class="principle-legend" aria-label="原理图例"></ul></div><div class="principle-iris" aria-hidden="true"></div>';
stage.append(layer);
const note=el('div','principle-note');note.hidden=true;note.setAttribute('role','status');stage.append(note);
const art=layer.querySelector('.principle-art'), pins=layer.querySelector('.principle-pins'), clock=layer.querySelector('.principle-clock'), step=layer.querySelector('.principle-step'), head=layer.querySelector('strong'), body=layer.querySelector('p'), legend=layer.querySelector('.principle-legend'), replay=layer.querySelector('.principle-replay'), fill=layer.querySelector('.principle-scale i'), dock=layer.querySelector('.principle-dock');
const pauseButton=layer.querySelector('.principle-pause'), voiceButton=layer.querySelector('.principle-voice'), iris=layer.querySelector('.principle-iris');
let audioContext=null,voiceOn=true;
function unlock(){try{audioContext ||= new (window.AudioContext||window.webkitAudioContext)();return audioContext.resume().catch(()=>{});}catch{return Promise.resolve();}}
function stopAudio(s){if(!s)return;if(s.source){try{s.source.stop();}catch{}s.source.disconnect();s.source=null;}s.audioZero=null;if(s.gain){s.gain.disconnect();s.gain=null;}}
function startAudio(s){stopAudio(s);if(!s.sound||audioContext?.state!=='running')return;const node=audioContext.createBufferSource(),gain=audioContext.createGain();node.buffer=s.sound;gain.gain.value=voiceOn?1:0;node.connect(gain).connect(audioContext.destination);const when=audioContext.currentTime+.035;node.start(when,Math.min(s.time,Math.max(0,s.sound.duration-.01)));s.source=node;s.gain=gain;s.audioZero=when-s.time;}
function bytes64(embedded){return (Uint8Array.fromBase64?Uint8Array.fromBase64(embedded):Uint8Array.from(atob(embedded),n=>n.charCodeAt(0))).buffer;}
async function audioFor(s){if(!audioContext)return null;const data=document.getElementById(`voice-bytes-${s.id}`)?.textContent.trim();const bytes=data?bytes64(data):await fetch(new URL(`./VOICE/${s.p.voice}?v=${s.p.voiceSha}`,location.href),{signal:s.abort.signal}).then(r=>{if(!r.ok)throw Error(`${r.status}`);return r.arrayBuffer();});return audioContext.decodeAudioData(bytes);}
const heroCamera=new T.PerspectiveCamera(36,1,.045,100), sectionCamera=new T.OrthographicCamera(-1,1,1,-1,.045,100), loader=new GLTFLoader();
let camera=heroCamera;
const leaders=layer.querySelector(".principle-leaders"), ns="http://www.w3.org/2000/svg";

let session=null, renderer, env, renderToken=0, pausedSpin=false;
const dormant=()=>[...tools.children].filter(x=>x!==toggle&&x!==fullscreenToggle).concat([...document.querySelectorAll('.view-switch,#explosion-controls > :not(#dc-variants,.panel-top),#explore-panel,#viewport')]);
let muted=[];
function isolate(on){
 if(on){if(spin.dataset.playing==='true'){spin.click();pausedSpin=true;}muted=dormant().map(node=>[node,node.inert]);muted.forEach(([node])=>node.inert=true);wb.dataset.principle='on';}
 else {delete wb.dataset.principle;muted.forEach(([node,old])=>node.inert=old);muted=[];if(pausedSpin&&spin.dataset.playing!=='true')spin.click();pausedSpin=false;}
}
function msg(text){note.textContent=text||'';note.hidden=!text;}
function dispose(root){
 const geos=new Set(),mats=new Set(),maps=new Set();root?.traverse(n=>{if(n.geometry)geos.add(n.geometry);for(const m of [n.material].flat())if(m)mats.add(m);});
 mats.forEach(m=>{for(const v of Object.values(m))if(v?.isTexture)maps.add(v);m.dispose();});geos.forEach(g=>g.dispose());maps.forEach(m=>m.dispose());
}
function stop(){
 const s=session;session=null;cancelAnimationFrame(renderToken);renderToken=0;
 if(s){stopAudio(s);s.abort.abort();s.mixer?.stopAllAction();if(s.root){s.mixer?.uncacheRoot(s.root);dispose(s.root);}if(s.floor){s.floor.geometry.dispose();s.floor.material.map.dispose();s.floor.material.dispose();}}
 layer.hidden=true;if(wb.dataset.principle)isolate(false);toggle.setAttribute('aria-checked','false');toggle.removeAttribute('aria-busy');msg('');sync();
}
function sync(){const disabled=!products[key()]||$('#show-parts').disabled||$('.model-picker').getAttribute('aria-busy')==='true'||$('#dc-variants').getAttribute('aria-busy')==='true';if(toggle.disabled!==disabled)toggle.disabled=disabled;}
function sceneFor(root){
 if(!renderer){
  renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'high-performance'});renderer.setClearColor(0x16202a,0);renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.55));renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.06;
  renderer.domElement.setAttribute('aria-hidden','true');renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();stop();msg('原理画面已中断。请刷新页面后重试。');});art.append(renderer.domElement);
  const environment=new RoomEnvironment(), pmrem=new T.PMREMGenerator(renderer);env=pmrem.fromScene(environment,.04);environment.dispose();pmrem.dispose();
 }
 const scene=new T.Scene();scene.environment=env.texture;scene.environmentIntensity=.66;scene.add(root);scene.add(new T.HemisphereLight(0xd2e3ff,0x5f514d,.64));
 for(const [rgb,power,pt] of [[0xffead4,2.05,[2,6,7]],[0xb7d3ff,.98,[-5,4,2]],[0xd8e7ff,1.54,[4,6,-5]]]){const light=new T.DirectionalLight(rgb,power);light.position.set(...pt);scene.add(light);}
 const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,9,64,64,64);r.addColorStop(0,'rgba(0,0,0,.9)');r.addColorStop(.40,'rgba(1,4,7,.56)');r.addColorStop(.75,'rgba(1,4,7,.16)');r.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=r;g.fillRect(0,0,128,128);const tex=new T.CanvasTexture(c);
 const floor=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false,toneMapped:false,opacity:.83}));floor.rotation.x=-Math.PI/2;floor.position.y=.005;scene.add(floor);
 return {scene,floor};
}
function size(s){
 const available=layer.clientHeight-dock.offsetHeight;
 const area=Math.max(115,available-57);const width=Math.max(1,art.clientWidth);
 const h=Math.round(area);if(h===s.h&&width===s.w)return;
 s.w=width;s.h=h;for(const n of [art,pins,leaders])n.style.height=`${h}px`;
 leaders.setAttribute('viewBox',`0 0 ${s.w} ${s.h}`);renderer.setSize(s.w,s.h,false);
}
function beatAt(s,t){let i=s.p.beats.findLastIndex(b=>b.t<=t);return i<0?0:i;}
function pose(s,t){
 const bs=s.p.beats,i=beatAt(s,t),b=bs[i],elapsed=t-b.t,span=(bs[i+1]?.t??s.p.length)-b.t;
 const progress=motion.matches?0:T.MathUtils.clamp(elapsed/span,0,1);
 const target=V(b.target), aspect=s.w/s.h, vec=V(b.direction).normalize();
 if(b.window){
  camera=sectionCamera;const [w,h,d]=b.window;const extent=Math.max((w+d*.12)/aspect,h+d*.20)*1.095;
  camera.left=-extent*aspect*.5;camera.right=extent*aspect*.5;camera.top=extent*.5;camera.bottom=-extent*.5;
  camera.position.copy(target).addScaledVector(vec,10);camera.lookAt(target);s.floor.visible=false;
 }else{
  camera=heroCamera;camera.aspect=aspect;
  vec.add(new T.Vector3(.052*progress,-.021*progress,.006*progress)).normalize();
  // Keep whole-product shots away from the screen edges in tall fullscreen viewports.
  // The deliberately tighter sectional views above retain their authored framing.
  const portraitPadding=wb.hasAttribute('data-fullscreen') ? .15*(1-T.MathUtils.smoothstep(aspect,.65,.86)) : 0;
  const extent=b.extent*Math.max((.90+portraitPadding)/aspect,.82);const dist=extent/(2*Math.tan(T.MathUtils.degToRad(camera.fov*.5)))*(1.135-.038*progress);
  camera.position.copy(target).addScaledVector(vec,dist);camera.lookAt(target);s.floor.visible=true;s.floor.position.x=0;s.floor.scale.set(b.extent*1.23,b.extent*.80,1);
 }
 camera.updateProjectionMatrix();camera.updateMatrixWorld();
 const left=(bs[i+1]?.t??s.p.length)-t;iris.style.opacity=motion.matches?0:Math.max(i?Math.max(0,1-elapsed/.18)*.59:0,i<bs.length-1?Math.max(0,1-left/.15)*.59:0);
}
function updateCaption(s,i){
 if(s.index===i)return;s.index=i;const b=s.p.beats[i];
 step.textContent=`${String(i+1).padStart(2,'0')} / ${String(s.p.beats.length).padStart(2,'0')}`;head.textContent=b.title;body.textContent=b.description;
 pins.replaceChildren();leaders.replaceChildren();s.labels=b.tags.map(label=>{
  const n=el('span','principle-pin'),line=document.createElementNS(ns,'line'),pt=document.createElementNS(ns,'circle');
  n.textContent=label.label;n.style.setProperty('--signal',styles[label.color][1]);pins.append(n);
  line.setAttribute('stroke',styles[label.color][1]);pt.setAttribute('fill',styles[label.color][1]);pt.setAttribute('r',2.5);leaders.append(line,pt);
  return {n,v:V(label.xyz),line,pt};
 });
}
function clockText(s){const v=n=>`${Math.floor(n/60)}:${String(Math.floor(n%60)).padStart(2,'0')}`;clock.textContent=`${v(s.time)} / ${v(s.p.length)}`;fill.style.width=`${s.time/s.p.length*100}%`;}
function paint(s){
 if(s!==session||!s.root)return;
 updateCaption(s,beatAt(s,s.time));size(s);pose(s,s.time);clockText(s);
 const places=[];
 for(const [ix,{n,v,line,pt}] of s.labels.entries()){
  const u=v.clone().project(camera),x=(.5+u.x/2)*s.w,y=(.5-u.y/2)*s.h,limit=T.MathUtils.clamp;
  n.hidden=(Math.abs(u.x)>1.01||Math.abs(u.y)>1.01||u.z>1);line.style.display=pt.style.display=n.hidden?'none':'';
  if(n.hidden)continue;
  const w=n.offsetWidth,h=n.offsetHeight,maxX=Math.max(5,s.w-w-5),maxY=Math.max(6,s.h-h-5);
  const dirs=ix%2?[[-w-17,-h-15],[16,-h-15],[16,15],[-w-17,16]]:[[16,-h-17],[-w-17,-h-13],[16,16],[-w-17,15]];
  const options=dirs.map(([dx,dy])=>({x:limit(x+dx,5,maxX),y:limit(y+dy,5,maxY)}));
  const q=options.find(a=>!places.some(b=>a.x<b.x+b.w+7&&a.x+w+7>b.x&&a.y<b.y+b.h+5&&a.y+h+5>b.y))||options[0];places.push({...q,w,h});
  n.style.left=`${q.x}px`;n.style.top=`${q.y}px`;
  for(const [a,b] of Object.entries({x1:x,y1:y,x2:limit(x,q.x,q.x+w),y2:limit(y,q.y,q.y+h)}))line.setAttribute(a,b);
  pt.setAttribute('cx',x);pt.setAttribute('cy',y);
 }
 s.labelCount=places.length;
 renderer.render(s.scene,camera);
}
function frame(now){
 renderToken=0;const s=session;if(!s?.root||s.ended||s.paused||document.hidden)return;
 const add=s.last===null?0:Math.min(.25,(now-s.last)/1000);s.last=now;
 const time=s.audioZero!==null&&audioContext.state==='running'?Math.max(s.time,audioContext.currentTime-s.audioZero):s.time+add;
 s.time=Math.min(s.p.length,time);s.mixer.setTime(s.time);paint(s);
 if(s.time>=s.p.length){s.ended=true;stopAudio(s);replay.hidden=false;pauseButton.hidden=true;layer.dataset.state='finished';}
 else renderToken=requestAnimationFrame(frame);
}
function voiceState(s){voiceButton.hidden=false;voiceButton.disabled=false;voiceButton.textContent=!s.sound?'配音重试':voiceOn?'配音开':'配音关';voiceButton.setAttribute('aria-pressed',String(!!s.sound&&voiceOn));voiceButton.setAttribute('aria-label',s.sound?(voiceOn?'关闭旁白':'开启旁白'):'重新加载旁白');}
function play(s){cancelAnimationFrame(renderToken);stopAudio(s);s.time=0;s.index=-1;s.last=null;s.ended=false;s.paused=false;s.action.reset().play();s.mixer.setTime(0);layer.dataset.state='playing';replay.hidden=true;pauseButton.hidden=false;pauseButton.textContent='暂停';pauseButton.setAttribute('aria-label','暂停演示');voiceState(s);if(!document.hidden)startAudio(s);size(s);paint(s);if(!document.hidden)renderToken=requestAnimationFrame(frame);}
function pause(s,hidden=false){cancelAnimationFrame(renderToken);renderToken=0;stopAudio(s);s.last=null;if(!hidden){s.paused=true;layer.dataset.state='paused';pauseButton.textContent='继续';pauseButton.setAttribute('aria-label','继续演示');}}
function resume(s){s.paused=false;s.last=null;layer.dataset.state='playing';pauseButton.textContent='暂停';pauseButton.setAttribute('aria-label','暂停演示');if(!document.hidden){startAudio(s);renderToken=requestAnimationFrame(frame);}}
async function load(s){
 const audioTask=audioFor(s).catch(()=>null);
 const packed=document.getElementById(`principle-bytes-${s.id}`),url=new URL(`./PRINCIPLE/${s.id}.glb?v=${s.p.sha}`,location.href), embedded=packed?.textContent.trim();
 const bytes=embedded? (Uint8Array.fromBase64?Uint8Array.fromBase64(embedded):Uint8Array.from(atob(embedded),n=>n.charCodeAt(0))).buffer : await fetch(url,{signal:s.abort.signal}).then(response=>{if(!response.ok)throw new Error(`GLB ${response.status}`);return response.arrayBuffer();});
 const {scene:root,animations}=await loader.parseAsync(bytes,'');
 if(animations.length!==1||Math.abs(animations[0].duration-s.p.length)>.05){dispose(root);throw new Error('工作原理动画时间轴异常');}
 if(session!==s){dispose(root);return;}
 s.root=root;
 const materials=new Map();
 root.traverse(n=>{
  if(!n.material||!n.material.name.startsWith('展品／状态｜'))return;
  const id=n.material.name.split('｜').at(-1);if(!styles[id])return;
  if(!materials.has(id))materials.set(id,new T.MeshBasicMaterial({color:styles[id][1],toneMapped:false,side:id==='flux'||id==='warm'||id==='cool'?T.DoubleSide:T.FrontSide}));
  n.material=materials.get(id);
 });
 Object.assign(s,sceneFor(root));s.mixer=new T.AnimationMixer(root);s.action=s.mixer.clipAction(animations[0]);s.action.setLoop(T.LoopOnce,1);s.action.clampWhenFinished=true;
 legend.replaceChildren();for(const color of new Set(s.p.routes.map(r=>r.color))){const item=el('li');const dot=el('i');dot.style.background=styles[color][1];item.append(dot,styles[color][0]);legend.append(item);}
 s.sound=await audioTask;if(session!==s)return;msg('');isolate(true);layer.hidden=false;toggle.removeAttribute('aria-busy');play(s);
}
function start(){
 const id=key();if(!products[id]||toggle.disabled)return;
 unlock();const s={id,p:products[id],abort:new AbortController(),audioZero:null};session=s;toggle.setAttribute('aria-checked','true');toggle.setAttribute('aria-busy','true');msg('正在载入工作原理演示…');
 load(s).catch(e=>{if(s!==session)return;console.info('Principle asset:',e.message);stop();msg('演示载入失败。原展示保持不变；再次打开开关重试。');});
}
toggle.onclick=()=>session?stop():start();replay.onclick=()=>{const s=session;if(s?.root)unlock().then(()=>{if(session===s){play(s);toggle.focus({preventScroll:true});}});};
pauseButton.onclick=()=>{const s=session;if(!s?.root||s.ended)return;if(s.paused)unlock().then(()=>{if(session===s)resume(s);});else pause(s);};
voiceButton.onclick=async()=>{const s=session;if(!s?.root)return;await unlock();if(session!==s)return;if(!s.sound){voiceButton.disabled=true;s.sound=await audioFor(s).catch(()=>null);if(session!==s)return;if(s.sound&&!s.ended&&!s.paused)startAudio(s);}else{voiceOn=!voiceOn;if(s.gain)s.gain.gain.setTargetAtTime(voiceOn?1:0,audioContext.currentTime,.023);if(!s.source&&!s.paused&&!s.ended)startAudio(s);}voiceState(s);};
new ResizeObserver(()=>{if(session?.root){size(session);paint(session);}}).observe(stage);
new MutationObserver(()=>{if(session&&session.id!==key())stop();sync();}).observe(wb,{attributes:true,subtree:true,attributeFilter:['data-active-model','disabled','aria-busy']});
new MutationObserver(sync).observe($('.model-picker'),{attributes:true,attributeFilter:['aria-busy']});
document.addEventListener('click',e=>{if(e.target.closest('[data-model-choice],[data-dc-variant]')&&session)stop();},true);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&session){e.preventDefault();e.stopImmediatePropagation();stop();toggle.focus({preventScroll:true});}},true);
document.addEventListener('visibilitychange',()=>{if(session?.root&&!session.ended){const s=session;if(document.hidden)pause(s,true);else if(!s.paused)resume(s);}});
if(new URLSearchParams(location.search).has('verify'))window.principleVerification={state:()=>({id:session?.id??null,phase:session?.root?(session.ended?'finished':session.paused?'paused':'playing'):session?'loading':'off',t:session?.time??0,title:head.textContent,primitives:renderer?.info.render.triangles??0,sceneIsolated:!!wb.dataset.principle,audioLoaded:!!session?.sound,audioActive:!!session?.source,voiceOn,audioClock:session?.audioZero==null?null:audioContext.currentTime-session.audioZero}),seek(t){const s=session;if(!s?.root)throw Error('no principle scene');cancelAnimationFrame(renderToken);renderToken=0;stopAudio(s);s.ended=false;s.action.reset().play();s.time=Math.max(0,Math.min(s.p.length,t));s.mixer.setTime(s.time);if(s.time>=s.p.length){s.ended=true;replay.hidden=false;layer.dataset.state='finished';}paint(s);},labels:()=>session?.labelCount,probe:(prefix)=>{const a=[];session?.root?.traverse(n=>{const name=n.userData.name||n.name;if(name.startsWith(prefix))a.push({name,scale:n.scale.x,position:n.position.toArray()});});return a;},nodeNames:()=>{let names=[];session?.root?.traverse(n=>names.push(n.name));return names;}};
sync();
