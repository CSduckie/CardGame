$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$documentPath = Join-Path $root 'output/docx/Duck_Legion_Cards_and_Tiles_English.docx'
$qaDirectory = Join-Path $root 'tmp/docx/duck-legion-english'
[void](New-Item -ItemType Directory -Path $qaDirectory -Force)
$pdfPath = Join-Path $qaDirectory 'Duck_Legion_Cards_and_Tiles_English.pdf'
$word = $null
$document = $null
$ownedInstance = $false
$previousAlerts = $null
try {
    $word = New-Object -ComObject Word.Application
    $ownedInstance = $word.Documents.Count -eq 0
    if ($ownedInstance) { $word.Visible = $false }
    $previousAlerts = $word.DisplayAlerts
    $word.DisplayAlerts = 0
    $document = $word.Documents.Open($documentPath, $false, $true, $false)
    $document.Repaginate()
    $pages = $document.ComputeStatistics(2)
    $document.ExportAsFixedFormat($pdfPath, 17)
    Write-Output "Word rendered $pages pages to $pdfPath"
} finally {
    if ($null -ne $document) {
        $document.Close(0)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document)
    }
    if ($null -ne $word) {
        if ($null -ne $previousAlerts) { $word.DisplayAlerts = $previousAlerts }
        if ($ownedInstance) { $word.Quit() }
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
}
