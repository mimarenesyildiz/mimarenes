# -*- coding: utf-8 -*-
"""Toplu Konutta Gün Işığı Optimizasyonu başlık animasyonunun üreteci.

Başlık yalnız sonucu söyler. Vaziyet planında D Blok, içinde gün ışığı ölçülen
yedi salonla, komşu binaların arasında durur; mevcut yerinden en iyi sonucu
veren yerleşime döner ve kayar. Yanında iki sayı yazar (sayfadaki karşılaştırma
kartları):

    gün ışığı otonomisi  %59,7 -> %66,5      ·      yılda 250 saat daha az yapay aydınlatma

Üç senaryonun karşılaştırması sayfa içindeki toplukonut-scenarios animasyonunda,
aramanın denediği aday yerleşimler toplukonut-search'te, kat kat dağılım
toplukonut-floors'ta durur; başlık onları yinelemez. Bu yüzden dönüş sırasında
aday yönelim izi bırakılmaz: vaziyette yalnız eski iz (kesik çizgi) ile blok kalır.

Ölçülerin kaynağı:
  - Blok izi, komşu binalar, dönüş ve kaymalar senaryo görselinden
    (toplukonut-6) ölçüldü. Blok görselde saat yönünde 126 derece (ters yönde
    234 derece) dönmüştür; animasyonda açı yazılmaz.
  - Salonların yeri 1. kat planındaki (toplukonut-5) salonlardan alındı.
    Salon başına optimize değer sayfada olmadığı için salonlar tek tek değil,
    hepsi birlikte koyulaşır.
  - Ara açıların DA değeri bilinmediği için sayı akarak değişmez: mevcut değer
    durur, yeni değer blok yerine oturunca belirir.

Vaziyetin ölçüleri ve senaryo tablosu (BLOCK, SALONS, NEIGHBOURS, SCEN, dönüş ve
kaymalar) toplukonut-scenarios.py tarafından kit.sibling ile okunur; adları ve
değerleri değiştirme.

Kullanım:  python motion/toplukonut-header.py     -> motion/toplukonut-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text                     # noqa: E402

kit.seed(597)
NS = "mtk"

# ------------------------------------------------------------------ geometri
W, H = 1200, 420
SC = 0.75                      # senaryo görselinin pikseli -> çizim birimi
OX, OY = 202.5, -44.75         # vaziyetin sol üst köşesi (blok şeridin ortasına gelsin)


def X(px):
    return OX + px * SC


def Y(py):
    return OY + py * SC


# blok izi (mevcut durum), senaryo görselinin panel pikseli
BLOCK = [(290, 208), (416, 208), (416, 276), (432, 276), (432, 344), (440, 344), (440, 380), (452, 380),
         (452, 460), (416, 460), (416, 476), (392, 476), (392, 460), (354, 460), (354, 388), (176, 388),
         (176, 298), (290, 298)]
CENTROID = (340, 333)
# salonlar (1. kat planından, aynı piksel düzlemine taşınmış): x0, y0, x1, y1
SALONS = [(202, 311, 225, 354), (236, 306, 269, 351), (295, 221, 331, 262), (367, 225, 408, 255),
          (382, 292, 430, 326), (320, 339, 358, 370), (395, 380, 448, 408)]

MOVE_ONLY = (4, -7)                    # taşıma senaryosu: yaklaşık 0,5 m sağa, 0,7 m yukarı
ROT1, SHIFT1 = -234, (0, -11)          # döndürme: ters yönde 234 derece (saat yönünde 126)
ROT2, SHIFT2 = -235, (-5, -45)         # döndürme + taşıma: en iyi sonuç

# komşu binalar: (merkez x, merkez y, boy, en, açı)
NEIGHBOURS = [
    (278, 71, 190, 76, 34.6),
    (161, 190, 108, 66, -46.1),
    (58, 196, 130, 70, -45.0),
    (117, 478, 130, 125, 0.0),
    (351, 594, 120, 62, 14.9),
    (498, 532, 139, 65, -53.9),
    (565, 320, 60, 60, 30.0),
    (565, 449, 46, 42, 30.0),
]

# sayfadaki tablo, DA150 ortalaması: değer, Türkçe ad, İngilizce ad.
# Başlık yalnız ilkini (mevcut) ve sonuncusunu (en iyi) yazar; aradakiler senaryolar animasyonunun.
SCEN = [(59.7, "mevcut", "current"), (59.8, "taşıma", "move"), (62.6, "döndürme", "rotate"),
        (66.5, "döndürme + taşıma", "rotate + move")]
SAVING = 250                           # yılda saat

# sonuç sütunu: parçaların yeri (sol kenar, taban çizgisi). Geniş ekranda iki satırlık
# açıklama sayının sağında, dar ekranda altında durur.
COL = {"c1": (716, 132), "c2": (716, 176), "c3": (716, 274), "c4": (842, 253)}
# dar ekran: şerit 3 / 2 oranına kırpılır (slice); ortadaki M_WIN birim görünür
M_K = (2 / 3) * W / H                  # kit.phone_px için: 1 birim = M_K * 350 / W px
M_WIN = H * 3 / 2                      # görünen en (birim)
M_X0 = (W - M_WIN) / 2                 # görünen pencerenin sol kenarı
M_PLAN = -34                           # dar ekranda vaziyet sola kayar, sütuna yer açılır
M_COL = {"c1": (645, 96), "c2": (645, 140), "c3": (645, 262), "c4": (645, 300)}
FONTS = {"cap": 14.5, "vals": 26, "hd": 62, "hlt": 15}             # geniş ekran
FONTS_T1 = {"cap": 16.5, "vals": 28, "hlt": 17}                    # 901-1100 px
FONTS_T2 = {"cap": 19.5, "vals": 30, "hlt": 19.5}                  # 769-900 px
FONTS_M = {"cap": 20, "vals": 24, "hd": 78, "hlt": 20}             # telefon
V1_EM = 1.25                           # yeni değer, mevcut değerden bu kadar büyük yazılır
CH = 0.6                               # mono yazıda bir harfin eni (em); en geniş yazı tipine göre
LINES = [("saat / yıl daha az", "hours a year less"), ("yapay aydınlatma", "artificial lighting")]
CAPTION = ("gün ışığı otonomisi", "daylight autonomy")


# ------------------------------------------------------------------ zamanlama (sn)
T = 12.0
D0 = 1.2
T_ROT0, T_ROT1 = 0.5, 3.8                              # blok döner ve kayar: mevcut -> en iyi
T_VAL = 3.9                                            # yeni değer belirir
T_CNT0, T_CNT1 = 4.5, 6.3                              # yıllık kazanç sayacı
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 10.4, 10.8, 10.9, 11.2, 11.6
EASE = "cubic-bezier(.65,0,.25,1)"


def p(t):
    return pc(t / T * 100)


R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def num(v, en=False):
    """Sayfadaki yazımla yüzde: Türkçe %59,7, İngilizce 59.7%."""
    return f"{v:.1f}%" if en else "%" + f"{v:.1f}".replace(".", ",")


# ------------------------------------------------------------------ parçalar
def poly(points):
    return "M" + "L".join(f"{f(X(x))} {f(Y(y))}" for x, y in points) + "Z"


def neighbour(cx, cy, ln, wd, ang, k):
    """Kırma çatılı komşu bina: dış çizgi, mahya ve dört sırt."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (X(cx + u * ca - v * sa), Y(cy + u * sa + v * ca))

    hl, hw = ln / 2, wd / 2
    c = [pt(-hl, -hw), pt(hl, -hw), pt(hl, hw), pt(-hl, hw)]
    r = max(hl - hw, 0)
    r0, r1 = pt(-r, 0), pt(r, 0)
    d = "".join(seg(c[i][0], c[i][1], c[(i + 1) % 4][0], c[(i + 1) % 4][1], 0.4, 1.8, 0.4) for i in range(4))
    ridge = f"M{f(r0[0])} {f(r0[1])}L{f(r1[0])} {f(r1[1])}"
    for corner, end in ((c[0], r0), (c[3], r0), (c[1], r1), (c[2], r1)):
        ridge += f"M{f(corner[0])} {f(corner[1])}L{f(end[0])} {f(end[1])}"
    fill = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in c) + "Z"
    return (f'<g class="fade" style="--d:{pc(0.15 + k * 0.05)}s"><path class="poche" d="{fill}"/>'
            f'<path class="ink" d="{d}"/><path class="ridge" d="{ridge}"/></g>')


