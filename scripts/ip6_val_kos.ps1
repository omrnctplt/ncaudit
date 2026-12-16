# İP6 val metrikleri: iki paralel süreç (her biri CTU'nun yarısı, sonra UNSW'nin yarısı). Kullanım: powershell -File scripts\ip6_val_kos.ps1
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force results\ip6_val | Out-Null
foreach ($g in @(@{ad="A"; t="1 2 3 4 5"}, @{ad="B"; t="6 7 8 9 10"})) {
  $komut = "`$env:PYTHONIOENCODING='utf-8'; " +
    "& .\.venv\Scripts\python.exe -X utf8 scripts\ip6_val_metrikleri.py --deney configs\experiments\ip5_ctu_ana.yaml --tohumlar $($g.t) *>> results\ip6_val\log_$($g.ad).txt; " +
    "& .\.venv\Scripts\python.exe -X utf8 scripts\ip6_val_metrikleri.py --deney configs\experiments\ip5_unsw_ana.yaml --tohumlar $($g.t) *>> results\ip6_val\log_$($g.ad).txt; " +
    "'BITTI' | Out-File -Append results\ip6_val\log_$($g.ad).txt"
  $p = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-Command',$komut -WindowStyle Hidden -PassThru
  "$($g.ad): PID $($p.Id)"
}
