param([switch]$SampleOnly)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$cardRoot = Join-Path $root 'Assets/Art/卡面_改'
$gridRoot = Join-Path $root 'Assets/Art/Special Tiles'
$copy = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'copy.json') -Raw -Encoding utf8 | ConvertFrom-Json
$cardDir = Join-Path $PSScriptRoot 'cards'
$gridDir = Join-Path $PSScriptRoot 'grids'
$iconDir = Join-Path $PSScriptRoot 'grid-icons-square'
foreach ($directory in @($cardDir,$gridDir,$iconDir)) { [void](New-Item -ItemType Directory -Path $directory -Force) }
$paper = '#FBF8F2'
$ink = '#253444'
$muted = '#737A7E'
$accent = '#A16A32'
$rule = '#DED8CF'
$script:qa = [System.Collections.Generic.List[object]]::new()

function Color-Of([string]$hex) { return [System.Drawing.ColorTranslator]::FromHtml($hex) }
function Font-Of([float]$size,[bool]$bold=$false) {
    $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    return [System.Drawing.Font]::new('Microsoft YaHei',$size,$style,[System.Drawing.GraphicsUnit]::Pixel)
}
function New-Canvas([int]$w,[int]$h,[bool]$transparent=$false) {
    $bmp = [System.Drawing.Bitmap]::new($w,$h,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    if ($transparent) { $g.Clear([System.Drawing.Color]::Transparent) } else { $g.Clear((Color-Of $paper)) }
    return @{Bitmap=$bmp;Graphics=$g}
}
function Draw-Text($g,[string]$text,[float]$x,[float]$y,[float]$w,[float]$h,[float]$size,[string]$color=$ink,[bool]$bold=$false,[string]$align='left',[string]$context='') {
    $font = Font-Of $size $bold
    $brush = [System.Drawing.SolidBrush]::new((Color-Of $color))
    $format = [System.Drawing.StringFormat]::new([System.Drawing.StringFormat]::GenericTypographic)
    $format.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap
    $format.Alignment = if ($align -eq 'center') {[System.Drawing.StringAlignment]::Center} elseif ($align -eq 'right') {[System.Drawing.StringAlignment]::Far} else {[System.Drawing.StringAlignment]::Near}
    $measured = $g.MeasureString($text,$font,[System.Drawing.SizeF]::new(10000,1000),$format)
    if ($measured.Width -gt $w + 1 -or $measured.Height -gt $h + 2) { throw "Text overflow [$context]: $text measured $($measured.Width)x$($measured.Height), box ${w}x${h}" }
    $g.DrawString($text,$font,$brush,[System.Drawing.RectangleF]::new($x,$y,$w,$h),$format)
    $script:qa.Add(@{context=$context;text=$text;width=[Math]::Round($measured.Width,1);boxWidth=$w})
    $font.Dispose();$brush.Dispose();$format.Dispose()
}
function Draw-Body($g,[string]$text,[float]$x,[float]$y,[float]$w,[float]$size=36,[float]$leading=60,[string]$align='left',[string]$context='') {
    $lines = $text.Split("`n")
    for ($i=0;$i -lt $lines.Count;$i++) { Draw-Text $g $lines[$i] $x ($y+$i*$leading) $w $leading $size $ink $false $align $context }
}
function Draw-Line($g,[float]$x1,[float]$y1,[float]$x2,[float]$y2,[string]$color=$rule,[float]$width=1.5) {
    $pen = [System.Drawing.Pen]::new((Color-Of $color),$width)
    $g.DrawLine($pen,$x1,$y1,$x2,$y2);$pen.Dispose()
}
function Draw-Art($g,[string]$path,[float]$x,[float]$y,[float]$w,[float]$h) {
    $art = [System.Drawing.Image]::FromFile($path)
    $scale = [Math]::Min($w/$art.Width,$h/$art.Height)
    $dw = $art.Width*$scale;$dh = $art.Height*$scale
    $g.DrawImage($art,[System.Drawing.RectangleF]::new($x+($w-$dw)/2,$y+($h-$dh)/2,$dw,$dh))
    $art.Dispose()
}
function Save-Canvas($canvas,[string]$path) {
    $canvas.Bitmap.Save($path,[System.Drawing.Imaging.ImageFormat]::Png)
    $canvas.Graphics.Dispose();$canvas.Bitmap.Dispose()
}

$cardItems = if ($SampleOnly) { @($copy.cards[1],$copy.cards[7],$copy.cards[11]) } else { $copy.cards }
foreach ($card in $cardItems) {
    $canvas = New-Canvas 1800 1200
    $g = $canvas.Graphics
    Draw-Text $g '鸭子军团 / 卡牌机制' 90 55 1200 45 26 $muted
    Draw-Text $g "$($card.id) / 12" 1470 55 240 45 26 $muted $false 'right'
    Draw-Line $g 90 120 1710 120
    Draw-Art $g (Join-Path $cardRoot $card.file) 80 170 610 900
    Draw-Line $g 740 190 740 1040
    Draw-Text $g $card.kind 820 190 900 45 26 $accent
    Draw-Text $g $card.name 812 240 910 110 76 $ink $true 'left' $card.name
    Draw-Text $g $card.english 820 348 900 55 31 $muted
    Draw-Text $g $card.valueLabel 820 440 900 45 25 $muted
    Draw-Text $g $card.value 812 480 900 112 86 $ink $true
    Draw-Line $g 820 610 1710 610
    Draw-Text $g $card.heading 820 657 900 60 38 $accent $true 'left' $card.name
    Draw-Body $g $card.body 820 740 890 36 61 'left' $card.name
    Draw-Line $g 90 1110 1710 1110
    Draw-Text $g '卡牌图鉴' 90 1135 700 40 23 $muted
    Draw-Text $g '部署 · 推进 · 组合' 1050 1135 660 40 23 $muted $false 'right'
    Save-Canvas $canvas (Join-Path $cardDir "$($card.id)_$($card.name).png")
}

$gridItems = if ($SampleOnly) { @($copy.grids[0],$copy.grids[4]) } else { $copy.grids }
foreach ($grid in $gridItems) {
    $canvas = New-Canvas 1200 1200
    $g = $canvas.Graphics
    Draw-Text $g "鸭子军团 / $($grid.kind)" 75 55 850 40 24 $muted
    Draw-Text $g $grid.id 1025 55 100 40 24 $muted $false 'right'
    Draw-Line $g 75 110 1125 110
    Draw-Art $g (Join-Path $gridRoot $grid.file) 310 155 580 580
    Draw-Text $g $grid.name 100 755 1000 86 60 $ink $true 'center' $grid.name
    Draw-Text $g $grid.heading 100 865 1000 60 34 $grid.accent $true 'center' $grid.name
    Draw-Body $g $grid.body 90 950 1020 30 51 'center' $grid.name
    Draw-Line $g 75 1110 1125 1110
    Draw-Text $g $grid.english 75 1133 700 40 22 $muted
    Draw-Text $g $grid.kind 800 1133 325 40 22 $muted $false 'right'
    Save-Canvas $canvas (Join-Path $gridDir "$($grid.id)_$($grid.name).png")
    $icon = New-Canvas 1024 1024 $true
    Draw-Art $icon.Graphics (Join-Path $gridRoot $grid.file) 0 0 1024 1024
    Save-Canvas $icon (Join-Path $iconDir "$($grid.id)_$($grid.name)_无字.png")
}
$script:qa | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'layout-check.json') -Encoding utf8
if ($SampleOnly) { Write-Output 'Rendered 3 card samples and 2 square grid samples. All text fits.'; exit }

