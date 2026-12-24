# -*- coding: utf-8 -*-
"""Toplu Konut sayfa içi animasyonu: kat kat.

Sayfadaki "Katlara Göre Optimizasyon Karşılaştırması" tablosunun hareketli
okuması: her katın DA150 değeri, alt alta, bloğun katları gibi dizili. Sırayla
dört durum oynar: mevcut, taşıma, döndürme, döndürme + taşıma. Halka katın
mevcut değeridir ve yerinde kalır; işaret senaryonun değerine kayar.

Gerileyen kat ilerleyenden ayrı çizilir:
  - ilerleyen kat: vurgu renginde dolu nokta, halkadan noktaya dolu çizgi
  - gerileyen kat: mürekkep renginde sola bakan ok, halkaya kesik çizgi
Taşıma zemin ve 1. katı, döndürme zemin ve 5. katı geriletir; ikisi birlikte
her katı ilerletir. Üreteç bunu sayfadaki tablodan denetler.

Tablonun 24 değeri ve ortalama satırı aynen kullanılır. Ortalama satırı ayrı
durur: tablodaki ortalama altı katın düz ortalaması olmadığı için katların
arasına çizgi olarak çekilmez.

Soldaki dar blok bir şemadır: altı eşit kat, satırlar katlardan çıkar. Sayfada
kesit ya da kat yüksekliği olmadığı için cephe, pencere ve komşu bina çizilmez.

Dar ekranda aynı SVG içinde ayrı, sade bir sürüm görünür (.narrow): yalnız altı
kat, halkalar ve işaretler. Blok şeması, ortalama satırı ve satır başına
değerler yoktur (değerler hemen üstteki tabloda); ölçek dört sayıyla durur.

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
LO, HI = 50, 80                                      # eksenin uçları (%)
N = len(FLOORS)

# ------------------------------------------------------------------ geometri
W, H = 1200, 380
# geniş ekran: kat adları, dar blok şeması, değerler ve sağda sayılar; altta ortalama satırı
WIDE = dict(key="w", cls="wide", y0=74, rp=40, mean=42, lbl=185, strip=(201, 271), p0=330, p1=1045, val=1065,
            head=30, tick=58, hx=(336, 348, 452, 464, 1045), ring=5.5, dot=5, tri=(10, 5.5), bar=4)
# dar ekran (kök M_SCALE kat büyür; ölçüler büyümeden önceki birimle): yalnız altı kat
M_SCALE = 2
NARROW = dict(key="n", cls="narrow", y0=80, rp=60, mean=None, lbl=92, strip=None, p0=110, p1=574, val=None,
              head=30, tick=64, hx=(20, 34, 146, 160, 590), ring=7, dot=6, tri=(11, 6.5), bar=5)
M_H = (NARROW["y0"] + N * NARROW["rp"] + 14) * M_SCALE   # dar ekranda çerçevenin boyu (viewBox birimi)
FONTS = {"lb": 14.5, "ax": 14.5, "lg": 14.5, "st": 15, "v0": 15, "v1": 15.5}        # geniş ekran
FONTS_T1 = {"lb": 17.5, "ax": 17.5, "lg": 17.5, "st": 18, "v0": 18, "v1": 18.5}     # 901-1100 px
FONTS_T2 = {"lb": 20.5, "ax": 20.5, "lg": 20.5, "st": 20.5, "v0": 20.5, "v1": 20.5}  # 769-900 px
FONTS_M = {"lb": 19.5, "ax": 19, "lg": 19.5, "st": 19.5}                            # telefon
CH = 0.6                                             # mono yazıda bir harfin eni (em); en geniş yazı tipine göre


def rows(L):
    return FLOORS + [MEAN] if L["mean"] else FLOORS


def unit(L):
    """Bir puanın boyu."""
    return (L["p1"] - L["p0"]) / (HI - LO)


def gx(L, v):
    return L["p0"] + (v - LO) * unit(L)


def ground(L):
    return L["y0"] + N * L["rp"]


def yc(L, k):
    """k. satırın ortası (0 zemin ... 5 beşinci kat, 6 ortalama)."""
    return ground(L) + L["mean"] if k == N else L["y0"] + (N - 1 - k) * L["rp"] + L["rp"] / 2


def num(v, en=False):
    """Sayfadaki yazımla: tam sayılar ondalıksız (%59), ötekiler bir ondalıkla."""
    s = str(int(v)) if float(v).is_integer() else f"{v:.1f}"
    return s if en else s.replace(".", ",")


# ------------------------------------------------------------------ zamanlama (sn)
T = 14.6
D0 = 1.0
T_M = 0.4                                            # mevcut değerler
T_S = (2.4, 5.4, 8.6)                                # üç senaryonun başlangıcı
D_S = (0.8, 0.9, 1.0)                                # işaretlerin kayma süresi
LAG = 0.06                                           # katlar alttan üste küçük gecikmeyle oynar
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.9, 13.3, 13.4, 13.7, 14.1
EASE = "cubic-bezier(.65,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def swap(k, s, body):
    """s. durumun yazısı: sırası gelince belirir, bir sonraki durum gelince kaybolur."""
    t_in = (T_M + k * 0.08) if s == 0 else (T_S[s - 1] + 0.15 + k * LAG)
    shown = f'<g class="{M.cls("show", t_in, 0.3)}">{body}</g>'
    if s == len(STATES) - 1:
        return shown
    return f'<g class="{M.cls("hide", T_S[s] + k * LAG, 0.2)}">{shown}</g>'


# ------------------------------------------------------------------ parçalar
def head(L):
    """Üst satır: halka mevcut, nokta o an oynayan senaryo; sağda ölçeğin birimi."""
    ring_x, cur_x, dot_x, name_x, unit_x = L["hx"]
    y = L["head"]
    o = [f'<g class="fade" style="--d:.5s"><circle class="ring" cx="{ring_x}" cy="{f(y - 5)}" r="{L["ring"]}"/>'
         + text(cur_x, y, STATES[0][0], "lg", STATES[0][1])
         + text(unit_x, y, "DA₁₅₀ %", "ax", None, ' text-anchor="end"') + "</g>"]
    names = []
    for s in range(1, len(STATES)):
        body = text(name_x, y, STATES[s][0], "st", STATES[s][1])
        shown = f'<g class="{M.cls("show", T_S[s - 1] + 0.1, 0.3)}">{body}</g>'
        names.append(shown if s == len(STATES) - 1 else f'<g class="{M.cls("hide", T_S[s], 0.2)}">{shown}</g>')
    o.append(dyn(f'<circle class="dot {M.cls("show", T_S[0] + 0.1, 0.3)}" cx="{dot_x}" cy="{f(y - 5)}" r="{L["dot"]}"/>', *names))
    return o


def axis(L):
    top = L["y0"] - 8
    bottom = yc(L, N) + 14 if L["mean"] else ground(L) + 2
    grid = "".join(f"M{f(gx(L, v))} {f(top)}V{f(bottom)}" for v in range(LO, HI + 1, 10))
    return [f'<path class="grid fade" d="{grid}" style="--d:.4s"/>',
            '<g class="fade" style="--d:.4s">' + "".join(
                text(gx(L, v), L["tick"], str(v), "ax", None, ' text-anchor="middle"') for v in range(LO, HI + 1, 10)) + "</g>"]


def strip(L):
    """Dar blok şeması: altı kat, iki duvar, zemin çizgisi ve taraması."""
    x0, x1 = L["strip"]
    y0, g = L["y0"], ground(L)
    o = []
    for i in range(N + 1):
        y = y0 + i * L["rp"]
        cls = "ink" if i in (0, N) else "ink h"
        o.append(draw_path(cls, seg(x0 - 3, y, x1 + 3, y, 0.4, 0, 0.5), 0.1 + (N - i) * 0.05, 0.5))
    o.append(draw_path("ink", seg(x0, g, x0, y0, 0.4, 2.2, 0.5), 0.15, 0.6))
    o.append(draw_path("ink", seg(x1, g, x1, y0, 0.4, 2.2, 0.5), 0.2, 0.6))
    o.append(draw_path("ink", seg(x0 - 30, g, x1 + 30, g, 0.4, 0, 0.6), 0.05, 0.6))
    hatch = "".join(f"M{f(x)} {g + 3}l-7 8" for x in range(x0 - 20, x1 + 32, 14))
    o.append(f'<path class="hatch fade" d="{hatch}" style="--d:.4s"/>')
    return o


def row(L, k):
    key = L["key"]
    tr, en, m, *scen = rows(L)[k]
    y, x0, u = yc(L, k), gx(L, m), unit(L)
    mean = k == N
    tl, th = L["tri"]
    o = []
    # kat adı ve satırın çizgisi
    o.append('<g class="fade" style="--d:.4s">' + text(L["lbl"], y + 5, tr, "lb b" if mean else "lb", en, ' text-anchor="end"') + "</g>")
    track0 = L["strip"][1] + 8 if L["strip"] and not mean else L["p0"] - 10
    o.append(f'<path class="row fade" d="M{f(track0)} {f(y)}H{L["p1"]}" style="--d:.4s"/>')
    parts = []
    # gerileyen durumlar: halkadan oka kesik çizgi (durağan; işaret kayarken belirir)
    for s, v in enumerate(scen):
        if v < m:
            a, b = x0 - L["ring"], x0 + (v - m) * u + tl
            if a - b >= 2:
                parts.append(f'<path class="ls s{k}{s}" d="M{f(a)} {f(y)}H{f(b)}"/>')
    # ilerleyen durumlar: halkadan noktaya dolu çizgi (halkanın solunda kırpılır)
    parts.append(f'<g clip-path="url(#{NS}-{key}{k})"><rect class="gl gc{key}{k}" x="{f(x0)}" y="{f(y - L["bar"] / 2)}" width="100" height="{L["bar"]}"/></g>')
    parts.append(f'<circle class="ring {M.cls("pop", T_M + k * 0.08, 0.3)}" cx="{f(x0)}" cy="{f(y)}" r="{L["ring"]}"/>')
    marks = f'<circle class="dot g{k}" cx="{f(x0)}" cy="{f(y)}" r="{L["dot"]}"/>'
    if any(v < m for v in scen):
        marks += f'<path class="tri l{k}" d="M{f(x0)} {f(y)}l{tl} {-th}v{2 * th}Z"/>'
    parts.append(f'<g class="mk{key}{k}">{marks}</g>')
    # değerler (yalnız geniş ekranda)
    if L["val"]:
        for s, v in enumerate((m, *scen)):
            cls = "v0" if s == 0 else ("vl" if v < m else "v1")
            parts.append(swap(k, s, text(L["val"], y + 5, num(v), cls + (" b" if mean else ""), num(v, True))))
    o.append(dyn(*parts))
    return o


def chart(L):
    o = [f'<g class="{L["cls"]}">']
    clips = "".join(f'<clipPath id="{NS}-{L["key"]}{k}"><rect x="{f(gx(L, r[2]))}" y="{f(yc(L, k) - 6)}" '
                    f'width="{f(L["p1"] - gx(L, r[2]) + 12)}" height="12"/></clipPath>' for k, r in enumerate(rows(L)))
    o.append(f"<defs>{clips}</defs>")
    o += axis(L)
    if L["strip"]:
        o += strip(L)
    if L["mean"]:                                    # ortalama satırını katlardan ayıran çizgi
        o.append(f'<path class="sep fade" d="M{L["lbl"] - 84} {ground(L) + 19}H{L["val"] + 52}" style="--d:.4s"/>')
    for k in range(len(rows(L))):
        o += row(L, k)
    o += head(L)
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rws):
    return f"@keyframes {NS}-{name}{{{''.join(rws)}}}"


def steps(k, values, fmt, rest):
    """Üç senaryoda sırayla alınan değerler için keyframes satırları (başta ve sıfırlamada `rest`)."""
    rws = [f"0%,{p(T_S[0] + k * LAG)}%{{{rest};animation-timing-function:{EASE}}}"]
    for s, v in enumerate(values):
        t1 = T_S[s] + k * LAG + D_S[s]
        hold = p(T_S[s + 1] + k * LAG) if s + 1 < len(values) else R0
        ease = f";animation-timing-function:{EASE}" if s + 1 < len(values) else ""
        rws.append(f"{p(t1)}%,{hold}%{{{fmt(v)}{ease}}}")
    rws.append(f"{R1}%,100%{{{rest}}}")
    return rws


def flags(k, on, dur=0.25):
    """Durum durum görünürlük: on[s] doğruysa s. senaryoda görünür; geçiş durumun başında olur."""
    rws = [f"0%,{p(T_S[0] + k * LAG)}%{{opacity:0}}"]
    for s, flag in enumerate(on):
        hold = p(T_S[s + 1] + k * LAG) if s + 1 < len(on) else R0
        rws.append(f"{p(T_S[s] + k * LAG + dur)}%,{hold}%{{opacity:{int(flag)}}}")
    rws.append(f"{R1}%,100%{{opacity:0}}")
    return rws


def shared_css():
    """İki sürümde ortak olan görünürlük kuralları (zamana bağlı, ölçüye değil)."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = [], []
    for k, (_tr, _en, m, *scen) in enumerate(FLOORS + [MEAN]):
        loss = [v < m for v in scen]
        gain = [not x for x in loss]
        keys.append(kf(f"g{k}", *flags(k, gain)))
        rules.append(f".{NS} .g{k}{{opacity:{int(gain[-1])};animation:{NS}-g{k} {loop}}}")
        if any(loss):
            keys.append(kf(f"l{k}", *flags(k, loss)))
            rules.append(f".{NS} .l{k}{{opacity:{int(loss[-1])};animation:{NS}-l{k} {loop}}}")
        for s, lost in enumerate(loss):
            if not lost:
                continue
            t0 = T_S[s] + k * LAG
            last = s + 1 == len(loss)
            out = R0 if last else p(T_S[s + 1] + k * LAG)
            end = f"{R1}%,100%{{opacity:0}}" if last else f"{p(T_S[s + 1] + k * LAG + 0.2)}%,100%{{opacity:0}}"
            keys.append(kf(f"s{k}{s}", f"0%,{p(t0 + 0.1)}%{{opacity:0}}", f"{p(t0 + D_S[s])}%,{out}%{{opacity:1}}", end))
            rules.append(f".{NS} .s{k}{s}{{opacity:{int(last)};animation:{NS}-s{k}{s} {loop}}}")
    return rules, keys


