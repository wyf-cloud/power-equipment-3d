"""Create a new Blender source and animation GLB per product. Original source is read-only."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;OUT=HERE.parent
sys.path.insert(0,str(HERE))
from build_blender import BASE,source_batches,assemble,mesh,create_camera,FPS
from topology import make
from spec import P,NAMES,TITLES


def run(k):
 s=P[k];srcpath=BASE/(NAMES[k]+'.blend')
 bpy.ops.wm.open_mainfile(filepath=str(srcpath));src=bpy.context.scene;assemble(src,k)
 batches,counts=source_batches(src,k);assert counts['base']>500
 main=bpy.data.scenes.new('原理复检 · '+TITLES[k]);bpy.context.window.scene=main
 geo,cut,studio=[bpy.data.collections.new(n) for n in ['01 | 原产品外观','02 | 独立原理剖视与时序','03 | 分镜与摄影棚']]
 for c in [geo,cut,studio]:main.collection.children.link(c)
 main.render.fps=FPS; main.frame_start=1;main.frame_end=1+round(FPS*s['length']);main.render.resolution_x=1440;main.render.resolution_y=900
 main.world=bpy.data.worlds.new('原理摄影棚');main.world.use_nodes=True
 main['principle_product']=k;main['principle_notes']='原产品开场；之后是独立编辑的功能剖视；非厂家施工或检修图。'
 for b in s['beats']:main.timeline_markers.new(b['title'],frame=1+round(b['t']*FPS))
 for (group,m),(v,f,smooth,_) in sorted(batches.items(),key=lambda a:(a[0][0],a[0][1].name if a[0][1] else '')):
  ob=mesh(geo,f'开场｜{group}｜{m.name if m else "产品基材"}',v,f,m)
  for poly,sm in zip(ob.data.polygons,smooth):poly.use_smooth=sm
 topology=make(k,cut,s)
 create_camera(main,studio,s)
 for marker in main.timeline_markers:
  beat=next(b for b in s['beats'] if b['title']==marker.name)
  if 'window' not in beat:continue
  o=marker.camera;o.animation_data_clear();o.data.type='ORTHO';w,h,d=beat['window'];o.data.ortho_scale=max(w*1.15,h*1.79)
  target=Vector(beat['target']);direction=Vector(beat['direction']).normalized();o.location=target+direction*10;o.rotation_quaternion=(-direction).to_track_quat('-Z','Y')
 strip=main.sequence_editor_create().strips.new_sound('普通话｜原旁白同步',str(OUT/'web'/'VOICE'/s['voice']),channel=1,frame_start=1);strip.sound.pack();main.sync_mode='AUDIO_SYNC'
 main.frame_set(1);bpy.context.view_layer.update()
 for screen in bpy.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.region_3d.view_camera_zoom=8
 bpy.context.preferences.filepaths.save_version=0
 bfile=OUT/'Blender'/(TITLES[k]+' · 原理复检.blend');bpy.ops.wm.save_as_mainfile(filepath=str(bfile),compress=True)
 # Export evaluated scene; source model and studio are never changed.
 for ob in [*geo.objects,*cut.objects]:ob.select_set(True)
 bpy.context.view_layer.objects.active=next(iter(cut.objects));glb=OUT/'web'/'PRINCIPLE'/(k+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,use_active_scene=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True,export_frame_range=True,export_frame_step=1,export_optimize_animation_size=True,export_anim_slide_to_zero=True,export_apply=False,export_cameras=False,export_lights=False,export_extras=True,export_texcoords=False)
 (OUT/'验收'/f'{k}.topology.json').write_text(json.dumps(topology,ensure_ascii=False,indent=2),encoding='utf8')
 print('PRINCIPLE_OK',k,bfile.stat().st_size,glb.stat().st_size,topology['stage_meshes'],flush=True)

keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(P)
for k in keys:run(k)
