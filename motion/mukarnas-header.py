# -*- coding: utf-8 -*-
"""Günışığı ve Akustik Performansına Mukarnasın Etkisi başlık animasyonunun üreteci.

Ortada, köşeden bakışla kubbe geçiş elemanı: kubbe kasnağı, altındaki niş dizisi
ve kademe kademe daralan mukarnas hücreleri (sayfadaki parametrik model görseli).
Soldan kubbedeki ışık gözlerinden gelen ışık, sağdan konuşan birinin sesi gelir.

  1. Orijinal mukarnas: ışık hücrelere çarpar, ses hücrelerde saçılır.
  2. Arama: dört değişken aralığında gezer; hücre yüksekliği ve hücre sayısı
     sayfadaki varyasyon görselindeki değerlerden geçer (21 / 29 cm, 7 / 9).
  3. Akustik hedefli optimizasyonun sonucu yazılır: C50 1.337 -> 1.499 dB.
  4. Günışığı hedefli optimizasyon: hücreler kısalır, ışık mekâna doğrudan
     ulaşır: DA %21.81 -> %35.04.

Sayılar sayfadakilerdir: değişken aralıkları ve orijinal değerler, DA, C50.
Çubuklar sıfırdan başlar ve değerlerle orantılıdır.

Sayfada yazmayan, kaynağı başka olanlar:
  - Günışığı optimizasyonunda hücrelerin kısaldığı, projenin yayımlanmış
    makalesinden (METU JFA 41/2) alındı: günışığını artıran testte a = 14 cm,
    b = 7 çıkmış. Son karedeki mukarnas bu oranla çizilir; değer yazılmaz.
    Sayfadaki %35.04'ü veren çözümün değişken değerleri bilinmiyor.
  - Akustik optimumun geometrisi bilinmiyor; bu yüzden akustik sonuç yazılırken
    mukarnasın biçimi değişmez.
  - Işık ve ses çizgileri şemadır: ışık 45 derece gelir, ses kaynağından
    yayılan yaylar mukarnas yüzüne yönelir.

Kullanım:  python motion/mukarnas-header.py     -> motion/mukarnas-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(2181)
NS = "mmk"

# ------------------------------------------------------------------ sayfadaki sayılar
VARS = [("HY", 10, 50, 25, " cm"), ("HS", 7, 9, 8, ""), ("HC", 5, 8, 7, " cm"), ("HD", 1, 3, 2, " cm")]   # kod, en az, en çok, orijinal
HY_VAR, HS_VAR = (21, 29), (7, 9)       # varyasyon görselindeki değerler
DA = (21.81, 35.04)                     # günışığı otonomisi (%): orijinal, optimize
C50 = (1.337, 1.499)                    # konuşma anlaşılabilirliği (dB): orijinal, optimize
OPT_HY, OPT_HS = 14, 7                  # makaledeki günışığı testi; yalnızca son karenin oranı için

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
CX, TY, WT = 600, 96, 232               # mukarnas alanının ekseni, üst kotu, üst genişliği
H0 = 32                                 # orijinal hücre yüksekliğinin (25 cm) çizimdeki boyu
RX0, RX1, RYE, RYC = 90, 1110, -30, 170       # kubbe kasnağı: uçlar ve denetim noktası
RING = (-15, 0, 21)                     # kasnağın üst ve alt çizgisi, niş dizisinin eşiği
RAYS = [212, 244, 276, 308, 340]        # ışık çizgilerinin şeridin üst kenarındaki x'leri
OCULI = [(408, 14), (462, 30), (528, 16), (600, 34), (672, 16), (738, 30), (792, 14)]     # kubbe yüzeyindeki ışık gözleri
Y_TIP = 286                             # mekâna ulaşan ışığın ok ucu
SRC = (1034, 216)                       # ses kaynağı (ağız)
ARC_R = [60, 112, 164, 216, 268, 320]
ARC_A = (168, 198)                      # yayların açıklığı (derece): mukarnasın sağ yüzüne
BAR_L = 150                             # optimize değerin çubuk boyu
BX_L, BX_R, BY = 300, 668, 304          # sonuç bloklarının sol kenarları ve üst satırı
PX, PY, P_STEP, TRACK = 64, 152, 40, 150      # değişken paneli

# ------------------------------------------------------------------ zamanlama (sn)
T = 17.8
D0 = 2.0
T_LIGHT, T_SOUND = 0.3, 1.7             # orijinalde ışık ve ses
T_C0 = 3.4                              # arama başlar
T_HY = (3.6, 4.3, 4.9, 5.9, 6.3, 6.9)   # 25 -> 21 (bekle) -> 29 (bekle) -> 25
T_HS = (7.0, 7.7, 8.4)                  # 8 -> 7, 7 -> 9, 9 -> 8 geçişlerinin başı
FADE = 0.3
T_C1 = 8.8
T_AC = 9.0                              # akustik sonuç
T_DL = 10.9                             # günışığı sonucu: hücreler kısalır
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 16.0, 16.4, 16.5, 16.8, 17.2

A = kit.Moves(NS, T, T_RESET)
p = A.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ geometri
def ring_y(x, off=0.0):
    t = (x - RX0) / (RX1 - RX0)
    return RYE + (RYC - RYE) * 2 * t * (1 - t) + off


def tiers(n, h):
    """n hücreli üst sıradan tek hücreye inen kademeler: (sol, genişlik, üst, yükseklik)."""
    w = WT / n
    return [[(CX - (n - k) * w / 2 + j * w, w, TY + k * h, h) for j in range(n - k)] for k in range(n)]


def arch(x0, w, yt, h, inset=0.0):
    """Sivri kemerli hücrenin köşe ve denetim noktaları."""
    drop = min(6.0, 0.2 * h) if inset else 0.0
    xa, xb, xc = x0 + inset, x0 + w - inset, x0 + w / 2
    yb = yt + h - (2.5 if inset else 0)
    ys = yt + 0.5 * h + (1.5 if inset else 0)
    return xa, xb, xc, yb, ys, yt + 0.16 * h + drop, yt + drop


def cell_d(c, inset=0.0, r=0.3):
    xa, xb, xc, yb, ys, yk, ya = arch(*c, inset)
    j = lambda v: f(kit.jit(v, r))                    # noqa: E731
    d = f"M{j(xa)} {j(yb)}L{j(xa)} {j(ys)}Q{j(xa)} {j(yk)} {j(xc)} {j(ya)}Q{j(xb)} {j(yk)} {j(xb)} {j(ys)}L{j(xb)} {j(yb)}"
    return d if inset else d + "Z"


def cell_poly(c, steps=8):
    """Hücre konturu, ışık çizgileriyle kesiştirmek için çokgen olarak."""
    xa, xb, xc, yb, ys, yk, ya = arch(*c)
    pts = [(xa, yb), (xa, ys)]
    for (ax, ay), kx, (bx, by) in (((xa, ys), xa, (xc, ya)), ((xc, ya), xb, (xb, ys))):    # sol ve sağ omuz
        for k in range(1, steps + 1):
            t = k / steps
            pts.append(((1 - t) ** 2 * ax + 2 * t * (1 - t) * kx + t * t * bx,
                        (1 - t) ** 2 * ay + 2 * t * (1 - t) * yk + t * t * by))
    return pts + [(xb, yb)]


def first_hit(x0, cells):
    """(x0, 0)'dan 45 derece inen ışığın hücrelere ilk değdiği nokta; değmiyorsa None."""
    best = None
    for c in cells:
        pts = cell_poly(c)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            den = (x2 - x1) - (y2 - y1)                # ışık: x = x0 + s, y = s
            if abs(den) < 1e-9:
                continue
            u = (x0 - x1 + y1) / den
            if 0.0 <= u <= 1.0:
                s = y1 + u * (y2 - y1)
                if s > 0 and (best is None or s < best):
                    best = s
    return None if best is None else (x0 + best, best)


