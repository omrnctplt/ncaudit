"""'Yeni veri seti = yalnızca yeni YAML' iddiasının güvenceleri.

1. Motor kodunda (src/ncaudit/) veri setine özgü sütun adı ya da veri seti adı KOD olarak geçmez
   (docstring ve yorumlar hariç; yalnız gerçek kod içindeki ad ve metin sabitleri taranır).
2. configs/datasets/ altındaki her YAML şemaya uyar ve bütün seviyeleri derlenir (veriye gerek olmadan).
"""
import ast
from pathlib import Path

import pytest

from ncaudit.constraints.schema import yukle

KOK = Path(__file__).resolve().parents[1]
SRC = KOK / "src" / "ncaudit"
YAMLLAR = sorted((KOK / "configs" / "datasets").glob("*.yaml"))

# İki veri setinin kendine özgü adları (genel kelimeler — label, dur gibi değil — seçildi)
OZGU_ADLAR = {
    "sbytes", "dbytes", "spkts", "dpkts", "smean", "dmean", "sload", "dload", "sinpkt", "dinpkt", "sjit", "djit",
    "tcprtt", "synack", "ackdat", "sttl", "dttl", "attack_cat", "ct_srv_src", "is_ftp_login",
    "bytes_out", "bytes_in", "pkts_out", "pkts_in", "window_timestamp", "is_botnet", "icmp_sum", "tcp_sum", "udp_sum",
    "unsw", "unsw_nb15", "ctu", "ctu13", "neris", "tabularbench",
    "proto", "service", "tcp", "udp", "icmp", "rate", "sinpkt", "trans_depth",
}
# İki veri setinin kurallarındaki sihirli sayılar (paket boyu sınırları) motor kodunda geçmemeli
OZGU_SAYILAR = {24, 1500, 1504, 143046, 1319}


def _kod_sabitleri(agac: ast.AST):
    """Docstring'ler hariç ad, öznitelik ve metin sabitleri."""
    docstringler = set()
    for n in ast.walk(agac):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            ilk = n.body[0]
            if isinstance(ilk, ast.Expr) and isinstance(ilk.value, ast.Constant) and isinstance(ilk.value.value, str):
                docstringler.add(id(ilk.value))
    for n in ast.walk(agac):
        if isinstance(n, ast.Name):
            yield n.id
        elif isinstance(n, ast.Attribute):
            yield n.attr
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstringler:
            yield n.value


def test_motor_kodunda_veri_setine_ozgu_ad_yok():
    bulunan = []
    for f in sorted(SRC.rglob("*.py")):
        agac = ast.parse(f.read_text(encoding="utf-8"))
        for s in _kod_sabitleri(agac):
            kelimeler = {k.lower() for k in str(s).replace("-", "_").split()} | {str(s).lower()}
            for ad in OZGU_ADLAR:
                if any(k == ad or k.startswith(ad + "_") for k in kelimeler):
                    bulunan.append(f"{f.relative_to(KOK)}: {s!r}")
    assert not bulunan, "Motor kodunda veri setine özgü ad var:\n" + "\n".join(bulunan[:20])


def test_motor_kodunda_veri_setine_ozgu_sayi_yok():
    bulunan = []
    for f in sorted(SRC.rglob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) \
                    and n.value in OZGU_SAYILAR:
                bulunan.append(f"{f.relative_to(KOK)}:{n.lineno}: {n.value}")
    assert not bulunan, "Motor kodunda veri setine özgü sayı var:\n" + "\n".join(bulunan)


@pytest.mark.parametrize("yol", YAMLLAR, ids=[p.name for p in YAMLLAR])
def test_her_veri_seti_yamli_derlenir(yol):
    t = yukle(yol)
    assert t.seviyeler, "en az bir seviye olmalı"
    for ad, s in t.seviyeler.items():
        for r in s.relations:
            assert r.ifade.mantiksal, f"{ad}/{r.ad}"
        for d in s.derived:
            assert not d.ifade.mantiksal, f"{ad}/{d.hedef}"


def test_iki_veri_seti_yamli_var():
    adlar = {p.name for p in YAMLLAR}
    assert {"unsw_nb15.yaml", "ctu13_neris.yaml"} <= adlar
