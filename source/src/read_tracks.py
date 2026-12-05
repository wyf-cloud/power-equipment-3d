from pathlib import Path
import struct,json,sys
D=Path(__file__).resolve().parent
for k in sys.argv[1:]:
 p=D.parent/'web'/'PRINCIPLE'/(k+'.glb')
 with p.open('rb') as f:
  _,_,_,n,_=struct.unpack('<5I',f.read(20));g=json.loads(f.read(n));f.read(8);bin=f.tell()
  def data(j):
   a=g['accessors'][j];v=g['bufferViews'][a['bufferView']];size={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];f.seek(bin+v.get('byteOffset',0)+a.get('byteOffset',0));return list(struct.iter_unpack('<'+'f'*size,f.read(a['count']*4*size)))
  for c in g['animations'][0]['channels']:
   node=g['nodes'][c['target']['node']]; name=node['name']; sam=g['animations'][0]['samplers'][c['sampler']];
   if '出线 04 A' in name or '出线 03 A' in name or '出线 01 A' in name or '固定侧至主母排' in name and name[3:].startswith('A '):
    ins=data(sam['input']);vals=data(sam['output']);print(name,len(ins),list(zip(ins,vals))[:12])
