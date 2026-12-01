"""Create a simple editable Word reference from the English card and tile copy."""
from pathlib import Path
from io import BytesIO
import json
from zipfile import ZipFile

from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'output/docx/Duck_Legion_Cards_and_Tiles_English.docx'
OUT.parent.mkdir(parents=True, exist_ok=True)
copy = json.loads((HERE / 'copy.en.json').read_text(encoding='utf-8'))
source = json.loads((HERE / 'copy.json').read_text(encoding='utf-8'))
copy['cards'][2]['heading'] = 'Deployment Synergy'
copy['cards'][9]['body'] = copy['cards'][9]['body'].replace('it returns to 6.', 'its base value returns to 6.')

doc = Document()
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = section.bottom_margin = Inches(0.65)
section.left_margin = section.right_margin = Inches(0.75)
normal = doc.styles['Normal']
normal.font.name = 'Calibri'
normal.font.size = Pt(11)
normal.font.color.rgb = RGBColor(0,0,0)
normal.paragraph_format.line_spacing = 1.08
normal.paragraph_format.space_after = Pt(5)
for style_name, size in [('Title',20),('Heading 1',16),('Heading 2',13)]:
    style = doc.styles[style_name]
    style.font.name = 'Calibri'
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0,0,0)
    style.font.bold = True
    style.paragraph_format.space_before = Pt(7 if style_name != 'Title' else 0)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.keep_with_next = True
    # Avoid inherited theme colors and title rules.
    rpr = style.element.get_or_add_rPr()
    color = rpr.find(qn('w:color'))
    if color is not None:
        for name in ['themeColor','themeTint','themeShade']:
            color.attrib.pop(qn('w:'+name),None)
    ppr = style.element.get_or_add_pPr()
    for borders in list(ppr.findall(qn('w:pBdr'))):
        ppr.remove(borders)

doc.core_properties.title = 'Duck Legion Card and Tile Mechanics'
doc.core_properties.subject = 'English card names, values and mechanics with artwork'
doc.core_properties.author = ''
doc.core_properties.comments = ''
doc.add_paragraph('Duck Legion Card and Tile Mechanics', 'Title')
doc.add_paragraph('Names, values and effects for 12 cards, four special tiles and the Boss warning state.')
doc.add_heading('Cards',level=1)

def add_image(path, name, height):
    with Image.open(path) as art:
        im = art.convert('RGBA')
        im.thumbnail((800,800),Image.Resampling.LANCZOS)
        background=Image.new('RGBA',im.size,(255,255,255,255))
        background.alpha_composite(im)
        stream=BytesIO()
        background.convert('RGB').save(stream,format='JPEG',quality=94,subsampling=0,optimize=True)
        stream.seek(0)
    p=doc.add_paragraph()
    p.paragraph_format.space_before=Pt(0)
    p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_with_next=True
    shape=p.add_run().add_picture(stream,height=Inches(height))
    shape._inline.docPr.set('descr',f'{name} artwork from Duck Legion')
    shape._inline.docPr.set('title',name)

def add_entry(item, original, is_card):
    doc.add_heading(item['name'],level=2)
    p=doc.add_paragraph()
    p.paragraph_format.keep_with_next=True
    p.paragraph_format.space_after=Pt(3)
    run=p.add_run(item['kind'].replace('UNIT CARD','Unit card').replace('SKILL CARD','Skill card').replace('ADDITIVE','Additive').replace('MULTIPLIER','Multiplier').replace('SINGLE RESOLUTION','Single resolution').replace('SPECIAL TILE','Special tile').replace('BOSS WARNING STATE','Boss warning state').replace(' / ',' - '))
    run.font.size=Pt(10)
    if is_card:
        p.add_run(f" | {item['valueLabel']}: {item['value']}").font.size=Pt(10)
    image_dir=ROOT / ('Assets/Art/卡面_改' if is_card else 'Assets/Art/Special Tiles')
    add_image(image_dir / original['file'],item['name'],1.25 if is_card else 1.15)
    p=doc.add_paragraph()
    p.paragraph_format.keep_together=True
    p.paragraph_format.space_after=Pt(9)
    p.add_run(item['heading']+'. ').bold=True
    p.add_run(item['body'])

for index,(item,original) in enumerate(zip(copy['cards'],source['cards'],strict=True)):
    if index and index % 3 == 0:
        doc.add_page_break()
    add_entry(item,original,True)
doc.add_page_break()
doc.add_heading('Tiles and Boss Warning',level=1)
for index,(item,original) in enumerate(zip(copy['grids'],source['grids'],strict=True)):
    if index and index % 3 == 0:
        doc.add_page_break()
    add_entry(item,original,False)
doc.save(OUT)

reopened=Document(OUT)
paragraph_text='\n'.join(p.text for p in reopened.paragraphs)
for entry in copy['cards']+copy['grids']:
    for field in ['name','heading','body']:
        assert entry[field] in paragraph_text,(entry['name'],field)
assert len(reopened.inline_shapes)==17
with ZipFile(OUT) as archive:
    document_xml=archive.read('word/document.xml').decode('utf-8')
    assert '<w:documentProtection' not in document_xml
    assert '<w:t>' in document_xml
print(json.dumps({'file':str(OUT),'editable_text':True,'entries':17,'images':17,'size_mb':round(OUT.stat().st_size/1024**2,2)}))
