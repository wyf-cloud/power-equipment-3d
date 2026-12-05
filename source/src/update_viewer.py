from pathlib import Path
D=Path(__file__).resolve().parent
p=D/'principle.js';s=p.read_text('utf8')
s=s.replace('<div class="principle-pins" aria-hidden="true"></div>','<svg class="principle-leaders" aria-hidden="true"></svg><div class="principle-pins" aria-hidden="true"></div>')
s=s.replace('<span class="principle-edition">结构与原理</span>','<span class="principle-edition">原理复检</span>')
s=s.replace('<span>结构剖面为原理示意</span>','<span>功能剖视 · 非接线图</span>')
s=s.replace('const camera=new T.PerspectiveCamera(36,1,.045,100), loader=new GLTFLoader();','const heroCamera=new T.PerspectiveCamera(36,1,.045,100), sectionCamera=new T.OrthographicCamera(-1,1,1,-1,.045,100), loader=new GLTFLoader();\nlet camera=heroCamera;\nconst leaders=layer.querySelector(".principle-leaders"), ns="http://www.w3.org/2000/svg";')
a=s.index('function size('); b=s.index('function updateCaption',a)
s=s[:a]+'''function size(s){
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
  const extent=b.extent*Math.max(.90/aspect,.82);const dist=extent/(2*Math.tan(T.MathUtils.degToRad(camera.fov*.5)))*(1.05-.046*progress);
  camera.position.copy(target).addScaledVector(vec,dist);camera.lookAt(target);s.floor.visible=true;s.floor.position.x=0;s.floor.scale.set(b.extent*1.23,b.extent*.80,1);
 }
 camera.updateProjectionMatrix();camera.updateMatrixWorld();
 const left=(bs[i+1]?.t??s.p.length)-t;iris.style.opacity=motion.matches?0:Math.max(i?Math.max(0,1-elapsed/.18)*.59:0,i<bs.length-1?Math.max(0,1-left/.15)*.59:0);
}
'''+s[b:]
s=s.replace('pins.replaceChildren();s.labels=b.tags.map(label=>{const n=el(\'span\',\'principle-pin\');n.textContent=label.label;n.style.setProperty(\'--signal\',styles[label.color][1]);pins.append(n);return {n,v:V(label.xyz)};});','''pins.replaceChildren();leaders.replaceChildren();s.labels=b.tags.map(label=>{
  const n=el('span','principle-pin'),line=document.createElementNS(ns,'line'),pt=document.createElementNS(ns,'circle');
  n.textContent=label.label;n.style.setProperty('--signal',styles[label.color][1]);pins.append(n);
  line.setAttribute('stroke',styles[label.color][1]);pt.setAttribute('fill',styles[label.color][1]);pt.setAttribute('r',2.5);leaders.append(line,pt);
  return {n,v:V(label.xyz),line,pt};
 });''')
a=s.index(' updateCaption(s,beatAt');b=s.index(' renderer.render(s.scene,camera);',a)
s=s[:a]+''' updateCaption(s,beatAt(s,s.time));size(s);pose(s,s.time);clockText(s);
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
'''+s[b:]
a=s.index(' s.root=root;const signalMats');b=s.index(' Object.assign(s,sceneFor(root))',a)
s=s[:a]+''' s.root=root;
 const materials=new Map();
 root.traverse(n=>{
  if(!n.material||!n.material.name.startsWith('展品／状态｜'))return;
  const id=n.material.name.split('｜').at(-1);if(!styles[id])return;
  if(!materials.has(id))materials.set(id,new T.MeshBasicMaterial({color:styles[id][1],toneMapped:false,side:id==='flux'||id==='warm'||id==='cool'?T.DoubleSide:T.FrontSide}));
  n.material=materials.get(id);
 });
'''+s[b:]
s=s.replace('nodeNames:()=>{let names=[];','labels:()=>session?.labelCount,probe:(prefix)=>{const a=[];session?.root?.traverse(n=>{const name=n.userData.name||n.name;if(name.startsWith(prefix))a.push({name,scale:n.scale.x,position:n.position.toArray()});});return a;},nodeNames:()=>{let names=[];')
p.write_text(s,'utf8')
p=D/'principle.css';s=p.read_text('utf8');s+='''
/* Reserve real picture space; controls and captions sit outside the camera frame. */
.principle-layer{background:radial-gradient(ellipse at 54% 44%,#344b60 0%,#253546 46%,#16212e 100%)}
.principle-art,.principle-pins,.principle-leaders{position:absolute;inset:56px 0 auto;width:100%}
.principle-leaders{overflow:visible;pointer-events:none;z-index:2}
.principle-leaders line{opacity:.73;stroke-width:1;vector-effect:non-scaling-stroke}
.principle-pins{z-index:3}.principle-pin{background:#111c2bf3;color:#f0f5ff;border:1px solid #556e86;border-left:2px solid var(--signal);text-shadow:none;padding:4px 7px;border-radius:3px}
[data-principle=on] #explosion-controls > :not(#dc-variants){display:none!important}
[data-principle=on] #explore-panel{display:none!important}
@media(max-width:650px){.principle-pin{padding:2px 4px;font-size:9px;white-space:nowrap}}
''';p.write_text(s,'utf8')
p=D/'package_site.py';s=p.read_text('utf8').replace("['dry','kyn28']","['dry','blokset']").replace('配电设备3D展示_商业重制_离线版.html','配电设备3D展示_原理复检_离线版.html');p.write_text(s,'utf8')
