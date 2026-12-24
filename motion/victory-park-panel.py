# -*- coding: utf-8 -*-
"""Victory Park sayfa içi animasyonu: bir panelin künyesi.

Sayfadaki cümle: imalat çizimi "panelin kesim boyutlarını, kenar profillerini,
montaj yönünü ve konum kodunu" içerir. Animasyon bu dört bilgiyi sayfadaki panel
detay paftasından (VTP-TAS-432) alıp tek panelin üstünde sırayla gösterir:

  1. kesim boyutu   L1 x L2 (ön görünüş), kalınlık 30 (B-B kesiti)
  2. kenar profili  DT-1 detayı: dış yüzden 16, kanal 4, iç yüze 10; kanal derinliği 12
  3. montaj yönü    kesitteki OUT / IN okları
  4. konum kodu     paftadaki tablonun ilk satırı

Paftadaki tablodan (Марка, L1, L2, Кол-во) yalnız o an çizilen panelin satırı
görünür: kod, L1 x L2, adet. Sonra aynı şablon tablonun öbür satırlarına geçer:
panel o satırın ölçüsüne göre biçim değiştirir; satırdaki kod, ölçü ve adet
değişir, kenar profili ve montaj yönü aynı kalır. Satırın altındaki yedi çentik
tablonun yedi satırıdır (yedi kod, toplam 100 adet).

Çizimde ölçü çizgileri harf taşır (L1, L2); sayılar satırdadır. Bütün sayılar o
paftadandır. Hareketsiz hâlde tablonun ilk satırı (751 x 420) görünür.

İki yerleşim aynı dosyadadır ve aynı zaman çizelgesini kullanır:
  .wide    geniş ekran; panel 1 mm = 0,5 birim, büyüteçte ölçüler (1 mm = 4 birim)
  .narrow  dar ekran; daha az yazı: büyüteçte ölçü yok, satır iki sıra

Kullanım:  python motion/victory-park-panel.py     -> motion/victory-park-panel.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

kit.seed(7437)
NS = "mvpp"

# ------------------------------------------------------------------ veri (pafta VTP-TAS-432)
PREFIX = "КЗ-П 2~П 6/"                               # kodun ortak başı (Kiril harfleriyle, paftadaki gibi)
ROWS = [                                             # kodun sonu, L1, L2, adet
    ("1.74", 751, 420, 5),
    ("1.75", 750, 420, 45),
    ("1.76a", 798, 340, 5),
    ("1.76", 798, 310, 10),
    ("1.77", 798, 255, 15),
    ("1.78", 798, 200, 15),
    ("1.77b", 798, 230, 5),
]
N = len(ROWS)
THICK = 30                                           # panel kalınlığı (mm)
SLOT = (16, 4, 10, 12)                               # DT-1: dış yüzden, kanal, iç yüze, derinlik (mm)

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
NW, NH = 600, 516                                    # dar ekran: kök iki kat büyür, çizim alanı 600 x 516 birim
H_M = NH * 2                                         # dar ekranda çerçeve 1200 / 1032
CH = 0.62                                            # eş aralıklı yazıda bir harfin eni (em); sığma denetimleri için cömert


class Lay:
    """Bir yerleşim. Aynı çizim iki ölçüyle iki kez üretilir: geniş (w) ve dar (n)."""

    def __init__(self, name, key, area, s, origin, sec_y, dim, lens, nums, band, two, fonts, fmax, drop, mid):
        self.name, self.key, self.area = name, key, area
        self.S = s                                   # mm -> birim
        self.OX, self.OY = origin                    # ön görünüşte panelin sol üst köşesi
        self.SEC_Y = sec_y                           # B-B kesit şeridinin üstü
        self.DIM = dim                               # ölçü çizgisinin panelden uzaklığı
        self.lens = lens                             # büyüteç: merkez x, y, yarıçap, mm -> birim
        self.nums = nums                             # büyüteçte ölçü sayıları yazılır mı
        self.band = band                             # satır bandı: x, y, en, boy
        self.two = two                               # satır iki sıra mı (dar ekran)
        self.fonts = fonts                           # sınıf -> yazı boyu (birim)
        self.fmax = fmax                             # küçük yazıların o yerleşimde alabileceği en büyük boy
        self.drop, self.mid = drop, mid              # ölçü harfinin çizgiden uzaklığı, yazının yarı yüksekliği

    def m(self, c):
        """Satırdan satıra biçim değiştiren parçaların iz sınıfı (wA, nA ...)."""
        return f"{self.key}{c}"

    def size(self, k):
        return ROWS[k][1] * self.S, ROWS[k][2] * self.S

    def cells(self):
        """Satırdaki üç hücre: kod, L1 x L2, adet -> (x, y); adet sağa dayalıdır."""
        bx, by, bw, _bh = self.band
        if self.two:                                 # kod üstte, ölçü ve adet altta
            return (bx + 16, by + 36), (bx + 16, by + 72), (bx + bw - 16, by + 72)
        y = by + 31
        return (bx + 20, y), (bx + 276, y), (bx + bw - 20, y)

    def ticks(self):
        """Yedi çentik: ilkinin solu, üstü, eni, adımı."""
        bx, by, _bw, bh = self.band
        return bx + (16 if self.two else 20), by + bh + 10, 20, 26


WIDE = Lay("wide", "w", (W, H), 0.5, (70, 126), 60, 18, (780, 116, 92, 4.0), True, (560, 288, 600, 46), False,
           {"cp": 14.5, "nb": 14.5, "io": 14.5, "zn": 14.5, "cd": 22, "rv": 22, "rc": 22}, 20.5, 20, 5)
NARROW = Lay("narrow", "n", (NW, NH), 0.46, (44, 126), 62, 16, (504, 86, 68, 3.0), False, (24, 401, 552, 86), True,
             {"cp": 19, "nb": 19, "io": 19, "cd": 28, "rv": 24, "rc": 24}, 19, 22, 6.5)
LAYS = (WIDE, NARROW)
# geniş yerleşimde yazılar ekran daraldıkça büyür (11 px'in altına inmesin): 901-1100 px ve 769-900 px
TIERS = ((901, 1100, 17.5, 23), (769, 900, 20.5, 24))    # en az, en çok, küçük yazı, satır yazısı

# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.0
T_C = (0.6, 1.8, 3.0, 4.2)                           # dört bilginin belirdiği anlar
STEP = 1.1                                           # tablonun bir satırında kalınan süre
T_ROW = [0.0] + [6.0 + STEP * k for k in range(N - 1)]   # tablonun k. satırına geçiş
D_ROW = 0.5
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.4, 13.8, 13.9, 14.1, 14.5
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def drawn(cls, d, t, dur=0.5):
    return f'<path class="{cls} {M.cls("draw", t, dur)}" pathLength="1" d="{d}"/>'


def shown(t, body, dur=0.3):
    return f'<g class="{M.cls("show", t, dur)}">{body}</g>'


def swap(k, t_first, body):
    """k. satırın yazısı: sırası gelince belirir, bir sonraki satıra geçilince kaybolur.

    Hareketsiz hâlde ilk satır görünür: ilk satırın "kaybol" sınıfı görünmez tabanı (h0)
    almaz, son satır ise yalnız hareket sırasında görünür.
    """
    if k == 0:
        return f'<g class="{M.cls("hide", T_ROW[1], 0.2).split()[0]}">{shown(t_first, body)}</g>'
    if k == N - 1:
        return f'<g class="{M.cls("show", T_ROW[k] + 0.1, 0.3)} h0">{body}</g>'
    return f'<g class="{M.cls("hide", T_ROW[k + 1], 0.2)}">{shown(T_ROW[k] + 0.1, body)}</g>'


# ------------------------------------------------------------------ çizim: bir yerleşim
def draw(L):
    m, S, OX, OY, SEC_Y, DIM = L.m, L.S, L.OX, L.OY, L.SEC_Y, L.DIM
    W0, H0 = L.size(0)                               # çizimin temel hali: tablonun ilk satırı
    TH = THICK * S
    x1, y1 = OX + W0, OY + H0
    o = [f'<g class="{L.name}">']

    # --- şablon: ön görünüş (yüz, dört kenar, kanal izleri) ve B-B kesiti
    ins = SLOT[3] * S                                # kanalların ön görünüşteki izi: kenardan derinlik kadar içeride
    front = (f'<rect class="face {m("K")}" x="{OX}" y="{OY}" width="{f(W0)}" height="{f(H0)}"/>'
             f'<g class="{m("I")}"><path class="ink" d="{seg(OX, OY, x1, OY, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(OY + ins)}H{f(x1 - ins)}"/></g>'
             f'<g class="{m("J")}"><path class="ink" d="{seg(OX, OY, OX, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(OY + ins)}V{f(y1 - ins)}"/></g>'
             f'<g class="{m("E")}"><path class="ink" d="{seg(x1, OY, x1, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(x1 - ins)} {f(OY + ins)}V{f(y1 - ins)}"/></g>'
             f'<g class="{m("C")}"><path class="ink" d="{seg(OX, y1, x1, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(y1 - ins)}H{f(x1 - ins)}"/></g>')
    a, b, _c, depth = (v * S for v in SLOT)
    notch = lambda x, d: f"M{f(x)} {f(SEC_Y + a)}h{f(d)}v{f(b)}h{f(-d)}"      # noqa: E731
    sec = (f'<g class="{m("I")}"><rect class="stone" x="{OX}" y="{SEC_Y}" width="{f(W0)}" height="{f(TH)}"/>'
           f'<path class="ink" d="M{OX} {SEC_Y}H{f(x1)}M{OX} {f(SEC_Y + TH)}H{f(x1)}"/></g>'
           f'<path class="ink" d="M{OX} {SEC_Y}v{f(TH)}"/><path class="cut" d="{notch(OX, depth)}"/>'
           f'<g class="{m("F")}"><path class="ink" d="M{f(x1)} {SEC_Y}v{f(TH)}"/><path class="cut" d="{notch(x1, -depth)}"/></g>')
    o.append(f'<g class="fade" style="--d:.1s">{dyn(front, sec)}</g>')

    # --- satır: bant ve yedi çentik kalıcıdır; etkin çentik satırla birlikte kayar
    bx, by, bw, bh = L.band
    (c1x, c1y), (c2x, c2y), (c3x, c3y) = L.cells()
    tx, ty, tw, ts = L.ticks()
    marks = "".join(f'<rect class="tk" x="{tx + k * ts}" y="{ty}" width="{tw}" height="4" rx="1"/>' for k in range(N))
    o.append(f'<g class="fade" style="--d:.3s"><rect class="hw" x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="3"/>'
             f'<rect class="hb" x="{bx}" y="{by}" width="4" height="{bh}"/>{marks}'
             + dyn(f'<rect class="tk on {m("T")}" x="{tx}" y="{ty}" width="{tw}" height="4" rx="1"/>') + "</g>")

    # --- 1. kesim boyutu: L1 altta, L2 sağda, kalınlık kesitte; satırda L1 x L2
    t = T_C[0]
    yd, xd = y1 + DIM, x1 + DIM
    parts = [f'<g class="{m("C")}">{drawn("dm", f"M{OX} {f(yd)}H{f(x1)}", t)}</g>',
             f'<g class="{m("A")}">{drawn("dm", f"M{OX} {f(yd - 5)}v10", t)}'
             + shown(t + 0.3, text(OX, yd + L.drop, "kesim boyutu", "cp", "cut size")) + "</g>",
             f'<g class="{m("B")}">{drawn("dm", f"M{f(x1)} {f(yd - 5)}v10", t + 0.3)}{drawn("dm", f"M{f(xd - 5)} {f(y1)}h10", t + 0.5)}</g>',
             f'<g class="{m("E")}">{drawn("dm", f"M{f(xd)} {OY}V{f(y1)}", t + 0.2)}</g>',
             f'<g class="{m("F")}">{drawn("dm", f"M{f(xd - 5)} {OY}h10", t + 0.2)}</g>',
             f'<g class="{m("D")}">' + shown(t + 0.4, text(OX + W0 / 2, yd + L.drop, "L1", "nb", None, ' text-anchor="middle"')) + "</g>",
             f'<g class="{m("H")}">' + shown(t + 0.6, text(xd + 9, OY + H0 / 2 + L.mid, "L2", "nb")) + "</g>",
             drawn("dm", f"M{OX - 7} {SEC_Y}v{f(TH)}M{OX - 10} {SEC_Y}h6M{OX - 10} {f(SEC_Y + TH)}h6", t + 0.6, 0.3),
             shown(t + 0.7, text(OX - 14, SEC_Y + TH / 2 + L.mid, str(THICK), "nb", None, ' text-anchor="end"'))]
    for k, (_code, l1, l2, _n) in enumerate(ROWS):
        parts.append(swap(k, t + 0.5, text(c2x, c2y, f"{l1} × {l2} mm", "rv")))

    # --- 2. kenar profili: kesitin ucu büyüteçte (DT-1)
    t = T_C[1]
    ZX, ZY, ZR, ZS = L.lens
    zh = THICK * ZS                                  # taşın büyüteçteki kalınlığı
    zt = ZY - zh / 2 - (10 if L.nums else 0)         # ölçülü büyüteçte altta derinlik ölçüsüne yer kalır
    ze = ZX + (22 if L.nums else 14)                 # taşın uç yüzü
    za, zb, zc, zd = (v * ZS for v in SLOT)
    stone = f"M{ZX - ZR - 6} {f(zt)}H{ze}V{f(zt + za)}H{f(ze - zd)}V{f(zt + za + zb)}H{ze}V{f(zt + zh)}H{ZX - ZR - 6}"
    zoom = (f'<circle class="lens" cx="{ZX}" cy="{ZY}" r="{ZR}"/>'
            f'<g clip-path="url(#{NS}-z{L.key})"><path class="stone" d="{stone}Z"/><path class="ink" d="{stone}"/></g>')
    if L.nums:
        brace = "".join(f"M{ze + 3} {f(y)}h7" for y in (zt, zt + za, zt + za + zb, zt + zh)) + f"M{ze + 6.5} {f(zt)}V{f(zt + zh)}"
        deep = f"M{f(ze - zd)} {f(zt + zh + 10)}H{ze}M{f(ze - zd)} {f(zt + zh + 6)}v8M{ze} {f(zt + zh + 6)}v8"
        zoom += (f'<path class="dm" d="{brace}{deep}"/>'
                 + text(ze + 15, zt + za / 2 + L.mid, str(SLOT[0]), "zn") + text(ze + 15, zt + za + zb / 2 + L.mid, str(SLOT[1]), "zn")
                 + text(ze + 15, zt + za + zb + zc / 2 + L.mid, str(SLOT[2]), "zn")
                 + text(ze - zd / 2, zt + zh + 31, str(SLOT[3]), "zn", None, ' text-anchor="middle"'))
    zoom += f'<circle class="ring" cx="{ZX}" cy="{ZY}" r="{ZR}"/>'
    ym = SEC_Y + TH / 2
    edge = ZX - math.sqrt(ZR ** 2 - (ZY - ym) ** 2)  # kılavuz çizgisi büyütecin kenarında biter; uzarsa büyütecin altında kalır
    parts.append(f'<g class="{m("F")}"><path class="lead {M.cls("show", t + 0.2, 0.3)}" d="M{f(x1 + 4)} {f(ym)}H{f(edge)}"/></g>')
    parts.append(f'<g class="{M.cls("pop", t, 0.4)}">{zoom}</g>')
    if L.nums:
        parts.append(shown(t + 0.4, text(ZX + ZR + 16, ZY - 44, "kenar profili", "cp", "edge profile")))
    else:
        parts.append(shown(t + 0.4, text(ZX - ZR - 8, SEC_Y + TH + 23, "kenar profili", "cp", "edge profile", ' text-anchor="end"')))

    # --- 3. montaj yönü: kesitin dış ve iç yüzü
    t = T_C[2]
    ax = OX + 32
    al = 22
    arrow = lambda y0, y1_: f"M{ax} {f(y0)}V{f(y1_)}m-4.5 {-6 if y1_ > y0 else 6}l4.5 {6 if y1_ > y0 else -6}l4.5 {-6 if y1_ > y0 else 6}"      # noqa: E731
    parts.append(drawn("arw", arrow(SEC_Y - 4 - al, SEC_Y - 4), t, 0.4) + drawn("arw", arrow(SEC_Y + TH + 4 + al, SEC_Y + TH + 4), t + 0.2, 0.4))
    cap_x = ax + 11 + 3 * L.fmax * CH + 12           # "OUT" en büyük boyunda da açıklamaya değmez
    parts.append(shown(t + 0.3, text(ax + 11, SEC_Y - 11, "OUT", "io") + text(ax + 11, SEC_Y + TH + 23, "IN", "io")
                       + text(cap_x, SEC_Y - 11, "montaj yönü", "cp", "assembly orientation")))

    # --- 4. konum kodu: satırın başında; adet satırı tamamlar
    t = T_C[3]
    parts.append(shown(t, text(c1x, by - 10, "konum kodu", "cp", "position code")))
    for k, (code, _l1, _l2, n) in enumerate(ROWS):
        parts.append(swap(k, t + 0.1, text(c1x, c1y, PREFIX + code, "cd")))
        parts.append(swap(k, t + 0.3, text(c3x, c3y, f"{n} adet", "rc", f"{n} pcs", ' text-anchor="end"')))
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def track(name, fmt):
    """Tablonun satırlarına sırayla geçen dönüşüm: fmt(k) k. satırdaki transform'u verir.

    Hareketsiz hâl ilk satırdır.
    """
    loop = "var(--T) linear var(--d0) infinite backwards"
    rows = [f"0%,{p(T_ROW[1])}%{{transform:{fmt(0)};animation-timing-function:{EASE}}}"]
    for k in range(1, N):
        hold = p(T_ROW[k + 1]) if k + 1 < N else R0
        ease = f";animation-timing-function:{EASE}" if k + 1 < N else ""
        rows.append(f"{p(T_ROW[k] + D_ROW)}%,{hold}%{{transform:{fmt(k)}{ease}}}")
    rows.append(f"{R1}%,100%{{transform:{fmt(0)}}}")
    return kf(name, *rows) + f".{NS} .{name}{{transform:{fmt(0)};animation:{NS}-{name} {loop}}}"


def tracks(L):
    m = L.m
    W0, H0 = L.size(0)

    def d(k):
        w, h = L.size(k)
        return w - W0, h - H0, w / W0, h / H0

    out = [
        track(m("A"), lambda k: f"translateY({pc(d(k)[1])}px)"),
        track(m("B"), lambda k: f"translate({pc(d(k)[0])}px,{pc(d(k)[1])}px)"),
        track(m("C"), lambda k: f"translateY({pc(d(k)[1])}px) scaleX({pc(d(k)[2])})"),
        track(m("D"), lambda k: f"translate({pc(d(k)[0] / 2)}px,{pc(d(k)[1])}px)"),
        track(m("E"), lambda k: f"translateX({pc(d(k)[0])}px) scaleY({pc(d(k)[3])})"),
        track(m("F"), lambda k: f"translateX({pc(d(k)[0])}px)"),
        track(m("H"), lambda k: f"translate({pc(d(k)[0])}px,{pc(d(k)[1] / 2)}px)"),
        track(m("I"), lambda k: f"scaleX({pc(d(k)[2])})"),
        track(m("J"), lambda k: f"scaleY({pc(d(k)[3])})"),
        track(m("K"), lambda k: f"scale({pc(d(k)[2])},{pc(d(k)[3])})"),
        track(m("T"), lambda k: f"translateX({k * L.ticks()[3]}px)"),
    ]
    origin = ",".join(f".{NS} .{m(c)}" for c in "ABCDEFHIJK") + f"{{transform-origin:{L.OX}px {L.OY}px}}"
    return origin + "\n" + "\n".join(out)


def fonts(sizes):
    return "".join(f".{NS} .{cls}{{font-size:{pc(size)}px}}" for cls, size in sizes.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    tiers = "\n".join(
        f"@media (min-width:{lo}px) and (max-width:{hi}px){{"
        + fonts({"cp": small, "nb": small, "io": small, "zn": small, "cd": row, "rv": row, "rc": row}) + "}"
        for lo, hi, small, row in TIERS)
    phone = (f".{NS} .root{{transform:scale(2)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}"
             f".{NS} .dm{{stroke-width:1.5}}.{NS} .arw{{stroke-width:2.1}}.{NS} .ring{{stroke-width:1.6}}.{NS} .lead{{stroke-width:1.3}}"
             + kit.phone_fonts(NS, NARROW.fonts, W, 2))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .narrow{{display:none}}
.{NS} .face{{fill:var(--hot);fill-opacity:.1}}
.{NS} .slot{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:5 4;vector-effect:non-scaling-stroke}}
.{NS} .stone{{fill:var(--ink);fill-opacity:.1}}
.{NS} .cut{{fill:var(--paper);stroke:var(--ink);stroke-width:1;stroke-linejoin:round}}
.{NS} .dm{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .arw{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .lead{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 4;stroke-linecap:round}}
.{NS} .lens{{fill:var(--paper)}}
.{NS} .ring{{fill:none;stroke:var(--ink2);stroke-width:1.3}}
.{NS} .hw{{fill:var(--hot);fill-opacity:.12}}
.{NS} .hb{{fill:var(--hot)}}
.{NS} .tk{{fill:var(--ink3);fill-opacity:.35}}
.{NS} .tk.on{{fill:var(--hot);fill-opacity:1}}
.{NS} .cp{{fill:var(--ink3)}}
.{NS} .nb{{font-weight:600;fill:var(--ink)}}
.{NS} .zn{{fill:var(--ink)}}
.{NS} .io{{font-weight:600;fill:var(--hot)}}
.{NS} .cd{{font-weight:600;fill:var(--hot)}}
.{NS} .rv{{font-weight:600;fill:var(--ink)}}
.{NS} .rc{{fill:var(--ink2)}}
{fonts(WIDE.fonts)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{tracks(WIDE)}
{tracks(NARROW)}
{M.css()}
{tiers}
@media (max-width:768px){{{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = draw(WIDE) + draw(NARROW)
    clips = "".join(f'<clipPath id="{NS}-z{L.key}"><circle cx="{L.lens[0]}" cy="{L.lens[1]}" r="{L.lens[2]}"/></clipPath>' for L in LAYS)
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", f"<defs>{clips}</defs>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert sum(SLOT[:3]) == THICK                                       # 16 + 4 + 10 = 30
    assert N == 7 and sum(r[3] for r in ROWS) == 100                    # paftadaki tablo: yedi kod, 100 adet
    assert (ROWS[0][1], ROWS[0][2]) == (751, 420)                       # hareketsiz hâlde görünen satır: sayfadaki 751 x 420
    wide_px = 0.85 * 1101 / W                                           # geniş yerleşimin en dar olduğu yerde 1 birim kaç px
    assert all(v * wide_px >= 11 for v in WIDE.fonts.values())
    for lo, _hi, small, row in TIERS:
        assert min(small, row) * 0.85 * lo / W >= 11                    # ara genişliklerde de 11 px
        assert small <= WIDE.fmax and row * 16 * CH <= 276 - 20 - 12     # büyüyen yazı yerine sığar
    codes = max(len(PREFIX + r[0]) for r in ROWS)
    dims = max(len(f"{r[1]} × {r[2]} mm") for r in ROWS)
    count = max(len(f"{r[3]} adet") for r in ROWS)
    for L in LAYS:
        aw, ah = L.area
        wmax, hmax = max(r[1] for r in ROWS) * L.S, max(r[2] for r in ROWS) * L.S
        hmin = min(r[2] for r in ROWS) * L.S
        ZX, ZY, ZR, ZS = L.lens
        bx, by, bw, bh = L.band
        fs, TH = L.fmax, THICK * L.S
        row = max(L.fonts["cd"], TIERS[-1][3] if L is WIDE else 0)
        # çizim: kalınlık yazısı solda kesilmez; L2 harfi büyütece ve banda değmez
        assert L.OX - 14 - 2 * fs * CH >= 4
        l2_right = L.OX + wmax + L.DIM + 9 + 2 * fs * CH
        l2_top = L.OY + hmin / 2 + L.mid - 0.75 * fs                  # en kısa panelde harfin üstü
        assert l2_right <= aw - 4 and (l2_right <= ZX - ZR or math.hypot(ZX - l2_right, l2_top - ZY) >= ZR + 8)
        assert l2_right <= bx or L.OY + hmax + L.DIM + L.drop + 6 <= by - 10 - fs
        assert L.OY + hmax + L.DIM + L.drop + 6 <= ah
        # kesit: oklar ve yazılar kareye ve panelin üstüne sığar
        assert L.SEC_Y - 26 - 2 >= 4 and L.SEC_Y + TH + 26 + 4 <= L.OY
        # büyüteç: karede; taş içine sığar; kılavuz çizgisi en uzun kesitte de görünür
        assert ZX + ZR <= aw - 8 and ZY - ZR >= 8 and ZY + ZR <= by - 10 - fs - 6
        off = 22 if L.nums else 14
        assert math.hypot(off, THICK * ZS / 2 + (10 if L.nums else 0)) < ZR
        assert L.OX + wmax + 4 + 12 <= ZX - math.sqrt(ZR ** 2 - (ZY - L.SEC_Y - TH / 2) ** 2)
        # satır: üç hücre birbirine değmez, bant ve çentikler karede
        (c1x, _), (c2x, _), (c3x, _) = L.cells()
        assert bx >= 0 and bx + bw <= aw and by + bh + 14 + 6 <= ah
        if L.two:
            assert c1x + codes * L.fonts["cd"] * CH <= bx + bw - 12
            assert c2x + dims * L.fonts["rv"] * CH + 16 <= c3x - count * L.fonts["rc"] * CH
        else:
            assert c1x + codes * row * CH + 12 <= c2x and c2x + dims * row * CH + 16 <= c3x - count * row * CH
        assert L.ticks()[0] + (N - 1) * L.ticks()[3] + L.ticks()[2] <= bx + bw
    assert NARROW.area == (W / 2, H_M / 2)
    kit.phone_frame(W, H_M)                                             # dar ekranda çerçeve 440 px'i geçmez
    # zaman: dört bilgi sırayla, sonra yedi satır; sonuç okunur, ölü süre kalmaz
    assert all(T_C[i] + 1.0 <= T_C[i + 1] for i in range(3)) and T_C[3] + 1.2 <= T_ROW[1]
    assert all(T_ROW[k] + D_ROW + 0.4 <= T_ROW[k + 1] for k in range(1, N - 1))
    assert 1.2 <= T_DIP0 - (T_ROW[-1] + D_ROW) <= 2.0
    assert T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "victory-park-panel.svg"), build())
