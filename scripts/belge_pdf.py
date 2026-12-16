"""Markdown belgeyi (öneri, ek, rapor) baskıya uygun HTML'e ve Edge/Chrome'un başsız (headless) kipiyle PDF'e çevirir.

Ek indirme gerektirmez: mistune (ortamda kurulu) + sistemdeki Edge ya da Chrome. Görseller belgenin klasörüne göre çözülür.
Kullanım: .\\.venv\\Scripts\\python.exe -X utf8 scripts\\belge_pdf.py docs\\revised_proposal.md [docs\\appendix_a_deviations.md ...]
Çıktı: aynı klasörde <ad>.pdf (ara HTML: <ad>.html, git dışı).
"""
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import mistune

TARAYICILAR = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               r"C:\Program Files\Google\Chrome\Application\chrome.exe"]

CSS = """
@page { size: A4; margin: 18mm 17mm 18mm 17mm; }
body { font-family: "Calibri", "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.38; color: #1a1a1a; }
h1 { font-size: 16pt; margin: 0 0 4pt 0; line-height: 1.2; }
h2 { font-size: 12.5pt; margin: 14pt 0 5pt 0; border-bottom: 1px solid #d0d0d0; padding-bottom: 2pt; break-after: avoid; }
p { margin: 4pt 0 6pt 0; text-align: justify; }
ul, ol { margin: 3pt 0 6pt 0; padding-left: 18pt; }
li { margin: 1.5pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 8pt 0; font-size: 9pt; break-inside: auto; }
tr { break-inside: avoid; }
th, td { border: 1px solid #bdbdbd; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #f0f0f0; }
img { max-width: 100%; display: block; margin: 6pt auto 2pt auto; }
code { font-family: Consolas, monospace; font-size: 9pt; }
em { color: #333; }
"""


def cevir(md: Path) -> Path:
    html_govde = mistune.html(md.read_text(encoding="utf-8")) if not hasattr(mistune, "create_markdown") else \
        mistune.create_markdown(plugins=["table", "strikethrough"])(md.read_text(encoding="utf-8"))
    baslik = md.stem
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{baslik}</title>'
            f"<style>{CSS}</style></head><body>{html_govde}</body></html>")
    h = md.with_suffix(".html")
    h.write_text(html, encoding="utf-8")
    pdf = md.with_suffix(".pdf")
    tarayici = next(t for t in TARAYICILAR if Path(t).exists())
    # Ayrı profil: açık tarayıcı oturumuna devredilmesin. Edge PDF'i yazdıktan sonra her zaman kapanmıyor;
    # bu yüzden PDF yeni yazılıp boyutu sabitlenince süreç ağacı sonlandırılır.
    profil = tempfile.mkdtemp(prefix="belge_pdf_")
    once = pdf.stat().st_mtime if pdf.exists() else 0.0
    p = subprocess.Popen([tarayici, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profil}",
                          f"--print-to-pdf={pdf.resolve()}", h.resolve().as_uri()],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    son_boyut, bitis = -1, time.time() + 120
    while time.time() < bitis:
        time.sleep(1)
        if p.poll() is not None:
            break
        if pdf.exists() and pdf.stat().st_mtime > once:
            boyut = pdf.stat().st_size
            if boyut > 0 and boyut == son_boyut:
                break
            son_boyut = boyut
    if p.poll() is None:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    shutil.rmtree(profil, ignore_errors=True)
    if not pdf.exists() or pdf.stat().st_mtime <= once:
        raise RuntimeError(f"PDF üretilemedi: {pdf}")
    return pdf


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(cevir(Path(a)))
