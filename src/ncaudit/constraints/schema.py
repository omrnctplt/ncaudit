"""YAML kısıt tanım dosyasının şeması, yükleyicisi ve açılımı.

Bir veri seti YAML'ı üç bölümden oluşur (tam örnek: configs/datasets/*.yaml):

    schema_version: 1
    dataset:   {...}          # veri dosyaları, etiket, kategorik sütunlar, bölme (data.py okur)
    params:    {beta: 2}      # şablonlarda {beta} olarak kullanılabilen sabitler
    features:                 # sütun özellikleri; sırayla uygulanır, sonraki kural öncekini ezer
      defaults: {type: real}
      table: {path: ..., columns: {name: feature, type: type, mutable: mutable, min: min, max: max}}  # isteğe bağlı
      rules:
        - match: [spkts, sbytes]          # tam ad ya da glob deseni ('bytes_out_*')
          type: int
    levels:
      K1:
        mutable: [dur, spkts, ...]        # saldırganın doğrudan değiştirebileceği sütunlar ('*' = hepsi)
        increase_only: [dur, spkts, ...]  # azaltılamaz (mutable'ın alt kümesi olmalı)
        bounds: data                      # data | table | none   (sınırlar train verisinden / tablodan / yok)
        enforce_types: false              # tamsayı tipli sütunlarda tamsayılık denetlensin mi
        relations:                        # denetlenecek ilişki kısıtları
          - name: paket_boyutu
            expr: "sbytes <= 1504 * spkts"
            atol: 0                       # isteğe bağlı tolerans (eşitlik ve eşitsizlik)
            rtol: 0
          - foreach: {c: [dur, spkts]}    # kartezyen çarpım ile açılır; {c} yerine konur
            name: "butce_{c}"
            expr: "{c} <= {beta} * orig({c})"
        derived:                          # onarımda yeniden hesaplanan sütunlar (sırayla)
          - target: smean
            expr: "round_half_up(safe_div(sbytes, spkts, 0))"
      K2:
        extends: K1                       # K1'in tüm alanlarını alır; burada yazılan alanlar onların üzerine yazar
        mutable: [dur, spkts, sbytes]     # (listeler birleştirilmez; ekleme için `add_relations` / `add_derived`)
        add_relations: [...]

Bu modül yalnızca okur, denetler ve açar; veriye ya da modele dokunmaz. Sütun adlarına bağlama (desenleri gerçek
sütunlara çözme, bilinmeyen sütunları yakalama) `engine.seviye_kur()` ile, veri sütun listesi verilerek yapılır.
"""
from __future__ import annotations

import fnmatch
import itertools
import math
import string
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .expr import Ifade, IfadeHatasi, derle

__all__ = ["SemaHatasi", "KisitTanimi", "TuretilmisTanim", "SeviyeTanimi", "VeriSetiTanimi", "yukle", "yukle_metin"]

TIPLER = {"real", "int", "cat", "auto"}   # auto: train'de tüm değerler tamsayıysa int, değilse real
SINIR_KAYNAKLARI = {"data", "table", "none"}
UST_ANAHTARLAR = {"schema_version", "dataset", "params", "fit", "features", "levels"}
FIT_TOPLAYICILAR = {"median", "mean", "min", "max"}
OZELLIK_ANAHTARLARI = {"defaults", "table", "rules"}
KURAL_ANAHTARLARI = {"match", "type", "min", "max"}
TABLO_ANAHTARLARI = {"path", "columns"}
TABLO_SUTUNLARI = {"name", "type", "mutable", "increase_only", "min", "max"}
TABLO_ISARETI = "@table"   # mutable/increase_only listelerinde: "özellik tablosunda işaretli sütunlar"
SEVIYE_ANAHTARLARI = {"extends", "description", "mutable", "perturb", "increase_only", "bounds", "enforce_types",
                      "relations", "derived", "add_relations", "add_derived"}
