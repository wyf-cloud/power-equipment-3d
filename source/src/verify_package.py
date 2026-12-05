from pathlib import Path
import base64,csv,hashlib,json,re,struct,subprocess
from spec import P,TITLES
b=Path(__file__).resolve().parent.parent; published=b.parent/'GitHub发布_power-equipment-3d'; baseline=b.parent/'商业级产品重建'/'商业级交付V2_续作_20261127_082159'; audit=b/'验收'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read_glb(p):
 with p.open('rb') as f:
  magic,v,total,l,j=struct.unpack('<4sIIII',f.read(20));assert magic==b'glTF' and v==2 and total==p.stat().st_size and j==0x4e4f534a
  return json.loads(f.read(l))
def probe(p):
 return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
packed={}; pattern=re.compile(rb'<script id="([\w-]+)" type="application/octet-stream">([A-Za-z0-9+/=]+)</script>')
with (b/'配电设备3D展示_原理复检_离线版.html').open('rb') as f:
 for line in f:
  for m in pattern.finditer(line):
   k=m[1].decode();assert k not in packed,k
   packed[k]=hashlib.sha256(base64.b64decode(m[2],validate=True)).hexdigest()
assert len(packed)==27,len(packed)
rows=[]; subtitle=b/'旁白字幕'; subtitle.mkdir(exist_ok=True)
def vtt(t):
 m=round(t*1000);return f'{m//3600000:02d}:{m//60000%60:02d}:{m//1000%60:02d}.{m%1000:03d}'
for key,s in P.items():
 name={'dry':'transformer','oil':'oil-transformer'}.get(key,key); A=published/'GLB'/(name+'.glb'); orig=sha(A)
 assert orig==sha(baseline/'GLB'/A.name)==sha(b/'web'/'GLB'/A.name)==packed['model-bytes' if key=='dry' else f'{key}-model-bytes'],key
 glb=b/'web'/'PRINCIPLE'/(key+'.glb');g=read_glb(glb);assert len(g['scenes'])==len(g['animations'])==1,key
 a=g['animations'][0]; assert len(a['channels'])>10 and g['scene']==0
 names={(g['nodes'][c['target']['node']]['name'],c['target']['path']) for c in a['channels']}; seconds=max(g['accessors'][x['input']]['max'][0] for x in a['samplers']);assert abs(seconds-s['length'])<.1,(key,seconds)
 modules=sum(n.startswith('信号｜模块') and '转换状态' in n and p=='scale' for n,p in names);assert modules==len(s.get('modules',[])),(key,modules)
 assert sum('盲板' in n.get('name','') and '无端口' in n.get('name','') for n in g['nodes'])==(6-modules if key.startswith('dc') else 0),key
 G=sha(glb);assert packed[f'principle-bytes-{key}']==G
 audio=b/'web'/'VOICE'/s['voice']; H=sha(audio);assert packed[f'voice-bytes-{key}']==H
 i=probe(audio);assert len(i['streams'])==1
 stream=i['streams'][0]; length=float(i['format']['duration']);assert stream['codec_name']=='mp3' and stream['sample_rate']=='48000' and stream['channels']==1 and abs(length-seconds)<.12,(key,length,seconds)
 assert len(s['cues'])==len(s['beats'])==5
 lines=['WEBVTT','']
 for j,(cue,beat) in enumerate(zip(s['cues'],s['beats'])):
  assert cue['start']==beat['t'] and cue['start']<cue['spoken']<cue['speechEnd']<cue['end'];assert cue['end']==(s['cues'][j+1]['start'] if j<4 else s['length'])
  lines.extend([str(j+1),f"{vtt(cue['spoken'])} --> {vtt(cue['speechEnd'])}",beat['narration'],''])
 (subtitle/(TITLES[key]+'.vtt')).write_text('\n'.join(lines),encoding='utf8')
 rows.append({'代号':key,'产品':TITLES[key],'原GLB':A.name,'原GLB四处一致SHA256':orig,'演示GLB与内嵌一致SHA256':G,'旁白与内嵌一致SHA256':H,'动画秒':round(seconds,3),'旁白秒':round(length,3),'动画通道':len(a['channels']),'独立模块指示':modules,'Blender源文件SHA256':sha(b/'Blender'/(TITLES[key]+' · 原理复检.blend'))})
 print('ASSET_OK',key,round(seconds,3),round(length,3),len(a['channels']),modules,flush=True)
with (audit/'模型与旁白校验.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
(audit/'资产校验.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
