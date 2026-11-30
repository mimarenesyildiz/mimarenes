# -*- coding: utf-8 -*-
"""Toplu Konut sayfa içi animasyonu: üç senaryo yan yana.

Başlık animasyonu üç senaryoyu tek vaziyette art arda oynatır. Burada üçü yan
yana durur ve aynı ölçekle karşılaştırılır (sayfadaki tablo, DA150 ortalaması):

    mevcut 59,7   ->   taşıma 59,8  ·  döndürme 62,6  ·  döndürme + taşıma 66,5

Her küçük vaziyette blok kendi senaryosunu oynar; yerine oturunca altındaki
çubuk mevcut değerden senaryonun değerine uzar. Çubuklar aynı ölçektedir ve
hücrelere bölünmüştür: bir hücre 0,1 puandır, yani taşıma senaryosunun bütün
kazancı. Döndürmenin çubuğu 29 hücredir: sayfadaki "yönelim, konum
değişikliğinden 29 kat daha etkili" bulgusu.

Vaziyetin ölçüleri (blok izi, salonlar, komşular, dönüş ve kaymalar) başlık
animasyonunun üretecinden okunur; iki çizim aynı veriden çıkar. Açı ve taşıma
miktarı yazılmaz (sayfada metin ile görsel açıda ayrışıyor).

Dar ekranda üç senaryo alt alta dizilir: vaziyet solda, değer ve çubuk sağında.

Kullanım:  python motion/toplukonut-scenarios.py   -> motion/toplukonut-scenarios.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

site = kit.sibling("toplukonut-header.py")           # vaziyetin ölçüleri orada (senaryo görselinden ölçüldü)
kit.seed(5982)                                       # yükleme başlığın tohumunu kurar; bizimki sonra gelir
NS = "mtks"

# ------------------------------------------------------------------ geometri
W, H = 1200, 456
SC = 0.7                                             # senaryo görselinin pikseli -> çizim birimi
CROP = (110, 92, 460, 440)                           # görselden gösterilen pencere: x, y, en, boy (piksel)
PW, PH = CROP[2] * SC, CROP[3] * SC                  # küçük vaziyetin eni ve boyu
PLAN_Y = 36                                          # vaziyetin üst kenarı (üstünde senaryonun adı)
COLS = (49, 439, 829)                                # üç sütunun sol kenarı
PER = 45                                             # çubukta bir puanın boyu
CELL = PER / 10                                      # bir hücre: 0,1 puan
VAL_Y, BAR_Y, BAR_H = PLAN_Y + PH + 30, PLAN_Y + PH + 44, 12
BASE = site.SCEN[0][0]                               # mevcut durum: 59,7
# senaryolar: değer, Türkçe ad, İngilizce ad, dönüş, kayma
SCEN = [(v, tr, en, rot, shift) for (v, tr, en), (rot, shift) in
        zip(site.SCEN[1:], ((0, site.MOVE_ONLY), (site.ROT1, site.SHIFT1), (site.ROT2, site.SHIFT2)))]
# dar ekran (kök M_SCALE kat büyür; ölçüler büyümeden önceki birimle)
M_SCALE = 1.8
M_W = W / M_SCALE                                    # dar ekranda görünen en
M_X, M_ROW = 10, PH + 14                             # satırların sol kenarı ve aralığı
M_TX = PW + 18                                       # yazıların vaziyete göre sol kenarı


def X(px):
    return (px - CROP[0]) * SC


def Y(py):
    return PLAN_Y + (py - CROP[1]) * SC


def poly(points):
    return "M" + "L".join(f"{f(X(x))} {f(Y(y))}" for x, y in points) + "Z"


BLOCK_D = poly(site.BLOCK)
SALON_D = "".join(f"M{f(X(a))} {f(Y(b))}H{f(X(c))}V{f(Y(e))}H{f(X(a))}Z" for a, b, c, e in site.SALONS)

# ------------------------------------------------------------------ zamanlama (sn)
T = 13.5
D0 = 1.2
MOVES = ((1.0, 1.8), (2.6, 4.8), (5.6, 8.0))         # her senaryoda bloğun hareket aralığı
GROW = (0.35, 0.6, 0.9)                              # çubuğun uzama süresi
T_FIN = 9.4                                          # bulgu cümlesi
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.0, 12.4, 12.5, 12.8, 13.2
EASE = "cubic-bezier(.65,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def num(v, en=False):
    s = f"{v:.1f}"
    return s if en else s.replace(".", ",")


def tint(v):
    """Salonların koyuluğu: başlık animasyonundaki ölçek (59,7 -> .2, 66,5 -> .62)."""
    return 0.2 + (v - BASE) / (SCEN[-1][0] - BASE) * 0.42


def pose(rot, shift):
    return f"translate({pc(shift[0] * SC)}px,{pc(shift[1] * SC)}px) rotate({rot}deg)"


# ------------------------------------------------------------------ parçalar
def in_view(cx, cy, ln, wd, _ang):
    r = math.hypot(ln, wd) / 2
    return CROP[0] - r < cx < CROP[0] + CROP[2] + r and CROP[1] - r < cy < CROP[1] + CROP[3] + r


def neighbour(cx, cy, ln, wd, ang):
    """Kırma çatılı komşu bina: dış çizgi, mahya ve dört sırt (başlıktaki çizimin küçüğü)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (X(cx + u * ca - v * sa), Y(cy + u * sa + v * ca))

    hl, hw = ln / 2, wd / 2
    c = [pt(-hl, -hw), pt(hl, -hw), pt(hl, hw), pt(-hl, hw)]
    r = max(hl - hw, 0)
    r0, r1 = pt(-r, 0), pt(r, 0)
    d = "".join(seg(c[i][0], c[i][1], c[(i + 1) % 4][0], c[(i + 1) % 4][1], 0.35, 1.4, 0.3) for i in range(4))
    ridge = f"M{f(r0[0])} {f(r0[1])}L{f(r1[0])} {f(r1[1])}"
    for corner, end in ((c[0], r0), (c[3], r0), (c[1], r1), (c[2], r1)):
        ridge += f"M{f(corner[0])} {f(corner[1])}L{f(end[0])} {f(end[1])}"
    fill = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in c) + "Z"
    return f'<path class="{NS}-poche" d="{fill}"/><path class="{NS}-nl" d="{d}"/><path class="{NS}-ridge" d="{ridge}"/>'


