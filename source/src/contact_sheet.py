from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageOps
r=Path('工作原理·商业重制')/'验收'; f='C:/Windows/Fonts/msyh.ttc'; fb='C:/Windows/Fonts/msyhbd.ttc'; font=lambda p,n:ImageFont.truetype(p,n)
img=Image.new('RGB',(1680,1332),'#10171e'); d=ImageDraw.Draw(img)
d.text((42,24),'配电设备／九款原理剖面',font=font(fb,42),fill='#e5ecf2');d.text((44,83),'BLENDER 5.3   /   CYCLES 原理示意关键帧   /   01—09',font=font(f,20),fill='#92b5c9')
models=[('dry','三相干式变压器','同心绕组、绝缘层与叠片铁芯'),('oil','三相油浸式变压器','散热片与油的自然循环'),('kyn28','KYN28-12 高压开关柜','真空灭弧室触面与波纹管'),('blokset','BlokSeT 低压开关柜','电机转子与端部绕组'),('mns','MNS 低压开关柜','F09 馈线断路器与联动轴'),('mdmax','MDmax 低压开关柜','投切接触器与并联电容组'),('substation','箱式变电站','高压室环网柜支路切面'),('dc-charger-120','120 kW 直流充电设备','功率模块切面／四模块机型'),('dc-charger-180','180 kW 直流充电设备','功率模块切面／六模块机型')]
for i,(k,name,cap) in enumerate(models):
 x=42+(i%3)*540;y=130+(i//3)*394
 d.rounded_rectangle((x,y,x+516,y+375),radius=7,fill='#1b252e',outline='#31424d',width=1)
 shot=ImageOps.fit(Image.open(r/'棚拍关键帧'/f'{k}.png').convert('RGB'),(512,298),centering=(.5,.49)); img.paste(shot,(x+2,y+2))
 d.text((x+15,y+310),f'{i+1:02d}',font=font(fb,20),fill='#72c7cf');d.text((x+61,y+304),name,font=font(fb,25),fill='#e7eef5');d.text((x+61,y+340),cap,font=font(f,17),fill='#9fbbc9')
img.save(r/'九款Blender关键帧总览.jpg',quality=93,subsampling=0)