def layout_css(L):
    """Sürüme özgü kurallar: işaretin ve dolu çizginin yolu (puanın boyu sürümden sürüme değişir)."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    key, u = L["key"], unit(L)
    rules, keys = [], []
    for k, (_tr, _en, m, *scen) in enumerate(rows(L)):
        dx = [(v - m) * u for v in scen]
        keys.append(kf(f"mk{key}{k}", *steps(k, dx, lambda d: f"transform:translateX({pc(d)}px)", "transform:translateX(0px)")))
        rules.append(f".{NS} .mk{key}{k}{{transform:translateX({pc(dx[-1])}px);animation:{NS}-mk{key}{k} {loop}}}")
        keys.append(kf(f"gc{key}{k}", *steps(k, dx, lambda d: f"transform:scaleX({pc(d / 100)})", "transform:scaleX(0)")))
        rules.append(f".{NS} .gc{key}{k}{{transform-origin:{pc(gx(L, m))}px 0;transform:scaleX({pc(dx[-1] / 100)});animation:{NS}-gc{key}{k} {loop}}}")
    return rules, keys


def fonts(sizes):
    return "".join(f".{NS} .{c}{{font-size:{pc(s)}px}}" for c, s in sizes.items()) + (
        f".{NS} .vl{{font-size:{pc(sizes['v1'])}px}}" if "v1" in sizes else "")


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = shared_css()
    for L in (WIDE, NARROW):
        r, k = layout_css(L)
        rules += r
        keys += k
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .narrow{{display:none}}
.{NS} .hatch{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .grid{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round;opacity:.7}}
.{NS} .row{{fill:none;stroke:var(--ink3);stroke-width:1;opacity:.45}}
.{NS} .sep{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .ring{{fill:var(--paper);stroke:var(--ink);stroke-width:1.8}}
.{NS} .dot{{fill:var(--hot)}}
.{NS} .gl{{fill:var(--hot)}}
.{NS} .tri{{fill:var(--ink)}}
.{NS} .ls{{fill:none;stroke:var(--ink);stroke-width:1.8;stroke-dasharray:4 3}}
.{NS} .lb{{fill:var(--ink3)}}
.{NS} .ax{{fill:var(--ink3)}}
.{NS} .lg{{fill:var(--ink)}}
.{NS} .st{{font-weight:600;fill:var(--hot)}}
.{NS} .v0{{fill:var(--ink)}}
.{NS} .v1{{font-weight:600;fill:var(--hot)}}
.{NS} .vl{{font-weight:600;fill:var(--ink)}}
.{NS} .b{{font-weight:600;fill:var(--ink)}}
.{NS} .v1.b{{fill:var(--hot)}}
{fonts(FONTS)}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(FONTS_T1)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(FONTS_T2)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({M_SCALE})}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}.{NS} .ring{{stroke-width:2.2}}.{NS} .ls{{stroke-width:2.2;stroke-dasharray:5 3.5}}.{NS} .grid{{stroke-width:1.2}}{kit.phone_fonts(NS, FONTS_M, W, M_SCALE)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = chart(WIDE) + chart(NARROW)
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def page_table():
    """Sayfadaki tablo: satır adı -> (mevcut, taşıma, döndürme, döndürme + taşıma)."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "yazilim", "optimizasyon", "toplukonut.html"), encoding="utf-8") as fh:
        body = re.search(r"<tbody>(.*?)</tbody>", fh.read(), re.S).group(1)
    out = {}
    for rw in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", rw, re.S)]
        cur, rot, move, both = (float(c.lstrip("%").replace(",", ".")) for c in cells[1:])      # sayfadaki sütun sırası
        out[cells[0].lower()] = (cur, move, rot, both)
    return out