def salons():
    d = "".join(f"M{f(X(a))} {f(Y(b))}H{f(X(c))}V{f(Y(e))}H{f(X(a))}Z" for a, b, c, e in SALONS)
    return f'<path class="salon" d="{d}"/><path class="salonl" d="{d}"/>'


def result():
    """Sonuç sütunu: gün ışığı otonomisi mevcut -> en iyi, altında yıllık kazanç."""
    (v0, _, _), (v1, _, _) = SCEN[0], SCEN[-1]
    o = ['<g class="col">']
    o.append(f'<g class="c1 fade" style="--d:.7s">' + text(0, 0, CAPTION[0], "cap", CAPTION[1]) + "</g>")
    # tek satır, üç parça: yazı boyu değişse de aralıklar kendiliğinden oturur
    o.append(f'<g class="c2 fade" style="--d:.8s"><text class="vals" x="0" y="0">'
             f'<tspan class="v0" data-en="{num(v0, True)}">{num(v0)}</tspan><tspan class="ar"> → </tspan>'
             f'<tspan class="v1" data-en="{num(v1, True)}">{num(v1)}</tspan></text></g>')
    # yıllık kazanç
    lines = "".join(f'<text class="hlt" x="0" y="{pc(i * 1.4)}em" data-en="{en}">{tr}</text>' for i, (tr, en) in enumerate(LINES))
    o.append(f'<g class="dyn"><g class="gain"><g class="c3"><text class="hd" x="0" y="0" data-count="">{SAVING}</text></g>'
             f'<g class="c4">{lines}</g></g></g>')
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def pose(rot, shift):
    return f"translate({pc(shift[0] * SC)}px,{pc(shift[1] * SC)}px) rotate({rot}deg)"


