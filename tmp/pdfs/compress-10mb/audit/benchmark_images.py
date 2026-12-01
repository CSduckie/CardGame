from pathlib import Path
import io
import json
import time
from pypdf import PdfReader
from PIL import Image

BASE = Path('E:/Portfolio-Card-Clone')
SOURCE = BASE / 'output/pdf/projects_updated_links'
OUT = BASE / 'tmp/pdfs/compress-10mb/audit'
OUT.mkdir(parents=True, exist_ok=True)
combined = SOURCE / '\u9879\u76ee1-4_\u94fe\u63a5\u66f4\u65b0.pdf'
result = {'source':str(combined), 'sources':[], 'pages':[], 'variants':{}}
for path in sorted(SOURCE.glob('*.pdf')):
    rr=PdfReader(path)
    result['sources'].append({'file':path.name,'bytes':path.stat().st_size,'pages':len(rr.pages)})
    print('SOURCE',path.name,path.stat().st_size,len(rr.pages),flush=True)
r=PdfReader(combined)
for q in (85,80,75):
    for sub in (0,2):
        result['variants'][f'q{q}_sub{sub}']={'quality':q,'subsampling':sub,'total_jpeg_bytes':0,'page_jpeg_bytes':[]}
started=time.time()
for pi,page in enumerate(r.pages):
    uris=[]
    for ar in page.get('/Annots',[]):
        a=ar.get_object(); action=a.get('/A')
        if action:
            action=action.get_object()
            if action.get('/URI'):
                uris.append({'uri':str(action.get('/URI')),'rect':[float(v) for v in a.get('/Rect',[])]})
    data={'page':pi+1,'mediabox':[float(v) for v in page.mediabox], 'uris':uris,'images':[]}
    totals={k:0 for k in result['variants']}
    for ii,img_obj in enumerate(page.images):
        im=img_obj.image
        entry={'name':img_obj.name,'width':im.width,'height':im.height,'mode':im.mode,'source_image_bytes':len(img_obj.data)}
        data['images'].append(entry)
        if im.mode!='RGB':
            im=im.convert('RGB')
        for key,v in result['variants'].items():
            buf=io.BytesIO()
            im.save(buf,format='JPEG',quality=v['quality'],subsampling=v['subsampling'],optimize=True)
            n=buf.tell();totals[key]+=n
    for key,n in totals.items():
        result['variants'][key]['total_jpeg_bytes']+=n
        result['variants'][key]['page_jpeg_bytes'].append(n)
    result['pages'].append(data)
    print('PAGE',pi+1,[(z['width'],z['height'],z['mode']) for z in data['images']],totals,flush=True)
result['elapsed_seconds']=round(time.time()-started,2)
(OUT/'image_encoding_benchmark.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('TOTALS', {k:v['total_jpeg_bytes'] for k,v in result['variants'].items()},'SECONDS',result['elapsed_seconds'],flush=True)
