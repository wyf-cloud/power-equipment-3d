"""Build editable principle scenes, with separately keyed cutaways and schematic paths."""
import bpy, sys, math, json, re, hashlib
from pathlib import Path
from collections import defaultdict
from mathutils import Vector, Quaternion
HERE=Path(__file__).resolve().parent; OUT=HERE.parent; ROOT=OUT.parent
BASE=ROOT/'商业级产品重建'/'商业级交付V2_续作_20261127_082159'
sys.path.insert(0,str(HERE))
from spec import P,NAMES,TITLES,STYLES,remap
from exhibits import make as make_exhibit,block as stage_block,mkmat
FPS=30


def material(n,c,emission=0,metal=0):
 m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=(*c,1)
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.31
 bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=emission
 return m


def mesh(col,name,v,f,m):
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new(name,me);col.objects.link(ob)
 if m:me.materials.append(m)
 return ob


def rounds(col,name,rings,num,mt):
 v=[tuple(center)+( ) for center,r in rings for j in range(0)]
 v=[(r*math.cos(j*math.tau/num),r*math.sin(j*math.tau/num),z) for z,r in rings for j in range(num)]
 f=[tuple(reversed(range(num))),tuple(range((len(rings)-1)*num,len(rings)*num))]+[(i*num+j,i*num+(j+1)%num,(i+1)*num+(j+1)%num,(i+1)*num+j) for i in range(len(rings)-1) for j in range(num)]
 o=mesh(col,name,v,f,mt)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o


def cylinder(col,name,a,b,r,mt):
 a,b=Vector(a),Vector(b);d=b-a
 o=rounds(col,name,[(0,r),(d.length,r)],20,mt);o.location=a;o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');return o


def uniform(ob,t,v):
 ob.scale=[v]*3;ob.keyframe_insert(data_path='scale',frame=1+round(t*FPS),group='可见与揭示')


def location(ob,t,p):
 ob.location=p;ob.keyframe_insert(data_path='location',frame=1+round(t*FPS),group='路径与机构')


def show(ob,start,end,length,hidden=0.00005,fade=.35):
 if start>0:
  for t,s in [(0,hidden),(start,hidden),(start+fade,1)]:uniform(ob,t,s)
 else: uniform(ob,0,1)
 if end<length:
  for t,s in [(end-fade,1),(end,hidden),(length,hidden)]:uniform(ob,t,s)
 else:uniform(ob,length,1)


def tube(col,name,pts,r,mt):
 pts=[Vector(p) for p in pts];v=[];f=[];N=8
 for i,p in enumerate(pts):
  before=(p-pts[max(0,i-1)]).normalized();after=(pts[min(len(pts)-1,i+1)]-p).normalized();w=(before+after).normalized()
  u=w.cross(Vector((0,1,0))) if abs(w.y)<.9 else w.cross(Vector((1,0,0)));u.normalize();q=w.cross(u).normalized()
  for j in range(N):v.append(p+r*(u*math.cos(j*math.tau/N)+q*math.sin(j*math.tau/N)))
  if i:
   f.extend(((i-1)*N+j,(i-1)*N+(j+1)%N,i*N+(j+1)%N,i*N+j) for j in range(N))
 return mesh(col,name,v,f,mt)


def path_fx(col,index,row,length,r,usable):
 color,start,end,raw,reverse=(row[a] for a in ('color','start','end','points','reverse'))
 name=f'原理路径 {index+1:02} · {STYLES[color][0]}'
 low,bright=usable[color]; from exhibits import wire
 line=wire(col,name,None,raw,r*.31,low);show(line,start,end,length)
 pts=[Vector(p) for p in raw];dists=[0.]
 for a,b in zip(pts,pts[1:]):dists.append(dists[-1]+(b-a).length)
 whole=dists[-1]; period=min(4,max(1.4,whole/.65)); count=1 if len(raw)==2 else 2
 for j in range(count):
  o=rounds(col,f'{name} · 流向 {j+1}',[(-r*4,.0001),(-r*2,r*.72),(0,r*1.06),(r*2,r*.72),(r*3.8,0.0001)],12,bright)
  o.rotation_mode='QUATERNION';show(o,start,end,length,fade=.50)
  last=None
  def sample(t,p,d):
   nonlocal last
   if t<0 or t>length:return
   fr=1+round(t*FPS)
   if last is not None and fr<last:return
   last=fr;location(o,t,p);o.rotation_quaternion=d.to_track_quat('Z','Y');o.keyframe_insert(data_path='rotation_quaternion',frame=fr,group='路径与机构')
  sample(0,pts[0],(pts[1]-pts[0]).normalized())
  for cyc in range(-1,math.ceil((end-start)/period)+2):
   order=list(range(len(pts))) if not reverse or cyc%2==0 else list(reversed(range(len(pts))))
   base=start+(cyc-j/count)*period
   for ix,n in enumerate(order):
    m=order[min(ix+1,len(pts)-1)];h=order[max(0,ix-1)];d=(pts[m]-pts[n] if n!=m else pts[n]-pts[h]).normalized()
    t=base+(dists[n] if order[0]==0 else whole-dists[n])/whole*period
    if t<=end+.001:sample(t,pts[n],d)


