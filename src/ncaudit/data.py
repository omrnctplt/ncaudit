"""Veri seti YAML'ının `dataset` bölümüne göre veriyi yükler, temizler ve böler (orijinal birimlerde).

    dataset:
      name: unsw_nb15
      files: [data/raw/UNSW_NB15_training-set.csv, data/raw/UNSW_NB15_testing-set.csv]  # alt alta birleştirilir
      label: label                 # ikili etiket sütunu (1 = saldırı)
      positive: 1                  # isteğe bağlı; etiketin "saldırı" değeri
      exclude: [id, attack_cat]    # veride kalır ama model girdisi DEĞİLDİR (meta / sızıntı riski)
      categorical: [proto, service, state]   # model tarafında one-hot kodlanacak sütunlar
      deduplicate: true            # özellik + etiket üzerinden birebir kopyalar silinir (ilk kopya kalır)
      split:
        method: stratified         # stratified | by_index
        test_size: 0.3             # stratified: test oranı
        val_size: 0.0              # train'in bu oranı doğrulamaya ayrılır (tabakalı)
        seed: 42
        # by_index: train_end: 143046  (ilk N satır train+val, kalanı test)

Ölçekleme ve one-hot kodlama burada YAPILMAZ (model tarafında, yalnız train'e fit edilerek yapılır).
Ham dosyalar yalnızca okunur.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from .constraints.schema import SemaHatasi, VeriSetiTanimi

__all__ = ["HazirVeri", "veri_hazirla", "veri_bolumu_dogrula"]

DATASET_ANAHTARLARI = {"name", "files", "label", "positive", "exclude", "categorical", "deduplicate", "split"}
SPLIT_ANAHTARLARI = {"method", "test_size", "val_size", "seed", "train_end"}


@dataclass
class HazirVeri:
    train: pd.DataFrame                    # tüm sütunlar (exclude dahil), orijinal birim
    val: pd.DataFrame
    test: pd.DataFrame
    ozellikler: list[str]                  # model girdisi olan sütunlar (exclude ve etiket hariç), dosya sırasıyla
    kategorik: list[str]
    etiket: str
    pozitif: object
    istatistik: dict = field(default_factory=dict)

    def y(self, bolum: str) -> np.ndarray:
        d = getattr(self, bolum)
        return (d[self.etiket] == self.pozitif).to_numpy(dtype=np.int64)

    @property
    def sayisal(self) -> list[str]:
        return [c for c in self.ozellikler if c not in self.kategorik]


def veri_bolumu_dogrula(ds: dict) -> dict:
    if not isinstance(ds, dict) or not ds:
        raise SemaHatasi("dataset: bölümü tanımlanmalı")
    bilinmeyen = set(ds) - DATASET_ANAHTARLARI
    if bilinmeyen:
        raise SemaHatasi(f"dataset: bilinmeyen anahtar(lar): {sorted(bilinmeyen)}. İzin verilenler: {sorted(DATASET_ANAHTARLARI)}")
    for z in ("files", "label", "split"):
        if z not in ds:
            raise SemaHatasi(f"dataset: zorunlu anahtar eksik: {z}")
    files = ds["files"] if isinstance(ds["files"], list) else [ds["files"]]
    if not files or not all(isinstance(f, str) for f in files):
        raise SemaHatasi("dataset.files: dosya yolu listesi olmalı")
    for k in ("exclude", "categorical"):
        v = ds.get(k, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise SemaHatasi(f"dataset.{k}: sütun adı listesi olmalı")
    sp = ds["split"]
    if not isinstance(sp, dict):
        raise SemaHatasi("dataset.split: sözlük olmalı")
    bilinmeyen = set(sp) - SPLIT_ANAHTARLARI
    if bilinmeyen:
        raise SemaHatasi(f"dataset.split: bilinmeyen anahtar(lar): {sorted(bilinmeyen)}")
    yontem = sp.get("method")
    if yontem == "stratified":
        if not 0 < sp.get("test_size", 0) < 1:
            raise SemaHatasi("dataset.split.test_size: 0 ile 1 arasında olmalı")
    elif yontem == "by_index":
        if not isinstance(sp.get("train_end"), int) or sp["train_end"] <= 0:
            raise SemaHatasi("dataset.split.train_end: pozitif tamsayı olmalı")
    else:
        raise SemaHatasi(f"dataset.split.method: stratified ya da by_index olmalı, bulunan {yontem!r}")
    if not 0 <= sp.get("val_size", 0.0) < 1:
        raise SemaHatasi("dataset.split.val_size: 0 ile 1 arasında olmalı")
    if "seed" in sp and not isinstance(sp["seed"], int):
        raise SemaHatasi("dataset.split.seed: tamsayı olmalı")
    return {**ds, "files": files}


def _yol(f: str, tanim: VeriSetiTanimi, kok: Path | None) -> Path:
    p = Path(f)
    if p.is_absolute():
        return p
    adaylar = [Path(kok or Path.cwd()) / p]
    if tanim.kaynak_yol is not None:
        adaylar.append(tanim.kaynak_yol.parent / p)
    for a in adaylar:
        if a.exists():
            return a
    raise SemaHatasi(f"dataset.files: dosya bulunamadı: {f} (denenen: {[str(a) for a in adaylar]})")


def veri_hazirla(tanim: VeriSetiTanimi, kok: Path | None = None, seed: int | None = None,
                 split: dict | None = None) -> HazirVeri:
    """YAML'daki dataset bölümüne göre veriyi yükler. `seed`/`split` verilirse YAML'dakinin üzerine yazar
    (deney yapılandırması farklı bölme tohumlarıyla tekrar için)."""
    ds = veri_bolumu_dogrula(dict(tanim.dataset))
    sp = {**ds["split"], **(split or {})}
    if seed is not None:
        sp["seed"] = seed
    parcalar = [pd.read_csv(_yol(f, tanim, kok), encoding="utf-8-sig", low_memory=False) for f in ds["files"]]
    sutunlar = list(parcalar[0].columns)
    for i, p in enumerate(parcalar[1:], 1):
        if list(p.columns) != sutunlar:
            raise SemaHatasi(f"dataset.files: {ds['files'][i]} sütunları ilk dosyayla aynı değil")
    df = pd.concat(parcalar, ignore_index=True)
    etiket = ds["label"]
    eksik = [c for c in [etiket] + ds.get("exclude", []) + ds.get("categorical", []) if c not in sutunlar]
    if eksik:
        raise SemaHatasi(f"dataset: veride olmayan sütun(lar): {eksik}")
    pozitif = ds.get("positive", 1)
    degerler = set(df[etiket].unique())
    if pozitif not in degerler or len(degerler) != 2:
        raise SemaHatasi(f"dataset.label: ikili etiket ve positive={pozitif!r} bekleniyordu, bulunan {sorted(degerler)[:5]}")
    ozellikler = [c for c in sutunlar if c != etiket and c not in ds.get("exclude", [])]
    ist = {"birlesik_satir": len(df)}
    if ds.get("deduplicate", False):
        df = df.drop_duplicates(subset=ozellikler + [etiket], keep="first").reset_index(drop=True)
        ist["tekrar_silinen"] = ist["birlesik_satir"] - len(df)
    ist["kalan_satir"] = len(df)
    y = (df[etiket] == pozitif).to_numpy()
    ist["saldiri_%"] = round(100 * float(y.mean()), 2)

    idx = np.arange(len(df))
    tohum = sp.get("seed", 0)
    if sp["method"] == "stratified":
        i_tr, i_te = train_test_split(idx, test_size=sp["test_size"], stratify=y, random_state=tohum)
    else:
        if sp["train_end"] >= len(df):
            raise SemaHatasi(f"dataset.split.train_end ({sp['train_end']}) satır sayısından ({len(df)}) küçük olmalı")
        i_tr, i_te = idx[:sp["train_end"]], idx[sp["train_end"]:]
    i_va = np.array([], dtype=int)
    if sp.get("val_size", 0) > 0:
        i_tr, i_va = train_test_split(i_tr, test_size=sp["val_size"], stratify=y[i_tr], random_state=tohum)
    bol = {"train": df.iloc[i_tr], "val": df.iloc[i_va], "test": df.iloc[i_te]}
    for k, v in bol.items():
        ist[f"{k}_satir"] = len(v)
        ist[f"{k}_saldiri_%"] = round(100 * float((v[etiket] == pozitif).mean()), 2) if len(v) else None
    ist["bolme"] = {**sp}
    return HazirVeri(bol["train"], bol["val"], bol["test"], ozellikler, list(ds.get("categorical", [])),
                     etiket, pozitif, ist)