G0 = [c for row in tiers(VARS[1][3], H0) for c in row]                       # orijinal: 8 hücre, 25 cm
K_OPT = OPT_HY / VARS[0][3]                                                    # son karede kademe yüksekliği oranı
G1 = [c for row in tiers(OPT_HS, H0 * K_OPT) for c in row]


# ------------------------------------------------------------------ parçalar
def arrow(x, y, dx, dy, size=6.5):
    """(x, y) ucunda, (dx, dy) yönünde küçük ok başı."""
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    out = ""
    for sgn in (1, -1):
        ca, sa = math.cos(math.radians(152 * sgn)), math.sin(math.radians(152 * sgn))
        out += f"M{f(x)} {f(y)}l{f((ux * ca - uy * sa) * size)} {f((ux * sa + uy * ca) * size)}"
    return out


def dome():
    o = []
    for k, off in enumerate(RING):
        d = f"M{RX0} {f(RYE + off)}Q{CX} {f(RYC + off)} {RX1} {f(RYE + off)}"
        o.append(draw_path("ink" + (" h" if k == 2 else ""), d, 0.1 + k * 0.12, 1.1))
    niches = ""
    for i in range(17):                                # kubbe altı mukarnasları: kasnağın altında niş dizisi
        xc = 250 + i * 43.75
        xl, xr = xc - 13.5, xc + 13.5
        niches += (f"M{f(xl)} {f(ring_y(xl, RING[2]))}L{f(xl)} {f(ring_y(xl) + 9)}"
                   f"Q{f(xc)} {f(ring_y(xc) - 2)} {f(xr)} {f(ring_y(xr) + 9)}L{f(xr)} {f(ring_y(xr, RING[2]))}")
    o.append(f'<path class="fur fade" d="{niches}" style="--d:.7s"/>')
    eyes = ""
    for x, y in OCULI:                                 # kubbedeki ışık gözleri
        eyes += "M" + "L".join(f"{f(x + 6.5 * math.cos(math.radians(a)))} {f(y + 6.5 * math.sin(math.radians(a)))}" for a in range(0, 360, 60)) + "Z"
    o.append(f'<path class="fur fade" d="{eyes}" style="--d:.9s"/>')
    # duvarların üst çizgisi ve köşe
    o.append(draw_path("ink h", seg(CX - WT / 2, TY, 286, TY, 0.4, 0, 0.6), 0.5, 0.7))
    o.append(draw_path("ink h", seg(CX + WT / 2, TY, 914, TY, 0.4, 0, 0.6), 0.5, 0.7))
    o.append(draw_path("ink h", seg(CX, TY, CX, 408, 0.4, 0, 0.6), 0.6, 0.9))
    return o


