"""Bağımsızlık güvencesi. Her commit'ten önce çalıştırılır.

1. Depodaki dosyalarda TÜBİTAK projesinin klasör adı/yolu geçmemeli.
   Kayıt ve referans dosyaları tarama dışıdır.
2. src/, tests/, configs/, examples/ altında legacy/ klasöründen import yapılmamalı;
   src/, configs/, examples/ legacy/ yoluna (dosya okumak için) atıf yapmamalı.
3. Depoda başka bir yere işaret eden symlink ya da junction olmamalı.
"""
import ast
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Eski klasörün adı parçalardan kurulur; düz yazılsaydı bu dosya kendi kendini yakalardı.
_ESKI_AD = "-".join(["adversarial", "ids"])
YASAK = re.compile(re.escape(_ESKI_AD), re.IGNORECASE)

ATLANAN_KLASORLER = {".git", "legacy", "data", "__pycache__", ".pytest_cache", "node_modules"}
ATLANAN_DOSYALAR: set = set()
METIN_UZANTILARI = {".py", ".md", ".txt", ".yaml", ".yml", ".toml", ".json", ".cfg", ".ini",
                    ".csv", ".ps1", ".html", ".js", ".gitignore", ""}


def _atla(p: Path) -> bool:
    parcalar = p.relative_to(ROOT).parts
    return any(x in ATLANAN_KLASORLER or x.startswith(".venv") for x in parcalar)


def _dosyalar(kok: Path):
    for d, alt, dosyalar in os.walk(kok):
        alt[:] = [a for a in alt if not _atla(Path(d) / a)]
        for f in dosyalar:
            yield Path(d) / f


def test_eski_proje_adi_gecmiyor():
    bulunan = []
    for f in _dosyalar(ROOT):
        if f in ATLANAN_DOSYALAR or f.suffix.lower() not in METIN_UZANTILARI:
            continue
        try:
            metin = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if YASAK.search(metin) or YASAK.search(str(f.relative_to(ROOT))):
            bulunan.append(str(f.relative_to(ROOT)))
    assert not bulunan, f"Eski proje klasörünün adı şu dosyalarda geçiyor: {bulunan}"


def _legacy_importlari(f: Path) -> list[str]:
    agac = ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
    hatalar = []
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Import):
            adlar = [a.name for a in dugum.names]
        elif isinstance(dugum, ast.ImportFrom):
            adlar = [dugum.module or ""]
        else:
            continue
        hatalar += [f"{f.relative_to(ROOT)}:{dugum.lineno} -> {a}" for a in adlar
                    if a == "legacy" or a.startswith("legacy.")]
    return hatalar


def test_legacy_import_edilmiyor():
    hatalar = []
    for klasor in ["src", "tests", "configs", "examples"]:
        for f in _dosyalar(ROOT / klasor):
            if f.suffix == ".py":
                hatalar += _legacy_importlari(f)
    assert not hatalar, f"legacy/ klasöründen import var: {hatalar}"


def test_legacy_yoluna_atif_yok():
    desen = re.compile(r"(^|[\s\"'=:/\\(])legacy[/\\]")
    bulunan = []
    for klasor in ["src", "configs", "examples"]:
        for f in _dosyalar(ROOT / klasor):
            if f.suffix.lower() in METIN_UZANTILARI and desen.search(f.read_text(encoding="utf-8", errors="ignore")):
                bulunan.append(str(f.relative_to(ROOT)))
    assert not bulunan, f"legacy/ yoluna atıf var (oradan okuma yasak): {bulunan}"


def test_symlink_ya_da_junction_yok():
    bulunan = []
    for d, alt, dosyalar in os.walk(ROOT):
        if _atla(Path(d)) and Path(d) != ROOT:
            alt[:] = []
            continue
        for ad in alt + dosyalar:
            p = Path(d) / ad
            if p.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p)):
                bulunan.append(str(p.relative_to(ROOT)))
        alt[:] = [a for a in alt if not _atla(Path(d) / a)]
    assert not bulunan, f"Symlink/junction bulundu: {bulunan}"
