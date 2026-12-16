"""Deney yürütücüsü: bir deney YAML'ına göre (veri seti × bölme tohumu × model × kısıt seviyesi × β) saldırıları çalıştırır.

Deney YAML'ı (configs/experiments/*.yaml):

    dataset: configs/datasets/unsw_nb15.yaml
    split: {method: stratified, test_size: 0.3, val_size: 0.1}     # isteğe bağlı: veri YAML'ındakinin üzerine yazar
    split_seeds: [1, 2, 3]                                          # her tohum = bir tekrar (yeni bölme, yeni eğitim)
    models: [mlp, cnn, xgb]                                         # beyaz kutu: mlp, cnn; xgb yalnız aktarımla
    model_seed: 42
    attack: {eps: 0.15, steps: 50, restarts: 5, max_samples: null}  # max_samples: test saldırı örneklemi (tohumla)
    levels:                                                          # seviye adı (veri YAML'ında) → saldırı ayarı
      K0:        {mode: duz}
      K1:        {mode: duz}
      K_generic: {mode: duz, penalty: 1.0}
      K2:        {mode: turevli}
    params_grid: {beta: [1.5, 2, 5]}                                # isteğe bağlı: veri YAML params üzerine yazar
    transfer: {source: mlp, targets: [cnn, xgb]}                    # MLP'de üretilen örnekler hedef modellere

Her koşu `results/<deney>/kosular.csv`'ye bir satır ekler (kaldığı yerden devam eder: aynı anahtar varsa atlanır).

BİRLEŞİK SKOR (karar, 2026-11-29; docs/analiz_plani.md birincil ölçü): her saldırı çıktısı a (her seviyenin
saldırı yapılandırması) bittiği anda HER seviyenin denetleyicisi L ile sınanır: v[a, L] = kaçtı ∧ yakalanmıştı ∧ L-geçerli ∧ kırpılmadı.
Maskeler `maskeler/<tohum>_<parametre>_<saldırı>.npz` dosyasına yazılır (devam ve denetim için). Seviye L'nin birleşik geçerli kaçışı =
aynı modele karşı üretilmiş tüm çıktıların OR(v[a, L]) ortalaması (payda: yakalananlar) → `saldiri: birlesik` satırları; aktarım
hedefleri için hedef modelin tahminiyle `saldiri: birlesik_aktarim_<kaynak>`. Skor yalnız iç içe seviyelerde monotondur (ör. K_generic ⊆ K1); UNSW'de K2 ⊄ K_generic
(K2 onarımı dload/dinpkt'yi değiştirir), bu yüzden orada K_generic ≥ K2 kendiliğinden garanti değildir.
Ölçüler: kaçış, geçerli kaçış (payda: modelin temizken yakaladıkları), geçerlilik, kırpma, L0/L2/L∞ (ölçekli uzay, kaçanlarda),
orijinal birimde değişim (değiştirilebilir sütunlarda medyan oran), süre; temiz metrikler ayrıca `temiz.csv`.
"""
from __future__ import annotations

import itertools
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

from .attacks.aktarim import aktarim_degerlendir
from .attacks.fgsm import fgsm
from .attacks.pgd import pgd
from .constraints.engine import seviye_kur
from .constraints.schema import SemaHatasi, yukle
from .data import veri_hazirla
from .evaluation.metrics import temiz_metrikler
from .models.cnn import cnn_egit
from .models.mlp import mlp_egit, tahmin
from .models.preprocess import OnIsleyici
from .models.xgb import xgb_egit, xgb_tahmin

__all__ = ["deney_yukle", "deney_calistir"]

ANAHTARLAR = {"dataset", "split", "split_seeds", "models", "model_seed", "attack", "levels", "params_grid", "transfer",
              "name"}


def _ekle(f: Path, df: pd.DataFrame) -> None:
    """CSV'ye satır ekler; dosya varsa sütunları MEVCUT başlığa göre hizalar (eksik sütun boş, yeni sütun hata).
    (Hata düzeltmesi 2026-11-29: farklı sütun kümeli satırlar konumsal yazılınca değerler yanlış sütunlara kayıyordu.)"""
    if f.exists():
        baslik = pd.read_csv(f, nrows=0).columns.tolist()
        yeni = [c for c in df.columns if c not in baslik]
        if yeni:
            eski = pd.read_csv(f)
            pd.concat([eski, df], ignore_index=True).to_csv(f, index=False)
            return
        df.reindex(columns=baslik).to_csv(f, mode="a", header=False, index=False)
    else:
        df.to_csv(f, index=False)


