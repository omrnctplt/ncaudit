"""Kısıt ifade dili: YAML'da metin olarak yazılan formülleri güvenli biçimde ayrıştırır ve değerlendirir.

Örnekler:
    "smean == floor(sbytes / spkts + 0.5)"
    "safe_div(bytes_out_sum_s_80, pkts_out_sum_s_80, 0) <= 1500"
    "sum('icmp_sum_s_*') + sum('udp_sum_s_*') == sum('bytes_in_sum_s_*') + sum('bytes_out_sum_s_*')"
    "sbytes <= 2 * orig(sbytes)"

Tasarım:
- Metin Python'un `ast` modülüyle ayrıştırılır, ama `eval` kullanılmaz. Yalnızca beyaz listedeki düğümler kabul edilir;
  geri kalan her şey (öznitelik erişimi, indeksleme, lambda, içe aktarma, bilinmeyen fonksiyon...) `IfadeHatasi` verir.
- Ağaç bir kez derlenir (`Ifade`), sonra iki arka uçla değerlendirilir: NumPy (denetim) ve PyTorch (gradyanlı saldırı).
- Değişkenler sütun adlarıdır. Değerlendirme sırasında bir `cozucu(ad) -> dizi` fonksiyonu verilir; `orig(ad)` için
  ayrıca `orig_cozucu`. Böylece ifade dili veri biçiminden (DataFrame, tensör, ölçekli/ölçeksiz) bağımsız kalır.
- Karşılaştırmalar iki biçimde değerlendirilir:
    * `sagla(...)`  -> satır başına bool (eşitlikte mutlak + göreli tolerans)
    * `ihlal(...)`  -> satır başına negatif olmayan ihlal miktarı (TabularBench'teki gibi; 0 = sağlanıyor).
      a <= b : max(0, a - b);  a == b : |a - b|;  A and B : ihlal toplamı;  A or B : ihlallerin minimumu.
"""
from __future__ import annotations

import ast
import fnmatch
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

import numpy as np

__all__ = ["IfadeHatasi", "Ifade", "derle", "NumpyArkaUc", "TorchArkaUc"]

FONKSIYONLAR = {
    # ad: (en az argüman, en çok argüman; None = sınırsız)
    "floor": (1, 1), "ceil": (1, 1), "abs": (1, 1), "log": (1, 1),
    "round_half_up": (1, 1),          # floor(x + 0.5); NumPy'nin round'u bankacı yuvarlaması yapar
    "min": (2, None), "max": (2, None),
    "safe_div": (3, 3),               # safe_div(a, b, varsayilan): b == 0 ise varsayılan
    "where": (3, 3),                  # where(kosul, a, b)
    "sum": (1, 1),                    # sum('desen*'): adı desene uyan sütunların toplamı
    "orig": (1, 1),                   # orig(sutun): saldırı öncesi değer
}
KARSILASTIRMA = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
ARITMETIK = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "**"}


class IfadeHatasi(ValueError):
    """İfade ayrıştırılamadı ya da izin verilmeyen bir yapı içeriyor."""


