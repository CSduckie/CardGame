Add-Type -AssemblyName System.Drawing
$outDir = $PSScriptRoot
$width = 1600
$height = 1550
$bitmap = [System.Drawing.Bitmap]::new($width * 2, $height * 2)
$canvas = [System.Drawing.Graphics]::FromImage($bitmap)
$canvas.ScaleTransform(2, 2)
$canvas.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$canvas.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$canvas.Clear([System.Drawing.Color]::White)
$font = [System.Drawing.Font]::new('Microsoft YaHei', 24, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$labelFont = [System.Drawing.Font]::new('Microsoft YaHei', 21, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$textBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#343B43'))
$linePen = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#8B929A'), 1.8)
$lineBrush = [System.Drawing.SolidBrush]::new($linePen.Color)
$format = [System.Drawing.StringFormat]::new()
$format.Alignment = [System.Drawing.StringAlignment]::Center
$format.LineAlignment = [System.Drawing.StringAlignment]::Center
$svg = [System.Text.StringBuilder]::new()
[void]$svg.AppendLine('<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1550" viewBox="0 0 1600 1550"><title>鸭子军团游戏流程</title><desc>开始游戏位于最顶部。地图分为奖励关、普通战斗、盗贼精英战与公鸡首领战。奖励关获得卡牌。普通与精英战胜利后返回地图，击败首领后通关并结束游戏。</desc><rect width="1600" height="1550" fill="white"/><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8B929A"/></marker></defs>')

function Draw-Label([string]$text, [float]$x, [float]$y) {
    $rect = [System.Drawing.RectangleF]::new($x - 80, $y - 18, 160, 36)
    $canvas.DrawString($text, $labelFont, $textBrush, $rect, $format)
    $escaped = [System.Security.SecurityElement]::Escape($text)
    [void]$svg.AppendLine("<text x='$x' y='$($y + 7)' text-anchor='middle' font-family='Microsoft YaHei, Noto Sans CJK SC, sans-serif' font-size='21' fill='#343B43'>$escaped</text>")
}

function Draw-Edge([string]$coordinates) {
    $points = [System.Collections.Generic.List[System.Drawing.PointF]]::new()
    foreach ($pair in $coordinates.Split(' ')) {
        $xy = $pair.Split(',')
        $points.Add([System.Drawing.PointF]::new([float]$xy[0], [float]$xy[1]))
    }
    $canvas.DrawLines($linePen, $points.ToArray())
    $last = $points[$points.Count - 1]
    $previous = $points[$points.Count - 2]
    $angle = [Math]::Atan2($last.Y - $previous.Y, $last.X - $previous.X)
    $arrow = [System.Drawing.PointF[]]@($last,
        [System.Drawing.PointF]::new($last.X - 11 * [Math]::Cos($angle - 0.42), $last.Y - 11 * [Math]::Sin($angle - 0.42)),
        [System.Drawing.PointF]::new($last.X - 11 * [Math]::Cos($angle + 0.42), $last.Y - 11 * [Math]::Sin($angle + 0.42)))
    $canvas.FillPolygon($lineBrush, $arrow)
    [void]$svg.AppendLine("<polyline points='$coordinates' fill='none' stroke='#8B929A' stroke-width='1.8' stroke-linejoin='round' marker-end='url(#arrow)'/>")
}

$edges = @(
    '800,102 800,138', '800,202 800,227', '800,283 800,308', '800,372 800,405',
    '800,495 800,510 200,510 200,540',
    '800,495 800,510 600,510 600,540',
    '800,495 800,510 1000,510 1000,540',
    '800,495 800,510 1400,510 1400,540',
    '200,620 200,660', '200,740 200,1340 600,1340 600,1370',
    '600,620 600,680 1000,680 1000,720',
    '1000,620 1000,720',
    '1400,620 1400,680 1000,680 1000,720',
    '1000,800 1000,840', '1000,920 1000,960', '1000,1040 1000,1070',
    '885,1130 730,1130', '470,1130 400,1130 400,760 850,760',
    '1115,1130 1260,1130', '1540,1130 1560,1130 1560,170 950,170',
    '1000,1190 1000,1225', '1120,1280 1260,1280',
    '1000,1335 1000,1410 750,1410',
    '450,1410 60,1410 60,340 650,340'
)
foreach ($edge in $edges) { Draw-Edge $edge }

$nodes = @(
    @('开始游戏',800,70,250,64,'terminal'),
    @("进入主菜单`n选择新游戏",800,170,300,64,'action'),
    @('生成地图',800,255,300,56,'action'),
    @("查看地图`n选择路线与关卡",800,340,300,64,'action'),
    @('关卡类型',800,450,240,90,'decision'),
    @('奖励关',200,580,260,80,'action'),
    @("普通战斗`n大鹅税务官",600,580,260,80,'action'),
    @("精英战斗`n大鹅盗贼",1000,580,260,80,'action'),
    @("首领战斗`n公鸡首领",1400,580,260,80,'action'),
    @("获得卡牌`n加入牌组",200,700,260,80,'action'),
    @("进入战斗回合`n抽取手牌",1000,760,300,80,'action'),
    @("观察地形与预警`n部署卡牌",1000,880,300,80,'action'),
    @("结束回合`n结算伤害",1000,1000,300,80,'action'),
    @('战斗结果',1000,1130,230,120,'decision'),
    @("敌人行动`n卡牌向右推进",600,1130,260,80,'action'),
    @("冒险失败`n返回主菜单",1400,1130,280,80,'terminal'),
    @("是否为`n首领战？",1000,1280,240,110,'decision'),
    @("通关`n游戏结束",1400,1280,280,80,'terminal'),
    @("返回地图`n继续选择路线",600,1410,300,80,'action')
)
foreach ($node in $nodes) {
    $text, $cx, $cy, $w, $h, $kind = $node
    $x = $cx - $w / 2
    $y = $cy - $h / 2
    $fill = '#FFF3C4'; $stroke = '#D5AA35'; $radius = 5
    if ($kind -eq 'terminal') { $fill = '#D9F2DF'; $stroke = '#53A66A'; $radius = $h / 2 }
    if ($kind -eq 'decision') { $fill = '#DCE8FF'; $stroke = '#6F94D2' }
    $brush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($fill))
    $pen = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml($stroke), 1.6)
    if ($kind -eq 'decision') {
        $shape = [System.Drawing.PointF[]]@([System.Drawing.PointF]::new($cx,$y),[System.Drawing.PointF]::new($x+$w,$cy),[System.Drawing.PointF]::new($cx,$y+$h),[System.Drawing.PointF]::new($x,$cy))
        $canvas.FillPolygon($brush,$shape); $canvas.DrawPolygon($pen,$shape)
        [void]$svg.AppendLine("<polygon points='$cx,$y $($x+$w),$cy $cx,$($y+$h) $x,$cy' fill='$fill' stroke='$stroke' stroke-width='1.6'/>")
    } else {
        $path = [System.Drawing.Drawing2D.GraphicsPath]::new()
        $d = $radius * 2
        $path.AddArc($x,$y,$d,$d,180,90); $path.AddArc($x+$w-$d,$y,$d,$d,270,90)
        $path.AddArc($x+$w-$d,$y+$h-$d,$d,$d,0,90); $path.AddArc($x,$y+$h-$d,$d,$d,90,90); $path.CloseFigure()
        $canvas.FillPath($brush,$path); $canvas.DrawPath($pen,$path); $path.Dispose()
        [void]$svg.AppendLine("<rect x='$x' y='$y' width='$w' height='$h' rx='$radius' fill='$fill' stroke='$stroke' stroke-width='1.6'/>")
    }
    $canvas.DrawString($text, $font, $textBrush, [System.Drawing.RectangleF]::new($x+6,$y,$w-12,$h), $format)
    $lines = $text.Split("`n")
    for ($i=0; $i -lt $lines.Count; $i++) {
        $ty = $cy - (($lines.Count-1)*16) + ($i*32) + 8
        $escaped = [System.Security.SecurityElement]::Escape($lines[$i])
        [void]$svg.AppendLine("<text x='$cx' y='$ty' text-anchor='middle' font-family='Microsoft YaHei, Noto Sans CJK SC, sans-serif' font-size='24' fill='#343B43'>$escaped</text>")
    }
    $brush.Dispose(); $pen.Dispose()
}
Draw-Label '继续战斗' 805 1105
Draw-Label '失败' 1185 1105
Draw-Label '胜利' 1045 1208
Draw-Label '是' 1185 1255
Draw-Label '否' 1045 1360
[void]$svg.AppendLine('</svg>')
$bitmap.Save((Join-Path $outDir 'duck-legion-game-flow-zh-v2.png'), [System.Drawing.Imaging.ImageFormat]::Png)
[System.IO.File]::WriteAllText((Join-Path $outDir 'duck-legion-game-flow-zh-v2.svg'), $svg.ToString(), [System.Text.UTF8Encoding]::new($false))
$canvas.Dispose(); $bitmap.Dispose(); $font.Dispose(); $labelFont.Dispose(); $textBrush.Dispose(); $linePen.Dispose(); $lineBrush.Dispose(); $format.Dispose()
Write-Output 'Created Chinese game flow PNG and SVG.'