def keyframes():
    out = []
    p0, p2 = pose(0, (0, 0)), pose(ROT2, SHIFT2)
    out.append(kf("blk",
                  f"0%,{p(T_ROT0)}%{{transform:{p0};animation-timing-function:{EASE}}}",
                  f"{p(T_ROT1)}%,{R0}%{{transform:{p2}}}",
                  f"{R1}%,100%{{transform:{p0}}}"))
    # dönerken blok yalnızca çizgi olarak görünür; yerleşince dolar
    out.append(kf("bfill",
                  f"0%,{p(T_ROT0)}%{{opacity:1}}", f"{p(T_ROT0 + 0.3)}%,{p(T_ROT1 - 0.3)}%{{opacity:.25}}",
                  f"{p(T_ROT1)}%,100%{{opacity:1}}"))
    # salonlar: blok yerine oturunca koyulaşır
    out.append(kf("lit", f"0%,{p(T_ROT1 - 0.3)}%{{fill-opacity:.2}}", f"{p(T_ROT1 + 0.2)}%,{R0}%{{fill-opacity:.62}}",
                  f"{R1}%,100%{{fill-opacity:.2}}"))
    # yeni değer: blok yerine oturunca belirir, tur biterken söner
    out.append(kf("val", f"0%,{p(T_VAL)}%{{fill-opacity:0}}", f"{p(T_VAL + 0.4)}%,{p(T_DIP0)}%{{fill-opacity:1}}",
                  f"{p(T_DIP1)}%,100%{{fill-opacity:0}}"))
    # yıllık kazanç: sayaç 0'dan 250'ye
    out.append(kf("gain", f"0%,{p(T_CNT0 - 0.3)}%{{opacity:0}}", f"{p(T_CNT0)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    out.append(kf("cnt", f"0%,{p(T_CNT0)}%{{--motion-count:0}}", f"{p(T_CNT1)}%,{R0}%{{--motion-count:{SAVING}}}",
                  f"{R1}%,100%{{--motion-count:0}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def place(spots):
    return "".join(f".{NS} .{c}{{transform:translate({pc(x)}px,{pc(y)}px)}}" for c, (x, y) in spots.items())


def fonts(sizes):
    return "".join(f".{NS} .{c}{{font-size:{pc(s)}px}}" for c, s in sizes.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    cx, cy = X(CENTROID[0]), Y(CENTROID[1])
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
{place(COL)}
.{NS} .ridge{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .was{{fill:none;stroke:var(--ink2);stroke-width:1.3;stroke-dasharray:5 4}}
.{NS} .blk{{transform-origin:{pc(cx)}px {pc(cy)}px;transform:{pose(ROT2, SHIFT2)};animation:{NS}-blk {loop}}}
.{NS} .bfill{{fill:var(--paper);animation:{NS}-bfill {loop}}}
.{NS} .bwash{{fill:var(--hot);fill-opacity:.1}}
.{NS} .bline{{fill:none;stroke:var(--hot);stroke-width:2.6;stroke-linejoin:round}}
.{NS} .salon{{fill:var(--hot);fill-opacity:.62;animation:{NS}-lit {loop}}}
.{NS} .salonl{{fill:none;stroke:var(--hot);stroke-width:1.1}}
.{NS} .cap{{fill:var(--ink3)}}
.{NS} .vals{{fill:var(--ink)}}
.{NS} .ar{{fill:var(--ink3);animation:{NS}-val {loop}}}
.{NS} .v1{{font-size:{V1_EM}em;font-weight:600;fill:var(--hot);animation:{NS}-val {loop}}}
.{NS} .hd{{font-weight:600;fill:var(--hot);--motion-count:{SAVING};animation:{NS}-cnt {loop}}}
.{NS} .hlt{{fill:var(--ink2)}}
{fonts(FONTS)}
.{NS} .gain{{animation:{NS}-gain {loop}}}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
@media (min-width:769px) and (max-width:1100px){{{fonts(FONTS_T1)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(FONTS_T2)}}}
@media (max-width:768px){{.{NS} .plan{{transform:translateX({M_PLAN}px)}}{place(M_COL)}{kit.base_css_mobile(NS)}.{NS} .ridge{{stroke-width:1.5}}.{NS} .was{{stroke-width:1.9}}.{NS} .bline{{stroke-width:3.4}}.{NS} .salonl{{stroke-width:1.6}}{kit.phone_fonts(NS, FONTS_M, W, M_K)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = [kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", '<g class="root">']

    # vaziyet planı
    o.append('<g class="plan">')
    for k, n in enumerate(NEIGHBOURS):
        o.append(neighbour(*n, k))
    o.append(f'<path class="was fade" d="{poly(BLOCK)}" style="--d:.6s"/>')
    o.append('<g class="dyn">')
    o.append(f'<g class="fade" style="--d:.7s"><g class="blk">'
             f'<g class="bfill"><path d="{poly(BLOCK)}"/><path class="bwash" d="{poly(BLOCK)}"/>{salons()}</g>'
             f'<path class="bline" d="{poly(BLOCK)}"/></g></g>')
    o.append("</g></g>")

    o += result()
    o.append("</g></svg>")
    return "\n".join(o)


def posed(rot, shift):
    """Bloğun köşeleri, verilen dönüş ve kaymadan sonra (çizim birimi)."""
    cx, cy = X(CENTROID[0]), Y(CENTROID[1])
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (X(x) - cx) * ca - (Y(y) - cy) * sa + shift[0] * SC, cy + (X(x) - cx) * sa + (Y(y) - cy) * ca + shift[1] * SC)
            for x, y in BLOCK]


def check():
    assert abs((ROT1 % 360) - 126) <= 1 and abs((ROT2 % 360) - 125) <= 1      # görselde ölçülen dönüş
    assert round((SCEN[3][0] - SCEN[0][0]) / SCEN[0][0] * 100, 1) == 11.4      # sayfadaki iyileşme oranı
    assert num(SCEN[0][0]) == "%59,7" and num(SCEN[-1][0]) == "%66,5" and num(SCEN[-1][0], True) == "66.5%"
    for a, b, c, e in SALONS:                                                  # salonlar blok izinin kutusunda
        assert 176 <= a < c <= 452 and 208 <= b < e <= 476
    # blok iki yerleşimde de şeridin içinde; dar ekranda görünen pencerenin de içinde
    for pts in (posed(0, (0, 0)), posed(ROT2, SHIFT2)):
        assert all(0 < y < H for _x, y in pts)
        assert all(M_X0 + 4 < x + M_PLAN and x < COL["c1"][0] - 40 for x, _y in pts)
    # sonuç sütunu: en uzun satır geniş ekranda şeride, dar ekranda görünen pencereye sığar
    longest = max(len(s) for pair in LINES + [CAPTION] for s in pair)
    vals = (5 + 3 + 5 * V1_EM) * CH                                            # "%59,7 → %66,5" (em)
    for sizes in (FONTS, FONTS_T1, FONTS_T2):
        assert COL["c4"][0] + longest * CH * sizes["hlt"] < W - 20
        assert COL["c3"][0] + 3 * CH * FONTS["hd"] + 8 <= COL["c4"][0]         # açıklama sayının sağında
    right = M_X0 + M_WIN
    for cls, n in (("cap", len(max(CAPTION, key=len))), ("hlt", max(len(s) for pair in LINES for s in pair))):
        assert M_COL["c1"][0] + n * CH * FONTS_M[cls] < right - 16, cls
    assert M_COL["c2"][0] + vals * FONTS_M["vals"] < right - 16
    assert M_COL["c4"][1] + 1.4 * FONTS_M["hlt"] + 8 < H - 32 / (kit.PHONE_FRAME * M_K / W)   # sağ alt köşe boş kalır
    # ara genişliklerde de yazı 11 px'in altına inmez (şerit: görünümün %90'ı)
    for sizes, view in ((FONTS, 1101), (FONTS_T1, 901), (FONTS_T2, 769)):
        assert min(sizes.values()) * 0.9 * view / W >= 11, (sizes, view)
    assert T_ROT1 < T_VAL < T_CNT0 < T_CNT1 and T_CNT1 + 3 < T_DIP0 and T_UP1 < T


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-header.svg"), build())
