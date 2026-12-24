# -*- coding: utf-8 -*-
"""GeoVisionAI sayfa içi animasyonu: pikselden gerçek ölçüye.

Sayfadaki "NURBS Modelin Üretilmesi" bölümünün ve yanındaki maske şeklinin
(x, z harfli) hareketli anlatımı. Örnek, o şekildeki gibi güney görünüşüdür:

  solda (piksel)   siyah-beyaz maskeden mesh'in eni x bulunur; pencere maskesine
                   sınırlayıcı dikdörtgen çizilir, eni z'dir
  sağda (metre)    sınırlayıcı kutu odanın gerçek genişliğini verir; oran-orantı
                   kurulur (pencere eni = z × genişlik ÷ x); dikdörtgen imajdan
                   ayrılır, ölçeklenerek güney yüzeyine taşınır ve o yüzeyin
                   düzlemine döner

İzlenen tek şey sınırlayıcı dikdörtgendir: imajdaki kesikli dikdörtgenle aynı ölçüde
belirir ve kesintisiz tek bir hareketle kutuya gider. Formülde yeri olmayan ölçüler
(imajın eni, kutunun uzunluğu ve yüksekliği) ve öbür yüzeydeki pencere çizilmez.

Harfler sayfadaki şeklin harfleridir. Sayfada piksel ya da metre değeri
yazmadığı için çizimde sayı yoktur; kutunun oranları şemadır. Oda başlık
animasyonundaki odadır.

Dar ekranda iki panel aynı yerde sırayla görünür: önce imaj, sonra kutu. Dikdörtgen
panellerin dışında durduğu için geçiş boyunca ekranda kalır; imaj söner, o kalır.

Kullanım:  python motion/geovisionai-scale.py      -> motion/geovisionai-scale.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, text, dyn                     # noqa: E402

kit.seed(3503)
NS = "mgvs"

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
H_M = 2 * H                                          # dar ekranda çerçeve: kök 2 kat büyür, tek panel görünür
PX = (40, 640)                                       # panellerin sol kenarı
A, B, HH = 176, 124, 104                             # kutunun genişliği, uzunluğu, yüksekliği (şema)
# Pencere duvarın tam ortasındadır (yakalama animasyonundaki oda): imaj içeriden çekildiği,
# kutu dışarıdan çizildiği için ortada olmayan bir pencere iki çizimde ayna görüntüsü olurdu.
WIN_S = (51, 26, 74, 44)                             # güney yüzeyindeki pencere: x, y, en, boy (yüzeyin düzleminde)
C30, S30 = 0.866, 0.5

# sol panel: yakalanan imaj
IMG = (20, 60, 450, 284)                             # imaj çerçevesi: x, y, en, boy
KI = 1.9                                             # yüzeyin imajdaki ölçeği
MX, MY = IMG[0] + (IMG[2] - A * KI) / 2, IMG[1] + (IMG[3] - HH * KI) / 2      # mesh'in imajdaki sol üst köşesi
PAD = 5                                              # sınırlayıcı dikdörtgenin maskeden payı
BX, BY, BW, BH = MX + WIN_S[0] * KI - PAD, MY + WIN_S[1] * KI - PAD, WIN_S[2] * KI + 2 * PAD, WIN_S[3] * KI + 2 * PAD
# Taşınan şey sınırlayıcı dikdörtgenin kendisidir: yüzeyin düzlemindeki karşılığı
RECT = (WIN_S[0] - PAD / KI, WIN_S[1] - PAD / KI, WIN_S[2] + 2 * PAD / KI, WIN_S[3] + 2 * PAD / KI)
UNIT_Y = 368                                         # "piksel" ve "metre" yazılarının satırı

# sağ panel: sınırlayıcı kutu
KB = 1.1
OX2, OY2 = 250 - C30 * (A - B) / 2 * KB, 74 + HH * KB
DIM_OFF, LABEL_OFF = 15, 21                          # ölçü çizgisinin kenardan, yazının çizgiden uzaklığı


def P(a, b, h):
    return OX2 + C30 * (a - b) * KB, OY2 + S30 * (a + b) * KB - h * KB


def face_pt(name, u, v):
    """Kutunun dıştan görünen yüzeyinde (u sağa, v aşağı) nokta."""
    if name == "S":
        return P(u, B, HH - v)
    if name == "E":
        return P(A, B - u, HH - v)
    return P(u, v, HH)                               # tavan


def face_d(name, u0, v0, u1, v1):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in (face_pt(name, u0, v0), face_pt(name, u1, v0), face_pt(name, u1, v1), face_pt(name, u0, v1))) + "Z"


# ------------------------------------------------------------------ zamanlama (sn)
T = 13.0
D0 = 0.6
T_X = 0.5                    # mesh'in eni
T_Z = 1.9                    # pencere maskesi, sınırlayıcı dikdörtgen, eni
T_LIFT = 3.5                 # dikdörtgen imajın üstünde belirir
SEQ = 4.6                    # dar ekranda imaj söner, kutu belirir
T_BOX = 4.5                  # kutu ve genişliği
T_F = 5.9                    # oran-orantı
T_FLY, FLY = 6.9, 2.0        # dikdörtgen yüzeyine gider
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 11.8, 12.2, 12.3, 12.5, 12.9

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def dim(x0, x1, y, letter, cls, t):
    """Yatay ölçü çizgisi ve harfi."""
    d = f"M{f(x0)} {f(y)}H{f(x1)}M{f(x0)} {f(y - 5)}v10M{f(x1)} {f(y - 5)}v10"
    return (f'<path class="dm {cls} {M.cls("draw", t, 0.6)}" pathLength="1" d="{d}"/>'
            f'<g class="{M.cls("show", t + 0.4, 0.3)}">' + text((x0 + x1) / 2, y - 8, letter, f"lt {cls}", None, ' text-anchor="middle"') + "</g>")


def edge(pts, n):
    """Kapalı bir çokgenin kenarları boyunca aralıklı noktalar (oynak kenarlı leke için)."""
    out = []
    for i, (x0, y0) in enumerate(pts):
        x1, y1 = pts[(i + 1) % len(pts)]
        k = n[i % len(n)]
        out += [(x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k) for j in range(k)]
    return out


# ------------------------------------------------------------------ sol panel: imaj (piksel)
def image():
    ix, iy, iw, ih = IMG
    o = ['<g class="p1">']
    # mesh'in imajdaki izi: kenarı oynak
    mw, mh = A * KI, HH * KI
    sil = kit.blob(edge([(MX, MY), (MX + mw, MY), (MX + mw, MY + mh), (MX, MY + mh)], (7, 4)), 0.4, 2.6)
    wx, wy, ww, wh = MX + WIN_S[0] * KI, MY + WIN_S[1] * KI, WIN_S[2] * KI, WIN_S[3] * KI
    raw = kit.rect_sk(wx, wy, ww, wh, 0.4, 1.6) + f"M{f(wx + ww / 2)} {f(wy)}v{f(wh)}"
    o.append(f'<g class="fade" style="--d:.1s"><path class="img" d="M{ix} {iy}h{iw}v{ih}h{-iw}Z"/>'
             f'<path class="bg" d="{sil}"/><path class="tex" d="{sil}" fill="url(#{NS}-dots)"/><path class="obj" d="{sil}{raw}"/>'
             f'<path class="ink" d="{kit.rect_sk(ix, iy, iw, ih, 0.4, 2)}"/></g>')
    o.append('<g class="fade" style="--d:.4s">' + text(ix, UNIT_Y, "piksel", "unit", "pixels") + "</g>")
    # siyah-beyaz maskeden mesh'in eni
    parts = [f'<rect class="bb k {M.cls("show", T_X, 0.4)}" x="{f(MX - 3)}" y="{f(MY - 3)}" width="{f(mw + 6)}" height="{f(mh + 6)}"/>',
             dim(MX - 3, MX + mw + 3, MY - 15, "x", "k", T_X + 0.3)]
    # pencere maskesi ve sınırlayıcı dikdörtgeni
    mask = kit.blob(edge([(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)], (5, 3)), 1.0, 2.4)
    parts.append(f'<path class="mask {M.cls("show", T_Z, 0.4)}" d="{mask}"/>')
    parts.append(f'<rect class="bb {M.cls("show", T_Z + 0.4, 0.3)}" x="{f(BX)}" y="{f(BY)}" width="{f(BW)}" height="{f(BH)}"/>')
    parts.append(dim(BX, BX + BW, BY - 13, "z", "h", T_Z + 0.7))
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: kutu (metre)
def width_dim():
    """Güney yüzeyinin alt kenarı boyunca ölçü çizgisi ve yazının yeri."""
    (ax, ay), (bx, by) = P(0, B, 0), P(A, B, 0)
    ox, oy = -DIM_OFF * S30, DIM_OFF * C30
    tick = lambda x, y: f"M{f(x)} {f(y - 5)}v10"                      # noqa: E731
    d = f"M{f(ax + ox)} {f(ay + oy)}L{f(bx + ox)} {f(by + oy)}" + tick(ax + ox, ay + oy) + tick(bx + ox, by + oy)
    label = ((ax + bx) / 2 + ox - LABEL_OFF * S30, (ay + by) / 2 + oy + LABEL_OFF * C30)
    return d, label


def box():
    o = ['<g class="p2">']
    faces = face_d("S", 0, 0, A, HH) + face_d("E", 0, 0, B, HH) + face_d("ceil", 0, 0, A, B)
    o.append(f'<path class="ghost fade" d="{faces}" style="--d:.5s"/>')
    o.append('<g class="fade" style="--d:.5s">' + text(0, UNIT_Y, "metre", "unit", "metres") + "</g>")
    parts = [f'<g class="{M.cls("show", T_BOX, 0.5)}"><path class="bg" d="{faces}"/><path class="ink" d="{faces}"/></g>']
    # sınırlayıcı kutunun genişliği: formülde kullanılan tek gerçek ölçü
    d, (lx, ly) = width_dim()
    parts.append(f'<path class="dm h {M.cls("draw", T_BOX + 0.5, 0.6)}" pathLength="1" d="{d}"/>')
    parts.append(f'<g class="{M.cls("show", T_BOX + 0.8, 0.3)}"><g transform="translate({f(lx)} {f(ly)}) rotate(30)">'
                 + text(0, 0, "genişlik", "lb h", "width", ' text-anchor="middle"') + "</g></g>")
    # oran-orantı: harflerin rengi çizimdeki ölçü çizgilerinin rengidir
    parts.append(f'<g class="{M.cls("show", T_F, 0.5)}"><text class="fm" x="0" y="34"><tspan data-en="window width = ">pencere eni = </tspan>'
                 '<tspan class="h">z</tspan> × <tspan class="h" data-en="width">genişlik</tspan> ÷ x</text></g>')
    o.append(dyn(*parts))
    o.append("</g>")
    return o


def flyer():
    """Sınırlayıcı dikdörtgen: imajdan çıkar, ölçeklenir, güney yüzeyine taşınıp o yüzeyin düzlemine döner.

    Panellerin dışında, kendi öbeğinde durur: dar ekranda paneller sırayla görünürken o hep ekrandadır.
    """
    return ['<g class="p3">' + dyn(f'<rect class="fly" width="{pc(RECT[2])}" height="{pc(RECT[3])}"/>') + "</g>"]


# ------------------------------------------------------------------ stil
# Sayfa içi şeklin çerçevesi pencere genişliğinin bu kadarıdır (css; 1280 px'ten sonra 1088 px'te durur).
# Ara genişliklerde çizim küçüldükçe yazı boyu basamak basamak büyür: hiçbir genişlikte 11 px'in altına inmez.
BLOCK_SHARE = 0.85
FONT_STEPS = ((1200, None), (1000, 1199), (769, 999))    # (en dar pencere, en geniş pencere): masaüstü, iki ara basamak


def wide_fonts(sizes, vw):
    """Bir basamağın yazı boyları; basamağın en dar penceresinde (vw) 11 px'in altında kalan olursa durur."""
    for cls, size in sizes.items():
        px = size * BLOCK_SHARE * vw / W
        assert px >= kit.PHONE_MIN_PX - 0.05, f".{cls}: {vw} px pencerede {px:.1f} px, en az {kit.PHONE_MIN_PX} olmalı"
    return "".join(f".{NS} .{cls}{{font-size:{pc(size)}px}}" for cls, size in sizes.items())


