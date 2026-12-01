from pathlib import Path
from io import BytesIO
import json
import zlib
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, NumberObject
import pypdfium2 as pdfium

ROOT = Path('E:/Portfolio-Card-Clone')
SOURCE = ROOT/'output/pdf/projects_updated_links/项目1-4_链接更新.pdf'
TEMP = ROOT/'tmp/pdfs/compress-10mb'
OUT = ROOT/'output/pdf/under_10MB'
OUT.mkdir(parents=True,exist_ok=True)
LIMIT = 10_000_000
reader = PdfReader(SOURCE)
JPEG_CACHE = {}
GROUPS = [
    ('项目1_Severed_Intelligence_10MB以内.pdf',0,11,3508,90),
    ('项目2_LiDAR_Like_10MB以内.pdf',11,17,3508,95),
    ('项目3_Duck_Legion_10MB以内.pdf',17,23,3508,95),
    ('项目4_Life_in_the_Mirror_10MB以内.pdf',23,30,3508,95),
    ('项目1+2_10MB以内.pdf',0,17,3508,75),
    ('项目3+4_10MB以内.pdf',17,30,3508,90),
    ('项目1-4_合并版_10MB以内.pdf',0,30,2800,72),
]

def source_links(page):
    return sorted(str(ref.get_object().get('/A',{}).get('/URI'))
                  for ref in page.get('/Annots',[])
                  if ref.get_object().get('/Subtype') == '/Link')

def image_object(page):
    images = [(name,ref.get_object()) for name,ref in page['/Resources'].get('/XObject',{}).items()
              if ref.get_object().get('/Subtype') == '/Image' and ref.get_object().get('/Width',0)>3000]
    assert len(images) == 1
    return images[0]

def jpeg_for(page_index,width,quality):
    key = (page_index,width,quality)
    if key not in JPEG_CACHE:
        _, obj = image_object(reader.pages[page_index])
        assert obj['/ColorSpace'] == '/DeviceRGB' and obj['/BitsPerComponent'] == 8
        im = Image.frombytes('RGB',(int(obj['/Width']),int(obj['/Height'])),obj.get_data())
        obj.decoded_self = None
        if im.width != width:
            resized = im.resize((width,round(im.height*width/im.width)),Image.Resampling.LANCZOS)
            im.close()
            im = resized
        output = BytesIO()
        im.save(output,format='JPEG',quality=quality,subsampling=2,optimize=True)
        JPEG_CACHE[key] = (output.getvalue(),im.size)
        im.close()
    return JPEG_CACHE[key]

reports = []
for filename,first,end,width,quality in GROUPS:
    destination = OUT/filename
    if destination.exists():
        raise FileExistsError(destination)
    writer = PdfWriter()
    writer.append(reader,pages=(first,end),import_outline=False)
    for local_index,page in enumerate(writer.pages):
        source_index = first+local_index
        _,obj = image_object(page)
        encoded,size = jpeg_for(source_index,width,quality)
        if obj.get('/SMask') is not None:
            mask = obj['/SMask'].get_object()
            raw_mask = mask.get_data()
            values = np.frombuffer(raw_mask,dtype=np.uint8)
            if values.min() == 255:
                obj.pop(NameObject('/SMask'))
            elif size != (int(mask['/Width']),int(mask['/Height'])):
                mask_image=Image.frombytes('L',(int(mask['/Width']),int(mask['/Height'])),raw_mask)
                mask_image=mask_image.resize(size,Image.Resampling.LANCZOS)
                mask._data=zlib.compress(mask_image.tobytes(),9)
                mask[NameObject('/Width')]=NumberObject(size[0])
                mask[NameObject('/Height')]=NumberObject(size[1])
                mask[NameObject('/Filter')]=NameObject('/FlateDecode')
                mask.decoded_self=None
                mask_image.close()
        obj._data = encoded
        obj.decoded_self = None
        obj[NameObject('/Width')] = NumberObject(size[0])
        obj[NameObject('/Height')] = NumberObject(size[1])
        obj[NameObject('/Filter')] = NameObject('/DCTDecode')
        obj.pop(NameObject('/DecodeParms'),None)
    writer.compress_identical_objects(remove_duplicates=True,remove_unreferenced=True)
    with destination.open('wb') as handle:
        writer.write(handle)
    writer.close()
    assert destination.stat().st_size < LIMIT, (filename,destination.stat().st_size)

    check = PdfReader(destination)
    assert len(check.pages) == end-first
    pdf = pdfium.PdfDocument(destination)
    all_links=[]
    for local_index,page in enumerate(check.pages):
        original = reader.pages[first+local_index]
        assert list(page.mediabox) == list(original.mediabox)
        assert page.extract_text() == original.extract_text()
        assert source_links(page) == source_links(original)
        all_links.extend(source_links(page))
        render_page = pdf[local_index]
        bitmap = render_page.render(scale=0.4)
        pixels = bitmap.to_numpy()
        assert pixels.std() > 3, ('Blank or broken page',filename,local_index)
        bitmap.close()
        render_page.close()
    pdf.close()
    report = {'file':str(destination),'source_pages':[first+1,end],
              'pages':end-first,'bytes':destination.stat().st_size,
              'decimal_MB':round(destination.stat().st_size/1e6,3),
              'image_width':width,'jpeg_quality':quality,'links':all_links,
              'all_pages_rendered':True,'within_10MB':True}
    reports.append(report)
    print(json.dumps(report,ensure_ascii=True),flush=True)

combined = OUT/GROUPS[-1][0]
for index,source_page in enumerate([1,13,17,19,24,30],1):
    subprocess.run([shutil.which('pdftoppm'),'-f',str(source_page),'-l',str(source_page),
                    '-singlefile','-scale-to','1600','-png',str(combined),str(TEMP/f'qa_{index}')],
                   check=True,capture_output=True)
sheet = Image.new('RGB',(1640,6*325+20),'#eeeeee')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for index,source_page in enumerate([1,13,17,19,24,30],1):
    with Image.open(TEMP/f'qa_{index}.png') as im:
        im.thumbnail((1600,283),Image.Resampling.LANCZOS)
        y=20+(index-1)*325
        sheet.paste(im,(20,y))
        draw.text((20,y+287),f'Combined compressed PDF - page {source_page}',font=font,fill='#222222')
sheet.save(TEMP/'Compressed_Preview.jpg',quality=94)
(TEMP/'Verification.json').write_text(json.dumps({'all_passed':True,'limit_bytes':LIMIT,'files':reports},indent=2,ensure_ascii=False),encoding='utf-8')
print('All seven PDFs are below 10,000,000 bytes; pages and link destinations verified.')
