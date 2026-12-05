import bpy,sys,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D));from spec import P,TITLES
R=D.parent;results={}
for key,p in P.items():
 bpy.ops.wm.open_mainfile(filepath=str(R/'Blender'/(TITLES[key]+' · 原理复检.blend')))
 sc=bpy.context.scene;markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
 assert sc.get('principle_product')==key and sc.render.fps==30 and sc.frame_start==1 and sc.frame_end==1+round(p['length']*30)
 assert len(markers)==5 and sc.camera==markers[0].camera
 assert all(m.camera and (m.camera.animation_data or m.camera.data.type=='ORTHO') and (m.frame,m.name)==(1+round(pr['t']*30),pr['title']) for m,pr in zip(markers,p['beats']))
 sounds=list(sc.sequence_editor.strips);assert len(sounds)==1 and sounds[0].type=='SOUND' and sounds[0].sound.packed_file
 packed=sounds[0].sound.packed_file; src=(R/'web'/'VOICE'/p['voice']).read_bytes();assert hashlib.sha256(packed.data).digest()==hashlib.sha256(src).digest()
 c=next(c for c in sc.collection.children if c.name.startswith('02 |')); lights=sum(o.type=='LIGHT' for o in sc.objects)
 animated=sum(o.animation_data is not None for o in c.all_objects);assert len(c.all_objects)>=30 and lights>=9 and animated>=1,(key,len(c.all_objects),lights,animated)
 results[key]={'镜头数':len(markers),'剖面集合物体数':len(c.all_objects),'动画物体数':animated,'灯光数':lights,'音频字节':packed.size};print('BLEND_OK',key,results[key],flush=True)
(R/'验收'/'Blender源文件校验.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
