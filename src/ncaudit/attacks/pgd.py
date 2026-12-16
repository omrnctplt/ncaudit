"""PGD (Madry vd., 2017), L∞, kısıt seviyesi YAML'dan; onarım HER adımda, çoklu başlangıç.

Model girdisi ölçekli uzaydadır (MinMax + one-hot); kurallar orijinal birimdedir. Her adım:
    g   <- ∇ kayıp(model(x), y = saldırı)                     (kayıp artırılır)
    x'  <- clip(x + α·işaret(g)·maske, X − ε·maske, X + ε·maske)
    ham <- orig + (x' − X)·aralık   (float64; değişmeyen hücre orig'e birebir eşit kalır)
    ham <- onar(seviye, orig, ham)  (YAML: maske, yalnızca artırma, sınır, tip, derived adımları, son kırpma)
    x   <- ölçekle(ham)
    model "normal" diyorsa VE aday saldırılan seviyenin denetiminden geçiyorsa (kırpılmadan) örnek dondurulur.
Durdurma ölçütü (2026-11-29 düzeltmesi; analiz planı değişiklik kaydı): ilk sürüm ilk HAM kaçışta duruyordu; geçersiz bir
kaçış aramayı bitiriyor, geçerli kaçış arandığı halde bulunamıyordu (K_generic sistematik olarak zayıf ölçülüyordu). Yeni ölçüt
CAA'nın (Simonetto vd., 2024) "geçersiz örnek başarısızdır" tanımıyla uyumludur. Hiç geçerli kaçış bulunamayan örnek için ilk
(rastgelesiz) başlangıcın son noktası döner (geçersiz bir kaçış olabilir; o zaman kaçtı ama geçersiz sayılır).
Bir örnek herhangi bir başlangıçta geçerli kaçarsa kaçmış sayılır. Maske = seviyenin `perturb` sütunları (kategorik bir sütun
perturb ise one-hot grubunun tamamı). K0 (bütün sütunlar perturb) için onarım yerine yalnız [0,1] kırpması yapılır.

Gradyan modları:
    "duz"     : gradyan doğrudan x'e göre; onarımın etkisini görmez.
    "turevli" : model girdisi onarımdan geçirilerek hesaplanır (torch, düz geçiş tahmincisi) — gradyan türetilmiş
                sütunların temel sütunlarla birlikte değişeceğini görür.
Geçerlilik: denetleyici geçerli VE son kırpma gerekmedi (kırpılan türetilmiş değer formülüyle tutarsızdır).

İhlal cezası (`ceza` > 0; K_generic gibi eşitsizlikleri onarımla değil saldırıyla gözetilen seviyeler için, TabularBench CAPGD'deki
kısıt kaybı fikri): kayıp = CE − ceza · Σ_kısıt log(1 + ihlal), ihlal onarılmış örneğin orijinal birimdeki değeriyle (torch, düz geçiş).
log(1 + ·), bayt/saniye gibi çok farklı ölçekteki ihlalleri karşılaştırılabilir kılar.

Sayısal güvenlik (2026-11-28 gecesi bulunan hata): "turevli" modda çok küçük süreli akışlarda (dur ~ 1e-6) türev ~1/dur² ile
float32'de taşıyor, gradyanda NaN oluşuyordu; NaN adım `dur`'u NaN yapıyor, model NaN girdiye anlamsız tahmin verip sahte
"kaçış" sayılıyordu (K2 kaçışı %29'a çıkmıştı). Önlem: (1) NaN gradyan 0 kabul edilir (o adımda o sütun yerinde kalır);
(2) adım sonrası sonlu olmayan değer içeren satır önceki noktasında kalır; (3) sonuçta sonlu olmayan satır kaçmış sayılmaz.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch

from ..constraints.engine import CozulmusSeviye
from ..constraints.expr import NumpyArkaUc, TorchArkaUc
from ..constraints.repair import onar_sozluk
from ..models.preprocess import OnIsleyici

__all__ = ["PGDSonuc", "pgd"]


@dataclass
class PGDSonuc:
    x_adv: np.ndarray            # ölçekli uzay (model girdisi)
    ham_adv: pd.DataFrame        # orijinal birim
    kacti: np.ndarray            # model "normal" diyor mu
    gecerli: np.ndarray          # seviyenin kurallarına uyuyor mu (denetleyici ∧ kırpılmadı)
    kirpildi: np.ndarray
    baslangic: np.ndarray        # kaçışın bulunduğu başlangıç (-1 = yok)
    denetim: pd.DataFrame        # satır başına ihlal tablosu


def _girdi_maskesi(s: CozulmusSeviye, on: OnIsleyici) -> np.ndarray:
    m = np.zeros(len(on.girdi_adlari), dtype=np.float32)
    for c in s.dogrudan:
        if c in on.sayisal:
            m[on.sayisal.index(c)] = 1.0
        elif c in on.onehot_gruplari:
            m[on.onehot_gruplari[c]] = 1.0
    return m


@torch.no_grad()
def _tahmin(model, x: np.ndarray) -> np.ndarray:
    return model(torch.from_numpy(x)).argmax(1).numpy()


def pgd(model, on: OnIsleyici, s: CozulmusSeviye, orig: pd.DataFrame, eps: float, adim: int = 50,
        alfa: float | None = None, baslangic: int = 5, mod: str = "duz", seed: int = 42, batch: int = 4096,
        hedef_sinif: int = 1, ceza: float = 0.0) -> PGDSonuc:
    """orig: saldırılacak satırlar (orijinal birim, modelin bütün girdi sütunları). Dönüş: PGDSonuc."""
    if mod not in ("duz", "turevli"):
        raise ValueError("mod: 'duz' ya da 'turevli'")
    alfa = alfa if alfa is not None else 2.5 * eps / adim            # Madry vd. (2017) önerisi
    rng = np.random.default_rng(seed)
    orig = orig.reset_index(drop=True)
    X = on.donustur(orig)
    maske = _girdi_maskesi(s, on)
    k0 = bool(s.perturb.all())
    say = on.sayisal
    mn, rg = on.minimum.astype(np.float64), on.aralik.astype(np.float64)
    O_tum = {c: orig[c].to_numpy(dtype=float) for c in say}
    kat_tum = {c: orig[c].to_numpy() for c in on.kategorik}
    kayip_f = torch.nn.CrossEntropyLoss(reduction="sum")

    def ham_ve_onar(Xb, xb, Ob, katb):
        """Ölçekli x -> orijinal birim -> onarım -> (ölçekli x, ham sözlük, kırpıldı)."""
        if k0:
            xb = np.clip(xb, 0, 1)
        H = {}
        for j, c in enumerate(say):
            d = xb[:, j].astype(np.float64) - Xb[:, j].astype(np.float64)
            H[c] = np.where(d != 0, Ob[c] + d * rg[j], Ob[c])
        if k0:   # X float32 yuvarlaması sınırda küçük taşma bırakabilir: ham değer train sınırlarına kırpılır
            for j, c in enumerate(say):
                H[c] = np.clip(H[c], mn[j], mn[j] + rg[j])
            return xb.astype(np.float32), H, np.zeros(len(xb), bool)
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            R, kirp = onar_sozluk(s, H, Ob, NumpyArkaUc(), katb)
        H.update({c: np.broadcast_to(np.asarray(v, float), (len(xb),)) for c, v in R.items()})
        xn = xb.copy()
        for j, c in enumerate(say):
            if c in R:
                xn[:, j] = np.clip((H[c] - mn[j]) / rg[j] if rg[j] > 0 else 0.0, 0.0, 1.0)
        kirp = np.zeros(len(xb), bool) if kirp is None else np.asarray(kirp, bool)
        return xn.astype(np.float32), H, kirp

    def gradyan(xb, Xb, Ob, katb):
        x = torch.from_numpy(xb).requires_grad_(True)
        girdi = x
        R = None
        if (mod == "turevli" or ceza > 0) and not k0:
            au = TorchArkaUc(duz_gecis=True)
            Xt = torch.from_numpy(Xb.astype(np.float64))
            Ot = {c: torch.from_numpy(np.array(Ob[c], dtype=np.float64)) for c in say}
            H = {c: Ot[c] + (x[:, j].double() - Xt[:, j]) * rg[j] for j, c in enumerate(say)}
            R, _ = onar_sozluk(s, H, Ot, au, katb)
        if mod == "turevli" and not k0:
            sutun = [x[:, j] for j in range(x.shape[1])]
            for j, c in enumerate(say):
                if c in R and rg[j] > 0:
                    sutun[j] = ((R[c] - mn[j]) / rg[j]).clamp(0.0, 1.0).to(x.dtype)
            girdi = torch.stack(sutun, dim=1)
        hedef = torch.full((len(xb),), hedef_sinif, dtype=torch.long)
        kayip = kayip_f(model(girdi), hedef)
        if ceza > 0 and R is not None and s.relations:
            def coz(ad):
                if ad in R:
                    return R[ad]
                if ad in H:
                    return H[ad]
                if ad in katb:
                    return katb[ad]
                return au.sabit(s.sabitler[ad], next(iter(Ot.values())))

            def ocoz(ad):
                return katb[ad] if ad in katb else Ot[ad]
            toplam = 0.0
            for r in s.relations:
                ih = r.ifade.ihlal(coz, au, ocoz, s.sutunlar)
                toplam = toplam + torch.log1p(torch.nan_to_num(ih.clamp_min(0.0), nan=0.0, posinf=1e30)).sum()
            kayip = kayip - ceza * toplam
        (g,) = torch.autograd.grad(kayip, x)
        return np.nan_to_num(g.numpy(), nan=0.0)          # NaN gradyan: o sütun bu adımda yerinde kalır

    def gecerli_mi(b0, i, H, kirp):
        """Batch içi i satırlarının (orijinal birimdeki) adayları seviye denetiminden geçiyor mu, kırpılmadı mı."""
        o = orig.iloc[b0 + i][s.sutunlar]
        sayi = set(say)
        h = pd.DataFrame({c: (np.asarray(H[c], dtype=float)[i] if c in sayi else o[c].to_numpy()) for c in s.sutunlar},
                         index=o.index)                    # tek seferde kurulur (sütun sütun atama CTU'da yavaştı)
        return s.denetle(o, h).gecerli & ~np.asarray(kirp)[i]

    n = len(orig)
    out_x = X.copy()
    out_H = {c: O_tum[c].copy() for c in say}
    out_kirp = np.zeros(n, bool)
    bulundu = np.full(n, -1)
    for b0 in range(0, n, batch):
        sl = slice(b0, min(b0 + batch, n))
        Xb = X[sl]
        Ob = {c: v[sl] for c, v in O_tum.items()}
        katb = {c: v[sl] for c, v in kat_tum.items()}
        lo, hi = Xb - eps * maske, Xb + eps * maske
        bitti = np.zeros(len(Xb), bool)
        ilk_x = ilk_H = ilk_k = None
        for r in range(baslangic):
            x = Xb.copy()
            if r > 0:
                x = x + rng.uniform(-eps, eps, size=x.shape).astype(np.float32) * maske
            x, H, kirp = ham_ve_onar(Xb, np.clip(x, lo, hi), Ob, katb)
            aktif = ~bitti
            for t in range(adim + 1):
                p = _tahmin(model, x)
                yeni = aktif & (p != hedef_sinif)
                if yeni.any():                       # durdurma: kaçtı ∧ saldırılan seviyede GEÇERLİ (bkz. modül notu)
                    i = np.where(yeni)[0]
                    yeni[i] = gecerli_mi(b0, i, H, kirp)
                if yeni.any():
                    i = np.where(yeni)[0]
                    out_x[b0 + i] = x[i]
                    for c in say:
                        out_H[c][b0 + i] = H[c][i]
                    out_kirp[b0 + i] = kirp[i]
                    bulundu[b0 + i] = r
                    bitti |= yeni
                    aktif &= ~yeni
                if t == adim or not aktif.any():
                    break
                g = gradyan(x, Xb, Ob, katb)
                adim_v = alfa * np.sign(g) * maske
                adim_v[~aktif] = 0.0
                xn, Hn, kn = ham_ve_onar(Xb, np.clip(x + adim_v, lo, hi), Ob, katb)
                sonlu = np.isfinite(xn).all(axis=1)
                for c in say:
                    sonlu &= np.isfinite(Hn[c])
                guncelle = aktif & sonlu                       # sonlu olmayan satır önceki noktasında kalır
                x = np.where(guncelle[:, None], xn, x).astype(np.float32)
                for c in say:
                    H[c] = np.where(guncelle, Hn[c], H[c])
                kirp = np.where(guncelle, kn, kirp)
            if r == 0:                                   # kaçamayanlar için ilk (rastgelesiz) başlangıcın son noktası
                ilk_x, ilk_H, ilk_k = x.copy(), {c: v.copy() for c, v in H.items()}, kirp.copy()
            if bitti.all():
                break
        kalan = np.where(~bitti)[0]
        if len(kalan):
            out_x[b0 + kalan] = ilk_x[kalan]
            for c in say:
                out_H[c][b0 + kalan] = ilk_H[c][kalan]
            out_kirp[b0 + kalan] = ilk_k[kalan]

    ham = orig.copy()
    for c in say:
        ham[c] = out_H[c]
    sonlu = np.isfinite(out_x).all(axis=1)
    for c in say:
        sonlu &= np.isfinite(ham[c].to_numpy(dtype=float))
    kacti = (_tahmin(model, out_x) != hedef_sinif) & sonlu
    den = s.denetle(orig[s.sutunlar], ham[s.sutunlar])
    gecerli = den.gecerli & ~out_kirp
    return PGDSonuc(out_x, ham, kacti, gecerli, out_kirp, bulundu, den.tablo)