def check():
    table = page_table()
    assert len(table) == N + 1
    for tr, _en, *vals in FLOORS + [MEAN]:                            # çizilen her değer sayfadaki tabloda
        assert table[tr.lower()] == tuple(float(v) for v in vals), tr
        assert all(LO < v < HI for v in vals)
    # alt yazının dediği: taşıma zemin ve 1. katı, döndürme zemin ve 5. katı geriletir; ikisi birlikte hiçbirini
    lost = [[tr for tr, _en, m, *scen in FLOORS if scen[s] < m] for s in range(3)]
    assert lost == [["Zemin", "1. kat"], ["Zemin", "5. kat"], []], lost
    assert all(v > MEAN[2] for v in MEAN[3:])                         # ortalama üç senaryoda da artar
    gains = [scen[2] - m for _tr, _en, m, *scen in FLOORS]            # ikisi birlikte: en büyük artış alt katlarda
    assert gains == sorted(gains, reverse=True), gains
    # geniş ekran: adlar, şema, eksen ve değerler yan yana sığar
    L = WIDE
    longest = max(len(s) for r in FLOORS + [MEAN] for s in r[:2])
    assert L["lbl"] - longest * CH * FONTS_T2["lb"] > 20 and L["lbl"] + 10 < L["strip"][0]
    assert L["strip"][1] + 40 < L["p0"] and L["p1"] + 12 < L["val"] and L["val"] + 4 * CH * FONTS_T2["v1"] < W - 60
    assert yc(L, 0) == ground(L) - L["rp"] / 2 and yc(L, N) + 12 < H
    assert L["hx"][1] + 7 * CH * FONTS_T2["lg"] + L["dot"] + 6 < L["hx"][2]        # "mevcut" ile senaryo noktası çakışmaz
    # dar ekran: sığar, çerçeve 440 px'i geçmez
    L = NARROW
    assert L["lbl"] - 7 * CH * FONTS_M["lb"] > 4 and L["lbl"] + 10 < L["p0"] and L["p1"] + 2 * CH * FONTS_M["ax"] / 2 < W / M_SCALE - 4
    assert L["hx"][3] + max(len(s) for st in STATES[1:] for s in st) * CH * FONTS_M["st"] + 12 < L["hx"][4] - 7 * CH * FONTS_M["ax"]
    assert L["hx"][1] + 7 * CH * FONTS_M["lg"] + L["dot"] + 4 < L["hx"][2]
    kit.phone_frame(W, M_H)
    # ara genişliklerde de yazı 11 px'in altına inmez (çerçeve: görünümün %85'i)
    for sizes, view in ((FONTS, 1101), (FONTS_T1, 901), (FONTS_T2, 769)):
        assert min(sizes.values()) * 0.85 * view / W >= 11, (sizes, view)
    assert T_M + 1.5 < T_S[0] and all(T_S[i] + D_S[i] + 1.5 < T_S[i + 1] for i in range(2)) and T_S[2] + D_S[2] + 2.5 < T_DIP0
    assert T_UP1 < T and 12 <= T <= 18


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-floors.svg"), build())
    print(f"--ar: {W} / {H}; --ar-m: {W} / {M_H}  (telefonda {kit.phone_frame(W, M_H):.0f} px)")