def box_minmax(o):
 pp=[o.matrix_world@Vector(q) for q in o.bound_box];return ([min(v[i] for v in pp) for i in range(3)],[max(v[i] for v in pp) for i in range(3)])


def piece(key,o,ids,lo,hi):
 n=o.name
 if key=='dry':
  if any(a.name.startswith('b｜') and ('绕组轴' in a.name) for a in lineage(o)) and lo[1]<-.12:return 'dry_section'
 if key=='oil':
  if n.startswith('油箱主体') or 'oil_fin0' in ids or any(s in n for s in ('箱壁加强筋','箱壁压边','油箱底缘')) and lo[1]<-.75:return 'oil_section'
 if key=='kyn28':
  if ids.intersection({'door_meter','door_breaker','door_cable','roof_cover'}) or (not ids and lo[1]<-.68 and hi[1]<-.55 and (hi[0]-lo[0])>.27):return 'front'
 if key=='blokset' and 'bs_drawer_08' in ids and hi[1]<-.39:return 'drawer08'
 if key=='mns' and ('mns_cable_door' in ids or 'mns_drawer_09' in ids and hi[1]<-.34 or 'mns_roof' in ids):return 'mnsdoors'
 if key=='mdmax' and (ids.intersection({'mdmax_left_acb_door','mdmax_left_base','mdmax_mid_door','mdmax_mid_ctrl','mdmax_roof'}) or 'mdmax_feeder_08' in ids and hi[1]<-.35):return 'mdfront'
 if key=='substation' and (ids.intersection({'sub_roof','sub_right_1','sub_right_2'}) or any(a.startswith('sub_front_') for a in ids)):return 'subfront'
 if key.startswith('dc-') and 'dc_door' in ids:return 'dcdoor'
 return 'base'


def lineage(o):
 while o:
  yield o;o=o.parent


def assemble(source,key):
 bpy.context.window.scene=source
 if key=='dry':
  ctrl=source.objects['爆炸控制']; keys=sorted(k for k in ctrl.keys() if k[:2].isdigit());assert len(keys)==5
  for k,v in zip(keys,[0,100,100,100,100]):ctrl[k]=float(v)
  ctrl.update_tag()
 if key=='oil':
  for o in source.objects:
   if o.animation_data and o.get('webRigId'):
    for drv in list(o.animation_data.drivers):
     if drv.data_path=='location':o.driver_remove('location',drv.array_index);o.location[drv.array_index]=0
 source.frame_set(1);bpy.context.view_layer.update()


def source_batches(source,key):
 dg=bpy.context.evaluated_depsgraph_get(); batches={};counts=defaultdict(int)
 for original in source.objects:
  if original.type not in {'MESH','FONT','CURVE'} or original.hide_render:continue
  if any(c.hide_render or re.search('摄影棚|摄影|Studio|预览|对位虚线',c.name,re.I) for c in original.users_collection):continue
  o=original.evaluated_get(dg);lo,hi=box_minmax(o); span=sorted(hi[i]-lo[i] for i in range(3))
  if span[2]<.007:continue
  ids={a['webRigId'] for a in lineage(original) if a.get('webRigId')};g=piece(key,original,ids,lo,hi)
  centers=[]; local=o.to_mesh()
  if not local:continue
  try:
   # A partial, physical cutaway through the centre phase, preserving all other original phases.
   dry=key=='dry' and g=='dry_section' and bool(re.search('浇注筒|箔绕组|箔层线|端圈|绝缘筒',original.name))
   oil=key=='oil' and original.name.startswith('油箱主体')
   points=[tuple(o.matrix_world@v.co) for v in local.vertices]
   for poly in local.polygons:
    vi=poly.vertices
    if not len(vi)>=3:continue
    b=g
    if dry:
     yc=sum(points[i][1] for i in vi)/len(vi);xc=sum(points[i][0] for i in vi)/len(vi)
     if yc>-.035 or xc<-.15 and yc>-.23:b='base'
    if oil:
     yc=sum(points[i][1] for i in vi)/len(vi)
     if yc>-.65:b='base'
    m=local.materials[poly.material_index] if len(local.materials)>poly.material_index else None
    batch=batches.setdefault((b,m),[[],[],[],{}]); vs,fs,ss,remap=batch
    face=[]
    for i in vi:
     lookup=(original.name,i); idx=remap.get(lookup)
     if idx is None:idx=len(vs);remap[lookup]=idx;vs.append(points[i])
     face.append(idx)
    fs.append(tuple(face));ss.append(poly.use_smooth);counts[b]+=1
  finally:o.to_mesh_clear()
 return batches,dict(counts)


