# -*- coding: utf-8 -*-
"""Günışığı ve Akustik Performansına Mukarnasın Etkisi başlık animasyonunun üreteci.

Tek fikir: mukarnas ışığa ve sese ne yapar. Köşeden bakışla kubbe geçişi çizilir:
kubbe kasnağı, altındaki niş dizisi ve köşedeki üçgen geçiş yüzeyi (sayfadaki
parametrik model görseli). Soldan kubbedeki ışık gözlerinden ışık, sağ alttan
konuşan birinin sesi gelir.

  1. Düz geçiş yüzeyi: ışık toplu hâlde aşağı yansır, ses tek bir yankı olarak döner.
  2. Yüzeye mukarnas hücreleri alttan üste, kademe kademe dizilir (orijinal: 8 hücre).
  3. Aynı ışık, aynı ses: ışık hücrelerde dağılır ve zayıflar, ses hücrelerden ayrı
     yönlere saçılır. Hareketsiz hâl bu son karedir.

Yazı ve sayı yoktur. Değişkenler, arama ve iki ayrı optimizasyonun sonuçları sayfa içi
animasyondadır (mukarnas-search.py); o üreteç hücre geometrisini buradan okur.

Dayanak:
  - Sayfa: "Günışığı simülasyonları ... mukarnasların iç mekana giren ışığı azalttığını,
    akustik simülasyonları ... konuşma anlaşılabilirliğini (C50) artırdığını gösterdi.
    Mukarnasların girintili-çıkıntılı formu, sesin daha homojen dağılmasına katkıda
    bulunuyor."
  - Karşılaştırmanın mukarnaslı ve mukarnassız model arasında yapıldığı sayfada örtük,
    sayfanın bağlandığı yayınlarda açıktır (METU JFA 41/2: "models with and without
    muqarnas"). Düz yüzey o mukarnassız modeli temsil eder; biçimi şemadır.
  - Ölçülen fark küçüktür; bu yüzden mukarnaslı karede her ışık çizgisi yine mekâna
    çıkar, yalnız incelir ve yön değiştirir. Hiçbir ışın kesilmez.

Şema olanlar: ışık 45 derece gelir; düz yüzeyde ışık ve ses ayna yasasıyla yansır
(gelen açı = yansıyan açı, yankı yayları ses kaynağının aynadaki görüntüsünü merkez
alır); mukarnasta çıkış yönleri temsilidir. Konuşan kişi ölçekli değildir.

Kullanım:  python motion/mukarnas-header.py     -> motion/mukarnas-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, dyn           # noqa: E402

kit.seed(2181)
NS = "mmk"

# ------------------------------------------------------------------ sayfadaki değer
N0 = 8                                  # Hücre Sayısı, orijinal

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
CX, TY, WT = 600, 96, 232               # mukarnas alanının ekseni, üst kotu, üst genişliği
H0 = 32                                 # orijinal hücre yüksekliğinin çizimdeki boyu
BOT = TY + N0 * H0                      # üçgenin alt ucu
RX0, RX1, RYE, RYC = 90, 1110, -30, 170       # kubbe kasnağı: uçlar ve denetim noktası
RING = (-15, 0, 21)                     # kasnağın üst ve alt çizgisi, niş dizisinin eşiği
WALL = (286, 914)                       # duvarların üst çizgisinin uçları
PHONE = (285, 915)                      # dar ekranda görünen aralık (xMidYMid slice, 3:2 çerçeve)
CORNER = (858, 363)                     # dar ekranda sağ alt köşe: boş kalır

# ışık
RAY_DEG = 45.0                          # ışığın yatayla açısı
RAY_ROWS = (0, 2, 4)                    # ışığın vardığı kademeler (sol kenar hücreleri)
RAY_E = 20                              # ışığın hücreye girdiği yer: hücre üstünden aşağı (yan duvarın üstü)
RAY_IN = 11                             # hücrenin içinde ilerlediği boy
RAY_TOP = (12, 15, 10)                  # ışığın çıktığı ışık gözlerinin kotu
SPEC_LEN = 112                          # düz yüzeyden yansıyan ışığın boyu
FAN = ((108, 32), (142, 38), (176, 32))       # hücreden dağılan ışık: yön (derece), boy
FAN_TURN = (-7, 0, 6)                   # her varış noktasında yelpazenin küçük dönüşü
EYES = [(462, 30), (528, 16), (600, 34)]      # kubbedeki öteki ışık gözleri (sol yarı + eksen)

# ses
HEAD = (812, 362, 13)                   # konuşan kişinin başı
MOUTH = (798.5, 366)
WAVE_R = (30, 55, 80, 105, 130, 155)    # ağızdan yayılan yaylar
WAVE_HALF = 10                          # yayların yarı açıklığı (derece)
ECHO_ROWS = (1.9, 3.4)                  # sesin sağ yüzde değdiği, yankının ayrıldığı kademe aralığı
AIM_ROW = sum(ECHO_ROWS) / 2            # yayların yöneldiği kademe: yankı aynı yerden ayrılır
ECHO_STEP = (46, 72, 98, 124)           # yankı yaylarının yüzeyden uzaklığı
RIP_ROWS = (0, 2, 4, 6)                 # sesin saçıldığı kademeler (sağ kenar hücreleri)
RIP_DEG = (-44, -10, 22, 54)             # her birinin yöneldiği yön
RIP_R = (8, 14.5, 21)
RIP_HALF = 32

# ------------------------------------------------------------------ zamanlama (sn)
T = 13.2
D0 = 1.5
T_RAY, T_SPEC = 0.25, 0.95              # düz yüzey: ışık gelir, yansır
T_WAVE, T_ECHO = 1.5, 2.35              # düz yüzey: ses gelir, yankı döner
T_SWAP = 4.3                            # düz yüzey çekilir
T_CELL, CELL_STEP, CELL_DUR = 4.5, 0.2, 0.4   # hücreler alttan üste dizilir
T_RAY2, T_FAN = 6.4, 7.05               # mukarnas: ışık gelir, dağılır
T_WAVE2, T_RIP = 7.5, 8.3               # mukarnas: ses gelir, saçılır
STEP = 0.14
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 11.9, 12.3, 12.4, 12.6, 13.0

A = kit.Moves(NS, T, T_RESET)
p = A.p


# ------------------------------------------------------------------ ortak geometri (mukarnas-search.py de kullanır)
def tiers(n, h, cx=CX, ty=TY, wt=WT):
    """n hücreli üst sıradan tek hücreye inen kademeler: (sol, genişlik, üst, yükseklik)."""
    w = wt / n
    return [[(cx - (n - k) * w / 2 + j * w, w, ty + k * h, h) for j in range(n - k)] for k in range(n)]


def arch(x0, w, yt, h, inset=0.0):
    """Sivri kemerli hücrenin köşe ve denetim noktaları; inset: iç oyuğun kenardan payı."""
    drop = min(1.43 * inset, 0.2 * h)
    xa, xb, xc = x0 + inset, x0 + w - inset, x0 + w / 2
    yb = yt + h - 0.6 * inset
    ys = yt + 0.5 * h + 0.36 * inset
    return xa, xb, xc, yb, ys, yt + 0.16 * h + drop, yt + drop


def cell_d(c, inset=0.0, r=0.3):
    xa, xb, xc, yb, ys, yk, ya = arch(*c, inset)
    j = lambda v: f(kit.jit(v, r))                    # noqa: E731
    d = f"M{j(xa)} {j(yb)}L{j(xa)} {j(ys)}Q{j(xa)} {j(yk)} {j(xc)} {j(ya)}Q{j(xb)} {j(yk)} {j(xb)} {j(ys)}L{j(xb)} {j(yb)}"
    return d if inset else d + "Z"


def cell_poly(c, inset=0.0, steps=8):
    """Hücre konturu çokgen olarak (kesişim ve içinde mi sınamaları için)."""
    xa, xb, xc, yb, ys, yk, ya = arch(*c, inset)
    pts = [(xa, yb), (xa, ys)]
    for (ax, ay), kx, (bx, by) in (((xa, ys), xa, (xc, ya)), ((xc, ya), xb, (xb, ys))):    # sol ve sağ omuz
        for k in range(1, steps + 1):
            t = k / steps
            pts.append(((1 - t) ** 2 * ax + 2 * t * (1 - t) * kx + t * t * bx,
                        (1 - t) ** 2 * ay + 2 * t * (1 - t) * yk + t * t * by))
    return pts + [(xb, yb)]


def inside(pt, poly):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def arrow(x, y, dx, dy, size=6.5):
    """(x, y) ucunda, (dx, dy) yönünde küçük ok başı."""
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    out = ""
    for sgn in (1, -1):
        ca, sa = math.cos(math.radians(152 * sgn)), math.sin(math.radians(152 * sgn))
        out += f"M{f(x)} {f(y)}l{f((ux * ca - uy * sa) * size)} {f((ux * sa + uy * ca) * size)}"
    return out


# ------------------------------------------------------------------ bu çizimin geometrisi
def unit(dx, dy):
    ln = math.hypot(dx, dy)
    return dx / ln, dy / ln


def polar(c, r, deg):
    return c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg))


def angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def ring_y(x, off=0.0):
    t = (x - RX0) / (RX1 - RX0)
    return RYE + (RYC - RYE) * 2 * t * (1 - t) + off


def edge_pt(side, row):
    """Düz yüzeyin kenarında, üstten `row` kademe aşağıdaki nokta (side: -1 sol, +1 sağ)."""
    return CX + side * (WT / 2) * (1 - row / N0), TY + row * H0


DL, DR = unit(WT / 2, N0 * H0), unit(-WT / 2, N0 * H0)      # sol ve sağ kenarın doğrultusu (aşağı doğru)
NL, NR = (-DL[1], DL[0]), (DR[1], -DR[0])                   # kenarların mekâna bakan normalleri


def off_edge(pt, side):
    """Noktanın düz yüzeyin kenarından mekâna doğru uzaklığı (eksi: yüzeyin içinde)."""
    a, n = edge_pt(side, 0), (NL if side < 0 else NR)
    return (pt[0] - a[0]) * n[0] + (pt[1] - a[1]) * n[1]


def reflect(v, d):
    """v yönünün d doğrultulu düz yüzeyden yansıması: gelen açı = yansıyan açı."""
    k = 2 * (v[0] * d[0] + v[1] * d[1])
    return k * d[0] - v[0], k * d[1] - v[1]


def mirror(pt, side):
    """Noktanın düz yüzeyin kenarına göre aynadaki görüntüsü."""
    n, dist = (NL if side < 0 else NR), off_edge(pt, side)
    return pt[0] - 2 * dist * n[0], pt[1] - 2 * dist * n[1]


CELLS = tiers(N0, H0)
V_IN = (math.cos(math.radians(RAY_DEG)), math.sin(math.radians(RAY_DEG)))
V_SPEC = reflect(V_IN, DL)
ENTRY = [(CELLS[k][0][0], TY + k * H0 + RAY_E) for k in RAY_ROWS]                                  # ışığın hücrenin yan duvarını geçtiği nokta
LIT = [(ex - (ey - y0) / math.tan(math.radians(RAY_DEG)), y0) for (ex, ey), y0 in zip(ENTRY, RAY_TOP)]   # ışığın çıktığı gözler
HITS = [(ex + V_IN[0] * RAY_IN, ey + V_IN[1] * RAY_IN) for ex, ey in ENTRY]                           # mukarnasta: hücrenin oyuğunda biter
OCULI = LIT + EYES + [(W - x, y) for x, y in LIT + EYES if x < CX - 1]

SRC_M = mirror(MOUTH, 1)                                    # ses kaynağının sağ yüzdeki görüntüsü
AIM = edge_pt(1, AIM_ROW)
A_IN = angle(MOUTH, AIM) % 360
E_TOP, E_BOT = edge_pt(1, ECHO_ROWS[0]), edge_pt(1, ECHO_ROWS[1])
A_E0, A_E1 = angle(SRC_M, E_TOP), angle(SRC_M, E_BOT)
ECHO_R = [math.dist(SRC_M, E_TOP) + s for s in ECHO_STEP]
RIPS = [((CELLS[k][-1][0] + CELLS[k][-1][1], TY + (k + 0.62) * H0), deg) for k, deg in zip(RIP_ROWS, RIP_DEG)]


def arc_pts(c, r, a0, a1, n=12):
    return [polar(c, r, a0 + (a1 - a0) * k / n) for k in range(n + 1)]


def arc_d(c, r, a0, a1):
    (x0, y0), (x1, y1) = polar(c, r, a0), polar(c, r, a1)
    return f"M{f(x0)} {f(y0)}A{pc(r)} {pc(r)} 0 0 1 {f(x1)} {f(y1)}"


def fan_tips(i):
    return [polar(HITS[i], ln, deg + FAN_TURN[i]) for deg, ln in FAN]


def ray_hit(o, v, poly):
    """o'dan v yönünde giden ışının çokgene ilk değdiği uzaklık; değmiyorsa None."""
    best = None
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        ex, ey = x2 - x1, y2 - y1
        den = v[0] * ey - v[1] * ex
        if abs(den) < 1e-9:
            continue
        s = ((x1 - o[0]) * ey - (y1 - o[1]) * ex) / den
        u = ((x1 - o[0]) * v[1] - (y1 - o[1]) * v[0]) / den
        if s > 1e-6 and 0.0 <= u <= 1.0 and (best is None or s < best):
            best = s
    return best


