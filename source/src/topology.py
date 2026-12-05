"""Physical cutaways. All path highlights reuse the actual conductor geometry; AC has no travelling particles."""
from math import pi,tau,cos,sin,sqrt
from mathutils import Vector
from exhibits import block,ring,rod,empty,mkmat,sh
from spec import X,STYLES
import bpy

EPS=.0001

def linear(o):
 a=o.animation_data.action
 for l in a.layers:
  for s in l.strips:
   for cb in s.channelbags:
    for f in cb.fcurves:
     for k in f.keyframe_points:k.interpolation='LINEAR'

def f(t):return 1+round(30*t)
def key(o,channel,t,v):
 setattr(o,channel,v);o.keyframe_insert(channel,frame=f(t),group='原理状态')

def swept(c,n,p,pts,w,h,m):
 """Mitered rectangular stock / sectioned line. No spline overshoot or displaced tracer."""
 pts=[Vector(v) for v in pts]; vv=[]
 for j,v in enumerate(pts):
  u=(pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)]).normalized();cross=u.cross(Vector((0,1,0)))
  if cross.length<.05:cross=u.cross(Vector((0,0,1)))
  cross.normalize();normal=cross.cross(u).normalized()
  for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:vv.append(v+cross*a*w/2+normal*b*h/2)
 faces=[(3,2,1,0)]; faces += [((j*4+i), (j*4+(i+1)%4), ((j+1)*4+(i+1)%4), ((j+1)*4+i)) for j in range(len(pts)-1) for i in range(4)]; faces += [tuple(len(vv)-4+i for i in range(4))]
 ob=sh(c,n,vv,faces,m,p)
 # Recalculate winding for the glTF back-face cull path.
 import bmesh
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
 return ob

