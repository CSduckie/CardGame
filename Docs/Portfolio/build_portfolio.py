"""Chinese portfolio review PDF. Reads project assets; does not edit game files."""
from pathlib import Path
from io import BytesIO
import json
import math
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / 'tmp/pdfs'
OUT = ROOT / 'output/pdf'
TMP.mkdir(parents=True, exist_ok=True)
(TMP / 'assets').mkdir(exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
PDF = OUT / '卡牌游戏作品集_中文粗排_教师评审稿.pdf'
ART = ROOT / 'Assets/Art'
CARDS = ART / '卡面_改'
SKILL = CARDS / '技能、框、背面'
PREVIEW = ROOT / '.utmp/art-review'
FIGMA = 'https://www.figma.com/design/EW6a44SROkLTJwMrbFhwaA/Untitled?node-id=0-1'

pdfmetrics.registerFont(TTFont('CN', 'C:/Windows/Fonts/msyh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('CNB', 'C:/Windows/Fonts/msyhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('CN', normal='CN', bold='CNB', italic='CN', boldItalic='CNB')

W, H = 1280, 800
INK = '#242629'
MUTED = '#646B71'
ORANGE = '#FFAD36'
PALE = '#FFF1D7'
PAPER = '#FFFFFF'
LINE = '#D9DDE0'
BLUE = '#276B96'
BLUEPALE = '#E9F1F7'
GREEN = '#2B7162'
GREENPALE = '#E8F2ED'
RED = '#BD4B42'
REDPALE = '#FBECE8'
GRAY = '#F4F5F5'

c = canvas.Canvas(str(PDF), pagesize=(W, H), pageCompression=1)
c.setTitle('卡牌游戏作品集 | 中文粗排 · 教师评审稿')
c.setAuthor('作者待补充')
c.setSubject('基于现有 Unity 项目的玩法、卡牌、敌人、交互与流程说明')
page_no = 0
records = []
cached = {}

def rect(x, y, w, h, fill=PAPER, stroke=None, radius=0, line_width=1):
    c.setFillColor(HexColor(fill))
    c.setStrokeColor(HexColor(stroke or fill))
    c.setLineWidth(line_width)
    if radius:
        c.roundRect(x, H-y-h, w, h, radius, fill=1, stroke=bool(stroke))
    else:
        c.rect(x, H-y-h, w, h, fill=1, stroke=bool(stroke))

def line(x1, y1, x2, y2, color=LINE, width=1, dash=None):
    c.saveState()
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    if dash:
        c.setDash(*dash)
    c.line(x1, H-y1, x2, H-y2)
    c.restoreState()

def text(s, x, y, size=18, font='CN', color=INK, align='left'):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    if align == 'center':
        c.drawCentredString(x, H-y-size*.85, str(s))
    elif align == 'right':
        c.drawRightString(x, H-y-size*.85, str(s))
    else:
        c.drawString(x, H-y-size*.85, str(s))
    records.append({'page': page_no, 'text': str(s), 'x':x, 'y':y, 'size':size})

def para(s, x, y, w, size=18, leading=None, color=INK, bold=False, max_h=None):
    style = ParagraphStyle('body', fontName='CNB' if bold else 'CN', fontSize=size,
                           leading=leading or size*1.65, textColor=HexColor(color),
                           wordWrap='CJK', splitLongWords=True, spaceAfter=0)
    p = Paragraph(s, style)
    _, h = p.wrap(w, H)
    if max_h is not None and h > max_h + .1:
        raise ValueError(f'Page {page_no} text too tall: {h} > {max_h}: {s[:45]}')
    if y+h > 737:
        raise ValueError(f'Page {page_no} body reaches footer: {y+h}: {s[:45]}')
    p.drawOn(c, x, H-y-h)
    records.append({'page':page_no, 'text':s, 'x':x, 'y':y, 'w':w, 'h':h})
    return h

def pill(s, x, y, fill=PALE, color=INK, size=13, width=None):
    width = width or (pdfmetrics.stringWidth(s, 'CNB', size)+24)
    rect(x,y,width,28,fill,radius=14)
    text(s,x+12,y+6,size,'CNB',color)

def image(path, x, y, w, h, bg=None, nearest=False):
    path = Path(path)
    key = (str(path), nearest)
    if key not in cached:
        im = Image.open(path).convert('RGBA')
        if nearest:
            im = im.resize((im.width*5, im.height*5), Image.Resampling.NEAREST)
        else:
            im.thumbnail((1800,1800), Image.Resampling.LANCZOS)
        if im.getextrema()[3] == (255, 255) and not nearest:
            compressed = BytesIO()
            im.convert('RGB').save(compressed, format='JPEG', quality=93, subsampling=0, optimize=True)
            compressed.seek(0)
            cached[key] = (ImageReader(compressed), im.size)
        else:
            cached[key] = (ImageReader(im), im.size)
    reader, (iw, ih) = cached[key]
    scale = min(w/iw, h/ih)
    dw, dh = iw*scale, ih*scale
    dx, dy = x+(w-dw)/2, y+(h-dh)/2
    if bg:
        rect(x,y,w,h,bg)
    c.drawImage(reader, dx, H-dy-dh, dw, dh, mask='auto')
    return dx,dy,dw,dh

def arrow(x1,y1,x2,y2,color=MUTED,width=1.8,head=7):
    line(x1,y1,x2,y2,color,width)
    a=math.atan2(y2-y1,x2-x1)
    p=c.beginPath()
    p.moveTo(x2,H-y2)
    for d in (-.5,.5):
        p.lineTo(x2-head*math.cos(a+d),H-y2+head*math.sin(a+d))
    p.close()
    c.setFillColor(HexColor(color)); c.drawPath(p,fill=1,stroke=0)

def route(points, color=MUTED, width=1.5, head=7):
    for p1,p2 in zip(points[:-2],points[1:-1]):
        line(*p1,*p2,color,width)
    arrow(*points[-2],*points[-1],color,width,head)

def circle(cx,cy,r,fill,stroke=None,lw=1):
    c.setFillColor(HexColor(fill)); c.setStrokeColor(HexColor(stroke or fill)); c.setLineWidth(lw)
    c.circle(cx,H-cy,r,fill=1,stroke=bool(stroke))

def number(n,x,y):
    circle(x,y,16,ORANGE)
    text(str(n),x,y-8,16,'CNB',align='center')

def header(en,title,sub):
    global page_no
    page_no+=1
    rect(0,0,W,H,PAPER)
    text('CARD GAME / DESIGN PORTFOLIO',56,27,11,'CNB',MUTED)
    text('中文粗排 · 教师评审稿',1224,27,11,'CN',MUTED,'right')
    tw=pdfmetrics.stringWidth(en,'CNB',18)
    rect(56,68,tw+20,30,ORANGE)
    text(en,66,72,18,'CNB')
    text(title,56,112,34,'CNB')
    text(sub,56,164,16,'CN',MUTED)
    c.bookmarkPage(f'p{page_no}')
    c.addOutlineEntry(f'{page_no:02d} {title}',f'p{page_no}',0,False)

def footer(note='现有项目素材与代码核对 · 示意图为作品集说明绘制'):
    line(56,754,1224,754)
    text(note,56,768,10,'CN',MUTED)
    text(f'{page_no:02d} / 15',1224,766,12,'CNB',MUTED,'right')
    c.showPage()

def node(title,x,y,w=160,h=65,fill=PALE,detail=None):
    rect(x,y,w,h,fill,LINE,8)
    text(title,x+w/2,y+(12 if detail else (h-19)/2),19,'CNB',align='center')
    if detail:
        text(detail,x+w/2,y+40,12,'CN',MUTED,'center')

def diamond(title,cx,cy,w=140,h=90):
    p=c.beginPath(); p.moveTo(cx,H-cy+h/2); p.lineTo(cx+w/2,H-cy)
    p.lineTo(cx,H-cy-h/2); p.lineTo(cx-w/2,H-cy); p.close()
    c.setFillColor(HexColor(BLUEPALE)); c.setStrokeColor(HexColor(BLUE)); c.setLineWidth(1)
    c.drawPath(p,fill=1,stroke=1)
    text(title,cx,cy-10,17,'CNB',align='center')

def card(name,x,y,h=300,value=None,caption=None):
    w=h*2350/3450
    image(CARDS/(name+'.png'),x,y,w,h)
    if value is not None:
        r=h*.105
        cx,cy=x+w*.12,y+h*.12
        circle(cx,cy,r+2,INK)
        circle(cx,cy,r,ORANGE)
        circle(cx,cy,r-4,'#FFF8E9')
        size=min(h*.065, 29)
        text(value,cx,cy-size*.49,size,'CNB',align='center')
    if caption:
        text(caption,x+w/2,y+h+10,15,'CNB',align='center')
    return w

def grid(x,y,cw=126,ch=96,labels=True,highlight=None,cards=None):
    for col in range(5):
        if labels:
            text(['START','+1','×2','+3','+4'][col],x+col*cw+cw/2,y-34,19,'CNB',BLUE if col==2 else INK,'center')
        for row in range(3):
            fill = PALE if col==0 else GRAY
            if highlight and (row,col) in highlight:
                fill=highlight[(row,col)]
            rect(x+col*cw+3,y+row*ch+3,cw-6,ch-6,fill,LINE,7)
    if cards:
        for row,col,label,colr in cards:
            cx=x+col*cw+cw/2; cy=y+row*ch+ch/2
            rect(cx-33,cy-27,66,54,colr,radius=5)
            text(label,cx,cy-11,20,'CNB',PAPER,'center')

# Prepare exact enemy sub-sprite, preserving pixel geometry.
im=Image.open(ART/'Idle.png').convert('RGBA')
im.crop((17,im.height-31-29,17+25,im.height-31)).save(TMP/'assets/enemy-idle.png')
hover=Image.open(PREVIEW/'description-hover-preview.png')
hover.crop((0,0,800,620)).save(TMP/'assets/hover-pair.png')

# 01 Introduction: image-led, like the user's Figma reference.
header('INTRODUCTION','让每一张牌，在移动中形成组合','回合制策略 / 网格排布 / 加乘数值 / Unity 2D 原型')
rect(56,215,706,485,'#191C23',radius=10)
c.saveState(); c.translate(240,H-462); c.rotate(9)
image(CARDS/'独行侠.png',-110,H-205,220,323)
c.restoreState()
c.saveState(); c.translate(570,H-462); c.rotate(-9)
image(CARDS/'大臣.png',-110,H-205,220,323)
c.restoreState()
card('骑士',280,250,402,'+3')
text('当前项目卡面 · 组合展示',79,674,12,'CN','#C9CCD2')
pill('项目名称 / 待补充',806,214)
para('这是一款将牌组构筑、棋盘排布与数值组合结合的回合制策略游戏原型。玩家从起始列部署角色卡，让卡牌随回合向右推进，在不同位置产生不同的输出。',806,265,405,20,max_h=180)
para('加法卡提供基础伤害，倍率卡放大组合结果。地形、卡牌条件与敌人的周期行动，则让“何时出牌、放在哪里、保留多久”成为每回合的主要决策。',806,445,405,19,max_h=180)
line(806,634,1211,634)
text('作者 / 职责 / 制作周期：待补充',806,653,15,'CN',MUTED)
text('版本：原型评审稿 · 2026.11',806,683,15,'CN',MUTED)
footer('排版参考：用户 Figma 作品集的图文结构 · 本文案按当前卡牌项目重新组织')

# 02 Core experience.
header('DESIGN INTENT','核心体验：把一个回合，变成一次布局判断','设计解读来自现有机制；创作动机与玩家测试结论可在后续补充。')
image(PREVIEW/'value-and-scale-preview.png',56,220,738,360,bg='#191C23')
text('手牌侧重阅读，入槽后侧重棋盘占位',56,599,22,'CNB')
para('玩家先辨认卡牌的数值和效果，再把它部署到可用位置。随着卡牌逐列前进，当前输出与未来收益之间会出现取舍。',56,640,738,17,max_h=80)
for y,n,title,body in [
    (218,'01','位置决定价值','同一张牌经过不同列，会获得不同的数值修正；列内是否有同伴，也会影响条件效果。'),
    (390,'02','加法与倍率互相依赖','只增加某一种数值并不总是最有效。玩家需要观察两类卡牌的比例，再判断补足哪一侧。'),
    (562,'03','卡牌具有时间窗口','卡牌持续向右移动，并会从末列离场。收益需要在有限的在场时间内兑现。')]:
    text(n,844,y,16,'CNB',BLUE)
    text(title,889,y-3,23,'CNB')
    para(body,889,y+40,315,17,max_h=110)
footer('配图：项目已有的卡牌尺寸与数值预览；为隔离预览，非完整对局截图')

# 03 Flowchart.
header('GAME FLOWCHART','从选择路线，到下一次构筑','整体循环连接地图、战斗与奖励；战斗内部保留抽牌、部署与回合推进。')
node('主菜单',56,235,145)
node('新游戏',241,235,145)
node('分支地图',426,235,145)
node('进入房间',611,235,145)
arrow(201,267,241,267);arrow(386,267,426,267);arrow(571,267,611,267)
node('玩家回合',56,407,175,78,GREENPALE,'抽牌 / 部署 / 使用技能')
node('结束回合',275,407,150,78,PALE)
node('结算与敌人行动',470,407,220,78,PALE)
diamond('敌人被击败？',793,446,150,90)
route([(683,300),(683,346),(144,346),(144,407)])
arrow(231,446,275,446);arrow(425,446,470,446);arrow(690,446,718,446)
node('向右移动一格',470,583,220,70,BLUEPALE,'敌人回合结束时')
route([(793,491),(793,618),(690,618)]);text('否',808,543,15,'CNB',BLUE)
route([(470,618),(144,618),(144,485)])
node('胜利 / 选卡奖励',923,407,301,78,GREENPALE)
arrow(868,446,923,446);text('是',880,420,15,'CNB',GREEN)
route([(1073,407),(1073,209),(498,209),(498,235)],GREEN)
text('加入牌库，返回地图',860,235,16,'CNB',GREEN)
rect(923,548,301,143,GRAY,radius=8)
para('其他分支<br/><b>商店 / 奖励房：</b>已有入口或页面框架，内容仍需完善。<br/><b>失败：</b>已有返回主菜单的界面；触发规则待统一。',941,562,265,15,24,max_h=120)
text('战斗循环',56,373,13,'CNB',MUTED)
text('首回合及之后每个玩家回合，开始时最多抽取 2 张牌；牌堆不足时按剩余数量抽取。',56,702,14,'CN',MUTED)
footer('源码依据：SceneLoadManager / MapGenerator / GameManager / GameBoardController / PickCardPanel')

# 04 Board.
header('GAME MECHANIC','棋盘不是背景，而是一条数值路径','当前战斗棋盘为 3 行 × 5 列。角色卡只能部署到第一列的空位。')
grid(56,267,142,103,cards=[(0,0,'+3',BLUE),(1,1,'+4',BLUE),(2,2,'×2',GREEN)])
text('可部署列',127,597,15,'CNB',align='center')
arrow(211,605,750,605,BLUE,2)
text('敌人回合结束 → 卡牌向右推进',482,622,16,'CNB',BLUE,'center')
text('位置改变，当前值重新计算',822,224,25,'CNB')
para('以没有额外效果的骑士为例，基础值为 +3。经过各列时，它依次显示 3、4、6、6、7。',822,272,390,18,max_h=100)
rect(822,390,390,110,BLUEPALE,radius=8)
para('<b>当前值 = 基础值 + 成长修正</b><br/>再应用所在列的 +n 或 ×n。',842,411,350,18,max_h=75)
para('每一列都从基础值与成长修正重新计算。第三列的 ×2 只改变这张牌的当前数值；加法或倍率身份由卡牌自身决定，不是棋盘区域。',822,525,390,17,max_h=150)
rect(56,678,710,46,PALE,radius=6)
text('骑士路径示例',72,690,14,'CNB')
for i,v in enumerate(['3','4','6','6','7']):
    text(v,270+i*103,687,23,'CNB',align='center')
    if i<4: arrow(291+i*103,702,341+i*103,702,MUTED,1.4,5)
footer('数值示例不含特殊地形、卡牌额外成长或敌人干扰；机制图为说明绘制')

# 05 Formula and skills.
header('DAMAGE & SKILL','伤害来自两个数值池的配合','加法卡构成基础输出，倍率卡加入倍率池；技能可以临时补足其中一侧。')
rect(56,214,1168,124,'#20252B',radius=9)
text('总伤害 =（加法卡合计 + 临时加值）×（1 + 倍率卡合计 + 临时倍率）',640,246,27,'CNB',PAPER,'center')
text('倍率池的初始值为 1；多张倍率卡的数值先相加，再整体放大基础伤害。',640,297,16,'CN','#CDD2D7','center')
text('一个最小组合',56,374,23,'CNB')
for x,val,label,col in [(56,'+3','骑士 · 当前值',BLUE),(226,'+2','加法牌 · 当前值',BLUE),(396,'×1','大臣 · 当前值',GREEN)]:
    rect(x,419,146,110,BLUEPALE if col==BLUE else GREENPALE,radius=8)
    text(val,x+73,438,34,'CNB',col,'center')
    text(label,x+73,492,13,'CN',MUTED,'center')
text('(3 + 2) × (1 + 1) = 10',56,559,29,'CNB')
para('同样的组合中，临时加值 +10 后得到 30 点伤害；临时倍率 +2 后得到 20 点伤害。技能价值取决于场上已经积累的两类数值。',56,614,500,17,max_h=105)
line(600,375,600,715)
for x,p,title,sub in [(646,'技能卡_加.png','加值技能','临时加法池 +10'),(944,'技能卡_倍数.png','倍率技能','临时倍率池 +2')]:
    image(SKILL/p,x,373,96,143)
    text(title,x+116,389,22,'CNB')
    text(sub,x+116,432,15,'CNB',BLUE if '加值' in title else RED)
    text('数据已配置',x+116,468,13,'CN',MUTED)
para('两张技能在使用后进入临时伤害池，并在该次伤害结算后清零。当前初始牌库未包含它们，后续可作为选卡与构筑内容继续接入。',646,558,559,18,max_h=130)
footer('技能中文名为本稿的解释性名称；“临时倍率 +2”不等于最终伤害直接乘以 2')

# 06 Terrain.
header('TERRAIN & TIMING','地形改变收益，也改变卡牌的停留节奏','以下四种效果均有对应代码；实际生成配置与组合效果仍需进一步验证。')
tiles=[('01','寒冷',BLUE,BLUEPALE,'延迟移动','冻结后，跳过一次右移。<br/>改变卡牌的在场时间与相遇顺序。'),
       ('02','高塔',GREEN,GREENPALE,'提高当前值','对卡牌当前数值增加 2。与卡牌所处的加法或乘法身份共同影响最终输出。'),
       ('03','毒地', '#80638B','#F1EBF5','压低当前值','将卡牌当前数值减半并按整数处理。需要考虑路径收益是否足以补偿损失。'),
       ('04','陷阱',RED,REDPALE,'造成离场风险','卡牌进入后约 1 秒被销毁，随后清除陷阱；部分卡牌具有忽略地形的能力。')]
for i,(num,title,col,bg,tag,body) in enumerate(tiles):
    x=56+i*298
    rect(x,220,274,270,bg,radius=8)
    text(num,x+20,238,13,'CNB',col)
    text(title,x+20,271,30,'CNB')
    pill(tag,x+20,320,PAPER,col,12)
    para(body,x+20,365,234,16,max_h=100)
text('有限的在场时间',56,531,23,'CNB')
for i,s in enumerate(['第一列部署','逐回合推进','在末列结算','再次推进时离场']):
    x=56+i*298
    node(s,x,586,274,65,GREENPALE if i==0 else GRAY)
    if i<3: arrow(x+274,619,x+298,619)
para('设计关注：玩家需要同时判断“现在能打多少”和“这张牌还能留多久”。冻结、地形清除与死亡触发，会改变原本稳定的推进节奏。',56,685,1168,17,max_h=40)
footer('地形图标与色块为说明用途；当前普通敌人配置使用陷阱，其他地形组合需继续测试')

# 07 Card visual design.
header('CARD DESIGN','卡面信息分层：数值、角色、效果','将角色个性与计算信息放在不同层级，帮助玩家在浏览和决策之间切换。')
card('骑士',245,213,478,'+3')
text('Soldier',408,624,10,'CNB','#FAD894','center')
text('Knight',408,654,19,'CNB','#FAD894','center')
number(1,118,263);line(134,263,238,263,BLUE,1.5)
text('当前数值',56,295,19,'CNB')
para('符号与数字放在<br/>高对比徽章内。',56,332,172,15,max_h=65)
number(2,663,370);line(647,370,539,397,BLUE,1.5)
text('角色插画',612,404,19,'CNB')
para('通过武器、姿态<br/>与色块识别角色。',612,440,174,15,max_h=65)
number(3,143,626);line(159,626,365,663,BLUE,1.5)
text('名称与类型',56,663,19,'CNB')
line(802,214,802,712)
text('视觉语言',850,222,24,'CNB')
para('现有卡面采用鸭子角色、夸张武器与装饰边框。高饱和的角色色块与统一的橙色边框，形成同一套牌的视觉识别。',850,266,356,18,max_h=150)
text('阅读顺序',850,427,24,'CNB')
para('先看数值与加乘符号，再识别角色。需要理解效果时，通过鼠标悬停显示说明，减少大段文字长期覆盖插画。',850,471,356,18,max_h=150)
pill('数值与名称标注为说明性重排',850,661,GRAY,MUTED,12)
footer('配图使用项目现有完整卡面；插画作者与素材来源署名待补充')

# 08 & 09 Full roster, 5 per page.
roster1=[
 ('骑士','Knight','+3','基础输出','没有额外触发效果，作为理解加法伤害的基准。'),
 ('指挥官','Commander','×1','倍率支点','没有额外触发效果，加入倍率池放大整体输出。'),
 ('弓箭手','Archer','+2','入场判断','入场时检查右邻：有牌则为倍率卡，无牌则为加法卡。'),
 ('农民','Farmer','+1','同类协同','农民入场时，全体农民按其他农民数量设置成长修正。'),
 ('狂战士','Berserker','+12','稳定高值','忽略列数值修正与特殊地形，提供相对稳定的输出。')]
roster2=[
 ('独行侠','Lone Ranger','+6','独占空间','所在列只有自己时，基础值变为 +12；持续检查列内牌数。'),
 ('大臣','Minister','×1','死亡成长','其他卡牌死亡时，自身成长修正 +1，形成后续收益。'),
 ('武士','Samurai','+2','时间成长','完成右移后，成长修正 +1。<br/>冻结而未移动时不触发。'),
 ('爆破手','Bomber','+0','延迟风险','右移到末列后，60% 概率使当前值增加 5~9；否则销毁自身。忽略地形与列修正。'),
 ('士兵','Sapper','+2','地形处理','完成右移后清理落点特殊格。<br/>遇特殊格则变为倍率卡，<br/>否则为加法卡。忽略地形效果。')]
for index,roster in enumerate([roster1,roster2]):
    header('CARD LIBRARY / 01' if index==0 else 'CARD LIBRARY / 02',
           '角色卡：基础数值与入场条件' if index==0 else '角色卡：空间、成长与风险',
           '数值为基础值；实际显示还会受到所在列与卡牌效果影响。')
    for i,(name,en,val,tag,body) in enumerate(roster):
        x=56+i*238
        card(name,x+11,219,280,val)
        title='工兵' if en=='Sapper' else name
        text(title,x,519,24,'CNB')
        text(en,x,555,14,'CN',MUTED)
        pill(tag,x,587,BLUEPALE,BLUE,12)
        para(body,x,630,216,15,23,max_h=103)
    footer('当前初始牌库 22 张，未包含指挥官与两张技能卡。' if index==0 else '“工兵 / Sapper”当前使用“士兵.png”配图；名称与卡牌说明文案仍需统一。')

# 10 Tactical examples.
header('CARD SYNERGY','条件效果，把“放哪里”变成一个选择','以下示例用于解释机制关系，不代表已经验证的最优打法或平衡结论。')
for i,title in enumerate(['农民：聚集同类','独行侠：保留独占列','工兵：处理脚下地形']):
    x=56+i*398
    text(title,x,222,25,'CNB')
    rect(x,276,372,216,GRAY,radius=8)
# Farmer diagram.
for i,val in enumerate(['农民 A','农民 B','新农民']):
    rect(79+i*112,305,95,70,PALE,radius=6)
    text(val,126+i*112,327,21,'CNB',align='center')
text('入场触发 → 全体农民获得 +2 修正',242,424,16,'CNB',BLUE,'center')
# Ranger miniature column, two side by side states.
for xx,n in [(486,1),(657,2)]:
    for r in range(3):
        rect(xx,292+r*56,69,50,PALE if r<n else PAPER,LINE,4)
    text('+12' if n==1 else '+6',xx+34,308,20,'CNB',align='center')
    if n==2: text('同伴',xx+34,366,14,'CN',align='center')
text('独占一列',521,468,13,'CNB',align='center')
text('同列出现同伴',691,468,13,'CNB',align='center')
arrow(571,374,642,374)
# Sapper.
rect(883,310,116,116,REDPALE,RED,8)
text('特殊地形',941,331,16,'CNB',RED,'center')
text('工兵',941,369,22,'CNB',align='center')
arrow(1009,368,1070,368)
rect(1080,310,116,116,GREENPALE,GREEN,8)
text('地形清除',1138,331,16,'CNB',GREEN,'center')
text('变为倍率卡',1138,371,17,'CNB',align='center')
for i,(t,b) in enumerate([
 ('群体协同','入场的时机决定农民获得多少成长修正。可以通过连续部署同类牌形成群体收益；死亡后当前代码不会持续重算该修正。'),
 ('空间取舍','独行侠的奖励来自保持列内唯一。部署更多同伴可能提高整体伤害，也可能令独行侠失去独占加成。'),
 ('环境应对','工兵的价值与落点有关。完成右移后清理落点的特殊格，并据此切换加乘身份，为环境问题提供一种卡牌解法。')]):
    x=56+i*398
    text(t,x,529,21,'CNB')
    para(b,x,571,367,18,max_h=150)
footer('农民示例为三张农民同时在场的入场快照；不包含列数值修正')

# 11 Enemies.
header('ENEMY DESIGN','敌人通过不同方式，干扰同一个数值系统','现有三类敌人分别对应输出检验、随机干扰和周期性空间压迫。')
enemy_data=[
 ('普通敌人',100,TMP/'assets/enemy-idle.png','基础输出检验','当前敌人配置使用陷阱地形。战斗重点落在如何利用卡牌组合，提高每次结算的伤害。','已指定战斗精灵'),
 ('盗贼 / Thief',50,ART/'Map Icons/C09.png','随机数值干扰','敌人回合随机选一张在场卡，把当前显示值设为 0。后续重算可能恢复，属于对当前数值的暂时干扰。','当前配置使用的图标'),
 ('Boss',200,ART/'Map Icons/Boss.png','周期性清列','每两个玩家回合预警第一列，并在玩家结束回合前清除该列卡牌，迫使玩家考虑部署时机。','Boss 关卡标识，非角色立绘')]
for i,(title,hp,path,tag,body,cap) in enumerate(enemy_data):
    x=56+i*398
    rect(x,217,372,265,GRAY,radius=8)
    image(path,x+84,238,204,178,nearest=i==0)
    text(cap,x+186,446,12,'CN',MUTED,'center')
    text(title,x,511,25,'CNB')
    pill(f'基础生命 {hp}',x+205,512,PALE,INK,12)
    text(tag,x,555,17,'CNB',BLUE)
    para(body,x,592,365,17,max_h=132)
footer('运行时生命 = 基础生命 + 已进入房间数 × 2；当前 BossData 尚未指定角色立绘')

# 12 Boss specific sequence.
header('BOSS ENCOUNTER','先预警，再清列：让危险可以被预判','Boss 周期攻击已接入当前原型。挑战来自部署时机，而不是只提高敌人生命。')
grid(56,270,130,108,highlight={(r,0):REDPALE for r in range(3)},cards=[(0,0,'+3',RED),(1,0,'+6',RED),(1,2,'×1',GREEN),(2,3,'+2',BLUE)])
text('第一列预警区域',121,616,16,'CNB',RED,'center')
text('其余列继续保留',456,616,16,'CNB',MUTED,'center')
rect(56,670,650,48,REDPALE,radius=6)
text('清列发生在常规回合结束事件之前',81,682,19,'CNB',RED)
for i,(title,body) in enumerate([
 ('玩家回合开始','每第 2 个玩家回合触发预警，第一列显示红色危险提示。'),
 ('玩家进行部署','玩家能提前看到受影响的区域，需要判断本回合是否继续向第一列投入卡牌。'),
 ('点击结束回合','先销毁第一列卡牌，再进入常规结算与后续回合流程。')]):
    y=222+i*157
    number(i+1,782,y+16)
    if i<2: line(782,y+35,782,y+140,LINE,2)
    text(title,824,y,23,'CNB')
    para(body,824,y+44,378,18,max_h=100)
para('<b>设计关注：</b>红色预警是否足够醒目？玩家能否在第一次遇到时，理解“这一列会在本次结算前消失”？',824,679,378,15,23,max_h=47)
footer('源码依据：BossController / Boss.prefab / GamePlayPanel；棋盘状态为机制说明示意')

# 13 Map and rewards.
header('MAP & PROGRESSION','让每场战斗，影响下一次选择','分支地图负责路线选择；战后选卡把战斗结果连接到后续牌库。')
image(ART/'Background/Map Background.jpg',56,218,742,417)
# Illustrative branching graph over actual background.
pts={'A':(133,430),'B':(292,334),'C':(292,505),'D':(476,334),'E':(476,505),'F':(679,430)}
for a,b in [('A','B'),('A','C'),('B','D'),('B','E'),('C','E'),('D','F'),('E','F')]:
    arrow(*pts[a],*pts[b], '#8E7554',2,7)
for k,label in [('A','当前'),('B','战斗'),('C','奖励'),('D','商店'),('E','战斗'),('F','后续')]:
    x,y=pts[k]
    circle(x,y,33,ORANGE if k=='A' else '#FFF9ED','#A78C63',1.2)
    text(label,x,y-9,17,'CNB',align='center')
text('项目背景 + 分支路线说明示意；节点排列不是当前地图配置复刻',56,656,13,'CN',MUTED)
para('当前地图配置包含测试用途的 Boss 起始列；正式节奏与节点分布需要在后续迭代中重新确认。',56,690,742,15,23,max_h=46)
for y,title,body in [
 (220,'选择路线','完成当前节点后，地图开放与其相连的下一列节点，同列其他路线被锁定。选择因此具有方向性。'),
 (390,'战后选卡','胜利后展示卡牌选择，确认后加入牌库，再返回地图。奖励将当前战斗与下一场构筑联系起来。'),
 (560,'后续扩展','商店与奖励房已有入口或页面框架。价格、购买、扩展奖励等内容尚待完善，本稿不将它们表述为已完成系统。')]:
    text(title,846,y,24,'CNB')
    para(body,846,y+43,361,18,max_h=122)
footer('素材：Map Background.jpg；流程依据 MapGenerator / MapController / PickCardPanel / RewardRoomPanel')

# 14 UI iteration.
header('UI & ITERATION','把信息留给需要它的时刻','本页呈现近期已有调整：数值更醒目、手牌更大、入槽缩小、描述悬停淡入。')
image(PREVIEW/'value-and-scale-preview.png',56,218,720,351)
text('较大的手牌',161,590,18,'CNB',align='center')
text('较小的入槽卡牌',630,590,18,'CNB',align='center')
arrow(338,598,490,598,BLUE,2)
para('尺寸变化让选牌时的阅读空间与棋盘上的排列密度各有侧重。数值徽章采用深色字、浅色底与清晰边缘，提高加乘符号和数字的辨识度。',56,639,720,18,max_h=90)
image(TMP/'assets/hover-pair.png',830,219,378,293)
text('默认状态',925,533,16,'CNB',align='center')
text('鼠标划入后',1116,533,16,'CNB',align='center')
para('描述默认隐藏，鼠标划入后淡入显示，并使用更大的文字。静态图展示显示前后；当前淡入时长约 0.2 秒。',830,579,378,18,max_h=119)
text('悬停图为数值徽章更新前的交互预览。',830,708,12,'CN',MUTED)
footer('配图为项目已有隔离预览；本次作品集制作未修改游戏代码、卡牌数值或场景')

# 15 Review, scope and sources.
header('REVIEW & NEXT STEPS','下一轮评审：先验证理解，再调整数值','本稿用于讨论内容与版面结构；个人信息、制作过程与正式素材署名可继续补齐。')
text('希望请老师重点反馈',56,220,25,'CNB')
qs=[('规则理解','玩家能否区分“地格 ×2”和“倍率卡 ×n”，并解释它们怎样影响最终伤害？'),
    ('策略选择','聚集同类、保留独占列和追求成长，是否形成了足够清晰的不同打法？'),
    ('危险反馈','Boss 的清列预警与陷阱的离场风险，能否在操作前被看见并理解？'),
    ('阅读节奏','放大手牌与悬停说明是否便于阅读？卡牌入槽后，数字和阵列是否仍然清楚？')]
for i,(title,body) in enumerate(qs):
    y=274+i*101
    number(i+1,73,y+16)
    text(title,106,y,19,'CNB')
    para(body,106,y+32,522,16,25,max_h=54)
line(674,218,674,720)
text('当前完成范围',716,220,23,'CNB')
para('已接入：棋盘推进、加乘伤害、角色效果、战后选卡、盗贼干扰、Boss 清列预警与卡牌阅读交互。',716,262,493,16,25,max_h=80)
text('需要补充与验证',716,352,23,'CNB')
para('补齐正式名称、作者职责、制作周期、素材署名与完整对局截图；统一技能与角色文案。继续验证地形配置、失败条件、牌库耗尽后的处理，以及商店和奖励房。',716,394,493,16,25,max_h=104)
text('内容核对与版式参考',716,520,23,'CNB')
para('核对依据：Assets/Data/CardData、Card Library、Enemy Data；GameBoardController、Card、CardDeck、Card Effects、BossController、MapGenerator 等项目文件。',716,560,493,13,21,max_h=67)
para('图像：项目现有卡面、地图背景、敌人素材与此前的交互预览。示意图按代码逻辑重新绘制；效果解读不等同于玩家测试结论。',716,634,493,13,21,max_h=48)
text('Figma 原作品集 · 查看排版参考',716,697,14,'CNB',BLUE)
c.linkURL(FIGMA,(716,H-719,1068,H-693),relative=0,thickness=0)
footer('只读核对日期：2026-11-10 · Unity MCP 已连接 · 正文为中文重写，版式参考用户 Figma')

assert page_no == 15, page_no
c.save()
(TMP/'layout_records.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pdf':str(PDF),'pages':page_no,'bytes':PDF.stat().st_size},ensure_ascii=False))
