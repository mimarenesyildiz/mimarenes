# -*- coding: utf-8 -*-
"""GeoVisionAI sayfa içi animasyonu: pikselden gerçek ölçüye.

Sayfadaki "NURBS Modelin Üretilmesi" bölümünün ve yanındaki maske şeklinin
(x, y, z harfli) hareketli anlatımı. Örnek, o şekildeki gibi güney görünüşüdür:

  solda (piksel)   imajın eni y; siyah-beyaz maskeden mesh'in eni x bulunur;
                   pencere maskesine sınırlayıcı dikdörtgen çizilir, eni z'dir
  sağda (metre)    sınırlayıcı kutu odanın gerçek genişliğini verir; oran-orantı
                   kurulur (pencere eni = z × genişlik ÷ x); dikdörtgen ölçeklenir,
                   güney yüzeyine taşınıp döndürülür ve NURBS eğrisi olur

Harfler sayfadaki şeklin harfleridir. Sayfada piksel ya da metre değeri
yazmadığı için çizimde sayı yoktur; kutunun oranları şemadır. Oda başlık
animasyonundaki odadır (güneyde ve doğuda birer pencere).

Dar ekranda iki panel alt alta durur; dikdörtgen üst panelden alt panele iner.

Kullanım:  python motion/geovisionai-scale.py      -> motion/geovisionai-scale.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(3503)
NS = "mgvs"

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
A, B, HH = 176, 124, 104                             # kutunun genişliği, uzunluğu, yüksekliği (şema)
# Pencereler duvarın tam ortasındadır (yakalama animasyonundaki oda): imaj içeriden çekildiği,
# kutu dışarıdan çizildiği için ortada olmayan bir pencere iki çizimde ayna görüntüsü olurdu.
WIN_S = (51, 26, 74, 44)                             # güney yüzeyindeki pencere: x, y, en, boy (yüzeyin düzleminde)
WIN_E = (29, 26, 66, 44)                             # doğu yüzeyindeki pencere
C30, S30 = 0.866, 0.5

# sol panel: yakalanan imaj
IMG = (20, 64, 450, 280)                             # imaj çerçevesi: x, y, en, boy
KI = 1.9                                             # yüzeyin imajdaki ölçeği
MX, MY = IMG[0] + (IMG[2] - A * KI) / 2, IMG[1] + (IMG[3] - HH * KI) / 2      # mesh'in imajdaki sol üst köşesi
PAD = 5                                              # sınırlayıcı dikdörtgenin maskeden payı
BX, BY, BW, BH = MX + WIN_S[0] * KI - PAD, MY + WIN_S[1] * KI - PAD, WIN_S[2] * KI + 2 * PAD, WIN_S[3] * KI + 2 * PAD

# sağ panel: sınırlayıcı kutu
KB = 1.1
OX2, OY2 = 250 - C30 * (A - B) / 2 * KB, 78 + HH * KB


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
T = 14.0
D0 = 1.2
T_Y, T_X, T_Z, T_BOX, T_F, T_FLY, T_REST = 0.4, 1.3, 2.6, 4.4, 6.0, 7.0, 8.8
FLY = 1.4
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.2, 12.6, 12.7, 13.0, 13.4

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def dim(x0, x1, y, letter, cls, t):
    """Yatay ölçü çizgisi ve harfi."""
    d = f"M{f(x0)} {f(y)}H{f(x1)}M{f(x0)} {f(y - 5)}v10M{f(x1)} {f(y - 5)}v10"
    return (f'<path class="dm {cls} {M.cls("draw", t, 0.6)}" pathLength="1" d="{d}"/>'
            f'<g class="{M.cls("show", t + 0.4, 0.3)}">' + text((x0 + x1) / 2, y - 7, letter, f"lt {cls}", None, ' text-anchor="middle"') + "</g>")


# ------------------------------------------------------------------ sol panel: imaj (piksel)
def image():
    ix, iy, iw, ih = IMG
    o = ['<g class="p1">']
    # mesh'in imajdaki izi: kenarı oynak
    pts = []
    for k in range(7):
        pts.append((MX + A * KI * k / 7, MY))
    for k in range(4):
        pts.append((MX + A * KI, MY + HH * KI * k / 4))
    for k in range(7):
        pts.append((MX + A * KI - A * KI * k / 7, MY + HH * KI))
    for k in range(4):
        pts.append((MX, MY + HH * KI - HH * KI * k / 4))
    sil = kit.blob(pts, 0.4, 2.6)
    wx, wy, ww, wh = MX + WIN_S[0] * KI, MY + WIN_S[1] * KI, WIN_S[2] * KI, WIN_S[3] * KI
    raw = kit.rect_sk(wx, wy, ww, wh, 0.4, 1.6) + f"M{f(wx + ww / 2)} {f(wy)}v{f(wh)}"
    o.append(f'<g class="fade" style="--d:.1s"><path class="img" d="M{ix} {iy}h{iw}v{ih}h{-iw}Z"/>'
             f'<path class="bg" d="{sil}"/><path class="tex" d="{sil}" fill="url(#{NS}-dots)"/><path class="obj" d="{sil}{raw}"/>'
             f'<path class="ink" d="{kit.rect_sk(ix, iy, iw, ih, 0.4, 2)}"/></g>')
    o.append('<g class="fade" style="--d:.4s">' + text(ix, iy + ih + 22, "piksel", "unit", "pixels") + "</g>")
    parts = [dim(ix, ix + iw, iy - 16, "y", "k", T_Y)]
    # siyah-beyaz maskeden mesh'in eni
    parts.append(f'<rect class="bb k {M.cls("show", T_X, 0.4)}" x="{f(MX - 3)}" y="{f(MY - 3)}" width="{f(A * KI + 6)}" height="{f(HH * KI + 6)}"/>')
    parts.append(dim(MX - 3, MX + A * KI + 3, MY - 14, "x", "k", T_X + 0.3))
    # pencere maskesi ve sınırlayıcı dikdörtgeni
    mpts = []
    for k in range(5):
        mpts.append((wx + ww * k / 5, wy))
    for k in range(3):
        mpts.append((wx + ww, wy + wh * k / 3))
    for k in range(5):
        mpts.append((wx + ww - ww * k / 5, wy + wh))
    for k in range(3):
        mpts.append((wx, wy + wh - wh * k / 3))
    parts.append(f'<path class="mask {M.cls("show", T_Z, 0.4)}" d="{kit.blob(mpts, 1.0, 2.4)}"/>')
    parts.append(f'<rect class="bb {M.cls("show", T_Z + 0.4, 0.3)}" x="{f(BX)}" y="{f(BY)}" width="{f(BW)}" height="{f(BH)}"/>')
    parts.append(dim(BX, BX + BW, BY - 12, "z", "h", T_Z + 0.7))
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: kutu (metre)
def box():
    o = ['<g class="p2">']
    faces = face_d("S", 0, 0, A, HH) + face_d("E", 0, 0, B, HH) + face_d("ceil", 0, 0, A, B)
    o.append(f'<path class="ghost fade" d="{faces}" style="--d:.5s"/>')
    o.append('<g class="fade" style="--d:.5s">' + text(0, IMG[1] + IMG[3] + 22, "metre", "unit", "metres") + "</g>")
    parts = [f'<g class="{M.cls("show", T_BOX, 0.5)}"><path class="bg" d="{faces}"/><path class="ink" d="{faces}"/></g>']
    # sınırlayıcı kutunun üç ölçüsü
    (ax, ay), (bx, by) = P(0, B, 0), P(A, B, 0)
    off = 15
    tick = lambda x, y: f"M{f(x)} {f(y - 5)}v10"                      # noqa: E731
    gw = (f"M{f(ax - off * S30)} {f(ay + off * C30)}L{f(bx - off * S30)} {f(by + off * C30)}"
          + tick(ax - off * S30, ay + off * C30) + tick(bx - off * S30, by + off * C30))
    (cx, cy), (dx, dy) = P(A, B, 0), P(A, 0, 0)
    gl = (f"M{f(cx + off * S30)} {f(cy + off * C30)}L{f(dx + off * S30)} {f(dy + off * C30)}"
          + tick(cx + off * S30, cy + off * C30) + tick(dx + off * S30, dy + off * C30))
    (ex, ey), (fx, fy) = P(A, 0, 0), P(A, 0, HH)
    gh = f"M{f(ex + 16)} {f(ey)}V{f(fy)}M{f(ex + 11)} {f(ey)}h10M{f(ex + 11)} {f(fy)}h10"
    parts.append(f'<path class="dm h {M.cls("draw", T_BOX + 0.4, 0.6)}" pathLength="1" d="{gw}"/>')
    parts.append(f'<path class="dm k {M.cls("draw", T_BOX + 0.6, 0.6)}" pathLength="1" d="{gl}{gh}"/>')
    mx, my = (ax + bx) / 2 - off * S30, (ay + by) / 2 + off * C30
    parts.append(f'<g class="{M.cls("show", T_BOX + 0.8, 0.3)}"><g transform="translate({f(mx - 9)} {f(my + 16)}) rotate(30)">'
                 + text(0, 0, "genişlik", "lb h", "width", ' text-anchor="middle"') + "</g>"
                 + f'<g transform="translate({f((cx + dx) / 2 + off * S30 + 9)} {f((cy + dy) / 2 + off * C30 + 16)}) rotate(-30)">'
                 + text(0, 0, "uzunluk", "lb", "length", ' text-anchor="middle"') + "</g>"
                 + text(ex + 24, (ey + fy) / 2 + 4, "yükseklik", "lb", "height") + "</g>")
    # oran-orantı
    # harflerin rengi çizimdeki ölçü çizgilerinin rengidir
    parts.append(f'<g class="{M.cls("show", T_F, 0.5)}"><text class="fm" x="0" y="34"><tspan data-en="window width = ">pencere eni = </tspan>'
                 '<tspan class="h">z</tspan> × <tspan class="h" data-en="width">genişlik</tspan> ÷ x</text></g>')
    # dikdörtgen imajdan çıkar, ölçeklenir, güney yüzeyine taşınıp döndürülür
    parts.append(f'<rect class="fly" width="{WIN_S[2]}" height="{WIN_S[3]}"/>')
    # öbür görünen yüzeydeki eleman da aynı yoldan yerleşir
    we = face_d("E", WIN_E[0], WIN_E[1], WIN_E[0] + WIN_E[2], WIN_E[1] + WIN_E[3])
    parts.append(f'<path class="crv {M.cls("pop", T_REST, 0.4)}" d="{we}"/>')
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def fly_matrices():
    """Dikdörtgenin iki ucu: imajda düz (sağ panele göre), kutuda güney yüzeyinde."""
    flat = (KI, 0, 0, KI, MX + WIN_S[0] * KI, MY + WIN_S[1] * KI)
    ex, ey = face_pt("S", WIN_S[0], WIN_S[1])
    iso = (C30 * KB, S30 * KB, 0, KB, ex, ey)
    mat = lambda m: "matrix(" + ",".join(pc(v) for v in m) + ")"      # noqa: E731
    return mat(flat), mat(iso)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    flat, iso = fly_matrices()
    # çizgi kalınlığı da dönüşümle büyüdüğü için iki uçta ayrı verilir: ekranda hep aynı kalem
    start = f"transform:translate(var(--fx),var(--fy)) {flat};stroke-width:var(--sw0)"
    end = f"transform:translate(0px,0px) {iso};stroke-width:var(--sw1)"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s;--fx:{PX[0] - PX[1]}px;--fy:0px;--sw0:{pc(1.9 / KI)}px;--sw1:{pc(2 / (C30 * KB))}px}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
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
.{NS} .lt{{font-size:16px;font-weight:600;font-style:italic}}
.{NS} .lt.k{{fill:var(--ink)}}
.{NS} .lt.h{{fill:var(--hot)}}
.{NS} .lb{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .lb.h{{fill:var(--hot)}}
.{NS} .unit{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .fm{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .fm .h{{fill:var(--hot)}}
.{NS} .crv{{fill:var(--hot);fill-opacity:.2;stroke:var(--hot);stroke-width:2;stroke-linejoin:round}}
.{NS} .fly{{fill:var(--hot);fill-opacity:.2;stroke:var(--hot);stroke-linejoin:round;{end};animation:{NS}-fly {loop}}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-fly{{0%,{p(T_Z + 0.4)}%{{{start};opacity:0}}{p(T_Z + 0.7)}%,{p(T_FLY)}%{{{start};opacity:1;animation-timing-function:cubic-bezier(.6,0,.25,1)}}{p(T_FLY + FLY)}%,{R0}%{{{end};opacity:1}}{R1}%,100%{{{start};opacity:0}}}}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .lb,.{NS} .unit{{font-size:15.5px}}.{NS} .lt{{font-size:19px}}.{NS} .fm{{font-size:17px}}}}
@media (max-width:768px){{.{NS}{{--fx:0px;--fy:-{H}px;--sw0:{pc(2.5 / KI)}px;--sw1:{pc(2.6 / (C30 * KB))}px}}.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS} .obj{{stroke-width:1.6}}.{NS} .dm,.{NS} .bb{{stroke-width:1.6}}.{NS} .crv{{stroke-width:2.6}}.{NS} .lb,.{NS} .unit{{font-size:16px}}.{NS} .lt{{font-size:19px}}.{NS} .fm{{font-size:16.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = image() + box()
    defs = (f'<defs><pattern id="{NS}-dots" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<circle class="dots" cx="2" cy="2" r=".9"/><circle class="dots" cx="6" cy="6" r=".9"/></pattern></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    ix, iy, iw, ih = IMG
    assert ix < MX and MX + A * KI < ix + iw and iy < MY and MY + HH * KI < iy + ih      # mesh imajın içinde: x < y
    assert MX < BX and BX + BW < MX + A * KI                                               # pencere mesh'in içinde: z < x
    for x, y, w, h in (WIN_S, WIN_E):
        assert 0 < x and 0 < y and y + h < HH
    assert 2 * WIN_S[0] + WIN_S[2] == A and 2 * WIN_E[0] + WIN_E[2] == B                 # pencereler duvarın ortasında
    xs = [P(a, b, h)[0] for a in (0, A) for b in (0, B) for h in (0, HH)]
    ys = [P(a, b, h)[1] for a in (0, A) for b in (0, B) for h in (0, HH)]
    assert 0 < min(xs) and max(xs) + 100 < 520 and 48 < min(ys) and max(ys) + 36 < H
    assert T_Y < T_X < T_Z < T_BOX < T_F < T_FLY and T_FLY + FLY < T_REST and T_REST + 2.5 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "geovisionai-scale.svg"), build())
