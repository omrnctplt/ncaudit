"""Komut satırı arayüzü.

    ncaudit denetle <veri.yaml>              YAML'ı yükler, seviyeleri veriye bağlar, temiz verinin geçerliliğini raporlar
    ncaudit deney <deney.yaml> [--out results]  deney yürütücüsünü çalıştırır (kaldığı yerden devam eder)
    ncaudit rapor <sonuç klasörü>            özet CSV, grafik ve HTML rapor üretir
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from . import __version__


def _denetle(arg) -> None:
    from .constraints.engine import seviye_kur
    from .constraints.schema import yukle
    from .data import veri_hazirla
    tanim = yukle(arg.yaml)
    v = veri_hazirla(tanim)
    print(f"{tanim.dataset.get('name')}: {v.istatistik}")
    tr = v.train[v.ozellikler]
    for ad in tanim.seviyeler:
        s = seviye_kur(tanim, ad, v.ozellikler, train=tr)
        d = v.test[v.ozellikler].reset_index(drop=True)
        r = s.denetle(d, d)
        print(f"  {ad:14s} değiştirilebilir {int(s.mutable.sum()):4d} · ilişki {len(s.relations):4d} · "
              f"onarım {len(s.derived):4d} · temiz test geçerli %{100 * r.gecerli.mean():.3f}")


def _deney(arg) -> None:
    from .deney import deney_calistir
    out = deney_calistir(arg.yaml, Path(arg.out))
    print(f"Sonuçlar: {out}")


def _rapor(arg) -> None:
    from .report import rapor_uret
    print(f"Rapor: {rapor_uret(Path(arg.klasor))}")


def _utf8_cikis() -> None:
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure") and (akis.encoding or "").lower().replace("-", "") != "utf8":
            akis.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    _utf8_cikis()
    ap = argparse.ArgumentParser(prog="ncaudit", description="NIDS için kısıt farkında dayanıklılık test aracı")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    alt = ap.add_subparsers(dest="komut", required=True)
    a = alt.add_parser("denetle", help="veri seti YAML'ını doğrula ve temiz veriyi denetle")
    a.add_argument("yaml")
    a.set_defaults(f=_denetle)
    b = alt.add_parser("deney", help="deney YAML'ını çalıştır")
    b.add_argument("yaml")
    b.add_argument("--out", default="results")
    b.set_defaults(f=_deney)
    c = alt.add_parser("rapor", help="deney sonuç klasöründen HTML/CSV rapor üret")
    c.add_argument("klasor")
    c.set_defaults(f=_rapor)
    arg = ap.parse_args(argv)
    from .constraints.schema import SemaHatasi
    try:
        arg.f(arg)
    except (SemaHatasi, FileNotFoundError, yaml.YAMLError) as e:
        mesaj = " ".join(str(e).split())
        print(f"ncaudit: hata: {mesaj}", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