KISIT_ANAHTARLARI = {"name", "expr", "atol", "rtol", "foreach", "description"}
TURETILMIS_ANAHTARLARI = {"target", "expr", "foreach", "description"}


class SemaHatasi(ValueError):
    """YAML dosyası şemaya uymuyor. Mesaj, hatanın dosyadaki yerini (yol) içerir."""


# ----------------------------------------------------------------------------------------------- veri yapıları
@dataclass
class KisitTanimi:
    ad: str
    ifade: Ifade
    atol: float = 0.0
    rtol: float = 0.0


@dataclass
class TuretilmisTanim:
    hedef: str
    ifade: Ifade


@dataclass
class FitTanimi:
    """Train verisinden tahmin edilen sabit: toplayici(ifade) [where koşulu sağlanan, sonlu satırlarda]."""
    ad: str
    toplayici: str
    ifade: Ifade
    kosul: Ifade | None = None


@dataclass
class SeviyeTanimi:
    ad: str
    mutable: list[str]              # desenler (henüz çözülmemiş): değişmesine izin verilen sütunlar
    perturb: list[str] | None       # saldırının doğrudan değiştirdiği sütunlar (None = mutable ile aynı);
                                    # geri kalan mutable sütunlar yalnız onarımla (derived) değişir
    increase_only: list[str]
    bounds: str
    enforce_types: bool
    relations: list[KisitTanimi]
    derived: list[TuretilmisTanim]
    description: str = ""


@dataclass
class VeriSetiTanimi:
    kaynak_yol: Path | None
    dataset: dict[str, Any]
    params: dict[str, Any]
    ozellik_varsayilan: dict[str, Any]
    ozellik_tablosu: dict[str, Any] | None
    ozellik_kurallari: list[dict[str, Any]]
    seviyeler: dict[str, SeviyeTanimi] = field(default_factory=dict)
    fit: dict[str, "FitTanimi"] = field(default_factory=dict)


# ----------------------------------------------------------------------------------------------- yükleme
def yukle(yol: str | Path, params: dict | None = None) -> VeriSetiTanimi:
    """params: YAML'daki params'ın üzerine yazar (ör. deneyde {'beta': 5})."""
    yol = Path(yol)
    return yukle_metin(yol.read_text(encoding="utf-8"), kaynak_yol=yol, params=params)


