# -*- coding: utf-8 -*-
"""ShadeAI başlık animasyonunun üreteci.

Aynı ofis ve aynı gün yan yana iki kez oynar: solda manuel (elle kullanılan) perde,
sağda ShadeAI. Kesit, sunumdaki çözüm şemasıdır (s. 3): oturan çalışan,
oturulan noktadan güneşe çizgi, gereken kadar inen perde. Gün, sunumdaki örnek
gündür (s. 2 ve 4):

    09:00  güneş göze vurur     iki perde de iner: manuel perde yere kadar,
                                ShadeAI yalnızca çizgiyi kesecek kadar
    ...    güneş yükselir       ShadeAI'nin etek ucu çizgiyi izleyerek toplanır
    12:30  güneş çekilir        ShadeAI perdeyi kaldırır, gün ışığı geri gelir
    18:00  akşam                manuel perde hâlâ kapalı: kaybedilen gün ışığı

Her odanın altındaki çubuk o günün kaydıdır: dolu kısım perdenin inik olduğu
saatler, sağdaki soluk leke geri gelen gün ışığı.

Ölçülerin ve kabullerin kaynağı:
  - Saatler (09:00, 12:30, 18:00) sunumdan; başka sayı yazılmaz.
  - Kesit şematiktir, binanın ölçülü kesiti değildir. 1 m = 80 birim; tavan 2,80 m,
    masa 0,74 m, oturma 0,45 m, oturan göz 1,20 m genel ofis ölçüleridir.
  - Güneş kesitte, göz noktası merkezli bir yay üstünde yürür: kesitte önemli olan
    güneşin profil açısıdır. ShadeAI perdesinin etek ucu her açıda `göz yüksekliği +
    uzaklık x tan(açı)` ile hesaplanır, yani çizgi gerçekten perdede kesilir.
  - Çizgi perde kasasının alt köşesine değdiği açıda (A_CUT) güneş artık oturan
    kişiye ulaşamaz; perde tamamen toplanır ve güneş çerçevenin üstünden çıkar.
    Bu an çubukta 12:30'dur.
  - Odadaki soluk leke gün ışığının girdiği bölgedir: perdenin etek ucundan odaya
    1:2,5 eğimle inen çizginin altı. Doğrudan güneş lekesi değil, şematik bir
    gösterimdir; perde indikçe küçülür, kalktıkça odayı doldurur.
  - Manuel perdede odanın taranması, perdenin kapalı kaldığını gösterir; yapay
    ışık çizilmez (sunumda manuel perdeli ofisin aydınlatması anlatılmıyor).

Dar ekranda yalnızca ShadeAI odası görünür; gün bitince görüntü sola, manuel
perdeli odaya kayar ve geri döner.

Kullanım:  python motion/shadeai-header.py     -> motion/shadeai-header.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(168)
NS = "msh"

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
PANEL_W = 500.0
PANELS = (("man", 58.0), ("sys", 642.0))   # (davranış, panelin sol kenarı)
MOBILE_W = 630.0                           # dar ekranda görünen genişlik (ortadan 3:2)
PAN = W / 2 - (PANELS[1][1] + PANEL_W / 2)  # dar ekranda ShadeAI panelini ortalar

# ------------------------------------------------------------------ kesit (panel içi koordinat)
M = 80.0                       # 1 metre
K = M / 84.0                   # insan ve sandalye 84'lük ölçekte kuruldu

Y_FLOOR = 318.0


def up(metres):
    return Y_FLOOR - metres * M


Y_CEIL = up(2.80)              # asma tavan
SLAB = 20.0                    # üst döşeme kalınlığı
SLAB_F = 18.0                  # alt döşemenin görünen kalınlığı
Y_SLAB = Y_CEIL - 22.0         # üst döşemenin alt yüzü (asma tavan boşluğu)
X_L = 0.0                      # çizimin sol ucu: oda sola doğru sürer, arka duvar çizilmez
X_BLIND = 250.0                # perde düzlemi (camın iç yüzünde)
X_GLASS = 258.0                # cam
X_HEAD = X_GLASS + 8.0         # döşeme ve cephe başlığının dış kenarı
CASS_W, CASS_H = 18.0, 12.0    # perde kasası
Y_CASS = Y_CEIL + CASS_H       # kasanın altı: perdenin toplandığı yer
BLIND_W = 7.0                  # kumaş, okunsun diye kalın çizilir

EYE = (142.0, up(1.20))        # oturan çalışanın göz noktası
DESK = (EYE[0] + 19.0, X_BLIND - 24.0, up(0.74))      # masa: sol, sağ, üst kot
LEG_IN = 16.0                  # masa ayakları kenardan içeride
SEAT_Y = up(0.45)
FOOT_X = EYE[0] + 32.0 * K     # ayak ucunun vardığı yer

SUN_RAD = 12.0
A0 = 11.0                      # 09:00'da profil açısı (derece)
MARGIN = 8.0                   # etek ucu, çizginin perdeyi kestiği yerin bu kadar altında durur
SLOPE = 2.5                    # gün ışığı çizgisi: 1 birim inerken odaya 2,5 birim girer


def cross(angle, x=X_BLIND):
    """Gözden güneşe çizginin, verilen düşey düzlemi kestiği y."""
    return EYE[1] - (x - EYE[0]) * math.tan(math.radians(angle))


def angle_to(x, y):
    return math.degrees(math.atan((EYE[1] - y) / (x - EYE[0])))


HEM0 = cross(A0) + MARGIN                             # 09:00'da ShadeAI perdesinin etek ucu
DROP = HEM0 - Y_CASS                                  # ShadeAI perdesinin indiği boy
FULL = (Y_FLOOR - 3.0) - Y_CASS                       # elle perdenin indiği boy (yere kadar)
# çizginin yapıya değdiği ilk açı: kasanın dış alt köşesi ya da cephe başlığının dış alt köşesi
A_CUT = min(angle_to(X_BLIND + CASS_W / 2, Y_CASS), angle_to(X_HEAD, Y_CEIL))
A_EXIT = A_CUT + 2.0                                  # güneş, ışınlarıyla birlikte üstten çıkar
SUN_R = (EYE[1] + SUN_RAD + 12.0) / math.sin(math.radians(A_EXIT))


def hem(angle):
    return min(max(cross(angle) + MARGIN, Y_CASS), HEM0)


def sun_at(angle):
    a = math.radians(angle)
    return EYE[0] + SUN_R * math.cos(a), EYE[1] - SUN_R * math.sin(a)


# gün çubuğu (her odanın altında)
AX0, AX1 = 0.0, PANEL_W        # 09:00 ve 18:00
BAR_Y, BAR_H, AX_Y, LAB_Y = 351.0, 9.0, 364.0, 386.0
TITLE_Y = 38.0
MOB_AX, MOB_CAP = 20, 20      # dar ekranda saat ve açıklama yazısının boyu
HOUR_W = 5 * 0.6 * MOB_AX      # "12:30" yazısının dar ekrandaki genişliği (mono: harf 0,6 em)


def hx(hour):
    return AX0 + (hour - 9.0) / 9.0 * (AX1 - AX0)


# açıklama ("kayıp gün ışığı" / "gün ışığı"): 12:30 ile 18:00 yazılarının arasında, ortada
CAP_X = ((hx(12.5) + HOUR_W / 2) + (AX1 - HOUR_W)) / 2


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.6
D0 = 2.6
EASE = "cubic-bezier(.45,0,.2,1)"
T_SUN = 0.5                    # güneş belirir (09:00)
T_RAY, RAY_T = 0.9, 0.7        # ışın göze uzanır
T_GLARE = T_RAY + RAY_T        # göz kamaşır
T_DOWN0 = 2.3                  # perdeler inmeye başlar
T_DOWN1 = 3.1                  # ShadeAI: çizgiyi kesecek kadar indi
T_DOWN_M = 3.4                 # elle: yere kadar indi
T_MOVE0, T_MOVE1 = 3.8, 8.6    # güneş yükselir (09:00 -> 12:30)
T_EVE = 10.9                   # çubuk 18:00'e varır
T_PAN0, T_PAN1 = 11.2, 12.0    # dar ekran: görüntü elle perdeli odaya kayar
T_DIP0, T_DIP1 = 14.2, 14.6
T_RESET = 14.7
T_BACK1 = 15.2                 # dar ekran: görüntü geri döner
T_UP0, T_UP1 = 15.0, 15.4

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def ease_time(frac, x1=0.45, x2=0.2):
    """EASE eğrisinde (y1 = 0, y2 = 1) ilerlemenin `frac` olduğu zaman oranı."""
    def bez(a, b, s):
        return 3 * (1 - s) ** 2 * s * a + 3 * (1 - s) * s * s * b + s ** 3

    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if bez(0.0, 1.0, mid) < frac:
            lo = mid
        else:
            hi = mid
    return bez(x1, x2, (lo + hi) / 2)


def t_of(angle):
    return T_MOVE0 + (angle - A0) / (A_EXIT - A0) * (T_MOVE1 - T_MOVE0)


T_CUT = t_of(A_CUT)                                   # çizgi yapıya değer: güneş artık ulaşamaz
T_FULL = T_CUT + 0.4                                  # ShadeAI perdesi tamamen toplandı
# inen perdenin çizgiyi kestiği an
T_BLOCK = {"sys": T_DOWN0 + ease_time((cross(A0) - Y_CASS) / DROP) * (T_DOWN1 - T_DOWN0),
           "man": T_DOWN0 + ease_time((cross(A0) - Y_CASS) / FULL) * (T_DOWN_M - T_DOWN0)}


# ------------------------------------------------------------------ parçalar
def poly(pts, r=0.4):
    return "M" + "L".join(f"{f(kit.jit(x, r))} {f(kit.jit(y, r))}" for x, y in pts) + "Z"


def d_(v):
    return f"--d:{pc(v)}s"


def structure(dl):
    """Kesilen yapı: iki döşeme, cam ve tavan boşluğunu kapatan dolu parça."""
    o = []
    o.append(f'<path class="solid fade" d="{poly([(X_L, Y_FLOOR), (X_HEAD, Y_FLOOR), (X_HEAD, Y_FLOOR + SLAB_F), (X_L, Y_FLOOR + SLAB_F)])}'
             f'{poly([(X_L, Y_SLAB - SLAB), (X_HEAD, Y_SLAB - SLAB), (X_HEAD, Y_SLAB), (X_L, Y_SLAB)])}'
             f'{poly([(X_GLASS - 3, Y_SLAB - 1), (X_HEAD, Y_SLAB - 1), (X_HEAD, Y_CEIL), (X_GLASS - 3, Y_CEIL)])}" style="{d_(dl + .1)}"/>')
    # asma tavan
    o.append(draw_path("ink", seg(X_L, Y_CEIL, X_BLIND - CASS_W / 2, Y_CEIL, 0.4, 0, 0.6), dl + 0.4, 0.8))
    # cam: çift çizgi; üst katta soluk sürer
    glass = seg(X_GLASS, Y_CEIL, X_GLASS, Y_FLOOR, 0.3, 0, 0.3) + seg(X_GLASS + 4, Y_CEIL, X_GLASS + 4, Y_FLOOR, 0.3, 0, 0.3)
    o.append(draw_path("gls", glass, dl + 0.6, 0.8))
    far = seg(X_GLASS + 2, 0, X_GLASS + 2, Y_SLAB - SLAB, 0.3, 0, 0.3)
    o.append(f'<path class="ink h fade" d="{far}" style="{d_(dl + .9)}"/>')
    return o


def cassette(dl):
    """Perde kasası: ışının ve kumaşın üstünde durur."""
    return [f'<path class="solid pop" d="{kit.quad(X_BLIND, Y_CEIL + CASS_H / 2, CASS_W, CASS_H, 0.3)}" style="{d_(dl + 1.1)}"/>']


def person_and_desk(dl):
    ex, ey = EYE
    k = K
    hx_, hy = ex - 8.5 * k, ey - 1.5 * k               # baş merkezi: göz, başın önünde
    dx0, dx1, dy = DESK
    desk = (kit.rect_sk(dx0, dy, dx1 - dx0, 4, 0.3, 1.6)
            + seg(dx0 + LEG_IN, dy + 4, dx0 + LEG_IN, Y_FLOOR, 0.3) + seg(dx1 - LEG_IN, dy + 4, dx1 - LEG_IN, Y_FLOOR, 0.3))
    chair = (seg(ex - 26 * k, SEAT_Y, ex + 9 * k, SEAT_Y, 0.3, 0, 0.3) + seg(ex - 25 * k, SEAT_Y, ex - 29 * k, SEAT_Y - 44 * k, 0.3, 0, 0.4)
             + seg(ex - 9 * k, SEAT_Y, ex - 9 * k, Y_FLOOR - 3, 0.3) + seg(ex - 21 * k, Y_FLOOR - 2, ex + 3 * k, Y_FLOOR - 2, 0.3))
    body = (seg(hx_ - 2.5 * k, hy + 9.5 * k, ex - 17 * k, SEAT_Y - 6 * k, 0.3, 0, 0.5)          # gövde
            + seg(ex - 17 * k, SEAT_Y - 5 * k, ex + 17 * k, SEAT_Y - 7 * k, 0.3, 0, 0.4)        # uyluk
            + seg(ex + 17 * k, SEAT_Y - 7 * k, ex + 20 * k, Y_FLOOR - 4, 0.3, 0, 0.3)           # baldır
            + seg(ex + 20 * k, Y_FLOOR - 2.5, FOOT_X, Y_FLOOR - 2.5, 0.3)                       # ayak
            + seg(ex - 12 * k, hy + 19 * k, ex - 1 * k, hy + 39 * k, 0.3, 0, 0.4)               # üst kol
            + seg(ex - 1 * k, hy + 39 * k, ex + 23 * k, dy - 3, 0.3, 0, 0.3))                   # ön kol, masanın üstünde
    head = kit.circ(hx_, hy, round(9.5 * k, 1))
    return [f'<g class="fade" style="{d_(dl + 1.3)}"><path class="fur" d="{desk}{chair}"/>'
            f'<path class="per" d="{body}"/><path class="head" d="{head}"/>'
            f'<circle class="eye" cx="{f(ex)}" cy="{f(ey)}" r="2.6"/></g>']


def sky(dl):
    """Güneşin izlediği yay."""
    a0, a1 = math.radians(A0 - 3), math.radians(A_EXIT + 2)
    x0, y0 = EYE[0] + SUN_R * math.cos(a0), EYE[1] - SUN_R * math.sin(a0)
    x1, y1 = EYE[0] + SUN_R * math.cos(a1), EYE[1] - SUN_R * math.sin(a1)
    return [f'<path class="pth fade" d="M{f(x0)} {f(y0)}A{f(SUN_R)} {f(SUN_R)} 0 0 0 {f(x1)} {f(y1)}" style="{d_(dl + 1.6)}"/>']


def light(kind, dl):
    """Odadaki gün ışığı ve (elle perdede) kapalı odanın taraması."""
    n = 8
    xs = [X_BLIND + 30 - (X_BLIND + 26) * i / n for i in range(n + 1)]       # dışarıdan odanın sol ucuna
    top = [(x, Y_CASS + (X_BLIND - x) / SLOPE) for x in xs]
    xl, yb = top[-1][0], Y_FLOOR + FULL + 30
    left = [(xl, top[-1][1] + 45 * i) for i in (1, 2, 3)]
    pts = top + left + [(xl, yb), (X_BLIND + 30, yb)]
    wedge = f'<path class="top lgt" d="{kit.blob(pts, 0.8, 1.6)}"/>'
    o = [f'<g class="fade" style="{d_(dl + 1.5)}"><g clip-path="url(#{NS}-room)">{wedge}</g></g>']
    if kind == "man":
        hatch = ""
        height = Y_FLOOR - Y_CEIL
        x = X_L - height + 9
        while x < X_BLIND:
            hatch += seg(x + height, Y_CEIL, x, Y_FLOOR, 0.3, 0, 0.5)
            x += 13.0
        o.append(f'<g class="{MV.cls("show", T_BLOCK["man"], 0.7)}"><g clip-path="url(#{NS}-shade)">'
                 f'<rect class="veil" x="{f(X_L - 12)}" y="{f(Y_CEIL)}" width="{f(X_BLIND + 12)}" height="{f(height)}"/>'
                 f'<path class="hat" d="{hatch}"/></g></g>')
    return [dyn(*o)]


def sun_and_ray(kind):
    """Güneş ve gözden güneşe çizgi; ikisi göz noktası çevresinde birlikte döner.

    Çizgi iki kopyadır: perde düzleminin dışında kalan kısım güneş ışını, içinde kalan
    kısım göze varan ışın. Perde inince içteki ışın söner; ShadeAI'de yerine sistemin
    baktığı çizgi (oturulan noktadan güneşe) kesik olarak kalır.
    """
    ex, ey = EYE
    sx = ex + SUN_R
    ray = f"M{f(sx - SUN_RAD - 3)} {f(ey)}H{f(ex + 4)}"
    ticks = ""
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        ticks += f"M{f(sx + (SUN_RAD + 4) * math.cos(a))} {f(ey + (SUN_RAD + 4) * math.sin(a))}L{f(sx + (SUN_RAD + 9) * math.cos(a))} {f(ey + (SUN_RAD + 9) * math.sin(a))}"
    sun = (f'<g class="{MV.cls("pop", T_SUN, 0.4)}">{kit.wash_round(sx - 1.8, ey - 1.4, SUN_RAD + 5)}'
           f'<circle class="sun" cx="{f(sx)}" cy="{f(ey)}" r="{f(SUN_RAD)}"/><path class="sunr" d="{ticks}"/></g>')
    d_ray = MV.cls("draw", T_RAY, RAY_T)
    out = (f'<g clip-path="url(#{NS}-out)"><g class="orb">{sun}'
           f'<g class="rout"><path class="ray {d_ray}" pathLength="1" d="{ray}"/></g></g></g>')
    line = f'<path class="sight" d="{ray}"/>' if kind == "sys" else ""
    inside = (f'<g clip-path="url(#{NS}-in)"><g class="orb">'
              f'<g class="rin"><path class="ray {d_ray}" pathLength="1" d="{ray}"/></g>{line}</g></g>')
    # göz kamaşması: gözün önünde, ışının iki yanında kısa çizgiler
    glare = ""
    for a in (-A0 - 44, -A0 - 23, -A0 + 23, -A0 + 44):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        glare += f"M{f(ex + 6 * ca)} {f(ey + 6 * sa)}L{f(ex + 13 * ca)} {f(ey + 13 * sa)}"
    return [dyn(out, inside, f'<path class="glr" d="{glare}"/>')]


def blind(kind):
    """Perde kumaşı ve etek çıtası (indiği yerde çizilir: elle perde yerde, ShadeAI 09:00 konumunda)."""
    y = Y_CASS + (FULL if kind == "man" else DROP)
    return [dyn(f'<path class="blf" d="M{f(X_BLIND)} {f(Y_CASS)}V{f(y)}"/>',
                f'<path class="blh" d="M{f(X_BLIND - 7.5)} {f(y)}H{f(X_BLIND + 7.5)}"/>')]


def timeline(kind, dl):
    """Odanın altındaki gün çubuğu."""
    o = [draw_path("ink", seg(AX0, AX_Y, AX1, AX_Y, 0.3, 2, 0.4), dl + 1.5, 0.7)]
    for hour, lab, anchor in ((9, "09:00", "start"), (12.5, "12:30", "middle"), (18, "18:00", "end")):
        o.append(f'<path class="tk fade" d="M{f(hx(hour))} {f(AX_Y - 4)}V{f(AX_Y + 4)}" style="{d_(dl + 1.9)}"/>')
        o.append(text(hx(hour), LAB_Y, lab, "ax fade", None, f' text-anchor="{anchor}" style="{d_(dl + 1.9)}"'))
    xm = hx(12.5)
    if kind == "man":
        bars = f'<rect class="bar" x="{f(AX0)}" y="{f(BAR_Y)}" width="{f(AX1 - AX0)}" height="{f(BAR_H)}"/>'
        cap = text(CAP_X, LAB_Y, "kayıp gün ışığı", "cap", "lost daylight", ' text-anchor="middle"')
    else:
        bars = (f'<rect class="bar" x="{f(AX0)}" y="{f(BAR_Y)}" width="{f(xm - AX0)}" height="{f(BAR_H)}"/>'
                f'<g class="day">{kit.wash(xm + 1.2, BAR_Y - 3.4, AX1 - xm - 3, BAR_H + 4)}</g>')
        cap = text(CAP_X, LAB_Y, "gün ışığı", "cap", "daylight", ' text-anchor="middle"')
    o.append(dyn(bars, f'<g class="{MV.cls("show", T_MOVE1 + 0.3, 0.5)}">{cap}</g>'))
    return o


def title(kind, dl):
    if kind == "man":
        return [text(X_L, TITLE_Y, "manuel perde", "tt fade", "manual blind", f' style="{d_(dl + 1.0)}"')]
    return [text(X_L, TITLE_Y, "ShadeAI", "tt fade", None, f' style="{d_(dl + 1.0)}"')]


def panel(kind, x0, dl):
    body = (structure(dl) + sky(dl) + light(kind, dl) + person_and_desk(dl) + sun_and_ray(kind)
            + blind(kind) + cassette(dl) + timeline(kind, dl) + title(kind, dl))
    return [f'<g class="{kind}" transform="translate({f(x0)} 0)">'] + body + ["</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def span(name, t_on, t_off, fade=0.3):
    """t_on'da belirir, t_off'ta söner."""
    return kf(name, f"0%,{p(t_on)}%{{opacity:0}}", f"{p(t_on + fade)}%,{p(t_off)}%{{opacity:1}}", f"{p(t_off + fade)}%,100%{{opacity:0}}")


def track(n=18):
    """Güneş yükselirken etek ucunun izlediği ara adımlar: (zaman, açı)."""
    return [(t_of(A0 + (A_CUT - A0) * k / n), A0 + (A_CUT - A0) * k / n) for k in range(1, n + 1)]


def keyframes():
    out = []

    def s(a):                                          # ShadeAI kumaşının boyu (0..1)
        return (hem(a) - Y_CASS) / DROP

    # güneş ve çizgi: göz çevresinde döner
    out.append(kf("orb", f"0%,{p(T_MOVE0)}%{{transform:rotate({pc(-A0)}deg)}}",
                  f"{p(T_MOVE1)}%,{R0}%{{transform:rotate({pc(-A_EXIT)}deg)}}", f"{R1}%,100%{{transform:rotate({pc(-A0)}deg)}}"))

    # --- ShadeAI: toplu bekler, 09:00 konumuna iner, çizgiyi izler, güneş çekilince tamamen toplanır
    steps = track()

    def sys_rows(fmt):
        rows = [f"0%,{p(T_DOWN0)}%{{transform:{fmt(0.0)};animation-timing-function:{EASE}}}",
                f"{p(T_DOWN1)}%,{p(T_MOVE0)}%{{transform:{fmt(1.0)}}}"]
        for t, a in steps[:-1]:
            rows.append(f"{p(t)}%{{transform:{fmt(s(a))}}}")
        rows.append(f"{p(T_CUT)}%{{transform:{fmt(s(A_CUT))};animation-timing-function:{EASE}}}")
        rows.append(f"{p(T_FULL)}%,100%{{transform:{fmt(0.0)}}}")
        return rows

    out.append(kf("blf-sys", *sys_rows(lambda v: f"scaleY({pc(v)})")))
    out.append(kf("blh-sys", *sys_rows(lambda v: f"translateY({pc(-DROP * (1 - v))}px)")))
    out.append(kf("lgt-sys", *sys_rows(lambda v: f"translateY({pc(DROP * v)}px)")))

    # --- elle: yere kadar iner ve akşama kadar öyle kalır
    def man_rows(fmt):
        return [f"0%,{p(T_DOWN0)}%{{transform:{fmt(0.0)};animation-timing-function:{EASE}}}",
                f"{p(T_DOWN_M)}%,{R0}%{{transform:{fmt(1.0)}}}", f"{R1}%,100%{{transform:{fmt(0.0)}}}"]

    out.append(kf("blf-man", *man_rows(lambda v: f"scaleY({pc(v)})")))
    out.append(kf("blh-man", *man_rows(lambda v: f"translateY({pc(-FULL * (1 - v))}px)")))
    out.append(kf("lgt-man", *man_rows(lambda v: f"translateY({pc(FULL * v)}px)")))

    # ışın, sistemin baktığı çizgi ve göz kamaşması
    out.append(span("rout", T_RAY - 0.05, T_CUT - 0.25, 0.2))
    out.append(span("sight", T_BLOCK["sys"], T_CUT - 0.3, 0.25))
    for kind in ("man", "sys"):
        out.append(span(f"rin-{kind}", T_RAY - 0.05, T_BLOCK[kind], 0.05))
        out.append(span(f"glr-{kind}", T_GLARE - 0.1, T_BLOCK[kind], 0.12))

    # gün çubukları: güneşle aynı hızda uzar, 12:30'dan sonra akşama kadar sürer
    part = (12.5 - 9) / (18 - 9)
    out.append(kf("bar-sys", f"0%,{p(T_MOVE0)}%{{transform:scaleX(0)}}", f"{p(T_MOVE1)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:scaleX(0)}}"))
    out.append(kf("bar-man", f"0%,{p(T_MOVE0)}%{{transform:scaleX(0)}}", f"{p(T_MOVE1)}%{{transform:scaleX({pc(part)})}}",
                  f"{p(T_EVE)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:scaleX(0)}}"))
    out.append(kf("day", f"0%,{p(T_MOVE1)}%{{transform:scaleX(0)}}", f"{p(T_EVE)}%,{R0}%{{transform:none}}", f"{R1}%,100%{{transform:scaleX(0)}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    # dar ekran: gün bitince elle perdeli odaya kayar, tur biterken geri döner
    out.append(kf("pan", f"0%,{p(T_PAN0)}%{{transform:translateX({pc(PAN)}px);animation-timing-function:{EASE}}}",
                  f"{p(T_PAN1)}%,{p(T_DIP1)}%{{transform:translateX({pc(-PAN)}px);animation-timing-function:{EASE}}}",
                  f"{p(T_BACK1)}%,100%{{transform:translateX({pc(PAN)}px)}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    ex, ey = EYE
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-width:1.1;stroke-linecap:round}}
.{NS} .per{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink);stroke-width:1.7}}
.{NS} .eye{{fill:var(--hot)}}
.{NS} .pth{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 6;stroke-linecap:round}}
.{NS} .div{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:2 7;stroke-linecap:round;opacity:.7}}
.{NS} .orb{{transform-origin:{pc(ex)}px {pc(ey)}px;transform:rotate({pc(-A_EXIT)}deg);animation:{NS}-orb {loop}}}
.{NS} .sun{{fill:var(--paper);stroke:var(--hot);stroke-width:2.2}}
.{NS} .sunr{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .ray{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .rout{{opacity:0;animation:{NS}-rout {loop}}}
.{NS} .rin{{opacity:0}}
.{NS} .man .rin{{animation:{NS}-rin-man {loop}}}
.{NS} .sys .rin{{animation:{NS}-rin-sys {loop}}}
.{NS} .sight{{fill:none;stroke:var(--hot);stroke-width:1.3;stroke-dasharray:4 5;stroke-linecap:round;opacity:0;animation:{NS}-sight {loop}}}
.{NS} .glr{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round;opacity:0}}
.{NS} .man .glr{{animation:{NS}-glr-man {loop}}}
.{NS} .sys .glr{{animation:{NS}-glr-sys {loop}}}
.{NS} .blf{{fill:none;stroke-width:{pc(BLIND_W)};transform-origin:{pc(X_BLIND)}px {pc(Y_CASS)}px}}
.{NS} .blh{{fill:none;stroke-width:4.2;stroke-linecap:round}}
.{NS} .man .blf,.{NS} .man .blh{{stroke:var(--ink2)}}
.{NS} .sys .blf,.{NS} .sys .blh{{stroke:var(--hot)}}
.{NS} .man .blf{{animation:{NS}-blf-man {loop}}}
.{NS} .man .blh{{animation:{NS}-blh-man {loop}}}
.{NS} .man .lgt{{transform:translateY({pc(FULL)}px);animation:{NS}-lgt-man {loop}}}
.{NS} .sys .blf{{transform:scaleY(0);animation:{NS}-blf-sys {loop}}}
.{NS} .sys .blh{{transform:translateY({pc(-DROP)}px);animation:{NS}-blh-sys {loop}}}
.{NS} .sys .lgt{{animation:{NS}-lgt-sys {loop}}}
.{NS} .veil{{fill:var(--ink);fill-opacity:.05}}
.{NS} .hat{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round;opacity:.5}}
.{NS} .tk{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round}}
.{NS} .ax{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .tt{{font-size:17px;font-weight:600;fill:var(--ink2)}}
.{NS} .sys .tt{{fill:var(--hot)}}
.{NS} .cap{{font-size:13px;fill:var(--ink2)}}
.{NS} .sys .cap{{fill:var(--hot)}}
.{NS} .bar{{transform-box:fill-box;transform-origin:0 50%}}
.{NS} .man .bar{{fill:var(--ink2);animation:{NS}-bar-man {loop}}}
.{NS} .sys .bar{{fill:var(--hot);animation:{NS}-bar-sys {loop}}}
.{NS} .day{{transform-box:fill-box;transform-origin:0 50%;animation:{NS}-day {loop}}}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .ax{{font-size:15px}}.{NS} .cap{{font-size:15.5px}}.{NS} .tt{{font-size:20px}}}}
@media (max-width:768px){{.{NS} .root{{transform:translateX({pc(PAN)}px);animation:{NS}-pan {loop}}}.{NS} .div{{display:none}}{kit.base_css_mobile(NS)}.{NS} .gls{{stroke-width:1.6}}.{NS} .per,.{NS} .head{{stroke-width:2.2}}.{NS} .pth{{stroke-width:1.7}}.{NS} .sun{{stroke-width:2.8}}.{NS} .sunr,.{NS} .ray,.{NS} .glr{{stroke-width:2.1}}.{NS} .sight{{stroke-width:1.8}}.{NS} .blf{{stroke-width:{pc(BLIND_W + 2)}}}.{NS} .blh{{stroke-width:5.4}}.{NS} .hat{{stroke-width:1.5}}.{NS} .tk{{stroke-width:1.8}}.{NS} .ax{{font-size:{MOB_AX}px}}.{NS} .cap{{font-size:{MOB_CAP}px}}.{NS} .tt{{font-size:24px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = []
    for i, (kind, x0) in enumerate(PANELS):
        body += panel(kind, x0, 0.3 * i)
    xd = (PANELS[0][1] + PANEL_W + PANELS[1][1]) / 2
    body.append(f'<path class="div fade" d="M{f(xd)} 24V398" style="{d_(1.2)}"/>')
    defs = (f'<defs><clipPath id="{NS}-in"><rect x="-60" y="-60" width="{f(X_BLIND + 60)}" height="{H + 120}"/></clipPath>'
            f'<clipPath id="{NS}-out"><rect x="{f(X_BLIND)}" y="-60" width="{f(PANEL_W - X_BLIND + 60)}" height="{H + 120}"/></clipPath>'
            f'<clipPath id="{NS}-room"><rect x="{f(X_L)}" y="{f(Y_CEIL + 1)}" width="{f(X_GLASS - X_L)}" height="{f(Y_FLOOR - Y_CEIL - 1)}"/></clipPath>'
            f'<clipPath id="{NS}-shade"><rect x="{f(X_L)}" y="{f(Y_CEIL + 1)}" width="{f(X_BLIND - BLIND_W / 2 - X_L)}" height="{f(Y_FLOOR - Y_CEIL - 1)}"/></clipPath></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMid slice"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    ex, ey = EYE
    # genel ofis ölçüleri (m)
    assert abs((Y_FLOOR - ey) / M - 1.20) < 1e-6 and abs((Y_FLOOR - DESK[2]) / M - 0.74) < 1e-6
    assert abs((Y_FLOOR - SEAT_Y) / M - 0.45) < 1e-6 and abs((Y_FLOOR - Y_CEIL) / M - 2.80) < 1e-6
    assert 0.7 <= (DESK[1] - DESK[0]) / M <= 0.9                      # masa derinliği
    # mobilya ve insan çakışmaz: ayak masanın ayağından önce biter, masa inik perdeye değmez
    assert FOOT_X + 3 < DESK[0] + LEG_IN and DESK[0] + LEG_IN + 20 < DESK[1] - LEG_IN
    assert DESK[1] + 8 < X_BLIND - BLIND_W / 2
    assert ex - 29 * K > X_L + 60                                     # sandalye çizimin içinde
    assert X_BLIND + BLIND_W / 2 < X_GLASS - 2                        # perde camın iç yüzünde
    # 09:00'da çizgi camdan geçer ve inen perde onu keser; baş, giren gün ışığı bölgesinin dışında kalır
    assert Y_CASS < cross(A0) < HEM0 < ey
    assert HEM0 + (X_BLIND - ex) / SLOPE > ey + 12
    for k in range(0, 101):
        a = A0 + (A_CUT - A0) * k / 100
        assert hem(a) >= cross(a) + MARGIN - 1e-6, a                  # perde çizgiyi örter
        assert cross(a, X_BLIND + CASS_W / 2) >= Y_CASS - 1e-6        # ışın kasaya,
        assert cross(a, X_HEAD) >= Y_CEIL - 1e-6                      # cephe başlığına değmez
        sx, sy = sun_at(a)
        assert sx - SUN_RAD > X_HEAD + 20                             # güneş hep dışarıda
        assert cross(a, DESK[1]) < DESK[2] - 20                       # çizgi masanın üstünden geçer
    assert A0 < A_CUT < A_EXIT
    assert sun_at(A_EXIT)[1] + SUN_RAD + 9 <= -2                       # ışın uçları da çerçevenin dışında
    assert sun_at(A0)[0] + SUN_RAD + 9 < PANEL_W                      # güneş kendi panelinde,
    assert sun_at(A0)[1] + SUN_RAD + 9 < Y_FLOOR                      # gün çubuğunun üstünde
    # yerleşim: iki panel çerçevenin içinde, aralarında boşluk; dar ekranda bir panel sığar
    (_, xa), (_, xb) = PANELS
    assert xa >= 40 and xb + PANEL_W <= W - 40 and xb - (xa + PANEL_W) >= 60
    assert abs((xa + PANEL_W / 2) - (W / 2 + PAN)) < 1e-6             # kayınca elle perdeli oda ortalanır
    assert PANEL_W + 2 * 30 <= MOBILE_W
    assert TITLE_Y + 8 < Y_SLAB - SLAB and Y_FLOOR + SLAB_F + 10 < BAR_Y and LAB_Y + 8 < H
    # gün çubuğu: sunumdaki saatler; dar ekrandaki büyük yazı sığar (mono harf genişliği 0,6 em)
    assert hx(9) == AX0 and hx(18) == AX1 and AX0 < hx(12.5) < AX1
    for cap in ("kayıp gün ışığı", "lost daylight", "gün ışığı", "daylight"):
        cap_w = len(cap) * 0.6 * MOB_CAP
        assert hx(12.5) + HOUR_W / 2 + 12 < CAP_X - cap_w / 2 and CAP_X + cap_w / 2 + 12 < AX1 - HOUR_W, cap
    assert (T_SUN < T_RAY < T_GLARE < T_DOWN0 < T_BLOCK["man"] < T_DOWN_M < T_MOVE0 and T_DOWN0 < T_BLOCK["sys"] < T_DOWN1 < T_MOVE0)
    assert T_MOVE0 < T_CUT < T_MOVE1 <= T_FULL < T_EVE < T_PAN0 < T_PAN1 <= T_DIP0 - 2.0
    assert T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_BACK1 <= T_UP1 < T


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-header.svg"), build())
    print(f"A_CUT {A_CUT:.1f}  A_EXIT {A_EXIT:.1f}  R {SUN_R:.0f}  HEM0 {HEM0:.0f}  T_CUT {T_CUT:.2f}  T_BLOCK {T_BLOCK}")