def create_camera(scene,col,spec):
 import math
 scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
 scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.37,.45,.56,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.28
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 stage_block(col,'摄影棚 · 石墨灰展台',None,(8,0,-.128),(46,30,.24),mkmat('棚拍底面',(.037,.052,.071),.16,.48))
 for i,beat in enumerate(spec['beats']):
  c=bpy.data.cameras.new(f'镜头 {i+1:02} · '+beat['title']);o=bpy.data.objects.new(c.name,c);col.objects.link(o);c.lens=49;c.clip_end=110;o.rotation_mode='QUATERNION'
  target=Vector(beat['target']); direction=Vector(beat['direction']).normalized(); dist=beat['extent']*(1.61 if beat['shot']=='assembly' else 1.53)
  for offs,q in [(0,0),(2.3,.60),(6.8,1)]:
   d=(direction+Vector((.06*(q-.5),0,.052*(.5-q)))).normalized(); o.location=target+d*dist*(1.025-.072*q);o.rotation_quaternion=(-d).to_track_quat('-Z','Y');fr=1+round((beat['t']+offs)*FPS);o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_quaternion',frame=fr)
  mark=next(m for m in scene.timeline_markers if m.frame==1+round(beat['t']*FPS));mark.camera=o
  if i==0:scene.camera=o
 for name,pt,power,size,rgb in [('柔箱主光',(3,-5,7),1600,4,(1,.90,.8)),('冷色补光',(-3,-2,6),1100,5,(.73,.86,1)),('条形轮廓',(2,4,7),2100,3,(.78,.88,1))]:
  for j,x in enumerate([0,12,15]):
   l=bpy.data.lights.new(name+str(j),'AREA');l.energy=power;l.shape='DISK';l.size=size;l.color=rgb;ob=bpy.data.objects.new(l.name,l);col.objects.link(ob);ob.location=Vector(pt)+Vector((x,0,0));ob.rotation_euler=(Vector((x,0,.7))-ob.location).to_track_quat('-Z','Y').to_euler()