def yukle_metin(metin: str, kaynak_yol: Path | None = None, params: dict | None = None) -> VeriSetiTanimi:
    try:
        ham = yaml.safe_load(metin)
    except yaml.YAMLError as e:
        raise SemaHatasi(f"YAML okunamadı: {e}") from None
    _sozluk(ham, "(kök)")
    _anahtarlar(ham, UST_ANAHTARLAR, "(kök)", zorunlu={"schema_version", "levels"})
    if ham["schema_version"] != 1:
        raise SemaHatasi(f"schema_version: desteklenen sürüm 1, bulunan {ham['schema_version']!r}")

    ust = params or {}
    params = dict(ham.get("params") or {})
    _sozluk(params, "params")
    bilinmeyen = set(ust) - set(params)
    if bilinmeyen:
        raise SemaHatasi(f"params: YAML'da tanımlı olmayan parametre üzerine yazılamaz: {sorted(bilinmeyen)}")
    params.update(ust)
    for k, v in params.items():
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise SemaHatasi(f"params.{k}: yalnızca sayısal değer olabilir, bulunan {v!r}")
        if not math.isfinite(v):
            raise SemaHatasi(f"params.{k}: sonlu bir sayı olmalı (bulunan {v!r}). Sınırsız durum için ilgili kuralları içermeyen ayrı bir seviye tanımlayın.")

    ozl = ham.get("features") or {}
    _sozluk(ozl, "features")
    _anahtarlar(ozl, OZELLIK_ANAHTARLARI, "features")
    varsayilan = ozl.get("defaults") or {}
    _sozluk(varsayilan, "features.defaults")
    _anahtarlar(varsayilan, KURAL_ANAHTARLARI - {"match"}, "features.defaults")
    _tip(varsayilan.get("type", "real"), "features.defaults.type")
    tablo = ozl.get("table")
    if tablo is not None:
        _sozluk(tablo, "features.table")
        _anahtarlar(tablo, TABLO_ANAHTARLARI, "features.table", zorunlu={"path", "columns"})
        _sozluk(tablo["columns"], "features.table.columns")
        _anahtarlar(tablo["columns"], TABLO_SUTUNLARI, "features.table.columns", zorunlu={"name"})
    kurallar = ozl.get("rules") or []
    if not isinstance(kurallar, list):
        raise SemaHatasi("features.rules: liste olmalı")
    for i, k in enumerate(kurallar):
        y = f"features.rules[{i}]"
        _sozluk(k, y)
        _anahtarlar(k, KURAL_ANAHTARLARI, y, zorunlu={"match"})
        k["match"] = _desen_listesi(k["match"], f"{y}.match")   # tek ad -> tek elemanlı liste
        if "type" in k:
            _tip(k["type"], f"{y}.type")

    tanim = VeriSetiTanimi(kaynak_yol, ham.get("dataset") or {}, params, varsayilan, tablo, kurallar)
    fit = ham.get("fit") or {}
    _sozluk(fit, "fit")
    for ad, f in fit.items():
        y = f"fit.{ad}"
        if not str(ad).isidentifier():
            raise SemaHatasi(f"{y}: ad geçerli bir tanımlayıcı olmalı")
        if ad in params:
            raise SemaHatasi(f"{y}: params içinde de aynı ad var")
        _sozluk(f, y)
        top = [k for k in f if k in FIT_TOPLAYICILAR]
        _anahtarlar(f, FIT_TOPLAYICILAR | {"where", "description"}, y)
        if len(top) != 1:
            raise SemaHatasi(f"{y}: tam olarak bir toplayıcı olmalı: {sorted(FIT_TOPLAYICILAR)}")
        ifade = _derle(f[top[0]], y)
        if ifade.mantiksal:
            raise SemaHatasi(f"{y}: toplanacak ifade sayısal olmalı")
        kosul = None
        if "where" in f:
            kosul = _derle(f["where"], f"{y}.where")
            if not kosul.mantiksal:
                raise SemaHatasi(f"{y}.where: bir karşılaştırma olmalı")
        if ifade.orig_degiskenler or (kosul and kosul.orig_degiskenler):
            raise SemaHatasi(f"{y}: orig() fit içinde kullanılamaz (yalnız train verisi)")
        tanim.fit[ad] = FitTanimi(ad, top[0], ifade, kosul)

    seviyeler = ham["levels"]
    _sozluk(seviyeler, "levels")
    if not seviyeler:
        raise SemaHatasi("levels: en az bir seviye tanımlanmalı")
    cozulen: dict[str, dict] = {}
    for ad in seviyeler:
        _seviye_coz(ad, seviyeler, cozulen, yigin=[])
    for ad, s in cozulen.items():
        tanim.seviyeler[ad] = _seviye_derle(ad, s, params)
    return tanim


