"""Kısıt motoru: YAML'daki bir seviyeyi gerçek sütunlara bağlar ve örneklerin geçerliliğini denetler.

Tüm denetim ORİJİNAL birimlerde, pandas DataFrame üzerinde yapılır (ölçekleme/one-hot model tarafının işidir).

    tanim  = yukle("configs/datasets/unsw_nb15.yaml")
    seviye = seviye_kur(tanim, "K2", sutunlar=list(X.columns), train=X_train)
    rapor  = seviye.denetle(X_orig, X_adv)        # satır başına ihlal tablosu
    rapor.gecerli                                  # bool dizi
    rapor.ozet()                                   # ihlal türlerine göre sayım

Denetlenen kurallar (her biri ayrı sütun):
    izinsiz_degisim   değiştirilemez bir sütun değişti
    azalma            yalnızca artırılabilir bir sütun azaldı
    sinir_disi        bir değer [alt, üst] sınırının dışında
    tip_ihlali        tamsayı tipli bir sütun tamsayı değil (yalnız enforce_types: true ise)
    iliski:<ad>       ilişki kısıtı sağlanmıyor (her kısıt için ayrı)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .expr import NumpyArkaUc
from .schema import KisitTanimi, SemaHatasi, TuretilmisTanim, VeriSetiTanimi, desenleri_coz

__all__ = ["CozulmusSeviye", "DenetimRaporu", "seviye_kur", "ozellik_tipleri", "ozellik_tablosu_oku"]

# Değişmezlik ve sınır karşılaştırmalarında kayan nokta toleransı (göreli). Saldırı örnekleri float64 ve
# orig + delta*aralık biçiminde üretilir; yalnız float64 kırıntıları "değişmedi" sayılır.
GORELI_TOL = 1e-12   # 1e-9 büyük değerlerde (ör. 1,3e9 zaman damgası) +1 değişimi gizliyordu (M3.4 çapraz doğrulama)
MUTLAK_TOL = 1e-12


@dataclass
class DenetimRaporu:
    tablo: pd.DataFrame                      # satır başına bool ihlal sütunları
    iliski_adlari: list[str] = field(default_factory=list)

    @property
    def gecerli(self) -> np.ndarray:
        return ~self.tablo.any(axis=1).to_numpy()

    def ozet(self) -> pd.Series:
        """İhlal türlerine göre ihlal eden satır sayısı (ilişkiler toplu ve tek tek)."""
        t = self.tablo
        s = {c: int(t[c].sum()) for c in ("izinsiz_degisim", "azalma", "sinir_disi", "tip_ihlali") if c in t}
        il = [c for c in t.columns if c.startswith("iliski:")]
        s["iliski_herhangi"] = int(t[il].any(axis=1).sum()) if il else 0
        for c in il:
            if t[c].any():
                s[c] = int(t[c].sum())
        s["gecersiz_satir"] = int((~self.gecerli).sum())
        s["satir"] = int(len(t))
        return pd.Series(s)


@dataclass
class CozulmusSeviye:
    ad: str
    sutunlar: list[str]
    tipler: dict[str, str]
    mutable: np.ndarray            # bool, sütun sırasında: değişmesine izin verilen
    perturb: np.ndarray            # bool: saldırının doğrudan değiştirdiği (mutable'ın alt kümesi)
    increase_only: np.ndarray      # bool
    alt: np.ndarray                # float; NaN = sınır yok
    ust: np.ndarray
    enforce_types: bool
    relations: list[KisitTanimi]
    derived: list[TuretilmisTanim]
    sabitler: dict[str, float] = field(default_factory=dict)   # fit bölümünden, yalnız train ile

    # ------------------------------------------------------------------------------------------ yardımcılar
    def sutun(self, ad: str) -> int:
        return self.sutunlar.index(ad)

    @property
    def degistirilebilir(self) -> list[str]:
        return [s for s, m in zip(self.sutunlar, self.mutable) if m]

    @property
    def dogrudan(self) -> list[str]:
        return [s for s, m in zip(self.sutunlar, self.perturb) if m]

    @property
    def tamsayi_maskesi(self) -> np.ndarray:
        return np.array([self.tipler[s] == "int" for s in self.sutunlar])

    @property
    def sayisal_maske(self) -> np.ndarray:
        return np.array([self.tipler[s] != "cat" for s in self.sutunlar])

    # ------------------------------------------------------------------------------------------ denetim
    def denetle(self, orig: pd.DataFrame, adv: pd.DataFrame) -> DenetimRaporu:
        """orig: saldırı öncesi, adv: saldırı sonrası satırlar (aynı sıra, aynı sütunlar, orijinal birim)."""
        if len(orig) != len(adv):
            raise ValueError("orig ve adv aynı sayıda satır içermeli")
        eksik = [s for s in self.sutunlar if s not in adv.columns or s not in orig.columns]
        if eksik:
            raise ValueError(f"Denetlenecek veride eksik sütun: {eksik[:5]}")
        sayisal = self.sayisal_maske
        say_sut = [s for s, m in zip(self.sutunlar, sayisal) if m]
        cat_sut = [s for s, m in zip(self.sutunlar, sayisal) if not m]
        O = orig[say_sut].to_numpy(dtype=float)
        A = adv[say_sut].to_numpy(dtype=float)
        mut = self.mutable[sayisal]
        inc = self.increase_only[sayisal]
        tol = GORELI_TOL * np.maximum(np.abs(O), 1.0) + MUTLAK_TOL

        fark = np.abs(A - O) > tol
        izinsiz = fark[:, ~mut].any(axis=1)
        if cat_sut:
            cat_mut = self.mutable[~sayisal]
            sabit = [c for c, m in zip(cat_sut, cat_mut) if not m]
            if sabit:
                izinsiz |= (orig[sabit].to_numpy() != adv[sabit].to_numpy()).any(axis=1)
        azalma = ((O - A) > tol)[:, inc].any(axis=1)

        alt, ust = self.alt[sayisal], self.ust[sayisal]
        sinir_tol = GORELI_TOL * np.maximum(np.abs(np.nan_to_num(np.stack([alt, ust]))), 1.0).max(axis=0) + MUTLAK_TOL
        with np.errstate(invalid="ignore"):
            disarda = (A < alt - sinir_tol) | (A > ust + sinir_tol) | np.isnan(A)
        sinir = disarda.any(axis=1)

        kol = {"izinsiz_degisim": izinsiz, "azalma": azalma, "sinir_disi": sinir}
        if self.enforce_types:
            im = self.tamsayi_maskesi[sayisal]
            kol["tip_ihlali"] = (np.abs(A[:, im] - np.round(A[:, im])) > tol[:, im]).any(axis=1) if im.any() \
                else np.zeros(len(A), bool)

        coz = _cozucu(adv, self.sabitler)
        ocoz = _cozucu(orig, self.sabitler)
        au = NumpyArkaUc()
        for r in self.relations:
            ok = r.ifade.sagla(coz, au, ocoz, self.sutunlar, atol=r.atol, rtol=r.rtol)
            kol[f"iliski:{r.ad}"] = ~np.broadcast_to(np.asarray(ok, dtype=bool), (len(adv),))
        return DenetimRaporu(pd.DataFrame(kol, index=adv.index), [r.ad for r in self.relations])


def _cozucu(df: pd.DataFrame, sabitler: dict | None = None):
    onbellek: dict[str, np.ndarray] = {}
    sabitler = sabitler or {}

    def coz(ad: str) -> np.ndarray:
        if ad not in onbellek:
            if ad not in df.columns and ad in sabitler:
                return np.asarray(sabitler[ad], dtype=float)
            if ad not in df.columns:
                raise KeyError(f"İfadede geçen sütun veride yok: {ad}")
            s = df[ad]
            # sayısal sütun float olarak; kategorik (metin) sütun ham haliyle (yalnız `ad == 'metin'` için)
            onbellek[ad] = s.to_numpy(dtype=float) if pd.api.types.is_numeric_dtype(s) else s.to_numpy()
        return onbellek[ad]
    return coz


# ---------------------------------------------------------------------------------------------- kurulum
def ozellik_tablosu_oku(tanim: VeriSetiTanimi, kok: Path | None = None) -> pd.DataFrame | None:
    """features.table varsa CSV'yi okuyup sütun adlarını standart adlara (name, type, mutable, ...) çevirir.
    Yol önce çalışma dizinine, yoksa YAML dosyasının klasörüne göre çözülür."""
    t = tanim.ozellik_tablosu
    if t is None:
        return None
    yol = Path(t["path"])
    adaylar = [yol] if yol.is_absolute() else [Path(kok or Path.cwd()) / yol]
    if not yol.is_absolute() and tanim.kaynak_yol is not None:
        adaylar.append(tanim.kaynak_yol.parent / yol)
    for a in adaylar:
        if a.exists():
            df = pd.read_csv(a)
            break
    else:
        raise SemaHatasi(f"features.table.path: dosya bulunamadı: {t['path']} (denenen: {[str(a) for a in adaylar]})")
    harita = t["columns"]
    eksik = [v for v in harita.values() if v not in df.columns]
    if eksik:
        raise SemaHatasi(f"features.table.columns: tabloda olmayan sütun(lar): {eksik}")
    out = df[list(harita.values())].copy()
    out.columns = list(harita.keys())
    for b in ("mutable", "increase_only"):
        if b in out:
            out[b] = out[b].map(_bool)
    if "type" in out:
        out["type"] = out["type"].astype(str).str.strip().str.lower()
        bilinmeyen = sorted(set(out["type"]) - {"real", "int", "cat"})
        if bilinmeyen:
            raise SemaHatasi(f"features.table: bilinmeyen tip(ler): {bilinmeyen} (real/int/cat beklenir)")
    return out.set_index("name")


def _bool(v) -> bool:
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    s = str(v).strip().lower()
    if s in ("true", "1", "yes", "evet"):
        return True
    if s in ("false", "0", "no", "hayir", "hayır", "nan", ""):
        return False
    raise SemaHatasi(f"features.table: mantıksal değer bekleniyordu, bulunan {v!r}")


def ozellik_tipleri(tanim: VeriSetiTanimi, sutunlar: list[str], tablo: pd.DataFrame | None,
                    train: pd.DataFrame | None = None) -> dict[str, str]:
    """Tip çözümü: defaults → özellik tablosu → features.rules (sırayla; sonraki öncekini ezer).
    'auto': train'de tüm değerleri tamsayı olan sayısal sütun int, diğer sayısal sütun real, metin sütun cat."""
    tip = {s: tanim.ozellik_varsayilan.get("type", "real") for s in sutunlar}
    if tablo is not None and "type" in tablo:
        for s in sutunlar:
            if s in tablo.index:
                tip[s] = tablo.at[s, "type"]
    for i, k in enumerate(tanim.ozellik_kurallari):
        if "type" in k:
            for s in desenleri_coz(k["match"], sutunlar, f"features.rules[{i}].match"):
                tip[s] = k["type"]
    oto = [s for s in sutunlar if tip[s] == "auto"]
    if oto:
        if train is None:
            raise SemaHatasi(f"type: auto için eğitim verisi (train) verilmeli (sütunlar: {oto[:5]})")
        for s in oto:
            v = train[s]
            if not pd.api.types.is_numeric_dtype(v):
                tip[s] = "cat"
            else:
                a = v.to_numpy(dtype=float)
                a = a[np.isfinite(a)]
                tip[s] = "int" if np.all(a == np.round(a)) else "real"
    return tip