def field(cls, n, h, stagger=False):
    """Bir mukarnas alanı: kademeler, her hücre dış kemer + iç oyuk."""
    o = [f'<g class="fld {cls}">']
    for k, row in enumerate(tiers(n, h)):
        outer = "".join(cell_d(c) for c in row)
        inner = "".join(cell_d(c, 4.2) for c in row)
        wrap = f'<g class="fade" style="--d:{pc(0.8 + k * 0.09)}s">' if stagger else "<g>"
        o.append(f'{wrap}<path class="cl" d="{outer}"/><path class="ci" d="{inner}"/></g>')
    o.append("</g>")
    return "".join(o)


def light(cells, t0, final):
    """Işık çizgileri: hücreye değen yansır, değmeyen mekâna iner."""
    o = []
    for i, x0 in enumerate(RAYS):
        t = t0 + i * 0.12
        hit = first_hit(x0, cells)
        end = hit or (x0 + Y_TIP, Y_TIP)
        o.append(f'<path class="ray {A.cls("draw", t, 0.6)}" pathLength="1" d="M{f(x0 - 8)} -8L{f(end[0])} {f(end[1])}"/>')
        if hit:                                        # düşey yüzden aşağı doğru yansıma
            tip = (hit[0] - 24, hit[1] + 24)
            o.append(f'<circle class="hit {A.cls("pop", t + 0.55, 0.25)}" cx="{f(hit[0])}" cy="{f(hit[1])}" r="2.6"/>')
            o.append(f'<path class="ray thin {A.cls("show", t + 0.6, 0.3)}" d="M{f(hit[0])} {f(hit[1])}L{f(tip[0])} {f(tip[1])}{arrow(*tip, -1, 1, 5.5)}"/>')
        else:
            o.append(f'<path class="ray {A.cls("show", t + 0.55, 0.2)}" d="{arrow(*end, 1, 1)}"/>')
    tips = [(x0 + Y_TIP, Y_TIP) for x0 in RAYS if not first_hit(x0, cells)]
    if tips:                                           # doğrudan inen ışığın mekânda bıraktığı leke
        xs = [q[0] for q in tips]
        mid = (min(xs) + max(xs)) / 2
        pool = kit.blob([(min(xs) - 22, Y_TIP - 12), (mid, Y_TIP - 17), (max(xs) + 18, Y_TIP - 12),
                         (max(xs) + 26, Y_TIP + 6), (mid, Y_TIP + 11), (min(xs) - 16, Y_TIP + 7)], 0.8, 1.6)
        o.insert(0, f'<path class="top {A.cls("show", t0 + 0.9, 0.5)}" d="{pool}"/>')
    return "".join(o) if final else f'<g class="{A.cls("hide", T_C0 - 0.15, FADE)}">' + "".join(o) + "</g>"


