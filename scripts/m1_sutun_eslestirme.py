"""M1 — UNSW-NB15 ham (49 sütun) ile resmî train/test (45 sütun) arasındaki sütun eşleştirmesi.

Ne yapar:
  1. Ad düzeyi: NUSW-NB15_features.csv'deki 49 adı resmî dosyaların 45 sütunuyla eşler
     (aynı / yalnız büyük-küçük harf / yeniden adlandırılmış / çıkarılmış / eklenmiş).
  2. Değer düzeyi: Resmî satırları ham satırlara anahtar sütunlarla (TCP sıra numaraları stcpb, dtcpb +
     proto, state, paket/bayt sayıları, TTL'ler) bağlar; her ortak sütunun iki sürümdeki değerini karşılaştırır.
     Yalnızca anahtarı hem ham tarafta hem resmî tarafta tekil olan satırlar kullanılır (belirsiz eşleşme yok).
  3. `rate` (hamda yok) için aday formülleri ve `is_ftp_login` / `ct_ftp_cmd` ilişkisini sınar.

Kullanım (proje kökünden, PowerShell):
    .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\m1_sutun_eslestirme.py --raw data\\raw --out results\\m1

data/raw altında bulunan UNSW-NB15_1..4.csv dosyalarının hepsi kullanılır (en az biri gerekli).
Ham dosyalar yalnızca okunur.
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

ANAHTAR = ["proto", "state", "spkts", "dpkts", "sbytes", "dbytes", "stcpb", "dtcpb", "sttl", "dttl"]
YENIDEN_AD = {"smeansz": "smean", "dmeansz": "dmean", "res_bdy_len": "response_body_len",
              "sintpkt": "sinpkt", "dintpkt": "dinpkt"}   # ham (küçük harfli) -> resmî
ETIKET_AD = {"Backdoors": "Backdoor"}                      # ham -> resmî attack_cat
BOS_OLABILIR = ["ct_flw_http_mthd", "is_ftp_login", "ct_ftp_cmd"]  # hamda boş hücre içerebilen sütunlar


def ham_adlar(raw_dir: Path) -> pd.DataFrame:
    f = pd.read_csv(raw_dir / "NUSW-NB15_features.csv", encoding="latin-1")
    f.columns = [c.strip() for c in f.columns]
    f["ham_ad"] = f["Name"].str.strip().str.replace(" ", "", regex=False)  # 'ct_src_ ltm' -> 'ct_src_ltm'
    f["ham_tip"] = f["Type"].str.strip()
    return f[["No.", "ham_ad", "ham_tip"]].rename(columns={"No.": "ham_no"})


def ham_oku(raw_dir: Path, adlar: list[str]) -> pd.DataFrame:
    dosyalar = sorted(p for p in raw_dir.glob("UNSW-NB15_*.csv") if re.fullmatch(r"UNSW-NB15_\d\.csv", p.name))
    if not dosyalar:
        raise SystemExit("data/raw altında UNSW-NB15_<n>.csv bulunamadı")
    parcalar = []
    for p in dosyalar:
        d = pd.read_csv(p, header=None, names=adlar, encoding="utf-8-sig", low_memory=False)
        d["ham_dosya"] = p.name
        print(f"  {p.name}: {len(d):,} satır")
        parcalar.append(d)
    r = pd.concat(parcalar, ignore_index=True)
    r.columns = [YENIDEN_AD.get(c.lower(), c.lower()) if c != "ham_dosya" else c for c in r.columns]
    r["attack_cat"] = r["attack_cat"].fillna("Normal").astype(str).str.strip().replace(ETIKET_AD)
    for c in ["sport", "dsport"]:   # bazı ham dosyalarda onaltılık/boş portlar olabilir; eşleştirmede kullanılmıyor
        r[c] = r[c].astype(str)
    # _2.._4 dosyalarında bu sütunlarda boş hücreler var (NaN ya da ' '). Sayıya çevir, boşu NaN bırak.
    for c in BOS_OLABILIR:
        r[c] = pd.to_numeric(r[c].astype(str).str.strip().replace({"": np.nan, "nan": np.nan}), errors="coerce")
    return r, [p.name for p in dosyalar]


def ad_tablosu(f: pd.DataFrame, resmi: list[str]) -> pd.DataFrame:
    satirlar = []
    for _, s in f.iterrows():
        a = s.ham_ad
        if a in resmi:
            durum, karsilik = "aynı", a
        elif a.lower() in resmi:
            durum, karsilik = "yalnız büyük/küçük harf", a.lower()
        elif a.lower() in YENIDEN_AD:
            durum, karsilik = "yeniden adlandırıldı", YENIDEN_AD[a.lower()]
        else:
            durum, karsilik = "resmîde yok (çıkarıldı)", ""
        satirlar.append({"ham_no": s.ham_no, "ham_ad": a, "ham_tip": s.ham_tip, "resmi_ad": karsilik, "durum": durum})
    eslesen = {x["resmi_ad"] for x in satirlar}
    for c in resmi:
        if c not in eslesen:
            satirlar.append({"ham_no": "", "ham_ad": "", "ham_tip": "", "resmi_ad": c, "durum": "hamda yok (eklendi)"})
    return pd.DataFrame(satirlar)


def bagla(resmi: pd.DataFrame, ham: pd.DataFrame) -> pd.DataFrame:
    o = resmi[(resmi.stcpb != 0) & (resmi.dtcpb != 0)].drop_duplicates(subset=ANAHTAR, keep=False)
    h = ham[(ham.stcpb != 0) & (ham.dtcpb != 0)].drop_duplicates(subset=ANAHTAR, keep=False)
    return o.merge(h, on=ANAHTAR, suffixes=("_o", "_r")), len(o)


def esit(a: pd.Series, b: pd.Series, bos_sifir: bool = False) -> pd.Series:
    """a: resmî, b: ham. Katı karşılaştırmada hamdaki boş (NaN) hiçbir değere eşit sayılmaz;
    bos_sifir=True ise hamdaki boş 0 kabul edilir."""
    if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
        if bos_sifir:
            b = b.fillna(0)
        a, b = a.astype(float), b.astype(float)
        return (a - b).abs() <= 1e-6 * np.maximum(1.0, b.abs())
    return a.astype(str).str.strip() == b.astype(str).str.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--out", type=Path, default=Path("results/m1"))
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)

    f = ham_adlar(arg.raw)
    print("Ham dosyalar okunuyor:")
    ham, kullanilan = ham_oku(arg.raw, list(f.ham_ad))
    tr = pd.read_csv(arg.raw / "UNSW_NB15_training-set.csv", encoding="utf-8-sig")
    te = pd.read_csv(arg.raw / "UNSW_NB15_testing-set.csv", encoding="utf-8-sig")
    assert list(tr.columns) == list(te.columns), "train ve test sütunları farklı"

    tablo = ad_tablosu(f, list(tr.columns))
    iki_yanda = tablo[(tablo.ham_ad != "") & (tablo.resmi_ad != "")]
    ortak = [c for c in iki_yanda.resmi_ad if c not in ANAHTAR]

    ozet = []
    for ad, df in [("train", tr), ("test", te)]:
        m, n_tekil = bagla(df, ham)
        ozet.append({"bolum": ad, "satir": len(df), "anahtari_tekil_tcp_satir": n_tekil, "eslesen": len(m),
                     "eslesen_orani_%": round(100 * len(m) / max(n_tekil, 1), 2),
                     "ham_dosya_dagilimi": m.ham_dosya.value_counts().sort_index().to_dict(),
                     "kullanilan_ham_dosyalar": ",".join(kullanilan)})
        col, col0, colb = f"deger_ayni_%_{ad}", f"deger_ayni_bos=0_%_{ad}", f"hamda_bos_%_{ad}"
        tablo[col] = np.nan
        tablo[col0] = np.nan
        tablo[colb] = np.nan
        for c in ortak:
            if len(m):
                sec = tablo.resmi_ad == c
                tablo.loc[sec, col] = round(100 * esit(m[c + "_o"], m[c + "_r"]).mean(), 3)
                tablo.loc[sec, col0] = round(100 * esit(m[c + "_o"], m[c + "_r"], bos_sifir=True).mean(), 3)
                tablo.loc[sec, colb] = round(100 * m[c + "_r"].isna().mean(), 3)
        for c in ANAHTAR:                                  # anahtar sütunlar tanım gereği eşit
            tablo.loc[tablo.resmi_ad == c, [col, col0]] = 100.0 if len(m) else np.nan
            tablo.loc[tablo.resmi_ad == c, colb] = 0.0 if len(m) else np.nan
        # hamda boş olan hücrelerde resmî değer ne?
        if len(m):
            for c in BOS_OLABILIR:
                bos = m[c + "_r"].isna()
                ozet[-1][f"{c}: hamda boş satır"] = int(bos.sum())
                ozet[-1][f"{c}: o satırlarda resmî değer dağılımı"] = m.loc[bos, c + "_o"].value_counts().to_dict()
        # rate formülleri (yalnızca eşleşen satırlarda, ham değerlerden)
        if len(m):
            for adf, pay in [("(spkts+dpkts-1)/dur", m.spkts + m.dpkts - 1), ("(spkts+dpkts)/dur", m.spkts + m.dpkts)]:
                tahmin = np.where(m.dur_r > 0, pay / m.dur_r, 0.0)
                sapma = (m.rate - tahmin).abs() / np.maximum(m.rate.abs(), 1e-12)
                ozet[-1][f"rate~{adf} sapma<=%1 (%)"] = round(100 * (sapma <= 0.01).mean(), 3)
            ozet[-1]["resmi is_ftp_login>=2 (eşleşenlerde)"] = int((m.is_ftp_login_o >= 2).sum())
            ozet[-1]["...bunların hamda da is_ftp_login>=2 olanı"] = int(((m.is_ftp_login_o >= 2) & (m.is_ftp_login_r >= 2)).sum())

    resmi = pd.concat([tr, te])
    dagilim = pd.crosstab(resmi.is_ftp_login, resmi.ct_ftp_cmd)
    dagilim_ham = pd.crosstab(ham.is_ftp_login.fillna(-1), ham.ct_ftp_cmd.fillna(-1))  # -1 = boş
    bos_dosya = ham.groupby("ham_dosya")[BOS_OLABILIR].agg(lambda s: int(s.isna().sum()))
    bos_dosya["satir"] = ham.groupby("ham_dosya").size()
    bos_dosya.to_csv(arg.out / "ham_bos_hucre_sayilari.csv", encoding="utf-8")
    print("\nHam dosyalarda boş hücre sayıları:\n", bos_dosya)

    tablo.to_csv(arg.out / "sutun_eslestirme.csv", index=False, encoding="utf-8")
    pd.DataFrame(ozet).to_csv(arg.out / "satir_baglama_ozet.csv", index=False, encoding="utf-8")
    dagilim.to_csv(arg.out / "resmi_is_ftp_login_x_ct_ftp_cmd.csv", encoding="utf-8")
    dagilim_ham.to_csv(arg.out / "ham_is_ftp_login_x_ct_ftp_cmd.csv", encoding="utf-8")

    pd.set_option("display.width", 200, "display.max_rows", 100, "display.max_columns", 20)
    print("\n", tablo.to_string(index=False))
    print("\n", pd.DataFrame(ozet).T.to_string())
    print("\nResmî is_ftp_login x ct_ftp_cmd:\n", dagilim)
    print("\nHam is_ftp_login x ct_ftp_cmd:\n", dagilim_ham)
    print(f"\nÇıktılar: {arg.out}")


if __name__ == "__main__":
    main()
