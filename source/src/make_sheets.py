from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parent.parent/'验收'; shots=D/'截图'; out=D/'图板'; out.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23); title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',30); small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
keys={'dry':'三相干式变压器','oil':'三相油浸式变压器','kyn28':'KYN28-12 高压开关柜','blokset':'BlokSeT 低压开关柜','mns':'MNS 低压开关柜','mdmax':'MDmax 低压开关柜','substation':'箱式变电站','dc-charger-120':'120 kW 直流充电设备','dc-charger-180':'180 kW 直流充电设备'}
notes={
 'dry':'三柱及上下轭、交变方向、负载开路与闭合。','oil':'铁芯磁路与绝缘油循环分别表达，温油上行，冷油回流。',
 'kyn28':'先看开断间隙，再看闭合；开断后主母排侧不着色。','blokset':'同屏追踪母排、插接、接触器、出线和剖面电机。',
 'mns':'母线室、F09 功能单元、电缆室及外部负载。','mdmax':'右侧 F08 先投用，中间补偿随后并联投切。',
 'substation':'环网柜、整机变压器两侧套管、低压母排和四路出线。','dc-charger-120':'四模块参与变换、两块盲板不亮、双枪共享整机功率。',
 'dc-charger-180':'六模块参与变换，独立 A/B 输出，共享整机功率。'}
def paths(k):return sorted(shots.glob('desktop-'+k+'-*.png'),key=lambda f:float(f.stem.rsplit('-',1)[1]))
def paste(dst,p,box):
 im=Image.open(p).convert('RGB');im.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS);dst.paste(im,(box[0]+(box[2]-im.width)//2,box[1]+(box[3]-im.height)//2))
def sheet(name,files,labels,fw=535,fh=400,cols=3,heading=None):
 rows=(len(files)+cols-1)//cols; W=cols*(fw+22)+22;H=98+rows*(fh+54);im=Image.new('RGB',(W,H),'#101a26');dr=ImageDraw.Draw(im);dr.text((26,17),heading or name,font=title,fill='#f0e8da');dr.text((29,59),'画面取自新版网页实际播放｜同一套 Blender 动画资产',font=small,fill='#8aa5ba')
 for i,(p,l) in enumerate(zip(files,labels)):
  x=(i%cols)*(fw+22)+22;y=89+(i//cols)*(fh+54);dr.rectangle((x-1,y-1,x+fw,y+fh),fill='#1a2938',outline='#536779');paste(im,p,(x,y,fw,fh));dr.text((x+1,y+fh+8),l,font=small,fill='#c9d8df')
 im.save(out/(name+'.png'),optimize=True)
sets={k:paths(k) for k in keys}; done=[k for k,p in sets.items() if len(p)>=5]
sheet('九款片尾总览',[sets[k][-1] for k in done],[keys[k] for k in done]);
small_paths=[next((p for p in reversed(sorted(shots.glob('mobile-'+k+'-*.png'),key=lambda f:float(f.stem.rsplit('-',1)[1])))),None) for k in done]
if all(small_paths):sheet('小屏复检',small_paths,[keys[k] for k in done],320,444)
for k in done:
 p=sets[k];sheet(k+' 逐镜复检',p,[f'{keys[k]} · {x.stem.rsplit("-",1)[1]} 秒' for x in p],500,375,heading=keys[k]+'｜逐镜复检')
if len(sets['dry'])>=8:
 p=sets['dry'];q=[p[2],p[3],p[5],p[6]];sheet('干式变压器对照',q,['磁通相位 A','半周期后反向','有感应电压，负载开路','三极合闸，负载接通'],620,467,2)
if len(sets['kyn28'])>=7:
 p=sets['kyn28'];sheet('KYN28断口对照',[p[2],p[3],p[5]],['极柱开断，母排侧不亮','触头闭合，母排侧点亮','重新开断，母排侧熄灭'],520,390,3)
