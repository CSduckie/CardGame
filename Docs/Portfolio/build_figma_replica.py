"""Reflow the Chinese card-game portfolio into the confirmed Figma Frames 1-7.

The frame dimensions (3508 x 1240) are read from Figma's selection labels.
Content rectangles are measured from the visible 20% canvas. They reproduce
the reference's asymmetric compositions rather than the previous slide grid.
Source nodes: 37:91, 37:93, 37:106, 37:111, 37:116, 245:5, 245:9.
Image content is replaced with current project art and labelled explanations.
No Unity assets, scenes, scripts, or original Figma layers are changed.
"""
from pathlib import Path
from io import BytesIO
import json
import math
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/pdf'
TMP=ROOT/'tmp/pdfs/figma-replica'
OUT.mkdir(parents=True,exist_ok=True)
TMP.mkdir(parents=True,exist_ok=True)
PDF=OUT/'卡牌游戏作品集_Figma版式_更新版.pdf'
ART=ROOT/'Assets/Art'
CARDS=ART/'卡面_改'
SKILL=CARDS/'技能、框、背面'
PREVIEW=ROOT/'.utmp/art-review'
RUNTIME=ROOT/'Docs/Portfolio/RuntimeScreenshots/Current'
GOOSE=ART/'AI Asset/大鹅税务官.png'
SPECIAL=ART/'Special Tiles'
CODE=ROOT/'output/code-images'
W,H=3508,1240

for name,path,idx in [('CN','C:/Windows/Fonts/simsun.ttc',0),
                      ('Sans','C:/Windows/Fonts/arial.ttf',None),
                      ('SansB','C:/Windows/Fonts/arialbd.ttf',None),
                      ('Title','C:/Windows/Fonts/comicbd.ttf',None),
                      ('UI','C:/Windows/Fonts/msyh.ttc',0)]:
    pdfmetrics.registerFont(TTFont(name,path,**({'subfontIndex':idx} if idx is not None else {})))
pdfmetrics.registerFontFamily('CN',normal='CN',bold='CN',italic='CN',boldItalic='CN')
c=canvas.Canvas(str(PDF),pagesize=(W,H),pageCompression=1)
c.setTitle('卡牌游戏作品集 | Figma Frame 1-7 版式复刻')
c.setAuthor('作者待补充')
c.setSubject('按照用户确认的 3508×1240 Figma 连续画框重新排版')
PAGE=0
records=[]
cache={}
INK='#111111'

def box(x,y,w,h,fill='#ffffff',stroke=None,lw=1):
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke or fill));c.setLineWidth(lw)
    c.rect(x,H-y-h,w,h,fill=1,stroke=bool(stroke))

def ln(x1,y1,x2,y2,col='#666666',lw=2):
    c.setStrokeColor(HexColor(col));c.setLineWidth(lw);c.line(x1,H-y1,x2,H-y2)

def arrow(x1,y1,x2,y2,col='#777777',lw=2,head=11):
    ln(x1,y1,x2,y2,col,lw)
    a=math.atan2(y2-y1,x2-x1);p=c.beginPath();p.moveTo(x2,H-y2)
    for d in [-.45,.45]:p.lineTo(x2-head*math.cos(a+d),H-y2+head*math.sin(a+d))
    p.close();c.setFillColor(HexColor(col));c.drawPath(p,fill=1,stroke=0)

