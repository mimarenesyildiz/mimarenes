# -*- coding: utf-8 -*-
"""ShadeAI sayfa içi animasyonu: perde gereken saat.

Sayfadaki vurgu cümlesinin hareketli hali: "Perde gereken saat: mesai içinde gözde
kamaşma, kişiye güneş, masada fazla ışık veya ekrana güneş görülen saat. Yılda 117
saatin üstü, yani mesainin %5'i, perdeyi gerekli kılıyor."

Söylenen tek şey: dört koşul toplanmaz, birleşir. Bir mesai saatinde koşullardan biri
de görülse, üçü de görülse o saat bir kez sayılır.

  kesit        tek ofis, karşılıklı iki masa. Güneş dört koşulu sırayla gösterir:
               göze gelir, oturanın üstüne düşer, masaya düşer, ekranın yüzüne düşer.
  çizelge      aynı mesai saatleri üstünde dört satır: her koşulun görüldüğü saatler
               işaretlenir. Altında tek satır: "perde gereken saat".
  sayım        imleç saatleri soldan sağa tarar; işaretli her sütuna alt satırda tek
               kutu düşer. İki koşulun çakıştığı sütunda işaretler birbirine bağlanır,
               yine tek kutu düşer.
  sonuç        "yıllık toplam" çubuğu her kutuda bir adım büyür; 40 ve 117 çentiklerine
               göre okunur: düşük ihtiyaç, sınırda, perde gerekli.

Kesit, başlık animasyonundaki ofistir (aynı ölçek): yapı ölçüleri, perde kasası, masa
ve oturan çalışan `shadeai-header.py` üretecinden okunur. Başlık animasyonu perdenin
gün içinde güneşi izlemesini gösterir; burada perde yoktur, güneş yalnızca dört koşulu
tanıtmak için görünür.

Ölçülerin ve kabullerin kaynağı:
  - Dört koşulun adı, 40 ve 117 eşikleri, bant adları ve "mesainin %5'i" sayfadandır.
    Başka sayı yazılmaz; sayaç yoktur.
  - Karşılıklı iki masa genel bir ofis düzenidir: cama dönük oturan (göz, kişi) ve
    sırtı cama dönük oturan (masa, ekran). Ekrana güneş, ekranı cama bakan çalışanda
    olur. Ekran 0,375 m yüksekliğinde, gözden 0,88 m uzakta genel bir masa ekranıdır.
  - Güneşin profil açıları şematiktir (11, 20, 50 ve 34 derece); her ışın gerçekten
    camdan geçer, perde kasasına, oturanların başına ve ekrana değmeden gösterilen
    yere varır (aşağıda denetlenir).
  - Çizelge şematiktir: on altı sütun, yılın mesai saatlerinden bir örnektir; hangi
    saatte hangi koşulun görüldüğü hiçbir odanın verisi değildir. İşaretler, beş
    sütunda iki koşul çakışsın diye seçildi: on yedi işaret, on iki "perde gereken
    saat" eder.
  - Ölçek doğrusaldır (0'dan başlar, 40 ve 117 yerli yerindedir) ve sağa açıktır.
    Çubuğun adımı da şematiktir (kutu başına 11,2 saat): dördüncü kutuda 40'ı,
    on birinci kutuda 117'yi geçsin, sonda "perde gerekli" bandında dursun diye.
  - Perdeler topludur: bunlar perdenin gerektiği saatlerdir.

Geniş ekranda kesit solda, çizelge ve ölçek sağdadır. Dar ekranda kesit üstte (1,2 kat),
çizelge ve ölçek altındadır; çerçeve 440 px'in altında kalır.

Kullanım:  python motion/shadeai-hours.py     -> motion/shadeai-hours.svg
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

hdr = kit.sibling("shadeai-header.py")               # başlıktaki ofis: yapı ölçüleri, masa ve oturan çalışan ortak
kit.seed(4127)
NS = "msr"

# ------------------------------------------------------------------ kesit (başlık animasyonunun koordinatı)
M, K = hdr.M, hdr.K
EYE, DESK = hdr.EYE, hdr.DESK
Y_FLOOR, Y_CEIL, Y_SLAB, SLAB, SLAB_F = hdr.Y_FLOOR, hdr.Y_CEIL, hdr.Y_SLAB, hdr.SLAB, hdr.SLAB_F
X_BLIND, X_GLASS, X_HEAD = hdr.X_BLIND, hdr.X_GLASS, hdr.X_HEAD
CASS_W, Y_CASS = hdr.CASS_W, hdr.Y_CASS
SUN_RAD = hdr.SUN_RAD
SUN_EXT = SUN_RAD + 9.0        # güneş simgesinin, ışın çizgileriyle birlikte yarıçapı
d_, poly = hdr.d_, hdr.poly

# karşılıklı iki masa: B, başlıktaki oturma düzeninin bu düşey eksene göre aynasıdır (sırtı cama dönük);
# A, aynı düzenin sola kaydırılmışıdır (cama dönük). İki masa uç uca gelir.
CX = 170.0


def mx(x):
    return 2 * CX - x


DX_A = mx(DESK[1]) - DESK[1]
X_CUT = -28.0                  # kesitin sol ucu: oda sola doğru sürer
X_SUN = 312.0                  # güneş simgesi cephenin dışında, hep aynı düşeyde
X_END = X_SUN + SUN_EXT + 5.0
FAR = 18.0                     # camın üst katta süren soluk parçası
Y_TOP = Y_SLAB - SLAB - FAR
Y_BOT = Y_FLOOR + SLAB_F
# oturan çalışanın başlıktaki çizimi: baş (merkez, yarıçap), üst kol, elin masadaki ucu, sandalye arkalığı
HEAD = (EYE[0] - 8.5 * K, EYE[1] - 1.5 * K, 9.5 * K)
ARM = ((EYE[0] - 12 * K, HEAD[1] + 19 * K), (EYE[0] - 1 * K, HEAD[1] + 39 * K))
HAND_X = EYE[0] + 23 * K
BACK_X = EYE[0] - 29 * K
EYE_A = (EYE[0] + DX_A, EYE[1])
HEAD_A = (HEAD[0] + DX_A, HEAD[1], HEAD[2])
ARM_A = tuple((x + DX_A, y) for x, y in ARM)
HEAD_B = (mx(HEAD[0]), HEAD[1], HEAD[2])
HAND_B = mx(HAND_X)
# B'nin masasında cama dönük ekran
SCR_T, SCR_H, SCR_UP, SCR_IN = 3.5, 30.0, 9.0, 14.0   # ekran: kalınlık, yükseklik, masadan yukarıda, masa kenarından içeride
SCR_X = mx(DESK[1]) + SCR_IN                          # ekranın yüzü (B'ye ve cama bakar)
SCR_Y1 = DESK[2] - SCR_UP                             # ekranın altı
SCR_Y0 = SCR_Y1 - SCR_H
SCR_FOOT = 6.0                 # ekran ayağının yarı genişliği
LIT_W = 24.0                   # masada güneşin düştüğü genişlik

N = 16                         # çizelgedeki sütun (mesai saati) sayısı
CASES = (
    dict(key="eye", tr="gözde kamaşma", en="glare in the eyes", angle=hdr.A0, hit=EYE_A, hours=(1, 2, 9, 10)),
    dict(key="body", tr="kişiye güneş", en="sun on the person", angle=20.0,
         hit=(ARM_A[0][0] + 0.4 * (ARM_A[1][0] - ARM_A[0][0]), ARM_A[0][1] + 0.4 * (ARM_A[1][1] - ARM_A[0][1])),
         hours=(2, 3, 10, 11, 14)),
    dict(key="desk", tr="masada fazla ışık", en="too much light on the desk", angle=50.0, hit=(147.0, DESK[2]),
         hours=(5, 6, 11, 12)),
    dict(key="screen", tr="ekrana güneş", en="sun on the screen", angle=34.0, hit=(SCR_X, (SCR_Y0 + SCR_Y1) / 2),
         hours=(1, 7, 13, 14)),
)
UNION = sorted(set(h for c in CASES for h in c["hours"]))              # koşullardan biri görülen sütunlar
OVER = [h for h in UNION if sum(h in c["hours"] for c in CASES) > 1]   # iki koşulun çakıştığı sütunlar


def ray_y(case, x):
    """Işının, verilen düşeydeki kotu (güneşten vardığı yere düz çizgi)."""
    hx_, hy_ = case["hit"]
    return hy_ - (x - hx_) * math.tan(math.radians(case["angle"]))


def sun_of(case):
    return X_SUN, ray_y(case, X_SUN)


# ------------------------------------------------------------------ ölçek
AX_MAX = 160.0                 # ölçeğin sağ ucu (yazılmaz; ölçek sağa açıktır)
LOW, NEED = 40, 117            # sayfadaki eşikler: düşük ihtiyaç < 40 <= sınırda <= 117 < perde gerekli
SHARE = 5                      # 117 saat, mesainin yüzdesi
STEP = 11.2                    # "perde gereken saat" satırındaki her kutunun çubuğa eklediği pay (şematik)
BANDS = ((0, LOW, "düşük ihtiyaç", "low need"), (LOW, NEED, "sınırda", "borderline"),
         (NEED, AX_MAX, "perde gerekli", "blind needed"))
CAP = ("mesai saatleri", "working hours")
UNI = ("perde gereken saat", "blind-needed hours")
TOTAL = ("yıllık toplam", "yearly total")
UNIT = ("saat", "hours")
FLAG = (f"mesainin %{SHARE}'i", f"{SHARE}% of working hours")
BAR_H = 10.0

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 336
OX, OY = 40.0 - X_CUT, 14.0 - Y_TOP                  # geniş ekran: kesitin yeri
S_N = 1.2                                            # dar ekran (kök 2 kat büyür): kesit bu kadar büyür, ortalanır
MOB_W = W / 2
MOB_H = 1372                                         # dar ekranda çerçevenin yüksekliği (--ar-m: 1200 / 1372)
OXN = (MOB_W - S_N * (X_END - X_CUT)) / 2 - S_N * X_CUT
OYN = 10.0 - S_N * Y_TOP
# çizelge ve ölçek: x0-x1 bütünün iki ucu; lbl satır adlarının sağa dayandığı yer; cx0 ilk sütun, pitch sütun adımı,
# cw kutu genişliği; cap_y "mesai saatleri" yazısı; row0 ilk satırın ortası, row_dy satır adımı, mh işaretin boyu;
# un_y "perde gereken saat" satırının ortası, uh kutusunun boyu; base yazının taban çizgisi (satır ortasından aşağı);
# title_y, band_y ölçeğin başlığı ve bant adları; bar_y çubuğun üstü
LAY = {"wide": dict(x0=452.0, x1=1152.0, lbl=772.0, cx0=786.0, pitch=23.0, cw=17.0, cap_y=36.0, row0=60.0, row_dy=26.0, mh=15.0,
                    un_y=174.0, uh=17.0, base=6.0, title_y=212.0, band_y=240.0, bar_y=250.0),
       "narrow": dict(x0=14.0, x1=586.0, lbl=311.0, cx0=323.0, pitch=16.5, cw=12.0, cap_y=400.0, row0=422.0, row_dy=26.0, mh=14.0,
                      un_y=534.0, uh=17.0, base=6.5, title_y=572.0, band_y=598.0, bar_y=606.0)}
AXIS_DY, NUM_DY, FLAG_DY = 6.0, 23.0, 24.0           # eksen çubuğun altında; sayılar eksenin, "%5" notu sayıların altında
# yazı boyu: geniş, orta, dar ekran
FONT = {"nm": (15.5, 20.5, 19), "cap": (14.5, 20.5, 19), "st": (15.5, 20.5, 19.5), "bn": (14.5, 20.5, 19),
        "num": (14.5, 20.5, 19), "flag": (14.5, 20.5, 19)}


def col_x(L, k):
    """k. sütundaki kutunun sol kenarı."""
    return L["cx0"] + k * L["pitch"]


def row_y(L, r):
    return L["row0"] + r * L["row_dy"]


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.2
D0 = 2.2
T_CASE = (0.5, 1.85, 3.2, 4.55)                      # koşulların tanıtıldığı an: güneş belirir
SUN_F, RAY_DT, RAY_F, HIT_DT, HIT_F = 0.35, 0.25, 0.45, 0.7, 0.3   # ışın uzanır, vardığı yer yanar
MARK_DT, MARK_STEP, MARK_F = 0.5, 0.08, 0.25         # satırın işaretleri soldan sağa belirir
T_SCAN, COL_DT = 6.3, 0.28                           # imleç saatleri tarar: başlangıç, sütun başına süre
T_SCAN1 = T_SCAN + N * COL_DT
UN_F, GROW, TURN = 0.22, 0.22, 0.2                   # kutu düşer, çubuk bir adım büyür, renk döner
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.6, 14.0, 14.1, 14.4, 14.8

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def t_col(k):
    """İmlecin k. sütunun ortasına vardığı an."""
    return T_SCAN + (k + 0.5) * COL_DT


def cross(v):
    """Çubuğun, ölçekte v değerini geçtiği an."""
    j = min(int(v // STEP), len(UNION) - 1)
    return t_col(UNION[j]) + (v - j * STEP) / STEP * GROW


# ------------------------------------------------------------------ kesit
def structure(dl):
    """Kesilen yapı: iki döşeme, cephe başlığı, asma tavan ve cam. Oda sola doğru sürer."""
    solid = (poly([(X_CUT, Y_FLOOR), (X_HEAD, Y_FLOOR), (X_HEAD, Y_BOT), (X_CUT, Y_BOT)])
             + poly([(X_CUT, Y_SLAB - SLAB), (X_HEAD, Y_SLAB - SLAB), (X_HEAD, Y_SLAB), (X_CUT, Y_SLAB)])
             + poly([(X_GLASS - 3, Y_SLAB - 1), (X_HEAD, Y_SLAB - 1), (X_HEAD, Y_CEIL), (X_GLASS - 3, Y_CEIL)]))
    o = [f'<path class="solid fade" d="{solid}" style="{d_(dl + .1)}"/>']
    o.append(draw_path("ink", seg(X_CUT, Y_CEIL, X_BLIND - CASS_W / 2, Y_CEIL, 0.4, 0, 0.6), dl + 0.4, 0.8))
    glass = seg(X_GLASS, Y_CEIL, X_GLASS, Y_FLOOR, 0.3, 0, 0.3) + seg(X_GLASS + 4, Y_CEIL, X_GLASS + 4, Y_FLOOR, 0.3, 0, 0.3)
    o.append(draw_path("gls", glass, dl + 0.6, 0.8))
    far = seg(X_GLASS + 2, Y_TOP, X_GLASS + 2, Y_SLAB - SLAB, 0.3, 0, 0.3)
    o.append(f'<path class="ink h fade" d="{far}" style="{d_(dl + .9)}"/>')
    return o


def monitor(dl):
    """Masadaki ekran, yandan: ince panel ve ayağı. Yüzü oturana, yani cama bakar."""
    xb = SCR_X - SCR_T
    xm = xb + SCR_T / 2
    d = (kit.rect_sk(xb, SCR_Y0, SCR_T, SCR_H, 0.2, 0.8) + seg(xm, SCR_Y1, xm, DESK[2], 0.2)
         + seg(xm - SCR_FOOT, DESK[2] - 0.8, xm + SCR_FOOT, DESK[2] - 0.8, 0.2))
    return [f'<path class="fur fade" d="{d}" style="{d_(dl + 1.3)}"/>']


def seats(dl):
    """Karşılıklı iki masa: A cama dönük, B sırtı cama dönük ve önünde ekran."""
    a = [f'<g transform="translate({f(DX_A)} 0)">'] + hdr.person_and_desk(dl) + ["</g>"]
    b = [f'<g transform="translate({f(2 * CX)} 0) scale(-1 1)">'] + hdr.person_and_desk(dl + 0.1) + ["</g>"]
    return a + b + monitor(dl + 0.1)


def hit_eye(case):
    """Göz kamaşır: gözün önünde, ışının iki yanında kısa çizgiler (başlıktaki gibi)."""
    ex, ey = case["hit"]
    glare = ""
    for a in (-case["angle"] - 44, -case["angle"] - 23, -case["angle"] + 23, -case["angle"] + 44):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        glare += f"M{f(ex + 6 * ca)} {f(ey + 6 * sa)}L{f(ex + 13 * ca)} {f(ey + 13 * sa)}"
    return f'<path class="glr" d="{glare}"/><circle class="dot" cx="{f(ex)}" cy="{f(ey)}" r="2.8"/>'


def hit_body(case):
    """Güneş oturanın üstünde: üst kol vurgu renginde, çevresinde leke."""
    hx_, hy_ = case["hit"]
    (x0, y0), (x1, y1) = ARM_A
    return kit.wash_round(hx_ - 1.8, hy_ - 1.4, 13) + f'<path class="lit" d="M{f(x0)} {f(y0)}L{f(x1)} {f(y1)}"/>'


def hit_desk(case):
    """Güneş masada: masanın üstü vurgu renginde, üstünde leke."""
    hx_, hy_ = case["hit"]
    return (kit.wash(hx_ - LIT_W / 2 - 1.8, hy_ - 11.4, LIT_W, 9)
            + f'<path class="lit" d="M{f(hx_ - LIT_W / 2)} {f(hy_)}H{f(hx_ + LIT_W / 2)}"/>')


def hit_screen(case):
    """Güneş ekranda: ekranın yüzü vurgu renginde, önünde leke."""
    hx_, hy_ = case["hit"]
    return (kit.wash_round(hx_ + 2.2, hy_ - 1.4, 12)
            + f'<path class="lit" d="M{f(SCR_X + 0.8)} {f(SCR_Y0 + 1.5)}V{f(SCR_Y1 - 1.5)}"/>')


HIT = {"eye": hit_eye, "body": hit_body, "desk": hit_desk, "screen": hit_screen}


def suns():
    """Dört koşul sırayla: güneş belirir, ışın uzanır, vardığı yer yanar ve yanık kalır; güneş sıradakine yer açar."""
    o = []
    for i, case in enumerate(CASES):
        t = T_CASE[i]
        t_off = (T_CASE[i + 1] if i + 1 < len(CASES) else T_SCAN) - 0.3
        sx, sy = sun_of(case)
        hx_, hy_ = case["hit"]
        ticks = ""
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            ticks += (f"M{f(sx + (SUN_RAD + 4) * math.cos(a))} {f(sy + (SUN_RAD + 4) * math.sin(a))}"
                      f"L{f(sx + SUN_EXT * math.cos(a))} {f(sy + SUN_EXT * math.sin(a))}")
        sun = (f'<g class="{MV.cls("pop", t, SUN_F)}">{kit.wash_round(sx - 1.8, sy - 1.4, SUN_RAD + 5)}'
               f'<circle class="sun" cx="{f(sx)}" cy="{f(sy)}" r="{f(SUN_RAD)}"/><path class="sunr" d="{ticks}"/></g>')
        ln = math.hypot(hx_ - sx, hy_ - sy)
        ux, uy = (hx_ - sx) / ln, (hy_ - sy) / ln
        ray = (f'<path class="ray {MV.cls("draw", t + RAY_DT, RAY_F)}" pathLength="1" '
               f'd="M{f(sx + ux * (SUN_RAD + 3))} {f(sy + uy * (SUN_RAD + 3))}L{f(hx_ - ux * 4)} {f(hy_ - uy * 4)}"/>')
        o.append(f'<g class="{MV.cls("show", t + HIT_DT, HIT_F)}">{HIT[case["key"]](case)}</g>')
        o.append(f'<g class="{MV.cls("hide", t_off, 0.25)}">{ray}{sun}</g>')
    return [dyn(*o)]


def section(dl):
    return ['<g class="sec">'] + structure(dl) + seats(dl) + hdr.cassette(dl) + suns() + ["</g>"]


# ------------------------------------------------------------------ çizelge ve ölçek
def boxes(L, cols, y, h):
    """Aynı satırdaki kutular tek yolda."""
    return "".join(f"M{f(col_x(L, k))} {f(y - h / 2)}h{f(L['cw'])}v{f(h)}h{f(-L['cw'])}z" for k in cols)


def cap_w(kind):
    """"mesai saatleri" yazısının o yerleşimdeki en geniş hali."""
    sizes = FONT["cap"][:2] if kind == "wide" else FONT["cap"][2:]
    return max(text_w(s, v) for s in CAP for v in sizes)


def panel(kind, dl):
    """Çizelge (dört koşul satırı, altında "perde gereken saat") ve ölçek. `kind`: geniş ya da dar ekran yerleşimi."""
    L = LAY[kind]
    n = len(CASES)
    cw, mh, uh, un_y = L["cw"], L["mh"], L["uh"], L["un_y"]
    cx1 = col_x(L, N - 1) + cw
    o = [f'<g class="{kind}">']

    # kalıcı: yazılar, boş kutular, zamanın yönü
    ya = L["cap_y"] - 5
    xa = L["cx0"] + cap_w(kind) + 12
    arrow = f"M{f(xa)} {f(ya)}H{f(cx1)}M{f(cx1 - 6)} {f(ya - 3.5)}L{f(cx1)} {f(ya)}L{f(cx1 - 6)} {f(ya + 3.5)}"
    slots = "".join(boxes(L, range(N), row_y(L, r), mh) for r in range(n)) + boxes(L, range(N), un_y, uh)
    y_div = (row_y(L, n - 1) + mh / 2 + un_y - uh / 2) / 2
    labels = text(L["cx0"], L["cap_y"], CAP[0], "cap", CAP[1])
    for r, c in enumerate(CASES):
        labels += text(L["lbl"], row_y(L, r) + L["base"], c["tr"], f"nm c{r}", c["en"], ' text-anchor="end"')
    labels += text(L["lbl"], un_y + L["base"], UNI[0], "nm ul", UNI[1], ' text-anchor="end"')
    o.append(f'<g class="fade" style="{d_(dl + 1.2)}"><path class="slot" d="{slots}"/><path class="ar" d="{arrow}"/>'
             f'<path class="dv" d="M{f(L["cx0"])} {f(y_div)}H{f(cx1)}"/>{labels}</g>')

    # işaretler: koşulun görüldüğü saatler, koşul tanıtılırken soldan sağa belirir
    marks = []
    for r, c in enumerate(CASES):
        for j, k in enumerate(c["hours"]):
            marks.append(f'<rect class="mk {MV.cls("pop", T_CASE[r] + MARK_DT + MARK_STEP * j, MARK_F)}" x="{f(col_x(L, k))}" '
                         f'y="{f(row_y(L, r) - mh / 2)}" width="{f(cw)}" height="{f(mh)}"/>')
    # tarama: işaretli her sütuna tek kutu; çakışan sütunda işaretler çerçevelenir ve kutuya bağlanır
    scan = []
    for k in UNION:
        t = t_col(k)
        rows = [r for r, c in enumerate(CASES) if k in c["hours"]]
        if k in OVER:
            x = col_x(L, k) + cw / 2
            ends = [row_y(L, r) for r in rows]
            link = "".join(f"M{f(x)} {f(a + mh / 2)}V{f(b - mh / 2)}" for a, b in zip(ends, ends[1:]))
            link += f"M{f(x)} {f(ends[-1] + mh / 2)}V{f(un_y - uh / 2)}"
            rings = "".join(f"M{f(col_x(L, k))} {f(y - mh / 2)}h{f(cw)}v{f(mh)}h{f(-cw)}z" for y in ends)
            scan.append(f'<g class="{MV.cls("show", t, UN_F)}"><path class="cn" d="{link}"/><path class="mo" d="{rings}"/></g>')
        scan.append(f'<rect class="un {MV.cls("pop", t, UN_F)}" x="{f(col_x(L, k))}" y="{f(un_y - uh / 2)}" '
                    f'width="{f(cw)}" height="{f(uh)}"/>')
    x_cur = col_x(L, 0) + cw / 2
    cursor = f'<path class="cur" d="M{f(x_cur)} {f(row_y(L, 0) - mh / 2 - 5)}V{f(un_y + uh / 2 + 5)}"/>'
    o.append(dyn(*marks, *scan, cursor))

    # ölçek: çubuk, eksen, 40 ve 117 çentikleri, bant adları
    x0, x1 = L["x0"], L["x1"]

    def X(v):
        return x0 + (x1 - x0) * v / AX_MAX

    y = L["bar_y"]
    y_ax = y + BAR_H + AXIS_DY
    y_num = y_ax + NUM_DY
    o.append(f'<rect class="trk fade" x="{f(x0)}" y="{f(y)}" width="{f(x1 - x0)}" height="{f(BAR_H)}" style="{d_(dl + 1.5)}"/>')
    o.append(draw_path("ink", seg(x0, y_ax, x1, y_ax, 0.3, 0, 0.4), dl + 1.5, 0.8))
    arrow = f"M{f(x1 - 7)} {f(y_ax - 4)}L{f(x1 + 1)} {f(y_ax)}L{f(x1 - 7)} {f(y_ax + 4)}"
    ticks = (f"M{f(x0)} {f(y_ax - 4)}V{f(y_ax + 4)}" + f"M{f(X(LOW))} {f(y)}V{f(y_ax + 4)}"
             + f"M{f(X(NEED))} {f(y)}V{f(y_ax + 4)}")
    o.append(f'<path class="tk fade" d="{ticks}{arrow}" style="{d_(dl + 1.8)}"/>')
    labels = (text(x0, L["title_y"], TOTAL[0], "st", TOTAL[1])
              + text(X(NEED), y_num + FLAG_DY, FLAG[0], "flag", FLAG[1], ' text-anchor="middle"'))
    for v in (LOW, NEED):
        labels += text(X(v), y_num, f"{v} {UNIT[0]}", "num", f"{v} {UNIT[1]}", ' text-anchor="middle"')
    for j, (a, b, tr, en) in enumerate(BANDS):
        labels += text((X(a) + X(b)) / 2, L["band_y"], tr, f"bn b{j}", en, ' text-anchor="middle"')
    o.append(f'<g class="fade" style="{d_(dl + 1.8)}">{labels}</g>')
    full = X(STEP * len(UNION)) - x0
    bar = f'x="{f(x0)}" y="{f(y)}" width="{f(full)}" height="{f(BAR_H)}"'
    o.append(dyn(f'<g class="fl"><rect class="f0" {bar}/><rect class="f1" {bar}/></g>'))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    n, m = len(CASES), len(UNION)
    ts = [t_col(k) for k in UNION]
    # çubuk: "perde gereken saat" satırına düşen her kutuda bir adım büyür
    rows = [f"0%,{p(ts[0])}%{{transform:scaleX(0)}}"]
    for j in range(m):
        if j < m - 1:
            rows.append(f"{p(ts[j] + GROW)}%,{p(ts[j + 1])}%{{transform:scaleX({pc((j + 1) / m)})}}")
        else:
            rows.append(f"{p(ts[j] + GROW)}%,{R0}%{{transform:none}}")
    rows.append(f"{R1}%,100%{{transform:scaleX(0)}}")
    out = [kf("fl", *rows)]
    t_low, t_need = cross(LOW), cross(NEED)
    # eşik aşılınca çubuk vurgu rengine döner
    out.append(kf("f1", f"0%,{p(t_need)}%{{opacity:0}}", f"{p(t_need + TURN)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # bant adları: çubuğun ucu hangi banttaysa o koyulaşır; "perde gerekli" vurgu renginde kalır
    off, ink, on, hot = "{fill:var(--ink3)}", "{fill:var(--ink2)}", "{fill:var(--ink)}", "{fill:var(--hot)}"
    out.append(kf("b0", f"0%,{p(ts[0])}%{off}", f"{p(ts[0] + TURN)}%,{p(t_low)}%{on}", f"{p(t_low + TURN)}%,100%{off}"))
    out.append(kf("b1", f"0%,{p(t_low)}%{off}", f"{p(t_low + TURN)}%,{p(t_need)}%{on}", f"{p(t_need + TURN)}%,100%{off}"))
    out.append(kf("b2", f"0%,{p(t_need)}%{off}", f"{p(t_need + TURN)}%,{p(T_DIP0)}%{hot}", f"{p(T_DIP1)}%,100%{off}"))
    # koşul adları: koşul tanıtılırken vurgu renginde, sonra kalem renginde
    for i in range(n):
        a = T_CASE[i]
        b = T_CASE[i + 1] if i + 1 < n else T_SCAN - 0.4
        out.append(kf(f"c{i}", f"0%,{p(a)}%{off}", f"{p(a + TURN)}%,{p(b - 0.1)}%{hot}", f"{p(b + 0.25)}%,{p(T_DIP0)}%{ink}",
                      f"{p(T_DIP1)}%,100%{off}"))
    # "perde gereken saat": tarama başlayınca vurgu rengine döner
    out.append(kf("ul", f"0%,{p(T_SCAN - 0.3)}%{off}", f"{p(T_SCAN)}%,{p(T_DIP0)}%{hot}", f"{p(T_DIP1)}%,100%{off}"))
    # imleç: sütun sütun, sabit hızla
    for kind, L in LAY.items():
        far = f"translateX({pc((N - 1) * L['pitch'])}px)"
        out.append(kf(f"cur-{kind}", f"0%,{p(T_SCAN)}%{{transform:none;opacity:0}}", f"{p(t_col(0))}%{{transform:none;opacity:1}}",
                      f"{p(t_col(N - 1))}%{{transform:{far};opacity:1}}", f"{p(T_SCAN1 + 0.15)}%,100%{{transform:{far};opacity:0}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


# kesitteki kalem kalınlıkları, ekranda görünen boyla: (geniş, dar). Dar ekranda kesit büyüdüğü için S_N'ye bölünür.
PEN = {"ink": (1.7, 2.2), "ink.h": (1.2, 1.8), "fur": (1.4, 2.0), "gls": (1.1, 1.6), "per": (1.7, 2.2), "head": (1.7, 2.2),
       "sun": (2.2, 2.8), "sunr": (1.6, 2.1), "ray": (1.6, 2.1), "glr": (1.6, 2.1), "lit": (3.0, 3.6)}


def pens(i):
    k = 1.0 if i == 0 else S_N
    return "".join(f".{NS} .sec .{c}{{stroke-width:{pc(v[i] / k)}}}" for c, v in PEN.items())


def fonts(i):
    return "".join(f".{NS} .{c}{{font-size:{pc(v[i])}px}}" for c, v in FONT.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    names = "".join(f".{NS} .c{i}{{animation:{NS}-c{i} {loop}}}" for i in range(len(CASES)))
    bands = "".join(f".{NS} .b{j}{{animation:{NS}-b{j} {loop}}}" for j in range(len(BANDS)))
    cursors = "".join(f".{NS} .{kind} .cur{{animation:{NS}-cur-{kind} {loop}}}" for kind in LAY)
    phone = kit.phone_fonts(NS, {c: v[2] for c, v in FONT.items()}, W, 2)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .sec{{transform:translate({pc(OX)}px,{pc(OY)}px)}}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-linecap:round}}
.{NS} .per{{fill:none;stroke:var(--ink);stroke-linecap:round;stroke-linejoin:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink)}}
.{NS} .eye{{fill:var(--ink2)}}
.{NS} .sun{{fill:var(--paper);stroke:var(--hot)}}
.{NS} .sunr{{fill:none;stroke:var(--hot);stroke-linecap:round}}
.{NS} .ray{{fill:none;stroke:var(--hot);stroke-linecap:round}}
.{NS} .glr{{fill:none;stroke:var(--hot);stroke-linecap:round}}
.{NS} .dot{{fill:var(--hot)}}
.{NS} .lit{{fill:none;stroke:var(--hot);stroke-linecap:round}}
{pens(0)}
.{NS} .slot{{fill:var(--ink);fill-opacity:.07}}
.{NS} .ar{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .dv{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .mk{{fill:var(--ink2)}}
.{NS} .mo{{fill:none;stroke:var(--hot);stroke-width:2;stroke-linejoin:round}}
.{NS} .cn{{fill:none;stroke:var(--hot);stroke-width:2;stroke-linecap:round}}
.{NS} .un{{fill:var(--hot)}}
.{NS} .cur{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round;opacity:0}}
.{NS} .trk{{fill:var(--ink);fill-opacity:.07}}
.{NS} .tk{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .fl{{transform-box:fill-box;transform-origin:0 50%;animation:{NS}-fl {loop}}}
.{NS} .f0{{fill:var(--ink2)}}
.{NS} .f1{{fill:var(--hot);animation:{NS}-f1 {loop}}}
{fonts(0)}
.{NS} .nm,.{NS} .st,.{NS} .num{{fill:var(--ink2)}}
.{NS} .cap,.{NS} .flag,.{NS} .bn{{fill:var(--ink3)}}
.{NS} .b{len(BANDS) - 1}{{fill:var(--hot)}}
.{NS} .ul{{fill:var(--hot);animation:{NS}-ul {loop}}}
{names}{bands}{cursors}
.{NS} .narrow{{display:none}}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(1)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .sec{{transform:translate({pc(OXN)}px,{pc(OYN)}px) scale({pc(S_N)})}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}{pens(1)}.{NS} .tk{{stroke-width:1.8}}.{NS} .ar{{stroke-width:1.5}}.{NS} .dv{{stroke-width:1.4}}.{NS} .mo,.{NS} .cn{{stroke-width:2.1}}.{NS} .cur{{stroke-width:1.8}}{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = section(0.0) + panel("wide", 0.0) + panel("narrow", 0.0)
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def seg_dist(px, py, a, b):
    """Noktanın doğru parçasına uzaklığı."""
    (ax, ay), (bx, by) = a, b
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def check():
    ey = EYE[1]
    dx0, dx1, dy = DESK
    n = len(CASES)
    eye, body, desk, screen = CASES
    # iki masa uç uca; oturanlar kesitin içinde, sandalyeler perdeye ve kesitin ucuna değmez
    assert abs((dx1 + DX_A) - mx(dx1)) < 1e-9 and X_CUT + 20 < BACK_X + DX_A and mx(BACK_X) < X_BLIND - 20
    assert X_SUN - SUN_RAD > X_HEAD + 20 and X_SUN + SUN_EXT + 4 < X_END
    # ekran: B'nin masasında, elinin ilerisinde, gözünün önünde ve hizasında; yüzü B'ye ve cama bakar
    eye_b = mx(EYE[0])
    assert mx(dx1) + 8 < SCR_X - SCR_T and SCR_X + 30 < HAND_B
    assert SCR_X < eye_b < X_BLIND and 0.5 <= (eye_b - SCR_X) / M <= 1.0
    assert SCR_Y0 < ey < SCR_Y1 + 4 and 0.3 <= SCR_H / M <= 0.45 and SCR_Y1 < dy - 4
    suns_ = [sun_of(c) for c in CASES]
    for c, (sx, sy) in zip(CASES, suns_):
        assert 0 < c["angle"] < 90                                                    # profil açısı: ufuk ile düşey arası
        # ışın camdan geçer: perde kasasının ve cephe başlığının altından, döşemenin üstünden
        assert all(ray_y(c, x) > Y_CASS + 8 for x in (X_BLIND - CASS_W / 2, X_BLIND + CASS_W / 2)), c["key"]
        assert all(ray_y(c, x) > Y_CEIL + 8 for x in (X_GLASS - 3, X_HEAD)), c["key"]
        assert all(ray_y(c, x) < Y_FLOOR - 20 for x in (X_BLIND, X_HEAD)), c["key"]
        assert Y_TOP + 4 < sy - SUN_EXT and sy + SUN_EXT < Y_FLOOR, c["key"]          # simge çerçevenin içinde
        assert c["hit"][0] < X_BLIND - 20                                             # vardığı yer odanın içinde
        # ışın, cam kenarında oturanın (B) başına değmez
        assert seg_dist(HEAD_B[0], HEAD_B[1], c["hit"], (sx, sy)) > HEAD_B[2] + 8, c["key"]
    assert all(abs(a[1] - b[1]) > 14 for i, a in enumerate(suns_) for b in suns_[i + 1:])   # dört güneş dört ayrı yükseklikte
    # 1 göz: ışın A'nın gözüne varır (başlıktaki 09:00 açısı); ekranın ve masaların üstünden geçer
    assert eye["hit"] == EYE_A and eye["angle"] == hdr.A0
    assert ray_y(eye, SCR_X) < SCR_Y0 - 8 and all(ray_y(eye, x) < dy - 20 for x in (dx0 + DX_A, mx(dx0)))
    # 2 kişi: ışın A'nın üst koluna varır; gözüne ve başına değmez, ekranın, masanın ve ön kolun üstünden geçer
    assert seg_dist(*body["hit"], *ARM_A) < 1e-6
    assert seg_dist(HEAD_A[0], HEAD_A[1], body["hit"], sun_of(body)) > HEAD_A[2] + 6 and ray_y(body, EYE_A[0]) > ey + 12
    assert ray_y(body, SCR_X) < SCR_Y0 - 8 and all(ray_y(body, x) < dy - 20 for x in (HAND_X + DX_A, dx0 + DX_A, mx(dx0)))
    # 3 masa: ışın B'nin masasına, ekran ayağı ile eli arasına düşer; yanan parça ikisine de değmez
    hx_ = desk["hit"][0]
    assert desk["hit"][1] == dy and SCR_X - SCR_T / 2 + SCR_FOOT + 2 <= hx_ - LIT_W / 2 and hx_ + LIT_W / 2 + 8 < HAND_B
    # 4 ekran: ışın B'nin başının üstünden geçip ekranın yüzüne varır
    assert screen["hit"][0] == SCR_X and SCR_Y0 + 4 < screen["hit"][1] < SCR_Y1 - 4
    assert ray_y(screen, HEAD_B[0]) < HEAD_B[1] - HEAD_B[2] - 10 and ray_y(screen, HAND_B) < dy - 20

    # çizelge: birleşim toplam değildir. İşaret sayısı kutu sayısından fazla; çakışan sütun yine tek kutu
    marks = sum(len(c["hours"]) for c in CASES)
    assert all(0 <= h < N for c in CASES for h in c["hours"]) and all(len(set(c["hours"])) == len(c["hours"]) for c in CASES)
    assert UNION == sorted({h for c in CASES for h in c["hours"]}) and len(UNION) == len(set(UNION))
    assert marks - len(UNION) == sum(sum(h in c["hours"] for c in CASES) - 1 for h in OVER) and len(OVER) >= 4
    assert all(any(h not in OVER for h in c["hours"]) and any(h in OVER for h in c["hours"]) for c in CASES)   # her koşul hem tek başına hem çakışarak görülür
    assert 0 not in UNION and N - 1 not in UNION and len(UNION) < N                # koşulsuz saatler de var: iki uçta ve arada
    # ölçek: sayfadaki eşikler; doğrusal
    assert (LOW, NEED, SHARE) == (40, 117, 5)
    # sayfadaki mesai 09:00-18:00 (9 saat); haftada 5 gün, 52 hafta kabulüyle yılın %5'i tam 117 saat eder
    assert abs(9 * 5 * 52 * SHARE / 100 - NEED) < 1e-9
    assert [b[:2] for b in BANDS] == [(0, LOW), (LOW, NEED), (NEED, AX_MAX)]
    # çubuk kutu başına bir adım büyür: önce düşük ihtiyaç, sonra sınırda, sonda perde gerekli; ucu çentiğe yapışmaz
    m = len(UNION)
    k_low, k_need = int(LOW // STEP), int(NEED // STEP)
    assert 2 <= k_low < k_need - 3 and k_need <= m - 2
    assert LOW - k_low * STEP >= 3 and (k_low + 1) * STEP - LOW >= 3 and NEED - k_need * STEP >= 3 and (k_need + 1) * STEP - NEED >= 3
    assert NEED + 12 <= m * STEP <= AX_MAX - 12
    assert marks * STEP > AX_MAX                                                    # toplansaydı ölçekten taşardı
    for L in LAY.values():
        X = lambda v: L["x0"] + (L["x1"] - L["x0"]) * v / AX_MAX                     # noqa: E731
        assert abs((X(LOW) - X(0)) / (X(NEED) - X(0)) - LOW / NEED) < 1e-9
    # yazılar: 40, 117 ve %5 dışında sayı yok
    strings = ([s for c in CASES for s in (c["tr"], c["en"])] + list(CAP) + list(UNI) + list(TOTAL) + list(UNIT) + list(FLAG)
               + [s for b in BANDS for s in b[2:]])
    assert sorted(set(re.findall(r"\d+", " ".join(strings + [str(LOW), str(NEED)])))) == ["117", "40", "5"]
    assert f"%{SHARE}" in FLAG[0] and f"{SHARE}%" in FLAG[1]

    # zaman: koşullar sırayla tanıtılır, sonra tarama; eşikler tarama sırasında aşılır; sonuç okunacak kadar durur
    assert all(b - a >= HIT_DT + HIT_F + 0.2 for a, b in zip(T_CASE, T_CASE[1:])) and RAY_DT + RAY_F <= HIT_DT
    assert all(T_CASE[r] + MARK_DT + MARK_STEP * (len(c["hours"]) - 1) + MARK_F <= (T_CASE[r + 1] if r + 1 < n else T_SCAN)
               for r, c in enumerate(CASES))
    assert T_CASE[-1] + HIT_DT + HIT_F + 0.5 <= T_SCAN and GROW <= COL_DT and UN_F <= COL_DT
    assert T_SCAN < cross(LOW) < cross(NEED) < T_SCAN1 and T_SCAN1 + 2.5 <= T_DIP0
    assert T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18

    # yerleşim, geniş ve orta ekran: kesit solda, çizelge ve ölçek sağda
    L = LAY["wide"]
    assert OX + X_CUT >= 40 and OY + Y_TOP >= 12 and OY + Y_BOT + 12 <= H
    assert L["x0"] - (OX + X_END) >= 36 and L["x1"] <= W - 46                       # sağ alt köşe (düğme alanı) boş kalır
    for i in (0, 1):
        check_panel("wide", i, H)
    # dar ekran (2 kat): kesit üstte ortalı, çizelge ve ölçek altında; çerçeve 440 px'i geçmez
    L = LAY["narrow"]
    assert OXN + S_N * X_CUT >= 40 and OXN + S_N * X_END <= MOB_W - 40 and OYN + S_N * Y_TOP >= 8
    assert L["cap_y"] - FONT["cap"][2] >= OYN + S_N * Y_BOT + 6                     # çizelge kesite değmez
    check_panel("narrow", 2, MOB_H / 2)
    assert L["bar_y"] + BAR_H + AXIS_DY + 4 <= MOB_H / 2 - 55                       # çubuk ve eksen düğme alanının üstünde
    kit.phone_frame(W, MOB_H)


def check_panel(kind, i, height):
    """Çizelgedeki ve ölçekteki yazılar sığar, birbirine ve çizime değmez. i = 0 geniş, 1 orta, 2 dar ekran."""
    L = LAY[kind]
    fn = {c: v[i] for c, v in FONT.items()}
    x0, x1 = L["x0"], L["x1"]

    def X(v):
        return x0 + (x1 - x0) * v / AX_MAX

    edge = 8 if kind == "wide" else 6
    # satır adları: sağa dayalı, bütünün sol ucundan taşmaz; satırlar birbirine değmez
    names = [s for c in CASES for s in (c["tr"], c["en"])] + list(UNI)
    assert L["lbl"] - max(text_w(s, fn["nm"]) for s in names) >= x0 - 1 and L["cx0"] - L["lbl"] >= 10, (kind, i)
    assert L["row_dy"] >= fn["nm"] + 4 and L["row_dy"] >= L["mh"] + 8 and L["pitch"] - L["cw"] >= 4
    assert col_x(L, N - 1) + L["cw"] <= x1 + 1e-6
    n = len(CASES)
    assert L["un_y"] - L["uh"] / 2 - (row_y(L, n - 1) + L["mh"] / 2) >= 14            # "perde gereken saat" ayrı satır
    assert L["cap_y"] + 0.24 * fn["cap"] + 4 <= row_y(L, 0) - L["mh"] / 2 - 5         # üstteki yazı imlece ve kutulara değmez
    assert L["cx0"] + cap_w(kind) + 12 + 30 <= col_x(L, N - 1) + L["cw"]              # zaman oku yazıdan sonra başlar
    # ölçek: başlık, bant adları, çubuk, eksen, sayılar, "%5" notu alt alta; birbirine değmez
    y = L["bar_y"]
    y_ax = y + BAR_H + AXIS_DY
    y_num = y_ax + NUM_DY
    y_flag = y_num + FLAG_DY
    assert L["title_y"] - 0.76 * fn["st"] >= L["un_y"] + max(L["uh"] / 2 + 5, L["base"] + 0.24 * fn["nm"]) + 4
    assert L["band_y"] - 0.76 * fn["bn"] >= L["title_y"] + 0.24 * fn["st"] + 2 and L["band_y"] + 0.24 * fn["bn"] <= y - 2
    assert y_num - 0.76 * fn["num"] >= y_ax + 4 + 2 and y_flag - 0.76 * fn["flag"] >= y_num + 0.24 * fn["num"] + 1
    assert y_flag + 0.24 * fn["flag"] + edge <= height
    # bant adları bandının içinde (dar ekranda en çok 4 birim taşar), yan banttaki ada değmez
    spans = []
    for a, b, tr, en in BANDS:
        w_ = max(text_w(tr, fn["bn"]), text_w(en, fn["bn"]))
        mid = (X(a) + X(b)) / 2
        assert w_ <= X(b) - X(a) + (8 if kind == "narrow" else 0), (kind, i, tr)
        spans.append((mid - w_ / 2, mid + w_ / 2))
    assert spans[0][0] >= edge and spans[-1][1] <= x1 + 4 and all(b[0] - a[1] >= 14 for a, b in zip(spans, spans[1:])), (kind, i)
    # sayılar ve "%5" notu: çentiğinin altında ortalı; birbirine değmez, bütünden taşmaz
    num_w = {v: max(text_w(f"{v} {u}", fn["num"]) for u in UNIT) for v in (LOW, NEED)}
    flag_w = max(text_w(s, fn["flag"]) for s in FLAG)
    assert X(LOW) + num_w[LOW] / 2 + 14 <= X(NEED) - num_w[NEED] / 2 and X(LOW) - num_w[LOW] / 2 >= x0
    assert X(NEED) + max(num_w[NEED], flag_w) / 2 <= x1 - (38 if kind == "narrow" else 0), (kind, i)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-hours.svg"), build())
    print("  ".join(f"{c['key']} {c['angle']:.0f} derece" for c in CASES),
          f" işaret {sum(len(c['hours']) for c in CASES)}, kutu {len(UNION)}, çakışan {len(OVER)}"
          f"  40: {cross(LOW):.2f} sn  117: {cross(NEED):.2f} sn  son {len(UNION) * STEP:.1f}"
          f"  oran 1200/{H}, dar 1200/{MOB_H} ({kit.phone_frame(W, MOB_H):.0f} px)")
