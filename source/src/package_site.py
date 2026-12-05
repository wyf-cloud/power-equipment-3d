from pathlib import Path
import argparse, base64, hashlib, json, re, shutil, subprocess
from spec import P, STYLES

src=Path(__file__).resolve().parent
out=src.parent
work=out.parent
published=work/'GitHub发布_power-equipment-3d'
mods=work/'商业级产品重建'/'web-v2-src'/'node_modules'
parser=argparse.ArgumentParser()
parser.add_argument('--pilot',action='store_true')
a=parser.parse_args()
def dump(val):return json.dumps(val,ensure_ascii=False,separators=(',',':'))
products={}
for key, story in P.items():
    if a.pilot and key not in ['dry','blokset']:continue
    f=out/'web'/'PRINCIPLE'/f'{key}.glb'
    products[key]={**story,'sha':hashlib.file_digest(f.open('rb'),'sha256').hexdigest()[:16],'voiceSha':hashlib.file_digest((out/'web'/'VOICE'/story['voice']).open('rb'),'sha256').hexdigest()[:16]}
(src/'manifest.generated.js').write_text('export const products='+dump(products)+';\nexport const styles='+dump(STYLES)+';\n',encoding='utf8')
bundle=subprocess.check_output(['node',str(src/'bundle.cjs'),str(mods),str(src/'principle.js')]).decode('utf8')
css='\n'.join((src/f).read_text('utf8') for f in ('principle.css','fullscreen.css'))
baseline=(published/'index.html').read_text('utf8')
assert baseline.count('</body>')==1 and baseline.count('</head>')==1
def enhance(html,packed=''):
    html=html.replace('</head>',f'<style id="principle-styles">\n{css}\n</style>\n</head>')
    bundle_text=bundle.replace('</script','<\\/script')
    return html.replace('</body>',f'{packed}\n<script>\n{bundle_text}\n</script>\n</body>')
for f in (published/'GLB').glob('*.glb'):
    dest=out/'web'/'GLB'/f.name;dest.parent.mkdir(exist_ok=True);shutil.copy2(f,dest)
(out/'web'/'index.html').write_text(enhance(baseline),encoding='utf-8',newline='\n')
# The published viewer fetches by data-url and does not handle packed slots.
# Replace only that byte-loading expression in the single-file mode.
old='t=ue(e.slot),n=new URL(t.dataset.url,document.baseURI),s=await fetch(n);if(!s.ok)throw new Error(`模型加载失败：${n.pathname}（HTTP ${s.status}）`);let {scene:r}=await new Bl().parseAsync(await s.arrayBuffer(),"");'
new='t=ue(e.slot),packed=t.textContent.trim(),bytes=(Uint8Array.fromBase64?Uint8Array.fromBase64(packed):Uint8Array.from(atob(packed),v=>v.charCodeAt(0))).buffer;let {scene:r}=await new Bl().parseAsync(bytes,"");'
assert baseline.count(old)==1,'published byte loader changed'
html=baseline.replace(old,new)
slot=re.compile(r'(<script id="[\w-]+" type="application/octet-stream") data-url="\./GLB/([\w-]+\.glb)\?v=[\w]+"></script>')
assert len(slot.findall(html))==9
# Stream base64 one slot at a time. Do not concatenate the whole packed page in memory.
html=enhance(html,'<!-- PRINCIPLE_PACKED_SLOTS -->')
offline=out/'配电设备3D展示_原理复检_离线版.html'
packed_tmp=offline.with_suffix('.html.tmp')
with packed_tmp.open('w',encoding='utf8',newline='\n') as h:
    before,after=html.split('<!-- PRINCIPLE_PACKED_SLOTS -->')
    pos=0
    for m in slot.finditer(before):
        h.write(before[pos:m.start()]);h.write(m[1]+'>');h.write(base64.b64encode((published/'GLB'/m[2]).read_bytes()).decode('ascii'));h.write('</script>');pos=m.end()
    h.write(before[pos:]);
    for key in products:
        h.write(f'<script id="principle-bytes-{key}" type="application/octet-stream">');h.write(base64.b64encode((out/'web'/'PRINCIPLE'/f'{key}.glb').read_bytes()).decode('ascii'));h.write('</script>\n')
        h.write(f'<script id="voice-bytes-{key}" type="application/octet-stream">');h.write(base64.b64encode((out/'web'/'VOICE'/products[key]['voice']).read_bytes()).decode('ascii'));h.write('</script>\n')
    h.write(after)
packed_tmp.replace(offline)
print('PACKAGED',list(products),(out/'web'/'index.html').stat().st_size,(out/'配电设备3D展示_原理复检_离线版.html').stat().st_size)

