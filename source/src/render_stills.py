import sys,bpy
from pathlib import Path
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D));from spec import P,TITLES
out=D.parent;dst=out/'验收'/'棚拍关键帧';dst.mkdir(exist_ok=True)
want={'dry':1,'oil':3,'kyn28':2,'blokset':3,'mns':2,'mdmax':3,'substation':1,'dc-charger-120':2,'dc-charger-180':2}
for k,idx in want.items():
 bpy.ops.wm.open_mainfile(filepath=str(out/'Blender'/(TITLES[k]+' · 商业重制.blend')))
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=1100;s.render.resolution_y=690;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.use_sequencer=False
 t=P[k]['beats'][idx]['t']+(3.9 if k!='dc-charger-180' else 5.5);s.frame_set(1+round(t*30));s.render.filepath=str(dst/(k+'.png'));bpy.ops.render.render(write_still=True);print('RENDER_OK',k,flush=True)