def tx(s,x,y,size=40,font='CN',color=INK,align='left'):
    c.setFont(font,size);c.setFillColor(HexColor(color))
    method={'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align]
    method(x,H-y-size*.85,str(s))
    records.append({'page':PAGE,'text':str(s),'x':x,'y':y,'size':size})

def p(s,x,y,w,size=36,leading=42,max_h=None,color=INK,font='CN'):
    st=ParagraphStyle('text',fontName=font,fontSize=size,leading=leading,wordWrap='CJK',textColor=HexColor(color))
    paragraph=Paragraph(s,st);_,hh=paragraph.wrap(w,5000)
    if max_h is not None and hh>max_h+.01:raise ValueError(f'Page {PAGE}: text {hh}>{max_h}: {s[:40]}')
    if y+hh>H+1:raise ValueError(f'Page {PAGE}: outside page: {s[:40]}')
    paragraph.drawOn(c,x,H-y-hh)
    records.append({'page':PAGE,'text':s,'x':x,'y':y,'w':w,'h':hh})
    return hh

def img(path,x,y,w,h,mode='contain',bg=None,crop=None,nearest=False):
    key=(str(path),str(crop),nearest)
    if key not in cache:
        im=Image.open(path).convert('RGBA')
        if crop:im=im.crop(crop)
        if nearest:im=im.resize((im.width*10,im.height*10),Image.Resampling.NEAREST)
        # Keep code excerpts sharp when zooming into the reference's small process panels.
        image_limit=3200 if Path(path).parent==CODE else 1800
        im.thumbnail((image_limit,image_limit),Image.Resampling.LANCZOS)
        if im.getextrema()[3]==(255,255):
            b=BytesIO();im.convert('RGB').save(b,'JPEG',quality=90,subsampling=0,optimize=True);b.seek(0)
            reader=ImageReader(b)
        else:reader=ImageReader(im)
        cache[key]=(reader,im.size)
    reader,(iw,ih)=cache[key]
    if bg:box(x,y,w,h,bg)
    k=(max if mode=='cover' else min)(w/iw,h/ih)
    dw,dh=iw*k,ih*k;xx=x+(w-dw)/2;yy=y+(h-dh)/2
    c.saveState();q=c.beginPath();q.rect(x,H-y-h,w,h);c.clipPath(q,stroke=0)
    c.drawImage(reader,xx,H-yy-dh,dw,dh,mask='auto');c.restoreState()

def frame(title,node):
    global PAGE
    PAGE+=1;box(0,0,W,H)
    c.bookmarkPage(f'frame{PAGE}');c.addOutlineEntry(f'Frame {PAGE} | {title}',f'frame{PAGE}',0,False)
    records.append({'page':PAGE,'reference_node':node,'size':[W,H]})

def end():c.showPage()

def disc(x,y,r,fill,stroke=None,lw=1):
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke or fill));c.setLineWidth(lw)
    c.circle(x,H-y,r,fill=1,stroke=bool(stroke))

def card(name,x,y,h,value=None):
    w=h*2350/3450;img(CARDS/(name+'.png'),x,y,w,h)
    if value:
        rr=h*.10;xx=x+w*.12;yy=y+h*.12
        disc(xx,yy,rr+4,'#191c23');disc(xx,yy,rr,'#efb24e');disc(xx,yy,rr-6,'#fff8e8')
        tx(value,xx,yy-h*.035,h*.0576,'UI',align='center')
    return w

def pairs(names,vals,x,y,w,h,caption='',background='#191c23'):
    box(x,y,w,h,background)
    hh=h-70 if caption else h-25
    widths=[hh*2350/3450]*len(names)
    gap=(w-sum(widths))/(len(names)+1)
    if gap<15:
        hh=(w-30*(len(names)+1))/len(names)*3450/2350
        widths=[hh*2350/3450]*len(names);gap=30
    for i,name in enumerate(names):card(name,x+gap+i*(widths[i]+gap),y+(h-hh-40)/2,hh,vals[i] if vals else None)
    if caption:tx(caption,x+w/2,y+h-43,27,'UI','#ffffff','center')

def mini_node(label,x,y,w,h,fill='#fff7c8',fs=27):
    box(x,y,w,h,fill,'#aaa06a',1)
    tx(label,x+w/2,y+(h-fs)/2,fs,'CN',align='center')

def board(x,y,w,h,warning=False):
    cw=w/5;ch=(h-60)/3
    for col,s in enumerate(['起始','+1','×2','+3','+4']):
        tx(s,x+(col+.5)*cw,y,31,'UI',align='center')
        for row in range(3):
            fill=('#f4cccc' if warning else '#fff0ce') if col==0 else '#eef1f3'
            box(x+col*cw+4,y+54+row*ch+4,cw-8,ch-8,fill,'#bdc5cb',1)
    return cw,ch

# The small portrait uses a square crop from the top; the enemy page keeps the full art.
with Image.open(GOOSE) as goose_image:
    goose_crop_size=min(goose_image.size)
goose_portrait_crop=(0,0,goose_crop_size,goose_crop_size)

# FRAME 1: exactly the reference's edge-to-edge hero + narrow right column.
frame('INTRODUCTION','37:91')
img(ART/'Background/农场战场背景.png',0,0,2375,1240,mode='cover')
tx('Card Game',110,200,128,'Title','#fff8e8')
for name,x,h,val in [('独行侠',350,710,'+6'),('骑士',950,805,'+3'),('大臣',1610,710,'×1')]:
    card(name,x,1130-h,h,val)
