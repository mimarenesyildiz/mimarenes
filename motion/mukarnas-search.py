# -*- coding: utf-8 -*-
"""Mukarnas sayfa içi animasyonu: değişkenler ve arama.

Sayfanın "Parametrik Değişkenler" ve "Genetik Algoritma ile Optimizasyon" bölümleri tek
bir mukarnas üzerinde anlatılır. Mukarnas iki izdüşümle çizilir: solda görünüş (başlık
animasyonundaki hücre alanı), sağında aynı kademelerin kesiti. Kesit, hücre yüksekliği ile
hücre çıkıntısını; görünüş, hücre sayısı ile hücre detayını gösterir.

  1. Dört değişken sırayla oynar; her biri sayfadaki varyasyon görselinin değerlerinden
     geçip orijinale döner:
       Hücre Yüksekliği 25 -> 21 -> 29 cm   kademeler kısalır, uzar (iki izdüşümde)
       Hücre Sayısı      8 ->  7 ->  9      üst sıradaki hücre ve kademe sayısı değişir
       Hücre Çıkıntısı   7 ->  5 ->  8 cm   kesitte her kademenin öne taşması değişir
       Hücre Detayı      2 ->  1 ->  3 cm   hücre kenarı ile oyuk arasındaki pay değişir
                                            (büyütülmüş detayda ve bütün alanda)
  2. Arama: siyah çizim orijinal olarak kalır; üstünde vurgu renginde aday biçimler
     yanıp söner. Önce günışığı hedefli arama: DA çubuğu adım adım uzar, %21.81 -> %35.04.
     Sonra akustik hedefli arama: C50 çubuğu uzar, 1.337 dB -> 1.499 dB. İki arama iki ayrı
     sonuca varır; sonuçlar ayrı satırlarda durur.

Sayfadan gelenler: dört değişkenin adı, orijinal değerleri, aralıkları (tablo), ara
değerleri (varyasyon görseli), DA ve C50 değerleri (metin). Çubuklar sıfırdan başlar ve
değerlerle orantılıdır. Ondalıklar Türkçe sayfada sayfadaki yazımıyla (noktayla) yazılır.

Şema olanlar (sayfada yazmaz):
  - Optimum mukarnasların biçimi. Sayfa iki optimumun değişken değerlerini vermez;
    bağlandığı makaledeki günışığı testi başka bir DA değeri verir (%29.34). Bu yüzden
    hiçbir optimum biçim çizilmez; arama biterken adaylar söner, yalnız sayı kalır.
  - Aday biçimler ve çubuğun ara adımları temsilidir; değerleri yazılmaz. Adayların
    değişkenleri sayfadaki aralıkların içindedir.
  - Hücrenin eni ve kemer biçimi (başlık animasyonundaki şema). Ölçek: 1 cm = 1,6 birim;
    hücre yüksekliği, çıkıntısı ve detayı bu ölçekte çizilir, detay dairesi 5 kat büyütür.

Kullanım:  python motion/mukarnas-search.py     -> motion/mukarnas-search.svg
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

hdr = kit.sibling("mukarnas-header.py")              # hücre geometrisi başlıkla ortak
kit.seed(3504)
NS = "mmks"

# ------------------------------------------------------------------ sayfadaki sayılar ve adlar
# ad, İngilizce sayfadaki ad, en az, en çok, orijinal, birim, varyasyon görselindeki iki değer
VARS = [
    ("Hücre Yüksekliği", "Cell Height", 10, 50, 25, " cm", (21, 29)),
    ("Hücre Sayısı", "Cell Count", 7, 9, 8, "", (7, 9)),
    ("Hücre Çıkıntısı", "Cell Projection", 5, 8, 7, " cm", (5, 8)),
    ("Hücre Detayı", "Cell Detail", 1, 3, 2, " cm", (1, 3)),
]
HY, HS, HC, HD = range(4)
ORIG = [v[4] for v in VARS]
ALT = [v[6] for v in VARS]
# başlık (TR, EN), orijinal ve optimize değer (sayfadaki yazımıyla), yazım kalıbı (TR, EN)
RESULTS = [
    (("günışığı · DA", "daylight · DA"), ("21.81", "35.04"), ("%{}", "{}%")),
    (("akustik · C50", "acoustics · C50"), ("1.337", "1.499"), ("{} dB", "{} dB")),
]
# aramanın denediği birleşimler (Hücre Sayısı, Hücre Yüksekliği cm, Hücre Çıkıntısı cm): temsilidir, yazılmaz
CAND = [
    [(9, 18, 6), (7, 30, 8), (8, 14, 5), (9, 24, 7), (7, 20, 6), (8, 28, 8)],
    [(7, 26, 5), (9, 12, 8), (8, 22, 6), (7, 32, 7), (9, 20, 5), (8, 17, 8)],
]
GAIN = (0.3, 0.55, 0.8, 1.0)                         # çubuğun adımları (kazancın oranı); ara adımlar temsilidir
GAIN_AT = (0, 1, 3, 5)                               # hangi adaydan sonra uzadığı

# ------------------------------------------------------------------ yerleşim (çizimin kendi ölçüleri)
W, H = 1200, 480
U = 1.6                                              # ölçek: birim / cm
E_X0, E_TY, WT = 40, 60, 208                         # görünüş: sol kenar, üst kot, üst sıranın eni
E_CX = E_X0 + WT / 2
H_S, C_S, D_S = ORIG[HY] * U, ORIG[HC] * U, ORIG[HD] * U     # hücre yüksekliği, çıkıntısı, detayı (birim)
N_S = ORIG[HS]
S_X = E_X0 + WT + 38                                 # kesit: duvar yüzü
WALL_T, WALL_DOWN = 12, 18
X_DIM = S_X + 26                                     # hücre yüksekliğinin ölçü çizgisi
DOT_Y = E_TY - 9                                     # hücre sayısının noktaları
RING_R = 9                                           # detayın alındığı yer: üst sol hücrenin sol alt köşesi
DC = (52, E_TY + 330, 38)                            # detay dairesi: merkez, yarıçap
MAG = 5                                              # detay büyütmesi
LABEL = [(520, E_TY + 306), (196, 24), (447, 24), (150, E_TY + 398)]      # adın bittiği nokta; değer GAP sonra başlar
GAP = 9
BAR_L, BAR_H, ROW0, ROW1 = 260, 11, 14, 40           # sonuç çubukları
PLACE = {"gd": (86, 6), "r0": (738, 180), "r1": (738, 276)}               # geniş ekran: çizim solda, sonuçlar sağda
PLACE_M = {"gd": (0, 0), "r0": (120, 494), "r1": (120, 572)}              # dar ekran (600 birimlik sütun): sonuçlar altta
W_M, H_M = 600, 1266                                 # dar ekran: sütun eni (kök 2 kat büyür), çerçeve yüksekliği
FONT = {"nm": (13.5, 17.5, 20.5, 19), "vl": (13.5, 17.5, 20.5, 19), "cap": (13.5, 17.5, 20.5, 19),
        "v0": (13.5, 17.5, 20.5, 19), "v1": (14, 17.5, 20.5, 19)}        # geniş, 901-1100, 769-900, dar

# ------------------------------------------------------------------ zamanlama (sn)
T = 16.9
D0 = 1.5
T_VAR = (0.4, 2.35, 4.3, 6.25)                       # dört değişkenin sırası
TURN = (0.15, 0.5, 0.85, 1.3, 1.5, 1.8)              # düşük değere gidiş, yüksek değere gidiş, dönüş (baş, son)
T_S = (8.45, 11.05)                                  # iki arama
C_STEP, C_IN, C_HOLD, C_OUT = 0.36, 0.07, 0.24, 0.1  # adayların yanıp sönmesi
T_VAL = 2.2                                          # aramanın başından sonucun yazılmasına
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 15.6, 16.0, 16.1, 16.3, 16.7

A = kit.Moves(NS, T, T_RESET)
p = A.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ geometri
def rows_of(n, h=H_S):
    return hdr.tiers(n, h, E_CX, E_TY, WT)


def profile(n, h=H_S, c=C_S):
    """Kesitte mukarnasın yüzü: her kademe düşey çıkar, üstte bir üst kademenin altına doğru öne kıvrılır."""
    yb = E_TY + n * h
    pts = [(S_X, yb)]
    d = ""
    for j in range(n):
        x, y = S_X + j * c, yb - j * h
        d += f"L{f(x)} {f(y - 0.5 * h)}Q{f(x)} {f(y - h)} {f(x + c)} {f(y - h)}"
        pts += [(x, y - 0.5 * h), (x + 0.3 * c, y - 0.86 * h), (x + c, y - h)]
    return d, pts


def silhouette(n, h):
    """Görünüşte hücre alanının dış çizgisi (kademeli üçgen)."""
    w = WT / n
    xl = lambda k: E_CX - (n - k) * w / 2             # noqa: E731
    xr = lambda k: E_CX + (n - k) * w / 2             # noqa: E731
    pts = [(xl(0), E_TY), (xr(0), E_TY)]
    for k in range(n):
        pts += [(xr(k), E_TY + (k + 1) * h), (xr(k + 1) if k < n - 1 else xl(k), E_TY + (k + 1) * h)]
    for k in range(n - 1, 0, -1):
        pts += [(xl(k), E_TY + k * h), (xl(k - 1), E_TY + k * h)]
    return pts


def corner():
    """Detay dairesinde hücrenin sol alt köşesinin yeri ve orijinal detayın boyu."""
    cx, cy, _ = DC
    return cx - 14, cy + 14, D_S * MAG


# ------------------------------------------------------------------ parçalar
def field(n, cls, full=False):
    """Bir hücre alanı. full: orijinal alan; kademeler sırayla belirir, iç oyuğun üç detay değeri de çizilir."""
    rows = rows_of(n)
    o = [f'<g class="{cls}">']
    if full:
        for k, row in enumerate(rows):
            o.append(f'<g class="fade" style="--d:{pc(0.25 + k * 0.07)}s"><path class="cl" d="{"".join(hdr.cell_d(c, 0, 0.25) for c in row)}"/></g>')
        for j, d in enumerate((ORIG[HD],) + ALT[HD]):
            inner = "".join(hdr.cell_d(c, d * U, 0.2) for row in rows for c in row)
            o.append(f'<g class="fade" style="--d:.9s"><path class="ci hd{j}" d="{inner}"/></g>')
    else:
        o.append(f'<path class="cl" d="{"".join(hdr.cell_d(c, 0, 0.25) for row in rows for c in row)}"/>')
        o.append(f'<path class="ci" d="{"".join(hdr.cell_d(c, D_S, 0.2) for row in rows for c in row)}"/>')
    o.append("</g>")
    return "".join(o)


def section(n, cls, full=False):
    """Aynı kademelerin kesiti: duvar, taşan kademeler, hücre yüksekliği ve çıkıntısının ölçü işaretleri."""
    yb = E_TY + n * H_S
    d, _ = profile(n)
    solid = f"M{f(S_X)} {f(yb)}{d}L{f(S_X)} {f(E_TY)}Z"
    face = f"M{f(S_X)} {f(yb + WALL_DOWN)}L{f(S_X)} {f(yb)}{d}"
    x1, x2, yd = S_X + (n - 1) * C_S, S_X + n * C_S, E_TY - 13
    hc = f"M{f(x1)} {f(E_TY - 4)}V{f(E_TY - 18)}M{f(x2)} {f(E_TY - 4)}V{f(E_TY - 18)}M{f(x1)} {f(yd)}H{f(x2)}"
    hy = (f"M{f(X_DIM)} {f(yb - H_S)}V{f(yb)}M{f(X_DIM - 4)} {f(yb - H_S)}h8M{f(X_DIM - 4)} {f(yb)}h8"
          f"M{f(S_X + C_S + 4)} {f(yb - H_S)}H{f(X_DIM - 7)}M{f(S_X + 4)} {f(yb)}H{f(X_DIM - 7)}")
    wall = f'<rect class="poche" x="{f(S_X - WALL_T)}" y="{f(E_TY)}" width="{WALL_T}" height="{f(yb + WALL_DOWN - E_TY)}"/>'
    body = f'<g class="vc"><path class="poche" d="{solid}"/><path class="sp" d="{face}"/><path class="dm ms{HC}" d="{hc}"/></g>'
    marks = f'<path class="dm ms{HY}" d="{hy}"/>'
    if full:
        return (f'<g class="{cls}"><g class="fade" style="--d:.5s">{wall}{body}</g>'
                f'<g class="fade" style="--d:1s">{marks}</g></g>')
    return f'<g class="{cls}">{wall}{body}{marks}</g>'


def dots(n, cls):
    w = WT / n
    return f'<g class="{cls}">' + "".join(f'<circle class="cd mf{HS}" cx="{f(E_X0 + (j + 0.5) * w)}" cy="{f(DOT_Y)}" r="1.9"/>' for j in range(n)) + "</g>"


def detail():
    """Hücre detayı: üst sol hücrenin sol alt köşesi büyütülür; kenar ile oyuk arasındaki pay ölçülür."""
    cx, cy, r = DC
    kx, ky, g = corner()
    sx, sy = E_X0, E_TY + H_S                          # detayın alındığı köşe
    o = ['<g class="fade" style="--d:1.1s">']
    o.append(f'<circle class="dm ms{HD}" cx="{f(sx)}" cy="{f(sy)}" r="{RING_R}"/>')
    o.append(f'<path class="ld" d="M{f(sx - 2.5)} {f(sy + RING_R - 0.4)}L{f(cx - 3)} {f(cy - r)}"/>')
    o.append(f'<g clip-path="url(#{NS}-dc)">')
    o.append(f'<rect class="poche" x="{f(kx)}" y="{f(cy - r - 2)}" width="{f(cx + r + 2 - kx)}" height="{f(ky - cy + r + 2)}"/>')
    ix, iy = kx + g, ky - 0.6 * g                      # oyuğun köşesi
    o.append(f'<g class="dl"><path class="cover" d="M{f(ix)} {f(cy - r - 14)}V{f(iy)}H{f(cx + r + 14)}V{f(cy - r - 14)}Z"/>'
             f'<path class="di" d="M{f(ix)} {f(cy - r - 14)}V{f(iy)}H{f(cx + r + 14)}"/></g>')
    o.append(f'<path class="do" d="M{f(kx)} {f(cy - r - 2)}V{f(ky)}H{f(cx + r + 2)}"/>')
    yd = cy - 15
    o.append(f'<g class="dd"><path class="dm ms{HD}" d="M{f(kx)} {f(yd)}H{f(ix)}M{f(kx)} {f(yd - 4)}v8M{f(ix)} {f(yd - 4)}v8"/></g>')
    o.append("</g>")
    o.append(f'<circle class="dm" cx="{f(cx)}" cy="{f(cy)}" r="{r}"/>')
    o.append("</g>")
    return "".join(o)


def labels():
    """Dört değişkenin adı ve değeri, adını verdiği ölçünün yanında. Değer sırası gelince öteki iki değere döner."""
    o = ['<g class="fade" style="--d:1s">']
    for i, (tr, en, _, _, orig, unit, alt) in enumerate(VARS):
        x, y = LABEL[i]
        if i == HY:                                  # ad ve değer tek yazı: ölçü işaretinin yanından başlar, EN kısa adda kopmaz
            for j, v in enumerate((orig,) + alt):
                o.append(text(X_DIM + 8, y, f"{tr} {v}{unit}", f"vl q{i}{j}" + (" alt" if j else ""), f"{en} {v}{unit}"))
            continue
        o.append(text(x, y, tr, "nm", en))
        for j, v in enumerate((orig,) + alt):
            o.append(text(x + GAP, y, f"{v}{unit}", f"vl q{i}{j}" + (" alt" if j else "")))
    o.append("</g>")
    return "".join(o)


def ghosts():
    """Aramanın denediği aday biçimler: görünüşte dış çizgi, kesitte yüz. Vurgu renginde yanıp sönerler."""
    o = []
    for s, group in enumerate(CAND):
        for k, (n, hy, hc) in enumerate(group):
            h, c = hy * U, hc * U
            sil = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in silhouette(n, h)) + "Z"
            d, _ = profile(n, h, c)
            o.append(f'<path class="gh c{s}{k}" d="{sil}M{f(S_X)} {f(E_TY + n * h)}{d}"/>')
    return "".join(o)


def block(i):
    """Sonuç satırı: orijinal (çerçeveli) ve aramanın vardığı (dolu) çubuk; sıfırdan başlar, değerle orantılı."""
    (tr, en), (v0, v1), (ftr, fen) = RESULTS[i]
    l0 = BAR_L * float(v0) / float(v1)
    en0, en1 = (fen.format(v0), fen.format(v1)) if fen != ftr else (None, None)
    o = [f'<g class="r{i}"><g class="fade" style="--d:1.2s">', text(0, 0, tr, "cap", en),
         f'<rect class="b0" x="0" y="{ROW0}" width="{f(l0)}" height="{BAR_H}"/>',
         text(l0 + 9, ROW0 + BAR_H - 0.5, ftr.format(v0), "v0", en0), "</g>"]
    o.append(dyn(f'<g class="{A.cls("show", T_S[i], 0.2)}"><rect class="b1 g{i}" x="0" y="{ROW1}" width="{BAR_L}" height="{BAR_H}"/></g>',
                 f'<g class="{A.cls("show", T_S[i] + T_VAL, 0.3)}">' + text(BAR_L + 9, ROW1 + BAR_H - 0.5, ftr.format(v1), "v1", en1) + "</g>"))
    o.append("</g>")
    return "".join(o)


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def swap3(prefix, a, b, c):
    """Üç hâl arasında geçiş: 0 (orijinal) -> 1 -> 2 -> 0. a, b, c: geçişlerin (baş, son) anları."""
    return [kf(prefix + "0", f"0%,{p(a[0])}%{{opacity:1}}", f"{p(a[1])}%,{p(c[0])}%{{opacity:0}}", f"{p(c[1])}%,100%{{opacity:1}}"),
            kf(prefix + "1", f"0%,{p(a[0])}%{{opacity:0}}", f"{p(a[1])}%,{p(b[0])}%{{opacity:1}}", f"{p(b[1])}%,100%{{opacity:0}}"),
            kf(prefix + "2", f"0%,{p(b[0])}%{{opacity:0}}", f"{p(b[1])}%,{p(c[0])}%{{opacity:1}}", f"{p(c[1])}%,100%{{opacity:0}}")]


def moves(i):
    """i. değişkenin geçiş anları: (düşüğe gidiş), (yükseğe gidiş), (dönüş)."""
    a0, a1, b0, b1, c0, c1 = (T_VAR[i] + d for d in TURN)
    return (a0, a1), (b0, b1), (c0, c1)


def glide(name, i, lo, hi, rest):
    """Sürekli değişen değişken: orijinal -> düşük -> yüksek -> orijinal (transform değerleri)."""
    ease = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
    a, b, c = moves(i)
    return kf(name, f"0%,{p(a[0])}%{{transform:{rest};{ease}}}", f"{p(a[1])}%,{p(b[0])}%{{transform:{lo};{ease}}}",
              f"{p(b[1])}%,{p(c[0])}%{{transform:{hi};{ease}}}", f"{p(c[1])}%,100%{{transform:{rest}}}")


def keyframes():
    out = []
    quick = 0.16
    mid = lambda m: ((m[0] + m[1]) / 2 - quick / 2, (m[0] + m[1]) / 2 + quick / 2)      # noqa: E731
    step = lambda m: (m[0], m[0] + 0.22)                                              # noqa: E731
    for i in range(len(VARS)):
        a, b, c = moves(i)
        t0, t1 = T_VAR[i], T_VAR[i] + TURN[-1]
        # sıra bu değişkendeyken ölçü işareti vurgu renginde
        for kind, prop in (("ms", "stroke"), ("mf", "fill")):
            out.append(kf(f"{kind}{i}", f"0%,{p(t0)}%{{{prop}:var(--ink2)}}", f"{p(t0 + 0.15)}%,{p(t1)}%{{{prop}:var(--hot)}}",
                          f"{p(t1 + 0.2)}%,100%{{{prop}:var(--ink2)}}"))
        # değer yazısı: kademeli değişkende biçimle birlikte, sürekli değişkende yolun ortasında döner
        out += swap3(f"q{i}", *((step(a), step(b), step(c)) if i == HS else (mid(a), mid(b), mid(c))))
    k = lambda v, i: pc(v / ORIG[i])                   # noqa: E731
    out.append(glide("vy", HY, f"scaleY({k(ALT[HY][0], HY)})", f"scaleY({k(ALT[HY][1], HY)})", "scaleY(1)"))
    out.append(glide("vc", HC, f"scaleX({k(ALT[HC][0], HC)})", f"scaleX({k(ALT[HC][1], HC)})", "scaleX(1)"))
    out += swap3("hs", *(step(m) for m in moves(HS)))
    out += swap3("hd", *moves(HD))
    g = D_S * MAG
    shift = lambda v: f"translate({pc((v / ORIG[HD] - 1) * g)}px,{pc(-0.6 * (v / ORIG[HD] - 1) * g)}px)"     # noqa: E731
    out.append(glide("dl", HD, shift(ALT[HD][0]), shift(ALT[HD][1]), "translate(0px,0px)"))
    out.append(glide("dd", HD, f"scaleX({k(ALT[HD][0], HD)})", f"scaleX({k(ALT[HD][1], HD)})", "scaleX(1)"))
    # arama: adaylar yanıp söner, çubuk adım adım uzar
    for s, group in enumerate(CAND):
        for j in range(len(group)):
            t = T_S[s] + 0.1 + j * C_STEP
            out.append(kf(f"c{s}{j}", f"0%,{p(t)}%{{opacity:0}}", f"{p(t + C_IN)}%,{p(t + C_IN + C_HOLD)}%{{opacity:1}}",
                          f"{p(t + C_IN + C_HOLD + C_OUT)}%,100%{{opacity:0}}"))
        s0 = float(RESULTS[s][1][0]) / float(RESULTS[s][1][1])
        ease = "animation-timing-function:cubic-bezier(.3,0,.2,1)"
        rows, prev = [], s0
        for j, gain in zip(GAIN_AT, GAIN):
            t = T_S[s] + 0.1 + j * C_STEP + C_IN + 0.08
            rows.append(f"{p(t)}%{{transform:scaleX({pc(prev)});{ease}}}")
            prev = s0 + (1 - s0) * gain
            rows.append(f"{p(t + 0.2)}%{{transform:scaleX({pc(prev)})}}")
        out.append(kf(f"g{s}", f"0%{{transform:scaleX({pc(s0)})}}", *rows, f"{R0}%{{transform:scaleX(1)}}", f"{R1}%,100%{{transform:scaleX({pc(s0)})}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    kx = corner()[0]
    place = lambda d: "".join(f".{NS} .{k}{{transform:translate({pc(x)}px,{pc(y)}px)}}" for k, (x, y) in d.items())      # noqa: E731
    fonts = lambda i: "".join(f".{NS} .{c}{{font-size:{pc(v[i])}px}}" for c, v in FONT.items())                           # noqa: E731
    run = lambda names: "".join(f".{NS} .{n}{{animation:{NS}-{n} {loop}}}" for n in names)                                # noqa: E731
    names = ["vy", "vc", "dl", "dd"] + [f"{k}{j}" for k in ("hs", "hd") for j in range(3)]
    names += [f"q{i}{j}" for i in range(len(VARS)) for j in range(3)] + [f"ms{i}" for i in range(len(VARS))] + [f"mf{HS}"]
    names += [f"c{s}{j}" for s, grp in enumerate(CAND) for j in range(len(grp))] + [f"g{s}" for s in range(len(CAND))]
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
{place(PLACE)}
.{NS} .cl,.{NS} .ci,.{NS} .sp,.{NS} .dm,.{NS} .do,.{NS} .di,.{NS} .ld,.{NS} .gh,.{NS} .b0{{fill:none;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}}
.{NS} .cl{{stroke:var(--ink);stroke-width:1.3}}
.{NS} .ci{{stroke:var(--ink3);stroke-width:.9}}
.{NS} .sp{{stroke:var(--ink);stroke-width:1.5}}
.{NS} .dm{{stroke:var(--ink2);stroke-width:1.1}}
.{NS} .do{{stroke:var(--ink);stroke-width:1.5}}
.{NS} .di{{stroke:var(--ink2);stroke-width:1.1}}
.{NS} .ld{{stroke:var(--ink3);stroke-width:.9}}
.{NS} .gh{{stroke:var(--hot);stroke-width:1.5;opacity:0}}
.{NS} .cd{{fill:var(--ink2)}}
.{NS} .b0{{stroke:var(--ink2);stroke-width:1.1}}
.{NS} .b1{{fill:var(--hot);fill-opacity:.85;transform-box:fill-box;transform-origin:0 50%}}
.{NS} .vy{{transform-origin:0px {pc(E_TY)}px}}
.{NS} .vc{{transform-origin:{pc(S_X)}px 0px}}
.{NS} .dd{{transform-origin:{pc(kx)}px 0px}}
.{NS} .hs1,.{NS} .hs2,.{NS} .hd1,.{NS} .hd2{{opacity:0}}
{fonts(0)}
.{NS} .nm{{fill:var(--ink2);text-anchor:end}}
.{NS} .vl{{fill:var(--ink)}}
.{NS} .vl.alt{{fill:var(--hot);font-weight:600;opacity:0}}
.{NS} .cap,.{NS} .v0{{fill:var(--ink2)}}
.{NS} .v1{{fill:var(--hot);font-weight:600}}
{A.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{run(names)}
{keyframes()}
{A.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(1)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(2)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}{place(PLACE_M)}{kit.base_css_mobile(NS)}{kit.phone_fonts(NS, {c: v[3] for c, v in FONT.items()}, W, 2)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    variants = [(N_S, "hs0", True), (ALT[HS][0], "hs1", False), (ALT[HS][1], "hs2", False)]
    o = ['<g class="gd">']
    o.append(draw_path("ink h", seg(E_X0 - 12, E_TY, S_X + 138, E_TY, 0.3, 0, 0.4), 0.1, 0.7))       # iki izdüşümün ortak üst kotu
    o.append('<g class="vy">' + "".join(field(n, cls, full) + section(n, cls, full) for n, cls, full in variants) + "</g>")
    o.append('<g class="fade" style="--d:1s">' + "".join(dots(n, cls) for n, cls, _ in variants) + "</g>")
    o.append(detail())
    o.append(labels())
    o.append(ghosts())
    o.append("</g>")
    o += [block(i) for i in range(len(RESULTS))]
    cx, cy, r = DC
    defs = f'<defs><clipPath id="{NS}-dc"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r - 0.5)}"/></clipPath></defs>'
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + o + ["</g></svg>"])


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


def seg_dist(pt, a, b):
    (px, py), (ax, ay), (bx, by) = pt, a, b
    den = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0.0 if den == 0 else max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / den))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def poly_dist(pt, poly):
    return min(seg_dist(pt, a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


def states():
    """Çizimin geçtiği bütün hâller: (hücre sayısı, hücre yüksekliği cm, hücre çıkıntısı cm)."""
    n, hy, hc = ORIG[HS], ORIG[HY], ORIG[HC]
    return [(n, hy, hc)] + [(n, v, hc) for v in ALT[HY]] + [(v, hy, hc) for v in ALT[HS]] + [(n, hy, v) for v in ALT[HC]]


def check(svg):
    # sayfadaki değerler: orijinaller, aralıklar, varyasyon görselindeki ara değerler
    assert ORIG == [25, 8, 7, 2] and [v[2:4] for v in VARS] == [(10, 50), (7, 9), (5, 8), (1, 3)]
    assert ALT == [(21, 29), (7, 9), (5, 8), (1, 3)]
    assert all(lo <= a < orig < b <= hi for _, _, lo, hi, orig, _, (a, b) in VARS)
    assert [r[1] for r in RESULTS] == [("21.81", "35.04"), ("1.337", "1.499")]
    assert all(float(v1) > float(v0) for _, (v0, v1), _ in RESULTS)
    # ölçek: yükseklik, çıkıntı ve detay aynı ölçekte; detay dairesi MAG kat büyütür
    assert (H_S, C_S, D_S) == (25 * U, 7 * U, 2 * U) and N_S == 8
    assert hdr.tiers(N_S, H_S, E_CX, E_TY, WT)[0][0][:2] == (E_X0, WT / N_S) and len(rows_of(N_S)) == hdr.N0
    kx, ky, g = corner()
    assert abs(g - ORIG[HD] * U * MAG) < 1e-9 and kx + ALT[HD][1] * U * MAG < DC[0] + DC[2] - 8        # en büyük detay dairenin içinde
    # görünüş ile kesit aynı kademeleri gösterir: kesitin her kademesi görünüşteki sıranın kotunda
    for n in (N_S,) + ALT[HS]:
        _, pts = profile(n)
        tops = sorted({round(y, 6) for _, y in pts[3::3]})
        assert tops == sorted(round(r[0][2], 6) for r in rows_of(n))
        assert abs(max(x for x, _ in pts) - (S_X + n * C_S)) < 1e-9                                   # toplam taşma = kademe sayısı x çıkıntı
    # çizimin geçtiği her hâl yerine sığar: detay dairesine, etiketlere ve alt kenara değmez
    dcx, dcy, dr = DC
    ring = (E_X0, E_TY + H_S)
    lead = ((ring[0] - 2.5, ring[1] + RING_R), (dcx - 3, dcy - dr))
    label_top = {i: LABEL[i][1] - 16 for i in range(len(VARS))}
    for n, hy, hc in states():
        h, c = hy * U, hc * U
        cells = [cc for row in rows_of(n, h) for cc in row]
        polys = [hdr.cell_poly(cc) for cc in cells]
        assert min(poly_dist((dcx, dcy), q) for q in polys) > dr + 5, (n, hy)
        assert all(not hdr.inside((dcx, dcy), q) for q in polys)
        for k in range(11):                                                                           # kılavuz çizgisi hücrelere değmez
            q = (lead[0][0] + (lead[1][0] - lead[0][0]) * k / 10, lead[0][1] + (lead[1][1] - lead[0][1]) * k / 10)
            assert all(not hdr.inside(q, poly) for poly in polys[1:]) and min(poly_dist(q, poly) for poly in polys[1:]) > 3, (n, hy, k)
        bottom = E_TY + n * h
        foot = bottom + WALL_DOWN * (h / H_S)                                                          # duvarın alt ucu
        assert bottom < label_top[HD] - 4 and PLACE["gd"][1] + foot < H - 12
        assert PLACE_M["gd"][1] + foot < PLACE_M["r0"][1] - FONT["cap"][3] - 6
        _, pts = profile(n, h, c)
        name_left = X_DIM + 8
        assert all(x < name_left - 12 for x, y in pts if label_top[HY] - 10 < y < LABEL[HY][1] + 12), (n, hy, hc)
        assert max(x for x, _ in pts) < S_X + 138 - 12                                                # ortak üst çizgi kesitin ucunu aşar
    assert X_DIM + 4 < LABEL[HY][0] - text_w(VARS[HY][0], max(FONT["nm"])) - 4
    # adaylar: sayfadaki aralıkların içinde, orijinalden farklı, çizim alanına sığar
    for group in CAND:
        assert len(group) == len(CAND[0]) and max(GAIN_AT) == len(group) - 1
        for n, hy, hc in group:
            assert VARS[HS][2] <= n <= VARS[HS][3] and VARS[HY][2] <= hy <= VARS[HY][3] and VARS[HC][2] <= hc <= VARS[HC][3]
            assert (n, hy, hc) != (ORIG[HS], ORIG[HY], ORIG[HC]) and n * hy <= N_S * ALT[HY][1]
    assert CAND[0] != CAND[1] and list(GAIN) == sorted(GAIN) and GAIN[-1] == 1.0
    # sonuç çubukları: sıfırdan başlar, değerle orantılı
    for i, (_, (v0, v1), _) in enumerate(RESULTS):
        l0 = BAR_L * float(v0) / float(v1)
        assert f'width="{f(l0)}"' in svg and abs(l0 / BAR_L - float(v0) / float(v1)) < 1e-9
    # yazılar: yalnız sayfadaki adlar ve sayılar
    strings = re.findall(r">([^<>]+)</text>", svg) + re.findall(r'data-en="([^"]+)"', svg)
    page = {"25", "21", "29", "8", "7", "9", "5", "2", "1", "3", "21.81", "35.04", "1.337", "1.499", "50"}
    assert set(re.findall(r"\d+(?:\.\d+)?", " ".join(strings))) <= page, sorted(set(re.findall(r"\d+(?:\.\d+)?", " ".join(strings))) - page)
    assert all(any(t.startswith(v[k]) for t in strings) for v in VARS for k in (0, 1))
    assert "%21.81" in strings and "21.81%" in strings and "1.499 dB" in strings and "," not in "".join(strings)
    # yerleşim: geniş ve orta ekranda etiketler birbirine, sonuçlara ve kenara değmez (iki dilde)
    for fi in (0, 1, 2):
        ox = PLACE["gd"][0]
        ends = {}
        for i, v in enumerate(VARS):
            x, y = LABEL[i]
            for lang in (0, 1):
                left = ox + x - text_w(v[lang], FONT["nm"][fi])
                right = ox + x + GAP + max(text_w(f"{val}{v[5]}", FONT["vl"][fi]) for val in (v[4],) + v[6])
                assert left > 12 and right < PLACE["r0"][0] - 24, (fi, i, lang)
                ends[i, lang] = (left, right)
        assert all(ends[HS, lang][1] + 14 < ends[HC, lang][0] for lang in (0, 1)), fi                 # üst satırdaki iki etiket
        for i, ((tr, en), (v0, v1), (ftr, fen)) in enumerate(RESULTS):
            bx, by = PLACE[f"r{i}"]
            widest = BAR_L + 9 + max(text_w(ftr.format(v1), FONT["v1"][fi]), text_w(fen.format(v1), FONT["v1"][fi]))
            assert bx + max(widest, text_w(tr, FONT["cap"][fi]), text_w(en, FONT["cap"][fi])) < W - 40
            assert ROW1 - (ROW0 + BAR_H) >= FONT["v1"][fi] - 6 and ROW0 >= 12                         # satırlar birbirine değmez
        assert PLACE["r1"][1] - PLACE["r0"][1] >= ROW1 + BAR_H + FONT["cap"][fi] + 12
        assert PLACE["gd"][1] + LABEL[HD][1] + 8 < H and PLACE["r1"][1] + ROW1 + BAR_H + 10 < H
    # dar ekran: 600 birimlik sütun, kök 2 kat; yazı en az 11 px, çerçeve en çok 440 px
    px_h = kit.phone_frame(W, H_M)
    ox, oy = PLACE_M["gd"]
    for i, v in enumerate(VARS):
        x, y = LABEL[i]
        for lang in (0, 1):
            left = ox + x - text_w(v[lang], FONT["nm"][3])
            right = ox + x + GAP + max(text_w(f"{val}{v[5]}", FONT["vl"][3]) for val in (v[4],) + v[6])
            assert left >= 8 and right <= W_M - 8, (i, lang, left, right)
    for lang in (0, 1):
        hs_right = ox + LABEL[HS][0] + GAP + text_w("8", FONT["vl"][3])
        assert hs_right + 14 < ox + LABEL[HC][0] - text_w(VARS[HC][lang], FONT["nm"][3])
    assert ox + DC[0] - DC[2] >= 8 and oy + LABEL[HD][1] + 8 < PLACE_M["r0"][1] - FONT["cap"][3]
    for i, ((tr, en), (v0, v1), (ftr, fen)) in enumerate(RESULTS):
        bx, by = PLACE_M[f"r{i}"]
        widest = BAR_L + 9 + max(text_w(ftr.format(v1), FONT["v1"][3]), text_w(fen.format(v1), FONT["v1"][3]))
        assert bx >= 8 and bx + max(widest, text_w(tr, FONT["cap"][3]), text_w(en, FONT["cap"][3])) <= W_M - 8
        assert 2 * (by + ROW1 + BAR_H + 10) <= H_M
    assert PLACE_M["r1"][1] - PLACE_M["r0"][1] >= ROW1 + BAR_H + FONT["cap"][3] + 8
    # sağ alt köşe boş kalır (geniş ve dar ekranda)
    assert PLACE["r1"][1] + ROW1 + BAR_H < H - 40 and 2 * (PLACE_M["r1"][0] + BAR_L + 9 + text_w("1.499 dB", FONT["v1"][3])) < W - 80
    # zaman: dört değişken sırayla, sonra iki arama; döngü 12-18 sn
    assert all(b - a >= TURN[-1] + 0.1 for a, b in zip(T_VAR, T_VAR[1:])) and T_VAR[-1] + TURN[-1] + 0.3 <= T_S[0]
    search = 0.1 + (len(CAND[0]) - 1) * C_STEP + C_IN + C_HOLD + C_OUT
    assert search <= T_VAL + 0.2 and T_S[0] + T_VAL + 0.3 <= T_S[1]
    assert 1.5 < T_DIP0 - (T_S[1] + T_VAL + 0.3) < 3 and T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18
    print(f"döngü {T} sn; dar ekranda çerçeve {px_h:.0f} px, yazı {kit.phone_px(min(v[3] for v in FONT.values()), W, 2):.1f} px")


if __name__ == "__main__":
    drawing = build()
    check(drawing)
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "mukarnas-search.svg"), drawing)
