# -*- coding: utf-8 -*-
"""ShadeAI sayfa içi animasyonu: ofiste ne var?

Sayfadaki "Ofiste Ne Var?" paragrafının kesitte hareketli hali. Akıllı perdeli bir
ofisteki dört parça sırayla belirir, her biri numarasıyla:

  1  motorlu stor perde          cam önünde, kasası asma tavanın altında
  2  tavan sensörü               ışığı ve hareketi ölçer
  3  üç gruplu aydınlatma        duvar dibi, orta, cam yanı; gruplar tek tek yanıp söner
  4  besleme ve kontrol hattı    asma tavan boşluğunda, hepsini bağlayan kesik çizgi

Sonra sayfadaki kural oynar: perde iner, cam yanı ışık grubu yanar ve açık kalır.

Kesit, başlık animasyonundaki ofistir: tavan, cam, perde kasası, masa, oturan çalışan
ve perdenin indiği boy `shadeai-header.py` üretecinden okunur. Burada oda koridor
duvarına kadar çizilir. Yandaki liste, kesitteki numaraların anahtarıdır.

Ölçülerin ve kabullerin kaynağı:
  - Kesit şematiktir, binanın ölçülü kesiti değildir. 1 m = 80 birim. Oda derinliği
    5,40 m ve koridor duvarı 0,10 m genel ofis ölçüleridir; plan animasyonundaki oda
    (en az 4,25 m derin) ile uyumludur.
  - Üç ışık grubu cepheye koşut üç eşit şerittir; her grup kesitte şeridinin
    ortasındaki tek armatürle gösterilir (duvardan 0,90, 2,70 ve 4,50 m). Armatürün
    tipi ve sayısı sayfada verilmez.
  - Sensör tavanda, orta grup ile cam yanı grubunun arasında çizilir; yeri şematiktir.
  - Hattın tavan boşluğundan geçip her parçaya inmesi bağlantıyı gösterir; kablo
    güzergâhı değildir.
  - Perde, başlık animasyonundaki ShadeAI perdesi kadar iner (gereken kadar).
  - Sensör yalnızca tanıtılırken belirir; perdenin inişi ona bağlanmaz. Tersi (perde
    kalkınca ışığın sönmesi) gösterilmez: tur, çizim sönerek başa döner.
  - Işık konisi şematiktir (armatürden 20 derece açılır); ölçülü aydınlık değildir.
  - Numaralar (1-4) dışında sayı yazılmaz; terimler sayfadaki paragraftandır.

Dar ekranda liste kesitin altına iner.

Kullanım:  python motion/shadeai-office.py     -> motion/shadeai-office.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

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
FAR = 22.0                     # camın üst katta süren soluk parçası

# 3: üç ışık grubu, duvardan cama doğru; armatür şeridinin ortasında
GROUPS = (("duvar dibi", "wall side"), ("orta", "middle"), ("cam yanı", "window side"))
GX = [X_WALL + DEPTH * M * (2 * k + 1) / 6 for k in range(3)]
LUM_W, LUM_UP, LUM_DN = 40.0, 6.0, 1.0               # armatür: genişlik; tavanın üstünde ve altında kalan kısım
SPREAD = 20.0                  # ışık konisinin yarım açısı (derece)
# 2: sensör, orta grup ile cam yanı grubunun arasında
XS = X_WALL + DEPTH * M * 2 / 3
SENS_R, SENS_ARCS, SENS_HALF = 5.0, (10.0, 15.0), 50.0
# 4: hat, tavan boşluğunda; koridordan gelir, perde kasasının üstünde biter
Y_RUN = Y_SLAB + 9.0
RUN_X = (X_L + 3.0, X_BLIND - 3.0)
DASH = (6.0, 5.0)

# numaralar: kesitte parçaların altında tek sıra (3, her armatürün altında)
MK_R = 9.0
MK_MID, MK_MOB = 1.2, 1.45     # orta ve dar ekranda numaralar bu kadar büyür
Y_MK = Y_CEIL + 40.0
MK = {1: X_BLIND - 30.0, 2: XS, 4: X_WALL + 30.0}

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 340
PANEL_W = 520.0
OFF = ((PANEL_W - (X_HEAD - X_L)) / 2 - X_L, -16.0)  # kesitin panel içindeki yeri
P1, P2 = 170.0, 750.0          # geniş ekran: kesit panelinin ve listenin sol kenarı
MOB_P1 = 40.0                  # dar ekran (2 kat büyür): kesit üstte,
MOB_P2 = (134.0, 250.0)        # liste altta
MOB_H = 1100                   # dar ekranda çerçevenin yüksekliği (--ar-m: 1200 / 1100)
ROW0 = 109.0                   # listenin ilk satırı
ROW_GAP = (46.0, 58.0)         # sıradaki satıra uzaklık: alt satırı olmayan ve olan satırdan sonra
LEG_MK, LEG_TX = 10.0, 32.0    # listede numaranın merkezi ve yazının başı
NAME_DY, SUB_DY, SUB_MOB = 5.5, 24.0, 3.0            # yazı taban çizgileri; dar ekranda alt satır biraz iner
FONT = {"nm": (16, 19, 21), "sb": (13, 16, 17)}      # yazı boyu: geniş, orta, dar ekran
ITEMS = ((1, "motorlu stor perde", "motorized roller blind", None),
         (2, "tavan sensörü", "ceiling sensor", ("ışık, hareket", "light, movement")),
         (3, "üç gruplu aydınlatma", "lighting in three groups", None),     # alt satırı: grup adları
         (4, "besleme ve kontrol hattı", "supply and control line", None))

# ------------------------------------------------------------------ zamanlama (sn)
T = 12.4
D0 = 2.2
EASE = "cubic-bezier(.45,0,.2,1)"
T_PART = {1: 0.5, 2: 1.5, 3: 2.5, 4: 5.4}            # parçaların belirdiği an
BLINK0, BLINK_ON, BLINK_GAP, BLINK_F = 3.2, 0.45, 0.6, 0.12   # gruplar tek tek: ilk yanış, açık kalma, sıradaki, geçiş
RUN_STEP, RUN_F = 0.18, 0.2    # hat, parçadan parçaya bu aralıkla uzar
T_DOWN0, T_DOWN1 = 7.0, 7.9    # perde iner
T_ON, ON_F = 8.0, 0.3          # cam yanı grubu yanar
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 11.0, 11.4, 11.5, 11.8, 12.2

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)
poly, d_ = hdr.poly, hdr.d_


# ------------------------------------------------------------------ parçalar
def structure(dl):
    """Kesilen yapı: iki döşeme, cephe başlığı ve koridor duvarı; asma tavan ve cam."""
    top = Y_SLAB - SLAB
    solid = (poly([(X_L, Y_FLOOR), (X_HEAD, Y_FLOOR), (X_HEAD, Y_FLOOR + SLAB_F), (X_L, Y_FLOOR + SLAB_F)])
             + poly([(X_L, top), (X_HEAD, top), (X_HEAD, Y_SLAB), (X_L, Y_SLAB)])
             + poly([(X_GLASS - 3, Y_SLAB - 1), (X_HEAD, Y_SLAB - 1), (X_HEAD, Y_CEIL), (X_GLASS - 3, Y_CEIL)])
             + poly([(X_W0, Y_CEIL), (X_WALL, Y_CEIL), (X_WALL, Y_FLOOR + 1), (X_W0, Y_FLOOR + 1)], 0.3))
    o = [f'<path class="solid fade" d="{solid}" style="{d_(dl + .1)}"/>']
    # asma tavan: koridordan perde kasasına; duvar tavana kadar çıkar, boşluk koridorla süreklidir
    o.append(draw_path("ink", seg(X_L, Y_CEIL, X_BLIND - CASS_W / 2, Y_CEIL, 0.4, 0, 0.6), dl + 0.4, 0.9))
    glass = seg(X_GLASS, Y_CEIL, X_GLASS, Y_FLOOR, 0.3, 0, 0.3) + seg(X_GLASS + 4, Y_CEIL, X_GLASS + 4, Y_FLOOR, 0.3, 0, 0.3)
    o.append(draw_path("gls", glass, dl + 0.6, 0.8))
    far = seg(X_GLASS + 2, top - FAR, X_GLASS + 2, top, 0.3, 0, 0.3)
    o.append(f'<path class="ink h fade" d="{far}" style="{d_(dl + .9)}"/>')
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


def lighting():
    """3: üç armatür belirir, gruplar tek tek yanıp söner; sonda cam yanı grubu yanar ve açık kalır.

    Koniler mobilyanın arkasında, yanan armatür tavan çizgisinin önünde durur: (arka, ön).
    """
    back, front = [], []
    for k, x in enumerate(GX):
        glow, lit = cone(x), f'<path class="lit" d="{lum_box(x)}"/>'
        t_on = BLINK0 + BLINK_GAP * k
        on, off = MV.cls("show", t_on, BLINK_F), MV.cls("hide", t_on + BLINK_ON, BLINK_F)
        back.append(f'<g class="{on}"><g class="{off}">{glow}</g></g>')
        front.append(f'<path class="lum {MV.cls("pop", T_PART[3] + 0.12 * k, 0.3)}" d="{lum_box(x)}"/>')
        front.append(f'<g class="{on}"><g class="{off}">{lit}</g></g>')
        if k == len(GX) - 1:                             # cam yanı grubu: perde inince yanar, açık kalır
            stay = MV.cls("show", T_ON, ON_F)
            back.append(f'<g class="{stay}">{glow}</g>')
            front.append(f'<g class="{stay}">{lit}</g>')
    return [dyn(*back)], [dyn(*front)]


def sensor():
    """2: tavan sensörü: tavanın altında yarım kubbe ve iki algı yayı. Yaylar simgenin parçasıdır, sonradan kıpırdamaz."""
    t = T_PART[2]
    dome = f"M{f(XS - SENS_R)} {f(Y_CEIL)}A{f(SENS_R)} {f(SENS_R)} 0 0 0 {f(XS + SENS_R)} {f(Y_CEIL)}Z"
    arcs = ""
    for r in SENS_ARCS:
        dx, dy = r * math.sin(math.radians(SENS_HALF)), r * math.cos(math.radians(SENS_HALF))
        arcs += f"M{f(XS - dx)} {f(Y_CEIL + dy)}A{f(r)} {f(r)} 0 0 0 {f(XS + dx)} {f(Y_CEIL + dy)}"
    return [dyn(f'<path class="solid {MV.cls("pop", t, 0.3)}" d="{dome}"/>',
                f'<path class="sns {MV.cls("show", t + 0.2, 0.3)}" d="{arcs}"/>')]


def blind():
    """1: motorlu stor perde: kasa, kumaş ve etek çıtası (kumaş indiği yerde çizilir, toplu başlar)."""
    t = T_PART[1]
    y = Y_CASS + DROP
    cloth = (f'<g class="{MV.cls("show", t + 0.2, 0.3)}"><path class="blf" d="M{f(X_BLIND)} {f(Y_CASS)}V{f(y)}"/>'
             f'<path class="blh" d="M{f(X_BLIND - 7.5)} {f(y)}H{f(X_BLIND + 7.5)}"/></g>')
    cass = f'<path class="solid {MV.cls("pop", t, 0.35)}" d="{kit.quad(X_BLIND, Y_CEIL + CASS_H / 2, CASS_W, CASS_H, 0.3)}"/>'
    return [dyn(cloth, cass)]


def run_stops():
    """Hattın uğradığı yerler, koridordan cama doğru: (x, inişin bittiği kot)."""
    return sorted([(x, Y_CEIL - LUM_UP) for x in GX] + [(XS, Y_CEIL)]) + [(RUN_X[1], Y_CEIL)]


def run():
    """4: besleme ve kontrol hattı: tavan boşluğunda kesik çizgi; parçadan parçaya uzar, her birine iner."""
    o, x0 = [], RUN_X[0]
    for k, (x, y) in enumerate(run_stops()):
        phase = (x0 - RUN_X[0]) % sum(DASH)              # kesikler parçalar arasında süreklidir
        o.append(f'<g class="{MV.cls("show", T_PART[4] + RUN_STEP * k, RUN_F)}">'
                 f'<path class="run" d="M{f(x0)} {f(Y_RUN)}H{f(x)}" style="stroke-dashoffset:{pc(phase)}"/>'
                 f'<path class="tap" d="M{f(x)} {f(Y_RUN)}V{f(y)}"/><circle class="nd" cx="{f(x)}" cy="{f(Y_RUN)}" r="1.9"/></g>')
        x0 = x
    return [dyn(*o)]


def marker(n, x, y, t):
    """Numara: içi kâğıt renginde küçük daire. Dıştaki grup dar ekranda büyütülür, içteki belirir."""
    return (f'<g class="mk"><g class="{MV.cls("pop", t, 0.3)}"><circle class="mkc" cx="{f(x)}" cy="{f(y)}" r="{f(MK_R)}"/>'
            f'<text class="mkt" x="{f(x)}" y="{f(y + 4.1)}" text-anchor="middle">{n}</text></g></g>')


def marks():
    """Kesitteki numaralar ve onları parçalarına bağlayan ince çizgiler."""
    top = Y_MK - MK_R - 2
    lead = {}
    # 1: perde kasasının alt köşesine doğru
    cx, cy = X_BLIND - CASS_W / 2, Y_CASS
    ln = math.hypot(cx - MK[1], cy - Y_MK)
    ux, uy = (cx - MK[1]) / ln, (cy - Y_MK) / ln
    lead[1] = (f"M{f(MK[1] + ux * (MK_R + 2))} {f(Y_MK + uy * (MK_R + 2))}"
               f"L{f(cx - ux * 2)} {f(cy - uy * 2)}")
    lead[2] = f"M{f(MK[2])} {f(top)}V{f(Y_CEIL + SENS_ARCS[-1] + 3)}"
    lead[4] = f"M{f(MK[4])} {f(top)}V{f(Y_RUN + 3)}"                   # tavan çizgisini geçip hatta varır
    dot = f'<circle class="nd" cx="{f(MK[4])}" cy="{f(Y_RUN)}" r="1.9"/>'
    o = []
    for n in (1, 2, 4):
        t = T_PART[n] + 0.25
        o.append(f'<g class="{MV.cls("show", t, 0.3)}"><path class="ld" d="{lead[n]}"/>{dot if n == 4 else ""}</g>'
                 + marker(n, MK[n], Y_MK, t))
    for k, x in enumerate(GX):
        t = T_PART[3] + 0.12 * k + 0.25
        o.append(f'<path class="ld {MV.cls("show", t, 0.3)}" d="M{f(x)} {f(top)}V{f(Y_CEIL + LUM_DN + 3)}"/>' + marker(3, x, Y_MK, t))
    return [dyn(*o)]


def row_ys():
    """Liste satırlarının yeri: alt satırı olan satırdan sonra aralık daha geniştir."""
    ys, y = [], ROW0
    for n, _, _, sub in ITEMS:
        ys.append(y)
        y += ROW_GAP[1 if (n == 3 or sub) else 0]
    return ys


def legend():
    """Liste: kesitteki numaraların anahtarı. 3. satırın altında grup adları, grubu yanarken vurgulanır."""
    o = []
    for y, (n, tr, en, sub) in zip(row_ys(), ITEMS):
        t = T_PART[n] + 0.15
        row = marker(n, LEG_MK, y, t) + text(LEG_TX, y + NAME_DY, tr, "nm", en)
        if n == 3:
            words = ", ".join(f'<tspan class="w{k}" data-en="{e}">{s}</tspan>' for k, (s, e) in enumerate(GROUPS))
            row += f'<text class="sb" x="{f(LEG_TX)}" y="{f(y + SUB_DY)}">{words}</text>'
        elif sub:
            row += text(LEG_TX, y + SUB_DY, sub[0], "sb", sub[1])
        o.append(f'<g class="{MV.cls("show", t, 0.35)}">{row}</g>')
    return [dyn(*o)]


def section(dl):
    back, front = lighting()
    body = back + hdr.person_and_desk(dl) + run() + structure(dl) + front + sensor() + blind() + marks()
    return [f'<g transform="translate({f(OFF[0])} {f(OFF[1])})">'] + body + ["</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    up = f"translateY({pc(-DROP)}px)"
    out = [kf("blf", f"0%,{p(T_DOWN0)}%{{transform:scaleY(0);animation-timing-function:{EASE}}}",
              f"{p(T_DOWN1)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:scaleY(0)}}"),
           kf("blh", f"0%,{p(T_DOWN0)}%{{transform:{up};animation-timing-function:{EASE}}}",
              f"{p(T_DOWN1)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:{up}}}")]
    # listedeki grup adları: grubu yanarken vurgu rengine döner; cam yanı sonda öyle kalır
    off, on = "{fill:var(--ink3)}", "{fill:var(--hot)}"
    for k in range(len(GX)):
        a = BLINK0 + BLINK_GAP * k
        rows = [f"0%,{p(a)}%{off}", f"{p(a + BLINK_F)}%,{p(a + BLINK_ON)}%{on}"]
        if k == len(GX) - 1:
            rows += [f"{p(a + BLINK_ON + BLINK_F)}%,{p(T_ON)}%{off}", f"{p(T_ON + ON_F)}%,{R0}%{on}", f"{R1}%,100%{off}"]
        else:
            rows += [f"{p(a + BLINK_ON + BLINK_F)}%,100%{off}"]
        out.append(kf(f"w{k}", *rows))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    last = len(GX) - 1
    words = "".join(f".{NS} .w{k}{{fill:var(--{'hot' if k == last else 'ink3'});animation:{NS}-w{k} {loop}}}" for k in range(len(GX)))
    nm, sb = FONT["nm"], FONT["sb"]
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({pc(P1)}px,0)}}
.{NS} .p2{{transform:translate({pc(P2)}px,0)}}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-width:1.1;stroke-linecap:round}}
.{NS} .per{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink);stroke-width:1.7}}
.{NS} .eye{{fill:var(--ink2)}}
.{NS} .lum{{fill:var(--paper);stroke:var(--ink);stroke-width:1.5;stroke-linejoin:round}}
.{NS} .lit{{fill:var(--hot);stroke:var(--hot);stroke-width:1.5;stroke-linejoin:round}}
.{NS} .sns{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linecap:round}}
.{NS} .run{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-dasharray:{pc(DASH[0])} {pc(DASH[1])}}}
.{NS} .tap{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linecap:round}}
.{NS} .nd{{fill:var(--ink2)}}
.{NS} .blf{{fill:none;stroke:var(--hot);stroke-width:{pc(BLIND_W)};transform-origin:{pc(X_BLIND)}px {pc(Y_CASS)}px;animation:{NS}-blf {loop}}}
.{NS} .blh{{fill:none;stroke:var(--hot);stroke-width:4.2;stroke-linecap:round;animation:{NS}-blh {loop}}}
.{NS} .ld{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .mk{{transform-box:fill-box;transform-origin:50% 50%}}
.{NS} .mkc{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.2}}
.{NS} .mkt{{font-size:11.5px;font-weight:600;fill:var(--ink)}}
.{NS} .nm{{font-size:{nm[0]}px;fill:var(--ink2)}}
.{NS} .sb{{font-size:{sb[0]}px;fill:var(--ink3)}}
{words}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .mk{{transform:scale({MK_MID})}}.{NS} .nm{{font-size:{nm[1]}px}}.{NS} .sb{{font-size:{sb[1]}px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p1{{transform:translate({pc(MOB_P1)}px,0)}}.{NS} .p2{{transform:translate({pc(MOB_P2[0])}px,{pc(MOB_P2[1])}px)}}{kit.base_css_mobile(NS)}.{NS} .gls{{stroke-width:1.6}}.{NS} .per,.{NS} .head{{stroke-width:2.2}}.{NS} .lum,.{NS} .lit{{stroke-width:2}}.{NS} .sns,.{NS} .run,.{NS} .tap{{stroke-width:1.9}}.{NS} .blf{{stroke-width:{pc(BLIND_W + 2)}}}.{NS} .blh{{stroke-width:5.4}}.{NS} .ld{{stroke-width:1.4}}.{NS} .mk{{transform:scale({MK_MOB})}}.{NS} .mkc{{stroke-width:1.4}}.{NS} .nm{{font-size:{nm[2]}px}}.{NS} .sb{{font-size:{sb[2]}px;transform:translateY({pc(SUB_MOB)}px)}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = ['<g class="p1">'] + section(0.0) + ["</g>", '<g class="p2">'] + legend() + ["</g>"]
    defs = (f'<defs><clipPath id="{NS}-room"><rect x="{f(X_WALL)}" y="{f(Y_CEIL + 1)}" width="{f(X_BLIND - BLIND_W / 2 - X_WALL)}" '
            f'height="{f(Y_FLOOR - Y_CEIL - 1)}"/></clipPath></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


def legend_w(i):
    """Listenin en geniş satırı: i = 0 geniş, 1 orta, 2 dar ekran."""
    names = max(text_w(s, FONT["nm"][i]) for _, tr, en, _ in ITEMS for s in (tr, en))
    subs = [s for _, _, _, sub in ITEMS if sub for s in sub] + [", ".join(g[j] for g in GROUPS) for j in (0, 1)]
    return max(names, max(text_w(s, FONT["sb"][i]) for s in subs))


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
    assert GX[-1] - cone_half(dy) < dx0 and dx1 < GX[-1] + cone_half(dy)
    assert GX[-1] - cone_half(head_y) < head_x - head_r
    assert GX[1] + cone_half(dy) < dx1 - 20
    # sensör: tavanda, iki armatürün arasında, onlara değmez
    arc_w = SENS_ARCS[-1] * math.sin(math.radians(SENS_HALF))
    assert GX[1] + LUM_W / 2 + 12 < XS - arc_w and XS + arc_w < GX[2] - LUM_W / 2 - 12
    # hat: tavan boşluğunun içinde, armatürlerin üstünde; koridordan gelir, kasanın üstünde biter, cephe başlığına değmez
    assert Y_SLAB + 5 <= Y_RUN <= Y_CEIL - LUM_UP - 4
    assert RUN_X[0] < X_W0 - 10 and X_BLIND - CASS_W / 2 + 3 < RUN_X[1] < X_GLASS - 3 - 4
    stops = run_stops()
    assert [x for x, _ in stops] == sorted(x for x, _ in stops) and len(stops) == len(GX) + 2      # üç grup, sensör, perde
    assert all(b[0] - a[0] > 2 * sum(DASH) for a, b in zip([(RUN_X[0], 0)] + stops, stops))
    # numaralar (dar ekrandaki boyla): birbirine, duvara, perdeye, kasaya, sensöre ve oturana değmez
    r = MK_R * MK_MOB
    xs = sorted([MK[1], MK[2], MK[4]] + GX)
    assert all(b - a >= 2 * r + 8 for a, b in zip(xs, xs[1:]))
    assert xs[0] - r > X_WALL + 8 and xs[-1] + r < X_BLIND - CASS_W / 2 - 4
    assert Y_MK - r > Y_CEIL + SENS_ARCS[-1] + 6 and Y_MK - r > Y_CASS + 6
    assert Y_MK + r + 30 < head_y - head_r
    assert RUN_X[0] + 20 < MK[4] < GX[0] - 20                               # 4'ün çizgisi hattın koridor parçasına çıkar
    # zaman: parçalar sırayla; gruplar tek tek (bir grup sönmeden sıradaki yanmaz); hat tamamlanınca perde iner
    assert T_PART[1] + 0.8 <= T_PART[2] and T_PART[2] + 0.8 <= T_PART[3] and T_PART[3] + 0.12 * 2 + 0.3 < BLINK0
    assert BLINK_ON + BLINK_F <= BLINK_GAP
    assert BLINK0 + BLINK_GAP * (len(GX) - 1) + BLINK_ON + BLINK_F < T_PART[4] - 0.3
    assert T_PART[4] + RUN_STEP * (len(stops) - 1) + RUN_F < T_DOWN0 - 0.5
    # sensör perdeyi tetikliyor gibi okunmasın: tanıtımından perdenin inişine kadar arada iki parça daha tanıtılır
    assert T_DOWN0 - (T_PART[2] + 0.5) >= 4.0 and T_PART[2] < T_PART[3] < T_PART[4] < T_DOWN0
    assert T_DOWN0 < T_DOWN1 <= T_ON and T_ON + ON_F < T_DIP0 - 2.5        # ışık, perde indikten sonra yanar ve açık kalır
    assert T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T
    # yerleşim: kesit panelinde ortalı ve çerçevenin içinde
    left, right = OFF[0] + X_L, OFF[0] + X_HEAD
    assert abs(left - (PANEL_W - right)) < 1e-6 and left >= 10
    top, bot = Y_SLAB - SLAB - FAR + OFF[1], Y_FLOOR + SLAB_F + OFF[1]
    assert top >= 10 and bot + 16 <= H
    rows = row_ys()
    assert abs((rows[0] + rows[-1]) / 2 - ((Y_CEIL + Y_FLOOR) / 2 + OFF[1])) < 1                 # liste, odanın ortasına hizalı
    # geniş ve orta ekran: kesit solda, liste sağda; aralarında boşluk, iki yanda kenar payı
    for i, k in ((0, 1.0), (1, MK_MID)):
        a0, a1 = P1 + left, P1 + right
        b0, b1 = P2 + LEG_MK - MK_R * k, P2 + LEG_TX + legend_w(i)
        assert a0 >= 60 and b1 <= W - 60 and b0 - a1 >= 50, i
        assert LEG_MK + MK_R * k + 6 <= LEG_TX, i
        assert ROW_GAP[0] >= NAME_DY + 6 + MK_R * k + 6 and ROW_GAP[1] >= SUB_DY + 6 + MK_R * k + 6, i   # yazı, sıradaki numaraya değmez
    assert abs((P1 + left) - (W - (P2 + LEG_TX + legend_w(0)))) <= 12                             # geniş ekranda bütün ortalı
    # dar ekran (2 kat): kesit ve liste 600 birimlik genişliğe sığar, liste kesitin altında ortalı
    assert MOB_P1 + left >= 30 and MOB_P1 + right <= 600 - 30
    m0, m1 = MOB_P2[0] + LEG_MK - r, MOB_P2[0] + LEG_TX + legend_w(2)
    assert m0 >= 30 and m1 <= 600 - 30 and abs(m0 - (600 - m1)) <= 12
    assert LEG_MK + r + 6 <= LEG_TX
    assert MOB_P2[1] + rows[0] - r >= bot + 20                                                    # liste kesite değmez
    assert ROW_GAP[0] >= NAME_DY + 8 + r + 6 and ROW_GAP[1] >= SUB_DY + SUB_MOB + 6 + r + 6      # yazı, sıradaki numaraya değmez
    end = MOB_P2[1] + rows[-1] + NAME_DY + 8
    assert end + 10 <= MOB_H / 2 <= end + 40                                                      # çerçeve listenin hemen altında biter


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-office.svg"), build())
    print(f"oda {DEPTH:.2f} m  gruplar {[round((x - X_WALL) / M, 2) for x in GX]} m  sensör {(XS - X_WALL) / M:.2f} m  "
          f"perde {DROP / M:.2f} m iner  oran 1200/{H}, dar 1200/{MOB_H}")
