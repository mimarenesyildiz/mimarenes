# -*- coding: utf-8 -*-
"""Toplu Konut sayfa içi animasyonu: kat kat.

Sayfadaki "Katlara Göre Optimizasyon Karşılaştırması" tablosunun hareketli
okuması. Solda bloğun kat şeması (zemin + 5 kat), sağda her katın DA150 değeri.
Sırayla dört durum oynar: mevcut, taşıma, döndürme, döndürme + taşıma. Halka
katın mevcut değeridir ve yerinde kalır; nokta senaryonun değerine kayar,
aradaki çizgi kazancı ya da kaybı gösterir. Şemadaki katlar da değere göre
koyulaşır.

Tablonun 24 değeri ve ortalama satırı aynen kullanılır; üreteç çalışırken
sayfadaki tabloyla karşılaştırır. Ortalama satırı ayrı durur: tablodaki
ortalama altı katın düz ortalaması olmadığı için katların arasına çizgi olarak
çekilmez.

Soldaki çizim bir şemadır: altı eşit kat. Sayfada kesit ya da kat yüksekliği
olmadığı için cephe, pencere ve komşu bina çizilmez.

Dar ekranda şema üstte, değerler altta durur; değerlerin yanına kat adları gelir.

Kullanım:  python motion/toplukonut-floors.py      -> motion/toplukonut-floors.svg
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(5983)
NS = "mtkf"

# ------------------------------------------------------------------ veri (sayfadaki tablo)
# alttan üste: ad, İngilizce ad, mevcut, taşıma, döndürme, döndürme + taşıma
FLOORS = [
    ("Zemin", "Ground", 60.5, 59, 58.5, 68.2),
    ("1. kat", "Floor 1", 53.2, 52.1, 54.7, 60.4),
    ("2. kat", "Floor 2", 57.7, 58, 62.2, 64.7),
    ("3. kat", "Floor 3", 64.2, 64.7, 66.1, 69.2),
    ("4. kat", "Floor 4", 63.7, 63.8, 65.8, 67.8),
    ("5. kat", "Floor 5", 76.8, 77, 75.4, 78.5),
]
MEAN = ("ortalama", "average", 59.7, 59.8, 62.6, 66.5)
STATES = [("mevcut", "current"), ("taşıma", "move"), ("döndürme", "rotate"), ("döndürme + taşıma", "rotate + move")]
ROWS = FLOORS + [MEAN]

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
P1X, P2X = 120, 530                                  # panellerin sol kenarı
RP = 40                                              # kat aralığı
Y0 = 70                                              # 5. katın üstü
GROUND = Y0 + len(FLOORS) * RP
LBL_X = 70                                           # kat adlarının sağ kenarı (sol panel)
SX0, SX1 = 84, 304                                   # şemada katların sol ve sağ kenarı
LO, HI = 50, 80                                      # eksenin uçları (%)
PLOT0, PLOT1 = 80, 470                               # eksen uçlarının x'i (sağ panel)
UNIT = (PLOT1 - PLOT0) / (HI - LO)                   # bir puanın boyu
VAL_X = PLOT1 + 18
MEAN_Y = GROUND + 40                                 # ortalama satırının ortası
# dar ekran (kök 2 kat büyür; ölçüler büyümeden önceki birimle)
M_P1X, M_P2X, M_P2Y = 110, 28, 372


def yc(k):
    """k. satırın ortası (0 zemin ... 5 beşinci kat, 6 ortalama)."""
    return MEAN_Y if k == len(FLOORS) else Y0 + (len(FLOORS) - 1 - k) * RP + RP / 2


def gx(v):
    return PLOT0 + (v - LO) * UNIT


def num(v, en=False):
    """Sayfadaki yazımla: tam sayılar ondalıksız (%59), ötekiler bir ondalıkla."""
    s = str(int(v)) if float(v).is_integer() else f"{v:.1f}"
    return s if en else s.replace(".", ",")


def tint(v):
    """Kat şemasında koyuluk: değer arttıkça koyulaşır."""
    return 0.06 + (v - LO) / (HI - LO) * 0.5


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.2
T_M = 0.5                                            # mevcut değerler
T_S = (3.0, 5.6, 8.2)                                # üç senaryonun başlangıcı
D_S = (0.7, 0.8, 1.0)                                # noktaların kayma süresi
LAG = 0.06                                           # katlar alttan üste küçük gecikmeyle oynar
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.8, 13.2, 13.3, 13.6, 14.0
EASE = "cubic-bezier(.65,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def swap(k, s, body):
    """s. durumun yazısı: sırası gelince belirir, bir sonraki durum gelince kaybolur."""
    t_in = (T_M + k * 0.1) if s == 0 else (T_S[s - 1] + 0.15 + k * LAG)
    shown = f'<g class="{M.cls("show", t_in, 0.3)}">{body}</g>'
    if s == len(STATES) - 1:
        return shown
    return f'<g class="{M.cls("hide", T_S[s] + k * LAG, 0.2)}">{shown}</g>'


# ------------------------------------------------------------------ sol panel: kat şeması
def stack():
    o = ['<g class="p1">']
    n = len(FLOORS)
    # katların lekesi (değere göre koyulaşır)
    o.append('<g class="fade" style="--d:.5s">' + "".join(
        f'<rect class="lit t{k}" x="{SX0}" y="{Y0 + (n - 1 - k) * RP}" width="{SX1 - SX0}" height="{RP}"/>' for k in range(n)) + "</g>")
    # döşemeler ve iki duvar
    for i in range(n + 1):
        y = Y0 + i * RP
        cls = "ink" if i in (0, n) else "ink h"
        o.append(draw_path(cls, seg(SX0 - 3, y, SX1 + 3, y, 0.4, 0, 0.5), 0.1 + (n - i) * 0.06, 0.6))
    o.append(draw_path("ink", seg(SX0, GROUND, SX0, Y0, 0.4, 2.2, 0.5), 0.2, 0.7))
    o.append(draw_path("ink", seg(SX1, GROUND, SX1, Y0, 0.4, 2.2, 0.5), 0.25, 0.7))
    # zemin çizgisi ve taraması
    o.append(draw_path("ink", seg(SX0 - 46, GROUND, SX1 + 46, GROUND, 0.4, 0, 0.6), 0.05, 0.7))
    hatch = "".join(f"M{f(x)} {GROUND + 3}l-7 8" for x in range(SX0 - 36, SX1 + 46, 14))
    o.append(f'<path class="hatch fade" d="{hatch}" style="--d:.5s"/>')
    # kat adları
    o.append('<g class="fade" style="--d:.4s">' + "".join(
        text(LBL_X, yc(k) + 4.5, FLOORS[k][0], "lb", FLOORS[k][1], ' text-anchor="end"') for k in range(n)) + "</g>")
    # durumun adı
    o.append(dyn(*[swap(0, s, text(SX0, Y0 - 26, tr, "st", en)) for s, (tr, en) in enumerate(STATES)]))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: değerler
def plot():
    o = ['<g class="p2">']
    n = len(FLOORS)
    top, bottom = Y0 - 8, MEAN_Y + 16
    # eksen
    grid = "".join(f"M{f(gx(v))} {top}V{bottom}" for v in range(LO, HI + 1, 10))
    o.append(f'<path class="grid fade" d="{grid}" style="--d:.5s"/>')
    o.append('<g class="fade" style="--d:.5s">' + "".join(
        text(gx(v), Y0 - 18, str(v), "ax", None, ' text-anchor="middle"') for v in range(LO, HI + 1, 10))
        + text(VAL_X, 28.5, "DA₁₅₀ %", "ax") + "</g>")
    # gösterge: halka mevcut, nokta senaryo
    o.append(f'<g class="fade" style="--d:.6s"><circle class="ring" cx="{PLOT0 + 6}" cy="24" r="5.5"/>'
             + text(PLOT0 + 18, 28.5, "mevcut", "lg", "current")
             + f'<circle class="dot" cx="{PLOT0 + 100}" cy="24" r="5"/>' + text(PLOT0 + 112, 28.5, "senaryo", "lg", "scenario") + "</g>")
    # ortalama satırını katlardan ayıran çizgi
    o.append(f'<path class="sep fade" d="M{PLOT0 - 74} {GROUND + 14}H{VAL_X + 44}" style="--d:.5s"/>')
    for k, (tr, en, *vals) in enumerate(ROWS):
        y = yc(k)
        mean = k == n
        x0 = gx(vals[0])
        if mean:
            o.append('<g class="fade" style="--d:.5s">' + text(PLOT0 - 14, y + 4.5, tr, "lb b", en, ' text-anchor="end"') + "</g>")
        else:
            # geniş ekranda şemadaki kattan satıra kılavuz; dar ekranda kat adı
            o.append(f'<path class="guide fade" d="M{P1X + SX1 - P2X + 8} {f(y)}H{PLOT0 - 8}" style="--d:.6s"/>')
            o.append('<g class="fl2 fade" style="--d:.5s">' + text(PLOT0 - 14, y + 4.5, tr, "lb", en, ' text-anchor="end"') + "</g>")
        o.append(f'<path class="row fade" d="M{PLOT0} {f(y)}H{PLOT1}" style="--d:.5s"/>')
        parts = [f'<rect class="cn c{k}" x="{f(x0)}" y="{f(y - 2)}" width="100" height="4"/>',
                 f'<circle class="ring {M.cls("pop", T_M + k * 0.1, 0.3)}" cx="{f(x0)}" cy="{f(y)}" r="5.5"/>',
                 f'<circle class="dot d{k}" cx="{f(x0)}" cy="{f(y)}" r="5"/>']
        for s, v in enumerate(vals):
            cls = "v0" if s == 0 else "v1"
            parts.append(swap(k, s, text(VAL_X, y + 5, num(v), cls + (" b" if mean else ""), num(v, True))))
        o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def steps(k, values, fmt, rest):
    """Üç senaryoda sırayla alınan değerler için keyframes satırları (başta ve sıfırlamada `rest`)."""
    rows = [f"0%,{p(T_S[0] + k * LAG)}%{{{rest};animation-timing-function:{EASE}}}"]
    for s, v in enumerate(values):
        t1 = T_S[s] + k * LAG + D_S[s]
        hold = p(T_S[s + 1] + k * LAG) if s + 1 < len(values) else R0
        ease = f";animation-timing-function:{EASE}" if s + 1 < len(values) else ""
        rows.append(f"{p(t1)}%,{hold}%{{{fmt(v)}{ease}}}")
    rows.append(f"{R1}%,100%{{{rest}}}")
    return rows


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = [], []
    for k, (_tr, _en, m, *scen) in enumerate(ROWS):
        dx = [(v - m) * UNIT for v in scen]
        # nokta: mevcut durumda görünmez, ilk senaryoda halkadan çıkar
        t_on = p(T_S[0] + k * LAG)
        dot = steps(k, dx, lambda d: f"transform:translateX({pc(d)}px);opacity:1", "transform:translateX(0px);opacity:0")
        dot.insert(1, f"{pc(float(t_on) + 0.05)}%{{transform:translateX(0px);opacity:1;animation-timing-function:{EASE}}}")
        keys.append(kf(f"d{k}", *dot))
        rules.append(f".{NS} .d{k}{{transform:translateX({pc(dx[-1])}px);animation:{NS}-d{k} {loop}}}")
        keys.append(kf(f"c{k}", *steps(k, dx, lambda d: f"transform:scaleX({pc(d / 100)})", "transform:scaleX(0)")))
        rules.append(f".{NS} .c{k}{{transform-origin:{pc(gx(m))}px 0;transform:scaleX({pc(dx[-1] / 100)});animation:{NS}-c{k} {loop}}}")
        if k < len(FLOORS):
            keys.append(kf(f"t{k}", *steps(k, scen, lambda v: f"fill-opacity:{pc(tint(v))}", f"fill-opacity:{pc(tint(m))}")))
            rules.append(f".{NS} .t{k}{{fill-opacity:{pc(tint(scen[-1]))};animation:{NS}-t{k} {loop}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({P1X}px,0)}}
.{NS} .p2{{transform:translate({P2X}px,0)}}
.{NS} .lit{{fill:var(--hot)}}
.{NS} .hatch{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .grid{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round;opacity:.7}}
.{NS} .row{{fill:none;stroke:var(--ink3);stroke-width:1;opacity:.45}}
.{NS} .guide{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .sep{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .ring{{fill:var(--paper);stroke:var(--ink);stroke-width:1.8}}
.{NS} .dot{{fill:var(--hot)}}
.{NS} .cn{{fill:var(--hot)}}
.{NS} .fl2{{display:none}}
.{NS} .lb{{font-size:14px;fill:var(--ink3)}}
.{NS} .ax{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .lg{{font-size:13px;fill:var(--ink3)}}
.{NS} .st{{font-size:16px;font-weight:600;fill:var(--ink)}}
.{NS} .v0{{font-size:15px;fill:var(--ink)}}
.{NS} .v1{{font-size:15.5px;font-weight:600;fill:var(--hot)}}
.{NS} .b{{font-weight:600;fill:var(--ink)}}
.{NS} .v1.b{{fill:var(--hot)}}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .lb{{font-size:16.5px}}.{NS} .ax,.{NS} .lg{{font-size:15px}}.{NS} .st{{font-size:18.5px}}.{NS} .v0,.{NS} .v1{{font-size:17.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p1{{transform:translate({M_P1X}px,0)}}.{NS} .p2{{transform:translate({M_P2X}px,{M_P2Y}px)}}.{NS} .fl2{{display:inline}}.{NS} .guide{{display:none}}{kit.base_css_mobile(NS)}.{NS} .hatch{{stroke-width:1.4}}.{NS} .ring{{stroke-width:2.2}}.{NS} .lb{{font-size:16px}}.{NS} .ax,.{NS} .lg{{font-size:14.5px}}.{NS} .st{{font-size:18px}}.{NS} .v0,.{NS} .v1{{font-size:17.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = stack() + plot()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def page_table():
    """Sayfadaki tablo: satır adı -> (mevcut, taşıma, döndürme, döndürme + taşıma)."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "yazilim", "optimizasyon", "toplukonut.html"), encoding="utf-8") as fh:
        body = re.search(r"<tbody>(.*?)</tbody>", fh.read(), re.S).group(1)
    out = {}
    for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        cur, rot, move, both = (float(c.lstrip("%").replace(",", ".")) for c in cells[1:])      # sayfadaki sütun sırası
        out[cells[0].lower()] = (cur, move, rot, both)
    return out


def check():
    table = page_table()
    assert len(table) == len(ROWS)
    for tr, _en, *vals in ROWS:                                       # çizilen her değer sayfadaki tabloda
        assert table[tr.lower()] == tuple(float(v) for v in vals), tr
    for _tr, _en, *vals in ROWS:
        assert all(LO < v < HI for v in vals)
    assert yc(0) == GROUND - RP / 2 and yc(len(FLOORS) - 1) == Y0 + RP / 2
    assert P1X + SX1 + 46 < P2X + PLOT0 - 60 and P2X + VAL_X + 60 < W
    assert M_P2X + VAL_X + 60 < W / 2 and M_P1X + SX1 + 46 < W / 2      # dar ekranda iki panel de sığar
    assert T_M + 1.5 < T_S[0] and all(T_S[i] + D_S[i] + 1 < T_S[i + 1] for i in range(2)) and T_S[2] + D_S[2] + 2 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-floors.svg"), build())
