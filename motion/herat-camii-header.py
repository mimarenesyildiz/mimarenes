# -*- coding: utf-8 -*-
"""Herat Camii başlık animasyonunun üreteci.

Cephe kendini malzeme malzeme kurar. Solda giriş cephesi, sağında (köşeden
açılmış olarak) minareli yan cephe durur:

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

Dar ekranda şerit önce giriş cephesini gösterir, yan cephe kurulurken sağa
kayar, sonunda giriş cephesine döner.

Kullanım:  python motion/herat-camii-header.py     -> motion/herat-camii-header.svg
"""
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
OX = (W - FRONT_LEN - SIDE_LEN) / 2 - WALL[0] * SC
OY = 372 - SC * GROUND
MOB_PAN = 249


def X(px):
    return OX + SC * px


def Y(py):
    return OY + SC * py


SX0 = X(WALL[1])                                     # yan cephenin başladığı köşe
Y_TOP, Y_GROUND = Y(WALL_TOP), Y(GROUND)
Y_MIN = Y(MINARET_F[3]) - 6                          # minarenin tepesi (basamaklı taç dahil)

# ------------------------------------------------------------------ zamanlama (sn)
T = 18.4
D0 = 1.6
T_F_OUT, T_F_FIN, T_F_BRICK, T_F_WOOD = 0.3, 1.4, 1.7, 3.9          # ön cephe: sıva, dikme, tuğla, ahşap
T_S_OUT, T_S_FIN, T_S_BRICK, T_S_WOOD = 6.4, 7.3, 7.6, 9.3          # yan cephe
T_MIN, T_HAT, T_GLOW = 10.2, 11.4, 13.4
T_PAN = (5.9, 7.3, 12.2, 13.3)                       # sağa kay, bekle, sola dön
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 16.8, 17.2, 17.3, 17.6, 18.0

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
    # 1. beyaz sıvalı kütle: üst çizgi minarede kesilir
    outline = seg(SX0, Y_TOP, mina[1], Y_TOP, 0.4, 2, 0.5) + seg(mina[2], Y_TOP, end, Y_TOP, 0.4, 2, 0.6) + seg(end, Y_TOP, end, Y_GROUND, 0.4, 2)
    o.append(f'<path class="ink {A.cls("draw", T_S_OUT, 1.0)}" pathLength="1" d="{outline}"/>')
    # 2. panel kenarlarında ahşap dikmeler
    fins = fin(end + 3) + "".join(fin(a) + fin(b) for kind, a, b in edges if kind == "b")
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


def legend():
    """Üç malzeme: sayfadaki malzeme paleti."""
    x, y = X(WALL[0]), 402
    items = [(T_F_OUT + 0.6, "sw", "beyaz sıva", "white plaster", 0), (T_F_BRICK + 0.2, "bw sw", "kırmızı tuğla", "red brick", 150),
             (T_F_WOOD + 0.2, "solid", "ahşap", "wood", 318)]
    return [f'<g class="{A.cls("show", t, 0.5)}"><rect class="{cls}" x="{f(x + dx)}" y="{y - 9}" width="11" height="10"/>'
            + text(x + dx + 17, y, tr, "cap", en) + "</g>" for t, cls, tr, en, dx in items]


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    a, b, c, d = T_PAN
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
.{NS} .cap{{font-size:12px;fill:var(--ink3)}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-pan{{0%,{p(a)}%{{transform:translateX({MOB_PAN}px);animation-timing-function:cubic-bezier(.5,0,.3,1)}}{p(b)}%,{p(c)}%{{transform:translateX(-{MOB_PAN}px);animation-timing-function:cubic-bezier(.5,0,.3,1)}}{p(d)}%,100%{{transform:translateX({MOB_PAN}px)}}}}
{A.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .cap{{font-size:14.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:translateX({MOB_PAN}px);animation:{NS}-pan {loop}}}{kit.base_css_mobile(NS)}.{NS} .bl{{stroke-width:1.1}}.{NS} .bo{{stroke-width:1.7}}.{NS} .bk{{stroke-width:2.3}}.{NS} .wd{{stroke-width:2}}.{NS} .cap{{font-size:17px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    ground = [draw_path("ink", seg(X(WALL[0]) - 40, Y_GROUND, SX0 + SIDE_LEN + 40, Y_GROUND, 0.4, 0, 0.6), 0.1, 1.0)]
    hatch = "".join(f"M{f(x)} {f(Y_GROUND + 4)}l-7 9" for x in range(int(X(WALL[0])) - 30, int(SX0 + SIDE_LEN) + 40, 32))
    ground.append(f'<path class="ink h fade" d="{hatch}" style="--d:.6s"/>')
    o = ground + [dyn(*front(), *side(), *legend())]
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check():
    assert abs(sum(fr for _, fr in SIDE) - 1.0) < 1e-9
    assert [k for k, _ in SIDE] == ["w", "b", "m", "b", "w", "b", "w", "b", "w"]        # kuşbakışı görseldeki sıra
    assert 20 < X(WALL[0]) and SX0 + SIDE_LEN < W - 20 and Y_MIN > 20
    assert PORTAL[2] < WALL_TOP and OPENING[0] > PORTAL[0] and OPENING[1] < PORTAL[1]   # çerçeve duvardan yüksek
    assert DOOR[0] > OPENING[0] and DOOR[1] < OPENING[1] and DOOR[3] <= STEPS[0][2]     # kapı boşluğun içinde, basamağın üstünde
    assert X(WALL[0]) + MOB_PAN >= 285 and X(WALL[1]) + MOB_PAN <= 915                  # dar ekranda ön cephe pencereye sığar
    assert SX0 - MOB_PAN >= 285 - 30 and SX0 + SIDE_LEN - MOB_PAN <= 915 + 4            # kayınca yan cephe sığar
    assert T_F_WOOD + 1.5 < T_PAN[0] and T_PAN[1] <= T_S_FIN and T_GLOW >= T_PAN[3] and T_GLOW + 2 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "herat-camii-header.svg"), build())
