# -*- coding: utf-8 -*-
"""minimalev.com başlık animasyonunun üreteci.

Sayfada anlatılan hizmet akışı dört durak olarak soldan sağa oynar:

  1. İhtiyaç formu     telefonda form doldurulur, gönderilir
  2. Online randevu    takvimden gün seçilir, görüntülü görüşme başlar
  3. 3D inceleme       oda izometrik olarak kurulur: döşeme, duvarlar, çıtalı
                       duvar, kapı, sonra mobilyalar tek tek yerine oturur
  4. Kişiye özel sayfa plan, ölçülü kesit ve görsel bir sayfada teslim edilir

Oda, sayfadaki teslim örneğinin (oturma odası) eskizidir. Ölçüler sayfadaki
kesit çizimlerindeki kotlardan alındı (cm): uzun duvar 522 (300 + 30 + 10 + 30
+ 70 + 19 + 44 + 19), kısa duvar 340 (251 çıtalı + 89), yükseklik 267 (60 + 30
+ 30 + 30 + 117), tablolar 30'ar, niş 44. Mobilyaların yeri aynı teslimin
izometrik görünüşünden yaklaşık alındı; mobilya ölçüleri tipik ölçülerdir.

Çizimde ölçü yazılmaz; teslim sayfasındaki kesitte yalnızca ölçü çizgisi durur.

Dar ekranda 1, 2 ve 4. duraklar sırası gelince ortada belirir, sonra yerini
odaya bırakır; hareketsiz durumda oda görünür.

Kullanım:  python motion/minimalev-header.py     -> motion/minimalev-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(2019)
NS = "mmv"

# ------------------------------------------------------------------ odanın ölçüleri (cm, sayfadaki kesitlerden)
LONG = [300, 30, 10, 30, 70, 19, 44, 19]             # uzun duvar boyunca kotlar (köşeden başlayarak)
SHORT = [251, 89]                                    # kısa duvar: çıtalı kaplama, kapı bölümü
HEIGHTS = [117, 30, 30, 30, 60]                      # yükseklik boyunca kotlar
L, WD, HR = sum(LONG), sum(SHORT), sum(HEIGHTS)
PICS = [(300, 330), (340, 370)]                      # iki tablo (uzun duvarda, köşeden uzaklık)
NICHE = (L - 19 - 44, L - 19)                        # kemerli niş
SLATS = SHORT[0]
DOOR = (258, 338, 205)                               # kapı: kısa duvarda başlangıç, bitiş, yükseklik

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
S = 0.44                                             # cm -> çizim birimi
C30, S30 = math.cos(math.radians(30)), 0.5
CXR = 600 + (L - WD) / 2 * C30 * S                   # arka köşenin x'i: oda şeridin ortasına gelsin
Y0 = 34 + HR * S                                     # arka köşenin döşeme kotu
LABEL_Y = 384
STN = {1: 120, 2: 300, 3: 600, 4: 1010}              # durakların ekseni
LABELS = {1: ("ihtiyaç formu", "needs form"), 2: ("online randevu", "online appointment"),
          3: ("3D inceleme", "3D review"), 4: ("kişiye özel sayfa", "personal page")}


def iso(u, v, z=0.0):
    """u: uzun duvar boyunca, v: kısa duvar boyunca, z: yükseklik (cm) -> çizim noktası."""
    return CXR + (v - u) * C30 * S, Y0 + (u + v) * S30 * S - z * S


def poly(points, close=True):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in points) + ("Z" if close else "")


def box(u0, u1, v0, v1, z0, z1):
    """Görünen üç yüzüyle kutu: üst, sol ön (u = u1), sağ ön (v = v1)."""
    return (poly([iso(u0, v0, z1), iso(u1, v0, z1), iso(u1, v1, z1), iso(u0, v1, z1)])
            + poly([iso(u1, v0, z1), iso(u1, v1, z1), iso(u1, v1, z0), iso(u1, v0, z0)])
            + poly([iso(u0, v1, z1), iso(u1, v1, z1), iso(u1, v1, z0), iso(u0, v1, z0)]))


# ------------------------------------------------------------------ zamanlama (sn)
T = 17.4
D0 = 1.4
T1, T2, T3, T4 = 0.3, 2.8, 5.4, 10.8                 # dört durağın başlangıcı
T_FURN = 7.4
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 15.6, 16.0, 16.1, 16.4, 16.8
M_OUT = {1: 2.5, 2: 5.0, 4: 13.5}                    # dar ekranda durağın ortadan çekildiği an

A = kit.Moves(NS, T, T_RESET)
p = A.p


def label(n):
    tr, en = LABELS[n]
    x = STN[n]
    return (f'<g class="fade" style="--d:{pc(0.2 + n * 0.1)}s">' + text(x - len(tr) * 3.6 - 17, LABEL_Y, str(n), "no")
            + text(x - len(tr) * 3.6, LABEL_Y, tr, "lb", en) + "</g>")


def veil(n):
    """Dar ekranda durak ortaya geldiğinde arkasındaki odayı örten kâğıt (geniş ekranda yok)."""
    return f'<rect class="veil" x="{STN[n] - 315}" y="0" width="630" height="{H}"/>'


# ------------------------------------------------------------------ 1. ihtiyaç formu
def station_form():
    x0, y0, w, h = STN[1] - 52, 108, 104, 200
    o = [f'<g class="stn s1">{veil(1)}']
    o.append(f'<g class="fade" style="--d:.2s"><rect class="frame" x="{x0}" y="{y0}" width="{w}" height="{h}" rx="13"/>'
             f'<path class="ink h" d="M{x0 + 38} {y0 + 10}h28"/></g>')
    rows = ""
    for k in range(4):                                 # dört alan sırayla dolar
        y = y0 + 34 + k * 31
        rows += f'<path class="hint" d="M{x0 + 14} {y}h{26 + 8 * (k % 2)}"/><rect class="field" x="{x0 + 14}" y="{y + 5}" width="76" height="15" rx="2"/>'
        rows += (f'<path class="fill {A.cls("growx", T1 + 0.35 + k * 0.32, 0.3)}" d="M{x0 + 19} {y + 12.5}h{44 - 9 * (k % 3)}"/>'
                 f'<g transform="translate({x0 + 82} {y + 12.5})"><path class="tick {A.cls("pop", T1 + 0.6 + k * 0.32, 0.25)}" d="M-3 .2l2.2 2.4l3.9 -5"/></g>')
    o.append(f'<g class="fade" style="--d:.4s">{rows}</g>')
    o.append(dyn(f'<rect class="btn {A.cls("show", T1 + 1.8, 0.3)}" x="{x0 + 14}" y="{y0 + 164}" width="76" height="19" rx="9.5"/>'))
    o.append(label(1) + "</g>")
    return o


# ------------------------------------------------------------------ 2. online randevu
def station_meeting():
    cx = STN[2]
    o = [f'<g class="stn s2">{veil(2)}']
    # takvim: bir gün seçilir
    kx, ky = cx - 38, 82
    days = "".join(kit.circ(kx + 12 + c * 13, ky + 24 + r * 11, 1.5) for r in range(3) for c in range(5))
    o.append(f'<g class="fade" style="--d:.5s"><rect class="frame" x="{kx}" y="{ky}" width="76" height="58" rx="5"/>'
             f'<path class="ink h" d="M{kx} {ky + 13}h76M{kx + 18} {ky - 4}v8M{kx + 58} {ky - 4}v8"/><path class="dot" d="{days}"/></g>')
    o.append(dyn(f'<circle class="pick {A.cls("pop", T2 + 0.5, 0.3)}" cx="{kx + 12 + 3 * 13}" cy="{ky + 24 + 11}" r="5.2"/>'))
    # görüntülü görüşme: iki kişi
    wx, wy, ww, wh = cx - 88, 152, 176, 116
    o.append(f'<g class="fade" style="--d:.6s"><rect class="frame" x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="7"/>'
             f'<path class="ink h" d="M{wx + 8} {wy + 12}h{ww - 16}v{wh - 34}h{-(ww - 16)}ZM{cx} {wy + 12}v{wh - 34}"/>'
             f'<path class="dot" d="{kit.circ(cx - 14, wy + wh - 11, 3.2)}{kit.circ(cx, wy + wh - 11, 3.2)}{kit.circ(cx + 14, wy + wh - 11, 3.2)}"/></g>')
    people = ""
    for k, px in enumerate((cx - 40, cx + 40)):
        bust = kit.circ(px, wy + 44, 11) + f"M{px - 24} {wy + 94}q2 -30 24 -32q22 2 24 32"
        people += f'<path class="who {A.cls("show", T2 + 1.2 + k * 0.25, 0.4)}" d="{bust}"/>'
    o.append(dyn(people, f'<path class="tlk {A.cls("show", T2 + 1.8, 0.4)}" d="M{cx - 18} {wy + 36}q-6 6 0 12M{cx + 18} {wy + 36}q6 6 0 12"/>'))
    o.append(label(2) + "</g>")
    return o


# ------------------------------------------------------------------ 3. izometrik oda
def chair(u0, v0, back_near):
    seat = box(u0, u0 + 34, v0, v0 + 34, 0, 44)
    back = box(u0 + 29, u0 + 34, v0, v0 + 34, 44, 84) if back_near else box(u0, u0 + 5, v0, v0 + 34, 44, 84)
    return (back + seat) if not back_near else (seat + back)


def sofa(u0, u1, v0, v1, back_near):
    base = box(u0, u1, v0, v1, 0, 38)
    arms = box(u0, u0 + 18, v0, v1, 38, 56) + box(u1 - 18, u1, v0, v1, 38, 56)
    cushion = poly([iso((u0 + u1) / 2, v0 + (0 if back_near else 20), 38), iso((u0 + u1) / 2, v1 - (20 if back_near else 0), 38)], False)
    if back_near:
        return base + arms + cushion + box(u0, u1, v1 - 20, v1, 38, 78)
    return base + box(u0, u1, v0, v0 + 20, 38, 78) + arms + cushion


def room():
    o = [f'<g class="rm">']
    floor = poly([iso(0, 0), iso(L, 0), iso(L, WD), iso(0, WD)])
    boards = "".join(poly([iso(0, v), iso(L, v)], False) for v in range(42, WD, 42))
    wall_l = poly([iso(0, 0), iso(L, 0), iso(L, 0, HR), iso(0, 0, HR)])
    wall_r = poly([iso(0, 0), iso(0, WD), iso(0, WD, HR), iso(0, 0, HR)])
    thick = (poly([iso(L, 0, HR), iso(L, -12, HR), iso(-12, -12, HR), iso(-12, WD, HR), iso(0, WD, HR)], False)
             + poly([iso(L, -12, HR), iso(L, -12, 0), iso(L, 0, 0)], False) + poly([iso(-12, WD, HR), iso(-12, WD, 0), iso(0, WD, 0)], False))
    # hareketsiz iskelet: döşemenin izi (yüklenince görünür)
    o.append(draw_path("ink h", floor, 0.3, 0.9))
    parts = [f'<path class="wall {A.cls("show", T3, 0.4)}" d="{floor}"/><path class="brd {A.cls("show", T3 + 0.2, 0.5)}" d="{boards}"/>',
             f'<g class="{A.cls("grow", T3 + 0.5, 0.6)}"><path class="wall" d="{wall_l}{wall_r}"/><path class="ink" d="{thick}"/></g>']
    # duvarlardaki öğeler: çıtalı kaplama, kapı, tablolar, niş
    slat_bg = poly([iso(0, 0), iso(0, SLATS), iso(0, SLATS, HR), iso(0, 0, HR)])
    slats = "".join(poly([iso(0, v), iso(0, v, HR)], False) for v in range(6, SLATS, 10))
    d0, d1, dh = DOOR
    door = poly([iso(0, d0), iso(0, d0, dh), iso(0, d1, dh), iso(0, d1)], False) + poly([iso(0, d1), iso(58, d1 - 34), iso(58, d1 - 34, dh), iso(0, d1, dh)])
    pics = "".join(poly([iso(a, 0, 150), iso(b, 0, 150), iso(b, 0, 210), iso(a, 0, 210)]) for a, b in PICS)
    n0, n1 = NICHE
    nm = (n0 + n1) / 2
    arch = (f"M{f(iso(n0, 0)[0])} {f(iso(n0, 0)[1])}L{f(iso(n0, 0, 178)[0])} {f(iso(n0, 0, 178)[1])}"
            f"Q{f(iso(nm, 0, 214)[0])} {f(iso(nm, 0, 214)[1])} {f(iso(n1, 0, 178)[0])} {f(iso(n1, 0, 178)[1])}L{f(iso(n1, 0)[0])} {f(iso(n1, 0)[1])}")
    parts.append(f'<g class="{A.cls("show", T3 + 1.1, 0.5)}"><path class="top" d="{slat_bg}"/><path class="slat" d="{slats}"/></g>')
    parts.append(f'<path class="bx {A.cls("show", T3 + 1.4, 0.4)}" d="{door}"/>')
    parts.append(f'<g class="{A.cls("show", T3 + 1.6, 0.4)}"><path class="top" d="{arch}Z"/><path class="fur" d="{arch}"/><path class="bx" d="{pics}"/></g>')
    # mobilyalar: uzaktan yakına sırayla yerine oturur
    rug = poly([iso(255, 112), iso(425, 112), iso(425, 245), iso(255, 245)])
    table = "".join(box(a, a + 5, b, b + 5, 0, 72) for a in (75, 155) for b in (45, 200)) + box(75, 160, 45, 205, 72, 77)
    far_chairs = "".join(chair(38, v, False) for v in (52, 108, 164))
    near_chairs = "".join(chair(165, v, True) for v in (52, 108, 164))
    plant_pot = box(438, 458, 104, 124, 0, 28)             # kanepenin ucuyla niş arasında, boş döşemede
    px, py = iso(448, 114, 28)
    leaves = "".join(f"M{f(px)} {f(py)}q{dx * 0.4} {-h * 0.7} {dx} {-h}" for dx, h in ((-11, 30), (-4, 40), (4, 42), (12, 31), (17, 20)))
    side = box(466, 496, 214, 244, 0, 42)
    furn = [("rug", f'<path class="top" d="{rug}"/><path class="fur" d="{rug}"/>'),
            ("bx", far_chairs), ("bx", table), ("bx", near_chairs), ("bx", sofa(245, 430, 4, 92, False)),
            ("bx", plant_pot + leaves), ("bx", sofa(255, 430, 250, 338, True)), ("bx", side)]
    for k, (cls, d) in enumerate(furn):
        body = d if cls == "rug" else f'<path class="bx" d="{d}"/>'
        parts.append(f'<g class="{A.cls("drop", T_FURN + k * 0.36, 0.4)}">{body}</g>')
    o.append(dyn(*parts))
    o.append(label(3) + "</g>")
    return o


# ------------------------------------------------------------------ 4. kişiye özel sayfa
def station_page():
    x0, y0, w, h = STN[4] - 126, 100, 252, 206
    o = [f'<g class="stn s4">{veil(4)}']
    o.append(f'<g class="fade" style="--d:.8s"><rect class="frame" x="{x0}" y="{y0}" width="{w}" height="{h}" rx="7"/>'
             f'<path class="ink h" d="M{x0} {y0 + 20}h{w}M{x0 + 58} {y0 + 10}h{w - 74}"/>'
             f'<path class="dot" d="{kit.circ(x0 + 14, y0 + 10, 3)}{kit.circ(x0 + 26, y0 + 10, 3)}{kit.circ(x0 + 38, y0 + 10, 3)}"/></g>')
    # plan: oda ve mobilyalar aynı ölçekte
    px, py, k = x0 + 14, y0 + 40, 102 / L
    def pr(u0, u1, v0, v1):
        return f"M{f(px + u0 * k)} {f(py + v0 * k)}h{f((u1 - u0) * k)}v{f((v1 - v0) * k)}h{f(-(u1 - u0) * k)}Z"
    plan = pr(0, L, 0, WD) + pr(245, 430, 4, 92) + pr(255, 430, 250, 338) + pr(75, 160, 45, 205) + pr(255, 425, 112, 245)
    # kesit: çıtalı duvar, kapı ve üstünde ölçü çizgisi
    sx, sy, k2 = x0 + 132, y0 + 106, 106 / WD
    sec = f"M{f(sx - 3)} {f(sy)}h{f(WD * k2 + 6)}M{f(sx)} {f(sy)}v{f(-HR * k2)}h{f(WD * k2)}v{f(HR * k2)}"
    sec += f"M{f(sx + DOOR[0] * k2)} {f(sy)}v{f(-DOOR[2] * k2)}h{f((DOOR[1] - DOOR[0]) * k2)}v{f(DOOR[2] * k2)}"
    lines = "".join(f"M{f(sx + v * k2)} {f(sy)}v{f(-HR * k2)}" for v in range(6, SLATS, 20))
    dim = (f"M{f(sx)} {f(sy - HR * k2 - 7)}h{f(WD * k2)}" + "".join(f"M{f(sx + v * k2 - 2.5)} {f(sy - HR * k2 - 4.5)}l5 -5" for v in (0, SLATS, WD)))
    # görsel: kanepe ve iki tablo
    rx, ry = x0 + 14, y0 + 122
    render = (f"M{rx} {ry + 62}h224M{rx + 60} {ry + 62}v-22h96v22M{rx + 60} {ry + 46}h96M{rx + 68} {ry + 40}v-9h80v9"
              f"M{rx + 86} {ry + 8}h18v20h-18ZM{rx + 112} {ry + 8}h18v20h-18ZM{rx + 188} {ry + 62}v-14M{rx + 188} {ry + 48}q-9 -12 -12 -20M{rx + 188} {ry + 48}q2 -15 8 -22M{rx + 188} {ry + 48}q9 -8 15 -10")
    o.append(dyn(f'<g class="{A.cls("pop", T4 + 0.5, 0.35)}"><rect class="thumb" x="{px - 5}" y="{py - 6}" width="112" height="{f(WD * k + 12)}"/><path class="fur" d="{plan}"/></g>',
                 f'<g class="{A.cls("pop", T4 + 0.85, 0.35)}"><rect class="thumb" x="{f(sx - 7)}" y="{py - 6}" width="{f(WD * k2 + 14)}" height="{f(WD * k + 12)}"/>'
                 f'<path class="fur" d="{sec}"/><path class="slat" d="{lines}"/><path class="dim" d="{dim}"/></g>',
                 f'<g class="{A.cls("pop", T4 + 1.2, 0.35)}"><rect class="thumb" x="{rx - 5}" y="{ry - 2}" width="234" height="72"/><path class="fur" d="{render}"/></g>',
                 f'<g transform="translate({x0 + w - 4} {y0 + 2})"><g class="{A.cls("pop", T4 + 1.8, 0.35)}"><circle class="okb" r="11"/><path class="okt" d="M-4.6 .3l3.4 3.6l6 -7.6"/></g></g>'))
    o.append(label(4) + "</g>")
    return o


def arrows():
    o = []
    for k, (x0, x1, t) in enumerate(((STN[1] + 62, STN[2] - 96, T2 - 0.4), (STN[2] + 96, 436, T3 - 0.4), (772, STN[4] - 134, T4 - 0.4))):
        d = f"M{x0} 214H{x1}M{x1 - 6} 209l6 5l-6 5"
        o.append(f'<path class="arw fade" d="{d}" style="--d:{pc(0.9 + k * 0.1)}s"/>'
                 + dyn(f'<path class="arw hot {A.cls("show", t, 0.3)}" d="{d}"/>'))
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    mob = ""
    for n, t0 in ((1, T1), (2, T2), (4, T4)):
        a, b = max(0.0, t0 - 0.3), M_OUT[n]
        mob += (f"@keyframes {NS}-m{n}{{0%,{p(a)}%{{opacity:0}}{p(a + 0.3)}%,{p(b)}%{{opacity:1}}{p(b + 0.3)}%,100%{{opacity:0}}}}"
                f".{NS} .s{n}{{transform:translateX({600 - STN[n]}px);opacity:0;animation:{NS}-m{n} {loop}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .frame{{fill:var(--paper);stroke:var(--ink);stroke-width:1.7}}
.{NS} .veil{{display:none;fill:var(--paper)}}
.{NS} .hint{{fill:none;stroke:var(--ink3);stroke-width:2;stroke-linecap:round}}
.{NS} .field{{fill:none;stroke:var(--ink2);stroke-width:1}}
.{NS} .fill{{fill:none;stroke:var(--ink);stroke-width:2.2;stroke-linecap:round}}
.{NS} .tick{{fill:none;stroke:var(--hot);stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .btn{{fill:var(--hot)}}
.{NS} .dot{{fill:var(--ink3)}}
.{NS} .pick{{fill:var(--hot)}}
.{NS} .who{{fill:var(--paper);stroke:var(--ink);stroke-width:1.5;stroke-linecap:round}}
.{NS} .tlk{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .wall{{fill:var(--paper);stroke:var(--ink);stroke-width:1.5;stroke-linejoin:round}}
.{NS} .brd{{fill:none;stroke:var(--ink3);stroke-width:.8;stroke-opacity:.7}}
.{NS} .bx{{fill:var(--paper);stroke:var(--ink);stroke-width:1.25;stroke-linejoin:round;stroke-linecap:round}}
.{NS} .slat{{fill:none;stroke:var(--hot);stroke-width:1.1}}
.{NS} .thumb{{fill:var(--paper);stroke:var(--ink3);stroke-width:1}}
.{NS} .dim{{fill:none;stroke:var(--hot);stroke-width:1.1;stroke-linecap:round}}
.{NS} .okb{{fill:var(--hot)}}
.{NS} .okt{{fill:none;stroke:var(--paper);stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .arw{{fill:none;stroke:var(--ink3);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .arw.hot{{stroke:var(--hot);stroke-width:1.9}}
.{NS} .no{{font-size:13px;font-weight:600;fill:var(--hot)}}
.{NS} .lb{{font-size:12.5px;fill:var(--ink2)}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{A.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .no{{font-size:15.5px}}.{NS} .lb{{font-size:15px}}}}
@media (max-width:768px){{{mob}.{NS} .veil{{display:block}}.{NS} .arw{{display:none}}{kit.base_css_mobile(NS)}.{NS} .frame{{stroke-width:2.2}}.{NS} .wall{{stroke-width:2}}.{NS} .bx{{stroke-width:1.7}}.{NS} .slat{{stroke-width:1.5}}.{NS} .who{{stroke-width:2}}.{NS} .no{{font-size:19px}}.{NS} .lb{{font-size:18px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = arrows() + room() + station_form() + station_meeting() + station_page()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check():
    assert (L, WD, HR) == (522, 340, 267)                          # sayfadaki kesitlerin toplamları
    assert SLATS + SHORT[1] == WD and DOOR[0] >= SLATS and DOOR[1] <= WD
    assert all(0 < a < b < L for a, b in PICS) and PICS[0][0] == LONG[0] and NICHE[1] - NICHE[0] == 44
    xs = [iso(u, v, z)[0] for u in (0, L) for v in (0, WD) for z in (0, HR)]
    ys = [iso(u, v, z)[1] for u in (0, L) for v in (0, WD) for z in (0, HR)]
    assert abs((min(xs) + max(xs)) / 2 - 600) < 1 and min(ys) > 20 and max(ys) < LABEL_Y - 24      # oda ortada ve şeride sığar
    assert 285 + 10 < min(xs) and max(xs) < 915 - 10                                              # dar ekranda oda pencerenin içinde
    assert STN[2] + 96 < min(xs) and max(xs) < STN[4] - 126                                       # duraklar odaya değmez
    assert T1 < T2 < T3 < T_FURN < T4 and T_FURN + 8 * 0.36 + 0.4 < T4 and M_OUT[4] + 0.6 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "minimalev-header.svg"), build())