TRI = [edge_pt(-1, 0), edge_pt(1, 0), (CX, BOT)]                                      # düz geçiş yüzeyi
FLAT = [(o[0] + V_IN[0] * s, o[1] + V_IN[1] * s) for o in LIT for s in [ray_hit(o, V_IN, TRI)]]   # düz yüzeyde: aynı ışın kenara varır


# ------------------------------------------------------------------ parçalar
def dome():
    o = []
    for k, off in enumerate(RING):
        d = f"M{RX0} {f(RYE + off)}Q{CX} {f(RYC + off)} {RX1} {f(RYE + off)}"
        o.append(draw_path("ink" + (" h" if k == 2 else ""), d, 0.1 + k * 0.1, 1.0))
    niches = ""
    for i in range(17):                                # kubbe altı mukarnasları: kasnağın altında niş dizisi
        xc = 250 + i * 43.75
        xl, xr = xc - 13.5, xc + 13.5
        niches += (f"M{f(xl)} {f(ring_y(xl, RING[2]))}L{f(xl)} {f(ring_y(xl) + 9)}"
                   f"Q{f(xc)} {f(ring_y(xc) - 2)} {f(xr)} {f(ring_y(xr) + 9)}L{f(xr)} {f(ring_y(xr, RING[2]))}")
    o.append(f'<path class="fur fade" d="{niches}" style="--d:.6s"/>')
    eyes = ""
    for x, y in OCULI:                                 # kubbedeki ışık gözleri
        eyes += "M" + "L".join(f"{f(x + 6.5 * math.cos(math.radians(a)))} {f(y + 6.5 * math.sin(math.radians(a)))}" for a in range(0, 360, 60)) + "Z"
    o.append(f'<path class="fur fade" d="{eyes}" style="--d:.75s"/>')
    # duvarların üst çizgisi ve köşe (köşe çizgisi geçiş yüzeyinin arkasında kalır, altından görünür)
    o.append(draw_path("ink h", seg(CX - WT / 2, TY, WALL[0], TY, 0.4, 0, 0.6), 0.45, 0.6))
    o.append(draw_path("ink h", seg(CX + WT / 2, TY, WALL[1], TY, 0.4, 0, 0.6), 0.45, 0.6))
    o.append(draw_path("ink h", seg(CX, BOT + 3, CX, 408, 0.4, 0, 0.6), 0.6, 0.5))
    return o


