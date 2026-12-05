"""Authored industrial components for the macro exhibits. Geometry in metres, Z up."""
import bpy, math, bmesh
from mathutils import Vector
from math import tau, pi, sin, cos
from spec import X

def empty(c,n,xyz,parent=None):
 o=bpy.data.objects.new(n,None);c.objects.link(o);o.parent=parent;o.location=xyz;return o

def sh(c,n,v,f,m,p,xyz=(0,0,0),smooth=False):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);c.objects.link(o);o.parent=p;o.location=xyz
 if m:me.materials.append(m)
 if smooth:
  for poly in me.polygons:poly.use_smooth=True
 return o

def block(c,n,p,xyz,d,m,r=.004):
 a,b,e=[x/2 for x in d];o=sh(c,n,[(-a,-b,-e),(a,-b,-e),(a,b,-e),(-a,b,-e),(-a,-b,e),(a,-b,e),(a,b,e),(-a,b,e)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,p,xyz)
 if r:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(r,min(d)*.23),segments=2,affect='EDGES');bm.to_mesh(o.data);bm.free()
 return o

def lathe(c,n,p,xyz,profile,m,span=(0,tau),count=64):
 full=abs(span[1]-span[0]-tau)<.001; num=count if full else count+1
 a=[span[0]+i/count*(span[1]-span[0]) for i in range(num)];N=len(profile)
 v=[(r*cos(t),r*sin(t),z) for t in a for r,z in profile];f=[]
 for i in range(count):
  j=(i+1)%num
  for k in range(N):l=(k+1)%N;f.append((i*N+k,j*N+k,j*N+l,i*N+l))
 if not full: f+=[tuple(reversed(range(N))),tuple((num-1)*N+k for k in range(N))]
 o=sh(c,n,v,f,m,p,xyz,True)
 for i,poly in enumerate(o.data.polygons):poly.use_smooth=i<len(f)-(0 if full else 2) and i%N in (0,2,4,6)
 return o

def ring(c,n,p,xyz,ro,ri,h,m,cut=(0,tau),count=56):
 w=min(.003,(ro-ri)*.21,h*.21);h*=.5
 return lathe(c,n,p,xyz,[(ro,-h+w),(ro-w,-h),(ri+w,-h),(ri,-h+w),(ri,h-w),(ri+w,h),(ro-w,h),(ro,h-w)],m,cut,count)

def rod(c,n,p,a,b,r,m,count=32):
 a,b=Vector(a),Vector(b);d=b-a;o=ring(c,n,p,(a+b)*.5,r,r*.002,d.length,m,count=count);o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');return o

def wire(c,n,p,pts,r,m):
 cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.resolution_u=9;cu.bevel_resolution=2;cu.bevel_depth=r;cu.use_fill_caps=True
 spline=cu.splines.new('BEZIER');spline.bezier_points.add(len(pts)-1)
 for q,v in zip(spline.bezier_points,pts):q.co=v;q.handle_left_type='AUTO';q.handle_right_type='AUTO'
 o=bpy.data.objects.new(n,cu);c.objects.link(o);o.parent=p;cu.materials.append(m);return o

def pos(o,rows):
 for t,xyz in rows:o.location=xyz;o.keyframe_insert(data_path='location',frame=1+round(t*30),group='机构曲线')

def visible(o,t1,t2,length):
 for t,s in [(0,.00003),(max(0,t1-.13),.00003),(t1,1),(t2,1),(min(length,t2+.13),.00003)]:
  if t>=length and t2>=length:s=1
  o.scale=[s]*3;o.keyframe_insert(data_path='scale',frame=1+round(t*30),group='信号可视')

def mkmat(n,c,metal=0,rough=.35,em=0):
 m=bpy.data.materials.get('展品／'+n)
 if m:return m
 m=bpy.data.materials.new('展品／'+n);m.use_nodes=True;m.diffuse_color=(*c,1);b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=em;return m