tx('项目现有卡面与农场战场背景组合展示',90,1172,29,'CN','#ffffff')
tx('INTRODUCTION',2445,95,44,'Sans')
p('这是一款结合牌组构筑、棋盘排布与数值组合的回合制策略游戏原型。玩家使用不同能力的鸭子角色卡，在三行五列的棋盘上组织输出，逐步应对敌人的干扰。',2445,190,1030,40,47,max_h=240)
p('角色卡只能部署在第一列，随后在敌人回合结束时向右推进。卡牌经过不同列时重新计算数值：加法牌积累基础伤害，倍率牌放大组合结果。玩家需要观察当前手牌、同伴位置与剩余的在场时间，决定何时部署、如何组合，以及是否为未来的收益保留空间。',2445,440,1030,40,47,max_h=380)
p('项目的设计重点是让位置、时间与数值共同参与决策。同一张牌会因部署时机与周围卡牌而改变价值；地形和周期性敌人行动则进一步打破固定的出牌顺序。开发工具为 Unity，正式名称、作者职责与制作周期待补充。',2445,875,1030,40,47,max_h=330)
end()

# FRAME 2: three prose columns, three unequal bottom image regions.
frame('INSPIRATION / GAME MECHANIC / CHARACTER ABILITY','37:93')
tx('INSPIRATION',70,85,44,'Sans')
p('玩法灵感<br/>这个项目的灵感来自我平时喜欢玩的战棋游戏和肉鸽卡牌游戏。我希望把战棋中的站位思考，与肉鸽卡牌中的随机抽牌和组合构筑结合起来。',70,165,830,35,40,max_h=210)
p('剧情灵感<br/>我本来就很喜欢鸭子。后来了解到鸡等鸟类由恐龙演化而来，便把这份兴趣和这个知识联系起来：一只鸭子如果向往远古祖先的力量，会产生怎样的故事？',70,395,830,35,40,max_h=210)
p('故事设定<br/>有一天，鸭子国王梦见自己的祖先曾在大陆上无人能敌。醒来后，他把梦中的辉煌当作自己的目标，决心重现祖先的荣光。这个梦成为故事的起点。',70,625,830,35,40,max_h=210)

tx('GAME MECHANIC',955,85,44,'Sans')
p('三行五列棋盘<br/>首回合及之后每个玩家回合开始时，最多抽取两张牌。角色卡只能放入第一列空位，敌人回合结束后向右推进；再次越过最后一列时离场。',955,165,1295,35,40,max_h=185)
p('每列重新计算<br/>列修正依次为起始、+1、×2、+3、+4。卡牌按“基础值＋自身成长修正”重新应用当前列效果，不会把上一列的显示值连续累加。',955,380,1295,35,40,max_h=185)
p('加法与倍率组合<br/>总伤害＝（加法合计＋临时加值）×（1＋倍率合计＋临时倍率）。多张倍率卡先相加，再整体放大基础伤害；列上的 ×2 不会直接改变卡牌的加乘身份。',955,595,1295,35,40,max_h=220)

tx('CHARACTER ABILITY DESIGN',2340,85,44,'Sans')
for yy,s in [(165,'骑士：基础 +3，没有额外触发效果，用来理解最直接的加法输出。'),
             (310,'弓箭手：入场时检查右邻。有牌则为倍率卡，无牌则为加法卡。'),
             (455,'独行侠：独占一列时，基础值从 +6 变为 +12；同列出现同伴后会重新判断。'),
             (620,'工兵：右移完成后处理落点特殊格，并据此改变加乘身份，提供一种环境应对。')]:
    p(s,2340,yy,1095,35,40,max_h=150)

box(75,870,1050,370,'#ffffff')
for name,x in [('农民',230),('独行侠',465),('士兵',700)]:card(name,x,884,345)
tx('GAME FLOW',1230,895,40,'Sans')
for label,x0,fill in [('地图',1195,'#bce7d2'),('部署',1425,'#fff6b5'),('结算',1655,'#d2e4fd'),('选卡',1885,'#fff6b5')]:
    mini_node(label,x0,1010,170,82,fill)
