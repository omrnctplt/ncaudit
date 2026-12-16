# İP5 tam deney zinciri (analiz planı: docs/analiz_plani.md). Kaldığı yerden devam eder: yeniden çalıştırmak güvenlidir.
# Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File scripts\ip5_kos.ps1
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$ncaudit = ".\.venv\Scripts\ncaudit.exe"
New-Item -ItemType Directory -Force results\ip5 | Out-Null
$sira = @(
  "ip5_doyum_unsw_taban", "ip5_doyum_unsw_doyum", "ip5_doyum_ctu_taban", "ip5_doyum_ctu_doyum",
  "ip5_unsw_ana", "ip5_unsw_beta", "ip5_ctu_ana", "ip5_ctu_beta"
)
foreach ($ad in $sira) {
  $log = "results\ip5\log_$ad.txt"
  "=== $ad başladı: $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 results\ip5\zincir.txt
  & $ncaudit deney "configs\experiments\$ad.yaml" --out results *>> $log
  "=== $ad bitti (çıkış $LASTEXITCODE): $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 results\ip5\zincir.txt
  & $ncaudit rapor "results\$ad" *>> $log
}
"=== ZİNCİR TAMAMLANDI: $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 results\ip5\zincir.txt
