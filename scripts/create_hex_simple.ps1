$ErrorActionPreference = "Stop"
$root = "C:\pyRRPN"
$outDir = Join-Path $root "config\programs"
$outFile = Join-Path $outDir "hex_simple.hp41"
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$content = @"
LBL HEX
CF 22
CF 23
"INPUT?"
PROMPT
FS?C 22
GTO 02
FS?C 23
GTO 01
ASTO X
10.01501
STO 02
LBL 03
RDN
RCL IND 02
X=Y?
GTO 04
ISG 02
GTO 03
RTN
LBL 04
RCL 02
INT
RTN
LBL 02
RTN
LBL A
CF 22
CF 23
"0"
ASTO 00
"1"
ASTO 01
"2"
ASTO 02
"3"
ASTO 03
"4"
ASTO 04
"5"
ASTO 05
"6"
ASTO 06
"7"
ASTO 07
"8"
ASTO 08
"9"
ASTO 09
"A"
ASTO 10
"B"
ASTO 11
"C"
ASTO 12
"D"
ASTO 13
"E"
ASTO 14
"F"
ASTO 15
"LISTO"
ASTO X
END
"@
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($outFile, $content, $utf8NoBom)
Write-Host "Creado $outFile"