function Build-ContactSheet([string]$sourceDir,[string]$target,[int]$columns,[int]$tileW,[int]$tileH) {
    $files = @(Get-ChildItem -LiteralPath $sourceDir -Filter '*.png' | Sort-Object Name)
    $rows = [int][Math]::Ceiling($files.Count/$columns)
    $gap = 22
    $sheet = New-Canvas ($columns*$tileW+($columns+1)*$gap) ($rows*$tileH+($rows+1)*$gap)
    for ($i=0;$i -lt $files.Count;$i++) {
        $x=$gap+($i%$columns)*($tileW+$gap);$y=$gap+[Math]::Floor($i/$columns)*($tileH+$gap)
        Draw-Art $sheet.Graphics $files[$i].FullName $x $y $tileW $tileH
    }
    Save-Canvas $sheet $target
}
Build-ContactSheet $cardDir (Join-Path $PSScriptRoot '卡牌机制_12张总览.png') 3 720 480
Build-ContactSheet $gridDir (Join-Path $PSScriptRoot '地格机制_5张总览.png') 3 540 540
$cardFiles = @(Get-ChildItem -LiteralPath $cardDir -Filter '*.png' | Select-Object -ExpandProperty FullName)
$gridFiles = @(Get-ChildItem -LiteralPath $gridDir -Filter '*.png' | Select-Object -ExpandProperty FullName)
Compress-Archive -LiteralPath $cardFiles -DestinationPath (Join-Path $PSScriptRoot '鸭子军团_12张卡牌机制图.zip') -Force
Compress-Archive -LiteralPath @($gridDir,$iconDir) -DestinationPath (Join-Path $PSScriptRoot '鸭子军团_地格说明及正方形图标.zip') -Force
Write-Output "Created $($cardFiles.Count) card explainers, $($gridFiles.Count) square grid explainers, 5 square transparent icons, 2 overview images and 2 ZIP packages. All text fits."