class Stage:
 def __init__(self,k,c,s):
  self.c=c;self.k=k;self.s=s;self.L=s['length'];self.B=[b['t'] for b in s['beats']];self.cue=[b['spoken'] for b in s['cues']];self.graph={};self.events={};self.core={};self.O=empty(c,'工程原理剖视',(X,0,0));self.O['说明']='依据功能关系重建，并非厂家的接线图或精确内部尺寸';self.O['exhibit']=k
  self.m={
   'steel':mkmat('微喷砂钢',(.175,.233,.293),.60,.37),'edge':mkmat('喷涂海军蓝',(.055,.088,.133),.31,.37),'panel':mkmat('深蓝柜内衬',(.048,.082,.117),.16,.51),
   'black':mkmat('绝缘聚合物',(.024,.035,.048),.05,.47),'alu':mkmat('切面铝合金',(.52,.63,.72),.63,.29),'iron':mkmat('截面硅钢',(.175,.209,.257),.55,.32),
   'idle':mkmat('导体截面｜未标记',(.092,.121,.157),.42,.43),'cu':mkmat('铜与母排',(.58,.249,.090),.66,.32),'brass':mkmat('黄铜端子',(.69,.45,.163),.60,.3),'porcelain':mkmat('高铝陶瓷',(.71,.77,.77),.06,.32),
   'resin':mkmat('干式浇注环氧',(.35,.084,.040),.04,.38),'paper':mkmat('纸绝缘',(.68,.45,.202),.03,.52),'pcb':mkmat('功率电路板',(.035,.135,.113),.11,.48),
   'darkcu':mkmat('漆包铜线',(.54,.177,.052),.48,.35),'oil':mkmat('油道剖口',(.209,.105,.035),.12,.4),'coolpipe':mkmat('回油通孔',(.059,.132,.198),.24,.4)}
  for id,(_,_,c0) in STYLES.items():self.m[id]=mkmat('状态｜'+id,c0,.12,.31,.92 if id=='flux' else .66)
 def b(self,n,x,z,w,h,m,y=0,d=.22,p=None,r=.008):return block(self.c,n,p or self.O,(x,y,z),(w,d,h),self.m[m],r)
 def ring(self,n,x,y,z,ro,ri,h,m,cut=(0,tau),p=None,count=48):return ring(self.c,n,p or self.O,(x,y,z),ro,ri,h,self.m[m],cut,count=count)
 def rod(self,n,a,b,r,m,p=None,count=20):return rod(self.c,n,p or self.O,a,b,r,self.m[m],count=count)
 def stock(self,n,pts,w,h,m,p=None):return swept(self.c,n,p or self.O,pts,w,h,self.m[m],)
 def gate(self,o,on,off=None):
  a=max(2,f(on));L=f(self.L);b=L+2 if off is None else f(off)
  assert a<=L and b>a,(o.name,on,off,self.L)
  rows={1:EPS,a-1:EPS,a:1,min(L,b-1):1}
  if b<=L:rows.update({b:EPS,L:EPS})
  for fr,v in sorted(rows.items()):
   o.scale=(v,)*3;o.keyframe_insert('scale',frame=fr,group='原理状态')
  linear(o)
 def path(self,n,pts,w=.067,c='ac',on=None,off=None,endpoints=None,metal='idle',h=None):
  h=h or w*.72
  self.stock(n+'｜导体',pts,w,h,metal)
  if on is not None:
   # Replace the colour of the exact swept stock; 1 mm equivalent expansion, same centerline.
   o=self.stock('信号｜'+n,pts,w+.002,h+.002,c);o['role']='conductor_overlay';o['state_on_s']=on;o['state_off_s']=off if off is not None else self.L+1;self.gate(o,on,off)
  if endpoints:self.graph[n]=dict(a=endpoints[0],b=endpoints[1],xyz=(pts[0],pts[-1]),points=pts,on=on,off=off,color=c)
 def port(self,n,x,y,z,w=.13,m='brass'):
  self.b(n,x,z,w,.123,m,y,.13);self.rod(n+'｜六角紧固件',(x,y-.064,z),(x,y-.084,z),w*.25,'alu',count=6)
 def rail(self,n,x0,x1,z,y=.28):self.b(n,(x0+x1)*.5,z,x1-x0,.057,'alu',y,.33)
 def bay(self,n,x0,x1,bot=.16,top=2.86,y=.54):
  cx=(x0+x1)/2;w=x1-x0;h=top-bot
  self.b(n+'｜背板',cx,bot+h/2,w,h,'panel',y,.13)
  for x in [x0,x1]:
   self.b(n+'｜折边立柱',x,(bot+top)/2,.059,h,'steel',-.11,.53)
   for z in [bot+.13,bot+.53,top-.18]:self.rod('沉头螺钉',(x,-.377,z),(x,-.394,z),.020,'alu',count=8)
  for z in [bot,top]:self.b(n+'｜折边横梁',cx,z,w+.08,.067,'steel',-.08,.56)
 def base(self,x0,x1):
  self.b('台面底座',(x0+x1)/2,.081,x1-x0,.132,'edge',.08,1.02,r=.035)
  self.b('前饰口',(x0+x1)/2,.078,x1-x0-.13,.024,'alu',-.439,.023)
 def terminal(self,n,x,z,y=-.10):
  self.b(n+'｜绝缘底',x,z,.22,.17,'black',y+.087,.12);self.port(n,x,y,z,.11)
 def unit(self,n,x,z,w,h):
  self.b(n+'｜独立隔室',x,z,w,h,'edge',.34,.18)
  self.b(n+'｜标识框',x-w*.29,z+h*.29,w*.30,.053,'alu',.233,.028)
  self.b(n+'｜把手',x+w*.21,z,w*.24,.052,'steel',.209,.060)
 def screwgrid(self,x0,x1,z):
  for x in [x0,(x0+x1)/2,x1]:self.rod('面板螺钉',(x,-.22,z),(x,-.242,z),.023,'alu',count=6)
 def contact(self,n,x,y,z,close,open=None,mode='bridge',c='out',phase=1):
  """Lower port z-.39; upper port z+.39; switch disconnect between the two.
  Open gap: .112 m schematic. Closed: faces meet. Overlay follows bridge and never crosses an open gap."""
  gap=.112; move=empty(self.c,n+'｜动触桥',(x,y,z),self.O);move['circuitRole']='moving_contact';move['close_s']=close;move['open_s']=open if open else self.L+1
  shrou='porcelain' if mode=='vacuum' else 'black'
  if mode=='vacuum':
   self.ring(n+'｜陶瓷真空筒剖口',x,y,z,.161,.123,.53,shrou,(-.58,3.73),count=28)
   for dz in [-.262,.262]:self.ring(n+'｜真空钎封圈',x,y,z+dz,.165,.10,.038,'alu',(-.58,3.73),count=30)
   for i in range(7):self.ring(n+'｜波纹管',0,0,-.235+.018*i,.078,.043,.015,'alu',p=move,count=24)
  else:
   self.b(n+'｜模塑绝缘背托',x,z,.227,.635,'black',y+.097,.16,r=.022)
   for side in [-1,1]:self.b(n+'｜隔弧壁',x+side*.110,z,.026,.58,shrou,y-.022,.17)
   for dz in [-.25,.25]:self.b(n+'｜极柱端台',x,z+dz,.152,.07,'steel',y+.01,.11)
  self.rod(n+'｜固定导杆',(x,y,z),(x,y,z+.39),.046,'cu')
  self.rod(n+'｜静触面',(x,y,z),(x,y,z+.034),.084,'alu')
  self.rod(n+'｜动触面',(0,0,-.036),(0,0,0),.084,'alu',move)
  self.rod(n+'｜动导杆',(0,0,-.277),(0,0,-.033),.044,'cu',move)
  self.rod(n+'｜进线导柱',(x,y,z-.40),(x,y,z-.238),.065,'brass')
  # Gate the closed-interface signal; contacts move without any fly-through effect.
  g=self.rod('信号｜'+n+' 已闭合',(x,y-.074,z-.019),(x,y-.074,z+.029),.030,c,count=14);self.gate(g,close,open)
  lo=(x,y,z-gap);hi=(x,y,z)
  rows=[(0,lo),(close-.83,lo),(close,hi)]
  if open:rows.extend([(open-1/30,hi),(open+.63,lo),(self.L,lo)])
  else:rows.append((self.L,hi))
  for t,pt in rows:key(move,'location',t,pt)
  if open:
   # Hold terminal contact until the last frame before opening.
   pass
  self.events[n]=(close,open);return ((x,y,z-.39),(x,y,z+.39))
 def lamp(self,n,x,z,state,on,y=-.35):
  self.b(n+'｜灯座',x,z,.094,.064,'black',y+.017,.065)
  o=self.b('信号｜'+n,x,z,.057,.032,state,y-.022,.029);self.gate(o,on)
 def tags(self):return self.graph