def build(key):
 path=BASE/(NAMES[key]+'.blend');bpy.ops.wm.open_mainfile(filepath=str(path));src=bpy.context.scene;assemble(src,key);spec=P[key];duration=spec['length'];batches,counts=source_batches(src,key);assert counts.get('base',0)>500;assert all(counts.get(a,0)>10 for a in spec['cut']),(key,counts)
 if key.startswith('dc-'):
  ids={o.get('webRigId') for o in src.objects};assert sum(f'dc_m{i}' in ids for i in range(1,7))==len(spec['modules']);assert ('dc_blank1' in ids)==(len(spec['modules'])==4)
 main=bpy.data.scenes.new('商业重制 · '+TITLES[key]);bpy.context.window.scene=main
 for n in ['01 · 产品几何（原模型派生）','02 · 工作原理路径（示意）','03 · 剖视、部件和机构','04 · 镜头与展示灯光','05 · 重建的精细工业剖面']:
  col=bpy.data.collections.new(n);main.collection.children.link(col)
 geo,fx,detail,studio,details_new=list(main.collection.children); sw={}
 main.render.fps=FPS;main.frame_start=1;main.frame_end=1+round(FPS*duration);main.render.resolution_x=1440;main.render.resolution_y=900;main.render.resolution_percentage=100
 main.world=bpy.data.worlds.new('原理展台');main.world.use_nodes=True;main.world.node_tree.nodes.get('Background').inputs[0].default_value=(.07,.10,.15,1);main.world.node_tree.nodes.get('Background').inputs[1].default_value=.5
 main['principle_product']=key;main['principle_notes']='工作原理示意｜非接线、倒闸或维护指南'
 for b in spec['beats']:main.timeline_markers.new(b['title'],frame=1+round(b['t']*FPS))
 for k in spec['cut']:
  sw[k]=bpy.data.objects.new('剖视切换 · '+k,None);detail.objects.link(sw[k]);
  for t,s in [(0,1),(remap(key,2.4),1),(remap(key,3.92),.86),(duration,.86)]:uniform(sw[k],t,s)
  movement={'dry_section':(-.55,-1.18,0),'oil_section':(-.18,-2.0,.28),'front':(-.93,-.40,.03),'drawer08':(0,-.65,-.22),'mnsdoors':(.75,-.43,.06),'mdfront':(-.75,-.55,.05),'subfront':(-.1,-1.4,.6),'dcdoor':(-.63,-.47,0)}[k]
  movement=tuple(v*1.65 for v in movement)
  if k in {'dry_section','oil_section','subfront'}:
   for t,s in [(remap(key,3.93),.00001),(duration,.00001)]:uniform(sw[k],t,s)
  for t,p in [(0,(0,0,0)),(remap(key,2.4),(0,0,0)),(remap(key,3.93),movement),(duration,movement)]:location(sw[k],t,p)
 for i,((group,m),(v,f,smooth,_remap)) in enumerate(sorted(batches.items(),key=lambda a:(a[0][0],a[0][1].name if a[0][1] else ''))):
  ob=mesh(geo,f'{group} · {m.name if m else "原模型"}',v,f,m)
  if group in sw:ob.parent=sw[group]
  for p,s in zip(ob.data.polygons,smooth):p.use_smooth=s
 make_exhibit(key,details_new,spec)
 if 'modules' in spec:
  on=material('功率模块工作指示｜青绿',(.06,1,.55),2)
  for i,(x,z) in enumerate(spec['modules'],1):
   o=cylinder(detail,f'模块 {i:02}｜工作指示',(x-.109,-.304,z+.052),(x-.109,-.322,z+.052),.009,on);show(o,remap(key,8.65)+(i-1)*.30,duration,duration)
 mat={c:(material('路线 · '+a,col,.65),material('流向 · '+a,col,2.1)) for c,(a,hex,col) in STYLES.items()}
 thickness=.015 if key=='substation' else .012 if key in ('dry','oil') else .008
 for i,row in enumerate(spec['routes']):path_fx(fx,i,row,duration,thickness,mat)
 for ob in [*fx.objects,*detail.objects]:
  if not ob.animation_data or not ob.animation_data.action:continue
  for slot in ob.animation_data.action.slots:
   for layer in ob.animation_data.action.layers:
    for strip in layer.strips:
     bag=strip.channelbag(slot)
     if not bag:continue
     for fc in bag.fcurves:
      for p in fc.keyframe_points:p.interpolation='LINEAR' if ob in fx.objects.values() else 'BEZIER'
 create_camera(main,studio,spec)
 
 strip=main.sequence_editor_create().strips.new_sound('普通话｜分章旁白',str(OUT/'web'/'VOICE'/spec['voice']),channel=1,frame_start=1);strip.sound.pack();main.render.use_sequencer=True;main.sync_mode='AUDIO_SYNC'
 main.frame_set(1);bpy.context.view_layer.update()
 for screen in bpy.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':
    a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.region_3d.view_camera_zoom=8
 bpy.context.preferences.filepaths.save_version=0
 bfile=OUT/'Blender'/(TITLES[key]+' · 商业重制.blend');bpy.ops.wm.save_as_mainfile(filepath=str(bfile),compress=True)
 for ob in [*geo.objects,*fx.objects,*detail.objects,*details_new.objects]:ob.select_set(True)
 bpy.context.view_layer.objects.active=next(iter(geo.objects)); glb=OUT/'web'/'PRINCIPLE'/(key+'.glb');glb.parent.mkdir(exist_ok=True)
 bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,use_active_scene=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True,export_frame_range=True,export_frame_step=3,export_optimize_animation_size=True,export_anim_slide_to_zero=True,export_apply=False,export_cameras=False,export_lights=False,export_extras=True,export_texcoords=False)
 print('PRINCIPLE_OK',key,bfile.stat().st_size,glb.stat().st_size,counts,flush=True)

if __name__=='__main__':
 keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(P)
 for k in keys:build(k)