def speaker():
    x, y, r = HEAD
    return [f'<g class="fade" style="--d:.9s"><circle class="ink" cx="{x}" cy="{y}" r="{r}"/>'
            f'<path class="ink" d="M{x - 29} {y + 66}Q{x - 28} {y + 31} {x} {y + 27}Q{x + 28} {y + 31} {x + 29} {y + 66}"/></g>']


def plain():
    """Mukarnassız hâl: düz üçgen geçiş yüzeyi, eğriliğini gösteren üç ince çizgi."""
    a, b, c = TRI
    out = draw_path("ink", seg(*a, *b, 0.4, 2, 0.5) + seg(*b, *c, 0.4, 2, 0.5) + seg(*c, *a, 0.4, 2, 0.5), 0.6, 0.9)
    sag = ""
    for row in (2, 4, 6):
        (x1, y), (x2, _) = edge_pt(-1, row), edge_pt(1, row)
        sag += f"M{f(x1 + 8)} {f(y)}Q{CX} {f(y + 7)} {f(x2 - 8)} {f(y)}"
    return out + f'<path class="ink h fade" d="{sag}" style="--d:1.1s"/>'


def rays(t0, ends):
    return "".join(f'<path class="ray {A.cls("draw", t0 + i * STEP, 0.55)}" pathLength="1" d="M{f(o[0])} {f(o[1])}L{f(h[0])} {f(h[1])}"/>'
                   for i, (o, h) in enumerate(zip(LIT, ends)))


