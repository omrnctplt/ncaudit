"""SENTETİK örnek akış veri seti üretir: examples/ornek_akislar.csv

Bu veri GERÇEK ağ trafiğinden gelmez. Gerçek veri setleri (UNSW-NB15, CTU-13) lisanslı olduğu için depoda yoktur;
bu dosya yalnız `ncaudit denetle | deney | rapor` komutlarının veri indirmeden denenebilmesi içindir. Sayılar
NIDS akış özelliklerini andırır ama hiçbir bulgu bu veriye dayandırılmamalıdır.

Sütunlar (bir satır = bir akış):
    sure            akış süresi (saniye, > 0)
    paket           kaynaktan giden paket sayısı (tamsayı, >= 1)
    bayt            kaynaktan giden bayt (tamsayı; 40 <= bayt / paket <= 1500)
    ort_paket_boyu  round_half_up(bayt / paket)
    hiz             paket / sure (paket/sn)
    hedef_paket     hedeften gelen paket sayısı (tamsayı)
    hedef_bayt      hedeften gelen bayt (tamsayı)
    proto           tcp | udp | icmp
    etiket          1 = saldırı, 0 = normal

Her sayısal sütunun en küçük ve en büyük değerli satırı TEKRAR adet kopyalanır: böylece hangi bölme tohumu seçilirse
seçilsin train sınırları test verisini kapsar ve `bounds: data` temiz veride %100 geçerli kalır.

Kullanım (depo kökünden):  python examples/ornek_veri_uret.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TOHUM = 20261218
N_NORMAL = 3200
N_SALDIRI = 1800
TEKRAR = 10
CIKTI = Path(__file__).resolve().parent / "ornek_akislar.csv"
SAYISAL = ["sure", "paket", "bayt", "ort_paket_boyu", "hiz", "hedef_paket", "hedef_bayt"]


def _akislar(rng: np.random.Generator, n: int, saldiri: bool) -> pd.DataFrame:
    if saldiri:
        proto = rng.choice(["tcp", "udp", "icmp"], size=n, p=[0.55, 0.33, 0.12])
        sure = rng.lognormal(np.log(0.3), 1.0, n)
        paket = 1 + rng.poisson(rng.lognormal(np.log(6), 0.8, n))
        boy = rng.normal(230, 150, n)
        hedef_oran = rng.lognormal(np.log(0.6), 0.9, n)
    else:
        proto = rng.choice(["tcp", "udp", "icmp"], size=n, p=[0.72, 0.24, 0.04])
        sure = rng.lognormal(np.log(2.0), 1.0, n)
        paket = 1 + rng.poisson(rng.lognormal(np.log(14), 0.9, n))
        boy = rng.normal(600, 250, n)
        hedef_oran = rng.lognormal(np.log(2.0), 0.9, n)
    sure = np.round(np.clip(sure, 0.001, 120.0), 4)
    paket = np.clip(paket, 1, 400).astype(np.int64)
    boy = np.clip(boy, 40, 1500)
    bayt = np.clip(np.round(paket * boy), 40 * paket, 1500 * paket).astype(np.int64)
    hedef_paket = np.maximum(0, np.round(paket * rng.uniform(0.5, 1.2, n))).astype(np.int64)
    hedef_bayt = np.where(hedef_paket > 0, np.round(bayt * hedef_oran), 0)
    hedef_bayt = np.clip(hedef_bayt, 40 * hedef_paket, 1500 * hedef_paket).astype(np.int64)
    return pd.DataFrame({
        "sure": sure,
        "paket": paket,
        "bayt": bayt,
        "ort_paket_boyu": np.floor(bayt / paket + 0.5).astype(np.int64),
        "hiz": np.round(paket / sure, 3),
        "hedef_paket": hedef_paket,
        "hedef_bayt": hedef_bayt,
        "proto": proto,
        "etiket": int(saldiri),
    })


def uret(tohum: int = TOHUM) -> pd.DataFrame:
    rng = np.random.default_rng(tohum)
    df = pd.concat([_akislar(rng, N_NORMAL, False), _akislar(rng, N_SALDIRI, True)], ignore_index=True)
    uclar = sorted({int(df[c].idxmin()) for c in SAYISAL} | {int(df[c].idxmax()) for c in SAYISAL})
    df = pd.concat([df] + [df.loc[uclar]] * (TEKRAR - 1), ignore_index=True)
    return df.sample(frac=1.0, random_state=tohum).reset_index(drop=True)


def csv_metni(df: pd.DataFrame) -> str:
    return df.to_csv(index=False, lineterminator="\n")


def main() -> None:
    df = uret()
    CIKTI.write_text(csv_metni(df), encoding="utf-8", newline="\n")
    print(f"{CIKTI.name}: {len(df)} satır, saldırı oranı %{100 * df.etiket.mean():.1f} (SENTETİK veri)")


if __name__ == "__main__":
    main()
