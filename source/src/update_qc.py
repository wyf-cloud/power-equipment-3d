from pathlib import Path
D=Path(__file__).resolve().parent
p=D/'verify_package.py';s=p.read_text('utf8').replace('配电设备3D展示_商业重制_离线版.html','配电设备3D展示_原理复检_离线版.html').replace("n.endswith('｜工作指示')","n.startswith('信号｜模块') and '转换状态' in n").replace(' · 商业重制.blend',' · 原理复检.blend');s=s.replace("G=sha(glb);", "assert sum('盲板' in n.get('name','') and '无端口' in n.get('name','') for n in g['nodes'])==(6-modules if key.startswith('dc') else 0),key\n G=sha(glb);");p.write_text(s,'utf8')
p=D/'verify_web.cjs';s=p.read_text('utf8');s=s.replace("const frames=Object.fromEntries(Object.entries(manifest).map(([k,s])=>[k,s.beats.map((b,i)=>b.t+(i===0?3.5:4.3))]));", """const frames=Object.fromEntries(Object.entries(manifest).map(([k,s])=>[k,s.beats.map((b,i)=>b.t+(i===0?3.5:4.3)).concat(k==='dry'?[s.beats[2].t+1.19,s.beats[2].t+3.29,s.beats[3].t+1.20]:k==='kyn28'?[s.beats[2].t+.60,s.beats[4].t+1.32]:[])]));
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
  assert.equal(live(await probe(b[2]+1,'信号｜出线')).length,0);assert.equal(live(await probe(b[3]+3.1,'信号｜出线')).length,12);
 }
 if(k.startsWith('dc-')){
  assert.equal(live(await probe(b[1]+3.1,'信号｜DC')).length,0);
  const a=await probe(b[4]+1,'信号｜模块');assert.equal(live(a).filter(n=>n.name.includes('转换状态')).length,s.modules.length);
  assert.equal(live(await probe(b[3]+3.1,'信号｜A 路 DC')).length,4);assert.equal(live(await probe(b[3]+3.1,'信号｜B 路 DC')).length,4);
 }
}
""")
s=s.replace('      if(!offline){for(const t of mobile?[frames[k][s.beats.findIndex(b=>b.shot===\'section\')]]:frames[k]){await pg.evaluate(t=>principleVerification.seek(t),t);await capture(pg,mode,k,t);}}','''      await circuit(pg,k,s);test.circuitStates=true;
      if(!offline){for(const t of mobile?[k==='dry'?frames[k][2]:frames[k][4]]:frames[k]){await pg.evaluate(t=>principleVerification.seek(t),t);if(t===frames[k][4])assert.equal(await pg.evaluate(()=>principleVerification.labels()),s.beats[4].tags.length,k+' endshot labels');await capture(pg,mode,k,t);}}''')
p.write_text(s,'utf8')
