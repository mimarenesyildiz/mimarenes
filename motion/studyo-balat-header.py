# -*- coding: utf-8 -*-
"""Stüdyo Balat başlık animasyonunun üreteci.

Sayfadaki kesit çiziminin (studyo-balat-16) eskizi: önce mevcut hangar kabuğu
durur (zemin, duvarlar, ışıklıklı çatı, çatı çeliği). Sonra müdahale soldan
sağa kurulur:

  1. Çelik kolonlar yükselir, asma kat döşemesi boydan boya çekilir.
  2. Asma katın üstüne cam ofis kutuları oturur; iki çelik merdiven çizilir.
  3. Zemin kat yerleşir: camlı bölme, çekirdek, çift yükseklikli sosyal alan
     ve çıtalı asma tavan.
  4. Zemin ve asma kat döşemeleri vurgu renginde iki şerit olarak belirir:
     başlığın tek iddiası, kullanılabilir alanın neredeyse iki katına çıkması.

Ölçüler kesit çiziminden okundu (birim: çizimin 1280 px genişliğindeki pikseli):
döşeme ve çatı kotları, ışıklıkların ve çatı düğümlerinin yeri, kutuların ve
merdivenlerin uçları. Çizim perspektif bir kesit olduğu için çatı çeliği
çizimde göründüğü gibi izlendi; ortografik bir yeniden kurgu değildir.

Sayfadan alınan sözler: hangar yaklaşık 1.200 m²; asma kat kullanılabilir alanı
neredeyse iki katına çıkarıyor (sayfada oran yok, yazı da oran vermez). İki
şeridin boyu kesitteki boylarıdır: zemin iki duvar arasında, asma kat döşemesi
kendi boyunda. Kalınlıkları eşittir; karşılaştırılan yalnız uzunluktur.

Varsayım: kolonların ikisi (çekirdeğin iki kenarı) çizimde duvarın içinde
kaldığı için görünmüyor; döşemenin taşınması için oraya kondu.

Dar ekranda şerit kesitin yarısını gösterir; görüntü kurulumu izleyerek kayar,
sonunda bütün kesiti görecek kadar uzaklaşır: iki döşeme şeridi ancak o zaman
bir arada, gerçek oranlarıyla görünür. Orada yazı kökün dışında durur ki
görüntüyle birlikte küçülmesin.

Kullanım:  python motion/studyo-balat-header.py     -> motion/studyo-balat-header.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(1200)
NS = "mbl"

# ------------------------------------------------------------------ kesitten okunan ölçüler (piksel)
GROUND, ROOF, ROOF_TOP = 497, 128, 119
WALLS = ((0, 12), (1268, 1280))
SKY = [(323, 370), (492, 537), (663, 702), (835, 872), (1000, 1043)]              # çatı ışıklıkları
STRUTS = [((570, 128), (590, 243)), ((787, 128), (752, 245)), ((947, 128), (912, 205)), ((1112, 128), (1068, 205))]
TIES = [((345, 148), (590, 236)), ((590, 236), (787, 128)), ((787, 128), (870, 232)), ((947, 128), (995, 205))]
LATTICE = ((268, 146), (357, 240))                   # sol bölümdeki kafes kiriş
BEAMS = [40 + 33 * k for k in range(7)]              # sol bölümün kirişli tavanı
SLITS = [(1108, 1118), (1140, 1150), (1175, 1185)]   # arka duvardaki dar pencereler (y: 342 – 428)
DECK_TOP, DECK_BOT, DECK_X = 362, 372, (12, 925)     # asma kat döşemesi
COLS = [268, 565, 840, 899]
BOX_TOP, BOX_SOFFIT = 245, 253                       # cam kutuların çatısı
PIERS = [355, 568, 753, 921]
MULLIONS = [(430,), (640, 700), (800, 860)]
DOOR = (458, 500, 292)
STAIR1 = ((362, 497), (586, 366))
STAIR2 = ((1090, 497), (928, 366))
CORE, CORE_DOOR = (565, 840, 396), (650, 688, 404)
PARTITION = [255, 290, 325, 360]
ROUND = (203, 428, 25)                               # zemin kattaki yuvarlak pencere
CANOPY = (873, 1215, 203, 212)                       # sosyal alanın çıtalı asma tavanı
FLOOR_X = (WALLS[0][1], WALLS[1][0])                 # zemin döşemesi: iki duvarın iç yüzü arası

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
SC = 0.89
OX, OY = 30.0, 372 - SC * GROUND
SLAB = SC * (DECK_BOT - DECK_TOP)                    # döşeme kalınlığı (birim); zemin şeridi de bu kalınlıkta
G_TOP = 372 + 1.4                                    # zemin döşemesi zemin çizgisinin hemen altında
G_BOT = G_TOP + SLAB
HATCH = (2.4, 6.0)                                   # toprak taraması: döşemenin altından başlar, bu kadar iner
CAP_Y = 412                                          # alt yazıların taban çizgisi
MOB_WIN = (285, 915)                                 # dar ekranda görünen pencere: 630 birim
MOB_PAN = 265
MOB_K = 0.54                                         # dar ekranda son kare: kesitin tamamı pencereye sığar
MOB_TX = 600 - MOB_K * (OX + SC * 640)               # kesit pencerenin ortasında
MOB_TY = 50
MOB_FL = 15                                          # dar ekranda şerit kalınlığı (birim): uzak görüntüde 4,5 px
NOTE_X, NOTE_Y, NOTE_DY = MOB_TX + MOB_K * OX, 318, 28   # dar ekran yazısı: minyatürün sol kenarında, iki satır
# yazı boyları (birim): masaüstü, 921-1100 px, 769-920 px; dar ekranda kökün dışındaki yazı
FONT = (13.4, 16, 19.2)
NOTE = 20
LABEL = ("asma katla kullanılabilir alan neredeyse iki katı", "the mezzanine nearly doubles the usable area")
LABEL_M = (("asma katla kullanılabilir alan", "the mezzanine nearly doubles"), ("neredeyse iki katı", "the usable area"))
HANGAR = ("hangar · 1.200 m²", "hangar · 1,200 m²")


def X(px):
    return OX + SC * px


def Y(py):
    return OY + SC * py


def ln(x1, y1, x2, y2, r=0.4, over=0.0, bow=0.5):
    return seg(X(x1), Y(y1), X(x2), Y(y2), r, over, bow)


def box_d(x0, y0, x1, y1):
    return f"M{f(X(x0))} {f(Y(y0))}H{f(X(x1))}V{f(Y(y1))}H{f(X(x0))}Z"


# ------------------------------------------------------------------ zamanlama (sn)
T = 14.0
D0 = 2.4
T_COL = [0.3, 1.2, 2.1, 2.5]
T_DECK = (0.8, 2.1)                                  # başlangıç, süre
T_LEFT, T_ST1, T_BOX, T_CORE, T_ST2, T_CAN, T_SOC = 2.6, 3.0, (3.3, 3.8, 4.3), 4.1, 4.8, 5.2, 5.5
T_BUILT = T_SOC + 0.8                                # kurulum biter
T_FLOOR = ((7.0, 0.9), (8.0, 0.8))                   # zemin şeridi, asma kat şeridi: başlangıç, süre
T_LABEL = 8.9
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.5, 12.9, 13.0, 13.3, 13.7
T_PAN = (1.0, 5.6)
T_ZOOM = (6.1, 6.9)                                  # dar ekranda görüntü bütün kesite uzaklaşır

A = kit.Moves(NS, T, T_RESET)
p = A.p


# ------------------------------------------------------------------ mevcut kabuk
def shell():
    o = [draw_path("ink", seg(X(-12), Y(GROUND), X(1292), Y(GROUND), 0.4, 0, 0.6), 0.1, 1.0)]
    # zemin döşemesi: zemin çizgisinin altında ince bir bant, altında toprak taraması
    o.append(draw_path("ink h", seg(X(FLOOR_X[0]), G_BOT + 0.8, X(FLOOR_X[1]), G_BOT + 0.8, 0.3, 0, 0.4), 0.4, 1.0))
    hatch = "".join(f"M{f(X(x))} {f(G_BOT + HATCH[0])}l-5 {f(HATCH[1])}" for x in range(22, FLOOR_X[1] - 4, 32))
    o.append(f'<path class="ink h fade" d="{hatch}" style="--d:.7s"/>')
    for k, (x0, x1) in enumerate(WALLS):               # kesilen duvarlar
        o.append(f'<path class="poche fade" d="{box_d(x0, ROOF_TOP, x1, GROUND)}" style="--d:.3s"/>')
        o.append(draw_path("ink", kit.rect_sk(X(x0), Y(ROOF_TOP), SC * (x1 - x0), SC * (GROUND - ROOF_TOP), 0.3, 1.5), 0.3 + k * 0.1, 0.8))
    # çatı: üst çizgi boydan boya, alt çizgi ışıklıklarda kesilir
    o.append(draw_path("ink", ln(0, ROOF_TOP, 1280, ROOF_TOP, 0.3, 2, 0.6), 0.4, 1.0))
    edges = [WALLS[0][1]] + [v for s in SKY for v in s] + [WALLS[1][0]]
    under = "".join(ln(edges[i], ROOF, edges[i + 1], ROOF, 0.3, 0, 0.3) for i in range(0, len(edges), 2))
    o.append(draw_path("ink", under, 0.5, 1.0))
    glass = "".join(f"M{f(X(a))} {f(Y(ROOF_TOP))}V{f(Y(ROOF))}M{f(X(b))} {f(Y(ROOF_TOP))}V{f(Y(ROOF))}M{f(X(a))} {f(Y(ROOF_TOP + 4.5))}H{f(X(b))}" for a, b in SKY)
    o.append(f'<path class="fur fade" d="{glass}" style="--d:.9s"/>')
    # çatı çeliği: çizimde göründüğü gibi
    d_strut = "".join(ln(*a, *b, 0.3, 0, 0.3) for a, b in STRUTS)
    d_tie = "".join(ln(*a, *b, 0.3, 0, 0.2) for a, b in TIES)
    (x1, y1), (x2, y2) = LATTICE
    lat = ln(x1 - 3, y1 + 4, x2 - 6, y2 + 2, 0.2, 0, 0.2) + ln(x1 + 6, y1, x2 + 3, y2 - 3, 0.2, 0, 0.2)
    n = 7
    for k in range(n):                                 # kafes kirişin çaprazları
        t0, t1 = k / n, (k + 0.5) / n
        lat += (f"M{f(X(x1 - 3 + (x2 - x1 - 3) * t0))} {f(Y(y1 + 4 + (y2 - y1 - 2) * t0))}"
                f"L{f(X(x1 + 6 + (x2 - x1 - 3) * t1))} {f(Y(y1 + (y2 - y1 - 3) * t1))}"
                f"L{f(X(x1 - 3 + (x2 - x1 - 3) * (k + 1) / n))} {f(Y(y1 + 4 + (y2 - y1 - 2) * (k + 1) / n))}")
    o.append(draw_path("strut", d_strut, 0.9, 0.7))
    o.append(draw_path("ink h", d_tie, 1.1, 0.9))
    o.append(f'<path class="fur fade" d="{lat}" style="--d:1.2s"/>')
    brackets = "".join(kit.quad(X(a[0]), Y(ROOF + 6), 7, 11, 0.3) for a, _ in STRUTS) + kit.quad(X(LATTICE[0][0]), Y(ROOF + 8), 7, 14, 0.3)
    beams = "".join(kit.quad(X(x), Y(ROOF + 6), 6, 10, 0.3) for x in BEAMS)
    o.append(f'<path class="solid fade" d="{brackets}{beams}" style="--d:1s"/>')
    slits = "".join(kit.rect_sk(X(a), Y(342), SC * (b - a), SC * 86, 0.3, 1) for a, b in SLITS)
    o.append(f'<path class="ink h fade" d="{slits}" style="--d:1.3s"/>')
    # hareket sarmalayıcıda, dar ekranda gizlenen yazı içinde durur (gizlenen öğenin kendi animasyonu olmasın)
    o.append('<g class="fade" style="--d:1.4s">' + text(X(FLOOR_X[0]), CAP_Y, HANGAR[0], "cap wide", HANGAR[1]) + "</g>")
    return o


# ------------------------------------------------------------------ müdahale
def stair(a, b, t, n=15):
    """Limon kirişi, basamaklar ve korkuluk; a alt uç, b üst uç."""
    (x1, y1), (x2, y2) = a, b
    run, rise = (x2 - x1) / n, (y2 - y1) / n
    steps = f"M{f(X(x1))} {f(Y(y1))}" + "".join(f"V{f(Y(y1 + rise * (k + 1)))}H{f(X(x1 + run * (k + 1)))}" for k in range(n))
    rail = ln(x1 + run, y1 - 40 + rise, x2, y2 - 40, 0.3, 0, 0.3)
    posts = "".join(f"M{f(X(x1 + run * k))} {f(Y(y1 + rise * k - 40 + rise))}V{f(Y(y1 + rise * k))}" for k in range(1, n + 1, 2))
    return (f'<path class="sr b {A.cls("draw", t, 0.8)}" pathLength="1" d="{ln(x1, y1 + 5, x2, y2 + 5, 0.3, 0, 0.3)}"/>'
            f'<path class="sr {A.cls("draw", t + 0.1, 0.8)}" pathLength="1" d="{steps}"/>'
            f'<path class="sr {A.cls("draw", t + 0.35, 0.6)}" pathLength="1" d="{rail}"/>'
            f'<path class="sr t {A.cls("show", t + 0.7, 0.3)}" d="{posts}"/>')


def table(x, y, w=34, chairs=(-1, 1)):
    """Masa ve sandalyeler (zemin kotu y)."""
    d = ln(x - w / 2, y - 24, x + w / 2, y - 24, 0.3, 1, 0.2) + ln(x - w / 2 + 4, y - 24, x - w / 2 + 4, y, 0.3) + ln(x + w / 2 - 4, y - 24, x + w / 2 - 4, y, 0.3)
    for side in chairs:
        cx = x + side * (w / 2 + 9)
        d += ln(cx, y - 14, cx + side * 8, y - 14, 0.3) + ln(cx + side * 8, y - 30, cx + side * 8, y, 0.3) + ln(cx, y - 14, cx, y, 0.3)
    return d


def person(x, feet, h=70):
    """Ölçek için basit insan figürü."""
    top = feet - h
    return (kit.circ(X(x), Y(top + 6), 3.6) + ln(x, top + 12, x, feet - 30, 0.3) + ln(x, feet - 30, x - 5, feet, 0.3)
            + ln(x, feet - 30, x + 5, feet, 0.3) + ln(x - 7, top + 30, x, top + 16, 0.3) + ln(x, top + 16, x + 7, top + 30, 0.3))


def mezzanine():
    o = []
    for x, t in zip(COLS, T_COL):                      # çelik kolonlar yerden yükselir
        o.append(f'<path class="st {A.cls("grow", t, 0.5)}" d="M{f(X(x))} {f(Y(GROUND))}V{f(Y(DECK_BOT))}"/>')
    t0, dur = T_DECK
    o.append(f'<path class="st {A.cls("draw", t0, dur)}" pathLength="1" d="{ln(DECK_X[0], DECK_BOT - 3, DECK_X[1], DECK_BOT - 3, 0.3, 0, 0.4)}"/>')
    o.append(f'<path class="gl {A.cls("draw", t0 + 0.1, dur)}" pathLength="1" d="{ln(DECK_X[0], DECK_TOP, DECK_X[1], DECK_TOP, 0.3, 0, 0.4)}"/>')
    o.append(f'<path class="top {A.cls("show", t0 + dur, 0.5)}" d="{kit.blob([(X(DECK_X[0]), Y(DECK_TOP) + 1), (X(470), Y(DECK_TOP)), (X(DECK_X[1]) + 3, Y(DECK_TOP) + 1), (X(DECK_X[1]) + 4, Y(DECK_BOT) + 3), (X(470), Y(DECK_BOT) + 4), (X(DECK_X[0]) + 1, Y(DECK_BOT) + 3)], 0.6, 1.3)}"/>')
    return o


def left_side():
    """Asma katın açık ofisi ve altındaki camlı bölme."""
    t = T_LEFT
    desks = table(95, DECK_TOP, 60) + table(205, DECK_TOP, 50, (1,))
    shelf = kit.rect_sk(X(285), Y(292), SC * 55, SC * 70, 0.3, 1) + "".join(ln(285, 292 + 23 * k, 340, 292 + 23 * k, 0.3) for k in (1, 2)) + ln(312, 292, 312, 362, 0.3)
    part = "".join(ln(x, DECK_BOT, x, GROUND, 0.3, 0, 0.2) for x in PARTITION) + ln(PARTITION[0], 420, PARTITION[-1], 420, 0.3, 0, 0.2)
    rx, ry, rr = ROUND
    window = kit.circ(X(rx), Y(ry), SC * rr) + ln(rx, ry - rr, rx, ry + rr, 0.3) + ln(rx - rr, ry, rx + rr, ry, 0.3)
    below = table(160, GROUND, 44)
    return [f'<path class="fur {A.cls("show", t, 0.5)}" d="{desks}{shelf}"/>',
            f'<path class="gl {A.cls("show", t + 0.2, 0.5)}" d="{part}"/>',
            f'<path class="fur {A.cls("show", t + 0.4, 0.5)}" d="{window}{below}"/>']


def boxes():
    o = []
    for i, t in enumerate(T_BOX):                      # cam ofis kutuları yukarıdan yerine oturur
        x0, x1 = PIERS[i], PIERS[i + 1]
        glass = kit.wash(X(x0), Y(BOX_SOFFIT), SC * (x1 - x0), SC * (DECK_TOP - BOX_SOFFIT))
        frame = (ln(x0 - 2, BOX_TOP, x1 + 2, BOX_TOP, 0.3, 1.5, 0.3) + ln(x0 - 2, BOX_SOFFIT, x1 + 2, BOX_SOFFIT, 0.3, 1.5, 0.3)
                 + ln(x0, BOX_TOP, x0, DECK_TOP, 0.3, 0, 0.2) + ln(x1, BOX_TOP, x1, DECK_TOP, 0.3, 0, 0.2))
        thin = "".join(ln(m, BOX_SOFFIT, m, DECK_TOP, 0.3, 0, 0.2) for m in MULLIONS[i])
        if i == 0:
            thin += kit.rect_sk(X(DOOR[0]), Y(DOOR[2]), SC * (DOOR[1] - DOOR[0]), SC * (DECK_TOP - DOOR[2]), 0.3, 0.8)
        inside = table((x0 + x1) / 2 + (30 if i == 0 else 0), DECK_TOP, 46)
        o.append(f'<g class="{A.cls("drop", t, 0.5)}">{glass}<path class="gl b" d="{frame}"/><path class="gl" d="{thin}"/>'
                 f'<path class="fur" d="{inside}"/></g>')
    return o


def ground_floor():
    c0, c1, ct = CORE
    core = kit.rect_sk(X(c0), Y(ct), SC * (c1 - c0), SC * (GROUND - ct), 0.3, 1.5) + kit.rect_sk(X(CORE_DOOR[0]), Y(CORE_DOOR[2]), SC * (CORE_DOOR[1] - CORE_DOOR[0]), SC * (GROUND - CORE_DOOR[2]), 0.3, 0.8)
    a, b, y0, y1 = CANOPY
    canopy = ln(a, y0, b, y0, 0.3, 1.5, 0.3) + ln(a, y1, b, y1, 0.3, 1.5, 0.3) + "".join(f"M{f(X(x))} {f(Y(y1))}v{f(SC * 9)}" for x in range(a + 8, b, 12))
    social = table(1125, GROUND, 38) + table(1215, GROUND, 30, (-1,)) + table(985, GROUND, 30, (-1,))
    people = person(150, DECK_TOP) + person(700, DECK_TOP) + person(1170, GROUND) + person(1012, 433)
    return [f'<path class="fur {A.cls("show", T_CORE, 0.5)}" d="{core}"/>',
            f'<path class="fur {A.cls("drop", T_CAN, 0.5)}" d="{canopy}"/>',
            f'<path class="fur {A.cls("show", T_SOC, 0.5)}" d="{social}"/>',
            f'<path class="fur p {A.cls("show", T_SOC + 0.3, 0.5)}" d="{people}"/>']


# ------------------------------------------------------------------ iddia: iki döşeme, iki şerit
def floors():
    """Kullanılabilir alan: önce zemin, sonra asma kat döşemesi vurgu renginde boydan boya çekilir."""
    (t0, d0), (t1, d1) = T_FLOOR
    yg, ym = (G_TOP + G_BOT) / 2, (Y(DECK_TOP) + Y(DECK_BOT)) / 2
    return [f'<path class="fl {A.cls("draw", t0, d0)}" pathLength="1" d="M{f(X(FLOOR_X[0]))} {f(yg)}H{f(X(FLOOR_X[1]))}"/>',
            f'<path class="fl {A.cls("draw", t1, d1)}" pathLength="1" d="M{f(X(DECK_X[0]))} {f(ym)}H{f(X(DECK_X[1]))}"/>',
            f'<g class="{A.cls("show", T_LABEL, 0.5)}">' + text(X(FLOOR_X[1]), CAP_Y, LABEL[0], "cap hot wide", LABEL[1], ' text-anchor="end"') + "</g>"]


def note():
    """Dar ekranın yazısı: kökün dışında durur, görüntü uzaklaşınca küçülmez."""
    rows = "".join(text(NOTE_X, NOTE_Y + k * NOTE_DY, tr, "note", en) for k, (tr, en) in enumerate(LABEL_M))
    return dyn(f'<g class="{A.cls("show", T_LABEL, 0.5)}">{rows}</g>')


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    ease = "cubic-bezier(.6,0,.3,1)"
    far = f"translate({pc(MOB_TX)}px,{MOB_TY}px) scale({MOB_K})"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .strut{{fill:none;stroke:var(--ink);stroke-width:2.6;stroke-linecap:round}}
.{NS} .st{{fill:none;stroke:var(--hot);stroke-width:3.2;stroke-linecap:round}}
.{NS} .gl{{fill:none;stroke:var(--hot);stroke-width:1.2;stroke-linecap:round}}
.{NS} .gl.b{{stroke-width:1.9}}
.{NS} .sr{{fill:none;stroke:var(--hot);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .sr.b{{stroke-width:2.4}}
.{NS} .sr.t{{stroke-width:1}}
.{NS} .fur.p{{stroke:var(--ink);stroke-width:1.5}}
.{NS} .fl{{fill:none;stroke:var(--hot);stroke-width:{pc(SLAB)};stroke-linecap:butt}}
.{NS} .cap{{font-size:{pc(FONT[0])}px;fill:var(--ink3)}}
.{NS} .cap.hot,.{NS} .note{{fill:var(--hot)}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-cam{{0%,{p(T_PAN[0])}%{{transform:translate({MOB_PAN}px,0px) scale(1)}}{p(T_PAN[1])}%,{p(T_ZOOM[0])}%{{transform:translate(-{MOB_PAN}px,0px) scale(1);animation-timing-function:{ease}}}{p(T_ZOOM[1])}%,{p(T_DIP0)}%{{transform:{far};animation-timing-function:{ease}}}{p(T_UP0)}%,100%{{transform:translate({MOB_PAN}px,0px) scale(1)}}}}
{A.css()}
@media (min-width:769px){{.{NS} .note{{display:none}}}}
@media (min-width:921px) and (max-width:1100px){{.{NS} .cap{{font-size:{pc(FONT[1])}px}}}}
@media (min-width:769px) and (max-width:920px){{.{NS} .cap{{font-size:{pc(FONT[2])}px}}}}
@media (max-width:768px){{.{NS} .root{{transform:{far};animation:{NS}-cam {loop}}}{kit.base_css_mobile(NS)}.{NS} .strut{{stroke-width:3.2}}.{NS} .st{{stroke-width:4}}.{NS} .gl{{stroke-width:1.7}}.{NS} .gl.b{{stroke-width:2.5}}.{NS} .sr{{stroke-width:1.8}}.{NS} .sr.b{{stroke-width:3}}.{NS} .sr.t{{stroke-width:1.4}}.{NS} .fl{{stroke-width:{pc(MOB_FL)}}}.{NS} .wide{{display:none}}{kit.phone_fonts(NS, {"note": NOTE}, MOB_WIN[1] - MOB_WIN[0])}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = shell()
    o.append(dyn(*mezzanine(), *left_side(), stair(*STAIR1, T_ST1), *boxes(), stair(*STAIR2, T_ST2), *ground_floor(), *floors()))
    over = note()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g>", over, "</svg>"])


def check():
    assert X(0) >= 20 and X(1280) <= W - 20 and Y(ROOF_TOP) > 20 and Y(GROUND) < H - 40
    assert all(DECK_X[0] <= c <= DECK_X[1] for c in COLS) and PIERS[0] > DECK_X[0] and PIERS[-1] <= DECK_X[1]
    assert all(a < b for a, b in SKY) and all(SKY[i][1] < SKY[i + 1][0] for i in range(len(SKY) - 1))
    # iki şerit: zemin iki duvar arasında, asma kat döşemesi kendi boyunda; ikincisi birincinin "neredeyse" tamamı değil, çoğu
    deck, floor = DECK_X[1] - DECK_X[0], FLOOR_X[1] - FLOOR_X[0]
    assert DECK_X[0] == FLOOR_X[0] and 0.6 < deck / floor < 1.0
    assert G_BOT + sum(HATCH) + 5 <= CAP_Y - FONT[2] * 0.76 and CAP_Y + FONT[2] * 0.25 < H      # en büyük yazı taramaya değmez
    # sıra: kurulum biter, zemin şeridi, asma kat şeridi, yazı, bekleme
    (t0, d0), (t1, d1) = T_FLOOR
    assert T_BUILT <= t0 and t0 + d0 <= t1 and t1 + d1 <= T_LABEL and T_LABEL + 0.5 + 2.5 <= T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T
    assert 12 <= T <= 18
    # yazı: masaüstünde en dar çerçevede (1101 px) ve iki ara dilimin başında 11 px'in altına inmez; iki alt yazı çakışmaz
    for k, vw in ((0, 1101), (1, 921), (2, 769)):
        assert FONT[k] * 0.9 * vw / W >= 10.95, (k, vw)
        for i in (0, 1):
            assert (len(HANGAR[i]) + len(LABEL[i])) * 0.62 * FONT[k] + 40 <= X(FLOOR_X[1]) - X(FLOOR_X[0]), (k, i)
    # dar ekran: uzak görüntüde kesitin tamamı ve yazı pencerenin içinde
    lo, hi = MOB_WIN
    assert T_PAN[1] <= T_ZOOM[0] < T_ZOOM[1] <= T_FLOOR[0][0]
    assert lo + 4 <= MOB_TX + MOB_K * X(0) and MOB_TX + MOB_K * X(1280) <= hi - 4 and MOB_TY + MOB_K * Y(ROOF_TOP) >= 24
    assert MOB_TY + MOB_K * (G_BOT + 12) + NOTE * 0.9 <= NOTE_Y and NOTE_Y + (len(LABEL_M) - 1) * NOTE_DY + NOTE * 0.3 <= H - 24
    assert all(NOTE_X + len(t) * 0.62 * NOTE <= hi - 6 for row in LABEL_M for t in row)
    for x, t in ((COLS[0], T_COL[0]), (COLS[-1], T_COL[-1]), (PIERS[1], T_BOX[0]), (PIERS[3], T_BOX[2]), (STAIR2[0][0], T_ST2)):
        # dar ekranda kurulan parça o anda görünen pencerede (kenarından en çok 40 birim taşabilir)
        k = min(1.0, max(0.0, (t - T_PAN[0]) / (T_PAN[1] - T_PAN[0])))
        shift = MOB_PAN - 2 * MOB_PAN * k
        assert 285 - 40 <= X(x) + shift <= 915 + 40, (x, round(X(x) + shift))


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "studyo-balat-header.svg"), build())
