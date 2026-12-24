# -*- coding: utf-8 -*-
"""Toplu Konut sayfa içi animasyonu: üç senaryo yan yana.

Başlık animasyonu yalnız sonucu söyler (mevcut -> en iyi). Burada üç senaryo yan
yana durur ve aynı ölçekle karşılaştırılır (sayfadaki tablo, DA150 ortalaması):

    mevcut 59,7   ->   taşıma 59,8  ·  döndürme 62,6  ·  döndürme + taşıma 66,5

Her küçük vaziyette blok kendi senaryosunu oynar; yerine oturunca altındaki
çubuk mevcut değerden senaryonun değerine uzar ve ucuna kazancı yazılır:
+0,1 / +2,9 / +6,8 puan. Çubuklar aynı ölçektedir ve hücrelere bölünmüştür: bir
hücre 0,1 puandır, yani taşıma senaryosunun bütün kazancı. Döndürmenin çubuğu
29 hücredir: sayfadaki "yönelim, konum değişikliğinden 29 kat daha etkili"
bulgusu.

Vaziyetin ölçüleri (blok izi, salonlar, komşular, dönüş ve kaymalar) başlık
animasyonunun üretecinden okunur; iki çizim aynı veriden çıkar. Açı ve taşıma
miktarı yazılmaz (sayfada metin ile görsel açıda ayrışıyor).

Dar ekranda üç vaziyet alt alta dizilmez: tek vaziyet durur, üç senaryonun bloğu
aynı karede sırayla oynar; altında üç satır (ad, değer, çubuk ve kazancı) dolar.
Sırası gelmemiş satır soluk bekler. Hareketsiz hâlde son senaryonun vaziyeti ile
üç satırın tamamı görünür.

Kullanım:  python motion/toplukonut-scenarios.py   -> motion/toplukonut-scenarios.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

site = kit.sibling("toplukonut-header.py")           # vaziyetin ölçüleri orada (senaryo görselinden ölçüldü)
kit.seed(5982)                                       # yükleme başlığın tohumunu kurar; bizimki sonra gelir
NS = "mtks"

# ------------------------------------------------------------------ geometri
W, H = 1200, 452
SC = 0.7                                             # senaryo görselinin pikseli -> çizim birimi
CROP = (110, 92, 460, 440)                           # görselden gösterilen pencere: x, y, en, boy (piksel)
PW, PH = CROP[2] * SC, CROP[3] * SC                  # küçük vaziyetin eni ve boyu
PLAN_Y = 36                                          # vaziyetin üst kenarı (üstünde senaryonun adı)
COLS = (32, 420, 808)                                # üç sütunun sol kenarı
PER = 36                                             # çubukta bir puanın boyu
CELL = PER / 10                                      # bir hücre: 0,1 puan
CUT = 1                                              # hücreler arası boşluk
NAME_Y = 22                                          # adın taban çizgisi
VAL_Y, BAR_Y, BAR_H = PLAN_Y + PH + 30, PLAN_Y + PH + 44, 12
GAP = 8                                              # çubuğun ucu ile etiketi arası
FIN = ((COLS[0] + COLS[-1] + PW) / 2, H - 14)        # bulgu cümlesi: orta, taban çizgisi
BASE = site.SCEN[0][0]                               # mevcut durum: 59,7
# senaryolar: değer, Türkçe ad, İngilizce ad, dönüş, kayma
SCEN = [(v, tr, en, rot, shift) for (v, tr, en), (rot, shift) in
        zip(site.SCEN[1:], ((0, site.MOVE_ONLY), (site.ROT1, site.SHIFT1), (site.ROT2, site.SHIFT2)))]
UNIT = ("puan", "points")
FINDING = ("döndürme, taşımadan 29 kat daha etkili", "rotating is 29 times more effective than moving")
# dar ekranda aynı cümle iki satır
FINDING_M = (("döndürme, taşımadan", "rotating is 29 times more"), ("29 kat daha etkili", "effective than moving"))

# dar ekran (kök M_SCALE kat büyür; ölçüler büyümeden önceki birimle)
M_SCALE = 2
M_W = W / M_SCALE                                    # dar ekranda görünen en
M_Q = 1.4                                            # tek vaziyet bu kadar büyür
M_PLAN = ((M_W - PW * M_Q) / 2, 6)                   # büyümüş vaziyetin sol üst köşesi
M_X0, M_X1 = 10, 590                                 # satırların sol ve sağ kenarı
M_ROW0, M_RP = M_PLAN[1] + PH * M_Q + 14, 64         # ilk satırın üstü, satır aralığı
M_NAME, M_BAR = 19, 32                               # satırın üstünden: adın taban çizgisi, çubuğun üstü
M_SX, M_SY = 1.75, 14 / 12                           # çubuk enine ve boyuna büyür
M_FIN = (M_ROW0 + 2 * M_RP + M_BAR + BAR_H * M_SY + 30, 25)       # cümlenin ilk taban çizgisi, satır aralığı
M_H = M_SCALE * math.ceil(M_FIN[0] + M_FIN[1] + 14)  # dar ekranda çerçevenin boyu (viewBox birimi)

FONTS = {"nt": 14.5, "vals": 15, "dt": 14.5, "fn": 15}             # geniş ekran
FONTS_T1 = {"nt": 17.5, "vals": 17.5, "dt": 17.5, "fn": 17.5}      # 901-1100 px
FONTS_T2 = {"nt": 20.5, "vals": 20.5, "dt": 20.5, "fn": 20.5}      # 769-900 px
FONTS_M = {"nt": 19.5, "vals": 19.5, "dt": 19.5, "fn": 19}         # telefon
V1_EM = 1.13                                         # yeni değer, mevcut değerden bu kadar büyük yazılır
CH = 0.6                                             # mono yazıda bir harfin eni (em); en geniş yazı tipine göre
UP, DOWN = 0.78, 0.26                                # yazının taban çizgisinden yukarı ve aşağı payı (em)
MID = 0.36                                           # yazıyı bir çizginin ortasına oturtan taban kayması (em)


def X(px):
    return (px - CROP[0]) * SC


def Y(py):
    return PLAN_Y + (py - CROP[1]) * SC


def poly(points):
    return "M" + "L".join(f"{f(X(x))} {f(Y(y))}" for x, y in points) + "Z"


BLOCK_D = poly(site.BLOCK)
SALON_D = "".join(f"M{f(X(a))} {f(Y(b))}H{f(X(c))}V{f(Y(e))}H{f(X(a))}Z" for a, b, c, e in site.SALONS)

# ------------------------------------------------------------------ zamanlama (sn)
T = 14.3
D0 = 1.2
MOVES = ((0.7, 1.5), (3.1, 5.2), (6.8, 9.1))         # her senaryoda bloğun hareket aralığı
GROW = (0.35, 0.6, 0.9)                              # çubuğun uzama süresi
T_FIN = 10.7                                         # bulgu cümlesi
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.2, 13.6, 13.7, 14.0, 14.3
SLOTS = (2.8, 6.5)                                   # dar ekranda ikinci ve üçüncü senaryonun sahneye girdiği an
FADE = 0.3                                           # dar ekranda bloklar arası geçiş
M_DIM = 0.3                                          # dar ekranda sırası gelmemiş satırın koyuluğu
EASE = "cubic-bezier(.65,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def num(v, en=False):
    s = f"{v:.1f}"
    return s if en else s.replace(".", ",")


def gain(k):
    """Senaryonun kazancı (puan)."""
    return round(SCEN[k][0] - BASE, 1)


def bar_len(k):
    return gain(k) * PER


def label(k, en=False):
    return f"+{num(gain(k), en)} {UNIT[en]}"


def tint(v):
    """Salonların koyuluğu: başlık animasyonundaki ölçek (59,7 -> .2, 66,5 -> .62)."""
    return 0.2 + (v - BASE) / (SCEN[-1][0] - BASE) * 0.42


def pose(rot, shift):
    return f"translate({pc(shift[0] * SC)}px,{pc(shift[1] * SC)}px) rotate({rot}deg)"


# ------------------------------------------------------------------ parçalar
def in_view(cx, cy, ln, wd, _ang):
    r = math.hypot(ln, wd) / 2
    return CROP[0] - r < cx < CROP[0] + CROP[2] + r and CROP[1] - r < cy < CROP[1] + CROP[3] + r


def neighbour(cx, cy, ln, wd, ang):
    """Kırma çatılı komşu bina: dış çizgi, mahya ve dört sırt (başlıktaki çizimin küçüğü)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (X(cx + u * ca - v * sa), Y(cy + u * sa + v * ca))

    hl, hw = ln / 2, wd / 2
    c = [pt(-hl, -hw), pt(hl, -hw), pt(hl, hw), pt(-hl, hw)]
    r = max(hl - hw, 0)
    r0, r1 = pt(-r, 0), pt(r, 0)
    d = "".join(seg(c[i][0], c[i][1], c[(i + 1) % 4][0], c[(i + 1) % 4][1], 0.35, 1.4, 0.3) for i in range(4))
    ridge = f"M{f(r0[0])} {f(r0[1])}L{f(r1[0])} {f(r1[1])}"
    for corner, end in ((c[0], r0), (c[3], r0), (c[1], r1), (c[2], r1)):
        ridge += f"M{f(corner[0])} {f(corner[1])}L{f(end[0])} {f(end[1])}"
    fill = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in c) + "Z"
    return f'<path class="{NS}-poche" d="{fill}"/><path class="{NS}-nl" d="{d}"/><path class="{NS}-ridge" d="{ridge}"/>'


