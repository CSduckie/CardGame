"""Render exact project source excerpts as readable portfolio PNGs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib
import json
import re
import textwrap
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/code-images'
OUT.mkdir(parents=True, exist_ok=True)
MAP = 'Assets/Scripts/MonoBehaviour/Room/MapGenerator.cs'
BOARD = 'Assets/Scripts/GameBoard/GameBoardController.cs'
SPECS = [
    dict(stem='01_地图生成_房间布局', title='地图生成：按列布置房间', group='MAP GENERATION',
         file=MAP, start=71, end=107,
         subtitle='读取每列配置，随机确定房间数量；按高度分布房间，并为中间列加入横向偏移。',
         note='重点：整数 Random.Range 不包含上限；首列与末列不加入随机横向偏移。',
         focus={75, 79, 87, 99, 102, 104, 107}),
    dict(stem='02_路线连接_补全节点', title='路线连接：补全遗漏节点', group='MAP CONNECTIONS',
         file=MAP, start=135, end=155,
         subtitle='先为前一列的每个房间连线，再给后一列尚未被连接的房间补线。',
         note='重点：保证前列有出路、后列有来路；这里不负责消除路线交叉。',
         focus={138, 143, 144, 150, 152}),
    dict(stem='03_路线连接_记录与绘制', title='路线连接：记录关系与绘制路线', group='MAP CONNECTIONS',
         file=MAP, start=157, end=178,
         subtitle='随机选择目标，把连接关系写入 linkTo，再用 LineRenderer 绘制两个房间之间的路线。',
         note='重点：check 用于反向补线，保存的 linkTo 方向仍然是前一列指向后一列。',
         focus={161, 165, 169, 173, 174, 175}),
    dict(stem='04_卡牌计算_基础值与列修正', title='卡牌计算：基础数值与列修正', group='CARD CALCULATION',
         file=BOARD, start=87, end=117,
         subtitle='从基础攻击与成长修正重新计算，应用所在列的加法或乘法，再处理特殊地格。',
         note='重点：每列重新计算，不累加上一列结果；isIgnoreModifier 可跳过数值覆盖。',
         focus={93, 96, 98, 102, 106, 108, 112, 115}),
    dict(stem='05_回合结算_总伤害', title='回合结算：合并加法与倍率', group='DAMAGE CALCULATION',
         file=BOARD, start=135, end=172,
         subtitle='分别累加加法卡与倍率卡，加入临时加成后扣除敌人生命，并清空临时数值。',
         note='总伤害 =（加法卡合计 + 临时加值）×（1 + 倍率卡合计 + 临时倍率）',
         focus={139, 140, 148, 150, 154, 160, 165, 168, 169}),
]

FONT_DIR = Path('C:/Windows/Fonts')
CN = lambda size: ImageFont.truetype(str(FONT_DIR/'msyh.ttc'), size)
CN_B = lambda size: ImageFont.truetype(str(FONT_DIR/'msyhbd.ttc'), size)
MONO = lambda size: ImageFont.truetype(str(FONT_DIR/'consola.ttf'), size)
f_title, f_copy, f_note = CN_B(58), CN(34), CN(34)
f_label, f_path, f_code, f_cn_code, f_num = MONO(28), MONO(28), MONO(36), CN(34), MONO(30)
W, PAD, CODE_X, LINE_H = 3000, 64, 210, 54
KEYWORDS = set('public private protected void int float bool var new for foreach in if else return true false null'.split())
TOKEN = re.compile(r'//.*|"(?:\\.|[^"\\])*"|\b\d+(?:\.\d+)?f?\b|\b[A-Za-z_]\w*\b|[^\w\s]|\s+')
COLORS = dict(text='#dee5ee', keyword='#c6a0f6', comment='#95ad9c', number='#f3bc81', method='#89dceb', string='#b8d59d')

def mixed_width(s):
    return sum((f_cn_code if ord(ch)>127 else f_code).getlength(ch) for ch in s)

def draw_mixed(draw, pos, text, color):
    x,y=pos
    baseline=y+max(f_code.getmetrics()[0],f_cn_code.getmetrics()[0])
    for ch in text:
        font=f_cn_code if ord(ch)>127 else f_code
        draw.text((x,baseline),ch,font=font,fill=color,anchor='ls')
        x+=font.getlength(ch)
    return x

def wrap_copy(draw, text, font, width):
    result=[];line=''
    for ch in text:
        if draw.textlength(line+ch,font=font)>width:
            result.append(line);line=ch
        else:line+=ch
    if line:result.append(line)
    return result

manifest=[]
for idx,spec in enumerate(SPECS,1):
    path=ROOT/spec['file'];raw=path.read_text(encoding='utf-8-sig').splitlines()
    source=raw[spec['start']-1:spec['end']]
    # Whitespace-only dedent for display; preserve all original tokens/comments.
    excerpt=textwrap.dedent('\n'.join(source)).splitlines()
    assert len(excerpt)==len(source)
    assert all(a.lstrip()==b.lstrip() for a,b in zip(source,excerpt))
    assert max(map(mixed_width,excerpt)) < W-CODE_X-PAD-44
    top=294;header_h=124;body_y=top+header_h
    panel_bottom=body_y+len(excerpt)*LINE_H+28
    im=Image.new('RGB',(W,panel_bottom+205),'#f8f8f6');d=ImageDraw.Draw(im)
    d.rounded_rectangle((PAD,45,PAD+62,108),radius=13,fill='#237e88')
    d.text((PAD+14,58),f'{idx:02}',font=f_label,fill='white')
    d.text((PAD+88,60),spec['group'],font=f_label,fill='#276d76')
    d.text((PAD,135),spec['title'],font=f_title,fill='#17212d',anchor='lt')
    d.text((PAD,222),spec['subtitle'],font=f_copy,fill='#485360',anchor='lt')
    assert d.textlength(spec['subtitle'],font=f_copy)<W-PAD*2
    d.rounded_rectangle((PAD,top,W-PAD,panel_bottom),radius=23,fill='#161e2b')
    d.text((PAD+32,top+23),Path(spec['file']).name,font=MONO(34),fill='#eaf2f5',anchor='lt')
    line_info=f"C#  |  L{spec['start']}-L{spec['end']}  |  SOURCE EXCERPT"
    d.text((W-PAD-32,top+27),line_info,font=f_label,fill='#89a2b8',anchor='rt')
    d.text((PAD+32,top+78),spec['file'],font=f_path,fill='#91a0b4',anchor='lt')
    d.line((PAD+26,body_y-10,W-PAD-26,body_y-10),fill='#2d394a',width=2)
    for n,line in enumerate(excerpt):
        number=spec['start']+n;y=body_y+n*LINE_H
        if number in spec['focus']:
            d.rectangle((PAD+3,y-1,W-PAD-3,y+LINE_H-1),fill='#203b49')
            d.rectangle((PAD+3,y-1,PAD+9,y+LINE_H-1),fill='#5bbfbd')
        d.text((CODE_X-36,y+8),str(number),font=f_num,fill='#8c9cb2',anchor='rt')
        cursor=CODE_X
        assert ''.join(m.group(0) for m in TOKEN.finditer(line))==line
        for match in TOKEN.finditer(line):
            value=match.group(0);color=COLORS['text']
            if value.startswith('//'):color=COLORS['comment']
            elif value.startswith('"'):color=COLORS['string']
            elif value in KEYWORDS:color=COLORS['keyword']
            elif value[0].isdigit():color=COLORS['number']
            elif value[0].isalpha() and line[match.end():].lstrip().startswith('('):color=COLORS['method']
            cursor=draw_mixed(d,(cursor,y+7),value,color)
        assert cursor<W-PAD-20,(spec['stem'],number,cursor)
    d.text((PAD,panel_bottom+38),spec['note'],font=f_note,fill='#254e57',anchor='lt')
    assert d.textlength(spec['note'],font=f_note)<W-PAD*2
    d.text((PAD,panel_bottom+111),'项目源码节选 · 保留原始行号 · 高亮仅用于阅读，未修改代码',font=CN(28),fill='#697685',anchor='lt')
    output=OUT/(spec['stem']+'.png');im.save(output,optimize=True,dpi=(240,240))
    # Exact, unmodified excerpt accompanies each image for copying and verification.
    (OUT/(spec['stem']+'.txt')).write_text('\n'.join(source)+'\n',encoding='utf-8')
    manifest.append({**{k:v for k,v in spec.items() if k!='focus'},'image':output.name,
                     'size':im.size,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                     'highlight_lines':sorted(spec['focus'])})

(OUT/'代码图索引.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
notes=['代码图使用说明','', '5 张图片均取自当前 Unity 项目的真实源码。保留原始行号，只做配色、缩进展示和高亮。',
       '第 1 张为 CreateMap 的中间节选；其他图片展示对应完整方法。TXT 为未经改写的原始片段。',
       'PNG 可直接导入 Figma；本次没有修改游戏代码或已导出的作品集 PDF。','']
for x in manifest:notes.extend([x['title'],f"{x['file']}  L{x['start']}-L{x['end']}",x['subtitle'],x['note'],''])
(OUT/'使用说明.txt').write_text('\n'.join(notes),encoding='utf-8')

# Compact contact sheet for choosing images; originals retain full resolution.
THUMB_W, CELL_H = 920, 1020
sheet=Image.new('RGB',(THUMB_W*3+160,CELL_H*2+180),'#eeeeec');ds=ImageDraw.Draw(sheet)
ds.text((40,30),'关键代码图 / 地图生成与卡牌计算',font=CN_B(44),fill='#17212d')
for i,item in enumerate(manifest):
    thumb=Image.open(OUT/item['image']);thumb.thumbnail((THUMB_W-20,CELL_H-80),Image.Resampling.LANCZOS)
    x=40+(i%3)*(THUMB_W+35);y=130+(i//3)*CELL_H
    sheet.paste(thumb,(x,y));ds.text((x,y+thumb.height+18),item['title'],font=CN(27),fill='#22333e')
sheet.save(OUT/'00_关键代码图总览.png',optimize=True)
archive=ROOT/'output/地图生成与卡牌计算_关键代码图.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for file in sorted(OUT.iterdir()):
        if file.is_file():z.write(file,arcname=file.name)
print(json.dumps({'images':len(manifest),'folder':str(OUT),'zip':str(archive)},ensure_ascii=False))
