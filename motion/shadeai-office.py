# -*- coding: utf-8 -*-
"""ShadeAI sayfa içi animasyonu: ofiste ne var?

Sayfadaki "Ofiste Ne Var?" paragrafının kesitte hareketli hali. Akıllı perdeli bir
ofisteki dört parça baştan beri çizimdedir, her birinin adı yanında yazar:

  motorlu stor perde          cam önünde, kasası asma tavanın altında
  tavan sensörü               ışığı ve hareketi ölçer
  üç gruplu aydınlatma        duvar dibi, orta, cam yanı
  besleme ve kontrol hattı    asma tavan boşluğunda, hepsini bağlayan kesik çizgi

Tur, sayfadaki kuralı ("perde inince cam yanı ışık grubu yanar") bir zincir olarak
oynar: perde iner, sensör algılar, sinyal hattan cam yanı grubuna gider, o grup yanar
ve açık kalır. Sırası gelen parçanın adı vurgu rengine döner.

Kesit, başlık animasyonundaki ofistir: tavan, cam, perde kasası, masa, oturan çalışan
ve perdenin indiği boy `shadeai-header.py` üretecinden okunur. Burada oda koridor
duvarına kadar çizilir.

Ölçülerin ve kabullerin kaynağı:
  - Kesit şematiktir, binanın ölçülü kesiti değildir. 1 m = 80 birim. Oda derinliği
    5,40 m ve koridor duvarı 0,10 m genel ofis ölçüleridir; plan animasyonundaki oda
    (en az 4,25 m derin) ile uyumludur.
  - Üç ışık grubu cepheye koşut üç eşit şerittir; her grup kesitte şeridinin
    ortasındaki tek armatürle gösterilir (duvardan 0,90, 2,70 ve 4,50 m). Armatürün
    tipi ve sayısı sayfada verilmez.
  - Sensör tavanda, orta grup ile cam yanı grubunun arasında çizilir; yeri şematiktir.
  - Hattın tavan boşluğundan geçip her parçaya inmesi bağlantıyı gösterir; kablo
    güzergâhı değildir. Sinyal, sensörün inişinden hatta çıkar ve cam yanı armatürüne
    iner: yolun gösterilen parçası yalnız budur.
  - Perde, başlık animasyonundaki ShadeAI perdesi kadar iner (gereken kadar).
  - Sensör perdeyi tetiklemez: perde tek başına iner, sensör ancak perde indikten
    sonra kıpırdar ve sinyal perdeye doğru gitmez. Tersi (perde kalkınca ışığın
    sönmesi) gösterilmez: tur, hareketli parçalar sönerek başa döner.
  - Işık konisi şematiktir (armatürden 20 derece açılır); ölçülü aydınlık değildir.
  - Sayı yazılmaz; terimler sayfadaki paragraftandır.

Geniş ekranda kesit 1,4 kat büyür; hattın ve perdenin adı kesitin iki yanında, öbür
adlar odanın içinde, parçalarının altındadır. Dar ekranda kesit kendi boyundadır;
hattın ve perdenin adı kesitin üstünde tek satırdır.

Kullanım:  python motion/shadeai-office.py     -> motion/shadeai-office.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, dyn           # noqa: E402

hdr = kit.sibling("shadeai-header.py")               # başlıktaki ofis: ölçüler ve oturan çalışan ortak
kit.seed(7319)
NS = "mso"

# ------------------------------------------------------------------ kesit (başlık animasyonunun koordinatı)
M = hdr.M
Y_FLOOR, Y_CEIL, Y_SLAB = hdr.Y_FLOOR, hdr.Y_CEIL, hdr.Y_SLAB
SLAB, SLAB_F = hdr.SLAB, hdr.SLAB_F
X_BLIND, X_GLASS, X_HEAD = hdr.X_BLIND, hdr.X_GLASS, hdr.X_HEAD
CASS_W, CASS_H, Y_CASS, BLIND_W = hdr.CASS_W, hdr.CASS_H, hdr.Y_CASS, hdr.BLIND_W
DROP = hdr.DROP                # perdenin indiği boy: başlıktaki ShadeAI perdesi

DEPTH = 5.40                   # oda derinliği: perde düzleminden koridor duvarına (m)
WALL = 0.10                    # koridor duvarı (m)
CORR = 34.0                    # duvarın arkasında görünen koridor parçası
X_WALL = X_BLIND - DEPTH * M   # duvarın oda yüzü
X_W0 = X_WALL - WALL * M
X_L = X_W0 - CORR              # çizimin sol ucu
FAR = 12.0                     # camın üst katta süren soluk parçası (geniş ekran)
Y_TOP = Y_SLAB - SLAB          # üst döşemenin üst yüzü
Y_BOT = Y_FLOOR + SLAB_F       # alt döşemenin alt yüzü

# üç ışık grubu, duvardan cama doğru; armatür şeridinin ortasında
GROUPS = (("duvar dibi", "wall side"), ("orta", "middle"), ("cam yanı", "window side"))
GX = [X_WALL + DEPTH * M * (2 * k + 1) / 6 for k in range(3)]
WIN = len(GX) - 1              # cam yanı grubu
LUM_W, LUM_UP, LUM_DN = 40.0, 6.0, 1.0               # armatür: genişlik; tavanın üstünde ve altında kalan kısım
SPREAD = 20.0                  # ışık konisinin yarım açısı (derece)
# sensör, orta grup ile cam yanı grubunun arasında
XS = X_WALL + 3.50 * M        # duvardan 3,50 m
SENS_R, SENS_ARCS, SENS_HALF = 5.5, (10.5, 16.0), 50.0
# hat, tavan boşluğunda; koridordan gelir, perde kasasının üstünde biter
Y_RUN = Y_SLAB + 9.0
RUN_X = (X_L + 3.0, X_BLIND - 3.0)
DASH = (6.0, 5.0)
Y_LEAD = Y_CEIL + CASS_H / 2   # perdenin adını kasaya bağlayan çizginin kotu

# ------------------------------------------------------------------ yazılar
FONT = {"nm": (17, 21, 19.5), "sb": (16, 20.5, 19)}  # yazı boyu: geniş, orta, dar ekran
TXT = {"blind": ("motorlu stor perde", "motorized roller blind"),
       "sens": ("tavan sensörü", "ceiling sensor"),
       "sens2": ("ışık, hareket", "light, movement"),
       "lights": ("üç gruplu aydınlatma", "three lighting groups"),
       "run": ("besleme ve kontrol hattı", "supply and control line")}
SPLIT = {"blind": (("motorlu", "motorized"), ("stor perde", "roller blind")),      # geniş ekranda iki satır
         "run": (("besleme ve", "supply and"), ("kontrol hattı", "control line"))}


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


# ------------------------------------------------------------------ yerleşim: geniş ekran
W, H = 1200, 442
S_W = 1.4                      # kesit bu kadar büyür
GAP_W = 40.0                   # kesit ile yandaki ad arasındaki boşluk (bağlama çizgisi buradan geçer)
TOP_W = 14.0
SIDE_L = max(text_w(s, FONT["nm"][1]) for pair in SPLIT["run"] for s in pair)      # hattın adı: en geniş satırı
SIDE_R = max(text_w(s, FONT["nm"][1]) for pair in SPLIT["blind"] for s in pair)
_free = W - (SIDE_L + GAP_W + S_W * (X_HEAD - X_L) + GAP_W + SIDE_R)
OX = _free / 2 + SIDE_L + GAP_W - S_W * X_L
OY = TOP_W - S_W * (Y_TOP - FAR)


def X(x):
    return OX + S_W * x


def Y(y):
    return OY + S_W * y


ROWS_W = tuple(Y(Y_CEIL) + v for v in (29.0, 63.0, 97.0, 124.0))   # odanın içindeki dört yazı satırı; sensörün adı başlığın altında
LINE2 = (-7.0, 21.0)           # iki satırlı adın satırları, bağlama çizgisinin üstünde ve altında
HEAD_IN = 20.0                 # aydınlatma başlığı duvardan bu kadar içeride başlar

# ------------------------------------------------------------------ yerleşim: dar ekran (kök 2 kat büyür)
MOB_W = W / 2
OXN = 52.0 - X_L               # kesitin sol ucu; sağ ucu çerçevenin sağ alt köşesine (düğme alanı) girmez
Y_TOPROW = 30.0                # kesitin üstündeki tek satır: hattın ve perdenin adı
OYN = Y_TOPROW + 16.0 - Y_TOP
MOB_H = 684                    # dar ekranda çerçevenin yüksekliği (--ar-m: 1200 / 684)
EDGE_N = 18.0                  # üst satırın iki ucu
LEAD_N = 10.0                  # bağlama çizgisi, adın ucundan bu kadar içeride iner
SENS_END = 8.0                 # sensörün adı, bağlama çizgisinin bu kadar sağında biter (sağa dayalı): ışık konisine girmez
WIN_DX = -2.0                  # dar ekranda cam yanı adı bu kadar sola kayar (İngilizcesi perdeye değmesin)


def Xn(x):
    return OXN + x


def Yn(y):
    return OYN + y


# odanın içindeki dört yazı satırı: ilk satır sensörün yaylarının ve perde kasasının altında; sensörün adı başlığın altında
ROWS_N = tuple(Yn(Y_CEIL) + v for v in (34.0, 60.0, 92.0, 117.0))

# ------------------------------------------------------------------ zamanlama (sn)
T = 12.4
D0 = 2.2
EASE = "cubic-bezier(.45,0,.2,1)"
T_DOWN0, T_DOWN1 = 0.9, 2.3    # perde iner
T_SENSE, ARC_STEP = 3.0, 0.14  # sensör algılar: yaylar içten dışa yanar
PULSE = (0.15, 0.55, 0.7, 1.1, 1.25)                 # yanar, söner, yanar, söner, yanık kalır
T_SIG0, T_SIG1 = 4.8, 6.3      # sinyal sensörden hatta çıkar, cam yanı armatürüne iner
T_ON, ON_F = 6.5, 0.35         # cam yanı grubu yanar
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 10.7, 11.1, 11.2, 11.5, 11.9
# adların vurgulandığı aralıklar
HL = {"hb": (T_DOWN0 - 0.4, T_DOWN1 + 0.4), "hs": (T_SENSE - 0.1, T_SIG0 - 0.1), "hr": (T_SIG0 - 0.1, T_ON + 0.1)}
HL_F = (0.25, 0.4)             # vurgunun gelişi ve gidişi

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)
poly, d_ = hdr.poly, hdr.d_


# ------------------------------------------------------------------ kesit parçaları
def structure(dl):
    """Kesilen yapı: iki döşeme, cephe başlığı ve koridor duvarı; asma tavan ve cam."""
    solid = (poly([(X_L, Y_FLOOR), (X_HEAD, Y_FLOOR), (X_HEAD, Y_BOT), (X_L, Y_BOT)])
             + poly([(X_L, Y_TOP), (X_HEAD, Y_TOP), (X_HEAD, Y_SLAB), (X_L, Y_SLAB)])
             + poly([(X_GLASS - 3, Y_SLAB - 1), (X_HEAD, Y_SLAB - 1), (X_HEAD, Y_CEIL), (X_GLASS - 3, Y_CEIL)])
             + poly([(X_W0, Y_CEIL), (X_WALL, Y_CEIL), (X_WALL, Y_FLOOR + 1), (X_W0, Y_FLOOR + 1)], 0.3))
    o = [f'<path class="solid fade" d="{solid}" style="{d_(dl + .1)}"/>']
    # asma tavan: koridordan perde kasasına; duvar tavana kadar çıkar, boşluk koridorla süreklidir
    o.append(draw_path("ink", seg(X_L, Y_CEIL, X_BLIND - CASS_W / 2, Y_CEIL, 0.4, 0, 0.6), dl + 0.4, 0.9))
    glass = seg(X_GLASS, Y_CEIL, X_GLASS, Y_FLOOR, 0.3, 0, 0.3) + seg(X_GLASS + 4, Y_CEIL, X_GLASS + 4, Y_FLOOR, 0.3, 0, 0.3)
    o.append(draw_path("gls", glass, dl + 0.6, 0.8))
    far = seg(X_GLASS + 2, Y_TOP - FAR, X_GLASS + 2, Y_TOP, 0.3, 0, 0.3)
    o.append(f'<path class="ink h fade wide" d="{far}" style="{d_(dl + .9)}"/>')
    return o


def lum_box(x):
    return f"M{f(x - LUM_W / 2)} {f(Y_CEIL - LUM_UP)}H{f(x + LUM_W / 2)}V{f(Y_CEIL + LUM_DN)}H{f(x - LUM_W / 2)}Z"


def cone_half(y):
    """Işık konisinin, verilen kottaki yarı genişliği."""
    return LUM_W / 2 + (y - Y_CEIL) * math.tan(math.radians(SPREAD))


def cone(x):
    """Armatürün altındaki ışık: tavandan döşemeye açılan soluk leke (odanın içine kırpılır)."""
    y0, y1, n = Y_CEIL + LUM_DN + 1, Y_FLOOR + 8, 6
    a, b = LUM_W / 2 - 3, cone_half(Y_FLOOR + 8)
    left = [(x - a - (b - a) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
    right = [(x + a + (b - a) * k / n, y0 + (y1 - y0) * k / n) for k in range(n, -1, -1)]
    base = [(x - b + 2 * b * k / 4, y1) for k in (1, 2, 3)]
    return f'<g clip-path="url(#{NS}-room)"><path class="top" d="{kit.blob(left + base + right, 0.8, 1.6)}"/></g>'


def sens_arc(r):
    dx, dy = r * math.sin(math.radians(SENS_HALF)), r * math.cos(math.radians(SENS_HALF))
    return f"M{f(XS - dx)} {f(Y_CEIL + dy)}A{f(r)} {f(r)} 0 0 0 {f(XS + dx)} {f(Y_CEIL + dy)}"


def run_stops():
    """Hattın uğradığı yerler, koridordan cama doğru: (x, inişin bittiği kot)."""
    return sorted([(x, Y_CEIL - LUM_UP) for x in GX] + [(XS, Y_CEIL)]) + [(RUN_X[1], Y_CEIL)]


def fixtures(dl):
    """Kalıcı parçalar: hat (uğradığı her parçaya iner), üç armatür ve sensör. Hepsi baştan beri çizimdedir."""
    taps = "".join(f"M{f(x)} {f(Y_RUN)}V{f(y)}" for x, y in run_stops())
    nodes = "".join(f'<circle class="nd" cx="{f(x)}" cy="{f(Y_RUN)}" r="1.9"/>' for x, _ in run_stops())
    o = [f'<g class="fade" style="{d_(dl + 1.0)}"><path class="run" d="M{f(RUN_X[0])} {f(Y_RUN)}H{f(RUN_X[1])}"/>'
         f'<path class="tap" d="{taps}"/>{nodes}</g>']
    o += [f'<path class="lum pop" d="{lum_box(x)}" style="{d_(dl + 1.1 + 0.08 * k)}"/>' for k, x in enumerate(GX)]
    dome = f"M{f(XS - SENS_R)} {f(Y_CEIL)}A{f(SENS_R)} {f(SENS_R)} 0 0 0 {f(XS + SENS_R)} {f(Y_CEIL)}Z"
    o.append(f'<path class="solid pop" d="{dome}" style="{d_(dl + 1.3)}"/>')
    o.append(f'<path class="sns fade" d="{"".join(sens_arc(r) for r in SENS_ARCS)}" style="{d_(dl + 1.4)}"/>')
    return o


def cassette(dl):
    """Perde kasası: kumaşın üstünde durur."""
    return [f'<path class="solid pop" d="{kit.quad(X_BLIND, Y_CEIL + CASS_H / 2, CASS_W, CASS_H, 0.3)}" style="{d_(dl + 1.2)}"/>']


def chain():
    """Zincir: perde iner, sensör algılar, sinyal hattan gider, cam yanı grubu yanar. (arka, ön)"""
    x, y = GX[WIN], Y_CASS + DROP
    lit = MV.cls("show", T_ON, ON_F)
    back = dyn(f'<g class="{lit}">{cone(x)}</g>')
    # kumaş indiği yerde çizilir, toplu başlar; inmeye başlarken belirir
    cloth = (f'<g class="{MV.cls("show", T_DOWN0 - 0.05, 0.1)}"><path class="blf" d="M{f(X_BLIND)} {f(Y_CASS)}V{f(y)}"/>'
             f'<path class="blh" d="M{f(X_BLIND - 7.5)} {f(y)}H{f(X_BLIND + 7.5)}"/></g>')
    arcs = "".join(f'<path class="sna a{k}" d="{sens_arc(r)}"/>' for k, r in enumerate(SENS_ARCS))
    route = f"M{f(XS)} {f(Y_CEIL)}V{f(Y_RUN)}H{f(x)}V{f(Y_CEIL - LUM_UP)}"
    sig = (f'<path class="sig {MV.cls("draw", T_SIG0, T_SIG1 - T_SIG0)}" pathLength="1" d="{route}"/>'
           f'<circle class="sgn {MV.cls("pop", T_SIG0, 0.25)}" cx="{f(XS)}" cy="{f(Y_RUN)}" r="2.7"/>'
           f'<circle class="sgn {MV.cls("pop", T_SIG1 - 0.2, 0.25)}" cx="{f(x)}" cy="{f(Y_RUN)}" r="2.7"/>')
    lamp = f'<g class="{lit}"><path class="lit" d="{lum_box(x)}"/></g>'
    return [back], [dyn(cloth, arcs, sig, lamp)]


def section(dl):
    back, front = chain()
    body = back + hdr.person_and_desk(dl) + structure(dl) + fixtures(dl) + front + cassette(dl)
    return ['<g class="sec">'] + body + ["</g>"]


# ------------------------------------------------------------------ adlar: çizimde, parçasının yanında
def labels(mode):
    """Yazılar: (x, taban çizgisi, hizalama, (tr, en), yazı sınıfı, vurgu sınıfı). mode: "wide" ya da "narrow"."""
    o = []
    if mode == "wide":
        for k, x in enumerate(GX):
            o.append((X(x), ROWS_W[0], "middle", GROUPS[k], "sb", "hw" if k == WIN else ""))
        o.append((X(X_WALL) + HEAD_IN, ROWS_W[1], "start", TXT["lights"], "nm", ""))
        o.append((X(XS) + SENS_END, ROWS_W[2], "end", TXT["sens"], "nm", "hs"))
        o.append((X(XS) + SENS_END, ROWS_W[3], "end", TXT["sens2"], "sb", ""))
        for pair, dy in zip(SPLIT["run"], LINE2):
            o.append((X(X_L) - GAP_W, Y(Y_RUN) + dy, "end", pair, "nm", "hr"))
        for pair, dy in zip(SPLIT["blind"], LINE2):
            o.append((X(X_HEAD) + GAP_W, Y(Y_LEAD) + dy, "start", pair, "nm", "hb"))
    else:
        for k, x in enumerate(GX):
            o.append((Xn(x) + (WIN_DX if k == WIN else 0.0), ROWS_N[0], "middle", GROUPS[k], "sb", "hw" if k == WIN else ""))
        o.append((Xn(X_WALL) + 6.0, ROWS_N[1], "start", TXT["lights"], "nm", ""))
        o.append((Xn(XS) + SENS_END, ROWS_N[2], "end", TXT["sens"], "nm", "hs"))
        o.append((Xn(XS) + SENS_END, ROWS_N[3], "end", TXT["sens2"], "sb", ""))
        o.append((EDGE_N, Y_TOPROW, "start", TXT["run"], "nm", "hr"))
        o.append((MOB_W - EDGE_N, Y_TOPROW, "end", TXT["blind"], "nm", "hb"))
    return o


def leaders(mode):
    """Adı parçasına bağlayan ince çizgiler: (yol, uçtaki nokta)."""
    if mode == "wide":
        ys = Y(Y_CEIL + SENS_ARCS[-1]) + 5
        xr, xb = X(RUN_X[0]) - 5, X(X_BLIND + CASS_W / 2) + 3
        return [(f"M{f(X(XS))} {f(ys)}V{f(ROWS_W[2] - FONT['nm'][1] + 2)}", None),
                (f"M{f(X(X_L) - GAP_W + 8)} {f(Y(Y_RUN))}H{f(xr)}", (xr, Y(Y_RUN))),
                (f"M{f(X(X_HEAD) + GAP_W - 8)} {f(Y(Y_LEAD))}H{f(xb)}", (xb, Y(Y_LEAD)))]
    ys = Yn(Y_CEIL + SENS_ARCS[-1]) + 4
    y0 = Y_TOPROW + 8
    xl, xr = EDGE_N + LEAD_N, MOB_W - EDGE_N - LEAD_N
    xa, xb = Xn(RUN_X[0]) - 4, Xn(X_BLIND + CASS_W / 2) + 1
    return [(f"M{f(Xn(XS))} {f(ys)}V{f(ROWS_N[2] - FONT['nm'][2] + 2)}", None),
            (f"M{f(xl)} {f(y0)}V{f(Yn(Y_RUN))}H{f(xa)}", (xa, Yn(Y_RUN))),
            (f"M{f(xr)} {f(y0)}V{f(Yn(Y_LEAD))}H{f(xb)}", (xb, Yn(Y_LEAD)))]


def label_layer(mode, dl):
    o = ""
    for d, dot in leaders(mode):
        o += f'<path class="ld" d="{d}"/>'
        if dot:
            o += f'<circle class="ldd" cx="{f(dot[0])}" cy="{f(dot[1])}" r="1.7"/>'
    for x, y, anchor, (tr, en), cls, hl in labels(mode):
        o += (f'<text class="{(cls + " " + hl).strip()}" x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" data-en="{en}">{tr}</text>')
    return [f'<g class="{mode}"><g class="fade" style="{d_(dl)}">{o}</g></g>']


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    up = f"translateY({pc(-DROP)}px)"
    out = [kf("blf", f"0%,{p(T_DOWN0)}%{{transform:scaleY(0);animation-timing-function:{EASE}}}",
              f"{p(T_DOWN1)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:scaleY(0)}}"),
           kf("blh", f"0%,{p(T_DOWN0)}%{{transform:{up};animation-timing-function:{EASE}}}",
              f"{p(T_DOWN1)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:{up}}}")]
    # sensörün yayları: içten dışa iki kez yanıp söner, sonra yanık kalır
    for k in range(len(SENS_ARCS)):
        t = T_SENSE + ARC_STEP * k
        a, b, c, d, e = (p(t + v) for v in PULSE)
        out.append(kf(f"a{k}", f"0%,{p(t)}%{{opacity:0}}", f"{a}%{{opacity:1}}", f"{b}%{{opacity:.15}}", f"{c}%{{opacity:1}}",
                      f"{d}%{{opacity:.15}}", f"{e}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # adlar: sırası gelen parçanın adı vurgu rengine döner, sonra kalemine geri döner
    ink, hot = "{fill:var(--ink2)}", "{fill:var(--hot)}"
    for name, (a, b) in HL.items():
        out.append(kf(name, f"0%,{p(a)}%{ink}", f"{p(a + HL_F[0])}%,{p(b)}%{hot}", f"{p(b + HL_F[1])}%,100%{ink}"))
    # cam yanı: grubu yanınca vurgu rengine döner ve öyle kalır
    off = "{fill:var(--ink3)}"
    out.append(kf("hw", f"0%,{p(T_ON)}%{off}", f"{p(T_ON + ON_F)}%,{p(T_DIP0)}%{hot}", f"{p(T_DIP1)}%,100%{off}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


# kalem kalınlıkları, ekranda görünen boyla: (geniş, dar). Kesit büyüdüğü için geniş ekranda S_W'ye bölünür.
PEN = {"ink": (1.7, 2.2), "ink.h": (1.2, 1.8), "fur": (1.4, 2.0), "gls": (1.1, 1.6), "per": (1.7, 2.2), "head": (1.7, 2.2),
       "lum": (1.5, 2.0), "lit": (1.5, 2.0), "sns": (1.5, 1.9), "sna": (2.1, 2.5), "run": (1.6, 2.0), "tap": (1.6, 2.0),
       "sig": (2.7, 3.2)}


def pens(i):
    k = S_W if i == 0 else 1.0
    return "".join(f".{NS} .sec .{c}{{stroke-width:{pc(v[i] / k)}}}" for c, v in PEN.items())


def fonts(i):
    return "".join(f".{NS} .{c}{{font-size:{pc(v[i])}px}}" for c, v in FONT.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    arcs = "".join(f".{NS} .a{k}{{animation:{NS}-a{k} {loop}}}" for k in range(len(SENS_ARCS)))
    hls = "".join(f".{NS} .{name}{{animation:{NS}-{name} {loop}}}" for name in HL)
    phone = kit.phone_fonts(NS, {c: v[2] for c, v in FONT.items()}, W, 2)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .sec{{transform:translate({pc(OX)}px,{pc(OY)}px) scale({pc(S_W)})}}
.{NS} .narrow{{display:none}}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-linecap:round}}
.{NS} .per{{fill:none;stroke:var(--ink);stroke-linecap:round;stroke-linejoin:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink)}}
.{NS} .eye{{fill:var(--ink2)}}
.{NS} .lum{{fill:var(--paper);stroke:var(--ink);stroke-linejoin:round}}
.{NS} .lit{{fill:var(--hot);stroke:var(--hot);stroke-linejoin:round}}
.{NS} .sns{{fill:none;stroke:var(--ink2);stroke-linecap:round}}
.{NS} .sna{{fill:none;stroke:var(--hot);stroke-linecap:round}}
.{NS} .run{{fill:none;stroke:var(--ink);stroke-dasharray:{pc(DASH[0])} {pc(DASH[1])}}}
.{NS} .tap{{fill:none;stroke:var(--ink);stroke-linecap:round}}
.{NS} .nd{{fill:var(--ink)}}
.{NS} .sig{{fill:none;stroke:var(--hot);stroke-linecap:round;stroke-linejoin:round}}
.{NS} .sgn{{fill:var(--hot)}}
.{NS} .blf{{fill:none;stroke:var(--hot);stroke-width:{pc(BLIND_W)};transform-origin:{pc(X_BLIND)}px {pc(Y_CASS)}px;animation:{NS}-blf {loop}}}
.{NS} .blh{{fill:none;stroke:var(--hot);stroke-width:4.2;stroke-linecap:round;animation:{NS}-blh {loop}}}
{pens(0)}
.{NS} .ld{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .ldd{{fill:var(--ink3)}}
{fonts(0)}
.{NS} .nm{{fill:var(--ink2)}}
.{NS} .sb{{fill:var(--ink3)}}
.{NS} .hw{{fill:var(--hot);animation:{NS}-hw {loop}}}
{hls}{arcs}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(1)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .sec{{transform:translate({pc(OXN)}px,{pc(OYN)}px)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{pens(1)}.{NS} .blf{{stroke-width:{pc(BLIND_W + 2)}}}.{NS} .blh{{stroke-width:5.4}}.{NS} .ld{{stroke-width:1.4}}{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = section(0.0) + label_layer("wide", 1.4) + label_layer("narrow", 1.4)
    defs = (f'<defs><clipPath id="{NS}-room"><rect x="{f(X_WALL)}" y="{f(Y_CEIL + 1)}" width="{f(X_BLIND - BLIND_W / 2 - X_WALL)}" '
            f'height="{f(Y_FLOOR - Y_CEIL - 1)}"/></clipPath></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def boxes(mode, i, lang):
    """Yazıların kapladığı kutular: i = 0 geniş, 1 orta, 2 dar ekran; lang = 0 Türkçe, 1 İngilizce."""
    out = []
    for x, y, anchor, pair, cls, _ in labels(mode):
        size = FONT[cls][i]
        w = text_w(pair[lang], size)
        x0 = x - {"start": 0.0, "middle": w / 2, "end": w}[anchor]
        out.append((pair[lang], x0, y - 0.76 * size, x0 + w, y + 0.24 * size))
    return out


def apart(a, b, gap):
    """İki kutu birbirinden en az `gap` kadar uzak mı? Kutu: (x0, y0, x1, y1)."""
    return a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1]


def check():
    ex, ey = hdr.EYE
    dx0, dx1, dy = hdr.DESK
    # ölçüler başlıktaki kesitle aynı: tavan 2,80 m; perde, ShadeAI perdesi kadar iner ve masanın üstünde kalır
    assert M == 80.0 and abs((Y_FLOOR - Y_CEIL) / M - 2.80) < 1e-6
    assert abs(Y_CASS + DROP - hdr.HEM0) < 1e-6 and Y_CEIL < Y_CASS < Y_CASS + DROP < dy - 20
    assert X_BLIND + BLIND_W / 2 < X_GLASS - 2
    # oda: plan animasyonunda görünen derinlikten (4,25 m) sığ değil; sandalye duvardan uzakta
    assert 4.25 <= DEPTH <= 6.5 and X_L < X_W0 < X_WALL < ex - 29 * hdr.K - 80
    # üç grup: eşit şeritlerin ortasında, duvardan cama doğru; armatürler duvara ve perde kasasına değmez
    strip = DEPTH * M / 3
    assert len(GROUPS) == len(GX) == 3 and all(abs(x - (X_WALL + strip * (k + 0.5))) < 1e-6 for k, x in enumerate(GX))
    assert GX[0] - LUM_W / 2 > X_WALL + 20 and GX[-1] + LUM_W / 2 < X_BLIND - CASS_W / 2 - 20
    assert 0.3 <= LUM_W / M <= 0.6 and LUM_UP + 3 < Y_CEIL - Y_SLAB        # armatür tavan boşluğuna sığar
    # cam yanı grubu pencere masasının üstünde: ışığı masayı ve oturanın başını kaplar, öbür gruplar kaplamaz
    head_x, head_y, head_r = ex - 8.5 * hdr.K, ey - 1.5 * hdr.K, 9.5 * hdr.K
    assert GX[WIN] - cone_half(dy) < dx0 and dx1 < GX[WIN] + cone_half(dy)
    assert GX[WIN] - cone_half(head_y) < head_x - head_r
    assert GX[1] + cone_half(dy) < dx1 - 20
    # sensör: tavanda, iki armatürün arasında, onlara değmez
    arc_w = SENS_ARCS[-1] * math.sin(math.radians(SENS_HALF))
    assert GX[1] + LUM_W / 2 + 12 < XS - arc_w and XS + arc_w < GX[WIN] - LUM_W / 2 - 12
    # hat: tavan boşluğunun içinde, armatürlerin üstünde; koridordan gelir, kasanın üstünde biter, cephe başlığına değmez
    assert Y_SLAB + 5 <= Y_RUN <= Y_CEIL - LUM_UP - 4
    assert RUN_X[0] < X_W0 - 10 and X_BLIND - CASS_W / 2 + 3 < RUN_X[1] < X_GLASS - 3 - 4
    stops = run_stops()
    assert [x for x, _ in stops] == sorted(x for x, _ in stops) and len(stops) == len(GX) + 2      # üç grup, sensör, perde
    assert all(b[0] - a[0] > 2 * sum(DASH) for a, b in zip([(RUN_X[0], 0)] + stops, stops))
    # sinyal yalnız sensörden cam yanı grubuna gider: perdeye uzanmaz, öbür gruplara uğramaz
    assert GX[1] < XS < GX[WIN] < RUN_X[1] - 40

    # zincir sırayla: perde tek başına iner; sensör ancak perde indikten sonra kıpırdar; sonra sinyal, sonra ışık
    assert T_DOWN0 >= 0.6 and T_DOWN1 - T_DOWN0 >= 1.0
    assert T_SENSE >= T_DOWN1 + 0.5                                         # sensör perdeyi tetikliyor gibi okunmaz
    assert T_SENSE + ARC_STEP * (len(SENS_ARCS) - 1) + PULSE[-1] < T_SIG0 and T_SIG1 - T_SIG0 >= 1.0
    assert T_SIG1 <= T_ON and T_ON + ON_F + 2.5 <= T_DIP0                   # ışık yanar ve açık kalır; tersi gösterilmez
    assert T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18
    assert all(0 <= a < b and b + HL_F[1] < T_DIP0 for a, b in HL.values())
    assert HL["hb"][1] <= HL["hs"][0] + 0.5 and HL["hs"][1] <= HL["hr"][0] + 1e-9   # adlar da sırayla vurgulanır

    # yazı boyları: geniş ekranda 12 px'ten (1101 px genişlikte), orta ekranda 11 px'ten (769 px genişlikte) küçük değil
    for cls, (wide, mid, narrow) in FONT.items():
        assert wide * (1101 * 0.85) / W >= 12 and mid * (769 * 0.85) / W >= 11, cls
    # geniş ekran: kesit ortada, adlar iki yanda; hepsi çerçevenin içinde
    assert abs((X(X_L) + X(X_HEAD)) / 2 - W / 2) <= max(SIDE_L, SIDE_R) / 2 and _free >= 80
    assert abs(Y(Y_TOP - FAR) - TOP_W) < 1e-6 and Y(Y_BOT) + 12 <= H <= Y(Y_BOT) + 16
    assert X(X_L) - GAP_W - SIDE_L >= _free / 2 - 1e-6 and X(X_HEAD) + GAP_W + SIDE_R <= W - _free / 2 + 1e-6
    # dar ekran: kesit 600 birimlik genişliğe sığar; sağ alt köşe (düğme alanı) boş kalır
    assert Xn(X_L) >= 40 and Xn(X_HEAD) <= MOB_W - 55 and abs(Yn(Y_BOT) + 12 - MOB_H / 2) < 1e-6
    kit.phone_frame(W, MOB_H)

    for mode, i, to_x, to_y, wd, ht in (("wide", 0, X, Y, W, H), ("wide", 1, X, Y, W, H), ("narrow", 2, Xn, Yn, MOB_W, MOB_H / 2)):
        k = S_W if mode == "wide" else 1.0
        # yazıların değmemesi gereken parçalar (o ekranın koordinatında)
        room = (to_x(X_WALL), to_y(Y_CEIL), to_x(X_BLIND - BLIND_W / 2 - 1), to_y(Y_FLOOR))
        parts = [(to_x(x - LUM_W / 2), to_y(Y_CEIL - LUM_UP), to_x(x + LUM_W / 2), to_y(Y_CEIL + LUM_DN)) for x in GX]
        parts.append((to_x(XS - arc_w), to_y(Y_CEIL), to_x(XS + arc_w), to_y(Y_CEIL + SENS_ARCS[-1])))
        parts.append((to_x(head_x - head_r), to_y(head_y - head_r), to_x(head_x + head_r), to_y(head_y + head_r)))
        parts.append((to_x(X_BLIND - CASS_W / 2), to_y(Y_CEIL), to_x(X_BLIND + CASS_W / 2), to_y(Y_CASS)))
        sect = (to_x(X_L), to_y(Y_TOP - (FAR if mode == "wide" else 0)), to_x(X_HEAD), to_y(Y_BOT))
        n_in = len(GX) + 3                                                   # ilk altı yazı odanın içinde
        for lang in (0, 1):
            bx = boxes(mode, i, lang)
            for j, a in enumerate(bx):
                assert 10 <= a[1] and a[3] <= wd - 10 and 8 <= a[2] and a[4] <= ht - 8, (mode, i, a)
                for b in bx[j + 1:]:
                    assert apart(a[1:], b[1:], 3.5), (mode, i, a[0], b[0])
                if j < n_in:                                                 # odanın içinde, parçalara değmeden
                    assert room[0] + 4 <= a[1] and a[3] <= room[2] - 2 and room[1] < a[2] and a[4] < room[3], (mode, i, a)
                    assert all(apart(a[1:], q, 3.0) for q in parts), (mode, i, a)
                    if j != WIN:                                             # yanan grubun adı dışında hiçbir yazı ışık konisine girmez
                        y_sec = (a[4] - OY) / S_W if mode == "wide" else a[4] - OYN
                        assert a[3] + 6 <= to_x(GX[WIN] - cone_half(y_sec)), (mode, i, a)
                else:                                                        # kesitin dışında
                    assert apart(a[1:], sect, 6.0), (mode, i, a)
            # sensörün bağlama çizgisi grup adlarının arasından, aydınlatma başlığının sağından geçer
            sx = to_x(XS)
            assert all(a[3] + 6 <= sx or sx + 6 <= a[1] for a in bx[:len(GX) + 1]), (mode, i, lang)
        # adlar, parçasının hizasında: grup adı armatürünün altında, sensörün adı sensörün altında
        lab = labels(mode)
        assert all(abs(lab[j][0] - to_x(GX[j])) <= 4 for j in range(len(GX)))
        s0 = boxes(mode, i, 0)[len(GX) + 1]
        assert s0[1] <= to_x(XS) <= s0[3]


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-office.svg"), build())
    print(f"oda {DEPTH:.2f} m  gruplar {[round((x - X_WALL) / M, 2) for x in GX]} m  sensör {(XS - X_WALL) / M:.2f} m  "
          f"perde {DROP / M:.2f} m iner  kesit {S_W} kat, sol {X(X_L):.0f} sağ {X(X_HEAD):.0f}  "
          f"oran 1200/{H}, dar 1200/{MOB_H} ({kit.phone_frame(W, MOB_H):.0f} px)")