def rounded_arrow(A,name,a,b,m):
 # Geometry local to the base anchor so scale animates signal magnitude without leaving the steel channel.
 dx=b[0]-a[0];dz=b[2]-a[2];L=sqrt(dx*dx+dz*dz);ux=dx/L;uz=dz/L;w=.042
 v=[]
 for t,p in [(0,-.44),(L*.70,-.44),(L*.70,-1.14),(L,0),(L*.70,1.14),(L*.70,.44),(0,.44)]:v.append((ux*t-uz*p*w,0,uz*t+ux*p*w))
 s=[(x,y+.011,z) for x,y,z in v];faces=[tuple(range(7)),tuple(reversed(range(7,14)))]+[(i,7+i,7+(i+1)%7,(i+1)%7) for i in range(7)]
 ob=sh(A.c,name,v+s,faces,A.m[m],A.O,a);return ob

def phi(t):
 return [sin(tau*t/4.2-i*tau/3) for i in range(3)]

def flux(A,x,y,start):
 # Positive pillar flux is up; top-yoke flux left->right is cumulative flux.
 # Bottom has the opposite sign. Conservation for all six junctions is exact.
 xs=[x-1.04,x,x+1.04]; zlo=.49;zhi=2.51
 arr=[]
 for i,s in enumerate(xs):arr.append((f'{i+1}号柱',(s,zlo),(s,zhi),i,1))
 for i in range(2):
  arr.extend([(f'上轭{i+1}',(xs[i],zhi),(xs[i+1],zhi),3+i,1),(f'下轭{i+1}',(xs[i],zlo),(xs[i+1],zlo),3+i,-1)])
 for name,a,b,i,sign in arr:
  A.stock('铁芯内嵌轨｜'+name,[(a[0],y+.021,a[1]),(b[0],y+.021,b[1])],.076,.024,'edge')
  for sg in [-1,1]:
   start2,end2=(a,b) if sg>0 else (b,a)
   for j in ([.28,.58] if i<3 else [.19,.53]):
    delta=.17 if i<3 else .26
    u=(start2[0]+(end2[0]-start2[0])*j,y,start2[1]+(end2[1]-start2[1])*j)
    v=(start2[0]+(end2[0]-start2[0])*(j+delta),y,start2[1]+(end2[1]-start2[1])*(j+delta))
    ob=rounded_arrow(A,'磁通｜'+name+(' + ' if sg>0 else ' - ')+str(j),u,v,'flux');ob['role']='signed_core_flux';ob['leg_or_yoke']=name
    ff=sorted({0,f(start)-1,f(start),f(A.L),*range(f(start),f(A.L)+1,3)})
    for fr in ff:
     t=(fr-1)/30;p=phi(max(0,t-start));p.extend([p[0],p[0]+p[1]]);mag=max(0,p[i]*sg*sign) if fr>=f(start) else 0
     v0=EPS if mag<.03 else .26+.74*mag;ob.scale=(v0,v0,v0);ob.keyframe_insert('scale',frame=fr,group='三相闭合磁路')
    linear(ob)
 A.core=dict(columns=xs,top=zhi,bottom=zlo,face_y=y)


