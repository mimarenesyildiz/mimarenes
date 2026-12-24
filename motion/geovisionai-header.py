# -*- coding: utf-8 -*-
"""GeoVisionAI başlık animasyonunun üreteci.

Üç durak yan yana durur ve soldaki hiç kaybolmaz:

  1. Solda taranmış odanın kaba mesh'i: kenarı oynak, yer yer delik, benekli.
     Döngü boyunca ve hareketsiz karede yerinde kalır.
  2. Altı yüzeyi ondan ayrılıp ortada birer görünüş olur. Tarama çizgisi
     geçerken pencereler ve kapı maskelenir; maskeler de döngü sonuna kadar
     yerinde kalır.
  3. Maskelerin üstünde temiz çizgiler belirir, görünüşlerden ayrılıp sağda
     üç boyutlu modele kapanır.

Son kare (ve hareketsiz hâl): kaba tarama | maskeli görünüşler | temiz model.
Bu yüzden her yüzeyin üç kopyası çizilir: solda duran (A), ortaya uçup kalan
(B), ortadan sağa uçan temiz yüzey (C). B, kutudan ayrılırken belirir.

Örnek oda sayfadaki şekillerle aynıdır: doğu ve güney duvarında birer
pencere, kuzey duvarında bir kapı; batı duvarında yalnızca bir tablo vardır
ve yapı elemanı olmadığı için maskelenmez, modele de girmez. Tavan ve
tabanda eleman yoktur. Oda ölçüsü sayfada yazmaz; kutu şemadır, çizimde yazı
ve sayı yoktur.

Geniş ve dar ekran aynı çizimi kullanır; durakların yeri ve ölçeği CSS
değişkenleridir (--k, --kt, --cl, --cr, --x-*, --y-*). Dar ekranda çerçeve
3:2 olur ve çizimin yalnız ortası (285..915) görünür: üç durak küçülüp o
aralığa sığar, görünüşler 3x2 yerine 2x3 dizilir. Hareketler ekran
genişliğine göre ad değiştirmez (yalnız değişkenler değişir); böylece
genişlik eşiği aşıldığında döngü kopmaz.

Kullanım:  python motion/geovisionai-header.py     -> motion/geovisionai-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, rect_sk, blob                 # noqa: E402

kit.seed(3501)
NS = "mgv"

# ------------------------------------------------------------------ geometri
W, H = 1200, 420
CX, CY = 600, 210          # çizimin ortası
L = 120                    # odanın kenarı (küp) ve bir görünüşün kenarı, yüzeyin kendi biriminde
C30, S30 = 0.866, 0.5

# yüzeyler: ad -> izometrik matris (a, b, c, d, e, f), kutunun merkezine göre; (u, v) yüzeyin kendi düzlemi
ISO = {
    "floor": (C30, S30, -C30, S30, 0, 0),
    "N": (C30, S30, 0, 1, 0, -L),                    # arka sağ duvar
    "W": (-C30, S30, 0, 1, 0, -L),                   # arka sol duvar
    "S": (C30, S30, 0, 1, -C30 * L, -S30 * L),       # ön sol duvar
    "E": (C30, -S30, 0, 1, 0, 0),                    # ön sağ duvar
    "ceil": (C30, S30, -C30, S30, 0, -L),
}
ORDER = ["floor", "N", "W", "S", "E", "ceil"]        # arkadan öne çizim sırası; yüzeyler de bu sırayla yola çıkar
FRONT = ("S", "E", "ceil")                           # kutuda dışarıdan görünen yüzeyler

# yapı elemanları: yüzey -> (tür, x, y, en, boy), yüzeyin kendi düzleminde
PARTS = {
    "E": ("window", 28, 30, 64, 46),
    "S": ("window", 24, 32, 72, 44),
    "N": ("door", 72, 42, 30, 78),
}
PICTURE = ("W", 38, 40, 44, 26)                      # tablo: yapı elemanı değil, maskelenmez
BOX_PAD = 6                                          # sınırlayıcı kutunun maskeden payı
# taramadaki yırtıklar (verinin eksik kaldığı yerler): yüzey -> (x, y, yarı en, yarı boy, dönüş derecesi)
HOLES = {"S": (95, 97, 9, 5, 20), "ceil": (84, 34, 10, 6, -15), "N": (28, 25, 8, 5, 30), "floor": (42, 80, 10, 6, 10)}
EDGE = (0, 0.05, 0.27, 0.5, 0.73, 0.95)              # kaba kenarın noktaları: köşeye yakın iki nokta köşeyi keskin tutar

# iki yerleşim. Geniş: çizimin tamamı görünür, görünüşler 3 x 2. Dar: yalnız ortası görünür, görünüşler 2 x 3.
WIDE = {"span": (0, W), "k": 1.0, "kt": 1.0, "gap": 16, "cl": 190.0, "cr": 1010.0, "ak": 1.0, "scan": (8, 12),
        "grid": {"N": (0, 0), "E": (1, 0), "ceil": (2, 0), "S": (0, 1), "W": (1, 1), "floor": (2, 1)}}
NARROW_SPAN = (CX - H * 1.5 / 2, CX + H * 1.5 / 2)   # 3:2 çerçevede görünen aralık
NARROW_K, NARROW_MARGIN = 0.78, 18
NARROW = {"span": NARROW_SPAN, "k": NARROW_K, "kt": 0.7, "gap": 12, "ak": 0.72, "scan": (6, 10),
          "cl": round(NARROW_SPAN[0] + NARROW_MARGIN + C30 * L * NARROW_K),
          "cr": round(NARROW_SPAN[1] - NARROW_MARGIN - C30 * L * NARROW_K),
          "grid": {"N": (0, 0), "E": (1, 0), "S": (0, 1), "W": (1, 1), "ceil": (0, 2), "floor": (1, 2)}}
ARROW = 34                                           # okun boyu (--ak ile ölçeklenir)
SCAN_LEN = 100                                       # tarama çizgisinin çizimdeki boyu (--sl ile uzar)
CORNER = {"wide": 34, "narrow": 60}                  # çerçevenin sağ alt köşesinde boş kalacak kare (çizim birimi)


def geom(lay):
    """Yerleşimin türetilmiş ölçüleri: görünüşlerin yeri, okların ve tarama çizgisinin yeri."""
    side = L * lay["kt"]
    cols = 1 + max(c for c, _ in lay["grid"].values())
    rows = 1 + max(r for _, r in lay["grid"].values())
    gw, gh = cols * side + (cols - 1) * lay["gap"], rows * side + (rows - 1) * lay["gap"]
    gx0, gy0 = CX - gw / 2, CY - gh / 2
    half = C30 * L * lay["k"]                         # kutunun yarı genişliği
    px, py = lay["scan"]
    return {
        "side": side, "cols": cols, "rows": rows, "gx0": gx0, "gy0": gy0, "gw": gw, "gh": gh, "half": half,
        "tile": {n: (gx0 + c * (side + lay["gap"]), gy0 + r * (side + lay["gap"])) for n, (c, r) in lay["grid"].items()},
        "a1": (lay["cl"] + half + gx0) / 2, "a2": (gx0 + gw + lay["cr"] - half) / 2,
        "s0": gx0 - px, "s1": gx0 + gw + px, "sy": gy0 - py, "sl": (gh + 2 * py) / SCAN_LEN,
    }


# ------------------------------------------------------------------ zamanlama (sn)
T = 12.0
D0 = 0.7
FLY, ST = 1.4, 0.07                  # bir yüzeyin uçuşu; yüzeyler arası gecikme (--s)
T_OPEN0 = 0.6                        # yüzeyler kutudan ayrılır
T_SCAN0, T_SCAN1 = 2.8, 4.6          # tarama çizgisi görünüşleri geçer
MASK_AT = {0: 0.2, 1: 0.62}          # maskenin belirdiği an: sütun -> taramanın kaçta kaçı
T_CRV = 5.1                          # temiz çizgiler belirir
T_FOLD0 = 6.1                        # temiz yüzeyler modele kapanır
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 10.8, 11.2, 11.25, 11.65, 11.95
EASE = "cubic-bezier(.65,0,.25,1)"
LAST = (len(ORDER) - 1) * ST         # son yüzeyin gecikmesi


def p(t):
    return pc(t / T * 100)


R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def mat(m):
    return "matrix(" + ",".join(pc(v) for v in m) + ")"


def at_box(name, side):
    """Yüzeyin kutudaki hâli; side: 'cl' soldaki tarama, 'cr' sağdaki model."""
    return f"translate(var(--{side}),{CY}px) scale(var(--k)) {mat(ISO[name])}"


def at_tile(name):
    """Yüzeyin ortadaki görünüş hâli."""
    return f"translate(var(--x-{name}),var(--y-{name})) scale(var(--kt)) matrix(1,0,0,1,0,0)"


# ------------------------------------------------------------------ yüzeyler
def ring(x, y, w, h, steps):
    """Dikdörtgenin çevresinde, her kenarda `steps` oranlarındaki noktalar."""
    pts = []
    for t in steps:
        pts.append((x + w * t, y))
    for t in steps:
        pts.append((x + w, y + h * t))
    for t in steps:
        pts.append((x + w - w * t, y + h))
    for t in steps:
        pts.append((x, y + h - h * t))
    return pts


def hole(cx, cy, rx, ry, deg):
    """Taramadaki yırtık: düzgün olmayan, yatık bir leke (pencere ya da kapıya benzemesin diye köşesiz)."""
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    pts = []
    for k in range(7):
        a = 2 * math.pi * k / 7
        r = 1 + kit.rnd.uniform(-0.28, 0.28)
        x, y = rx * r * math.cos(a), ry * r * math.sin(a)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return f'<path class="hole" d="{blob(pts, 0, 0.8)}"/>'


def rough(name):
    """Taranmış yüzey: kenarı oynak leke, benek dokusu, delik ve ham çizgiler."""
    o = [f'<path class="sil" d="{blob(ring(0, 0, L, L, EDGE), -0.4, 1.7)}"/>',
         f'<rect class="tex" x="3" y="3" width="{L - 6}" height="{L - 6}" fill="url(#{NS}-dots)"/>']
    if name in HOLES:
        o.append(hole(*HOLES[name]))
    if name in PARTS:
        kind, x, y, w, h = PARTS[name]
        d = rect_sk(x, y, w, h, 0.35, 1.4)
        d += f"M{f(x + w / 2)} {y}V{y + h}" if kind == "window" else f"M{f(x + w - 6)} {f(y + h / 2)}h.1"
        o.append(f'<path class="obj" d="{d}"/>')
    if name == PICTURE[0]:
        _, x, y, w, h = PICTURE
        o.append(f'<path class="obj" d="{rect_sk(x, y, w, h, 0.35, 1.2)}"/>')
    return "".join(o)


def bbox_of(name):
    """Maskenin sınırlayıcı kutusu: payı kadar geniş, yüzeyin dışına taşmaz."""
    _, x, y, w, h = PARTS[name]
    x0, y0 = max(0, x - BOX_PAD), max(0, y - BOX_PAD)
    return x0, y0, min(L, x + w + BOX_PAD) - x0, min(L, y + h + BOX_PAD) - y0


def marks(name):
    """Görünüşte tarama çizgisi geçince beliren maske ve sınırlayıcı kutu."""
    if name not in PARTS:
        return ""
    _, x, y, w, h = PARTS[name]
    col = "ab"[WIDE["grid"][name][0]]
    bx, by, bw, bh = bbox_of(name)
    return (f'<path class="mask m{col}" d="{blob(ring(x, y, w, h, (0, 0.25, 0.5, 0.75)), 1.2, 2.2)}"/>'
            f'<rect class="bbox m{col}" x="{f(bx)}" y="{f(by)}" width="{f(bw)}" height="{f(bh)}"/>')


def clean(name):
    """Modelin yüzeyi: boş kâğıt, keskin çerçeve; yapı elemanı vurgu renginde temiz dikdörtgen."""
    o = [f'<rect class="cbg" width="{L}" height="{L}"/>']
    if name in PARTS:
        _, x, y, w, h = PARTS[name]
        o.append(f'<rect class="crv" x="{x}" y="{y}" width="{w}" height="{h}"/>')
    o.append(f'<path class="frame" d="{rect_sk(0, 0, L, L, 0.4, 2.0)}"/>')
    return "".join(o)


def ghost_box():
    """Modelin boş yeri: kutunun silueti (altıgen ve üç iç kenar), merkezine göre."""
    pts = [(0, -L), (C30 * L, -S30 * L), (C30 * L, S30 * L), (0, L), (-C30 * L, S30 * L), (-C30 * L, -S30 * L)]
    d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
    d += f"M0 0V{L}M0 0L{f(C30 * L)} {f(-S30 * L)}M0 0L{f(-C30 * L)} {f(-S30 * L)}"
    return f'<path class="ghost gbox" d="{d}"/>'


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def layout_vars(lay):
    g = geom(lay)
    v = [f"--k:{pc(lay['k'])}", f"--kt:{pc(lay['kt'])}", f"--cl:{pc(lay['cl'])}px", f"--cr:{pc(lay['cr'])}px",
         f"--ak:{pc(lay['ak'])}", f"--a1:{pc(g['a1'])}px", f"--a2:{pc(g['a2'])}px",
         f"--s0:{pc(g['s0'])}px", f"--s1:{pc(g['s1'])}px", f"--sy:{pc(g['sy'])}px", f"--sl:{pc(g['sl'])}"]
    for name in ORDER:
        x, y = g["tile"][name]
        v += [f"--x-{name}:{pc(x)}px", f"--y-{name}:{pc(y)}px"]
    return ";".join(v)


def keyframes():
    out = []
    a, b = T_OPEN0, T_OPEN0 + FLY
    for name in ORDER:
        box, tile = at_box(name, "cl"), at_tile(name)
        # B: kutudan ayrılırken belirir, görünüş olur ve tur bitene kadar orada kalır
        out.append(kf(f"b-{name}",
                      f"0%,{p(a)}%{{opacity:0;transform:{box};animation-timing-function:{EASE}}}",
                      f"{p(a + 0.4)}%{{opacity:1}}",
                      f"{p(b)}%,{R0}%{{opacity:1;transform:{tile}}}",
                      f"{R1}%,100%{{opacity:0;transform:{box}}}"))
        # C: görünüşün üstünde durur, sonra modele kapanır
        out.append(kf(f"c-{name}",
                      f"0%,{p(T_FOLD0)}%{{transform:{tile};animation-timing-function:{EASE}}}",
                      f"{p(T_FOLD0 + FLY)}%,{R0}%{{transform:{at_box(name, 'cr')}}}",
                      f"{R1}%,100%{{transform:{tile}}}"))
    # temiz yüzeyin kâğıdı: görünüşün üstündeyken saydam (maske görünsün), yola çıkınca dolar
    out.append(kf("cbg", f"0%,{p(T_FOLD0)}%{{opacity:0}}", f"{p(T_FOLD0 + 0.45)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # temiz çizgiler: maskelerin üstünde belirir
    out.append(kf("cw", f"0%,{p(T_CRV)}%{{opacity:0}}", f"{p(T_CRV + 0.4)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # maske ve sınırlayıcı kutu: tarama çizgisi sütuna gelince belirir, yerinde kalır
    for col, part in MASK_AT.items():
        t = T_SCAN0 + (T_SCAN1 - T_SCAN0) * part
        out.append(kf(f"m{'ab'[col]}", f"0%,{p(t)}%{{opacity:0}}", f"{p(t + 0.25)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # tarama çizgisi
    s0, s1 = ("transform:translate(var(--s0),var(--sy)) scaleY(var(--sl))", "transform:translate(var(--s1),var(--sy)) scaleY(var(--sl))")
    out.append(kf("scan", f"0%,{p(T_SCAN0 - 0.15)}%{{opacity:0;{s0}}}", f"{p(T_SCAN0)}%{{opacity:1;{s0}}}",
                  f"{p(T_SCAN1)}%{{opacity:1;{s1}}}", f"{p(T_SCAN1 + 0.2)}%,100%{{opacity:0;{s1}}}"))
    # boş yerler: yüzeyler yerine oturunca söner, tur biterken yeniden belirir
    for name, t in (("gt", T_OPEN0 + FLY), ("gb", T_FOLD0 + FLY)):
        out.append(kf(name, f"0%,{p(t - 0.4)}%{{opacity:1}}", f"{p(t + LAST)}%,{p(T_DIP0)}%{{opacity:0}}", f"{p(T_DIP1)}%,100%{{opacity:1}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    late = "var(--T) linear calc(var(--d0) + var(--s)) infinite backwards"
    faces = ""
    for name in ORDER:
        faces += (f".{NS} .gt-{name}{{transform:{at_tile(name)}}}"
                  f".{NS} .b-{name}{{transform:{at_tile(name)};animation:{NS}-b-{name} {late}}}"
                  f".{NS} .c-{name}{{transform:{at_box(name, 'cr')};animation:{NS}-c-{name} {late}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s;{layout_vars(WIDE)}}}
.{NS} .sil{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.4;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:47 4 73 5 31 3 58 4}}
.{NS} .tex{{fill-opacity:.55}}
.{NS} .dots{{fill:var(--ink3)}}
.{NS} .hole{{fill:var(--paper);stroke:var(--ink3);stroke-width:1}}
.{NS} .obj{{fill:none;stroke:var(--ink2);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .mask{{fill:var(--hot);fill-opacity:.42}}
.{NS} .bbox{{fill:none;stroke:var(--hot);stroke-width:1.2;stroke-dasharray:4 3}}
.{NS} .cbg{{fill:var(--paper);animation:{NS}-cbg {late}}}
.{NS} .crv{{fill:var(--hot);fill-opacity:.2;stroke:var(--hot);stroke-width:2}}
.{NS} .frame{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .ghost{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .arrow{{fill:none;stroke:var(--ink3);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .a1{{transform:translate(var(--a1),{CY}px) scale(var(--ak))}}
.{NS} .a2{{transform:translate(var(--a2),{CY}px) scale(var(--ak))}}
.{NS} .cube{{transform:translate(var(--cl),{CY}px) scale(var(--k))}}
.{NS} .gbox{{transform:translate(var(--cr),{CY}px) scale(var(--k))}}
.{NS} .gt{{opacity:0;animation:{NS}-gt {loop}}}
.{NS} .gb{{opacity:0;animation:{NS}-gb {loop}}}
.{NS} .scan{{fill:none;stroke:var(--hot);stroke-width:2;stroke-linecap:round;opacity:0;transform:translate(var(--s1),var(--sy)) scaleY(var(--sl));animation:{NS}-scan {loop}}}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
.{NS} .cw{{animation:{NS}-cw {loop}}}
.{NS} .ma{{animation:{NS}-ma {loop}}}
.{NS} .mb{{animation:{NS}-mb {loop}}}
{faces}
{keyframes()}
@media (max-width:768px){{.{NS}{{{layout_vars(NARROW)}}}.{NS} .sil{{stroke-width:2.6}}.{NS} .tex{{fill-opacity:.8}}.{NS} .hole{{stroke-width:1.8}}.{NS} .obj{{stroke-width:2.4}}.{NS} .bbox{{stroke-width:2.4}}.{NS} .crv{{stroke-width:3.4}}.{NS} .frame{{stroke-width:3}}.{NS} .ghost{{stroke-width:2;stroke-dasharray:2 7}}.{NS} .arrow{{stroke-width:2.6}}.{NS} .scan{{stroke-width:3.4}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = [kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>"]
    o.append(f'<defs><pattern id="{NS}-dots" width="8" height="8" patternUnits="userSpaceOnUse">'
             f'<circle class="dots" cx="2" cy="2" r=".9"/><circle class="dots" cx="6" cy="6" r=".9"/></pattern></defs>')
    faces = {name: rough(name) for name in ORDER}    # A ve B aynı çizimi kullanır

    # duran şeyler: boş yerler, oklar ve soldaki tarama
    o.append('<g class="fade" style="--d:.1s">')
    o.append('<g class="gt">' + "".join(f'<rect class="ghost gt-{n}" width="{L}" height="{L}"/>' for n in ORDER) + "</g>")
    o.append(f'<g class="gb">{ghost_box()}</g>')
    arrow = f"M{f(-ARROW / 2)} 0h{ARROW}m-8 -7l8 7l-8 7"
    o.append(f'<path class="arrow a1" d="{arrow}"/><path class="arrow a2" d="{arrow}"/>')
    o.append('<g class="cube">' + "".join(f'<g transform="{mat(ISO[n])}">{faces[n]}</g>' for n in FRONT) + "</g>")
    o.append("</g>")

    # her turda baştan oynayanlar: görünüşler, tarama çizgisi, temiz yüzeyler
    o.append('<g class="dyn">')
    for k, name in enumerate(ORDER):
        o.append(f'<g class="b-{name}" style="--s:{pc(k * ST)}s">{faces[name]}{marks(name)}</g>')
    o.append(f'<path class="scan" d="M0 0V{SCAN_LEN}"/>')
    o.append('<g class="cw">')
    for k, name in enumerate(ORDER):
        o.append(f'<g class="c-{name}" style="--s:{pc(k * ST)}s">{clean(name)}</g>')
    o.append("</g></g></svg>")
    return "\n".join(o)


def overlap(a, b):
    """İki dikdörtgen (x, y, en, boy) üst üste biniyor mu."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def check():
    # yapı elemanları
    for name, (kind, x, y, w, h) in PARTS.items():
        assert 0 < x and x + w < L and 0 < y and y + h <= L, name            # eleman yüzeyin içinde
        assert kind != "door" or y + h == L, name                            # kapı döşemeye iner
        assert kind != "window" or 2 * x + w == L, name                      # pencere duvarın ortasında
        bx, by, bw, bh = bbox_of(name)
        assert 0 <= bx and bx + bw <= L and 0 <= by and by + bh <= L, name   # sınırlayıcı kutu görünüşün içinde
    assert PICTURE[0] not in PARTS                                           # tablo maskelenmez
    for name, (cx, cy, rx, ry, _) in HOLES.items():
        r = 1.3 * max(rx, ry) + 1                                            # yırtığın en geniş hâli
        assert 6 < cx - r and cx + r < L - 6 and 6 < cy - r and cy + r < L - 6, name
        box = (cx - r, cy - r, 2 * r, 2 * r)
        if name in PARTS:
            assert not overlap(box, bbox_of(name)), name                     # delik elemanın üstüne gelmez
        if name == PICTURE[0]:
            assert not overlap(box, PICTURE[1:]), name
    # iki yerleşim
    assert NARROW_SPAN == (285, 915)
    for key, lay in (("wide", WIDE), ("narrow", NARROW)):
        g = geom(lay)
        x0, x1 = lay["span"]
        assert set(lay["grid"]) == set(ORDER) and len(set(lay["grid"].values())) == len(ORDER), key
        # maskeler iki yerleşimde de aynı anda belirir: kapı ve güney penceresi ilk sütunda, doğu penceresi ikincide
        assert [lay["grid"][n][0] for n in ("N", "S", "E")] == [0, 0, 1], key
        top, bottom = CY - L * lay["k"], CY + L * lay["k"]
        assert x0 + 12 <= lay["cl"] - g["half"] and lay["cr"] + g["half"] <= x1 - 12, key    # kutular çerçevenin içinde
        assert 8 <= top and bottom <= H - 8 and 8 <= g["sy"] and g["sy"] + g["sl"] * SCAN_LEN <= H - 8, key
        assert abs(lay["cl"] + lay["cr"] - 2 * CX) <= 1, key                                 # iki kutu ortaya göre simetrik
        # oklar kutu ile görünüşler arasına sığar
        for ax, left, right in ((g["a1"], lay["cl"] + g["half"], g["gx0"]), (g["a2"], g["gx0"] + g["gw"], lay["cr"] - g["half"])):
            assert left + 8 <= ax - ARROW * lay["ak"] / 2 and ax + ARROW * lay["ak"] / 2 <= right - 8, key
        # tarama çizgisi her sütunun maskesini, maske belirirken geçmiş ya da geçmek üzere olur
        for col, part in MASK_AT.items():
            line = g["s0"] + (g["s1"] - g["s0"]) * part
            left = g["gx0"] + col * (g["side"] + lay["gap"])
            assert left <= line <= left + g["side"], (key, col)
        # çerçevenin sağ alt köşesi boş (durdur düğmesinin eski yeri; denetim aracı orada çizim aramıyor)
        c = CORNER[key]
        assert not (lay["cr"] + g["half"] > x1 - c and bottom > H - c), key
    # zamanlama
    assert 12 <= T <= 18
    assert T_OPEN0 + FLY + LAST < T_SCAN0 < T_SCAN1 < T_CRV and T_CRV + 0.4 <= T_FOLD0
    assert T_FOLD0 + FLY + LAST + 2.0 <= T_DIP0 < T_DIP1 <= T_RESET                          # son kare en az 2 sn durur
    assert T_RESET + LAST < T_UP0 < T_UP1 <= T                                               # yüzeyler görünmezken başa döner


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "geovisionai-header.svg"), build())
