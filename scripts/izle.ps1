# Deney izleme paneli: İP5 zinciri, şu an koşan deneyin logu, val süreçleri, bellek ve python süreçleri.
# Yalnızca OKUR; hiçbir süreci durdurmaz, hiçbir dosyaya yazmaz. Çıkmak için Ctrl+C (deneyler etkilenmez).
# Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File scripts\izle.ps1
#                    seçenekler: -Saniye 15 (yenileme aralığı)   -Bir (tek sefer göster ve çık)
param([int]$Saniye = 10, [switch]$Bir)
Set-Location (Split-Path -Parent $PSScriptRoot)
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function Onar([string]$s) {
    # PowerShell 5.1 yönlendirmesi UTF-8 baytları yanlış kod sayfasıyla yazıyor (yalnız görüntü sorunu; sonuçlar etkilenmez)
    if ($s -match "[├┼─]") { return [Text.Encoding]::UTF8.GetString([Text.Encoding]::GetEncoding(857).GetBytes($s)) }
    if ($s -match "[ÃÅÄ]") { return [Text.Encoding]::UTF8.GetString([Text.Encoding]::GetEncoding(1252).GetBytes($s)) }
    $s
}
function Kisalt([string]$s) {
    $s = Onar (($s -split "`r")[-1])                            # ilerleme çubuklarının son hâli
    $w = [Math]::Max(40, $Host.UI.RawUI.WindowSize.Width - 4)
    if ($s.Length -gt $w) { $s.Substring(0, $w - 1) + "…" } else { $s }
}
function Son([string]$dosya, [int]$n) {
    if (Test-Path $dosya) { Get-Content $dosya -Encoding utf8 -Tail $n | ForEach-Object { "  " + (Kisalt $_) } }
    else { "  (henüz yok: $dosya)" }
}
function Baslik([string]$t) { Write-Host ""; Write-Host "── $t " -ForegroundColor Cyan }

while ($true) {
    $satirlar = @()
    Clear-Host
    Write-Host ("ncaudit izleme — {0}   (yenileme {1} sn, çıkış Ctrl+C; deneyler etkilenmez)" -f (Get-Date -Format "HH:mm:ss"), $Saniye) -ForegroundColor Yellow

    # 1) Zincir: biten / koşan deneyler
    Baslik "İP5 zinciri (8 deney)"
    $z = "results\ip5\zincir.txt"
    $su_an = $null
    if (Test-Path $z) {
        $zs = Get-Content $z -Encoding utf8
        $biten = @($zs | Where-Object { $_ -match "bitti" }).Count
        foreach ($l in $zs) { if ($l -match "^=== (\S+) ba") { $su_an = $Matches[1] } }
        if ($zs -match "TAMAMLANDI") { $su_an = $null }
        Write-Host ("  Biten: {0}/8   Şu an: {1}" -f $biten, ($(if ($su_an) { $su_an } else { "—" })))
        $zs | Select-Object -Last 4 | ForEach-Object { "  " + (Kisalt $_) }
    } else { "  (zincir henüz başlamadı)" }

    # 2) Koşan deneyin logu
    if ($su_an) {
        Baslik "Şu anki deney logu: $su_an (son 8 satır)"
        Son "results\ip5\log_$su_an.txt" 8
    }

    # 3) Val süreçleri
    Baslik "Val metrikleri (A: tohum 1–5, B: tohum 6–10)"
    foreach ($k in "A", "B") {
        $f = "results\ip6_val\log_$k.txt"
        $durum = if ((Test-Path $f) -and (Select-String -Path $f -Pattern "BITTI" -Quiet)) { " [BİTTİ]" } else { "" }
        Write-Host "  $k$durum"
        Son $f 2
    }

    # 4) Bellek ve python süreçleri
    Baslik "Bilgisayar"
    $os = Get-CimInstance Win32_OperatingSystem
    "  Boş bellek: {0:N1} / {1:N1} GB" -f ($os.FreePhysicalMemory / 1MB), ($os.TotalVisibleMemorySize / 1MB)
    $py = Get-CimInstance Win32_Process -Filter "Name='python.exe'"
    foreach ($p in $py) {
        $g = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
        if (-not $g -or $g.WorkingSet64 -lt 50MB) { continue }    # venv başlatıcı kabukları atla
        $ne = if ($p.CommandLine -match "ip6_val") { "val" } elseif ($p.CommandLine -match "deney") { "deney" } else { "diğer" }
        $ek = if ($p.CommandLine -match "--tohumlar ([\d ]+)") { " tohum " + $Matches[1].Trim() } elseif ($p.CommandLine -match "(ip5_\w+)\.yaml") { " " + $Matches[1] } else { "" }
        "  PID {0,-6} {1,-6}{2,-28} bellek {3,5:N1} GB   CPU süresi {4:hh\:mm\:ss}" -f $p.ProcessId, $ne, $ek, ($g.WorkingSet64 / 1GB), $g.TotalProcessorTime
    }

    if ($Bir) { break }
    Start-Sleep -Seconds $Saniye
}