def transformer(A,oil):
 B=A.B; x=-.55 if oil else 0; ba=x-2.10;bb=x+2.06
 A.base(-3.07 if oil else -2.58,3.13 if oil else 2.58)
 if oil:
  A.b('剖开油箱｜后壁',x,1.48,4.34,2.58,'panel',.58,.095,r=.052)
  for xw in [ba-.08,bb+.08]:A.b('油箱剖边',xw,1.48,.092,2.61,'steel',.04,.88)
  A.b('油箱底',x,.23,4.30,.10,'steel',.040,.99)
  A.b('箱盖剖边',x,2.76,4.32,.082,'steel',.38,.33)
 for k in range(15):
  y=-.190+k*.030
  for z in [.49,2.51]:A.b('闭合硅钢片｜铁轭',x,z,2.39,.249,'iron' if k%3 else 'steel',y,.027,r=.0025)
  for xc in [x-1.04,x,x+1.04]:A.b('闭合硅钢片｜芯柱',xc,1.5,.271,1.782,'iron' if k%3 else 'steel',y,.027,r=.0025)
 # Copper sectors retain the cut edges and leave the front face of every core pillar visible.
 for j,xc in enumerate([x-1.04,x,x+1.04]):
  sp=(-.54,3.69);phase='ABC'[j]
  for i in range(19):
   z=.80+i*.074
   A.ring(f'{phase}｜内层二次铜',xc,.018,z,.300,.238,.063,'cu' if i%3 else 'darkcu',sp,count=36)
   A.ring(f'{phase}｜外层一次铜',xc,.018,z,.430,.356,.060,'darkcu' if i%4 else 'cu',sp,count=36)
  A.ring(f'{phase}｜独立绝缘隔层',xc,.018,1.48,.337,.313,1.43,'paper',sp,count=44)
  for z in [.729,2.201]:
   A.ring(f'{phase}｜轴向压板',xc,.018,z,.448,.230,.038,'paper',sp,count=40)
  A.ring(f'{phase}｜绕组外壳保留一侧',xc,.018,1.48,.454,.434,1.48,'paper' if oil else 'resin',(1.41,3.05),count=30)
  # Front cut edges of real copper; no floating links hidden in the magnetic channel.
  py=-.205; qy=-.129; px=xc+.335; qx=xc-.261
  A.b(f'{phase}｜一次引接片',px,2.100,.063,.19,'cu',py,.056)
  A.b(f'{phase}｜二次引接片',qx,2.064,.057,.18,'cu',qy,.051)
  tp=(xc+.34,.47,2.86); tq=(xc-.28,-.51,2.86)
  for v,name in [(tp,'一次套管'),(tq,'二次套管')]:
   xx,yy,zz=v
   A.rod(name+'｜螺杆',(xx,yy,zz-.18),(xx,yy,zz+.059),.046,'brass')
   for i in range(4):A.ring(name+'｜绝缘伞裙',xx,yy,zz-.142+i*.04,.089,.033,.026,'porcelain',count=26)
   A.port(name+'｜端头',xx,yy,zz+.020,.102)
  A.path(f'{phase}一次绕组支路',[(px,py,2.16),(px,py,2.33),(px,.47,2.64),tp],.043,'ac',B[1]+.38,endpoints=(f'coilP{j}',f'primary{j}'))
  out=B[1]+2.9 if oil else B[3]+3.35
  A.path(f'{phase}二次绕组支路',[(qx,qy,2.13),(qx,qy,2.31),(xc-.28,-.51,2.67),tq],.044,'out',out,endpoints=(f'coilS{j}',f'secondary{j}'))
  # Overlay a short band exactly on the copper cut faces; the iron remains separate.
  for i in range(5):
   for n,c,r0,r1,ts in [('一次','ac',.358,.428,B[1]+.46),('二次','out',.240,.299,out)]:
    ob=A.ring(f'信号｜{phase}{n}绕组截面',xc,.018,.80+(i*4+1)*.074,r1,r0,.066,c,(-.54,-.34),count=6);A.gate(ob,ts)
 flux(A,x,-.227,B[1]+1.45 if oil else B[2]+.13)
 if not oil:
  # Three-pole load disconnect; voltage lamps illuminate ahead of switch closure.
  t=B[3]+3.35
  for j,xc in enumerate([x-1.04,x,x+1.04]):
   sx=1.82+j*.191;y=-.32+j*.082;z=1.70;lo,hi=A.contact('二次负载联动 '+str(j+1),sx,y,z,t,c='out')
   a=(xc-.28,-.51,2.86); zz=2.97-j*.126
   A.path(f'二次端子至负载开关 {j+1}',[a,(a[0],-.54+j*.085,zz),(1.65+j*.198,-.54+j*.085,zz),(sx,y,2.30),hi],.038,'out',t,endpoints=(f'secondary{j}',f'load_switch{j}top'))
   A.path(f'负载引出 {j+1}',[lo,(sx,y,1.14),(sx,y,.89)],.046,'out',t,endpoints=(f'load_switch{j}bottom',f'load{j}'))
   A.terminal(f'负载端 {j+1}',sx,.89,y)
  A.b('二次负载剖体',2.01,.663,.67,.42,'steel',-.10,.43,r=.041)
  for j in range(6):A.b('通风叶片',2.01,.54+j*.053,.53,.021,'edge',-.335,.038)
  A.lamp('感应电压示意｜开路也有电压',2.30,2.22,'out',B[3]+.15,y=-.47)
 else:
  # Natural-oil circulation, sectioned manifold and a selected radiator channel.
  u=1.34;v=2.70;y=-.38;lo=.38;hi=2.62
  for i in range(12):
   xi=1.72+i*.111
   A.b('散热器｜压制波纹片',xi,1.50,.080,2.01,'steel',.055,.54,r=.028)
   for z in [.69,1.23,1.77,2.28]:A.b('散热片｜加强压筋',xi,z,.090,.026,'alu',-.235,.044)
  pts=[(u,y,lo),(u,y,hi),(v,y,hi),(v,y,lo),(u,y,lo)]
  A.stock('自然循环｜剖开的内腔',pts,.183,.092,'steel')
  for i,(a,b) in enumerate(zip(pts,pts[1:])):
   c='warm' if i<2 else 'cool';t=B[2]+.24 if i<2 else B[3]+.23
   AA=(a[0],y-.051,a[2]);BB=(b[0],y-.051,b[2]);A.stock('实体油道剖腔',[AA,BB],.125,.046,'oil' if i<2 else 'coolpipe')
   for j in range(3 if i%2==0 else 2):
    frac=.20+j*(.245 if i%2==0 else .36); amp=.13 if i%2==0 else .21
    p=tuple(a0+(b0-a0)*frac for a0,b0 in zip(AA,BB));q=tuple(a0+(b0-a0)*(frac+amp) for a0,b0 in zip(AA,BB));p=(p[0],p[1]-.025,p[2]);q=(q[0],q[1]-.025,q[2])
    o=rounded_arrow(A,'油流｜'+str(i+1),p,q,c);A.gate(o,t+j*.24)
   A.graph[f'油道{i+1}']=dict(a=f'oil{i}',b=f'oil{(i+1)%4}',xyz=(a,b),on=t,off=None,color=c)

