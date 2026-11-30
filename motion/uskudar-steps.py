# -*- coding: utf-8 -*-
"""Üsküdar Meydanı sayfa içi animasyonu: beş adım.

Başlık animasyonu sonucu haritada gösterir; bu animasyon yöntemi anlatır.
Sayfadaki "Sonuçlar" bölümünün beş Galapagos koşusu sırayla oynar:

  1, 2   yalnız görünürlük: en çoğu 244, en azı 74          -> fark 170
  3, 4   yalnız termal konfor: 47.042.226 ve 45.877.169     -> fark 1.165.057
  5      iki fark birleştirilir, dengeli çözüm aranır       -> fitness 8.058
         (221 görünürlük, 45 ağaç, 0,5 boyut çarpanı)

Solda beş koşu satır satır; sağda her koşunun bulduğu uç, kendi ekseninin
ucuna yerleşir. Bütün sayılar sayfadandır. Beşinci adımın formülü sayfada
yazmadığı için çizilmez: yalnızca "farklar birleşir" denir ve sonuç gösterilir.
Çözümün konfor değeri sayfada olmadığı için konfor ekseninde işaret yoktur.

Koşuların yanındaki sönümlenen çizgi bir yakınsama simgesidir; Galapagos
grafiklerinin kopyası değildir.

Kullanım:  python motion/uskudar-steps.py      -> motion/uskudar-steps.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, text, dyn                     # noqa: E402

kit.seed(8058)
NS = "muss"

# ------------------------------------------------------------------ veri (sayfadaki Sonuçlar bölümü)
VIS = (74, 244)                                      # görünürlük: en az, en çok
COMFORT = (45877169, 47042226)                       # termal konfor: en az, en çok
FITNESS = 8058
SOLUTION = (221, 45, 0.5)                            # görünürlük, ağaç sayısı, boyut çarpanı
# koşular: ad, İngilizce ad, yön, İngilizce yön, sonuç
RUNS = [
    ("görünürlük", "visibility", "maksimum", "maximum", VIS[1]),
    ("görünürlük", "visibility", "minimum", "minimum", VIS[0]),
    ("termal konfor", "thermal comfort", "maksimum", "maximum", COMFORT[1]),
    ("termal konfor", "thermal comfort", "minimum", "minimum", COMFORT[0]),
    ("ikisi birlikte", "both together", "maksimum", "maximum", FITNESS),
]

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
ROW0, ROW_H = 84, 60                                 # sol panelde koşu satırları
C_NAME, C_DIR, C_S0, C_S1, C_VAL = 40, 186, 276, 392, 510
TX0, TX1 = 20, 500                                   # sağ panelde eksenlerin uçları
TY = (100, 196)                                      # görünürlük ve konfor ekseni
RES_Y = 316                                          # sonuç sayısının taban çizgisi


def num(v, en=False):
    """Binlik ayraçlı sayı: Türkçe nokta, İngilizce virgül; ondalıkta tersi."""
    if isinstance(v, float):
        return str(v) if en else str(v).replace(".", ",")
    s = f"{v:,}"
    return s if en else s.replace(",", ".")


def tx(v):
    """Görünürlük değerinin eksendeki yeri."""
    return TX0 + (v - VIS[0]) / (VIS[1] - VIS[0]) * (TX1 - TX0)


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.2
T_K = (0.8, 2.6, 4.4, 6.2, 8.4)                      # beş koşunun başlangıcı
SEARCH = 0.9                                         # bir koşunun araması
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.0, 13.4, 13.5, 13.8, 14.2

M = kit.Moves(NS, T, T_RESET)
p = M.p


def found(k):
    """k. koşunun sonucunu bulduğu an."""
    return T_K[k] + 0.1 + SEARCH


# ------------------------------------------------------------------ sol panel: beş koşu
def squiggle(y):
    """Yakınsama simgesi: sönümlenip düzleşen çizgi."""
    n = 12
    step = (C_S1 - C_S0) / n
    d = f"M{C_S0} {f(y)}"
    for i in range(1, n + 1):
        amp = 9 * (1 - i / n) ** 1.6 * (-1 if i % 2 else 1)
        d += f"L{f(C_S0 + i * step)} {f(y + amp)}"
    return d


def runs():
    o = ['<g class="p1">']
    o.append('<g class="fade" style="--d:.2s">' + text(0, 36, "beş Galapagos koşusu", "tt", "five Galapagos runs") + "</g>")
    parts = []
    for k, (tr, en, dtr, den, value) in enumerate(RUNS):
        y = ROW0 + k * ROW_H
        t = T_K[k]
        last = k == len(RUNS) - 1
        parts.append(f'<g class="{M.cls("pop", t, 0.35)}"><circle class="dk" cx="14" cy="{y - 4.5}" r="10"/>'
                     + text(14, y, str(k + 1), "dn", None, ' text-anchor="middle"') + "</g>")
        parts.append(f'<g class="{M.cls("show", t + 0.1, 0.3)}">' + text(C_NAME, y, tr, "nm", en) + text(C_DIR, y, dtr, "dr2", den) + "</g>")
        parts.append(f'<path class="sq {M.cls("draw", t + 0.1, SEARCH)}" pathLength="1" d="{squiggle(y - 4.5)}"/>')
        parts.append(f'<g class="{M.cls("show", found(k), 0.3)}">'
                     + text(C_VAL, y, num(value), "vl h" if last else "vl", num(value, True), ' text-anchor="end"') + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: iki eksen ve sonuç
def axes():
    o = ['<g class="p2">']
    rows = (("görünürlük", "visibility", VIS, 0), ("termal konfor", "thermal comfort", COMFORT, 2))
    parts = []
    for (tr, en, (lo, hi), k0), y in zip(rows, TY):
        o.append(f'<g class="fade" style="--d:.3s">' + text(0, y - 24, tr, "nm", en) + f'<path class="ax" d="M{TX0} {y}H{TX1}"/></g>')
        # en çok: sağ uç (k0. koşu); en az: sol uç (k0 + 1. koşu)
        parts.append(f'<g class="{M.cls("show", found(k0) + 0.1, 0.3)}"><path class="tk" d="M{TX1} {y - 7}v14"/>'
                     + text(TX1, y + 26, num(hi), "ev", num(hi, True), ' text-anchor="end"') + "</g>")
        parts.append(f'<g class="{M.cls("show", found(k0 + 1) + 0.1, 0.3)}"><path class="tk" d="M{TX0} {y - 7}v14"/>'
                     + text(TX0, y + 26, num(lo), "ev", num(lo, True)) + "</g>")
        gap = f"fark {num(hi - lo)}"
        parts.append(f'<g class="{M.cls("show", found(k0 + 1) + 0.5, 0.4)}"><path class="rg" d="M{TX0} {y}H{TX1}"/>'
                     + text((TX0 + TX1) / 2, y + 26, gap, "gp", f"range {num(hi - lo, True)}", ' text-anchor="middle"') + "</g>")
    # beşinci adım: farklar birleşir, sonuç
    t5 = T_K[4]
    mid = (TX0 + TX1) / 2
    y0, y1 = TY[1] + 36, RES_Y - 40
    parts.append(f'<path class="arw {M.cls("draw", t5 + 0.2, 0.6)}" pathLength="1" d="M{f(mid)} {y0}V{y1}m-5 -7l5 7l5 -7"/>')
    parts.append(f'<g class="{M.cls("show", t5 + 0.5, 0.4)}">' + text(mid + 14, (y0 + y1) / 2 + 4, "farklar birleşir", "cp", "ranges combined") + "</g>")
    parts.append(f'<g class="{M.cls("pop", found(4), 0.4)}">' + text(mid, RES_Y, num(FITNESS), "big", num(FITNESS, True), ' text-anchor="middle"') + "</g>")
    vis, trees, size = SOLUTION
    parts.append(f'<g class="{M.cls("pop", found(4) + 0.4, 0.35)}"><circle class="mk" cx="{f(tx(vis))}" cy="{TY[0]}" r="6"/>'
                 + text(tx(vis), TY[0] - 14, str(vis), "ev h", None, ' text-anchor="middle"') + "</g>")
    parts.append(f'<g class="{M.cls("show", found(4) + 0.6, 0.4)}">'
                 + text(mid, RES_Y + 30, f"{vis} görünürlük · {trees} ağaç · {num(size)} boyut çarpanı", "cp",
                        f"visibility {vis} · {trees} trees · size multiplier {num(size, True)}", ' text-anchor="middle"') + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .dk{{fill:var(--hot)}}
.{NS} .dn{{font-size:12px;font-weight:600;fill:var(--paper)}}
.{NS} .sq{{fill:none;stroke:var(--hot);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .ax{{fill:none;stroke:var(--ink3);stroke-width:1.2;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .rg{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .tk{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .arw{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .mk{{fill:var(--hot)}}
.{NS} .tt{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .nm{{font-size:14px;fill:var(--ink)}}
.{NS} .dr2{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .vl{{font-size:15px;font-weight:600;fill:var(--ink)}}
.{NS} .ev{{font-size:13.5px;font-weight:600;fill:var(--ink)}}
.{NS} .gp{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .cp{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .big{{font-size:38px;font-weight:600;fill:var(--hot)}}
.{NS} .h{{fill:var(--hot)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .tt,.{NS} .nm{{font-size:16.5px}}.{NS} .dr2,.{NS} .gp,.{NS} .cp{{font-size:14.5px}}.{NS} .vl{{font-size:17px}}.{NS} .ev{{font-size:15.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}.{NS} .sq{{stroke-width:1.8}}.{NS} .ax{{stroke-width:1.5}}.{NS} .rg,.{NS} .tk,.{NS} .arw{{stroke-width:2.1}}.{NS} .tt,.{NS} .nm{{font-size:16px}}.{NS} .dr2,.{NS} .gp,.{NS} .cp{{font-size:14.5px}}.{NS} .vl{{font-size:16.5px}}.{NS} .ev{{font-size:15px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = runs() + axes()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert VIS[1] - VIS[0] == 170 and COMFORT[1] - COMFORT[0] == 1165057          # sayfadaki farklar
    assert VIS[0] < SOLUTION[0] < VIS[1] and TX0 < tx(SOLUTION[0]) < TX1
    assert ROW0 + (len(RUNS) - 1) * ROW_H + 20 < H and RES_Y + 44 < H
    assert all(found(k) + 0.6 < T_K[k + 1] for k in range(len(T_K) - 1)) and found(4) + 3 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "uskudar-steps.svg"), build())