for x0 in [1365,1595,1825]:arrow(x0,1051,x0+60,1051)
tx('胜利',1855,993,19,'CN',align='center')
ln(1740,1010,1740,949);ln(1740,949,1510,949);arrow(1510,949,1510,1010)
ln(1970,1092,1970,1168);ln(1970,1168,1279,1168);arrow(1279,1168,1279,1092)
tx('胜利选卡后返回地图',1550,1187,23,'CN',align='center')
tx('未击败：推进后进入下一回合',1685,919,20,'CN',align='center')
box(2188,870,1320,370,'#d9d9d9')
img(GOOSE,2300,925,210,240,crop=goose_portrait_crop)
img(ART/'Map Icons/C09.png',2690,925,210,240)
img(ART/'Map Icons/C04.png',3090,910,215,255)
for xx,ss in [(2405,'大鹅税务官'),(2795,'盗贼'),(3198,'Boss')]:tx(ss,xx,1188,27,'CN',align='center')
end()

# FRAME 3: upper-left text, lower middle text, table at the right.
frame('CARD DESIGN','37:106')
tx('CARD DESIGN',70,85,44,'Sans')
p('卡面以鸭子角色、夸张武器与统一边框形成识别。数值与加乘符号缩小至原来的90%，保留醒目徽章；手牌放大展示，进入卡槽后缩小。鼠标划入时，较大字号的卡牌描述才淡入显示。',70,210,930,36,42,max_h=300)
p('角色差异来自对空间和时机的不同要求。农民依赖同类入场，独行侠需要独占一列，大臣利用其他卡牌的死亡成长，工兵则处理移动落点的地形。',70,535,930,36,42,max_h=265)
p('当前有十种角色卡与两种技能数据。卡牌并非全部进入初始牌库；指挥官和两张技能仍可作为后续构筑内容完善。卡面署名与最终中文命名待统一。',70,825,930,36,42,max_h=300)

p('卡牌的成长与触发时机<br/><br/>武士在完成右移后获得成长修正；爆破手在右移到末列后进行收益与自毁判定。冻结跳过移动时，不会执行这类右移后的效果。<br/><br/>技能分别向临时加法池加入 10，或向临时倍率池加入 2，在对应伤害结算后清零。临时倍率 +2 并不等于把最终伤害直接乘以 2。<br/><br/>本页描述依据当前原型实现，具体数值仍需通过完整对局与玩家测试继续调整。',1015,430,990,36,42,max_h=770)

tx('卡牌设计',2040,85,44,'CN')
table_x,table_y=2040,150
cols=[240,155,210,240,445]
headers=['角色','基础值','职责','触发条件','当前效果摘要']
rows=[('骑士','+3','基础输出','无额外触发','建立基础加法伤害'),
      ('指挥官','×1','倍率支点','无额外触发','加入倍率池'),
      ('弓箭手','+2','身份切换','入场时','右邻有牌则转为倍率卡'),
      ('农民','+1','同类协同','农民入场时','按其他农民数设置修正'),
      ('狂战士','+12','稳定高值','持续效果','忽略列修正与地形'),
      ('独行侠','+6','独占空间','持续判断','独占一列时基础 +12'),
      ('大臣','×1','死亡成长','其他卡死亡','自身成长修正 +1'),
      ('武士','+2','时间成长','右移完成后','成长修正 +1'),
      ('爆破手','+0','延迟风险','右移到末列','60% 加 5~9，否则自毁'),
      ('工兵','+2','地形处理','右移完成后','清理特殊格并改变身份')]
fills=['#d9e7ec','#e8f1ef','#e8effb','#fff0de','#ece3f6']
xx=table_x
for i,(name,ww) in enumerate(zip(headers,cols)):
    box(xx,table_y,ww,80,fills[i],'#e2e2e2',1);p(name,xx+15,table_y+26,ww-30,29,33,max_h=40);xx+=ww
for ri,row in enumerate(rows):
    yy=table_y+80+ri*87
    xx=table_x
    for ci,(s,ww) in enumerate(zip(row,cols)):
        box(xx,yy,ww,87,'#ffffff' if ri%2==0 else '#f7f9fa','#e7e7e7',1)
        p(s,xx+14,yy+19,ww-28,28,31,max_h=65);xx+=ww
end()

