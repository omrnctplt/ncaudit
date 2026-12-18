# İP6 val metrikleri: iki paralel süreç (her biri CTU'nun yarısı, sonra UNSW'nin yarısı). Kullanım: powershell -File scripts\ip6_val_kos.ps1
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force results\ip6_val | Out-Null
foreach ($g in @(@{ad="A"; t="1 2 3 4 5"}, @{ad="B"; t="6 7 8 9 10"})) {
  $log = Join-Path $PWD.Path "results\ip6_val\log_$($g.ad).txt"
  $komut = "`$env:PYTHONIOENCODING='utf-8'; " +
    "[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding `$false; " +
    "`$utf8 = New-Object System.Text.UTF8Encoding `$false; " +
    "function Logla { process { [IO.File]::AppendAllText('$log', [string]`$_ + [char]10, `$utf8) } }; " +
    "& .\.venv\Scripts\python.exe -X utf8 scripts\ip6_val_metrikleri.py --deney configs\experiments\ip5_ctu_ana.yaml --tohumlar $($g.t) 2>&1 | Logla; " +
    "& .\.venv\Scripts\python.exe -X utf8 scripts\ip6_val_metrikleri.py --deney configs\experiments\ip5_unsw_ana.yaml --tohumlar $($g.t) 2>&1 | Logla; " +
    "'BITTI' | Logla"
  $p = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-Command',$komut -WindowStyle Hidden -PassThru
  "$($g.ad): PID $($p.Id)"
}