def specular(t0):
    """Düz yüzey: her ışık çizgisi tek ve güçlü bir çizgi olarak aşağı yansır."""
    o = ""
    for i, h in enumerate(FLAT):
        tip = (h[0] + V_SPEC[0] * SPEC_LEN, h[1] + V_SPEC[1] * SPEC_LEN)
        o += f'<path class="ray {A.cls("draw", t0 + i * STEP, 0.5)}" pathLength="1" d="M{f(h[0])} {f(h[1])}L{f(tip[0])} {f(tip[1])}"/>'
        o += f'<path class="ray {A.cls("show", t0 + i * STEP + 0.42, 0.15)}" d="{arrow(*tip, *V_SPEC)}"/>'
    return o


def scatter(t0):
    """Mukarnas: her ışık çizgisi hücreden ince, kısa ve ayrı yönlü çizgiler olarak çıkar."""
    o = ""
    for i, h in enumerate(HITS):
        tips = fan_tips(i)
        d = "".join(f"M{f(h[0])} {f(h[1])}L{f(x)} {f(y)}" for x, y in tips)
        heads = "".join(arrow(x, y, x - h[0], y - h[1], 4.6) for x, y in tips)
        o += f'<path class="ray thin {A.cls("draw", t0 + i * STEP, 0.4)}" pathLength="1" d="{d}"/>'
        o += f'<path class="ray thin {A.cls("show", t0 + i * STEP + 0.32, 0.15)}" d="{heads}"/>'
    return o