def defs():
    """Üç vaziyette aynı olan komşular ve eski iz bir kez çizilir, <use> ile çoğaltılır.

    <use> ile çoğalan öğelerde atadan gelen seçiciler eşleşmediği için bu parçaların
    kuralları tek sınıflıdır (mtks-poche gibi).
    """
    nb = "".join(neighbour(*n) for n in site.NEIGHBOURS if in_view(*n))
    return (f'<defs><clipPath id="{NS}-clip"><rect x="0" y="{PLAN_Y}" width="{f(PW)}" height="{f(PH)}"/></clipPath>'
            f'<g id="{NS}-site">{nb}<path class="{NS}-was" d="{BLOCK_D}"/></g></defs>')


def scenario(k):
    v, tr, en, rot, _shift = SCEN[k]
    _t0, t1 = MOVES[k]
    o = [f'<g class="s s{k}">']
    # vaziyet. Blok dönerken yalnızca çizgi olarak görünür (başlıktaki gibi), yerleşince dolar.
    # Dar ekranda üç vaziyet aynı yere gelir: durağan kısım (st) bir kez, bloklar (q0..q2) sırayla görünür.
    fill = f"bf f{k}" if rot else "bf"
    block = (f'<g class="blk b{k}"><g class="{fill}"><path class="bpaper" d="{BLOCK_D}"/><path class="bwash" d="{BLOCK_D}"/>'
             f'<path class="salon l{k}" d="{SALON_D}"/><path class="salonl" d="{SALON_D}"/></g><path class="bline" d="{BLOCK_D}"/></g>')
    o.append(f'<g class="pl fade" style="--d:{pc(0.3 + k * 0.1)}s"><g clip-path="url(#{NS}-clip)">'
             f'<g class="st"><use href="#{NS}-site"/></g><g class="q{k}">{dyn(block)}</g></g>'
             f'<path class="frame st" d="{kit.rect_sk(0, PLAN_Y, PW, PH, 0.4, 2.0)}"/></g>')
    # ad ve değer: tek satır, üç parça (yazı boyu değişse de aralıklar kendiliğinden oturur)
    o.append(f'<g class="rs{k}"><g class="nm fade" style="--d:{pc(0.15 + k * 0.1)}s">' + text(0, 0, tr, "nt", en) + "</g>"
             + f'<g class="vl fade" style="--d:.6s"><text class="vals" x="0" y="0"><tspan data-en="{num(BASE, True)}">{num(BASE)}</tspan>'
             + f'<tspan class="ar a{k}"> → </tspan><tspan class="v1 a{k}" data-en="{num(v, True)}">{num(v)}</tspan></text></g></g>')
    # kazanç çubuğu ve ucundaki etiket
    # hücreleri ayıran çizgiler kâğıt rengindedir; yalnız hücrelerin arasına çekilir, çubuk uzamaya başlarken belirir.
    # Son hücrenin ardına çizgi gelmez: çubuk bir boşluk kısa çizilir (tek hücrelik çubuk düz bir dikdörtgendir).
    cuts = "".join(f"M{f(i * CELL - CUT / 2)} -1v{BAR_H + 2}" for i in range(1, round(gain(k) * 10)))
    cut = f'<path class="cut {M.cls("show", t1 + 0.2, 0.05)}" d="{cuts}"/>' if cuts else ""
    bar = (f'<g class="bx"><rect class="bar {M.cls("growx", t1 + 0.2, GROW[k])}" x="0" y="0" width="{f(bar_len(k) - CUT)}" height="{BAR_H}"/>'
           f'{cut}</g>')
    tag = (f'<g class="dl{k}"><g class="{M.cls("show", t1 + 0.2 + GROW[k], 0.3)}">'
           f'<text class="dt" x="0" y="{MID}em" data-en="{label(k, True)}">{label(k)}</text></g></g>')
    o.append('<g class="br">' + dyn(bar, tag) + "</g>")
    o.append("</g>")
    return o