def kyn(A):
 B=A.B;t=B[2]+1.74;end=B[4]+.68;A.base(-1.55,1.55);A.bay('金属铠装柜',-1.36,1.36,top=2.91)
 A.rail('主母排室隔板',-1.31,1.31,2.29,.32);A.rail('固定手车承托',-1.32,1.32,.927,.30)
 A.b('手车固定底框',0,.89,1.91,.11,'steel',.062,.54)
 for x in [-.82,.82]:
  A.rod('手车固定轨轮',(x,-.245,.91),(x,-.196,.91),.071,'alu');A.b('固定轨道',x,.816,.108,.053,'edge',.03,.65)
 for j,x in enumerate([-.70,0,.70]):
  y=-.15+j*.065;z=1.49;zz=2.44+j*.146; ph='ABC'[j]; lo,hi=A.contact(ph+' 真空灭弧室',x,y,z,t,end,'vacuum',phase=j)
  e=(x-.12,y,.404);A.terminal(ph+' 电缆终端',e[0],e[2],e[1]); A.rod('电缆护套',(x-.12,y,.13),e,.068,'black');
  A.path(ph+' 电缆至进线侧',[e,(e[0],y,.69),(x,y,.91),lo],.071,'ac',B[1]+.41,endpoints=(ph+'cable',ph+'in'))
  yb=.19+j*.056;E=(x,yb,zz)
  A.path(ph+' 固定侧至主母排',[hi,(x,y,2.08),(x,yb,2.20),E],.074,'out',t,end,endpoints=(ph+'out',ph+'bus'))
  A.port(ph+' 母排压接',x,yb,zz)
  A.path(ph+' 主母排',[(-1.20,yb,zz),E,(1.22,yb,zz)],.066,'out',t,end,endpoints=(ph+'busL',ph+'busR'),h=.108)
  for i in [-1.12,1.13]:A.ring('绝缘支托',i,yb+.12,zz,.087,.041,.062,'porcelain',count=24)


def motor(A,x,y,z,t):
 # Axis oriented along X, open sector faces the camera.
 root=empty(A.c,'电机总成',(x,y,z),A.O)
 def tube(n,cx,r1,r2,len_,m,span=(0,tau),p=root):
  o=A.ring(n,cx,0,0,r1,r2,len_,m,span,p,count=48);o.rotation_euler[1]=pi/2;return o
 # The section avoids obscuring the rotor. Front is removed, back shell remains.
 tube('剖开的机壳',0,.39,.352,.78,'steel',(0,pi));tube('定子叠片与槽口',0,.345,.269,.61,'iron',(0,pi))
 for dz in range(8):
  xi=-.35+dz*.1;tube('机壳散热筋',xi,.413,.377,.029,'alu',(0,pi))
 for xx in [-.31,.31]:tube('定子端部铜线',xx,.335,.249,.100,'darkcu',(0,pi))
 rot=empty(A.c,'电机｜转子慢放',(0,0,0),root)
 tube('转子叠片',.025,.220,.009,.59,'iron',p=rot)
 for j in range(12):
  y0=.208*cos(j*tau/12);z0=.208*sin(j*tau/12)
  A.rod('转子导条',(-.293,y0,z0),(.315,y0,z0),.023,'cu' if j%2 else 'brass',rot,count=12)
 A.rod('输出轴',(-.465,0,0),(.690,0,0),.089,'alu',rot)
 A.b('轴键',.565,.079,.127,.051,'out',0,.048,rot)
 for ti,v in [(0,0),(t,0),(A.L,tau*(A.L-t)*.80)]:key(rot,'rotation_euler',ti,(v,0,0))
 linear(rot)
 for x0 in [x-.31,x+.31]:A.b('电机安装足',x0,z-.405,.22,.11,'steel',y,.56)
 A.b('电机接线盒切开',x-.18,z+.47,.53,.19,'edge',y-.041,.28)
 for j in range(3):
  tx=x-.35+.16*j; yy=y-.142; A.port('电机接线柱 '+str(j+1),tx,yy,z+.475,.091)
  A.path('机内端子接定子 '+str(j+1),[(tx,yy,z+.475),(tx,yy+.049,z+.376),(tx,yy+.15,z+.323)],.041,'out',t)
 return [(x-.35+.16*j,y-.142,z+.475) for j in range(3)]


