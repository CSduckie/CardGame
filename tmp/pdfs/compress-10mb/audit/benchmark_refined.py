from pathlib import Path
import io,json,time
from pypdf import PdfReader
from PIL import Image

BASE=Path('E:/Portfolio-Card-Clone')
OUT=BASE/'tmp/pdfs/compress-10mb/audit'
src=BASE/'output/pdf/projects_updated_links/\u9879\u76ee1-4_\u94fe\u63a5\u66f4\u65b0.pdf'
r=PdfReader(src)
specs=[(3508,q,2) for q in (95,90,70,65,60,55,50)] + [(3508,90,0)] + [(3000,q,2) for q in (85,80,75,70,65)] + [(2800,80,2)]
variants={f'w{w}_q{q}_sub{s}':{'width':w,'quality':q,'subsampling':s,'image_bytes_by_page':[]} for w,q,s in specs}
result={'source':str(src),'variants':variants,'pages':[],'overlay_patches':[]}
started=time.time()
for pi,page in enumerate(r.pages):
    xobjs=page['/Resources']['/XObject'].get_object()
    page_info={'page':pi+1,'images':[]}
    main=None;overlay_bytes=0
    for name,ref in xobjs.items():
        x=ref.get_object()
        if x.get('/Subtype')!='/Image':continue
        w,h=int(x['/Width']),int(x['/Height'])
        info={'name':str(name),'size':[w,h],'filter':str(x.get('/Filter')),'color_space':str(x.get('/ColorSpace')),'bits':int(x['/BitsPerComponent']),'compressed_bytes':len(x._data)}
        if x.get('/SMask'):
            mask=x['/SMask'].get_object();raw=mask.get_data()
            info['alpha_range']=[min(raw),max(raw)];info['alpha_compressed_bytes']=len(mask._data)
        page_info['images'].append(info)
        if w==3508 and h==1240:
            assert x['/ColorSpace']=='/DeviceRGB' and int(x['/BitsPerComponent'])==8
            main=Image.frombytes('RGB',(w,h),x.get_data())
        else:
            overlay_bytes+=len(x._data)
            result['overlay_patches'].append({'page':pi+1,**info})
    assert main is not None
    resized={3508:main}
    for w in (3000,2800):
        resized[w]=main.resize((w,round(main.height*w/main.width)),Image.Resampling.LANCZOS)
    for key,v in variants.items():
        buf=io.BytesIO();resized[v['width']].save(buf,format='JPEG',quality=v['quality'],subsampling=v['subsampling'],optimize=True)
        v['image_bytes_by_page'].append(buf.tell()+overlay_bytes)
    result['pages'].append(page_info)
    print('DONE',pi+1,flush=True)
for key,v in variants.items():
    pp=v['image_bytes_by_page'];v['total_image_bytes']=sum(pp)
    v['project_image_bytes']=[sum(pp[a:b]) for a,b in [(0,11),(11,17),(17,23),(23,30)]]
result['elapsed_seconds']=round(time.time()-started,2)
(OUT/'image_encoding_refined.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
for k,v in variants.items():print(k,v['total_image_bytes'],v['project_image_bytes'],flush=True)
print('ALPHA_RANGES',sorted({tuple(i.get('alpha_range',[])) for p in result['pages'] for i in p['images']}),flush=True)
print('ELAPSED',result['elapsed_seconds'])