# FRAME 4: title + subtitle, then two panoramic image bands.
frame('ENEMY DESIGN','37:111')
tx('敌人设计',70,85,44,'CN')
tx('大鹅税务官、盗贼与 Boss',70,170,40,'CN')
box(75,250,3330,398,'#e6eff1')
enemy=[('大鹅税务官','100',GOOSE,'以陷阱考验部署与推进规划。灰蓝底角色图用于战斗头像，并置于原头像框内。'),
       ('盗贼','50',ART/'Map Icons/C09.png','敌人回合随机把一张牌的当前值设为 0；后续重算可能恢复。'),
       ('Boss','200',ART/'Map Icons/C04.png','每两个玩家回合预警第一列，在该回合常规结算前清列。')]
for i,(name,hp,path,body) in enumerate(enemy):
    xx=105+i*1100
    img(path,xx+25,285,240,282)
    tx(name+' / 基础生命 '+hp,xx+300,290,42,'CN')
    p(body,xx+300,365,710,37,46,max_h=190)
    tx('角色原图 / 灰蓝背景' if i==0 else ('当前配置图标' if i==1 else '地图与战斗共用图标'),xx+145,595,26,'CN','#4d5558','center')
tx('全部敌人：额外生命＝已进入房间数 × 2',2605,530,27,'CN','#4d5558')

box(75,750,3330,432,'#e8eff1')
tx('BOSS / 第一列预警与清除',110,780,39,'CN')
for i,(title,body) in enumerate([
    ('01  回合开始','每第 2 个玩家回合显示红色底与袭击预警图标。'),
    ('02  观察危险','受影响区域为第一列，玩家可提前判断。'),
    ('03  部署决策','权衡本回合投入与即将发生的卡牌损失。'),
    ('04  结束回合','先清除第一列，再进入常规伤害结算。')]):
    xx=110+i*825
    tx(title,xx,873,39,'CN')
    p(body,xx,945,670,36,44,max_h=135)
    if i<3:arrow(xx+685,976,xx+790,976,'#81969e',3,16)
    for k in range(5):box(xx+k*119,1095,105,50,'#f93c3c' if k==0 and i<3 else '#ffffff','#a5b2b8',1)
    if i<3:img(SPECIAL/'袭击预警.png',xx+31,1099,42,42)
tx('机制说明图，根据当前代码绘制',3380,1147,24,'CN','#5e6a70','right')
end()

# FRAME 5: two wide illustrated mechanics strips, no added page header.
frame('BOARD / MAP','37:116')
box(75,165,3330,455,'#e6edf0')
cw,ch=board(125,205,1110,200)
for row,col,val in [(0,0,'+3'),(1,2,'+6'),(2,4,'+7')]:
    xx=125+(col+.5)*cw;yy=205+54+(row+.5)*ch
    box(xx-46,yy-16,92,32,'#497a8c');tx(val,xx,yy-12,25,'UI','#ffffff','center')
for i,(name,effect,fill) in enumerate([
    ('冻结','跳过下次移动','#7f82f7'),
    ('高塔','当前值 +2','#f18284'),
    ('中毒','当前值减半，向下取整','#7ff584'),
    ('陷阱','1秒后销毁并消耗地格','#f1f584')]):
    xx=125+(i+.5)*1110/4
    box(xx-55,417,110,90,fill,'#bdc5cb',1)
    img(SPECIAL/(name+'.png'),xx-38,424,76,76)
    tx(name,xx,515,26,'CN',align='center')
    tx(effect,xx,548,20,'CN',align='center')
tx('棋盘推进与伤害',1345,215,48,'CN')
p('角色只从第一列空位入场，随后随回合向右推进。以基础 +3 的骑士为例，各列当前值依次为 3、4、6、6、7。列修正从基础值与成长修正重新计算。',1345,305,1910,39,48,max_h=150)
tx('总伤害＝（加法合计＋临时加值）×（1＋倍率合计＋临时倍率）',1345,505,38,'CN')
tx('棋盘与地格为机制示意；四类地格以半透明底色区分。',125,581,25,'CN','#647078')

img(ART/'Background/Map Background.jpg',75,770,3330,400,mode='cover')
tx('地图选择 → 战斗 → 战后选卡 → 返回地图',130,804,45,'CN')
points=[(270,1004),(720,925),(720,1084),(1220,925),(1220,1084),(1690,1004)]
for a,b in [(0,1),(0,2),(1,3),(1,4),(2,4),(3,5),(4,5)]:arrow(*points[a],*points[b],'#8f7552',3,13)
for (xx,yy),ss in zip(points,['当前','战斗','奖励','商店','战斗','后续']):
    disc(xx,yy,56,'#fff9e8','#967c57',2);tx(ss,xx,yy-18,37,'CN',align='center')