def seviye_kur(tanim: VeriSetiTanimi, seviye_ad: str, sutunlar: list[str], train: pd.DataFrame | None = None,
               tablo: pd.DataFrame | None = None, kok: Path | None = None) -> CozulmusSeviye:
    """Seviyeyi sütunlara bağlar. bounds: data ise `train` (yalnız eğitim verisi!) zorunludur."""
    if seviye_ad not in tanim.seviyeler:
        raise SemaHatasi(f"'{seviye_ad}' adlı seviye yok. Tanımlı seviyeler: {list(tanim.seviyeler)}")
    s = tanim.seviyeler[seviye_ad]
    y = f"levels.{seviye_ad}"
    sutunlar = list(sutunlar)
    if tablo is None:
        tablo = ozellik_tablosu_oku(tanim, kok)
    tipler = ozellik_tipleri(tanim, sutunlar, tablo, train)

    def tablo_bayragi(b):
        if tablo is None or b not in tablo:
            return None
        return [n for n in tablo.index[tablo[b].to_numpy()] if n in sutunlar]

    mut_adlar = set(desenleri_coz(s.mutable, sutunlar, f"{y}.mutable", tablo_bayragi("mutable"))) if s.mutable else set()
    inc_adlar = set(desenleri_coz(s.increase_only, sutunlar, f"{y}.increase_only",
                                  tablo_bayragi("increase_only"))) if s.increase_only else set()
    disarida = sorted(inc_adlar - mut_adlar)
    if disarida:
        raise SemaHatasi(f"{y}.increase_only: değiştirilebilir olmayan sütun(lar) içeriyor: {disarida[:5]}")
    if s.perturb is None:
        per_adlar = set(mut_adlar)
    else:
        per_adlar = set(desenleri_coz(s.perturb, sutunlar, f"{y}.perturb", tablo_bayragi("mutable"))) \
            if s.perturb else set()
        disarida = sorted(per_adlar - mut_adlar)
        if disarida:
            raise SemaHatasi(f"{y}.perturb: değiştirilebilir (mutable) olmayan sütun(lar) içeriyor: {disarida[:5]}")
    mutable = np.array([c in mut_adlar for c in sutunlar])
    perturb = np.array([c in per_adlar for c in sutunlar])
    inc = np.array([c in inc_adlar for c in sutunlar])

    alt = np.full(len(sutunlar), np.nan)
    ust = np.full(len(sutunlar), np.nan)
    sayisal = [c for c in sutunlar if tipler[c] != "cat"]
    if train is not None:
        metin = [c for c in sayisal if c in train.columns and not pd.api.types.is_numeric_dtype(train[c])]
        if metin:
            raise SemaHatasi(f"features: şu sütunlar sayısal tipte ({tipler[metin[0]]}) ama verideki değerleri metin: {metin[:5]}. "
                             "features.rules ile `type: cat` verin ya da `defaults: {type: auto}` kullanın.")
    if s.bounds == "data":
        if train is None:
            raise SemaHatasi(f"{y}.bounds: data için eğitim verisi (train) verilmeli")
        mn, mx = train[sayisal].min(), train[sayisal].max()
        for c in sayisal:
            alt[sutunlar.index(c)], ust[sutunlar.index(c)] = float(mn[c]), float(mx[c])
    elif s.bounds == "table":
        if tablo is None or "min" not in tablo or "max" not in tablo:
            raise SemaHatasi(f"{y}.bounds: table için features.table min/max sütunlarını tanımlamalı")
        for c in sayisal:
            if c in tablo.index:
                alt[sutunlar.index(c)] = float(tablo.at[c, "min"])
                ust[sutunlar.index(c)] = float(tablo.at[c, "max"])

    # fit sabitleri: YALNIZ train verisinde değerlendirilir (sızıntı yok)
    sabitler = fit_hesapla(tanim, sutunlar, train) if tanim.fit else {}

    # İfadelerde geçen her sütun veride olmalı (ya da bir fit sabiti); sum() desenleri en az bir sütuna uymalı
    for r in list(s.relations) + list(s.derived):
        ad = getattr(r, "ad", None) or getattr(r, "hedef", "")
        bilinmeyen = sorted((r.ifade.degiskenler - set(sabitler) | r.ifade.orig_degiskenler) - set(sutunlar))
        if bilinmeyen:
            raise SemaHatasi(f"{y} ({ad}): ifadede veride olmayan sütun(lar): {bilinmeyen[:5]}")
        for d in r.ifade.desenler:
            for c in desenleri_coz([d], sutunlar, f"{y} ({ad}) sum('{d}')"):
                if tipler[c] == "cat":
                    raise SemaHatasi(f"{y} ({ad}): sum('{d}') kategorik sütun içeriyor: {c}")
        kat = r.ifade.kategorik_degiskenler
        bilinmeyen_k = sorted(kat - set(sutunlar))
        if bilinmeyen_k:
            raise SemaHatasi(f"{y} ({ad}): ifadede veride olmayan sütun(lar): {bilinmeyen_k}")
        yanlis = sorted(c for c in kat if tipler[c] != "cat")
        if yanlis:
            raise SemaHatasi(f"{y} ({ad}): metinle karşılaştırılan sütun kategorik değil: {yanlis}")
        say_yanlis = sorted(c for c in (r.ifade.degiskenler | r.ifade.orig_degiskenler)
                            if c in tipler and tipler[c] == "cat")
        if say_yanlis:
            raise SemaHatasi(f"{y} ({ad}): kategorik sütun aritmetikte kullanılamaz "
                             f"(yalnız `ad == 'metin'`): {say_yanlis}")
    for d in s.derived:
        if d.hedef not in sutunlar:
            raise SemaHatasi(f"{y}.derived ({d.hedef}): hedef sütun veride yok")
        if tipler[d.hedef] == "cat":
            raise SemaHatasi(f"{y}.derived ({d.hedef}): kategorik sütun türetilemez")

    return CozulmusSeviye(seviye_ad, sutunlar, tipler, mutable, perturb, inc, alt, ust, s.enforce_types,
                          list(s.relations), list(s.derived), sabitler)