def defs():
    """Üç vaziyette aynı olan parçalar bir kez çizilir, <use> ile çoğaltılır.

    <use> ile çoğalan öğelerde atadan gelen seçiciler eşleşmediği için bu parçaların
    kuralları tek sınıflıdır (mtks-poche gibi).
    """
    nb = "".join(neighbour(*n) for n in site.NEIGHBOURS if in_view(*n))
    cells = round((SCEN[-1][0] - BASE) * 10)
    cuts = "".join(f"M{f(k * CELL - 0.5)} {f(BAR_Y - 1)}v{BAR_H + 2}" for k in range(1, cells + 1))
    return (f'<defs><clipPath id="{NS}-clip"><rect x="0" y="{PLAN_Y}" width="{f(PW)}" height="{f(PH)}"/></clipPath>'
            f'<g id="{NS}-site">{nb}<path class="{NS}-was" d="{BLOCK_D}"/></g>'
            f'<path id="{NS}-cuts" class="{NS}-cut" d="{cuts}"/></defs>')


def scenario(k):
    v, tr, en, rot, _shift = SCEN[k]
    _t0, t1 = MOVES[k]
    o = [f'<g class="s s{k}">']
    o.append(f'<g class="nm fade" style="--d:{pc(0.15 + k * 0.1)}s">' + text(0, 22, tr, "nt", en) + "</g>")
    # blok: dönerken yalnızca çizgi olarak görünür (başlıktaki gibi), yerleşince dolar
    fill = f"bf f{k}" if rot else "bf"
    block = (f'<g class="blk b{k}"><g class="{fill}"><path class="bpaper" d="{BLOCK_D}"/><path class="bwash" d="{BLOCK_D}"/>'
             f'<path class="salon l{k}" d="{SALON_D}"/><path class="salonl" d="{SALON_D}"/></g><path class="bline" d="{BLOCK_D}"/></g>')
    o.append(f'<g class="fade" style="--d:{pc(0.3 + k * 0.1)}s"><g clip-path="url(#{NS}-clip)"><use href="#{NS}-site"/>{dyn(block)}</g>'
             f'<path class="frame" d="{kit.rect_sk(0, PLAN_Y, PW, PH, 0.4, 2.0)}"/></g>')
    # değer ve kazanç çubuğu
    o.append('<g class="vb"><g class="fade" style="--d:.6s">' + text(0, VAL_Y, num(BASE), "v0", num(BASE, True)) + "</g>"
             + dyn(f'<g class="{M.cls("show", t1 + 0.1, 0.3)}">' + f'<text class="v0" x="2.9em" y="{f(VAL_Y)}">→</text>'
                   + f'<text class="v1" x="3.6em" y="{f(VAL_Y)}" data-en="{num(v, True)}">{num(v)}</text></g>',
                   f'<rect class="bar {M.cls("growx", t1 + 0.2, GROW[k])}" x="0" y="{f(BAR_Y)}" width="{f((v - BASE) * PER)}" height="{BAR_H}"/>')
             + f'<use href="#{NS}-cuts"/></g>')
    o.append("</g>")
    return o