p('完成节点后开放相连的下一列，战后选择的卡牌加入牌库。商店与奖励房已有入口或页面框架，内容仍待完善。',1945,920,1335,38,48,max_h=165)
tx('分支路线为说明示意，非当前地图排列；当前配置含测试用 Boss 起始列。',1945,1111,26,'CN','#574b3d')
end()

# FRAME 6: dense PROCESS mosaic at left, 3x2 DISPLAY panels at right.
frame('PROCESS / DISPLAY','245:5')
tx('PROCESS',80,85,44,'Sans')
tx('DISPLAY',1080,85,44,'Sans')
tx('游戏运行截图 / 卡牌交互与回合推进',1080,155,36,'CN')
tx('早期界面迭代与关键代码',80,135,23,'CN','#647078')

# Actual earlier preview states and actual source excerpts, rather than invented history.
img(PREVIEW/'replacement-preview.png',80,165,480,210,bg='#191c23')
img(PREVIEW/'description-hover-preview.png',80,400,480,220,bg='#191c23')
for filename,x0,y0,ww,hh in [
    ('01_地图生成_房间布局.png',600,165,210,210),
    ('02_路线连接_补全节点.png',835,165,195,210),
    ('04_卡牌计算_基础值与列修正.png',600,400,210,220),
    ('05_回合结算_总伤害.png',835,400,195,220)]:
    img(CODE/filename,x0,y0,ww,hh,bg='#24282d')
img(PREVIEW/'value-and-scale-preview.png',80,660,450,225,bg='#191c23',crop=(0,0,890,780))
img(PREVIEW/'value-and-scale-preview.png',570,660,460,225,bg='#191c23',crop=(900,0,1600,780))
img(PREVIEW/'description-hover-preview.png',80,920,450,235,bg='#191c23',crop=(0,0,800,620))
img(PREVIEW/'replacement-preview.png',570,920,460,235,bg='#191c23',crop=(820,0,1600,620))

def shot(filename,x,y,w,h,cap):
    # Preserve the reference's image rectangles; captions use the white row gaps.
    # Full Game View captures retain every edge of the running game's UI.
    img(RUNTIME/filename,x,y,w,h,bg='#488b8b')
    tx(cap,x,y+h+12,25,'CN')

shot('06-battle-start.png',1080,195,760,425,'01  手牌展示：数值与符号缩小至90%')
shot('07-hand-hover.png',1870,195,760,425,'02  鼠标划入：描述淡入，手牌上移')
shot('08-card-in-slot.png',2690,195,760,425,'03  卡牌入槽：缩小卡面，更新伤害预览')
shot('09-boss-warning.png',1080,695,760,425,'04  第二回合：第一列出现 Boss 攻击预警')
shot('12-multiple-deployment.png',1870,695,760,425,'05  多张卡牌部署：观察阵列与当前伤害')
shot('13-board-progression.png',2690,695,760,425,'06  回合推进：卡牌右移，数值随列变化')
end()

# FRAME 7: two rows of four images, matching the original showcase grid.
frame('DISPLAY / GAMEPLAY','245:9')
tx('DISPLAY',55,55,44,'Sans')
tx('游戏运行截图 / 从菜单、地图到战斗',55,145,36,'CN')
xx=[55,930,1785,2640];ww=[780,775,780,780]
for i,(filename,caption) in enumerate([
    ('01-main-menu.png','主菜单 / 新游戏入口'),
    ('02-map.png','路线地图 / 选择可进入的房间'),
    ('03-card-collection.png','当前牌库 / 卡牌与持有数量'),
    ('05-collection-hover.png','牌库悬停 / 查看卡牌效果'),
    ('06-battle-start.png','战斗开始 / 农场棋盘与新地格图标'),
    ('08-card-in-slot.png','首列部署 / 入场效果与伤害计算'),
    ('10-warning-deployment.png','预警回合 / 部署与清列风险'),
    ('11-after-boss-clear.png','清列之后 / 存活卡牌继续推进')]):
    col=i%4
    shot(filename,xx[col],230 if i<4 else 725,ww[col],440,caption)
end()

assert PAGE==7
c.save()
(TMP/'layout_records.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pdf':str(PDF),'pages':PAGE,'page_size':[W,H],'bytes':PDF.stat().st_size},ensure_ascii=False))