def waves(t0):
    return "".join(f'<path class="wave {A.cls("show", t0 + k * 0.13, 0.22)}" d="{arc_d(MOUTH, r, A_IN - WAVE_HALF, A_IN + WAVE_HALF)}"/>'
                   for k, r in enumerate(WAVE_R))


def echo(t0):
    """Düz yüzey: ses tek parça, eş merkezli yaylarla (yankı) geri döner."""
    return "".join(f'<path class="wave {A.cls("show", t0 + k * STEP, 0.22)}" d="{arc_d(SRC_M, r, A_E0, A_E1)}"/>'
                   for k, r in enumerate(ECHO_R))


def ripples(t0):
    """Mukarnas: ses kenar hücrelerinden küçük, ayrı yönlü halkalar olarak saçılır."""
    o = ""
    for i, (c, deg) in enumerate(RIPS):
        for m, r in enumerate(RIP_R):
            o += f'<path class="wave thin {A.cls("show", t0 + i * 0.1 + m * 0.11, 0.2)}" d="{arc_d(c, r, deg - RIP_HALF, deg + RIP_HALF)}"/>'
    return o


def cells():
    """Hücreler alttan üste, kademe kademe yerine oturur; her hücre dış kemer + iç oyuk."""
    o = ""
    for k, row in enumerate(CELLS):
        outer = "".join(cell_d(c) for c in row)
        inner = "".join(cell_d(c, 4.2) for c in row)
        grow = A.cls("grow", T_CELL + (N0 - 1 - k) * CELL_STEP, CELL_DUR)
        o += f'<g class="{grow}"><path class="cl" d="{outer}"/><path class="ci" d="{inner}"/></g>'
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    dip = (f"@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}"
           f"{p(T_UP1)}%,100%{{opacity:1}}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .cl{{fill:var(--paper);stroke:var(--ink);stroke-width:1.4;stroke-linejoin:round;vector-effect:non-scaling-stroke}}
.{NS} .ci{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round;vector-effect:non-scaling-stroke}}
.{NS} .ray{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .ray.thin{{stroke-width:1.1}}
.{NS} .wave{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .wave.thin{{stroke-width:1.1}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{dip}
{A.css()}
@media (max-width:768px){{{kit.base_css_mobile(NS)}.{NS} .cl{{stroke-width:1.55}}.{NS} .ci{{stroke-width:1.15}}.{NS} .ray,.{NS} .wave{{stroke-width:2.3}}.{NS} .ray.thin,.{NS} .wave.thin{{stroke-width:1.6}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = dome()
    flat = f'<g class="{A.cls("hide", T_SWAP, 0.35)}">' + plain() + rays(T_RAY, FLAT) + specular(T_SPEC) + waves(T_WAVE) + echo(T_ECHO) + "</g>"
    o.append(dyn(flat, cells(), rays(T_RAY2, HITS), scatter(T_FAN), waves(T_WAVE2), ripples(T_RIP)))
    o += speaker()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check(svg):
    flat_cells = [c for row in CELLS for c in row]
    assert len(CELLS) == N0 == 8 and [len(r) for r in CELLS] == list(range(N0, 0, -1))     # 8 hücreden tek hücreye
    assert BOT + 40 < H and TY > ring_y(CX, RING[2])                                       # alan kasnağın altında, şeride sığar
    # düz yüzeyin kenarları hücre alanının zarfıdır: her kademenin dış köşesi kenarın üstünde
    for k, row in enumerate(CELLS):
        assert abs(off_edge((row[0][0], row[0][2]), -1)) < 1e-6 and abs(off_edge((row[-1][0] + row[-1][1], row[-1][2]), 1)) < 1e-6
    # ışık: gözler kubbe yüzeyinde (kasnağın üstünde), ışınlar soldan gelir
    for x, y in OCULI:
        assert 6.5 < y and y + 6.5 + 4 < ring_y(x, RING[0]), (x, y)
    assert all(math.dist(a, b) > 22 for i, a in enumerate(OCULI) for b in OCULI[i + 1:])
    for o, e, h, fl, k in zip(LIT, ENTRY, HITS, FLAT, RAY_ROWS):
        target = CELLS[k][0]
        # mukarnasta ışın önce hedef hücreye, yan duvarından girer; üst kademenin köşesine sürtmez; oyuğun içinde biter
        firsts = sorted((s, c) for c in flat_cells for s in [ray_hit(o, V_IN, cell_poly(c))] if s is not None)
        assert firsts[0][1] == target and abs(firsts[0][0] - math.dist(o, e)) < 1e-6
        assert 0.5 * H0 < RAY_E < H0 - 6 and inside(h, cell_poly(target, 4.2))
        if k:
            cx_, cy_ = CELLS[k - 1][0][0], TY + k * H0                                    # üst kademenin sol alt köşesi
            assert (cx_ - o[0]) * V_IN[1] - (cy_ - o[1]) * V_IN[0] > 3                        # köşe ışının sağ üstünde kalır
        # düz yüzeyde aynı ışın yüzeyin sol kenarına varır (hücredeki bitişinden biraz ileride)
        assert abs(off_edge(fl, -1)) < 1e-6 and TY < fl[1] < BOT and math.dist(o, fl) > math.dist(o, h)
        assert abs((fl[0] - o[0]) * V_IN[1] - (fl[1] - o[1]) * V_IN[0]) < 1e-6
    # düz yüzeyde ayna yasası: gelen açı = yansıyan açı, yansıyan ışık mekâna döner
    dot = lambda a, b: a[0] * b[0] + a[1] * b[1]                                           # noqa: E731
    assert dot(V_IN, NL) < 0 < dot(V_SPEC, NL) and abs(dot(V_IN, DL) - dot(V_SPEC, DL)) < 1e-9
    assert abs(dot(V_IN, NL) + dot(V_SPEC, NL)) < 1e-9 and V_SPEC[1] > 0.9                # aşağı, mekâna doğru
    spec_tips = [(h[0] + V_SPEC[0] * SPEC_LEN, h[1] + V_SPEC[1] * SPEC_LEN) for h in FLAT]
    assert all(off_edge(q, -1) > 20 and q[1] < H - 14 and q[0] < CX - 12 for q in spec_tips)
    # mukarnasta dağılan ışık: üç ayrı yön, hepsi mekâna doğru, hücrelerin dışına çıkar
    for i, h in enumerate(HITS):
        tips = fan_tips(i)
        degs = sorted(angle(h, q) % 360 for q in tips)
        assert all(b - a >= 25 for a, b in zip(degs, degs[1:]))
        assert all(off_edge(q, -1) > 12 and not any(inside(q, cell_poly(c)) for c in flat_cells) for q in tips)
        assert all(math.dist(h, q) < SPEC_LEN * 0.4 for q in tips)                        # dağılan ışık yansıyandan kısa (zayıf)
    # ses: kaynak sağ yüzün önünde; yaylar yüzeye yönelir ve yüzeyin önünde kalır
    assert off_edge(MOUTH, 1) > 120 and math.dist(MOUTH, HEAD[:2]) < HEAD[2] + 2
    assert abs(off_edge(AIM, 1)) < 1e-6 and WAVE_R[-1] + 30 < math.dist(MOUTH, AIM)
    wave_pts = [q for r in WAVE_R for q in arc_pts(MOUTH, r, A_IN - WAVE_HALF, A_IN + WAVE_HALF)]
    assert all(off_edge(q, 1) > 20 for q in wave_pts)
    # düz yüzeyde yankı: yaylar kaynağın aynadaki görüntüsünü merkez alır, yüzeyin önünde ilerler
    assert abs(off_edge(SRC_M, 1) + off_edge(MOUTH, 1)) < 1e-6
    assert abs(math.dist(SRC_M, AIM) - math.dist(MOUTH, AIM)) < 1e-6
    echo_pts = [q for r in ECHO_R for q in arc_pts(SRC_M, r, A_E0, A_E1)]
    assert all(off_edge(q, 1) > 25 for q in echo_pts)
    assert all(TY + 14 < y < HEAD[1] - HEAD[2] - 60 for _, y in echo_pts)                 # duvar çizgisinin altında, başın üstünde
    assert min(math.dist(a, b) for a in echo_pts for b in wave_pts) > 16                  # gelen ve dönen yaylar birbirine girmez
    v_q = unit(AIM[0] - MOUTH[0], AIM[1] - MOUTH[1])                                      # orta ışın: gelen açı = yansıyan açı
    v_e = unit(AIM[0] - SRC_M[0], AIM[1] - SRC_M[1])
    assert math.dist(reflect(v_q, DR), v_e) < 1e-9 and A_E0 < angle(SRC_M, AIM) < A_E1
    # mukarnasta saçılma: halkalar sağ kenar hücrelerinden çıkar, dört ayrı yöne açılır
    for (c, deg), k in zip(RIPS, RIP_ROWS):
        assert abs(c[0] - (CELLS[k][-1][0] + CELLS[k][-1][1])) < 1e-9 and CELLS[k][-1][2] < c[1] < CELLS[k][-1][2] + H0
        pts = [q for r in RIP_R for q in arc_pts(c, r, deg - RIP_HALF, deg + RIP_HALF)]
        assert not any(inside(q, cell_poly(cc)) for q in pts for cc in flat_cells)
        assert min(math.dist(a, b) for a in pts for b in wave_pts) > 12
    assert all(b - a >= 30 for a, b in zip(RIP_DEG, RIP_DEG[1:]))
    assert RIP_R[-1] * 3 < ECHO_R[-1] - ECHO_R[0] + 2 * ECHO_STEP[0]                       # saçılan halkalar yankıdan küçük
    # dar ekran: hareketli her şey görünen aralıkta; sağ alt köşe (durdur düğmesinin eski yeri) boş
    moving = HITS + FLAT + LIT + spec_tips + [q for i in range(len(HITS)) for q in fan_tips(i)] + wave_pts + echo_pts
    moving += [q for (c, deg) in RIPS for q in arc_pts(c, RIP_R[-1], deg - RIP_HALF, deg + RIP_HALF)]
    assert all(PHONE[0] + 14 < x < PHONE[1] - 14 for x, _ in moving)
    assert HEAD[0] + 29 + 8 < CORNER[0] and all(not (x > CORNER[0] - 8 and y > CORNER[1] - 8) for x, y in moving)
    assert WALL[0] >= PHONE[0] and WALL[1] <= PHONE[1]
    # zaman: düz yüzey -> hücreler -> mukarnas; döngü 12-18 sn, sonda dinlenme kısa
    cells_done = T_CELL + (N0 - 1) * CELL_STEP + CELL_DUR
    assert T_RAY < T_SPEC < T_WAVE < T_ECHO and T_ECHO + len(ECHO_R) * STEP + 1.2 < T_SWAP
    assert T_SWAP < T_CELL and cells_done <= T_RAY2 < T_FAN < T_WAVE2 < T_RIP
    last = T_RIP + (len(RIPS) - 1) * 0.1 + (len(RIP_R) - 1) * 0.11 + 0.2
    assert 2.0 < T_DIP0 - last < 3.5 and T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18
    assert "<text" not in svg                                                             # başlıkta yazı yok
    print(f"ışık: {len(HITS)} çizgi, yansıma yönü {angle((0, 0), V_SPEC):.1f}°; yankı {A_E0:.1f}°..{A_E1:.1f}°; döngü {T} sn")


if __name__ == "__main__":
    drawing = build()
    check(drawing)
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "mukarnas-header.svg"), drawing)
