# İP5 tam deney zinciri (analiz planı: docs/analiz_plani.md). Kaldığı yerden devam eder: yeniden çalıştırmak güvenlidir.
# Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File scripts\ip5_kos.ps1
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$utf8 = New-Object System.Text.UTF8Encoding $false
function Logla([string]$dosya) { process { [IO.File]::AppendAllText((Join-Path $PWD.Path $dosya), "$_`n", $utf8) } }
$ncaudit = ".\.venv\Scripts\ncaudit.exe"
New-Item -ItemType Directory -Force results\ip5 | Out-Null
$sira = @(
  "ip5_doyum_unsw_taban", "ip5_doyum_unsw_doyum", "ip5_doyum_ctu_taban", "ip5_doyum_ctu_doyum",
  "ip5_unsw_ana", "ip5_unsw_beta", "ip5_ctu_ana", "ip5_ctu_beta"
)
foreach ($ad in $sira) {
  $log = "results\ip5\log_$ad.txt"
  "=== $ad başladı: $(Get-Date -Format s)" | Logla results\ip5\zincir.txt
  & $ncaudit deney "configs\experiments\$ad.yaml" --out results 2>&1 | Logla $log
  "=== $ad bitti (çıkış $LASTEXITCODE): $(Get-Date -Format s)" | Logla results\ip5\zincir.txt
  & $ncaudit rapor "results\$ad" 2>&1 | Logla $log
}
"=== ZİNCİR TAMAMLANDI: $(Get-Date -Format s)" | Logla results\ip5\zincir.txt
