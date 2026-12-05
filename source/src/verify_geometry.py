"""Read-only geometry/timeline assertions on the nine delivered Blender files."""
import bpy
from pathlib import Path
import json, sys
from mathutils import Vector
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from spec import P,TITLES
R=D.parent
F=lambda t:1+round(t*30)

def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 return [e.matrix_world@v.co for v in e.data.vertices]

def bounds(points,axis):
 v=[p[axis] for p in points]
 return min(v),max(v)

def child(o,suffix):
 return next(c for c in o.children if c.name.endswith(suffix))

result={}
for k,s in P.items():
 bpy.ops.wm.open_mainfile(filepath=str(R/'Blender'/(TITLES[k]+' · 原理复检.blend')))
 sc=bpy.context.scene
 cut=next(c for c in sc.collection.children if c.name.startswith('02 |'))
 parts=list(cut.all_objects); by_name={o.name:o for o in parts}
 contacts=[o for o in parts if o.get('circuitRole')=='moving_contact']
 max_gap_error=0; state_count=0
 for o in contacts:
  stem=o.name.rsplit('｜',1)[0]
  fixed=by_name[stem+'｜静触面']; moving=child(o,'｜动触面'); signal=by_name['信号｜'+stem+' 已闭合']
  start=o['close_s']; end=o['open_s']
  samples=[(F(start-.95),.112,False),(F(start)-1,None,False),(F(start),0.,True),(F(start+.16),0.,True)]
  if end<s['length']:
   samples.extend([(F(end)-1,0.,True),(F(end),None,False),(F(end+.80),.112,False)])
  sc.frame_set(1)
  for f,expected,live in samples:
   sc.frame_set(f)
   gap=bounds(verts(fixed),2)[0]-bounds(verts(moving),2)[1]
   actual=signal.evaluated_get(bpy.context.evaluated_depsgraph_get()).scale.x>.50
   assert actual==live,(k,o.name,f,'signal',actual,live)
   assert gap>=-1e-5,(k,o.name,f,'contacts intersect',gap)
   if expected is not None:
    max_gap_error=max(max_gap_error,abs(gap-expected))
    assert abs(gap-expected)<1e-4,(k,o.name,f,'face gap',gap,expected)
   state_count+=1
 arrows=[o for o in parts if o.get('role')=='signed_core_flux']
 if k in ('dry','oil'):
  sc.frame_set(1)
  core=[o for o in parts if o.name.startswith('闭合硅钢片｜')]
  bboxes=[tuple(bounds(verts(o),i) for i in range(3)) for o in core]
  assert len(arrows)==28 and len(bboxes)==75
  for a in arrows:
   projected=[a.parent.matrix_world@(Vector(a.location)+v.co) for v in a.data.vertices]
   # Whole arrow must lie on one cut steel section at full scale, not just its anchor.
   assert any(all(x[0]-1e-5<=p.x<=x[1]+1e-5 and z[0]-1e-5<=p.z<=z[1]+1e-5 and abs(p.y-y[0])<.052 for p in projected) for x,y,z in bboxes),(k,a.name)
 result[k]={'源文件触点极数':len(contacts),'触点状态采样':state_count,'示意触面差值绝对误差上限':round(max_gap_error,8),'落入钢芯剖面投影的磁通箭头数':len(arrows)}
 print('GEOMETRY_OK',k,result[k],flush=True)
(R/'验收'/'几何复检.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