def deney_yukle(yol: str | Path) -> dict:
    d = yaml.safe_load(Path(yol).read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise SemaHatasi("deney: sözlük olmalı")
    bilinmeyen = set(d) - ANAHTARLAR
    if bilinmeyen:
        raise SemaHatasi(f"deney: bilinmeyen anahtar(lar): {sorted(bilinmeyen)}")
    for z in ("dataset", "split_seeds", "models", "levels"):
        if z not in d:
            raise SemaHatasi(f"deney: zorunlu anahtar eksik: {z}")
    for m in d["models"]:
        if m not in ("mlp", "cnn", "xgb"):
            raise SemaHatasi(f"deney.models: bilinmeyen model {m!r}")
    for lv, ayar in d["levels"].items():
        ayar = ayar or {}
        if set(ayar) - {"mode", "penalty"}:
            raise SemaHatasi(f"deney.levels.{lv}: bilinmeyen ayar(lar): {sorted(set(ayar) - {'mode', 'penalty'})}")
        if ayar.get("mode", "duz") not in ("duz", "turevli"):
            raise SemaHatasi(f"deney.levels.{lv}.mode: duz ya da turevli")
    d.setdefault("name", Path(yol).stem)
    d.setdefault("model_seed", 42)
    d.setdefault("attack", {})
    if d["attack"].get("type", "pgd") not in ("pgd", "fgsm"):
        raise SemaHatasi("deney.attack.type: pgd ya da fgsm")
    d.setdefault("params_grid", {})
    return d


def _girdi_izinli(s, on) -> np.ndarray:
    """Seviyenin değiştirilebilir (mutable) sütunlarının model girdisi uzayındaki karşılığı (sayısal sütun + kategorik one-hot grubu)."""
    m = np.zeros(len(on.girdi_adlari), dtype=bool)
    gruplar = on.onehot_gruplari
    for c in s.degistirilebilir:
        if c in on.sayisal:
            m[on.sayisal.index(c)] = True
        elif c in gruplar:
            m[gruplar[c]] = True
    return m


def _egit(ad, X, y, seed):
    if ad == "mlp":
        return mlp_egit(X, y, seed=seed)
    if ad == "cnn":
        return cnn_egit(X, y, seed=seed)
    return xgb_egit(X, y, seed=seed)


def _tahminci(ad, m):
    return (lambda X: xgb_tahmin(m, X)) if ad == "xgb" else (lambda X: tahmin(m, X))


def _olculer(o, X, yak, s, orig) -> dict:
    kac = o.kacti & yak
    gec = kac & o.gecerli
    n = int(yak.sum())
    d = (o.x_adv - X)[kac]
    deg = {}
    for c in s.degistirilebilir:
        if c in orig.columns and pd.api.types.is_numeric_dtype(orig[c]):
            a, b = o.ham_adv[c].to_numpy(float)[kac], orig[c].to_numpy(float)[kac]
            ok = b > 0
            deg[c] = float(np.median(a[ok] / b[ok])) if ok.any() else float("nan")
    return {"n_yakalanan": n, "kacis_%": 100 * kac.sum() / n if n else np.nan,
            "gecerli_kacis_%": 100 * gec.sum() / n if n else np.nan,
            "gecerli_%": 100 * float(o.gecerli[yak].mean()) if n else np.nan,
            "kirpilan_%": 100 * float(o.kirpildi[yak].mean()) if n else np.nan,
            "L0": float((np.abs(d) > 1e-6).sum(1).mean()) if len(d) else np.nan,
            "L2": float(np.linalg.norm(d, axis=1).mean()) if len(d) else np.nan,
            "Linf": float(np.abs(d).max(1).mean()) if len(d) else np.nan,
            "degisim_medyan_oran": json.dumps({k: round(v, 4) for k, v in deg.items() if np.isfinite(v)})}


def deney_calistir(yol: str | Path, out_kok: Path = Path("results"), ayrintili: bool = True) -> Path:
    cfg = deney_yukle(yol)
    out = out_kok / cfg["name"]
    (out / "models").mkdir(parents=True, exist_ok=True)
    f_kosu, f_temiz = out / "kosular.csv", out / "temiz.csv"
    yapilan = set()
    if f_kosu.exists():
        eski = pd.read_csv(f_kosu)
        yapilan = set(zip(eski.split_seed, eski.model, eski.seviye, eski.parametreler, eski.saldiri))
    (out / "deney.yaml").write_text(Path(yol).read_text(encoding="utf-8"), encoding="utf-8")   # yapılandırmanın kopyası
    (out / "maskeler").mkdir(exist_ok=True)

    atk = {"type": "pgd", "eps": 0.15, "steps": 50, "restarts": 5, "max_samples": None, **cfg["attack"]}
    s_tur = atk["type"]                                          # satırlardaki saldırı adı: pgd ya da fgsm
    izgara = cfg["params_grid"] or {}
    kombinler = [dict(zip(izgara, k)) for k in itertools.product(*izgara.values())] if izgara else [{}]
    tanim0 = yukle(cfg["dataset"])
    beyaz = [m for m in cfg["models"] if m != "xgb"]
    for seed in cfg["split_seeds"]:
        gerekli = {(seed, ad, lv, json.dumps(prm, sort_keys=True), s_ad)
                   for ad in beyaz for lv in cfg["levels"] for prm in kombinler for s_ad in (s_tur, "birlesik")}
        if gerekli and gerekli <= yapilan:
            if ayrintili:
                print(f"[tohum {seed}] tamamlanmış, atlanıyor", flush=True)
            continue
        v = veri_hazirla(tanim0, seed=seed, split=cfg.get("split"))
        on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
        Xtr, Xte = on.donustur(v.train), on.donustur(v.test)
        ytr, yte = v.y("train"), v.y("test")
        modeller = {}
        temiz_var = set()
        if f_temiz.exists():
            tz = pd.read_csv(f_temiz)
            temiz_var = set(zip(tz.split_seed, tz.model))
        for ad in cfg["models"]:
            t0 = time.time()
            m = _egit(ad, Xtr, ytr, cfg["model_seed"])
            if ad != "xgb":
                for q in m.parameters():
                    q.requires_grad_(False)
            modeller[ad] = m
            r = {"deney": cfg["name"], "split_seed": seed, "model": ad,
                 **temiz_metrikler(yte, _tahminci(ad, m)(Xte)), "egitim_s": round(time.time() - t0, 1)}
            if (seed, ad) not in temiz_var:            # devamda aynı (tohum, model) ikinci kez yazılmaz
                _ekle(f_temiz, pd.DataFrame([r]))
            if ayrintili:
                print(f"[tohum {seed}] {ad}: F1 {r['f1']:.4f} ({r['egitim_s']} s)", flush=True)
        saldiri = v.test[v.ozellikler][yte == 1]
        if atk["max_samples"] and len(saldiri) > atk["max_samples"]:
            saldiri = saldiri.sample(n=atk["max_samples"], random_state=seed)
        saldiri = saldiri.reset_index(drop=True)
        Xs = on.donustur(saldiri)
        for prm in kombinler:
            tanim = yukle(cfg["dataset"], params=prm) if prm else tanim0
            p_str = json.dumps(prm, sort_keys=True)
            p_kod = "_".join(f"{k}{v_}" for k, v_ in sorted(prm.items())) or "taban"
            denetciler = {lv: seviye_kur(tanim, lv, v.ozellikler, train=v.train[v.ozellikler]) for lv in cfg["levels"]}
            # iç denetim (2026-11-29): bir çıktının başka seviyede geçerli sayılması için, o seviyenin değiştirilebilir
            # saymadığı model girdileri (ör. K0'ın one-hot değişiklikleri) DEĞİŞMEMİŞ olmalı; ham değer denetimi bunu göremez.
            izinli = {lv: _girdi_izinli(s_, on) for lv, s_ in denetciler.items()}
            tr_cfg = cfg.get("transfer") or {}
            for lv, ayar in cfg["levels"].items():
                ayar = ayar or {}
                s = denetciler[lv]
                for ad in beyaz:
                    if (seed, ad, lv, p_str, s_tur) in yapilan:
                        continue
                    m = modeller[ad]
                    t0 = time.time()
                    if s_tur == "fgsm":
                        o = fgsm(m, on, s, saldiri, atk["eps"], mod=ayar.get("mode", "duz"), seed=seed,
                                 ceza=float(ayar.get("penalty", 0.0)))
                    else:
                        o = pgd(m, on, s, saldiri, atk["eps"], adim=atk["steps"], baslangic=atk["restarts"],
                                mod=ayar.get("mode", "duz"), seed=seed, ceza=float(ayar.get("penalty", 0.0)))
                    yak = tahmin(m, Xs) == 1
                    r = {"deney": cfg["name"], "split_seed": seed, "model": ad, "seviye": lv, "parametreler": p_str,
                         "saldiri": s_tur, "mod": ayar.get("mode", "duz"), "ceza": ayar.get("penalty", 0.0),
                         **_olculer(o, Xs, yak, s, saldiri), "sure_s": round(time.time() - t0, 1)}
                    satirlar = [r]
                    # birleşik skor için: bu çıktıyı her seviyenin denetleyicisiyle sına, maskeleri kaydet
                    maske = {}
                    degisen = np.abs(o.x_adv.astype(np.float64) - Xs.astype(np.float64)) > 1e-6
                    gecerli2 = {}
                    for lv2, s2 in denetciler.items():
                        g2 = s2.denetle(saldiri[s2.sutunlar], o.ham_adv[s2.sutunlar]).gecerli & ~o.kirpildi
                        g2 &= ~degisen[:, ~izinli[lv2]].any(axis=1)
                        gecerli2[lv2] = g2
                        maske[f"{ad}|{lv2}"] = o.kacti & yak & g2
                    if tr_cfg.get("source") == ad:
                        for hedef in tr_cfg.get("targets", []):
                            if hedef in modeller:
                                th = _tahminci(hedef, modeller[hedef])
                                yak_h = th(Xs) == 1
                                kac_h = (th(np.nan_to_num(o.x_adv)) != 1) & np.isfinite(o.x_adv).all(axis=1)
                                for lv2 in denetciler:
                                    maske[f"{hedef}@{ad}|{lv2}"] = kac_h & yak_h & gecerli2[lv2]
                                maske[f"{hedef}@{ad}|_yakalanan"] = yak_h
                    maske[f"{ad}|_yakalanan"] = yak
                    np.savez_compressed(out / "maskeler" / f"{seed}_{p_kod}_{ad}_{lv}.npz", **maske)
                    if tr_cfg.get("source") == ad:
                        for hedef in tr_cfg.get("targets", []):
                            if hedef not in modeller:
                                continue
                            a = aktarim_degerlendir(o, Xs, _tahminci(hedef, modeller[hedef]))
                            satirlar.append({"deney": cfg["name"], "split_seed": seed, "model": hedef, "seviye": lv,
                                             "parametreler": p_str, "saldiri": f"aktarim_{ad}",
                                             "mod": r["mod"], "ceza": r["ceza"], "n_yakalanan": a["n_yakalanan"],
                                             "kacis_%": a["kacis_%"], "gecerli_kacis_%": a["gecerli_kacis_%"]})
                    _ekle(f_kosu, pd.DataFrame(satirlar))
                    if ayrintili:
                        print(f"[tohum {seed}] {ad} {lv} {p_str}: geçerli kaçış %{r['gecerli_kacis_%']:.2f} "
                              f"({r['sure_s']} s)", flush=True)
            _birlesik_yaz(out, f_kosu, cfg, seed, p_str, p_kod, beyaz, tr_cfg, ayrintili)
    return out


def _birlesik_yaz(out, f_kosu, cfg, seed, p_str, p_kod, beyaz, tr_cfg, ayrintili) -> None:
    """Kaydedilmiş maskelerden seviye başına birleşik geçerli kaçışı hesaplar (eksik maske varsa yazmaz)."""
    mevcut = set()
    if f_kosu.exists():
        e = pd.read_csv(f_kosu)
        mevcut = set(zip(e.split_seed, e.model, e.seviye, e.parametreler, e.saldiri))
    dosyalar = {lv: out / "maskeler" / f"{seed}_{p_kod}_{ad}_{lv}.npz" for ad in beyaz for lv in cfg["levels"]}
    satirlar = []
    for ad in beyaz:
        yollar = [out / "maskeler" / f"{seed}_{p_kod}_{ad}_{lv}.npz" for lv in cfg["levels"]]
        if not all(y.exists() for y in yollar):
            continue
        veriler = [np.load(y) for y in yollar]
        hedefler = [(ad, "birlesik")]
        if tr_cfg.get("source") == ad:
            hedefler += [(f"{h}@{ad}", f"birlesik_aktarim_{ad}") for h in tr_cfg.get("targets", [])
                         if f"{h}@{ad}|_yakalanan" in veriler[0].files]
        for anahtar, saldiri_ad in hedefler:
            model_ad = anahtar.split("@")[0]
            yak = veriler[0][f"{anahtar}|_yakalanan"]
            for vr in veriler[1:]:                  # eski/yeni maske karışmasın (devamda yeniden eğitilen model)
                if not np.array_equal(vr[f"{anahtar}|_yakalanan"], yak):
                    raise RuntimeError(f"Maske tutarsızlığı (tohum {seed}, {anahtar}): seviye dosyalarının 'yakalanan' kümeleri "
                                       "farklı — model devamda farklı eğitilmiş olabilir; ilgili maskeleri silip yeniden koşun.")
            n = int(yak.sum())
            for lv in cfg["levels"]:
                if (seed, model_ad, lv, p_str, saldiri_ad) in mevcut:
                    continue
                birlesim = np.zeros_like(yak, dtype=bool)
                for vr in veriler:
                    birlesim |= vr[f"{anahtar}|{lv}"]
                satirlar.append({"deney": cfg["name"], "split_seed": seed, "model": model_ad, "seviye": lv,
                                 "parametreler": p_str, "saldiri": saldiri_ad, "n_yakalanan": n,
                                 "gecerli_kacis_%": 100 * birlesim.sum() / n if n else np.nan})
    if satirlar:
        _ekle(f_kosu, pd.DataFrame(satirlar))
        if ayrintili:
            for r in satirlar:
                if r["saldiri"] == "birlesik":
                    print(f"[tohum {seed}] BİRLEŞİK {r['model']} {r['seviye']}: %{r['gecerli_kacis_%']:.2f}", flush=True)