def arc_d(r, a0=ARC_A[0], a1=ARC_A[1], c=SRC):
    x0, y0 = c[0] + r * math.cos(math.radians(a0)), c[1] + r * math.sin(math.radians(a0))
    x1, y1 = c[0] + r * math.cos(math.radians(a1)), c[1] + r * math.sin(math.radians(a1))
    return f"M{f(x0)} {f(y0)}A{r} {r} 0 0 1 {f(x1)} {f(y1)}"


def sound(t0, t_end, keep=False):
    """Kaynaktan yayılan yaylar ve mukarnas yüzünde saçılma; t_end'de söner (keep: yaylar kalır)."""
    arcs = "".join(f'<path class="wave {A.cls("show", t0 + k * 0.16, 0.25)}" d="{arc_d(r)}"/>' for k, r in enumerate(ARC_R))
    o = []
    w = WT / VARS[1][3]
    for k in (0, 2, 4, 6):                             # orijinal mukarnasın sağ yüzündeki hücreler
        x, y = CX + (VARS[1][3] - k) * w / 2 + 3, TY + (k + 0.55) * H0
        d = "".join(f"M{f(x + q * 0.25)} {f(y - q)}a{q} {q} 0 0 1 0 {2 * q}" for q in (6, 11))
        o.append(f'<path class="wave thin {A.cls("pop", t0 + 0.75 + k * 0.05, 0.3)}" d="{d}"/>')
    hide = A.cls("hide", t_end, FADE)
    if keep:
        return f'<g class="soft">{arcs}</g><g class="{hide}">' + "".join(o) + "</g>"
    return f'<g class="{hide}">{arcs}' + "".join(o) + "</g>"


def speaker():
    x, y = SRC[0] + 18, SRC[1] - 6                    # baş
    o = [f'<g class="fade" style="--d:1.1s"><circle class="ink" cx="{x}" cy="{y}" r="11"/>',
         f'<path class="ink" d="M{x - 26} {y + 92}Q{x - 25} {y + 30} {x} {y + 27}Q{x + 25} {y + 30} {x + 26} {y + 92}"/>',
         f'<path class="wave" d="{arc_d(16, 150, 215)}{arc_d(27, 155, 210)}"/></g>']
    return o


def panel():
    """Dört değişken: kod, aralık, orijinal değerin çentiği; arama sırasında gezen işaret."""
    o = ['<g class="pan fade" style="--d:1s">', text(PX, PY - 32, "4 değişken", "cap", "4 variables")]
    for i, (code, lo, hi, orig, unit) in enumerate(VARS):
        y = PY + i * P_STEP
        o.append(text(PX, y, code, "vc") + text(PX + 30, y, f"{lo} – {hi}{unit}", "vr"))
        ty = y + 13
        ox = PX + TRACK * (orig - lo) / (hi - lo)
        o.append(f'<path class="tk" d="M{PX} {ty}H{PX + TRACK}M{PX} {ty - 4}v8M{PX + TRACK} {ty - 4}v8"/>')
        o.append(f'<path class="tk o" d="M{f(ox)} {ty - 6}v12"/>')
        o.append(f'<path class="scrub s{i}" d="M{PX} {ty}h22"/>')
    o.append("</g>")
    return o


def block(x, title, title_en, vals, fmt, fmt_en, t_opt):
    """Sonuç bloğu: orijinal (çerçeveli) ve optimize (dolu) çubuk, sıfırdan başlar, değerle orantılı."""
    lo = BAR_L * vals[0] / vals[1]
    o = ['<g class="fade" style="--d:1.2s">', text(x, BY, title, "cap", title_en)]
    o.append(f'<rect class="b0" x="{x}" y="{BY + 9}" width="{f(lo)}" height="10"/>')
    o.append(text(x + lo + 7, BY + 18.5, fmt.format(vals[0]), "v0", fmt_en.format(vals[0])))
    o.append("</g>")
    o.append(dyn(f'<rect class="b1 {A.cls("growx", t_opt, 0.7)}" x="{x}" y="{BY + 27}" width="{BAR_L}" height="10"/>',
                 f'<g class="{A.cls("show", t_opt + 0.55, 0.3)}">' + text(x + BAR_L + 7, BY + 36.5, fmt.format(vals[1]), "v1", fmt_en.format(vals[1])) + "</g>"))
    return o