def _seviye_coz(ad, seviyeler, cozulen, yigin):
    """`extends` kalıtımını çözer: üst seviyenin alanları alınır, alt seviyede yazılanlar üzerine yazar."""
    if ad in cozulen:
        return cozulen[ad]
    if ad in yigin:
        raise SemaHatasi(f"levels: döngüsel extends: {' -> '.join(yigin + [ad])}")
    if ad not in seviyeler:
        raise SemaHatasi(f"levels.{yigin[-1]}.extends: '{ad}' adlı seviye yok")
    s = seviyeler[ad] or {}
    y = f"levels.{ad}"
    _sozluk(s, y)
    _anahtarlar(s, SEVIYE_ANAHTARLARI, y)
    sonuc: dict[str, Any] = {}
    if "extends" in s:
        ust = _seviye_coz(s["extends"], seviyeler, cozulen, yigin + [ad])
        sonuc = {k: (list(v) if isinstance(v, list) else v) for k, v in ust.items()}
    for k, v in s.items():
        if k in ("extends", "add_relations", "add_derived"):
            continue
        sonuc[k] = v
    for ek, hedef in (("add_relations", "relations"), ("add_derived", "derived")):
        if ek in s:
            if "extends" not in s:
                raise SemaHatasi(f"{y}.{ek}: yalnızca 'extends' kullanan bir seviyede anlamlı")
            if not isinstance(s[ek], list):
                raise SemaHatasi(f"{y}.{ek}: liste olmalı")
            sonuc[hedef] = list(sonuc.get(hedef) or []) + s[ek]
    cozulen[ad] = sonuc
    return sonuc


def _seviye_derle(ad: str, s: dict, params: dict) -> SeviyeTanimi:
    y = f"levels.{ad}"
    mutable = _desen_listesi(s.get("mutable", []), f"{y}.mutable")
    perturb = _desen_listesi(s["perturb"], f"{y}.perturb") if s.get("perturb") is not None else None
    inc = _desen_listesi(s.get("increase_only", []), f"{y}.increase_only")
    bounds = s.get("bounds", "none")
    if bounds not in SINIR_KAYNAKLARI:
        raise SemaHatasi(f"{y}.bounds: {sorted(SINIR_KAYNAKLARI)} içinden biri olmalı, bulunan {bounds!r}")
    et = s.get("enforce_types", False)
    if not isinstance(et, bool):
        raise SemaHatasi(f"{y}.enforce_types: true/false olmalı")

    iliskiler = []
    for i, k in enumerate(s.get("relations") or []):
        yi = f"{y}.relations[{i}]"
        _sozluk(k, yi)
        _anahtarlar(k, KISIT_ANAHTARLARI, yi, zorunlu={"name", "expr"})
        for degerler in _foreach(k.get("foreach"), f"{yi}.foreach"):
            sablon = {**params, **degerler}
            isim = _yerlestir(k["name"], sablon, f"{yi}.name")
            metin = _yerlestir(k["expr"], sablon, f"{yi}.expr")
            ifade = _derle(metin, f"{yi} ({isim})")
            if not ifade.mantiksal:
                raise SemaHatasi(f"{yi} ({isim}): ilişki kısıtı bir karşılaştırma olmalı: {metin!r}")
            iliskiler.append(KisitTanimi(isim, ifade, _sayi(k.get("atol", 0.0), f"{yi}.atol"),
                                         _sayi(k.get("rtol", 0.0), f"{yi}.rtol")))
    adlar = [r.ad for r in iliskiler]
    tekrar = sorted({a for a in adlar if adlar.count(a) > 1})
    if tekrar:
        raise SemaHatasi(f"{y}.relations: aynı ad birden çok kez kullanılmış: {tekrar[:5]}")

    turetilmis = []
    for i, d in enumerate(s.get("derived") or []):
        yi = f"{y}.derived[{i}]"
        _sozluk(d, yi)
        _anahtarlar(d, TURETILMIS_ANAHTARLARI, yi, zorunlu={"target", "expr"})
        for degerler in _foreach(d.get("foreach"), f"{yi}.foreach"):
            sablon = {**params, **degerler}
            hedef = _yerlestir(d["target"], sablon, f"{yi}.target")
            metin = _yerlestir(d["expr"], sablon, f"{yi}.expr")
            ifade = _derle(metin, f"{yi} ({hedef})")
            if ifade.mantiksal:
                raise SemaHatasi(f"{yi} ({hedef}): türetilmiş değer sayısal bir ifade olmalı: {metin!r}")
            turetilmis.append(TuretilmisTanim(hedef, ifade))
    return SeviyeTanimi(ad, mutable, perturb, inc, bounds, et, iliskiler, turetilmis, str(s.get("description", "")))