def make(key,c,s):
 L=s['length']; B=[b['t'] for b in s['beats']]; p=empty(c,'新建工程剖面展件', (X,0,0));p['note']='按功能关系重建的工业展示剖面；不是厂家内部尺寸或结构图'
 steel=mkmat('拉丝枪灰钢',(.095,.132,.165),.73,.32); dark=mkmat('石墨绝缘体',(.047,.058,.078),.11,.42); black=mkmat('微纹理复合材料',(.023,.033,.045),.02,.39); silver=mkmat('铝合金与银触面',(.62,.70,.76),.78,.29); cu=mkmat('拉丝铜',(.66,.26,.088),.76,.27); brass=mkmat('端子黄铜',(.67,.44,.15),.69,.27); enamel=mkmat('紫铜漆包层',(.50,.15,.041),.48,.30); paper=mkmat('哑光绝缘纸',(.66,.44,.21),.07,.51); ceramic=mkmat('氧化铝陶瓷',(.74,.79,.76),.035,.29); red=mkmat('环氧切面',(.37,.078,.039),.15,.41); pcb=mkmat('深绿电路板',(.028,.16,.11),.14,.44); cyan=mkmat('二次与直流信号',(.04,.62,.56),.10,.36,2.0); gold=mkmat('一次交流与热侧信号',(1,.34,.05),.07,.37,1.65); violet=mkmat('磁场及支路信号',(.33,.16,.95),.03,.36,2.1); blue=mkmat('冷却回流信号',(.088,.31,.9),.03,.35,1.9)
 b=lambda n,x,d,m,r=.004,q=p:block(c,n,q,x,d,m,r)
 a=lambda n,x,rr,ri,h,m,cut=(0,tau),q=p:ring(c,n,q,x,rr,ri,h,m,cut)
 z=lambda n,x,y,r,m,q=p:rod(c,n,q,x,y,r,m)
 w=lambda n,pts,r,m,q=p:wire(c,n,q,pts,r,m)
 if key=='dry':
  cut=(-.46,4.13);b('叠片压装底座',(0,0,.068),(.87,.62,.092),steel,.025)
  for h in [.14,.74]:
   for i in range(15): b('上下轭叠片',(-.008,i*.012-.084,h),(.72,.011,.077),steel if i%4 else silver,.001)
  for i in range(18):b('中央铁芯叠片',(i*.011-.094,0,.45),(.010,.159,.57),steel if i%4 else silver,.001)
  for i in [-1,1]: b('返回铁芯柱',(.365*i,.051,.45),(.078,.136,.57),steel)
  for i in range(27):
   t=.205+i*.0176
   a('内侧二次铜箔匝层',(0,0,t),.171,.141,.013,cu,cut)
   a('外侧一次铜箔层',(0,0,t),.272,.218,.013,enamel,cut)
  for j in [.169,.688]:
   a('绕组绝缘端圈',(0,0,j),.293,.138,.045,paper,cut)
  a('径向绝缘间隔',(0,0,.43),.205,.186,.50,paper,cut);a('浇注环氧切面',(0,0,.43),.304,.285,.50,red,cut)
  for x,y in [(.28,.18),(-.22,.18),(-.27,-.12),(.25,-.09)]: z('压装固定螺柱',(x,y,.105),(x,y,.78),.011,silver)
  f=w('铁芯磁通闭合路径（示意）',[(0,-.099,.17),(0,-.103,.68),(.22,-.090,.742),(.354,-.048,.65),(.354,-.048,.22),(.19,-.081,.15),(0,-.099,.17)],.006,violet);visible(f,B[2]+.75,B[3],L)
  for i in range(6):
   ob=a('交变磁通分段',(0,-.105,.245+.073*i),.014,.003,.014,violet)
   for j in range(5):
    t=B[2]+.8+j*1.25+i*.09
    if t<B[3]-.25:visible(ob,t,t+.27,L)
 elif key=='oil':
  b('剖视油箱底盘',(-.17,.08,.116),(.80,.54,.082),steel,.02);b('油箱背板',(-.22,.235,.43),(.61,.042,.66),steel);b('油箱侧壁',(-.49,.10,.43),(.035,.28,.66),steel)
  for i in range(18):a('浸油绕组匝',(-.285,.04,.221+i*.026),.157,.074,.022,cu,(-.32,4.30))
  for h in [.187,.741]:b('油箱夹持框',(-.222,.092,h),(.56,.35,.032),silver)
  for h in [.716,.186]:
   z('散热器横向汇流管',(.10,.044,h),(.42,.044,h),.034,silver)
   z('散热器法兰',(.12,.044,h),(.143,.044,h),.051,steel)
  for i in range(11):
   x=.115+i*.029;b('压合散热板',(x,.055,.452),(.019,.335,.50),steel if i%2 else silver,.007)
   for y in [-.083,-.02,.048,.12,.185]:z('片内竖向槽筋',(x,y,.22),(x,y,.68),.013,silver,)
  h=w('热油路径 · 上行',[(-.255,-.117,.225),(-.243,-.118,.55),(-.184,-.092,.716),(.111,-.072,.745),(.39,-.086,.713)],.008,gold);visible(h,B[2]+.5,L,L)
  h=w('回流路径 · 下行',[(.39,-.086,.713),(.43,-.118,.61),(.426,-.116,.26),(.27,-.122,.177),(-.10,-.119,.181),(-.255,-.117,.225)],.008,blue);visible(h,B[3]+.5,L,L)
 elif key=='kyn28':
  cut=(-.38,4.29);b('立柱安装座',(0,0,.080),(.50,.45,.125),steel,.022)
  for h in [.19,.686]: a('法兰端面',(0,0,h),.194,.121,.047,silver,cut)
  a('陶瓷外壳剖面',(0,0,.43),.172,.145,.48,ceramic,cut)
  a('内部屏蔽罩',(0,0,.493),.138,.122,.20,steel,cut)
  for i in range(5):a('陶瓷外部凸缘',(0,0,.278+.076*i),.189,.166,.018,ceramic,cut)
  z('固定铜导电杆',(0,0,.518),(0,0,.799),.047,cu)
  a('固定银铜触面',(0,0,.514),.087,.001,.024,silver);a('固定触面倒角',(0,0,.505),.081,.001,.011,dark)
  q=empty(c,'可动总成｜位移演示',(0,0,0),p)
  z('动触杆',(0,0,.206),(0,0,.401),.043,cu,q);a('动银铜触面',(0,0,.407),.084,.001,.023,silver,q=q)
  for i in range(12):a('不锈钢密封波纹管褶',(0,0,.234+i*.009),.071,.050,.006,silver,q=q)
  a('下部绝缘导向',(0,0,.214),.106,.067,.050,ceramic);z('机构推杆',(0,0,.085),(0,0,.195),.024,silver)
  pos(q,[(0,(0,0,0)),(B[2]+.95,(0,0,0)),(B[2]+2.25,(0,0,.081)),(B[4]+1.0,(0,0,.081)),(B[4]+2.45,(0,0,0)),(L,(0,0,0))])
  h=z('接触处导通标记',(0,-.061,.468),(0,-.061,.544),.005,cyan);visible(h,B[2]+2.25,B[4]+2.43,L)
 elif key in ('blokset','mns','mdmax','substation'):
  b('模制绝缘总底托',(0,.040,.11),(.82,.45,.095),steel,.025)
  b('绝缘背板',(0,.113,.431),(.72,.06,.58),black,.022)
  chamber=(key=='substation'); cap=(key=='mdmax')
  if chamber:b('环网柜剖面｜气箱框架',(0,.135,.49),(.86,.098,.58),silver,.025)
  for i,x in enumerate([-.24,0,.24]):
   b('相间隔弧挡板',(x-.109,.021,.443),(.022,.192,.53),dark,.008)
   for zz in [.272,.614]:
    b('相端子导电排',(x,-.038,zz),(.083,.15,.044),cu,.009)
    a('端子防松螺栓',(x,-.081,zz+.028),.023,.001,.017,silver)
   b('接触室绝缘托',(x,.032,.442),(.16,.142,.211),dark,.015)
   b('固定触片',(x,-.043,.455),(.089,.077,.021),silver,.004)
   for j in range(4):b('分隔栅片',(x,-.047,.503+j*.019),(.086,.066,.008),silver,.002)
  joint=empty(c,'三相共用的动触桥联动架',(0,0,0),p)
  z('三极不锈钢联动横轴',(-.31,-.097,.392),(.31,-.097,.392),.017,silver,joint)
  for x in [-.24,0,.24]:
   b('联动拨片',(x,-.103,.401),(.061,.054,.069),dark,.005,joint)
   b('动触桥',(x,-.051,.423),(.091,.073,.021),brass,.005,joint)
   a('动银触点',(x,-.072,.435),.027,.003,.010,silver,q=joint)
   if chamber:w('高压相绝缘引线',[(x,-.018,.619),(x+.028,-.075,.735),(x+.072,.0,.757)],.019,brass)
   if not cap:
    h=w('接通电位示意',[(x,-.116,.628),(x,-.124,.51),(x,-.124,.431),(x,-.109,.279)],.0038,cyan);visible(h,B[1 if chamber else 2]+2.3,L,L)
  st=B[3 if cap else 1 if chamber else 2];pos(joint,[(0,(0,0,-.033)),(st+1.1,(0,0,-.033)),(st+2.3,(0,0,.004)),(L,(0,0,.004))])
  if cap:
   for j,x in enumerate([-.29,-.095,.10,.295]):
    a('并联电容铝壳',(x,-.18,.19),.065,.001,.150,silver);a('电容绝缘顶盖',(x,-.18,.268),.059,.001,.022,dark)
    for dx in [-.018,.018]:a('电容连接端',(x+dx,-.18,.29),.010,.001,.027,brass)
    h=w('独立补偿支路',[(x,-.092,.455),(x,-.145,.385),(x,-.16,.323),(x,-.18,.30)],.004,violet);visible(h,st+2.3,L,L)
  if key=='blokset':
   p2=empty(c,'新建剖切电机',(X+3,0,0));cut=(-.47,4.07)
   def turn(o):o.rotation_mode='XYZ';o.rotation_euler.y=pi/2;return o
   def ar(n,x,ro,ri,l,m,cut=(0,tau),q=p2):return turn(ring(c,n,q,(x,0,.435 if q==p2 else 0),ro,ri,l,m,cut))
   block(c,'电机机脚',p2,(0,.025,.162),(.70,.47,.060),steel,.025)
   ar('切开外壳',0,.244,.223,.54,steel,cut);ar('切开定子',0,.218,.152,.45,dark,cut)
   for i in range(18):ar('散热筋',-.25+i*.029,.264,.243,.010,steel,cut)
   for x in [-.245,.245]:
    ar('端盖定位法兰',x,.272,.218,.045,silver,cut);ar('定子端部铜绕组',x,.213,.151,.054,cu,cut)
   q=empty(c,'电机转子总成', (0,0,.435),p2)
   ar('叠片转子',0,.132,.037,.47,steel,q=q);ar('端部短路环',.237,.134,.091,.021,cu,q=q)
   for i in range(12):
    theta=i*tau/12;rod(c,'转子导条',q,(-.221,.128*cos(theta),.128*sin(theta)),(.225,.128*cos(theta+.25),.128*sin(theta+.25)),.007,cu)
   ob=rod(c,'输出轴',q,(-.35,0,0),(.48,0,0),.042,silver);block(c,'轴端键槽示意',q,(.421,0,.041),(.07,.024,.011),dark)
   for i in range(41):
    t=B[3]+.6+(B[4]-B[3]-.6)*i/40;q.rotation_euler.x=i*pi/3;q.keyframe_insert(data_path='rotation_euler',frame=1+round(t*30))
 elif key.startswith('dc-'):
  b('压铸铝模块底盘',(0,.035,.137),(.90,.53,.043),steel,.012)
  for x in [-.435,.435]:b('抽拉滑轨',(x,.039,.226),(.025,.542,.18),silver,.009)
  b('背板',(0,.284,.242),(.87,.023,.218),dark);b('电路板',(0,.03,.171),(.82,.479,.019),pcb,.006)
  b('功率半导体冷板',(.01,.052,.215),(.31,.34,.066),silver,.006)
  for i in range(17):b('冷板鳍片',(-.14+i*.017,.046,.269),(.006,.34,.057),silver,.002)
  for x in [-.307,-.188,.189,.307]:
   for y in [-.102,.045,.185]:
    if x<-.2:a('交流滤波电感',(x,y,.238),.046,.013,.077,enamel)
    else:
     a('滤波电容铝壳',(x,y,.238),.041,.001,.091,black);a('滤波电容端面',(x,y,.285),.034,.001,.006,silver)
  for x in [-.292,0,.292]:
   q=empty(c,'风扇总成',(x,-.242,.228),p)
   o=ring(c,'风扇导流框',q,(0,0,0),.091,.079,.027,dark);o.rotation_euler.x=pi/2
   o=ring(c,'风扇轮毂',q,(0,0,0),.022,.001,.037,silver);o.rotation_euler.x=pi/2
   for j in range(7): Block=block(c,'曲面风扇叶片',q,(0,0,0),(.075,.006,.017),dark,.003);ang=j*tau/7;Block.location=(.047*cos(ang),-.007,.047*sin(ang));Block.rotation_euler.y=-ang-.16
  for x in [-.39,.39]:
   for y in [-.175,.175]:a('安装螺钉',(x,y,.185),.014,.001,.009,silver)
  for i in range(3):
   t=-.105+i*.032
   ob=w('交流侧铺铜脉络',[(-.417,t,.188),(-.36,t,.187),(-.275,t,.187),(-.192,t,.205)],.0038,gold);visible(ob,B[2]+1.0,L,L)
   ob=w('直流侧铺铜脉络',[(.158,t,.194),(.229,t,.189),(.368,t,.189),(.415,t,.195)],.0038,cyan);visible(ob,B[2]+2.0,L,L)
  cover=b('模块上盖',(.004,.029,.375),(.88,.514,.022),silver,.011)
  pos(cover,[(0,(.004,.029,.375)),(B[2]+.18,(.004,.029,.375)),(B[2]+1.3,(.035,.108,.489)),(B[2]+2.5,(.047,.432,.65)),(L,(.047,.432,.65))])
 return p
