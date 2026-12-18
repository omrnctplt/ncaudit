# 2×2 keşifsel ayrıştırma zinciri (docs/analiz_plani.md, değişiklik kaydı 2026-11-30). Kaldığı yerden devam eder.
# Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File scripts\ip7_kos.ps1
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$utf8 = New-Object System.Text.UTF8Encoding $false
function Logla([string]$dosya) { process { [IO.File]::AppendAllText((Join-Path $PWD.Path $dosya), "$_`n", $utf8) } }
$ncaudit = ".\.venv\Scripts\ncaudit.exe"
New-Item -ItemType Directory -Force results\ip7 | Out-Null
foreach ($ad in @("ip7_2x2_unsw", "ip7_2x2_ctu")) {
  $log = "results\ip7\log_$ad.txt"
  "=== $ad başladı: $(Get-Date -Format s)" | Logla results\ip7\zincir.txt
  & $ncaudit deney "configs\experiments\$ad.yaml" --out results 2>&1 | Logla $log
  "=== $ad bitti (çıkış $LASTEXITCODE): $(Get-Date -Format s)" | Logla results\ip7\zincir.txt
}
"=== ZİNCİR TAMAMLANDI: $(Get-Date -Format s)" | Logla results\ip7\zincir.txt