FONTS = ({"lb": 13, "unit": 13, "lt": 17, "fm": 17}, {"lb": 15.6, "unit": 15.6, "lt": 19, "fm": 18}, {"lb": 20.5, "unit": 20.5, "lt": 22, "fm": 20.5})


def fly_matrices():
    """Dikdörtgenin iki ucu: imajda düz (sağ panele göre), kutuda güney yüzeyinde."""
    flat = (KI, 0, 0, KI, BX, BY)
    ex, ey = face_pt("S", RECT[0], RECT[1])
    iso = (C30 * KB, S30 * KB, 0, KB, ex, ey)
    mat = lambda m: "matrix(" + ",".join(pc(v) for v in m) + ")"      # noqa: E731
    return mat(flat), mat(iso)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    flat, iso = fly_matrices()
    # çizgi kalınlığı da dönüşümle büyüdüğü için iki uçta ayrı verilir: ekranda hep aynı kalem
    start = f"transform:translate(var(--fx),var(--fy)) {flat};stroke-width:var(--sw0)"
    end = f"transform:translate(0px,0px) {iso};stroke-width:var(--sw1)"
    phone = kit.phone_fonts(NS, {"lb": 19, "unit": 19, "lt": 21, "fm": 19}, W, 2)
    wide_fonts(FONTS[0], FONT_STEPS[0][0])                                   # masaüstü boyları aşağıda elle yazılı
    steps = "".join(f"@media (min-width:769px) and (max-width:{hi}px){{{wide_fonts(FONTS[k], lo)}}}"
                    for k, (lo, hi) in enumerate(FONT_STEPS) if hi)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s;--fx:{PX[0] - PX[1]}px;--fy:0px;--sw0:{pc(2 / KI)}px;--sw1:{pc(2 / (C30 * KB))}px}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2,.{NS} .p3{{transform:translate({PX[1]}px,0)}}
