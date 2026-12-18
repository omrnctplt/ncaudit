# K2 denetleyici düzeltmesinden sonra UNSW yeniden koşusu (docs/analiz_plani.md, değişiklik kaydı 2026-11-30). Kaldığı yerden devam eder.
# Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File scripts\k2_duzeltme_kos.ps1
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$utf8 = New-Object System.Text.UTF8Encoding $false
function Logla([string]$dosya) { process { [IO.File]::AppendAllText((Join-Path $PWD.Path $dosya), "$_`n", $utf8) } }
$ncaudit = ".\.venv\Scripts\ncaudit.exe"
New-Item -ItemType Directory -Force results\k2_duzeltme | Out-Null
foreach ($ad in @("ip5_doyum_unsw_taban", "ip5_doyum_unsw_doyum", "ip7_2x2_unsw", "ip5_unsw_ana")) {
  $log = "results\k2_duzeltme\log_$ad.txt"
  "=== $ad başladı: $(Get-Date -Format s)" | Logla results\k2_duzeltme\zincir.txt
  & $ncaudit deney "configs\experiments\$ad.yaml" --out results 2>&1 | Logla $log
  "=== $ad bitti (çıkış $LASTEXITCODE): $(Get-Date -Format s)" | Logla results\k2_duzeltme\zincir.txt
  & $ncaudit rapor "results\$ad" 2>&1 | Logla $log
}
"=== ZİNCİR TAMAMLANDI: $(Get-Date -Format s)" | Logla results\k2_duzeltme\zincir.txt
