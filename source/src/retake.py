from pathlib import Path
import asyncio,json,sys, subprocess as sp, edge_tts
from statistics import mean
D=Path(__file__).resolve().parent; O=D.parent; tmp=O/'制作缓存'; tmp.mkdir(exist_ok=True)
from voice import ff,duration,take
N=json.loads((D/'narration.json').read_text('utf-8-sig'));T=json.loads((D/'timing.json').read_text('utf8'))
new={
'dry':{0:'一台干式变压器，为什么没有把两侧电路直接接在一起？把三相一起剖开，沿着铁芯看。',2:'沿着铁芯看，从三根芯柱到上下铁轭，磁通在铁芯里面闭合。紫色箭头交替换向，表示磁通，不是电流。'},
'kyn28':{2:'看中间三只真空极柱。动触杆同时抬起，触面贴合，母排侧才接通。断路器手车一直留在工作位置。'},
'blokset':{1:'主母排先连到垂直分配母排，再通过三组一次插接件，接到这一层固定在位的抽屉。'},
'dc-charger-120':{2:'就地剖开功率模块。左侧接入交流，右侧送出直流，四只模块分别汇入直流侧。'},
'dc-charger-180':{2:'看在位剖开的模块。左侧接入交流，右侧送出直流，六只模块从各自支路汇流。'},
}
async def record(k,items):
 raws=await asyncio.gather(*(take(k,i,text) for i,text in items.items()));audio=O/'web'/'VOICE'/f'{k}.mp3'; orig=O.parent/'工作原理·商业重制'/'web'/'VOICE'/f'{k}.mp3';inputs=[]
 for i,c in enumerate(T[k]['cues']):
  seg=tmp/f'v2-{k}-{i}.wav';span=c['end']-c['start']
  if i not in items:ff('-ss',c['start'],'-i',orig,'-t',span,'-af',f'apad=whole_dur={span}',seg)
  else:
   N[k][i]=items[i];w,dt=raws[list(items).index(i)];pad=c['spoken']-c['start'];speed=max(.91,dt/(span-pad-.63)); assert speed<1.34,(k,i,speed)
   ff('-i',w,'-af',f'atempo={speed},adelay={round(pad*1000)}:all=1,apad=whole_dur={span}','-t',span,seg);c['speechEnd']=round(c['spoken']+dt/speed,2)
  inputs+=['-i',seg]
 ff(*inputs,'-filter_complex',''.join(f'[{i}:a]' for i in range(5))+'concat=n=5:v=0:a=1,loudnorm=I=-17:LRA=7:TP=-1.5','-ar',48000,'-ac',1,'-b:a','112k',audio)
 print('VOICE_RETAKE',k,list(items),duration(audio),flush=True)
async def main():
 await asyncio.gather(*(record(k,items) for k,items in new.items() if not sys.argv[1:] or k in sys.argv[1:]))
 (D/'narration.json').write_text(json.dumps(N,ensure_ascii=False,indent=2),encoding='utf8'); (D/'timing.json').write_text(json.dumps(T,ensure_ascii=False,indent=2),encoding='utf8')
asyncio.run(main())
