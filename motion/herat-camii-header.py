# -*- coding: utf-8 -*-
"""Herat Camii başlık animasyonunun üreteci.

Cephe kendini malzeme malzeme kurar. Solda giriş cephesi, sağında (köşeden
açılmış olarak) minareli yan cephe durur. İkisi tek uzun duvar gibi okunmasın
diye arada bir açıklık bırakılır: her görünüşün kendi duvar çizgisi, köşe
dikmesi ve zemin çizgisi vardır; açıklığın ortasındaki kesikli eksen köşenin
yerini, üstündeki küçük ok dönüş yönünü gösterir. Aynı minare iki görünüşte de
vardır (önde arkadan, yanda önden):

  1. Beyaz sıvalı kütlenin çizgisi çekilir.
  2. Köşelere ve panel kenarlarına ahşap dikmeler konur.
  3. Kırmızı tuğla sıra sıra yükselir: önde giriş çerçevesi ve pencere üstleri,
     yanda ritmik tuğla paneller.
  4. Ahşap kapı ve pencereler yerine oturur.
  5. Minare yükselir, hat bandı belirir; sonunda pencereler içeriden aydınlanır
     (sayfadaki akşam görseli).

Ölçülerin kaynağı:
  - Giriş cephesi, cepheye dik bakan giriş görselinden (herat-camii-1) okundu:
    duvar, tuğla çerçeve, kapı, basamaklar, pencereler, arkadaki minare.
  - Yan cephenin panel dizisi kuşbakışı görselden (herat-camii-4) sayıldı: beyaz,
    tuğla + pencere, minare, sonra üç kez beyaz / tuğla + pencere. Panel
    genişlikleri akşam görselindeki (herat-camii-3) öbür yan cepheden, perspektif
    düzeltilerek ölçüldü; tuğla panel ön cephedeki pencere paneliyle aynı ende.
    Yan cephenin boyu bu orandan çıkar (ön cepheden biraz uzun).

Varsayım: yan cephedeki pencereler ön cephedekilerle aynı ölçüde çizildi.
Minaredeki hat yazısı bilerek yazılmadı; yeri soyut bir madalyon ve bantla
gösterilir. Sayfada sayı olmadığı için çizimde de sayı yok.

Dar ekranda şerit önce giriş cephesini gösterir (köşe ekseni sağ kenarda),
yan cephe kurulurken sağa kayar (eksen sol kenara geçer), sonunda giriş
cephesine döner. Çizim dar ekranda biraz yukarı alınır: lejant 11 px'e
büyüdü, alt kenarda yer kalsın.

Kullanım:  python motion/herat-camii-header.py     -> motion/herat-camii-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(2024)
NS = "mhc"

# ------------------------------------------------------------------ giriş görselinden okunan ölçüler (piksel)
GROUND, WALL_TOP = 672, 448
WALL = (278, 965)
PORTAL = (492, 748, 416)                             # tuğla çerçeve: sol, sağ, üst
OPENING = (532, 710, 488)                            # çerçevenin boşluğu: sol, sağ, üst
WINGS = ((428, 492), (748, 810), 650)                # çerçevenin tabandaki tuğla kanatları, üst kotu
DOOR = (578, 666, 508, 642)
STEPS = [(532, 710, 645), (525, 714, 657), (518, 718, 668)]
WINDOWS = [(368, 433), (810, 875)]                   # pencere panelleri (tuğla üst + pencere)
WIN_Y = (500, 600)
MINARET_F = (860, 897, 335, 262)                     # ön cephede arkada görünen minare: sol, sağ, tuğlanın üstü, tepe

# ------------------------------------------------------------------ yan cephe (panel genişlikleri, cephe boyunun oranı)
SIDE = [("w", 0.176), ("b", 0.087), ("m", 0.110), ("b", 0.087), ("w", 0.090), ("b", 0.087), ("w", 0.090), ("b", 0.087), ("w", 0.186)]
SIDE_PER_PANEL = 65 / 0.087                          # tuğla panel ön cephedeki pencere paneliyle (65 px) aynı ende

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
SC = 0.76
SIDE_LEN = SIDE_PER_PANEL * SC                       # yan cephenin çizimdeki boyu
FRONT_LEN = (WALL[1] - WALL[0]) * SC
GAP = 60                                             # iki görünüşün arası: köşe burada açılıyor
GROUND_OVER, GROUND_IN = 10, 6                       # zemin çizgisinin duvardan taşması: dış uçta, köşe açıklığında
OX = (W - FRONT_LEN - GAP - SIDE_LEN) / 2 - WALL[0] * SC
OY = 372 - SC * GROUND
# dar ekran: çerçeve 3:2, görünen en 630 birim; kök kayar, çizim biraz yukarı alınır
MOB_W = H * 3 / 2
MOB_FRONT, MOB_SIDE = 319, -273                      # kökün kayması: giriş cephesi, yan cephe
MOB_LIFT = 26
FS, FS_MID, FS_M = 13.5, 17, 20                      # lejant yazısı: geniş, ara (901-1100), dar (telefon ve 769-900)
LEG, LEG_MID, LEG_M = 150, 174, 195                  # lejant adımı (yazı boyuna göre)


def X(px):
    return OX + SC * px


def Y(py):
    return OY + SC * py


def mob_view(pan):
    """Dar ekranda kök `pan` kadar kaydığında görünen aralık (birim)."""
    return W / 2 - MOB_W / 2 - pan, W / 2 + MOB_W / 2 - pan


SX0 = X(WALL[1]) + GAP                               # yan cephenin başladığı köşe
XA = X(WALL[1]) + GAP / 2                            # köşe ekseni: iki görünüşün tam arası
TURN_R = 12                                          # eksenin üstündeki dönüş okunun yarı genişliği
Y_TOP, Y_GROUND = Y(WALL_TOP), Y(GROUND)
Y_MIN = Y(MINARET_F[3]) - 6                          # minarenin tepesi (basamaklı taç dahil)

# ------------------------------------------------------------------ zamanlama (sn)
T = 18.0
D0 = 1.6
T_F_OUT, T_F_FIN, T_F_BRICK, T_F_WOOD = 0.3, 1.4, 1.7, 3.9          # ön cephe: sıva, dikme, tuğla, ahşap
T_CORNER = 5.3                                                      # köşe ekseni ve dönüş oku
T_S_OUT, T_S_FIN, T_S_BRICK, T_S_WOOD = 6.4, 7.3, 7.6, 9.3          # yan cephe
T_MIN, T_HAT, T_GLOW = 10.2, 11.4, 13.4
T_PAN = (5.9, 7.3, 12.2, 13.3)                       # sağa kay, bekle, sola dön
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 16.4, 16.8, 16.9, 17.2, 17.6

A = kit.Moves(NS, T, T_RESET)
p = A.p


# ------------------------------------------------------------------ malzemeler
def brick(x0, y0, x1, y1, t0, dt=0.22, band=26.0):
    """Tuğla yüzey (çizim birimi): alttan üste şerit şerit belirir; her şerit leke + sıra çizgileri."""
    o, y, k = [], y1, 0
    while y > y0 + 0.5:
        top = max(y0, y - band)
        lines = ""
        c = y - 5.2
        while c > top + 1:
            lines += f"M{f(kit.jit(x0, 0.4))} {f(c)}H{f(kit.jit(x1, 0.4))}"
            off = 0 if int(c / 5.2) % 2 else 6.5
            v = x0 + 6 + off
            while v < x1 - 2:
                lines += f"M{f(v)} {f(c)}v5.2"
                v += 13
            c -= 5.2
        o.append(f'<g class="{A.cls("show", t0 + k * dt, 0.3)}"><path class="bw" d="M{f(x0)} {f(top)}H{f(x1)}V{f(y)}H{f(x0)}Z"/>'
                 f'<path class="bl" d="{lines}"/><path class="bo" d="M{f(x0)} {f(top)}V{f(y)}M{f(x1)} {f(top)}V{f(y)}"/></g>')
        y, k = top, k + 1
    return "".join(o), t0 + k * dt


def window(x0, x1, y0, y1):
    """Ahşap pencere: kasa, orta kayıt, üst kayıt; camın arkası sonradan aydınlanır."""
    xm, yt = (x0 + x1) / 2, y0 + (y1 - y0) * 0.28
    frame = kit.rect_sk(x0, y0, x1 - x0, y1 - y0, 0.3, 1.0) + seg(xm, y0, xm, y1, 0.3) + seg(x0, yt, x1, yt, 0.3)
    glow = f'<path class="glow {A.cls("show", T_GLOW, 0.6)}" d="M{f(x0 + 1.5)} {f(y0 + 1.5)}H{f(x1 - 1.5)}V{f(y1 - 1.5)}H{f(x0 + 1.5)}Z"/>'
    return frame, glow


def fin(x, y0=None):
    """Ahşap dikme: duvar boyunca ince koyu şerit."""
    return kit.quad(x, ((y0 or Y_TOP) + Y_GROUND) / 2, 4.2, Y_GROUND - (y0 or Y_TOP) + 4, 0.3)


def person(x, feet, h=58):
    top = feet - h
    return (kit.circ(x, top + 5, 3.4) + seg(x, top + 10, x, feet - 25, 0.3) + seg(x, feet - 25, x - 5, feet, 0.3)
            + seg(x, feet - 25, x + 5, feet, 0.3) + seg(x - 6, top + 26, x, top + 14, 0.3) + seg(x, top + 14, x + 6, top + 26, 0.3))


# ------------------------------------------------------------------ ön cephe
def front():
    o = []
    x0, x1 = X(WALL[0]), X(WALL[1])
    px0, px1, py = X(PORTAL[0]), X(PORTAL[1]), Y(PORTAL[2])
    ox0, ox1, oy = X(OPENING[0]), X(OPENING[1]), Y(OPENING[2])
    # 1. beyaz sıvalı kütle
    outline = (seg(x0, Y_GROUND, x0, Y_TOP, 0.4, 2) + seg(x0, Y_TOP, px0, Y_TOP, 0.4, 2, 0.5) + seg(px1, Y_TOP, x1, Y_TOP, 0.4, 2, 0.5)
               + seg(x1, Y_TOP, x1, Y_GROUND, 0.4, 2))
    o.append(f'<path class="ink {A.cls("draw", T_F_OUT, 1.0)}" pathLength="1" d="{outline}"/>')
    # 2. köşelerde ahşap dikmeler
    o.append(f'<path class="solid {A.cls("show", T_F_FIN, 0.4)}" d="{fin(x0 - 3)}{fin(x1 + 3)}"/>')
    # 3. tuğla: giriş çerçevesinin iki ayağı ve kanatları, sonra lento, sonra pencere üstleri
    legs, t_leg = "", T_F_BRICK
    for a, b in ((px0, ox0), (ox1, px1)):
        part, t_leg = brick(a, oy, b, Y_GROUND, T_F_BRICK)
        legs += part
    wy = Y(WINGS[2])
    for a, b in WINGS[:2]:
        legs += brick(X(a), wy, X(b), Y_GROUND, T_F_BRICK)[0]
    lintel, t_lin = brick(px0, py, px1, oy, t_leg)
    frame = (seg(px0, Y_GROUND, px0, py, 0.3, 1.5) + seg(px0, py, px1, py, 0.3, 1.5, 0.4) + seg(px1, py, px1, Y_GROUND, 0.3, 1.5)
             + seg(ox0, Y_GROUND, ox0, oy, 0.3, 1) + seg(ox0, oy, ox1, oy, 0.3, 1, 0.3) + seg(ox1, oy, ox1, Y_GROUND, 0.3, 1))
    o.append(legs + lintel + f'<path class="bk {A.cls("show", t_lin, 0.4)}" d="{frame}"/>')
    wy0, wy1 = Y(WIN_Y[0]), Y(WIN_Y[1])
    wood, glows = "", ""
    for a, b in WINDOWS:
        o.append(brick(X(a), Y_TOP, X(b), wy0 - 1.5, t_lin - 0.3)[0])
        fr, gl = window(X(a) + 1.5, X(b) - 1.5, wy0, wy1)
        wood += fr
        glows += gl
    # 4. ahşap: kapı, pencereler; basamaklar
    dx0, dx1, dy0, dy1 = X(DOOR[0]), X(DOOR[1]), Y(DOOR[2]), Y(DOOR[3])
    door = kit.rect_sk(dx0, dy0, dx1 - dx0, dy1 - dy0, 0.3, 1.2) + "".join(seg(dx0 + (dx1 - dx0) * k / 5, dy0 + 2, dx0 + (dx1 - dx0) * k / 5, dy1 - 1, 0.3) for k in range(1, 5))
    door += f"M{f(dx0 + 9)} {f((dy0 + dy1) / 2 - 5)}v10"
    steps = "".join(seg(X(a), Y(y), X(b), Y(y), 0.3, 1, 0.3) for a, b, y in STEPS)
    o.append(glows)
    o.append(f'<path class="wd {A.cls("show", T_F_WOOD, 0.5)}" d="{wood}"/>')
    o.append(f'<path class="wd {A.cls("drop", T_F_WOOD + 0.4, 0.5)}" d="{door}"/>')
    o.append(f'<path class="fur {A.cls("show", T_F_WOOD + 0.7, 0.4)}" d="{steps}"/>')
    o.append(f'<path class="fur p {A.cls("show", T_F_WOOD + 1.1, 0.4)}" d="{person(X(450), Y_GROUND)}"/>')
    # 5. arkada görünen minare (yan duvardaki minarenin ön cepheden görünen kısmı)
    mx0, mx1, mb, mt = X(MINARET_F[0]), X(MINARET_F[1]), Y(MINARET_F[2]), Y(MINARET_F[3])
    shaft = (seg(mx0, Y_TOP, mx0, mt, 0.3, 1) + seg(mx1, Y_TOP, mx1, mt, 0.3, 1)
             + seg(mx0, mt, mx0 + 5, mt, 0.3) + seg(mx0 + 5, mt, mx0 + 5, mt - 6, 0.3) + seg(mx0 + 5, mt - 6, mx1 - 5, mt - 6, 0.3)
             + seg(mx1 - 5, mt - 6, mx1 - 5, mt, 0.3) + seg(mx1 - 5, mt, mx1, mt, 0.3))
    o.append(f'<g class="{A.cls("grow", T_MIN, 0.9)}">{brick(mx0, mb, mx1, Y_TOP, T_MIN + 0.2, 0.12)[0]}'
             f'<path class="ink" d="{shaft}"/><path class="solid" d="{kit.quad(mx0 - 3, (Y_TOP + mb) / 2 - 8, 4.2, Y_TOP - mb + 16, 0.3)}"/></g>')
    return o


# ------------------------------------------------------------------ yan cephe
def side():
    o = []
    x = SX0
    edges = []
    for kind, frac in SIDE:
        edges.append((kind, x, x + frac * SIDE_LEN))
        x += frac * SIDE_LEN
    end = x
    mina = next(e for e in edges if e[0] == "m")
    # 1. beyaz sıvalı kütle: kendi köşe çizgisiyle başlar, üst çizgi minarede kesilir
    outline = (seg(SX0, Y_GROUND, SX0, Y_TOP, 0.4, 2) + seg(SX0, Y_TOP, mina[1], Y_TOP, 0.4, 2, 0.5)
               + seg(mina[2], Y_TOP, end, Y_TOP, 0.4, 2, 0.6) + seg(end, Y_TOP, end, Y_GROUND, 0.4, 2))
    o.append(f'<path class="ink {A.cls("draw", T_S_OUT, 1.0)}" pathLength="1" d="{outline}"/>')
    # 2. iki köşede ve panel kenarlarında ahşap dikmeler
    fins = fin(SX0 - 3) + fin(end + 3) + "".join(fin(a) + fin(b) for kind, a, b in edges if kind == "b")
    o.append(f'<path class="solid {A.cls("show", T_S_FIN, 0.4)}" d="{fins}"/>')
    # 3. tuğla paneller soldan sağa, her biri alttan üste; 4. ahşap pencereler
    wy0, wy1 = Y(WIN_Y[0]), Y(WIN_Y[1])
    wood, glows, k = "", "", 0
    for kind, a, b in edges:
        if kind != "b":
            continue
        t0 = T_S_BRICK + k * 0.3
        o.append(brick(a + 2.4, wy1 + 1.5, b - 2.4, Y_GROUND, t0)[0] + brick(a + 2.4, Y_TOP, b - 2.4, wy0 - 1.5, t0 + 0.5)[0])
        fr, gl = window(a + 3.6, b - 3.6, wy0, wy1)
        wood += fr
        glows += gl
        k += 1
    o.append(glows)
    o.append(f'<path class="wd {A.cls("show", T_S_WOOD, 0.5)}" d="{wood}"/>')
    # 5. minare: duvarın içinden yükselen beyaz levha, basamaklı taç, hat bandı
    a, b = mina[1], mina[2]
    top, w = Y_MIN + 27, b - a
    crown = f"M{f(a)} {f(Y_GROUND)}V{f(top)}"
    for k in range(3):                                 # basamaklı taç
        crown += f"h{f(w * 0.13)}v-9"
    crown += f"h{f(w * 0.22)}"
    for k in range(3):
        crown += f"v9h{f(w * 0.13)}"
    crown += f"V{f(Y_GROUND)}"
    xm = (a + b) / 2
    medal = f"M{f(xm)} {f(top + 16)}q11 14 0 34q-11 -20 0 -34Z"
    band = f"M{f(xm - 17)} {f(top + 60)}h34v8h-34Z"
    o.append(f'<g class="{A.cls("grow", T_MIN, 1.0)}"><path class="cover" d="{crown}Z"/><path class="ink" d="{crown}"/></g>')
    o.append(f'<path class="hat {A.cls("show", T_HAT, 0.6)}" d="{medal}{band}"/>')
    return o


def corner():
    """Köşe: iki görünüş aynı yapının komşu iki yüzüdür. Kesikli eksen köşenin yerini, ok dönüş yönünü gösterir."""
    y0, y1 = Y_TOP - 30, Y_GROUND + GROUND_OVER
    r = TURN_R
    tip = (XA + r, y0 + 4)
    arc = f"M{f(XA - r)} {f(y0 + 4)}Q{f(XA)} {f(y0 - 14)} {f(tip[0])} {f(tip[1])}"
    back = math.atan2(-18, -r)                         # okun ucunda yayın geliş yönünün tersi
    head = "".join(f"M{f(tip[0] + 6.5 * math.cos(back + s))} {f(tip[1] + 6.5 * math.sin(back + s))}L{f(tip[0])} {f(tip[1])}"
                   for s in (-0.5, 0.5))
    return [f'<path class="ax {A.cls("show", T_CORNER, 0.4)}" d="M{f(XA)} {f(y0)}V{f(y1)}"/>',
            f'<path class="tn {A.cls("draw", T_CORNER + 0.15, 0.4)}" pathLength="1" d="{arc}"/>',
            f'<path class="tn {A.cls("show", T_CORNER + 0.45, 0.2)}" d="{head}"/>']


def legend():
    """Üç malzeme: sayfadaki malzeme paleti. Öğeler CSS ile yan yana dizilir; adım yazı boyuna göre değişir."""
    x, y = X(WALL[0]), 402
    items = [(T_F_OUT + 0.6, "sw", "beyaz sıva", "white plaster"), (T_F_BRICK + 0.2, "bw sw", "kırmızı tuğla", "red brick"),
             (T_F_WOOD + 0.2, "solid", "ahşap", "wood")]
    return [f'<g class="lg{i}"><g class="{A.cls("show", t, 0.5)}"><rect class="{cls} sq" x="{f(x)}" y="{y - 9}" width="11" height="10"/>'
            + text(x + 17, y, tr, "cap", en) + "</g></g>" for i, (t, cls, tr, en) in enumerate(items)]


def ground():
    """Her görünüşün kendi zemin çizgisi ve taraması; köşe açıklığında zemin kesilir."""
    o, hatch = [], ""
    for k, (a, b) in enumerate(((X(WALL[0]) - GROUND_OVER, X(WALL[1]) + GROUND_IN), (SX0 - GROUND_IN, SX0 + SIDE_LEN + GROUND_OVER))):
        o.append(draw_path("ink", seg(a, Y_GROUND, b, Y_GROUND, 0.4, 0, 0.6), 0.1 + k * 0.25, 0.9))
        n = int((b - a - 11) // 32)                    # tarama çizgileri (sola yatık, 7 birim) parçanın içinde, iki uçtan eşit boşlukla
        first = a + 9 + (b - a - 11 - n * 32) / 2
        hatch += "".join(f"M{f(first + i * 32)} {f(Y_GROUND + 4)}l-7 9" for i in range(n + 1))
    o.append(f'<path class="ink h fade" d="{hatch}" style="--d:.6s"/>')
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    a, b, c, d = T_PAN
    ease = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
    at_front, at_side = (f"transform:translate({pan}px,-{MOB_LIFT}px)" for pan in (MOB_FRONT, MOB_SIDE))

    def steps(step):
        return f".{NS} .lg1{{transform:translateX({step}px)}}.{NS} .lg2{{transform:translateX({2 * step}px)}}"

    big = f".{NS} .sq{{transform:scale(1.4)}}"         # yazı büyüyünce malzeme karesi de büyür
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .bw{{fill:var(--hot);fill-opacity:.17;stroke:none}}
.{NS} .bl{{fill:none;stroke:var(--hot);stroke-width:.8;stroke-opacity:.75}}
.{NS} .bo{{fill:none;stroke:var(--hot);stroke-width:1.2}}
.{NS} .bk{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round}}
.{NS} .wd{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .fur.p{{stroke:var(--ink);stroke-width:1.5}}
.{NS} .glow{{fill:var(--hot);fill-opacity:.42}}
.{NS} .hat{{fill:var(--hot);fill-opacity:.3;stroke:var(--hot);stroke-width:1.2}}
.{NS} .sw{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.1}}
.{NS} .bw.sw{{fill:var(--hot);fill-opacity:.3;stroke:var(--hot)}}
.{NS} .sq{{transform-box:fill-box;transform-origin:100% 100%}}
.{NS} .cap{{font-size:{pc(FS)}px;fill:var(--ink3)}}
{steps(LEG)}
.{NS} .ax{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:9 3.5 1.5 3.5}}
.{NS} .tn{{fill:none;stroke:var(--ink3);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-pan{{0%,{p(a)}%{{{at_front};{ease}}}{p(b)}%,{p(c)}%{{{at_side};{ease}}}{p(d)}%,100%{{{at_front}}}}}
{A.css()}
@media (min-width:901px) and (max-width:1100px){{.{NS} .cap{{font-size:{pc(FS_MID)}px}}{steps(LEG_MID)}}}
@media (min-width:769px) and (max-width:900px){{.{NS} .cap{{font-size:{pc(FS_M)}px}}{steps(LEG_M)}{big}}}
@media (max-width:768px){{.{NS} .root{{{at_front};animation:{NS}-pan {loop}}}{kit.base_css_mobile(NS)}.{NS} .bl{{stroke-width:1.1}}.{NS} .bo{{stroke-width:1.7}}.{NS} .bk{{stroke-width:2.3}}.{NS} .wd{{stroke-width:2}}.{NS} .ax{{stroke-width:1.5}}.{NS} .tn{{stroke-width:1.7}}{steps(LEG_M)}{big}{kit.phone_fonts(NS, {"cap": FS_M}, MOB_W)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = ground() + [dyn(*front(), *corner(), *side(), *legend())]
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check():
    assert abs(sum(fr for _, fr in SIDE) - 1.0) < 1e-9
    assert [k for k, _ in SIDE] == ["w", "b", "m", "b", "w", "b", "w", "b", "w"]        # kuşbakışı görseldeki sıra
    assert 20 < X(WALL[0]) and SX0 + SIDE_LEN < W - 20 and Y_MIN > 20
    assert PORTAL[2] < WALL_TOP and OPENING[0] > PORTAL[0] and OPENING[1] < PORTAL[1]   # çerçeve duvardan yüksek
    assert DOOR[0] > OPENING[0] and DOOR[1] < OPENING[1] and DOOR[3] <= STEPS[0][2]     # kapı boşluğun içinde, basamağın üstünde
    # iki görünüş ayrı okunur: arada açıklık, eksen tam ortada, zemin çizgileri eksene değmez
    x1, end = X(WALL[1]), SX0 + SIDE_LEN
    assert GAP >= 48 and abs(SX0 - x1 - GAP) < 1e-9 and abs(XA - (x1 + SX0) / 2) < 1e-9
    assert x1 + GROUND_IN + 12 < XA < SX0 - GROUND_IN - 12
    assert abs((X(WALL[0]) - GROUND_OVER) - (W - end - GROUND_OVER)) < 1e-6 and X(WALL[0]) - GROUND_OVER > 10   # iki yan eşit boşluk
    # dar ekran: önce giriş cephesi + köşe ekseni (yan cephe görünmez), sonra köşe ekseni + yan cephe (giriş cephesi görünmez)
    fa, fb = mob_view(MOB_FRONT)
    sa, sb = mob_view(MOB_SIDE)
    assert fa < X(WALL[0]) - GROUND_OVER - 12 and XA + TURN_R + 4 < fb < SX0 - GROUND_IN - 2
    assert x1 + GROUND_IN + 2 < sa < XA - TURN_R - 4 and end + GROUND_OVER + 2 < sb
    assert Y_MIN - MOB_LIFT > 12                                                        # yukarı alınınca minare kesilmez
    # dar ekranda çerçevenin sağ alt köşesi (32 px'lik kare) hep boş: denetim orayı durdur / oynat işaretinin köşesi sayıyor
    corner = 32 * MOB_W / kit.PHONE_FRAME
    assert Y_GROUND + 13 - MOB_LIFT < H - corner - 2                                    # zemin ve taraması köşenin üstünde kalır
    assert X(WALL[0]) + 2 * LEG_M + 17 + 5 * 0.6 * FS_M < fb - corner                   # lejant köşenin solunda biter
    # lejant: en uzun ad (13 harf) bir sonraki öğeye değmez; hepsi giriş cephesinin altına sığar
    for fs, step in ((FS, LEG), (FS_MID, LEG_MID), (FS_M, LEG_M)):
        assert 17 + 13 * 0.6 * fs + 14 <= step and 2 * step + 17 + 5 * 0.6 * fs < FRONT_LEN
    assert T_F_WOOD + 1.3 < T_CORNER and T_CORNER + 0.5 <= T_PAN[0] <= T_S_OUT          # köşe, giriş cephesi bitince ve kaymadan önce belirir
    assert T_F_WOOD + 1.5 < T_PAN[0] and T_PAN[1] <= T_S_FIN and T_GLOW >= T_PAN[3] and T_GLOW + 2 < T_DIP0
    assert T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18             # döngü 12-18 sn


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "herat-camii-header.svg"), build())
