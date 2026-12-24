# -*- coding: utf-8 -*-
"""Tasarım Fakültesi başlık animasyonunun üreteci.

Tek fikir: kentin 8 metrelik parselinden bir modül çıkar, çekirdeğin çevresinde
dönerek çoğalır.

Solda kent dokusu: sokaklara dizilmiş, 8 metre genişliğinde parseller. Biri
vurgu rengindedir; o ölçü dokudan dışarı kayar, 40 metreye uzar ve 8 x 40
metrelik ilk modül olur. Modül, 20 metre yarıçaplı çekirdeğin çevresinde her
adımda 30 derece dönerek çoğalır; altı adım sonra ilk modüle paralel, ama
kaymış yedinci modül oluşur (6 x 30 = 180 derece).

Yedi modülün yeri ve açısı sayfadaki program organizasyon eskizinden
(tasarim-fakultesi-5) alınmıştır; ölçüler (8 m, 40 m, 20 m, 30 derece) modül
ölçü diyagramındandır. Kent dokusu şematiktir: sayfadan alınan tek bilgi parsel
genişliğidir (8 m); parsel derinliği ve sokak genişliği ölçü taşımaz.
Modüllerin yükseklikleri (8, 12, 16 m) bu çizimde yoktur: hangi kolun hangi
yükseklikte olduğu sayfada yazmaz.

Dar ekranda kadraj sağa kayar: dokunun son sütunu, ok ve yelpaze görünür.

tasarim-fakultesi-program.py bu dosyadan U, MOD_W, MOD_L, R, CX, CY ve MODS
adlarını okur.

Kullanım:  python motion/tasarim-fakultesi-header.py   -> motion/tasarim-fakultesi-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                                   # noqa: E402
from kit import f, pc, seg, rect_sk, quad, draw_path, text   # noqa: E402

kit.seed(2013)
NS = "mtf"

# ------------------------------------------------------------------ geometri
W, H = 1200, 420
U = 4.8                        # 1 metre = 4,8 birim
MOD_W, MOD_L = 8 * U, 40 * U   # modül: 8 m x 40 m
R = 20 * U                     # çekirdek: 20 m yarıçap
CX, CY = 977, 215              # çekirdeğin merkezi
STEP = 30                      # her adımda dönüş (derece)

# eskizdeki yedi modül: (merkez x, merkez y) eskiz pikseli, açı sırasıyla 0, 30, ... 180
SK_C, SK_M = (515, 322), 2 / 15    # eskizde çekirdeğin merkezi; eskiz pikseli -> metre (7,5 px = 1 m)
SKETCH = [(255, 248), (417, 125), (597, 185), (633, 343), (522, 442), (385, 396), (350, 322)]
MODS = [(CX + (x - SK_C[0]) * SK_M * U, CY + (y - SK_C[1]) * SK_M * U, STEP * k) for k, (x, y) in enumerate(SKETCH)]

# kent dokusu: bir sokak kavşağının çevresinde dört yapı adası; her adada sırt sırta iki parsel sütunu
LOT_ROWS = 9                                       # bir sütundaki sıra sayısı (biri ara sokak)
CROSS_ROW = 5                                      # ara sokağın geçtiği sıra
LOT_D = 115.2                                      # parsel derinliği (şematik)
STREET = 40                                        # sokak (şematik)
PATCH_X0 = 107
COLS = [(PATCH_X0, "l"), (PATCH_X0 + LOT_D, "r"),  # sütunun sol kenarı, cephesinin baktığı yan
        (PATCH_X0 + 2 * LOT_D + STREET, "l"), (PATCH_X0 + 3 * LOT_D + STREET, "r")]
PATCH_X1 = COLS[-1][0] + LOT_D
PICK = (3, 3)                                      # modüle dönüşen parsel: sütun, sıra
PATCH_Y0 = MODS[0][1] - (PICK[1] + 0.5) * MOD_W    # seçilen parsel ilk modülle aynı hizada
BANDS = [(0, CROSS_ROW), (CROSS_ROW + 1, LOT_ROWS)]   # ara sokağın üstündeki ve altındaki sıralar
# yapıların derinliği (parsel derinliğinin oranı); 0 = boş parsel, None = seçilen parsel
BUILT = [
    [0.62, 0.78, 0.55, 0.70, 0.0, None, 0.60, 0.74, 0.66],
    [0.70, 0.58, 0.80, 0.0, 0.64, None, 0.56, 0.84, 0.60],
    [0.66, 0.84, 0.60, 0.74, 0.56, None, 0.78, 0.0, 0.72],
    [0.74, 0.60, 0.82, None, 0.68, None, 0.80, 0.58, 0.64],
]

# dar ekran: şerit 3:2 oranında kırpılır (görünen en 630 birim); kadrajın sol kenarı
MOB_W = 630
MOB_X0 = 485

# ------------------------------------------------------------------ zamanlama (sn)
T = 13.0
D0 = 1.3
T_M0, M0_IN, M0_T = 0.4, 0.3, 1.0      # ilk modül: parselde belirir, dışarı kayıp uzar
T_S0, S_DT, S_T = 2.2, 0.95, 0.75      # ilk çoğalma, adımlar arası, bir adımın süresi
T_END = T_S0 + S_DT * 5 + S_T + 0.4    # yedinci modül yerine oturdu
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 11.4, 11.8, 12.0, 12.2, 12.6
EASE = "cubic-bezier(.6,0,.25,1)"


def p(t):
    return pc(t / T * 100)


R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def pose(k):
    x, y, a = MODS[k]
    return f"translate({pc(x)}px,{pc(y)}px) rotate({a}deg)"


def lot_box(col, row):
    """Parselin kutusu: sol, üst, sağ, alt."""
    x0 = COLS[col][0]
    y0 = PATCH_Y0 + row * MOD_W
    return x0, y0, x0 + LOT_D, y0 + MOD_W


PX0, PY0, PX1, PY1 = lot_box(*PICK)
POSE_LOT = f"translate({pc((PX0 + PX1) / 2)}px,{pc((PY0 + PY1) / 2)}px) rotate(0deg) scaleX({pc(LOT_D / MOD_L)})"
POSE_M0 = pose(0) + " scaleX(1)"


# ------------------------------------------------------------------ parçalar
def module(k):
    hl, hw = MOD_L / 2, MOD_W / 2
    return (f'<g class="mod m{k}"><rect class="mfill" x="{f(-hl)}" y="{f(-hw)}" width="{f(MOD_L)}" height="{f(MOD_W)}"/>'
            f'<path class="mline" d="{rect_sk(-hl, -hw, MOD_L, MOD_W, 0.4, 2.4)}"/></g>')


def lots():
    """Kentin ritmi: sokağa dizilmiş 8 metrelik parseller, içlerinde farklı derinlikte yapılar."""
    o = []
    for b in range(2):                                           # sokağın iki yanındaki ada çifti
        xa, xb = COLS[2 * b][0], COLS[2 * b + 1][0] + LOT_D
        xm = COLS[2 * b + 1][0]
        edge, thin = "", ""
        for r0, r1 in BANDS:
            y0, y1 = PATCH_Y0 + r0 * MOD_W, PATCH_Y0 + r1 * MOD_W
            edge += seg(xa, y0, xa, y1, 0.4, 2, 0.6) + seg(xb, y0, xb, y1, 0.4, 2, 0.6)     # sokağa bakan cepheler
            thin += seg(xm, y0, xm, y1, 0.3, 0, 0.4)                                        # sırt çizgisi
            thin += "".join(seg(xa, PATCH_Y0 + i * MOD_W, xb, PATCH_Y0 + i * MOD_W, 0.3, 0, 0.4) for i in range(r0, r1 + 1))
        o.append(draw_path("ink e", edge, 0.15 + b * 0.12, 0.7))
        o.append(draw_path("ink h", thin, 0.3 + b * 0.12, 0.9))
    for c, (x0, front) in enumerate(COLS):
        d = ""
        for r, k in enumerate(BUILT[c]):
            if not k:
                continue
            bx0, by0, bx1, by1 = lot_box(c, r)
            w = LOT_D * k
            cx = bx0 + 3 + w / 2 if front == "l" else bx1 - 3 - w / 2
            d += quad(cx, (by0 + by1) / 2, w, MOD_W - 8, 0.5)
        o.append(f'<path class="lot fade" d="{d}" style="--d:{pc(0.5 + c * 0.1)}s"/>')
    # seçilen parsel: bütün genişliğiyle vurgu renginde
    o.append(f'<path class="lot pick fade" d="{quad((PX0 + PX1) / 2, (PY0 + PY1) / 2, LOT_D - 1.5, MOD_W - 1.5, 0.4)}" style="--d:.95s"/>')
    # ölçü: parselin sokağa bakan eni, 8 m
    xd = PX1 + 12
    o.append(f'<g class="fade" style="--d:1.05s"><path class="dim" d="M{f(xd)} {f(PY0)}V{f(PY1)}M{f(xd - 5)} {f(PY0)}h10M{f(xd - 5)} {f(PY1)}h10"/>'
             + text(xd - 6, PY0 - 10, "8 m", "num") + "</g>")
    # parselden modüle giden ok
    ax0, ax1, ay = xd + 14, MODS[0][0] - MOD_L / 2 - 12, MODS[0][1]
    o.append(f'<path class="arrow fade" d="M{f(ax0)} {f(ay)}H{f(ax1)}m-9 -7l9 7l-9 7" style="--d:1.15s"/>')
    return o


def core():
    o = []
    hatch = "".join(f"M{f(CX - R + i * 16 - 74)} {f(CY + R)}l{f(2 * R * 0.9)} {f(-2 * R)}" for i in range(15))
    o.append(f'<g class="fade" style="--d:.7s" clip-path="url(#{NS}-core)"><path class="hatch" d="{hatch}"/></g>')
    o.append(f'<circle class="core draw" pathLength="1" cx="{CX}" cy="{CY}" r="{f(R)}" style="--d:.35s;--t:.9s"/>')
    # yarıçap: 20 m (çekirdeğin altında, modüllerin dışında)
    yd = CY + R + 32
    o.append(f'<g class="fade" style="--d:1.1s"><path class="dim" d="M{CX} {f(yd)}H{f(CX + R)}M{CX} {f(yd - 5)}v10M{f(CX + R)} {f(yd - 5)}v10"/>'
             + text(CX + R / 2, yd + 20, "20 m", "num mid") + "</g>")
    # dönüş: iki modül ekseni arasındaki 30 derece (ilk iki modülün üstündeki boşlukta)
    ax, ay, rl, ra = CX - 262, CY - 140, 84, 56
    a = math.radians(STEP)
    o.append(f'<g class="fade" style="--d:1.2s"><path class="dim" d="M{ax + rl} {ay}H{ax}L{f(ax + rl * math.cos(a))} {f(ay + rl * math.sin(a))}"/>'
             f'<path class="arrow" d="M{ax + ra} {ay}A{ra} {ra} 0 0 1 {f(ax + ra * math.cos(a))} {f(ay + ra * math.sin(a))}"/>'
             + text(ax + ra + 31, ay + 25, "30°", "num mid") + "</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    out = []
    # ilk modül: seçilen parselin üstünde belirir, dokudan dışarı kayarken 40 metreye uzar
    a, b = T_M0 + M0_IN, T_M0 + M0_IN + M0_T
    out.append(kf("m0",
                  f"0%,{p(T_M0)}%{{transform:{POSE_LOT};opacity:0;color:var(--hot)}}",
                  f"{p(a)}%{{transform:{POSE_LOT};opacity:1;color:var(--hot);animation-timing-function:{EASE}}}",
                  f"{p(b)}%{{transform:{POSE_M0};opacity:1;color:var(--hot)}}",
                  f"{p(b + 0.4)}%,{R0}%{{transform:{POSE_M0};opacity:1;color:var(--ink)}}",
                  f"{R1}%,100%{{transform:{POSE_LOT};opacity:0;color:var(--hot)}}"))
    for k in range(1, len(MODS)):
        t = T_S0 + (k - 1) * S_DT
        a, b = pose(k - 1), pose(k)
        out.append(kf(f"m{k}",
                      f"0%,{p(t)}%{{transform:{a};opacity:0;color:var(--hot)}}",
                      f"{p(t + 0.02)}%{{transform:{a};opacity:1;color:var(--hot);animation-timing-function:{EASE}}}",
                      f"{p(t + S_T)}%{{transform:{b};opacity:1;color:var(--hot)}}",
                      f"{p(t + S_T + 0.4)}%,{R0}%{{transform:{b};opacity:1;color:var(--ink)}}",
                      f"{R1}%,100%{{transform:{a};opacity:0;color:var(--hot)}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    mods = f".{NS} .m0{{transform:{POSE_M0};animation:{NS}-m0 {loop}}}"
    mods += "".join(f".{NS} .m{k}{{transform:{pose(k)};animation:{NS}-m{k} {loop}}}" for k in range(1, len(MODS)))
    shift = pc(W / 2 - (MOB_X0 + MOB_W / 2))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .mod{{color:var(--ink)}}
.{NS} .mfill{{fill:var(--hot);fill-opacity:.13}}
.{NS} .mline{{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}}
.{NS} .ink.e{{stroke-width:1.3;opacity:.6}}
.{NS} .ink.h{{stroke-width:1;opacity:.32}}
.{NS} .lot{{fill:var(--ink);fill-opacity:.15}}
.{NS} .lot.pick{{fill:var(--hot);fill-opacity:.45}}
.{NS} .core{{fill:none;stroke:var(--hot);stroke-width:2}}
.{NS} .hatch{{fill:none;stroke:var(--hot);stroke-width:1;opacity:.35}}
.{NS} .dim{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-linecap:round}}
.{NS} .arrow{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .num{{font-size:15px;fill:var(--ink2)}}
.{NS} .mid{{text-anchor:middle}}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{mods}
{keyframes()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .num{{font-size:20px}}}}
@media (max-width:768px){{.{NS} .root{{transform:translateX({shift}px)}}{kit.base_css_mobile(NS)}.{NS} .ink.e{{stroke-width:1.8}}.{NS} .ink.h{{stroke-width:1.4}}.{NS} .mline{{stroke-width:2.6}}.{NS} .core{{stroke-width:2.6}}.{NS} .dim{{stroke-width:1.6}}.{NS} .arrow{{stroke-width:2}}{kit.phone_fonts(NS, {"num": 22}, MOB_W)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = [kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>"]
    o.append(f'<defs><clipPath id="{NS}-core"><circle cx="{CX}" cy="{CY}" r="{f(R)}"/></clipPath></defs>')
    o.append('<g class="root">')
    o += lots()
    o += core()
    o.append('<g class="dyn">')
    for k in range(len(MODS)):
        o.append(module(k))
    o.append("</g></g></svg>")
    return "\n".join(o)


def corners(x, y, a):
    r = math.radians(a)
    c, s = math.cos(r), math.sin(r)
    return [(x + u * c - v * s, y + u * s + v * c) for u in (-MOD_L / 2, MOD_L / 2) for v in (-MOD_W / 2, MOD_W / 2)]


def check():
    assert abs(MOD_L / MOD_W - 5) < 1e-9 and abs(R - MOD_L / 2) < 1e-9         # 8 x 40 m modül, 20 m yarıçap
    assert [m[2] for m in MODS] == [STEP * k for k in range(7)]                # her adım 30 derece
    assert STEP * (len(MODS) - 1) == 180                                       # ilk ve yedinci modül paralel
    pts = [q for m in MODS for q in corners(*m)]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    assert y0 > 20 and y1 < H - 30 and x1 < W - 60, (x0, x1, y0, y1)           # yelpaze şeridin içinde
    assert PATCH_Y0 > 20 and PATCH_Y0 + LOT_ROWS * MOD_W < H - 30              # doku şeridin içinde
    assert abs((PY0 + PY1) / 2 - MODS[0][1]) < 1e-6 and abs((PY1 - PY0) - MOD_W) < 1e-9   # parselin eni = modülün eni, aynı hiza
    assert PATCH_X1 + 90 < x0                                                  # ölçü ve ok araya sığar
    assert len(BUILT) == len(COLS) and all(len(c) == LOT_ROWS and c[CROSS_ROW] is None for c in BUILT)
    assert BUILT[PICK[0]][PICK[1]] is None and PICK[1] != CROSS_ROW and COLS[PICK[0]][1] == "r"   # seçilen parsel yelpazeye bakar
    assert PATCH_X0 > 60 and W - x1 > 60 and abs(PATCH_X0 - (W - x1)) < 30     # çizim kareyi doldurur, iki yan dengeli
    # dar ekran: son sütun, ölçü, ok ve yelpaze kadrajın içinde
    assert MOB_X0 < COLS[-1][0] - 4 and x1 + 12 < MOB_X0 + MOB_W
    assert T_M0 + M0_IN + M0_T + 0.4 <= T_S0 and T_END + 3 <= T_DIP0 and 12 <= T <= 18


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "tasarim-fakultesi-header.svg"), build())