def feeder(A,mns):
 B=A.B; t=B[2]+1.63;run=B[3]+.33;A.base(-2.48,3.28);A.bay('母线室',-2.24,-1.14);A.bay('功能单元室',-1.14,1.01)
 if mns:A.bay('电缆室',1.01,2.05)
 else:A.bay('出线侧',1.01,1.67)
 for zz in [.39,.76,1.03,2.12,2.40]:
  A.unit('非演示抽屉',-.02,zz,1.92,.202);A.rail('抽屉支撑滑轨',-1.10,.97,zz-.118)
 A.b('F09 固定底架' if mns else '电机起动抽屉底架',-.06,1.115,2.01,.10,'steel',.114,.64)
 A.b('安装联动横杆',.02,1.87,1.63,.066,'alu',.109,.094)
 if mns:
  A.b('馈线负载｜切面',2.69,.49,.67,.68,'steel',.05,.49,r=.055)
  for i in range(8):A.b('负载散热窗',2.70,.24+i*.066,.47,.028,'edge',-.20,.05)
  ends=[(2.45+j*.158,-.31,.82) for j in range(3)]
  for j,(x,y,z) in enumerate(ends):A.terminal('F09 馈线负载 '+str(j+1),x,z,y);A.lamp('受电标记',x,.985,'out',t,y)
 else:ends=motor(A,2.62,.01,.746,run)
 for j in range(3):
  ph='ABC'[j];z=1.53;x=-.56+.49*j;y=-.212+.064*j;xx=-1.95+j*.235;zz=2.592+j*.091;yy=-.078+.074*j
  A.path(ph+' 主母排',[(-2.19,yy,zz),(xx,yy,zz),(0.94,yy,zz)],.058,'ac',B[1]+.35,endpoints=(ph+'supply',ph+'main'))
  A.port(ph+' 母排 T 接',xx,yy,zz,.107)
  iz=1.07+j*.113;i=(-1.04,y,iz);o=(-.880,y,iz)
  A.path(ph+' 垂直母排',[(xx,yy,zz),(xx,yy,iz),(xx,y,iz),i],.060,'ac',B[1]+.61,endpoints=(ph+'main',ph+'socketIn'))
  for xi in [i[0],o[0]]:A.b('一次插接｜绝缘底座',xi,iz,.10,.133,'black',y+.072,.151)
  A.path(ph+' 一次插接件',[i,(-.96,y,iz),o],.075,'ac',B[1]+.86,endpoints=(ph+'socketIn',ph+'socketOut'))
  A.port(ph+' 插接件接头',-.958,y,iz,.079)
  lo,hi=A.contact(ph+(' F09 馈线断路器' if mns else ' 起动接触器'),x,y,z,t)
  A.path(ph+' 触桥下接线',[o,(o[0]+.055,y,iz),(x-.16,y,z-.39),lo],.057,'ac',B[1]+1.15,endpoints=(ph+'socketOut',ph+'contactIn'))
  kx=1.20+j*.19;kz=.597+j*.112;ky=-.26+j*.065;a=ends[j];zz=2.000+j*.103
  mid=(kx,ky,z+.40-j*.19)
  A.path(ph+' 触桥至出线端',[hi,(x,y,zz),(.98,y,zz),(kx,ky,zz),mid],.059,'out',t,endpoints=(ph+'contactOut',ph+'terminal'))
  A.terminal(ph+' 出线端',mid[0],mid[2],mid[1]);A.path(ph+' 端子至负载线缆',[mid,(kx,ky,kz),(2.10+j*.10,ky,kz),(a[0],a[1],a[2]-.12),a],.057,'out',t,endpoints=(ph+'terminal',ph+'load'))


def mdmax(A):
 B=A.B;t=B[1]+1.66;f=B[2]+1.43;cap=B[3]+1.63;A.base(-3.18,3.22)
 for name,a,b in [('进线柜',-3.0,-1.29),('补偿柜',-1.29,1.02),('馈线柜',1.02,2.45)]:A.bay(name,a,b)
 for xx in [-2.16,0,1.73]: A.rail('内部固定横梁',xx-.63,xx+.63,1.028)
 A.b('框架断路器结构',-2.18,1.50,1.46,.94,'edge',.37,.16);A.unit('F08 下方未选馈线',1.73,.61,1.19,.38)
 A.b('馈线负载',2.93,.42,.45,.47,'steel',.01,.45,r=.037)
 for i in range(5):A.b('负载散热格',2.93,.31+i*.058,.35,.021,'edge',-.23,.034)
 for j in range(3):
  ph='ABC'[j];y=-.27+j*.086;zz=2.51+j*.127;x=-2.64+j*.441;ze=1.49
  q=(x,y,.431);lo,hi=A.contact(ph+' ACB 主触桥',x,y,ze,t);A.terminal(ph+' 进线端子',q[0],q[2],q[1]);A.path(ph+' 进线段',[q,(x,y,.85),lo],.069,'ac',B[1]+.33,endpoints=(ph+'feed',ph+'acbIn'))
  E=(x,y,zz);A.path(ph+' ACB 上引线',[hi,(x,y,2.23),E],.066,'out',t,endpoints=(ph+'acbOut',ph+'bus'))
  fx=1.31+j*.409;cx=-.71+j*.62
  A.path(ph+' 主母排',[(-2.87,y,zz),E,(cx,y,zz),(fx,y,zz),(2.32,y,zz)],.065,'out',t,endpoints=(ph+'mainL',ph+'mainR'))
  for xx in [x,cx,fx]:A.port(ph+' 母排分接',xx,y,zz,.094)
  clo,chi=A.contact(ph+' 补偿独立投切',cx,y,1.55,cap,c='comp');flo,fhi=A.contact(ph+' F08 馈线断路器',fx,y,1.55,f,c='out')
  A.path(ph+' 补偿支接　上游',[(cx,y,zz),(cx,y,2.13),chi],.060,'out',t,endpoints=(ph+'busC',ph+'capIn'))
  A.path(ph+' F08 支接　上游',[(fx,y,zz),(fx,y,2.13),fhi],.060,'out',t,endpoints=(ph+'busF',ph+'f08In'))
  q=(cx,y,.85)
  A.path(ph+' 补偿投切至电容',[clo,(cx,y,1.05),q],.063,'comp',cap,endpoints=(ph+'capOut',ph+'capLoad'))
  A.ring('并联电容罐 '+ph,cx,y,.53,.170,.004,.56,'alu',count=40);A.port(ph+' 电容器端子',cx,y,.844,.088)
  for z in [.37,.72]:A.ring('电容固定抱箍',cx,y,z,.182,.165,.033,'edge',count=36)
  a=(2.77+j*.143,-.26,.65)
  A.path(ph+' F08 出线至负载',[flo,(fx,y,.94-j*.091),(2.50,y,.94-j*.091),(a[0],a[1],.80-j*.068),a],.054,'out',f,endpoints=(ph+'f08Out',ph+'load'));A.terminal(ph+' F08 负载',a[0],a[2],a[1])