.{NS} .img{{fill:var(--ink);fill-opacity:.07}}
.{NS} .bg{{fill:var(--paper)}}
.{NS} .tex{{fill-opacity:.55}}
.{NS} .dots{{fill:var(--ink3)}}
.{NS} .obj{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linejoin:round;stroke-linecap:round}}
.{NS} .ghost{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .mask{{fill:var(--hot);fill-opacity:.42}}
.{NS} .bb{{fill:none;stroke:var(--hot);stroke-width:1.3;stroke-dasharray:5 4}}
.{NS} .bb.k{{stroke:var(--ink2)}}
.{NS} .dm{{fill:none;stroke-width:1.3;stroke-linecap:round}}
.{NS} .dm.k{{stroke:var(--ink2)}}
.{NS} .dm.h{{stroke:var(--hot)}}
.{NS} .lt{{font-size:17px;font-weight:600;font-style:italic}}
.{NS} .lt.k{{fill:var(--ink)}}
.{NS} .lt.h{{fill:var(--hot)}}
.{NS} .lb{{font-size:13px;fill:var(--ink3)}}
.{NS} .lb.h{{fill:var(--hot)}}
.{NS} .unit{{font-size:13px;fill:var(--ink3)}}
.{NS} .fm{{font-size:17px;font-weight:600;fill:var(--ink)}}
.{NS} .fm .h{{fill:var(--hot)}}
.{NS} .fly{{fill:var(--hot);fill-opacity:.22;stroke:var(--hot);stroke-linejoin:round;{end};animation:{NS}-fly {loop}}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-fly{{0%,{p(T_LIFT)}%{{{start};opacity:0}}{p(T_LIFT + 0.4)}%,{p(T_FLY)}%{{{start};opacity:1;animation-timing-function:cubic-bezier(.6,0,.25,1)}}{p(T_FLY + FLY)}%,{R0}%{{{end};opacity:1}}{R1}%,100%{{{start};opacity:0}}}}
{M.css()}
{steps}
@media (max-width:768px){{.{NS}{{--fx:0px;--sw0:{pc(2.6 / KI)}px;--sw1:{pc(2.6 / (C30 * KB))}px}}.{NS} .root{{transform:scale(2)}}.{NS} .p2,.{NS} .p3{{transform:translate({PX[0]}px,0)}}{kit.base_css_mobile(NS)}.{NS} .obj{{stroke-width:1.6}}.{NS} .dm,.{NS} .bb{{stroke-width:1.6}}{phone}{kit.phone_sequence(NS, T, [("p1", 0, SEQ), ("p2", SEQ, T)])}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = image() + box() + flyer()
    defs = (f'<defs><pattern id="{NS}-dots" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<circle class="dots" cx="2" cy="2" r=".9"/><circle class="dots" cx="6" cy="6" r=".9"/></pattern></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    ix, iy, iw, ih = IMG
    assert ix < MX and MX + A * KI < ix + iw and iy < MY and MY + HH * KI < iy + ih      # mesh imajın içinde
    assert MX < BX and BX + BW < MX + A * KI and MY < BY and BY + BH < MY + HH * KI        # dikdörtgen mesh'in içinde: z < x
    x, y, w, h = WIN_S
    assert 0 < x and 0 < y and y + h < HH and 2 * x + w == A                               # pencere duvarın ortasında
    # taşınan dikdörtgen imajdaki kesikli dikdörtgenle aynı ölçüdedir, yüzeyin içinde kalır
    assert abs(RECT[2] * KI - BW) < 1e-6 and abs(RECT[3] * KI - BH) < 1e-6
    assert abs(MX + RECT[0] * KI - BX) < 1e-6 and abs(MY + RECT[1] * KI - BY) < 1e-6
    assert 0 < RECT[0] and RECT[0] + RECT[2] < A and 0 < RECT[1] and RECT[1] + RECT[3] < HH
    # oran-orantı: kutudaki pencere eni = z × genişlik ÷ x (iki panelin ölçekleri KI ve KB)
    z, xw, width = BW, A * KI, A * KB
    assert abs(RECT[2] * KB - z * width / xw) < 1e-6
    xs = [P(a, b, h)[0] for a in (0, A) for b in (0, B) for h in (0, HH)]
    ys = [P(a, b, h)[1] for a in (0, A) for b in (0, B) for h in (0, HH)]
    assert 0 < min(xs) and max(xs) < 520 and 44 < min(ys) and max(ys) < UNIT_Y - 6
    _, (lx, ly) = width_dim()
    assert ly + 14 < H and lx - 60 > 70                                                    # "genişlik" çerçevede, "metre"den uzakta
    assert iy + ih + 12 < UNIT_Y < H - 8
    assert T_X < T_Z < T_LIFT < T_BOX < T_F < T_FLY and T_FLY + FLY + 2.5 < T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T
    # dar ekran: imajın hareketi imaj görünürken, kutunun hareketi kutu görünürken olur
    assert T_LIFT + 0.4 <= SEQ - 0.5 and T_BOX + 0.5 >= SEQ + 0.4 and T_DIP1 <= T - 0.5 - 0.25
    kit.phone_frame(W, H_M)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "geovisionai-scale.svg"), build())
