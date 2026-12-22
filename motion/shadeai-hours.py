# -*- coding: utf-8 -*-
"""ShadeAI sayfa içi animasyonu: perde gereken saat.

Sayfadaki vurgu cümlesinin hareketli hali: "Perde gereken saat: mesai içinde gözde
kamaşma, kişiye güneş, masada fazla ışık veya ekrana güneş görülen saat. Yılda 117
saatin üstü, yani mesainin %5'i, perdeyi gerekli kılıyor."

Üstte dört küçük kesit, her biri bir koşul:

  gözde kamaşma        güneş, oturanın gözüne gelir
  kişiye güneş         güneş, oturanın üstüne düşer (göze değil)
  masada fazla ışık    güneş masanın üstüne düşer
  ekrana güneş         güneş, cama dönük ekranın yüzüne düşer

Altta "yılda perde gereken saat" ölçeği: 40 ve 117 çentikleri, üç bant (düşük ihtiyaç,
sınırda, perde gerekli) ve 117'nin karşılığı "mesainin %5'i". Kesitler sırayla yanar;
her yanışta ölçekteki dolgu bir adım büyür. Dolgu 117'yi geçince vurgu rengine döner:
perde gerekli.

Kesit, başlık animasyonundaki ofistir (aynı ölçek): yapı, perde kasası, masa ve oturan
çalışan `shadeai-header.py` üretecinden çizilir; her kesitte yalnız pencere önü görünür.

Ölçülerin ve kabullerin kaynağı:
  - Dört koşul, 40 ve 117 eşikleri, bant adları ve "%5" sayfadandır. Başka sayı yazılmaz;
    sayaç yoktur.
  - Ölçek doğrusaldır (0'dan başlar, 40 ve 117 yerli yerindedir) ve sağa açıktır.
  - Dolgunun adımları şematiktir: dört koşul eşit pay ekler (36'şar saat), toplam 144.
    Hiçbir odanın sayısı değildir; yalnızca "koşullar birikir, eşik aşılınca perde
    gerekir" fikrini gösterir. Adım, tek koşul düşük bantta kalsın, üçü sınırda kalsın,
    dördü eşiği aşsın diye seçildi.
  - Güneşin profil açıları şematiktir (11, 32, 56 ve 30 derece); her kesitte ışın
    gerçekten camdan geçer ve gösterilen yere varır (aşağıda denetlenir).
  - Dördüncü kesitte oturma düzeni aynalanmıştır: ekrana güneş, ekranı cama dönük
    oturan çalışanda olur (pencere arkada kalır). Ekran 0,375 m yüksekliğinde, gözden
    0,88 m uzakta genel bir masa ekranıdır.
  - Perdeler topludur: bunlar perdenin gerektiği saatlerdir.

Dar ekranda kesitler ikişer ikişer dizilir, ölçek altlarına iner.

Kullanım:  python motion/shadeai-hours.py     -> motion/shadeai-hours.svg
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

hdr = kit.sibling("shadeai-header.py")               # başlıktaki ofis: yapı, masa ve oturan çalışan ortak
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
d_ = hdr.d_

X_CUT, X_END = 80.0, 340.0     # küçük kesitte görünen aralık: oda sola doğru sürer
FAR = 22.0                     # camın üst katta süren soluk parçası
Y_TOP = Y_SLAB - SLAB - FAR
X_SUN = 312.0                  # güneş simgesi cephenin dışında, hep aynı düşeyde
# oturan çalışanın başlıktaki çizimi: baş (merkez, yarıçap), üst kol, elin masadaki ucu, sandalye arkalığı
HEAD = (EYE[0] - 8.5 * K, EYE[1] - 1.5 * K, 9.5 * K)
ARM = ((EYE[0] - 12 * K, HEAD[1] + 19 * K), (EYE[0] - 1 * K, HEAD[1] + 39 * K))
HAND_X = EYE[0] + 23 * K
BACK_X = EYE[0] - 29 * K
# 4. kesit: oturma düzeni bu düşey eksene göre aynalanır; masada cama dönük ekran
CX = 160.0
SCR_T, SCR_H, SCR_UP, SCR_IN = 3.5, 30.0, 9.0, 14.0   # ekran: kalınlık, yükseklik, masadan yukarıda, masa kenarından içeride


def mx(x):
    return 2 * CX - x


SCR_X = mx(DESK[1]) + SCR_IN                          # ekranın yüzü (oturana ve cama bakar)
SCR_Y1 = DESK[2] - SCR_UP                             # ekranın altı
SCR_Y0 = SCR_Y1 - SCR_H
LIT_W = 44.0                   # masada güneşin düştüğü genişlik

CASES = (
    dict(key="eye", tr="gözde kamaşma", en="glare in the eyes", angle=hdr.A0, hit=EYE),
    dict(key="body", tr="kişiye güneş", en="sun on the person", angle=32.0,
         hit=(ARM[0][0] + 0.4 * (ARM[1][0] - ARM[0][0]), ARM[0][1] + 0.4 * (ARM[1][1] - ARM[0][1]))),
    dict(key="desk", tr="masada fazla ışık", en="too much light on the desk", angle=56.0, hit=(198.0, DESK[2])),
    dict(key="screen", tr="ekrana güneş", en="sun on the screen", angle=30.0, hit=(SCR_X, (SCR_Y0 + SCR_Y1) / 2), flip=True),
)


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
STEP = 36.0                    # her koşulun eklediği pay (şematik)
BANDS = ((0, LOW, "düşük ihtiyaç", "low need"), (LOW, NEED, "sınırda", "borderline"),
         (NEED, AX_MAX, "perde gerekli", "blind needed"))
TITLE = ("yılda perde gereken saat", "blind-needed hours a year")
FLAG = (f"mesainin %{SHARE}'i", f"{SHARE}% of working hours")
BAR_H = 10.0

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 450
MINI_W = X_END - X_CUT
OY = -16.0                     # kesitlerin düşey kaydırması
PX = [40.0 + (W - 80.0 - MINI_W) / 3 * k for k in range(4)]     # geniş ekran: dört kesit yan yana
Y_CAP = Y_FLOOR + SLAB_F + 26.0                                   # kesitin altındaki ad (kesit koordinatı)
MOB_COL, MOB_ROW = (28.0, 312.0), 352.0                           # dar ekran (2 kat büyür): ikişer ikişer
MOB_H = 1668                   # dar ekranda çerçevenin yüksekliği (--ar-m: 1200 / 1668)
# ölçek: sol kenar, genişlik, çubuğun üstü; bant adları sayılarla aynı satırda (1) ya da altında (2)
SC = {"wide": dict(x=40.0, w=W - 80.0, y=396.0, rows=1),
      "narrow": dict(x=28.0, w=544.0, y=754.0, rows=2)}
# yazı boyu: geniş, orta, dar ekran
FONT = {"cap": (15, 18, 18), "st": (15, 17.5, 18), "flag": (13, 15.5, 16), "num": (14, 16.5, 17), "bn": (14, 16.5, 17)}
TITLE_DY, AXIS_DY, NUM_DY, NAME_DY = -9.0, 6.0, 22.0, 22.0        # ölçekte yazı ve eksenin çubuğa göre yeri

# ------------------------------------------------------------------ zamanlama (sn)
T = 12.0
D0 = 2.4
EASE = "cubic-bezier(.45,0,.2,1)"
T_CASE = (0.8, 2.6, 4.4, 6.2)  # kesitlerin yandığı an: güneş belirir
SUN_F, RAY_DT, RAY_F, HIT_DT, HIT_F = 0.4, 0.3, 0.5, 0.8, 0.3    # ışın uzanır, vardığı yer yanar
GROW_DT, GROW = 0.9, 0.7       # dolgu, kesit yandıktan sonra bir adım büyür
TURN = 0.2                     # renk dönüşü
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 10.6, 11.0, 11.1, 11.4, 11.8

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def cross(v):
    """Dolgunun, ölçekte v değerini geçtiği an."""
    k = min(int(v // STEP), len(CASES) - 1)
    return T_CASE[k] + GROW_DT + hdr.ease_time((v - k * STEP) / STEP) * GROW


# ------------------------------------------------------------------ parçalar
def monitor(dl):
    """Masadaki ekran, yandan: ince panel ve ayağı. Yüzü oturana, yani cama bakar."""
    xb = SCR_X - SCR_T
    xm = xb + SCR_T / 2
    d = (kit.rect_sk(xb, SCR_Y0, SCR_T, SCR_H, 0.2, 0.8) + seg(xm, SCR_Y1, xm, DESK[2], 0.2)
         + seg(xm - 6, DESK[2] - 0.8, xm + 6, DESK[2] - 0.8, 0.2))
    return [f'<path class="fur fade" d="{d}" style="{d_(dl + 1.3)}"/>']


def hit_eye(case):
    """Göz kamaşır: gözün önünde, ışının iki yanında kısa çizgiler (başlıktaki gibi)."""
    ex, ey = EYE
    glare = ""
    for a in (-case["angle"] - 44, -case["angle"] - 23, -case["angle"] + 23, -case["angle"] + 44):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        glare += f"M{f(ex + 6 * ca)} {f(ey + 6 * sa)}L{f(ex + 13 * ca)} {f(ey + 13 * sa)}"
    return f'<path class="glr" d="{glare}"/><circle class="dot" cx="{f(ex)}" cy="{f(ey)}" r="2.8"/>'


def hit_body(case):
    """Güneş oturanın üstünde: üst kol vurgu renginde, çevresinde leke."""
    hx_, hy_ = case["hit"]
    (x0, y0), (x1, y1) = ARM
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


def mini(i, case, dl):
    """Bir koşulun küçük kesiti: oda ve oturan çalışan kalıcı; güneş, ışın ve vardığı yer sırası gelince yanar."""
    t = T_CASE[i]
    seat = hdr.person_and_desk(dl)
    if case.get("flip"):
        seat = [f'<g transform="translate({f(2 * CX)} 0) scale(-1 1)">'] + seat + ["</g>"] + monitor(dl)
    room = [f'<g clip-path="url(#{NS}-cut)">'] + hdr.structure(dl) + seat + hdr.cassette(dl) + ["</g>"]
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
    hit = f'<g class="{MV.cls("show", t + HIT_DT, HIT_F)}">{HIT[case["key"]](case)}</g>'
    cap = (f'<g class="fade" style="{d_(dl + 1.6)}">'
           + text((X_CUT + X_END) / 2, Y_CAP, case["tr"], f"cap c{i}", case["en"], ' text-anchor="middle"') + "</g>")
    return [f'<g class="s{i}">'] + room + [dyn(hit, ray, sun), cap, "</g>"]


def scale(kind, dl):
    """Ölçek: çubuk, eksen, 40 ve 117 çentikleri, bant adları. `kind`: geniş ya da dar ekran yerleşimi."""
    L = SC[kind]
    x0, w, y = L["x"], L["w"], L["y"]

    def X(v):
        return x0 + w * v / AX_MAX

    y_ax = y + BAR_H + AXIS_DY
    y_num = y_ax + NUM_DY
    y_name = y_num + (NAME_DY if L["rows"] == 2 else 0)
    x1 = x0 + w
    o = [f'<g class="{kind}">']
    o.append(f'<rect class="trk fade" x="{f(x0)}" y="{f(y)}" width="{f(w)}" height="{f(BAR_H)}" style="{d_(dl + 1.6)}"/>')
    o.append(draw_path("ink", seg(x0, y_ax, x1, y_ax, 0.3, 0, 0.4), dl + 1.6, 0.8))
    arrow = f"M{f(x1 - 7)} {f(y_ax - 4)}L{f(x1 + 1)} {f(y_ax)}L{f(x1 - 7)} {f(y_ax + 4)}"
    ticks = (f"M{f(x0)} {f(y_ax - 4)}V{f(y_ax + 4)}" + f"M{f(X(LOW))} {f(y - 4)}V{f(y_ax + 4)}"
             + f"M{f(X(NEED))} {f(y - 5)}V{f(y_ax + 4)}")
    o.append(f'<path class="tk fade" d="{ticks}{arrow}" style="{d_(dl + 2.0)}"/>')
    labels = (text(x0, y + TITLE_DY, TITLE[0], "st", TITLE[1])
              + text(X(NEED), y + TITLE_DY, FLAG[0], "flag", FLAG[1], ' text-anchor="middle"')
              + text(X(LOW), y_num, str(LOW), "num", None, ' text-anchor="middle"')
              + text(X(NEED), y_num, str(NEED), "num", None, ' text-anchor="middle"'))
    for j, (a, b, tr, en) in enumerate(BANDS):
        labels += text((X(a) + X(b)) / 2, y_name, tr, f"bn b{j}", en, ' text-anchor="middle"')
    o.append(f'<g class="fade" style="{d_(dl + 2.0)}">{labels}</g>')
    full = X(STEP * len(CASES)) - x0
    bar = f'x="{f(x0)}" y="{f(y)}" width="{f(full)}" height="{f(BAR_H)}"'
    o.append(dyn(f'<g class="fl"><rect class="f0" {bar}/><rect class="f1" {bar}/></g>'))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def keyframes():
    n = len(CASES)
    # dolgu: her kesit yanınca bir adım büyür
    rows = [f"0%,{p(T_CASE[0] + GROW_DT)}%{{transform:scaleX(0);animation-timing-function:{EASE}}}"]
    for k in range(n):
        done = T_CASE[k] + GROW_DT + GROW
        if k < n - 1:
            rows.append(f"{p(done)}%,{p(T_CASE[k + 1] + GROW_DT)}%{{transform:scaleX({pc((k + 1) / n)});animation-timing-function:{EASE}}}")
        else:
            rows.append(f"{p(done)}%,{R0}%{{transform:none}}")
    rows.append(f"{R1}%,100%{{transform:scaleX(0)}}")
    out = [kf("fl", *rows)]
    t_low, t_need = cross(LOW), cross(NEED)
    # eşik aşılınca dolgu vurgu rengine döner
    out.append(kf("f1", f"0%,{p(t_need)}%{{opacity:0}}", f"{p(t_need + TURN)}%,{R0}%{{opacity:1}}", f"{R1}%,100%{{opacity:0}}"))
    # bant adları: dolgunun ucu hangi banttaysa o koyulaşır; "perde gerekli" vurgu renginde kalır
    off, on, hot = "{fill:var(--ink3)}", "{fill:var(--ink)}", "{fill:var(--hot)}"
    t0 = T_CASE[0] + GROW_DT
    out.append(kf("b0", f"0%,{p(t0)}%{off}", f"{p(t0 + TURN)}%,{p(t_low)}%{on}", f"{p(t_low + TURN)}%,100%{off}"))
    out.append(kf("b1", f"0%,{p(t_low)}%{off}", f"{p(t_low + TURN)}%,{p(t_need)}%{on}", f"{p(t_need + TURN)}%,100%{off}"))
    out.append(kf("b2", f"0%,{p(t_need)}%{off}", f"{p(t_need + TURN)}%,{p(T_DIP0)}%{hot}", f"{p(T_DIP1)}%,100%{off}"))
    # kesit adları: kesit yanınca koyulaşır
    for i in range(n):
        a = T_CASE[i] + HIT_DT
        out.append(kf(f"c{i}", f"0%,{p(a)}%{off}", f"{p(a + HIT_F)}%,{p(T_DIP0)}%{{fill:var(--ink2)}}", f"{p(T_DIP1)}%,100%{off}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    n = len(CASES)
    place = "".join(f".{NS} .s{i}{{transform:translate({pc(PX[i] - X_CUT)}px,{pc(OY)}px)}}" for i in range(n))
    place_m = "".join(f".{NS} .s{i}{{transform:translate({pc(MOB_COL[i % 2] - X_CUT)}px,{pc(OY + MOB_ROW * (i // 2))}px)}}" for i in range(n))
    caps = "".join(f".{NS} .c{i}{{animation:{NS}-c{i} {loop}}}" for i in range(n))
    bands = "".join(f".{NS} .b{j}{{animation:{NS}-b{j} {loop}}}" for j in range(len(BANDS)))

    def fonts(i):
        return "".join(f".{NS} .{c}{{font-size:{pc(v[i])}px}}" for c, v in FONT.items())

    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
{place}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-width:1.1;stroke-linecap:round}}
.{NS} .per{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink);stroke-width:1.7}}
.{NS} .eye{{fill:var(--ink2)}}
.{NS} .sun{{fill:var(--paper);stroke:var(--hot);stroke-width:2.2}}
.{NS} .sunr{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .ray{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .glr{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round}}
.{NS} .dot{{fill:var(--hot)}}
.{NS} .lit{{fill:none;stroke:var(--hot);stroke-width:3;stroke-linecap:round}}
.{NS} .trk{{fill:var(--ink);fill-opacity:.07}}
.{NS} .tk{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .fl{{transform-box:fill-box;transform-origin:0 50%;animation:{NS}-fl {loop}}}
.{NS} .f0{{fill:var(--ink2)}}
.{NS} .f1{{fill:var(--hot);animation:{NS}-f1 {loop}}}
{fonts(0)}
.{NS} .cap,.{NS} .st,.{NS} .num{{fill:var(--ink2)}}
.{NS} .flag,.{NS} .bn{{fill:var(--ink3)}}
.{NS} .b{len(BANDS) - 1}{{fill:var(--hot)}}
{caps}{bands}
.{NS} .narrow{{display:none}}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
@media (min-width:769px) and (max-width:1100px){{{fonts(1)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}{place_m}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}.{NS} .gls{{stroke-width:1.6}}.{NS} .per,.{NS} .head{{stroke-width:2.2}}.{NS} .sun{{stroke-width:2.8}}.{NS} .sunr,.{NS} .ray,.{NS} .glr{{stroke-width:2.1}}.{NS} .lit{{stroke-width:3.6}}.{NS} .tk{{stroke-width:1.8}}{fonts(2)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = []
    for i, case in enumerate(CASES):
        body += mini(i, case, 0.15 * i)
    body += scale("wide", 0.0) + scale("narrow", 0.0)
    defs = (f'<defs><clipPath id="{NS}-cut"><rect x="{f(X_CUT)}" y="{f(Y_TOP)}" width="{f(MINI_W)}" '
            f'height="{f(Y_FLOOR + SLAB_F + 2 - Y_TOP)}"/></clipPath></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


def seg_dist(px, py, a, b):
    """Noktanın doğru parçasına uzaklığı."""
    (ax, ay), (bx, by) = a, b
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def check():
    ex, ey = EYE
    dx0, dx1, dy = DESK
    n = len(CASES)
    eye, body, desk, screen = CASES
    # küçük kesit: oturan çalışan ve güneş görünen aralığın içinde; perde kasası ve cephe başlıktaki yerinde
    assert X_CUT + 20 < BACK_X and X_SUN + SUN_EXT + 4 < X_END and X_SUN - SUN_RAD > X_HEAD + 20
    assert mx(dx1) - 4 > X_CUT + 6 and mx(BACK_X) < X_BLIND - 20                      # aynalı düzen de içeride, perdeye değmez
    suns = [sun_of(c) for c in CASES]
    for c, (sx, sy) in zip(CASES, suns):
        # ışın camdan geçer: perde kasasının ve cephe başlığının altından, döşemenin üstünden
        for x in (X_BLIND - CASS_W / 2, X_BLIND + CASS_W / 2, X_GLASS, X_HEAD):
            assert Y_CASS + 8 < ray_y(c, x) < Y_FLOOR - 20, (c["key"], x)
        assert 0 < c["angle"] < 90                                                    # profil açısı: ufuk ile düşey arası
        assert Y_TOP + 4 < sy - SUN_EXT and sy + SUN_EXT < Y_FLOOR, c["key"]          # simge çerçevenin içinde
        assert c["hit"][0] < X_BLIND - 20                                             # vardığı yer odanın içinde
    assert all(abs(a[1] - b[1]) > 14 for i, a in enumerate(suns) for b in suns[i + 1:])   # dört güneş dört ayrı yükseklikte
    # 1 göz: ışın göze varır, masanın üstünden geçer (başlıktaki 09:00 açısı)
    assert eye["hit"] == EYE and eye["angle"] == hdr.A0 and ray_y(eye, dx1) < dy - 20
    # 2 kişi: ışın üst kola varır; göze ve başa değmez, masanın ve ön kolun üstünden geçer
    assert seg_dist(*body["hit"], *ARM) < 1e-6
    assert seg_dist(HEAD[0], HEAD[1], body["hit"], sun_of(body)) > HEAD[2] + 6 and ray_y(body, ex) > ey + 12
    assert all(ray_y(body, x) < dy - 20 for x in (HAND_X, dx0, dx1))
    # 3 masa: ışın masanın üstüne, elin ilerisine düşer; yanan parça masadan taşmaz
    assert desk["hit"][1] == dy and HAND_X + 8 < desk["hit"][0] - LIT_W / 2 and desk["hit"][0] + LIT_W / 2 < dx1 - 4
    # 4 ekran: düzen aynalı; ekran masada, yüzü oturana ve cama bakar; ışın başın üstünden geçip ekranın yüzüne varır
    assert screen.get("flip") and not any(c.get("flip") for c in (eye, body, desk))
    eye_m, head_m = mx(ex), mx(HEAD[0])
    assert mx(dx1) + 8 < SCR_X - SCR_T and SCR_X + 30 < mx(HAND_X)                    # ekran masanın üstünde, elin ilerisinde
    assert SCR_X < eye_m < X_BLIND and 0.5 <= (eye_m - SCR_X) / M <= 1.0              # ekran gözün önünde, bakış uzaklığında
    assert SCR_Y0 < ey < SCR_Y1 + 4 and 0.3 <= SCR_H / M <= 0.45 and SCR_Y1 < dy - 4   # göz ekranın hizasında
    assert screen["hit"][0] == SCR_X and SCR_Y0 + 4 < screen["hit"][1] < SCR_Y1 - 4
    assert ray_y(screen, head_m) < HEAD[1] - HEAD[2] - 10                             # ışın başın üstünden geçer
    assert all(ray_y(screen, x) < dy - 20 for x in (mx(dx0), mx(HAND_X)))
    # ölçek: sayfadaki eşikler; doğrusal; dolgu dört eşit adım
    assert (LOW, NEED, SHARE) == (40, 117, 5)
    # sayfadaki mesai 09:00-18:00 (9 saat); haftada 5 gün, 52 hafta kabulüyle yılın %5'i tam 117 saat eder
    assert abs(9 * 5 * 52 * SHARE / 100 - NEED) < 1e-9
    assert [b[:2] for b in BANDS] == [(0, LOW), (LOW, NEED), (NEED, AX_MAX)]
    assert STEP < LOW < 2 * STEP and 3 * STEP < NEED < 4 * STEP <= AX_MAX - 8         # bir koşul düşük, üçü sınırda, dördü eşiğin üstünde
    assert LOW - STEP >= 3 and NEED - 3 * STEP >= 6 and 4 * STEP - NEED >= 20         # dolgunun ucu çentiğe yapışmaz
    for L in SC.values():
        X = lambda v: L["x"] + L["w"] * v / AX_MAX                                     # noqa: E731
        assert abs((X(LOW) - X(0)) / (X(NEED) - X(0)) - LOW / NEED) < 1e-9
    # yazılar: 40, 117 ve %5 dışında sayı yok
    strings = [s for c in CASES for s in (c["tr"], c["en"])] + list(TITLE) + list(FLAG) + [s for b in BANDS for s in b[2:]]
    assert sorted(set(re.findall(r"\d+", " ".join(strings + [str(LOW), str(NEED)])))) == ["117", "40", "5"]
    assert f"%{SHARE}" in FLAG[0] and f"{SHARE}%" in FLAG[1]
    # zaman: kesitler sırayla yanar, dolgu her birinden sonra büyür; eşikler doğru adımda aşılır
    assert all(b - a >= GROW_DT + GROW + 0.15 for a, b in zip(T_CASE, T_CASE[1:]))
    assert RAY_DT + RAY_F <= HIT_DT <= GROW_DT
    assert T_CASE[1] + GROW_DT < cross(LOW) < T_CASE[1] + GROW_DT + GROW
    assert T_CASE[3] + GROW_DT < cross(NEED) < T_CASE[3] + GROW_DT + GROW
    assert T_CASE[-1] + GROW_DT + GROW < T_DIP0 - 2.5 and T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T
    # yerleşim, geniş ve orta ekran: dört kesit yan yana, aralarında boşluk; adlar birbirine değmez
    assert PX[0] >= 40 and PX[-1] + MINI_W <= W - 40 + 1e-6 and all(b - a >= MINI_W + 20 for a, b in zip(PX, PX[1:]))
    assert Y_TOP + OY >= 10
    for i in (0, 1):
        widths = [max(text_w(c["tr"], FONT["cap"][i]), text_w(c["en"], FONT["cap"][i])) for c in CASES]
        assert all((widths[k] + widths[k + 1]) / 2 + 14 < PX[k + 1] - PX[k] for k in range(n - 1)), i
        check_scale("wide", i)
    L = SC["wide"]
    assert L["x"] == PX[0] and abs(L["x"] + L["w"] - (PX[-1] + MINI_W)) < 1e-6         # ölçek, kesitlerin altında aynı genişlikte
    assert Y_CAP + OY + 8 < L["y"] + TITLE_DY - FONT["st"][1] + 2                      # ölçeğin başlığı kesit adlarına değmez
    assert L["y"] + BAR_H + AXIS_DY + NUM_DY + 6 <= H - 8
    # dar ekran (2 kat): kesitler ikişer ikişer 600 birime sığar; ölçek altta
    assert MOB_COL[0] >= 24 and MOB_COL[1] + MINI_W <= 600 - 24 and MOB_COL[1] - MOB_COL[0] >= MINI_W + 20
    widths = [max(text_w(c["tr"], FONT["cap"][2]), text_w(c["en"], FONT["cap"][2])) for c in CASES]
    assert all(MOB_COL[k % 2] + MINI_W / 2 - widths[k] / 2 >= 8 and MOB_COL[k % 2] + MINI_W / 2 + widths[k] / 2 <= 592 for k in range(n))
    assert all((widths[k] + widths[k + 1]) / 2 + 14 < MOB_COL[1] - MOB_COL[0] for k in (0, 2))
    assert Y_CAP + OY + 8 < Y_TOP + OY + MOB_ROW                                       # alt sıra, üst sıranın adına değmez
    L = SC["narrow"]
    assert L["x"] == MOB_COL[0] and L["x"] + L["w"] == MOB_COL[1] + MINI_W
    assert Y_CAP + OY + MOB_ROW + 8 < L["y"] + TITLE_DY - FONT["st"][2] + 2
    check_scale("narrow", 2)
    end = L["y"] + BAR_H + AXIS_DY + NUM_DY + NAME_DY + 6
    assert end + 10 <= MOB_H / 2 <= end + 30                                           # çerçeve ölçeğin hemen altında biter


def check_scale(kind, i):
    """Ölçekteki yazılar sığar: bant adları bandının içinde, sayılara ve birbirine değmez."""
    L = SC[kind]
    x0, w = L["x"], L["w"]

    def X(v):
        return x0 + w * v / AX_MAX

    fn = {c: v[i] for c, v in FONT.items()}
    num_w = {v: text_w(str(v), fn["num"]) for v in (LOW, NEED)}
    for a, b, tr, en in BANDS:
        room = X(b) - X(a)
        if L["rows"] == 1:                               # adlar sayılarla aynı satırda: çentikteki sayının yarısı düşülür
            room -= sum(num_w[v] / 2 + 6 for v in (a, b) if v in num_w)
        assert max(text_w(tr, fn["bn"]), text_w(en, fn["bn"])) <= room, (kind, i, tr)
    # başlık solda, "%5" notu 117 çentiğinin üstünde ortalı: birbirine değmez, ölçekten taşmaz
    title_w = max(text_w(s, fn["st"]) for s in TITLE)
    flag_w = max(text_w(s, fn["flag"]) for s in FLAG)
    assert x0 + title_w + 16 < X(NEED) - flag_w / 2 and X(NEED) + flag_w / 2 <= x0 + w, (kind, i)
    assert AXIS_DY + NUM_DY >= fn["num"] + 8 and NAME_DY >= fn["bn"] + 4


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-hours.svg"), build())
    print("  ".join(f"{c['key']} {c['angle']:.0f} derece" for c in CASES),
          f" 40: {cross(LOW):.2f} sn  117: {cross(NEED):.2f} sn  oran 1200/{H}, dar 1200/{MOB_H}")