def substation(A):
 B=A.B; high=B[1]+.82;low=B[3]+1.23; A.base(-3.55,3.55)
 for n,x0,x1 in [('左｜高压室',-3.40,-1.34),('中｜变压器室',-1.34,1.18),('右｜低压室',1.18,3.39)]:A.bay(n,x0,x1,top=2.89)
 A.b('完整变压器｜油箱主体',-.06,.92,1.87,1.39,'edge',.10,.89,r=.065)
 A.b('完整变压器｜箱盖',-.06,1.61,2.00,.102,'steel',.091,1.0,r=.025)
 for j in range(17):A.b('完整变压器｜波纹散热面',-.91+j*.106,.93,.052,1.056,'steel',-.39,.17,r=.011)
 for x in [-.82,.69]:A.b('变压器底脚',x,.216,.23,.095,'alu',.057,.73)
 for j in range(3):
  ph='ABC'[j];hy=-.21+j*.127;ly=-.17+j*.119;hz=2.29+j*.12;lz=2.57+j*.097
  hx=-2.86+j*.41;lx=1.54+j*.325;xi=-.87+j*.19;xo=.39+j*.19
  for x,y,jj in [(xi,hy,'高压'),(xo,ly,'低压')]:
   A.rod(jj+'套管中心导体',(x,y,1.64),(x,y,1.914),.044,'brass')
   for n in range(5):A.ring(jj+'套管绝缘环',x,y,1.67+n*.044,.072,.039,.024,'porcelain',count=24)
   A.port(jj+'套管接线端',x,y,1.924,.105)
  aa=(-3.10+j*.21,hy,.40);er=(hx,hy,hz);hn=(xi,hy,1.924)
  A.terminal('环网进线终端 '+ph,aa[0],aa[2],aa[1]); A.path(ph+' 环网进线',[aa,(aa[0],hy,1.22),(hx,hy,1.57),er],.067,'ac',high,endpoints=(ph+'cable',ph+'rmIn'))
  A.path(ph+' 环网母排',[(-3.23,hy,hz),er,(-1.71,hy,hz)],.066,'ac',high,endpoints=(ph+'rmL',ph+'rmR'))
  A.port(ph+' 环网分接',-1.71,hy,hz,.098)
  A.path(ph+' 环网变压器支路',[(-1.71,hy,hz),(-1.42,hy,hz),(xi,hy,hz),hn],.054,'ac',high,endpoints=(ph+'rmR',ph+'hv'))
  lo,hi=A.contact(ph+' 低压总进线触桥',lx,ly,1.60,low,c='out');A.path(ph+' 低压侧套管至进线',[(xo,ly,1.924),(xo,ly,2.10+j*.096),(1.24+j*.073,ly,2.10+j*.096),hi],.047,'out',B[2]+.62,endpoints=(ph+'lv',ph+'lvIn'))
  rr=(2.47+j*.26,ly,lz);dy=.23+j*.064
  A.path(ph+' 低压进线后至母排',[lo,(lx,ly,.99),(lx,dy,.99),(lx,dy,lz),(lx,ly,lz),rr],.059,'out',low,endpoints=(ph+'lvOut',ph+'lvBus'))
  A.port(ph+' 总母线出线取点',rr[0],rr[1],rr[2],.097)
 # Four representative three-phase outgoing tap sets. Each phase terminates in an insulated port.
 for i in range(4):
  ex=1.38+i*.51;A.b(f'馈线 {i+1:02}｜出线壳体',ex,.48,.40,.33,'edge',-.22,.23,r=.019)
  for j in range(3):
   ph='ABC'[j];y=-.377+j*.053;x=ex+(j-1)*.095;zz=2.57+j*.097;ly=-.17+j*.119
   r=(2.47+j*.26,ly,zz);e=(x,y,.34);tap=(x,y,zz)
   A.path(f'出线 {i+1:02} {ph} 相',[r,(r[0],y,zz),tap,e],.033,'out',low+.43+i*.23,endpoints=(ph+'lvBus',f'feeder{i+1}{ph}'))
   A.terminal(f'馈线 {i+1:02} {ph}端',x,.34,y)