# ----------------------------------------------------------------------------------------------- arka uçlar
class NumpyArkaUc:
    ad = "numpy"

    @staticmethod
    def sabit(v, ornek):
        return np.asarray(v, dtype=float)

    floor, ceil, abs, log = staticmethod(np.floor), staticmethod(np.ceil), staticmethod(np.abs), staticmethod(np.log)
    minimum, maximum, where = staticmethod(np.minimum), staticmethod(np.maximum), staticmethod(np.where)

    @staticmethod
    def safe_div(a, b, d):
        a, b = np.broadcast_arrays(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
        out = np.full(a.shape, np.nan)
        sifir = b == 0
        with np.errstate(divide="ignore", invalid="ignore"):
            out = np.where(sifir, d, a / np.where(sifir, 1.0, b))
        return out

    @staticmethod
    def mantik_dizi(b, ornek):
        return np.asarray(b, dtype=bool)

    @staticmethod
    def mantik_ve(a, b):
        return np.logical_and(a, b)

    @staticmethod
    def mantik_veya(a, b):
        return np.logical_or(a, b)

    @staticmethod
    def degil(a):
        return np.logical_not(a)


class TorchArkaUc:
    ad = "torch"

    def __init__(self, duz_gecis: bool = False):
        """duz_gecis=True: floor/ceil için düz geçiş tahmincisi (straight-through estimator) — ileri hesapta
        yuvarlanmış değer, geri yayılımda birim gradyan. Böylece onarımdaki yuvarlamalar gradyanı kesmez."""
        import torch  # ana ortamda var; yalnız gerektiğinde içe aktarılır
        self.t = torch
        self.duz_gecis = duz_gecis

    def sabit(self, v, ornek):
        dtype = ornek.dtype if isinstance(ornek, self.t.Tensor) and ornek.is_floating_point() else self.t.float64
        dev = ornek.device if isinstance(ornek, self.t.Tensor) else None
        return self.t.as_tensor(v, dtype=dtype, device=dev)

    def floor(self, x):
        y = self.t.floor(x)
        return x + (y - x).detach() if self.duz_gecis and x.requires_grad else y

    def ceil(self, x):
        y = self.t.ceil(x)
        return x + (y - x).detach() if self.duz_gecis and x.requires_grad else y
    def abs(self, x): return self.t.abs(x)
    def log(self, x): return self.t.log(x)
    def minimum(self, a, b): return self.t.minimum(a, b)
    def maximum(self, a, b): return self.t.maximum(a, b)
    def where(self, c, a, b): return self.t.where(c, a, b)

    def safe_div(self, a, b, d):
        sifir = b == 0
        return self.t.where(sifir, d, a / self.t.where(sifir, self.t.ones_like(b), b))

    def mantik_dizi(self, b, ornek):
        dev = ornek.device if isinstance(ornek, self.t.Tensor) else None
        return self.t.as_tensor(np.asarray(b, dtype=bool), device=dev)

    def mantik_ve(self, a, b): return self.t.logical_and(a, b)
    def mantik_veya(self, a, b): return self.t.logical_or(a, b)
    def degil(self, a): return self.t.logical_not(a)


# ----------------------------------------------------------------------------------------------- derleme
@dataclass
class Ifade:
    """Derlenmiş ifade. `kaynak` YAML'daki metin, `degiskenler` kullandığı sütunlar (orig dahil)."""
    kaynak: str
    agac: ast.AST
    degiskenler: set[str] = field(default_factory=set)
    orig_degiskenler: set[str] = field(default_factory=set)
    desenler: set[str] = field(default_factory=set)
    kategorik_degiskenler: set[str] = field(default_factory=set)   # yalnız `ad == 'metin'` biçiminde geçenler
    mantiksal: bool = False   # sonuç bool mu (kısıt) yoksa sayı mı (türetilmiş değer)

    # -- değerlendirme -------------------------------------------------------------------------
    # Düz bölmede 0'a bölme NaN/inf üretir (uyarı bastırılır). NaN içeren karşılaştırma False döner, yani kısıt
    # sağlanmamış sayılır. Sıfıra bölmenin anlamlı bir karşılığı varsa safe_div(a, b, varsayilan) kullanılmalı.
    def deger(self, cozucu: Callable[[str], Any], arka_uc=None, orig_cozucu=None,
              sutunlar: Sequence[str] | None = None):
        """Sayısal sonuç (türetilmiş sütun hesabı için)."""
        with np.errstate(divide="ignore", invalid="ignore"):
            return _Degerlendirici(cozucu, orig_cozucu, arka_uc or NumpyArkaUc(), sutunlar).sayi(self.agac.body)

    def sagla(self, cozucu, arka_uc=None, orig_cozucu=None, sutunlar=None, atol: float = 0.0, rtol: float = 0.0):
        """Satır başına bool: kısıt sağlanıyor mu? Eşitlikte |a-b| <= atol + rtol*|b|."""
        d = _Degerlendirici(cozucu, orig_cozucu, arka_uc or NumpyArkaUc(), sutunlar, atol, rtol)
        with np.errstate(divide="ignore", invalid="ignore"):
            return d.mantik(self.agac.body)

    def ihlal(self, cozucu, arka_uc=None, orig_cozucu=None, sutunlar=None):
        """Satır başına negatif olmayan ihlal miktarı (0 = sağlanıyor). Gradyanlı saldırıda ceza terimi olarak."""
        d = _Degerlendirici(cozucu, orig_cozucu, arka_uc or NumpyArkaUc(), sutunlar)
        with np.errstate(divide="ignore", invalid="ignore"):
            return d.ihlal(self.agac.body)


def derle(kaynak: str) -> Ifade:
    """Metni ayrıştırır ve beyaz listeye göre denetler. Hata varsa nedeni açıkça yazan IfadeHatasi verir."""
    if not isinstance(kaynak, str) or not kaynak.strip():
        raise IfadeHatasi("İfade boş olamaz.")
    try:
        agac = ast.parse(kaynak.strip(), mode="eval")
    except SyntaxError as e:
        raise IfadeHatasi(f"Sözdizimi hatası: {kaynak!r} ({e.msg}, sütun {e.offset})") from None
    ifade = Ifade(kaynak=kaynak.strip(), agac=agac)
    ifade.mantiksal = _denetle(agac.body, ifade, kaynak)
    return ifade


def _denetle(n: ast.AST, ifade: Ifade, kaynak: str) -> bool:
    """Beyaz liste denetimi. Dönüş: düğüm mantıksal (bool) mu?"""
    def hata(msg):
        raise IfadeHatasi(f"{msg} — ifade: {kaynak!r}")

    if isinstance(n, ast.Constant):
        if isinstance(n.value, bool) or not isinstance(n.value, (int, float)):
            hata(f"Yalnızca sayısal sabitlere izin var, bulunan: {n.value!r}")
        return False
    if isinstance(n, ast.Name):
        ifade.degiskenler.add(n.id)
        return False
    if isinstance(n, ast.UnaryOp):
        if isinstance(n.op, (ast.USub, ast.UAdd)):
            if _denetle(n.operand, ifade, kaynak):
                hata("Mantıksal bir değerin önüne işaret konamaz")
            return False
        if isinstance(n.op, ast.Not):
            if not _denetle(n.operand, ifade, kaynak):
                hata("'not' yalnızca bir karşılaştırmaya uygulanabilir")
            return True
        hata(f"İzin verilmeyen tekli işlem: {type(n.op).__name__}")
    if isinstance(n, ast.BinOp):
        if type(n.op) not in ARITMETIK:
            hata(f"İzin verilmeyen işlem: {type(n.op).__name__} (yalnızca + - * / **)")
        if _denetle(n.left, ifade, kaynak) or _denetle(n.right, ifade, kaynak):
            hata("Aritmetik işlemde mantıksal değer kullanılamaz")
        return False
    if isinstance(n, ast.Compare):
        if len(n.ops) != 1:
            hata("Zincirli karşılaştırma (a <= b <= c) yerine iki kısıtı 'and' ile bağlayın")
        if type(n.ops[0]) not in KARSILASTIRMA:
            hata(f"İzin verilmeyen karşılaştırma: {type(n.ops[0]).__name__}")
        kat = _kategorik_karsilastirma(n)
        if kat is not None:
            if not isinstance(n.ops[0], (ast.Eq, ast.NotEq)):
                hata("Metin sabitiyle yalnızca == ve != kullanılabilir")
            ifade.kategorik_degiskenler.add(kat[0])
            return True
        if _denetle(n.left, ifade, kaynak) or _denetle(n.comparators[0], ifade, kaynak):
            hata("Karşılaştırmanın iki yanı da sayısal olmalı")
        return True
    if isinstance(n, ast.BoolOp):
        for v in n.values:
            if not _denetle(v, ifade, kaynak):
                hata("'and'/'or' yalnızca karşılaştırmaları bağlayabilir")
        return True
    if isinstance(n, ast.Call):
        if not isinstance(n.func, ast.Name) or n.func.id not in FONKSIYONLAR:
            ad = getattr(n.func, "id", ast.dump(n.func))
            hata(f"Bilinmeyen fonksiyon: {ad}. İzin verilenler: {', '.join(sorted(FONKSIYONLAR))}")
        if n.keywords:
            hata("Fonksiyonlarda adlı argüman kullanılamaz")
        ad = n.func.id
        en_az, en_cok = FONKSIYONLAR[ad]
        if len(n.args) < en_az or (en_cok is not None and len(n.args) > en_cok):
            hata(f"{ad}() argüman sayısı yanlış: {len(n.args)}")
        if ad == "sum":
            a = n.args[0]
            if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
                hata("sum() bir sütun adı deseni ister, ör. sum('bytes_out_sum_s_*')")
            ifade.desenler.add(a.value)
            return False
        if ad == "orig":
            a = n.args[0]
            if not isinstance(a, ast.Name):
                hata("orig() yalnızca bir sütun adı alır, ör. orig(sbytes)")
            ifade.orig_degiskenler.add(a.id)
            return False
        if ad == "where":
            if not _denetle(n.args[0], ifade, kaynak):
                hata("where() ilk argümanı bir karşılaştırma olmalı")
            if _denetle(n.args[1], ifade, kaynak) or _denetle(n.args[2], ifade, kaynak):
                hata("where() değer argümanları sayısal olmalı")
            return False
        for a in n.args:
            if _denetle(a, ifade, kaynak):
                hata(f"{ad}() argümanları sayısal olmalı")
        return False
    hata(f"İzin verilmeyen yapı: {type(n).__name__}")
    return False  # erişilmez


def _kategorik_karsilastirma(n: ast.Compare):
    """`ad == 'metin'` ya da `'metin' == ad` ise (ad, metin) döner; değilse None.
    Metin sabitine yalnızca bu biçimde izin verilir (kategorik sütun karşılaştırması)."""
    sol, sag = n.left, n.comparators[0]
    if isinstance(sol, ast.Name) and isinstance(sag, ast.Constant) and isinstance(sag.value, str):
        return sol.id, sag.value
    if isinstance(sag, ast.Name) and isinstance(sol, ast.Constant) and isinstance(sol.value, str):
        return sag.id, sol.value
    return None


# ----------------------------------------------------------------------------------------------- değerlendirme
class _Degerlendirici:
    def __init__(self, cozucu, orig_cozucu, au, sutunlar, atol=0.0, rtol=0.0):
        self.c, self.oc, self.au, self.sutunlar = cozucu, orig_cozucu, au, sutunlar
        self.atol, self.rtol = atol, rtol
        self._ornek = None

    def _var(self, ad):
        v = self.c(ad)
        if self._ornek is None:
            self._ornek = v
        return v

    def _sabit(self, v):
        return self.au.sabit(v, self._ornek)

    def sayi(self, n):
        au = self.au
        if isinstance(n, ast.Constant):
            return self._sabit(float(n.value))
        if isinstance(n, ast.Name):
            return self._var(n.id)
        if isinstance(n, ast.UnaryOp):
            v = self.sayi(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp):
            a, b = self.sayi(n.left), self.sayi(n.right)
            op = type(n.op)
            if op is ast.Add: return a + b
            if op is ast.Sub: return a - b
            if op is ast.Mult: return a * b
            if op is ast.Div: return a / b
            return a ** b
        if isinstance(n, ast.Call):
            ad, args = n.func.id, n.args
            if ad == "sum":
                return self._desen_toplami(args[0].value)
            if ad == "orig":
                if self.oc is None:
                    raise IfadeHatasi(f"orig({args[0].id}) kullanıldı ama orijinal değerler verilmedi")
                return self.oc(args[0].id)
            if ad == "where":
                return au.where(self.mantik(args[0]), self.sayi(args[1]), self.sayi(args[2]))
            v = [self.sayi(a) for a in args]
            if ad == "floor": return au.floor(v[0])
            if ad == "ceil": return au.ceil(v[0])
            if ad == "abs": return au.abs(v[0])
            if ad == "log": return au.log(v[0])
            if ad == "round_half_up": return au.floor(v[0] + self._sabit(0.5))
            if ad == "safe_div": return au.safe_div(v[0], v[1], v[2])
            if ad in ("min", "max"):
                f = au.minimum if ad == "min" else au.maximum
                out = v[0]
                for x in v[1:]:
                    out = f(out, x)
                return out
        raise IfadeHatasi(f"Sayısal bir ifade bekleniyordu: {ast.dump(n)}")

    def _desen_toplami(self, desen):
        if self.sutunlar is None:
            raise IfadeHatasi(f"sum('{desen}') için sütun listesi verilmedi")
        adlar = [s for s in self.sutunlar if fnmatch.fnmatchcase(s, desen)]
        if not adlar:
            raise IfadeHatasi(f"sum('{desen}') hiçbir sütuna uymadı")
        out = self._var(adlar[0])
        for a in adlar[1:]:
            out = out + self._var(a)
        return out

    def _kategorik(self, n):
        """Kategorik karşılaştırma sonucu (arka uca uygun bool dizi). Kategorik sütun değiştirilemez olduğundan
        gradyan taşımaz; değer çözücüden ham (metin) olarak alınır."""
        ad, metin = _kategorik_karsilastirma(n)
        esit = np.asarray(self.c(ad)).astype(str) == metin
        if isinstance(n.ops[0], ast.NotEq):
            esit = ~esit
        return self.au.mantik_dizi(esit, self._ornek)

    def mantik(self, n):
        au = self.au
        if isinstance(n, ast.Compare) and _kategorik_karsilastirma(n) is not None:
            return self._kategorik(n)
        if isinstance(n, ast.Compare):
            a, b = self.sayi(n.left), self.sayi(n.comparators[0])
            op = type(n.ops[0])
            if op in (ast.Eq, ast.NotEq):
                tol = self._sabit(self.atol) + self._sabit(self.rtol) * au.abs(b)
                esit = au.abs(a - b) <= tol
                return esit if op is ast.Eq else au.degil(esit)
            # Eşitsizliklerde de atol uygulanır (kayan nokta kırıntıları için)
            t = self._sabit(self.atol)
            if op is ast.Lt: return a < b + t
            if op is ast.LtE: return a <= b + t
            if op is ast.Gt: return a > b - t
            return a >= b - t
        if isinstance(n, ast.BoolOp):
            vals = [self.mantik(v) for v in n.values]
            f = au.mantik_ve if isinstance(n.op, ast.And) else au.mantik_veya
            out = vals[0]
            for v in vals[1:]:
                out = f(out, v)
            return out
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return au.degil(self.mantik(n.operand))
        raise IfadeHatasi(f"Mantıksal bir ifade bekleniyordu: {ast.dump(n)}")

    def ihlal(self, n):
        au = self.au
        if isinstance(n, ast.Compare) and _kategorik_karsilastirma(n) is not None:
            # Kategorik koşul: sağlanıyorsa 0, sağlanmıyorsa +inf (or içinde min ile diğer dal seçilir)
            return au.where(self._kategorik(n), self._sabit(0.0), self._sabit(np.inf))
        if isinstance(n, ast.Compare):
            a, b = self.sayi(n.left), self.sayi(n.comparators[0])
            op = type(n.ops[0])
            sifir = self._sabit(0.0)
            if op is ast.Eq: return au.abs(a - b)
            if op in (ast.LtE, ast.Lt): return au.maximum(a - b, sifir)
            if op in (ast.GtE, ast.Gt): return au.maximum(b - a, sifir)
            raise IfadeHatasi("'!=' için ihlal miktarı tanımlı değil; sagla() kullanın")
        if isinstance(n, ast.BoolOp):
            vals = [self.ihlal(v) for v in n.values]
            out = vals[0]
            for v in vals[1:]:
                out = out + v if isinstance(n.op, ast.And) else au.minimum(out, v)
            return out
        raise IfadeHatasi("ihlal() yalnızca karşılaştırma ve and/or için tanımlı ('not' desteklenmez)")
