# -*- coding: utf-8 -*-
"""Seyir Kulesi başlık animasyonunun üreteci.

Sayfadaki cümlenin çizimi: "kule, kentin kendini katman katman açığa çıkardığı
bir çerçeve". Ortada kule kurulur, sonra bir ziyaretçi platform platform çıkar;
her durakta bir görüş konisi açılır ve kentin bir katmanı daha çizilir:

  1. Çelik taşıyıcılar yükselir, tepede buluşup yukarı uzanır.
  2. Camla çevrili seyir platformları alttan üste dizilir.
  3. Ahşap çıtalar içbükey kabuğu sarar.
  4. Alt platform: meydan ve kıyı.  Orta platform: su, köprü, vapurlar.
     Tepe: uzaktaki tarihî siluet (kubbeler, minareler, sayfada anılan Galata
     Kulesi geleneği).

Kule sayfadaki görsellerden yorumlandı (ölçülü bir çizimi sayfada yok): geniş
dairesel tabandan dar boyna içbükey daralan koni, düz çelik ayaklar, halka
platformlar, basamaklı taban, yanında suya inen basamaklı meydan, arkada asma
köprü. Platform sayısı sayfada yazmıyor; çizimdeki halka sayısı şemadır.

Arka plan katmanları şemadır: gerçek bir İstanbul panoraması ya da belirli
yapıların yeri değildir. Sayfada sayı olmadığı için çizimde de sayı ve yazı yok.

Kullanım:  python motion/seyir-kulesi-header.py     -> motion/seyir-kulesi-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, dyn           # noqa: E402

kit.seed(2019)
NS = "msk"

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
CX, GROUND = 600, 372
BASE, NECK, TIP = 356, 64, 22                        # kulenin oturduğu kot, boyun, taşıyıcıların ucu
HT = BASE - NECK
RINGS = [0.11 * k for k in range(1, 9)]              # halka platformlar (boyun yüksekliğinin oranı)
STOPS = [RINGS[1], RINGS[4], RINGS[7]]               # ziyaretçinin durduğu üç platform
SLATS = [-1.0, -0.78, -0.56, -0.34, -0.12, 0.12, 0.34, 0.56, 0.78, 1.0]
BANDS = [(334, 372), (286, 326), (204, 268)]         # üç katmanın şeritteki yeri (üst, alt)
FAR = (12, 1188)                                     # görüş konilerinin ulaştığı uçlar
PLAZA_X = 392                                        # meydanın suya inen basamaklarının başladığı yer


def halfw(t):
    """Kabuğun t yüksekliğindeki yarı genişliği: tabanda geniş, boyunda dar, içbükey."""
    return 80 * (1 - t) ** 1.4 + 8


def ty(t):
    return BASE - HT * t


# ------------------------------------------------------------------ zamanlama (sn)
T = 17.0
D0 = 1.8
T_LEG, T_RING, T_SLAT, T_CORE = 0.3, 1.6, 2.8, 4.2
T_CLIMB = [4.6, 7.3, 10.0]                           # her tırmanışın başı
CLIMB = 0.8
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 15.4, 15.8, 15.9, 16.2, 16.6

A = kit.Moves(NS, T, T_RESET)
p = A.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ küçük çizimler
def tree(x, y, h):
    r = h * 0.3
    crown = kit.blob([(x + r * math.cos(a), y - h * 0.68 + r * 1.15 * math.sin(a)) for a in (0.3, 1.2, 2.2, 3.2, 4.1, 5.2)], 0.6, 1.4)
    return seg(x, y, x, y - h * 0.45, 0.3) + crown


def lamp(x, y, h=36):
    return seg(x, y, x, y - h, 0.3) + f"M{f(x)} {f(y - h)}h6" + kit.circ(x + 7.5, y - h, 1.6)


def person(x, y, h=13):
    return (kit.circ(x, y - h + 2, 1.8) + f"M{f(x)} {f(y - h + 4)}V{f(y - h * 0.42)}"
            + f"M{f(x - 2.2)} {f(y)}L{f(x)} {f(y - h * 0.42)}L{f(x + 2.2)} {f(y)}")


def boat(x, y, w):
    return (f"M{f(x - w / 2)} {f(y - 5)}H{f(x + w / 2)}L{f(x + w / 2 - 6)} {f(y)}H{f(x - w / 2 + 4)}Z"
            f"M{f(x - w / 4)} {f(y - 5)}v-5h{f(w / 2)}v5M{f(x + 2)} {f(y - 10)}v-5")


def mosque(x, y, r):
    """Kubbe, iki yarım kubbe ve iki minare: uzaktan siluet."""
    d = (f"M{f(x - r)} {f(y)}v{f(-r * 0.25)}a{f(r)} {f(r)} 0 0 1 {f(2 * r)} 0v{f(r * 0.25)}"
         f"M{f(x - r)} {f(y)}a{f(r * 0.5)} {f(r * 0.5)} 0 0 0 {f(-r)} 0M{f(x + r)} {f(y)}a{f(r * 0.5)} {f(r * 0.5)} 0 0 1 {f(r)} 0"
         f"M{f(x)} {f(y - r * 1.25)}v{f(-r * 0.35)}")
    for s in (-1, 1):
        mx, mh = x + s * (r * 2.3), r * 2.7
        d += f"M{f(mx)} {f(y)}V{f(y - mh)}l1.2 -5l1.2 5V{f(y)}M{f(mx - 1.5)} {f(y - mh * 0.62)}h5.4"
    return d


def galata(x, y):
    return (f"M{f(x - 6)} {f(y)}V{f(y - 30)}h12V{f(y)}M{f(x - 8)} {f(y - 30)}h16L{f(x)} {f(y - 46)}Z"
            f"M{f(x)} {f(y - 46)}v-5M{f(x - 6)} {f(y - 22)}h12")


def smooth(points):
    """Noktalardan geçen yumuşak çizgi (orta noktalar arasında ikinci derece eğriler)."""
    d = f"M{f(points[0][0])} {f(points[0][1])}"
    for (x1, y1), (x2, y2) in zip(points[1:], points[2:]):
        d += f"Q{f(x1)} {f(y1)} {f((x1 + x2) / 2)} {f((y1 + y2) / 2)}"
    return d + f"L{f(points[-1][0])} {f(points[-1][1])}"


# ------------------------------------------------------------------ zemin ve kule
def ground():
    o = [draw_path("ink", seg(PLAZA_X, GROUND, W + 12, GROUND, 0.4, 0, 0.6), 0.1, 1.0)]
    steps = f"M{f(PLAZA_X)} {GROUND}"
    for k in range(5):                                 # meydan suya basamak basamak iner
        steps += f"v5h-26"
    o.append(draw_path("ink", steps, 0.5, 0.8))
    water = f"M-12 {GROUND + 27}H{PLAZA_X - 130}" + "".join(f"M{x} {GROUND + 34}q4 -3 8 0t8 0" for x in (30, 110, 190))
    o.append(f'<path class="ink h fade" d="{water}" style="--d:.9s"/>')
    hatch = "".join(f"M{x} {GROUND + 4}l-7 9" for x in range(PLAZA_X + 14, W + 10, 32))
    o.append(f'<path class="ink h fade" d="{hatch}" style="--d:.7s"/>')
    plinth = "".join(f"M{f(CX - hw)} {f(y)}H{f(CX + hw)}" for hw, y in ((98, GROUND - 5), (92, GROUND - 10), (86, BASE))) \
        + f"M{CX - 98} {GROUND}v-5M{CX + 98} {GROUND}v-5M{CX - 92} {GROUND - 5}v-5M{CX + 92} {GROUND - 5}v-5M{CX - 86} {GROUND - 10}V{BASE}M{CX + 86} {GROUND - 10}V{BASE}"
    o.append(f'<path class="cover fade" d="M{CX - 98} {GROUND}V{GROUND - 5}H{CX - 92}V{GROUND - 10}H{CX - 86}V{BASE}H{CX + 86}V{GROUND - 10}H{CX + 92}V{GROUND - 5}H{CX + 98}V{GROUND}Z" style="--d:.8s"/>')
    o.append(f'<path class="ink fade" d="{plinth}" style="--d:.8s"/>')
    return o


def silhouette():
    """Kabuğun dış çizgisi: arkadaki katmanlar kulenin içinden görünmesin diye kâğıt rengiyle doldurulur."""
    ts = [k / 16 for k in range(17)]
    pts = [(CX - halfw(t), ty(t)) for t in ts] + [(CX + halfw(t), ty(t)) for t in reversed(ts)]
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


def tower():
    o = [f'<path class="cover {A.cls("show", T_LEG, 0.5)}" d="{silhouette()}"/>']
    # 1. çelik taşıyıcılar: düz ayaklar boyunda çaprazlanır, uçları yukarı uzanır
    for k, (b, n, tip) in enumerate(((-62, 5, 15), (62, -5, -15), (-24, 2, 7), (24, -2, -7))):
        d = seg(CX + b, BASE, CX + n, NECK, 0.3, 0, 0.3) + f"L{f(CX + tip)} {f(TIP + abs(tip) * 0.3)}"
        o.append(f'<path class="leg {A.cls("draw", T_LEG + k * 0.12, 0.9)}" pathLength="1" d="{d}"/>')
    # 2. halka platformlar alttan üste
    for k, t in enumerate(RINGS):
        rx, ry, y = halfw(t) - 2, 2.4 + 1.8 * (1 - t), ty(t)
        d = f"M{f(CX - rx)} {f(y)}a{f(rx)} {f(ry)} 0 0 0 {f(2 * rx)} 0a{f(rx)} {f(ry)} 0 0 0 {f(-2 * rx)} 0Z"
        o.append(f'<path class="ring{" s" if t in STOPS else ""} {A.cls("pop", T_RING + k * 0.13, 0.3)}" d="{d}"/>')
    # 3. ahşap çıtalar içbükey kabuğu izler
    for k, a in enumerate(SLATS):
        top = 1.0 - 0.05 * (k % 3)
        pts = [(CX + a * halfw(t), ty(t)) for t in [top * q / 12 for q in range(13)]]
        o.append(f'<path class="slat {A.cls("draw", T_SLAT + k * 0.1, 0.6)}" pathLength="1" d="{smooth(pts)}"/>')
    # 4. cam asansör ve ziyaretçi
    core = f"M{CX - 4.5} {BASE}V{f(ty(STOPS[-1]))}M{CX + 4.5} {BASE}V{f(ty(STOPS[-1]))}"
    o.append(f'<path class="core {A.cls("show", T_CORE, 0.4)}" d="{core}"/>')
    o.append(f'<g class="{A.cls("show", T_CORE, 0.3)}"><circle class="mk" cx="{CX}" cy="{BASE - 6}" r="5"/></g>')
    return o


# ------------------------------------------------------------------ katmanlar ve görüş konileri
def cones():
    o = []
    for i, (t, (y0, y1)) in enumerate(zip(STOPS, BANDS)):
        at = T_CLIMB[i] + CLIMB
        d, e = "", ""
        for side, far in ((-1, FAR[0]), (1, FAR[1])):
            ax, ay = CX + side * (halfw(t) + 5), ty(t)
            d += f"M{f(ax)} {f(ay)}L{far} {y0}V{y1}Z"
            e += f"M{f(ax)} {f(ay)}L{far} {y0}M{f(ax)} {f(ay)}L{far} {y1}"
        o.append(f'<g class="{A.cls("show", at, 0.5)}"><path class="wg" d="{d}"/><path class="we" d="{e}"/></g>')
    return o


def layer_near(t):
    """Alt platformdan: meydan ve kıyı."""
    y = GROUND
    lamps = "".join(lamp(x, y) for x in (742, 838, 1002, 1098))
    trees = tree(898, y, 34) + tree(1052, y, 30) + tree(1150, y, 36) + tree(PLAZA_X + 40, y, 30)
    folk = "".join(person(x, y) for x in (712, 770, 786, 868, 940, 958, 1030, 1128)) \
        + "".join(person(PLAZA_X - 26 * k - 12, y + 5 * k + 5) for k in (1, 2, 4))
    bench = f"M968 {y - 6}h20M970 {y - 6}v6M986 {y - 6}v6"
    return [f'<path class="l1 {A.cls("show", t, 0.5)}" d="{lamps}"/>',
            f'<path class="l1 {A.cls("show", t + 0.35, 0.5)}" d="{trees}"/>',
            f'<path class="l1 {A.cls("show", t + 0.7, 0.5)}" d="{folk}{bench}"/>']


def layer_mid(t):
    """Orta platformdan: su, asma köprü, vapurlar."""
    y = BANDS[1][1] - 4
    line = seg(-12, y, CX - 104, y, 0.4, 0, 0.8) + seg(CX + 104, y, W + 12, y, 0.4, 0, 0.8)
    waves = "".join(f"M{x} {y + 6}q4 -3 8 0t8 0" for x in (60, 250, 420, 730, 905, 1090))
    deck_y = y - 14
    t1, t2, top = 130, 336, deck_y - 44
    cable = smooth([(18, deck_y - 3), (74, deck_y - 22), (t1, top)]) + smooth([(t1, top), ((t1 + t2) / 2, deck_y + 2), (t2, top)]) \
        + smooth([(t2, top), (392, deck_y - 22), (448, deck_y - 3)])
    bridge = (seg(10, deck_y, 456, deck_y, 0.3, 0, 0.5) + f"M{t1 - 3} {y}V{top}h6V{y}M{t2 - 3} {y}V{top}h6V{y}"
              + "".join(f"M{x} {deck_y}V{f(deck_y - 2 - 40 * ((x - (t1 + t2) / 2) / ((t2 - t1) / 2)) ** 2)}" for x in range(t1 + 18, t2 - 8, 18)))
    boats = boat(790, y, 44) + boat(968, y, 30) + boat(1120, y, 36)
    return [f'<path class="l2 {A.cls("draw", t, 0.8)}" pathLength="1" d="{line}"/>',
            f'<path class="l2 {A.cls("show", t + 0.3, 0.5)}" d="{bridge}{cable}"/>',
            f'<path class="l2 {A.cls("show", t + 0.7, 0.5)}" d="{boats}{waves}"/>']


def layer_far(t):
    """Tepeden: uzaktaki tarihî siluet."""
    y = BANDS[2][1] - 6
    left = smooth([(-12, y + 4), (70, y - 8), (170, y), (260, y - 12), (350, y - 2), (440, y - 9), (CX - 78, y - 2)])
    right = smooth([(CX + 78, y - 3), (700, y - 10), (790, y - 2), (880, y - 12), (980, y - 3), (1070, y - 10), (1150, y - 2), (W + 12, y - 6)])
    marks = mosque(172, y - 4, 19) + mosque(432, y - 9, 12) + galata(722, y - 9) + mosque(884, y - 12, 20) + mosque(1074, y - 10, 12)
    return [f'<path class="l3 {A.cls("draw", t, 0.9)}" pathLength="1" d="{left}{right}"/>',
            f'<path class="l3 {A.cls("show", t + 0.5, 0.6)}" d="{marks}"/>']


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    ease = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
    rows = [f"0%,{p(T_CLIMB[0])}%{{transform:translateY(0);{ease}}}"]
    for i, t in enumerate(STOPS):                      # ziyaretçi üç platformda durur
        dy = pc(ty(t) - 3 - (BASE - 6))
        hold = p(T_CLIMB[i + 1]) if i + 1 < len(STOPS) else R0
        rows.append(f"{p(T_CLIMB[i] + CLIMB)}%,{hold}%{{transform:translateY({dy}px);{ease}}}")
    rows.append(f"{R1}%,100%{{transform:translateY(0)}}")
    out = [kf("climb", *rows)]
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    top = pc(ty(STOPS[-1]) - 3 - (BASE - 6))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .leg{{fill:none;stroke:var(--ink);stroke-width:3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .ring{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.1}}
.{NS} .ring.s{{stroke:var(--ink);stroke-width:1.7}}
.{NS} .slat{{fill:none;stroke:var(--hot);stroke-width:1.4;stroke-linecap:round}}
.{NS} .core{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .mk{{fill:var(--hot);stroke:var(--paper);stroke-width:1.6;transform:translateY({top}px);animation:{NS}-climb {loop}}}
.{NS} .wg{{fill:var(--hot);fill-opacity:.1}}
.{NS} .we{{fill:none;stroke:var(--hot);stroke-width:1;stroke-dasharray:5 4;stroke-opacity:.8}}
.{NS} .l1{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .l2{{fill:none;stroke:var(--ink2);stroke-width:1.15;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .l3{{fill:none;stroke:var(--ink3);stroke-width:1.05;stroke-linecap:round;stroke-linejoin:round}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{A.css()}
@media (max-width:768px){{{kit.base_css_mobile(NS)}.{NS} .leg{{stroke-width:3.8}}.{NS} .ring{{stroke-width:1.6}}.{NS} .ring.s{{stroke-width:2.3}}.{NS} .slat{{stroke-width:1.9}}.{NS} .core{{stroke-width:1.4}}.{NS} .we{{stroke-width:1.5}}.{NS} .l1{{stroke-width:1.8}}.{NS} .l2{{stroke-width:1.6}}.{NS} .l3{{stroke-width:1.5}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = ground()
    views = []
    for i, layer in enumerate((layer_near, layer_mid, layer_far)):
        views += layer(T_CLIMB[i] + CLIMB + 0.2)
    o.append(dyn(*cones(), *views))                    # katmanlar ve koniler kulenin arkasında
    o.append(dyn(*tower()))
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check():
    assert all(a < b for a, b in zip(RINGS, RINGS[1:])) and all(s in RINGS for s in STOPS)
    assert all(halfw(a) > halfw(b) for a, b in zip(RINGS, RINGS[1:]))                # kule yukarı doğru daralır
    assert TIP > 10 and BASE < GROUND and halfw(0) + 12 < 315                        # dar ekranda kule pencerenin içinde
    for (t, (y0, y1)), nxt in zip(zip(STOPS, BANDS), BANDS[1:] + [None]):
        assert ty(t) < y0 < y1                                                       # her koni aşağı, kendi katmanına bakar
        assert nxt is None or nxt[1] <= y0 + 0.01                                    # uzak katman daha yukarıda
    assert T_SLAT + len(SLATS) * 0.1 + 0.6 <= T_CORE + 0.4 and T_CLIMB[-1] + CLIMB + 2.5 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "seyir-kulesi-header.svg"), build())