# ----------------------------------------------------------------------------------------------- yardımcılar
def desenleri_coz(desenler: list[str], sutunlar: list[str], yer: str,
                  tablo_isaretli: list[str] | None = None) -> list[str]:
    """Desen listesini sütun adlarına çözer (sütun sırası korunur). Hiçbir sütuna uymayan desen hatadır.
    "@table" belirteci, özellik tablosunda ilgili bayrağı doğru olan sütunlara (tablo_isaretli) çözülür."""
    secilen = set()
    for d in desenler:
        if d == TABLO_ISARETI:
            if tablo_isaretli is None:
                raise SemaHatasi(f"{yer}: '@table' kullanıldı ama features.table bu bayrağı tanımlamıyor")
            secilen.update(s for s in tablo_isaretli if s in sutunlar)
            continue
        uyan = [s for s in sutunlar if fnmatch.fnmatchcase(s, d)]
        if not uyan:
            raise SemaHatasi(f"{yer}: '{d}' hiçbir sütuna uymuyor")
        secilen.update(uyan)
    return [s for s in sutunlar if s in secilen]


def _foreach(fe, yer):
    if fe is None:
        return [{}]
    _sozluk(fe, yer)
    if not fe:
        raise SemaHatasi(f"{yer}: boş olamaz")
    for k, v in fe.items():
        if not k.isidentifier():
            raise SemaHatasi(f"{yer}: değişken adı geçersiz: {k!r}")
        if not isinstance(v, list) or not v:
            raise SemaHatasi(f"{yer}.{k}: boş olmayan bir liste olmalı")
    anahtarlar = list(fe)
    return [dict(zip(anahtarlar, kombin)) for kombin in itertools.product(*(fe[k] for k in anahtarlar))]


def _yerlestir(metin, degerler, yer):
    if not isinstance(metin, str):
        raise SemaHatasi(f"{yer}: metin olmalı")
    try:
        alanlar = {a for _, a, _, _ in string.Formatter().parse(metin) if a is not None}
    except ValueError as e:
        raise SemaHatasi(f"{yer}: şablon hatalı: {e}") from None
    eksik = alanlar - set(degerler)
    if eksik:
        raise SemaHatasi(f"{yer}: tanımsız şablon değişkeni: {sorted(eksik)} (params ya da foreach'te tanımlayın)")
    return metin.format(**degerler)


def _derle(metin, yer) -> Ifade:
    try:
        return derle(metin)
    except IfadeHatasi as e:
        raise SemaHatasi(f"{yer}: {e}") from None


def _sozluk(v, yer):
    if not isinstance(v, dict):
        raise SemaHatasi(f"{yer}: anahtar-değer sözlüğü olmalı, bulunan {type(v).__name__}")


def _anahtarlar(v, izinli, yer, zorunlu=frozenset()):
    bilinmeyen = set(v) - set(izinli)
    if bilinmeyen:
        raise SemaHatasi(f"{yer}: bilinmeyen anahtar(lar): {sorted(bilinmeyen)}. İzin verilenler: {sorted(izinli)}")
    eksik = set(zorunlu) - set(v)
    if eksik:
        raise SemaHatasi(f"{yer}: zorunlu anahtar eksik: {sorted(eksik)}")


def _desen_listesi(v, yer) -> list[str]:
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
        raise SemaHatasi(f"{yer}: sütun adı ya da desen listesi olmalı")
    return list(v)


def _tip(v, yer):
    if v not in TIPLER:
        raise SemaHatasi(f"{yer}: {sorted(TIPLER)} içinden biri olmalı, bulunan {v!r}")


def _sayi(v, yer):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
        raise SemaHatasi(f"{yer}: negatif olmayan bir sayı olmalı")
    return float(v)