def finding():
    one = text(FIN[0], FIN[1], FINDING[0], "fn fw", FINDING[1], ' text-anchor="middle"')
    two = "".join(text(M_W / 2, M_FIN[0] + i * M_FIN[1], tr, "fn fnr", en, ' text-anchor="middle"')
                  for i, (tr, en) in enumerate(FINDING_M))
    return ['<g class="fin">' + dyn(f'<g class="{M.cls("show", T_FIN, 0.5)}">{one}{two}</g>') + "</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def fonts(sizes):
    return "".join(f".{NS} .{c}{{font-size:{pc(s)}px}}" for c, s in sizes.items())


def narrow_css():
    """Dar ekran: tek vaziyet, bloklar sırayla; altında üç satır."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    n = len(SCEN)
    o = [f".{NS} .root{{transform:scale({M_SCALE})}}",
         "".join(f".{NS} .s{k}{{transform:none}}" for k in range(n)),
         f".{NS} .pl{{transform:translate({pc(M_PLAN[0])}px,{pc(M_PLAN[1] - PLAN_Y * M_Q)}px) scale({M_Q})}}",
         "".join(f".{NS} .s{k} .st{{display:none}}" for k in range(1, n)),
         f".{NS} .vals{{text-anchor:end}}",
         f".{NS} .bx{{transform:scale({pc(M_SX)},{pc(M_SY)})}}",
         f".{NS} .fw{{display:none}}.{NS} .fnr{{display:inline}}"]
    for k in range(n):
        y = M_ROW0 + k * M_RP
        o.append(f".{NS} .s{k} .nm{{transform:translate({M_X0}px,{pc(y + M_NAME)}px)}}"
                 f".{NS} .s{k} .vl{{transform:translate({M_X1}px,{pc(y + M_NAME)}px)}}"
                 f".{NS} .s{k} .br{{transform:translate({M_X0}px,{pc(y + M_BAR)}px)}}"
                 f".{NS} .dl{k}{{transform:translate({pc(bar_len(k) * M_SX + GAP)}px,{pc(BAR_H * M_SY / 2)}px)}}")
    o.append(f".{NS}-nl{{stroke-width:1.5}}.{NS}-ridge{{stroke-width:.95}}.{NS}-was{{stroke-width:1.3}}"
             f".{NS} .frame{{stroke-width:1.4}}.{NS} .bline{{stroke-width:2.4}}")
    o.append(kit.phone_fonts(NS, FONTS_M, W, M_SCALE))
    o.append(kit.phone_sequence(NS, T, [("q0", 0, SLOTS[0]), ("q1", SLOTS[0], SLOTS[1]), ("q2", SLOTS[1], T)], FADE))
    for k in range(1, n):                            # sonraki satırların adı ve mevcut değeri soluk bekler, senaryosu sahneye girince koyulaşır
        a = SLOTS[k - 1]
        o.append(f"@keyframes {NS}-r{k}{{0%,{p(a)}%{{opacity:{M_DIM}}}{p(a + FADE)}%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,100%{{opacity:{M_DIM}}}}}"
                 f".{NS} .rs{k}{{animation:{NS}-r{k} {loop}}}")
    return "".join(o)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    cx, cy = X(site.CENTROID[0]), Y(site.CENTROID[1])
    start = pose(0, (0, 0))
    lit0 = pc(tint(BASE))
    rules, keys = [], []
    for k, (v, _tr, _en, rot, shift) in enumerate(SCEN):
        t0, t1 = MOVES[k]
        end = pose(rot, shift)
        keys.append(kf(f"b{k}", f"0%,{p(t0)}%{{transform:{start};animation-timing-function:{EASE}}}",
                       f"{p(t1)}%,{R0}%{{transform:{end}}}", f"{R1}%,100%{{transform:{start}}}"))
        rules.append(f".{NS} .b{k}{{transform:{end};animation:{NS}-b{k} {loop}}}")
        keys.append(kf(f"l{k}", f"0%,{p(t1 - 0.3)}%{{fill-opacity:{lit0}}}", f"{p(t1)}%,{R0}%{{fill-opacity:{pc(tint(v))}}}",
                       f"{R1}%,100%{{fill-opacity:{lit0}}}"))
        rules.append(f".{NS} .l{k}{{fill-opacity:{pc(tint(v))};animation:{NS}-l{k} {loop}}}")
        if rot:
            keys.append(kf(f"f{k}", f"0%,{p(t0)}%{{opacity:1}}", f"{p(t0 + 0.3)}%,{p(t1 - 0.3)}%{{opacity:.25}}", f"{p(t1)}%,100%{{opacity:1}}"))
            rules.append(f".{NS} .f{k}{{animation:{NS}-f{k} {loop}}}")
        # yeni değer: blok yerine oturunca belirir, tur biterken söner
        keys.append(kf(f"a{k}", f"0%,{p(t1 + 0.1)}%{{fill-opacity:0}}", f"{p(t1 + 0.4)}%,{p(T_DIP0)}%{{fill-opacity:1}}",
                       f"{p(T_DIP1)}%,100%{{fill-opacity:0}}"))
        rules.append(f".{NS} .a{k}{{animation:{NS}-a{k} {loop}}}")
    wide = ("".join(f".{NS} .s{k}{{transform:translate({x}px,0)}}" for k, x in enumerate(COLS))
            + f".{NS} .nm{{transform:translate(0,{NAME_Y}px)}}.{NS} .vl{{transform:translate(0,{pc(VAL_Y)}px)}}"
            + f".{NS} .br{{transform:translate(0,{pc(BAR_Y)}px)}}"
            + "".join(f".{NS} .dl{k}{{transform:translate({pc(bar_len(k) + GAP)}px,{pc(BAR_H / 2)}px)}}" for k in range(len(SCEN))))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
{wide}
.{NS}-poche{{fill:var(--ink);fill-opacity:.1}}
.{NS}-nl{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round}}
.{NS}-ridge{{fill:none;stroke:var(--ink3);stroke-width:.8;stroke-linecap:round}}
.{NS}-was{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-dasharray:4 3}}
.{NS} .cut{{fill:none;stroke:var(--paper);stroke-width:{CUT}}}
.{NS} .frame{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .blk{{transform-origin:{pc(cx)}px {pc(cy)}px}}
.{NS} .bpaper{{fill:var(--paper)}}
.{NS} .bwash{{fill:var(--hot);fill-opacity:.1}}
.{NS} .bline{{fill:none;stroke:var(--hot);stroke-width:2.1;stroke-linejoin:round}}
.{NS} .salon{{fill:var(--hot)}}
.{NS} .salonl{{fill:none;stroke:var(--hot);stroke-width:.9}}
.{NS} .bar{{fill:var(--hot)}}
.{NS} .nt{{font-weight:600;fill:var(--ink)}}
.{NS} .vals{{fill:var(--ink3)}}
.{NS} .v1{{font-size:{V1_EM}em;font-weight:600;fill:var(--hot)}}
.{NS} .dt{{font-weight:600;fill:var(--hot)}}
.{NS} .fn{{font-weight:600;fill:var(--ink)}}
.{NS} .fnr{{display:none}}
{fonts(FONTS)}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(FONTS_T1)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(FONTS_T2)}}}
@media (max-width:768px){{{narrow_css()}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = []
    for k in range(len(SCEN)):
        body += scenario(k)
    body += finding()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs(), '<g class="root">'] + body + ["</g></svg>"])


def check():
    n = len(SCEN)
    assert [s[0] for s in SCEN] == [59.8, 62.6, 66.5] and BASE == 59.7                       # sayfadaki tablo
    cells = [round(gain(k) * 10) for k in range(n)]
    assert cells == [1, 29, 68]                                                              # hücre sayıları; 29 = sayfadaki "29 kat"
    assert [label(k) for k in range(n)] == ["+0,1 puan", "+2,9 puan", "+6,8 puan"]           # çubukların etiketi
    assert [label(k, True) for k in range(n)] == ["+0.1 points", "+2.9 points", "+6.8 points"]
    assert all(" ".join(pair[i] for pair in FINDING_M) == FINDING[i] for i in range(2))     # dar ekranda aynı cümle
    cx, cy = site.CENTROID
    reach = max(math.hypot(x - cx, y - cy) for x, y in site.BLOCK)
    for *_, shift in SCEN:                                                                   # blok dönerken pencerenin içinde kalır
        assert CROP[0] < cx + shift[0] - reach and cx + shift[0] + reach < CROP[0] + CROP[2]
        assert CROP[1] < cy + shift[1] - reach and cy + shift[1] + reach < CROP[1] + CROP[3]

    names = max(len(s) for sc in SCEN for s in sc[1:3])
    tag = max(len(label(k, en)) for k in range(n) for en in (False, True))
    fin = max(len(s) for s in FINDING)
    vals = 4 + 3 + 4 * V1_EM                                                                 # "59,7 → 66,5" (em'in CH katı)
    pitch = COLS[1] - COLS[0]
    # geniş ekran: üç genişlik aralığının yazı boylarıyla da sığar
    assert bar_len(n - 1) <= PW and COLS[-1] + PW < W - 20
    for sizes in (FONTS, FONTS_T1, FONTS_T2):
        assert names * CH * sizes["nt"] < pitch - 16 and vals * CH * sizes["vals"] < PW
        assert COLS[-1] + bar_len(n - 1) + GAP + tag * CH * sizes["dt"] <= W - 2             # en uzun çubuk ve etiketi
        assert bar_len(1) + GAP + tag * CH * sizes["dt"] < pitch - 16
        assert 20 < FIN[0] - fin / 2 * CH * sizes["fn"] and FIN[0] + fin / 2 * CH * sizes["fn"] < W - 60
        assert NAME_Y + DOWN * sizes["nt"] < PLAN_Y and VAL_Y - UP * V1_EM * sizes["vals"] > PLAN_Y + PH + 4
        tag_y = BAR_Y + BAR_H / 2 + MID * sizes["dt"]                                        # etiketin taban çizgisi
        assert VAL_Y + DOWN * V1_EM * sizes["vals"] < tag_y - UP * sizes["dt"]
        assert tag_y + DOWN * sizes["dt"] + 6 < FIN[1] - UP * sizes["fn"] and FIN[1] + DOWN * sizes["fn"] < H
    # kontrol aracının baktığı sağ alt köşe (1280 ve 1024 px görünümde 28 px) boş kalır
    for sizes, view in ((FONTS, 1280), (FONTS_T1, 1024)):
        corner = 28 / (0.85 * view / W)
        assert BAR_Y + BAR_H / 2 + (MID + DOWN) * sizes["dt"] + 4 < H - corner

    # dar ekran: tek vaziyet, üç satır; çerçeve 440 px'i geçmez
    rows = [M_ROW0 + k * M_RP for k in range(n)]
    assert M_PLAN[0] > 20 and M_PLAN[0] + PW * M_Q < M_W - 20
    assert M_X0 + names * CH * FONTS_M["nt"] + 16 < M_X1 - vals * CH * FONTS_M["vals"]       # ad ile değer aynı satırda
    assert M_X0 + bar_len(n - 1) * M_SX + GAP + tag * CH * FONTS_M["dt"] <= M_X1             # en uzun çubuk ve etiketi
    assert M_NAME + DOWN * FONTS_M["nt"] < M_BAR + BAR_H * M_SY / 2 + (MID - UP) * FONTS_M["dt"] + 1
    assert M_BAR + BAR_H * M_SY / 2 + (MID + DOWN) * FONTS_M["dt"] + 8 < M_RP + M_NAME - UP * FONTS_M["nt"]
    corner = 32 / (kit.PHONE_FRAME * M_SCALE / W)                                            # telefonda 32 px
    low = rows[-1] + M_BAR + BAR_H * M_SY / 2 + (MID + DOWN) * FONTS_M["dt"]                 # son etiketin alt ucu
    assert low + 4 < M_H / M_SCALE - corner
    assert M_W / 2 + max(len(s) for pair in FINDING_M for s in pair) / 2 * CH * FONTS_M["fn"] < M_W - corner - 4
    assert low + 4 < M_FIN[0] - UP * FONTS_M["fn"] and M_FIN[0] + M_FIN[1] + DOWN * FONTS_M["fn"] < M_H / M_SCALE
    kit.phone_frame(W, M_H)
    # ara genişliklerde de yazı 11 px'in altına inmez (çerçeve: görünümün %85'i)
    for sizes, view in ((FONTS, 1101), (FONTS_T1, 901), (FONTS_T2, 769)):
        assert min(sizes.values()) * 0.85 * view / W >= 11, (sizes, view)

    # zaman: etiket yerine oturmadan sıradaki hareket başlamaz
    for k in range(n):
        done = MOVES[k][1] + 0.2 + GROW[k] + 0.3
        assert done <= (MOVES[k + 1][0] if k + 1 < n else T_FIN)
    for k in range(n - 1):                                                                   # dar ekran: blok yerinde en az 1 sn görünür,
        assert SLOTS[k] - FADE - MOVES[k][1] >= 1.0 - 1e-9                                    # sıradaki blok belirdikten sonra oynar
        assert SLOTS[k] + FADE <= MOVES[k + 1][0] + 1e-9
    assert T_FIN + 0.5 + 2 <= T_DIP0 + 1e-9 and T_UP1 == T and abs(T - FADE - T_UP0) < 1e-9 and T - 2 * FADE >= T_DIP1
    assert 12 <= T <= 18


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-scenarios.svg"), build())
    print(f"--ar: {W} / {H}; --ar-m: {W} / {M_H}  (telefonda {kit.phone_frame(W, M_H):.0f} px)")