def finding():
    return ['<g class="fin">' + dyn(f'<g class="{M.cls("show", T_FIN, 0.5)}">'
            + text(W / 2, H - 16, "döndürme, taşımadan 29 kat daha etkili", "fn", "rotating is 29 times more effective than moving", ' text-anchor="middle"')
            + "</g>") + "</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    cx, cy = X(site.CENTROID[0]), Y(site.CENTROID[1])
    start = pose(0, (0, 0))
    lit0 = pc(tint(BASE))
    rules, keys = [], []
    for k, (v, _tr, _en, rot, shift) in enumerate(SCEN):
        t0, t1 = MOVES[k]
        end = pose(rot, shift)
        keys.append(kf(f"b{k}", f"0%,{p(t0)}%{{transform:{start};animation-timing-function:{EASE}}}",
                       f"{p(t1)}%,{R0}%{{transform:{end}}}", f"{R1}%,100%{{transform:{start}}}"))
        rules.append(f".{NS} .b{k}{{transform:{end};animation:{NS}-b{k} {loop}}}")
        keys.append(kf(f"l{k}", f"0%,{p(t1 - 0.3)}%{{fill-opacity:{lit0}}}", f"{p(t1)}%,{R0}%{{fill-opacity:{pc(tint(v))}}}",
                       f"{R1}%,100%{{fill-opacity:{lit0}}}"))
        rules.append(f".{NS} .l{k}{{fill-opacity:{pc(tint(v))};animation:{NS}-l{k} {loop}}}")
        if rot:
            keys.append(kf(f"f{k}", f"0%,{p(t0)}%{{opacity:1}}", f"{p(t0 + 0.3)}%,{p(t1 - 0.3)}%{{opacity:.25}}", f"{p(t1)}%,100%{{opacity:1}}"))
            rules.append(f".{NS} .f{k}{{animation:{NS}-f{k} {loop}}}")
    cols = "".join(f".{NS} .s{k}{{transform:translate({x}px,0)}}" for k, x in enumerate(COLS))
    rows = "".join(f".{NS} .s{k}{{transform:translate({M_X}px,{k * M_ROW - PLAN_Y + 12}px)}}" for k in range(len(SCEN)))
    m_fin_y = len(SCEN) * M_ROW + 12 + 22                 # dar ekranda cümlenin taban çizgisi
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
{cols}
.{NS}-poche{{fill:var(--ink);fill-opacity:.1}}
.{NS}-nl{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round}}
.{NS}-ridge{{fill:none;stroke:var(--ink3);stroke-width:.8;stroke-linecap:round}}
.{NS}-was{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-dasharray:4 3}}
.{NS}-cut{{fill:none;stroke:var(--paper);stroke-width:1}}
.{NS} .frame{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .blk{{transform-origin:{pc(cx)}px {pc(cy)}px}}
.{NS} .bpaper{{fill:var(--paper)}}
.{NS} .bwash{{fill:var(--hot);fill-opacity:.1}}
.{NS} .bline{{fill:none;stroke:var(--hot);stroke-width:2.1;stroke-linejoin:round}}
.{NS} .salon{{fill:var(--hot)}}
.{NS} .salonl{{fill:none;stroke:var(--hot);stroke-width:.9}}
.{NS} .bar{{fill:var(--hot)}}
.{NS} .nt{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .v0{{font-size:15px;fill:var(--ink3)}}
.{NS} .v1{{font-size:17px;font-weight:600;fill:var(--hot)}}
.{NS} .fn{{font-size:15px;font-weight:600;fill:var(--ink)}}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .nt{{font-size:17px}}.{NS} .v0{{font-size:17.5px}}.{NS} .v1{{font-size:20px}}.{NS} .fn{{font-size:17.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({M_SCALE})}}{rows}.{NS} .nm{{transform:translate({pc(M_TX)}px,{pc(PLAN_Y + PH / 2 - 58)}px)}}.{NS} .vb{{transform:translate({pc(M_TX)}px,{pc(PLAN_Y + PH / 2 - VAL_Y + 2)}px)}}.{NS} .fin{{transform:translate({pc(M_W / 2 - W / 2)}px,{pc(m_fin_y - (H - 16))}px)}}.{NS}-nl{{stroke-width:1.6}}.{NS}-ridge{{stroke-width:1.1}}.{NS}-was{{stroke-width:1.4}}.{NS} .frame{{stroke-width:1.5}}.{NS} .bline{{stroke-width:2.5}}.{NS} .nt{{font-size:18px}}.{NS} .v0{{font-size:18px}}.{NS} .v1{{font-size:21px}}.{NS} .fn{{font-size:17.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = []
    for k in range(len(SCEN)):
        body += scenario(k)
    body += finding()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs(), '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert [s[0] for s in SCEN] == [59.8, 62.6, 66.5] and BASE == 59.7                       # sayfadaki tablo
    gains = [round((s[0] - BASE) * 10) for s in SCEN]
    assert gains == [1, 29, 68]                                                              # hücre sayıları; 29 = sayfadaki "29 kat"
    assert gains[-1] * CELL <= PW and COLS[-1] + PW <= W - COLS[0] + 1                      # en uzun çubuk vaziyetin eninde
    cx, cy = site.CENTROID
    reach = max(math.hypot(x - cx, y - cy) for x, y in site.BLOCK)
    for *_, shift in SCEN:                                                                   # blok dönerken pencerenin içinde kalır
        assert CROP[0] < cx + shift[0] - reach and cx + shift[0] + reach < CROP[0] + CROP[2]
        assert CROP[1] < cy + shift[1] - reach and cy + shift[1] + reach < CROP[1] + CROP[3]
    assert M_X + M_TX + gains[-1] * CELL <= M_W                                              # dar ekranda çubuk sığar
    assert MOVES[-1][1] + GROW[-1] < T_FIN and T_FIN + 2 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-scenarios.svg"), build())