def charger(A,count):
 B=A.B;t=B[1]+.70;conv=B[2]+1.12;out=B[3]+1.16
 A.base(-3.16,3.26);A.bay('AC 保护室',-2.87,-1.52);A.bay('六层功率架',-1.52,1.13);A.bay('DC 输出室',1.13,2.03)
 for j in range(3):
  x=-2.64+j*.315;y=-.18+j*.068;lo,hi=A.contact('AC 进线保护 '+str(j+1),x,y,1.60,t,c='ac');ss=(x,y,.41);A.terminal('AC 进线',x,.41,y)
  A.path(f'AC 保护前 {j+1}',[ss,lo],.046,'ac',B[1]+.23,endpoints=(f'grid{j}',f'acBefore{j}'))
  bx=-1.45+j*.102;b=(bx,y,2.54+j*.089)
  A.path(f'AC 保护后 {j+1}',[hi,(x,y,b[2]),b,(bx,y,.43)],.049,'ac',t,endpoints=(f'acAfter{j}',f'acDistributor{j}'))
 for i in range(6):
  z=.527+i*.356;A.rail(f'模块层 {i+1:02}',-1.47,1.07,z-.171,.42)
  if i>=count:
   A.b(f'盲板 {i+1:02}｜无端口',-.172,z,2.49,.289,'edge',-.106,.129,r=.016);A.screwgrid(-1.30,.97,z);continue
  A.b(f'功率模块 {i+1:02}｜铝壳底与板边',-.19,z,2.43,.292,'alu',.28,.24,r=.019)
  A.b(f'功率模块 {i+1:02}｜PCB',-.195,z,2.31,.218,'pcb',.125,.069)
  A.b(f'模块 {i+1:02}｜隔离功能分界',.04,z,.092,.235,'porcelain',.010,.232)
  A.b(f'模块 {i+1:02}｜高频磁性器件',-.19,z,.255,.193,'edge',-.032,.213,r=.023)
  for j in range(6):A.b('磁性件铜箔',-.288+j*.038,z,.016,.169,'cu',-.144,.019,r=.002)
  for j in range(3):
   bx=-1.45+j*.102;y=-.18+j*.068;zz=z-.084+j*.074;a=(-1.07,y,zz)
   A.path(f'模块 {i+1:02} AC {j+1}',[(bx,y,zz),a,(-.86,y,zz)],.024,'ac',t+i*.23,endpoints=(f'acTap{j}:{i}',f'modAC{i}:{j}'))
   A.port('模块 AC 端口',a[0],a[1],a[2],.054)
   A.b('共模滤波与保护',-.69+j*.096,z+.010,.063,.128,'black',.034,.11)
  for j in range(8):A.b('转换器散热器',.15+j*.026,z,.014,.180,'alu',.022,.125,r=.002)
  for j in range(3):
   o=A.ring('直流滤波电容',.47+j*.13,-.051,z,.049,.004,.139,'steel',count=20);o.rotation_euler[0]=pi/2
  for j,sg in enumerate(['+','−']):
   px=.90; bx=1.01+j*.108; y=-.153+j*.083;zz=z-.061+j*.122;a=(px,y,zz)
   A.path(f'模块 {i+1:02} DC {sg}',[(.764,y,zz),a,(bx,y,zz)],.031,'dc',conv+i*.17,endpoints=(f'modDC{i}:{j}',f'dcTap{j}:{i}'))
   A.port('模块 DC 端口 '+sg,px,y,zz,.061)
  A.lamp(f'模块 {i+1:02} 转换状态',.265,z+.096,'dc',conv+i*.17,y=-.205)
 for j,sg in enumerate(['+','−']):
  bx=1.01+j*.108;y=-.153+j*.083;b=(bx,y,2.62+j*.124)
  A.path(f'DC {sg} 汇流',[(bx,y,.39),b,(1.93,y,b[2])],.054,'dc',conv,endpoints=(f'dcBusLow{j}',f'dcBus{j}'))
  for i,gun in enumerate('AB'):
   x=1.38+i*.37+j*.144;yy=-.377+j*.090;zz=1.69-i*.72;xp=2.76+j*.15;zp=1.98-i*1.10;yp=-.32+j*.089
   a=(x,yy,zz+.26);e=(x,yy,zz-.17);close=out+i*.51
   # A separate contact per DC pole keeps + and − physically separated.
   lo,hi=A.contact(f'{gun} 路 DC {sg} 输出保护',x,yy,zz,close,c='dc')
   A.path(f'{gun} 路 DC {sg} 汇流分接',[(x,y,b[2]),(x,yy,b[2]),hi],.032,'dc',conv,endpoints=(f'dcBus{j}',f'gun{gun}before{j}'))
   a=(xp,yp,zp);jog=zz-.50-j*.058
   A.path(f'{gun} 路 DC {sg} 电缆与枪体导体',[lo,(x,yy,jog),(2.23+i*.13,yy,jog),(2.38+i*.09,yp,zp),a],.032,'dc',close,endpoints=(f'gun{gun}after{j}',f'vehicle{gun}{j}'))
   A.port(f'{gun} 枪 {sg}｜车辆受电触点',xp,yp,zp,.061)
 for i,gun in enumerate('AB'):
  z=1.98-i*1.10
  A.b(f'枪 {gun}｜截开的把手外壳',2.51,z-.06,.34,.215,'edge',-.054,.245,r=.040);A.b(f'枪 {gun}｜锁止件',2.52,z+.10,.18,.035,'alu',-.18,.08)
  A.b(f'车端 {gun}｜独立受电终点',2.92,z,.390,.59,'steel',.078,.38,r=.052)
  A.b(f'车端 {gun}｜枪座截面',2.82,z,.364,.182,'black',-.12,.14,r=.029)
  A.lamp(f'车端 {gun} 接通',3.04,z+.185,'dc',out+i*.51,y=-.36)


def make(k,c,s):
 A=Stage(k,c,s)
 if k in ['dry','oil']:transformer(A,k=='oil')
 elif k=='kyn28':kyn(A)
 elif k in ['blokset','mns']:feeder(A,k=='mns')
 elif k=='mdmax':mdmax(A)
 elif k=='substation':substation(A)
 else:charger(A,len(s['modules']))
 return {'product':k,'graph':A.graph,'events':A.events,'core':A.core,'stage_meshes':sum(o.type=='MESH' for o in c.objects),'opening_source_retained':True}