def fit_hesapla(tanim: VeriSetiTanimi, sutunlar: list[str], train: pd.DataFrame | None) -> dict[str, float]:
    """fit bölümündeki sabitleri train verisinden hesaplar. Toplama yalnız koşulu sağlayan ve ifadesi sonlu satırlar girer."""
    if train is None:
        raise SemaHatasi(f"fit: {list(tanim.fit)} için eğitim verisi (train) verilmeli")
    coz = _cozucu(train)
    au = NumpyArkaUc()
    out = {}
    for ad, f in tanim.fit.items():
        bilinmeyen = sorted((f.ifade.degiskenler | (f.kosul.degiskenler if f.kosul else set())) - set(sutunlar))
        if bilinmeyen:
            raise SemaHatasi(f"fit.{ad}: ifadede veride olmayan sütun(lar): {bilinmeyen[:5]}")
        v = np.broadcast_to(np.asarray(f.ifade.deger(coz, au, sutunlar=sutunlar), dtype=float), (len(train),))
        m = np.isfinite(v)
        if f.kosul is not None:
            m &= np.broadcast_to(np.asarray(f.kosul.sagla(coz, au, sutunlar=sutunlar), dtype=bool), (len(train),))
        if not m.any():
            raise SemaHatasi(f"fit.{ad}: koşulu sağlayan sonlu satır yok")
        out[ad] = float({"median": np.median, "mean": np.mean, "min": np.min, "max": np.max}[f.toplayici](v[m]))
    return out
