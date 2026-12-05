from pathlib import Path
import asyncio, json, subprocess as sp, os, edge_tts
D=Path(__file__).resolve().parent; R=D.parent; CACHE=R/'制作缓存'; OUT=R/'web'/'VOICE'
S=json.loads((D/'narration.json').read_text('utf-8-sig')); C=asyncio.Semaphore(3)

def ff(*args):
 return sp.check_output(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],stderr=sp.STDOUT)
def duration(f):return float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(f)]))
async def take(k,i,text):
 f=CACHE/f'{k}-{i}.mp3'; w=CACHE/f'{k}-{i}.wav'
 async with C:
  if not f.exists() or f.stat().st_size<1500:
   for retry in range(4):
    try:
     await edge_tts.Communicate(text,'zh-CN-YunyangNeural',rate='-5%',pitch='-2Hz').save(str(f));break
    except Exception:
     f.unlink(missing_ok=True)
     if retry==3: raise
     await asyncio.sleep(retry+1)
  ff('-i',f,'-af','silenceremove=start_periods=1:start_duration=0.045:start_threshold=-49dB,areverse,silenceremove=start_periods=1:start_duration=0.06:start_threshold=-50dB,areverse,highpass=f=66,acompressor=threshold=-17dB:ratio=1.65:attack=12:release=155:makeup=1.1','-ar',48000,'-ac',1,w)
  return w, duration(w)
async def key(k,story):
 raws=await asyncio.gather(*(take(k,i,t) for i,t in enumerate(story)))
 sections=[]; cues=[]; time=0
 for i,(raw,dt) in enumerate(raws):
  pad=.7 if i==0 else .46 if i<4 else .40
  span=max(7.0,round((dt+pad+(1.3 if i==4 else .97))*2+.499)/2)
  dst=CACHE/f'{k}-{i}-pad.wav'
  ff('-i',raw,'-af',f'adelay={int(pad*1000)}:all=1,apad=whole_dur={span}','-t',span,dst)
  cues.append({'start':time,'spoken':round(time+pad,2),'speechEnd':round(time+pad+dt,2),'end':time+span});time+=span;sections.append(dst)
 inputs=[a for f in sections for a in ('-i',f)]
 ff(*inputs,'-filter_complex', ''.join(f'[{i}:a]' for i in range(len(sections)))+f'concat=n={len(sections)}:v=0:a=1,loudnorm=I=-17:LRA=7:TP=-1.5','-ar',48000,'-ac',1,'-codec:a','libmp3lame','-b:a','112k',OUT/f'{k}.mp3')
 print('VOICE_OK',k,time,flush=True);return k,{'cues':cues,'length':time,'voice':'zh-CN-YunyangNeural'}
async def main():
 OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(exist_ok=True)
 v=dict(await asyncio.gather(*(key(k,s) for k,s in S.items())))
 (D/'timing.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':asyncio.run(main())