def legend():
    x, y = BX_L, BY + 62
    return [f'<g class="fade" style="--d:1.3s"><rect class="b0" x="{x}" y="{y - 8}" width="9" height="9"/>'
            + text(x + 14, y, "orijinal", "lg", "original")
            + f'<rect class="b1" x="{x + 100}" y="{y - 8}" width="9" height="9"/>'
            + text(x + 114, y, "optimize", "lg", "optimized") + "</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    out = []
    ease = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
    k21, k29 = HY_VAR[0] / VARS[0][3], HY_VAR[1] / VARS[0][3]
    a0, a1, b0, b1, c0, c1 = T_HY
    s7, s9, s8 = T_HS
    # orijinal alan (8 hücre): hücre yüksekliği 21 ve 29 cm'den geçer
    out.append(kf("hy", f"0%,{p(a0)}%{{transform:scaleY(1);{ease}}}", f"{p(a1)}%,{p(b0)}%{{transform:scaleY({pc(k21)});{ease}}}",
                  f"{p(b1)}%,{p(c0)}%{{transform:scaleY({pc(k29)});{ease}}}", f"{p(c1)}%,100%{{transform:scaleY(1)}}"))
    out.append(kf("f8", f"0%,{p(s7)}%{{opacity:1}}", f"{p(s7 + FADE)}%,{p(s8)}%{{opacity:0}}", f"{p(s8 + FADE)}%,{p(T_DL)}%{{opacity:1}}",
                  f"{p(T_DL + FADE)}%,{R0}%{{opacity:0}}", f"{R1}%,100%{{opacity:1}}"))
    # 7 hücreli alan: önce varyasyon olarak görünür, sonda kısalmış haliyle kalır
    out.append(kf("f7", f"0%,{p(s7)}%{{opacity:0}}", f"{p(s7 + FADE)}%,{p(s9)}%{{opacity:1}}", f"{p(s9 + FADE)}%,{p(T_DL)}%{{opacity:0}}",
                  f"{p(T_DL + FADE)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    out.append(kf("f7y", f"0%,{p(T_DL + FADE)}%{{transform:scaleY(1);{ease}}}", f"{p(T_DL + FADE + 0.9)}%,{R0}%{{transform:scaleY({pc(K_OPT)})}}",
                  f"{R1}%,100%{{transform:scaleY(1)}}"))
    out.append(kf("f9", f"0%,{p(s9)}%{{opacity:0}}", f"{p(s9 + FADE)}%,{p(s8)}%{{opacity:1}}", f"{p(s8 + FADE)}%,100%{{opacity:0}}"))
    # değişken panelindeki gezen işaretler: arama boyunca, her biri kendi ritminde
    for i, stops in enumerate(((0.38, 0.1, 0.9, 0.3, 0.7, 0.2), (0.5, 0, 1, 0.5, 0, 1), (0.6, 1, 0.2, 0.8, 0, 0.5), (0.5, 0.9, 0.1, 0.6, 1, 0.3))):
        rows = [f"0%,{p(T_C0)}%{{opacity:0;transform:translateX({pc(stops[0] * (TRACK - 22))}px)}}"]
        for k, s in enumerate(stops):
            t = T_C0 + 0.3 + (T_C1 - T_C0 - 0.6) * k / (len(stops) - 1)
            rows.append(f"{p(t)}%{{opacity:1;transform:translateX({pc(s * (TRACK - 22))}px)}}")
        rows.append(f"{p(T_C1)}%,100%{{opacity:0;transform:translateX({pc(stops[-1] * (TRACK - 22))}px)}}")
        out.append(kf(f"s{i}", *rows))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    scrubs = "".join(f".{NS} .s{i}{{animation:{NS}-s{i} {loop}}}" for i in range(len(VARS)))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .fld{{transform-origin:{CX}px {TY}px}}
.{NS} .cl{{fill:var(--paper);stroke:var(--ink);stroke-width:1.4;stroke-linejoin:round;vector-effect:non-scaling-stroke}}
.{NS} .ci{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round;vector-effect:non-scaling-stroke}}
.{NS} .f8{{opacity:0;animation:{NS}-f8 {loop}}}
.{NS} .f8 .hy{{transform-origin:{CX}px {TY}px;animation:{NS}-hy {loop}}}
.{NS} .f7{{transform:scaleY({pc(K_OPT)});animation:{NS}-f7 {loop},{NS}-f7y {loop}}}
.{NS} .f9{{opacity:0;animation:{NS}-f9 {loop}}}
.{NS} .ray{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .ray.thin{{stroke-width:1.1}}
.{NS} .hit{{fill:var(--hot)}}
.{NS} .wave{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round}}
.{NS} .wave.thin{{stroke-width:1.2}}
.{NS} .soft{{opacity:.55}}
.{NS} .cap{{font-size:12px;fill:var(--ink3)}}
.{NS} .vc{{font-size:13px;font-weight:600;fill:var(--ink)}}
.{NS} .vr{{font-size:12px;fill:var(--ink3)}}
.{NS} .tk{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round}}
.{NS} .tk.o{{stroke:var(--ink);stroke-width:1.6}}
.{NS} .scrub{{fill:none;stroke:var(--hot);stroke-width:3.4;stroke-linecap:round;opacity:0}}
.{NS} .b0{{fill:none;stroke:var(--ink2);stroke-width:1.2}}
.{NS} .b1{{fill:var(--hot);fill-opacity:.85}}
.{NS} .v0{{font-size:12px;fill:var(--ink2)}}
.{NS} .v1{{font-size:13px;font-weight:600;fill:var(--hot)}}
.{NS} .lg{{font-size:11px;fill:var(--ink3)}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{scrubs}
{keyframes()}
{A.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .cap{{font-size:14.5px}}.{NS} .vc{{font-size:15.5px}}.{NS} .vr{{font-size:14px}}.{NS} .v0{{font-size:14px}}.{NS} .v1{{font-size:15.5px}}.{NS} .lg{{font-size:13px}}}}
@media (max-width:768px){{.{NS} .pan{{display:none}}{kit.base_css_mobile(NS)}.{NS} .cl{{stroke-width:1.55}}.{NS} .ci{{stroke-width:1.15}}.{NS} .ray,.{NS} .wave{{stroke-width:2.2}}.{NS} .ray.thin,.{NS} .wave.thin{{stroke-width:1.7}}.{NS} .b0{{stroke-width:1.7}}.{NS} .cap{{font-size:17px}}.{NS} .v0{{font-size:16.5px}}.{NS} .v1{{font-size:18px}}.{NS} .lg{{font-size:15.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = dome()
    n8 = VARS[1][3]
    o.append(dyn(f'<g class="f8"><g class="hy">{field("", n8, H0, True)}</g></g>',
                 field("f7", HS_VAR[0], H0), field("f9", HS_VAR[1], H0)))
    o.append(dyn(light(G0, T_LIGHT, False), light(G1, T_DL + FADE + 0.9, True)))
    o.append(dyn(sound(T_SOUND, T_C0 - 0.15), sound(T_AC, T_DL - 0.15, True)))
    o += speaker()
    o += panel()
    o += block(BX_L, "günışığı · DA", "daylight · DA", DA, "%{:.2f}", "{:.2f}%", T_DL + FADE + 1.5)
    o += block(BX_R, "akustik · C50", "acoustics · C50", C50, "{:.3f} dB", "{:.3f} dB", T_AC + 0.8)
    o += legend()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">'] + o + ["</g></svg>"])


def check():
    assert [v[3] for v in VARS] == [25, 8, 7, 2] and all(v[1] <= v[3] <= v[2] for v in VARS)
    assert all(VARS[0][1] <= v <= VARS[0][2] for v in HY_VAR + (OPT_HY,)) and all(VARS[1][1] <= v <= VARS[1][2] for v in HS_VAR + (OPT_HS,))
    assert DA[1] > DA[0] and C50[1] > C50[0]
    assert TY + VARS[1][3] * H0 * HY_VAR[1] / VARS[0][3] < H - 20 and TY + HS_VAR[1] * H0 < H - 20     # en uzun varyasyon şeride sığar
    hits0, hits1 = [first_hit(x, G0) for x in RAYS], [first_hit(x, G1) for x in RAYS]
    assert sum(h is None for h in hits1) > sum(h is None for h in hits0)                            # kısalınca daha çok ışık doğrudan iner
    assert T_HY[-1] < T_HS[0] and T_HS[-1] + FADE <= T_C1 < T_AC < T_DL and T_DL + 3 < T_DIP0
    print(f"ışık: orijinalde {sum(h is None for h in hits0)}/{len(RAYS)} doğrudan, kısalmış halde {sum(h is None for h in hits1)}/{len(RAYS)}")


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "mukarnas-header.svg"), build())
