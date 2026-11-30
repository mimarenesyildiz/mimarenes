# -*- coding: utf-8 -*-
"""Victory Park sayfa içi animasyonu: bir panelin künyesi.

Sayfadaki cümle: imalat çizimi "panelin kesim boyutlarını, kenar profillerini,
montaj yönünü ve konum kodunu" içerir. Animasyon bu dört bilgiyi sayfadaki panel
detay paftasından (VTP-TAS-432) alıp tek panelin üstünde sırayla gösterir:

  1. kesim boyutu   L1 x L2 (ön görünüş), kalınlık 30 (B-B kesiti)
  2. kenar profili  DT-1 detayı: dış yüzden 16, kanal 4, iç yüze 10; kanal derinliği 12
  3. montaj yönü    kesitteki OUT / IN okları
  4. konum kodu     paftadaki tablonun ilk satırı

Sonra aynı şablon tablonun öbür satırlarına geçer: panel o satırın L1 x L2
ölçüsüne göre biçim değiştirir, kod ve ölçüler değişir; kenar profili ve
montaj yönü aynı kalır. Tablo paftadaki tablodur (Марка, L1, L2, Кол-во):
yedi kod, toplam 100 adet.

Çizimdeki bütün sayılar o paftadandır. Panel ölçekli çizilir (1 mm = 0,4 birim);
büyüteçteki kenar ayrıca ölçeklidir (1 mm = 2,6 birim).

Kullanım:  python motion/victory-park-panel.py     -> motion/victory-park-panel.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

kit.seed(7437)
NS = "mvpp"

# ------------------------------------------------------------------ veri (pafta VTP-TAS-432)
SHEET = "VTP-TAS-432"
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
PX = (40, 640)                                       # panellerin sol kenarı
S = 0.4                                              # mm -> birim
OX, OY = 60, 160                                     # ön görünüşte panelin sol üst köşesi
SEC_Y = 74                                           # B-B kesit şeridinin üstü
TH = THICK * S
DIM = 18                                             # ölçü çizgisinin panelden uzaklığı
ZX, ZY, ZR, ZS = 440, 86, 64, 2.6                    # büyüteç: merkez, yarıçap, mm -> birim
# tablo
ROW0, ROW_H = 110, 32
COL = (16, 322, 402, 486)                            # kod (sola dayalı), L1, L2, adet (sağa dayalı)
TAB_W = 500

W0, H0 = ROWS[0][1] * S, ROWS[0][2] * S              # çizimin temel hali: ilk satır


def size(k):
    return ROWS[k][1] * S, ROWS[k][2] * S


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.2
T_C = (0.7, 2.0, 3.3, 4.6)                           # dört bilginin belirdiği anlar
T_ROW = [0.0] + [6.0 + 1.0 * k for k in range(N - 1)]   # tablonun k. satırına geçiş
D_ROW = 0.5
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.0, 13.4, 13.5, 13.8, 14.2
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def swap(k, t_first, body):
    """k. satırın yazısı: sırası gelince belirir, bir sonraki satıra geçilince kaybolur."""
    shown = f'<g class="{M.cls("show", t_first if k == 0 else T_ROW[k] + 0.1, 0.3)}">{body}</g>'
    if k == N - 1:
        return shown
    return f'<g class="{M.cls("hide", T_ROW[k + 1], 0.2)}">{shown}</g>'


def drawn(cls, d, t, dur=0.5):
    return f'<path class="{cls} {M.cls("draw", t, dur)}" pathLength="1" d="{d}"/>'


# ------------------------------------------------------------------ sol panel: panel ve dört bilgi
def panel():
    o = ['<g class="p1">']
    x1, y1 = OX + W0, OY + H0
    ins = SLOT[3] * S                                # kanalların ön görünüşteki izi: kenardan derinlik kadar içeride
    # ön görünüş: yüz, dört kenar ve kanal izleri (kesik çizgi)
    edges = (f'<rect class="face mK" x="{OX}" y="{OY}" width="{f(W0)}" height="{f(H0)}"/>'
             f'<g class="mI"><path class="ink" d="{seg(OX, OY, x1, OY, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(OY + ins)}H{f(x1 - ins)}"/></g>'
             f'<g class="mJ"><path class="ink" d="{seg(OX, OY, OX, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(OY + ins)}V{f(y1 - ins)}"/></g>'
             f'<g class="mE"><path class="ink" d="{seg(x1, OY, x1, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(x1 - ins)} {f(OY + ins)}V{f(y1 - ins)}"/></g>'
             f'<g class="mC"><path class="ink" d="{seg(OX, y1, x1, y1, 0.4, 2.2, 0.5)}"/><path class="slot" d="M{f(OX + ins)} {f(y1 - ins)}H{f(x1 - ins)}"/></g>')
    o.append(f'<g class="fade" style="--d:.1s">{dyn(edges)}</g>')

    # 1. kesim boyutu: L1 altta, L2 sağda
    yd, xd = y1 + DIM, x1 + DIM
    t = T_C[0]
    parts = [f'<g class="mC">{drawn("dm", f"M{OX} {f(yd)}H{f(x1)}", t)}</g>',
             f'<g class="mA">{drawn("dm", f"M{OX} {f(yd - 5)}v10", t)}'
             f'<g class="{M.cls("show", t + 0.3, 0.3)}">' + text(OX, yd + 20, "kesim boyutu", "cp", "cut size") + "</g></g>",
             f'<g class="mB">{drawn("dm", f"M{f(x1)} {f(yd - 5)}v10", t + 0.3)}{drawn("dm", f"M{f(xd - 5)} {f(y1)}h10", t + 0.5)}</g>',
             f'<g class="mE">{drawn("dm", f"M{f(xd)} {OY}V{f(y1)}", t + 0.2)}</g>',
             f'<g class="mF">{drawn("dm", f"M{f(xd - 5)} {OY}h10", t + 0.2)}</g>']
    for k, (_code, l1, l2, _n) in enumerate(ROWS):
        parts.append('<g class="mD">' + swap(k, t + 0.4, text(OX + W0 / 2, yd + 20, str(l1), "nb", None, ' text-anchor="middle"')) + "</g>")
        parts.append('<g class="mH">' + swap(k, t + 0.6, text(xd + 9, OY + H0 / 2 + 5, str(l2), "nb")) + "</g>")
    o.append(dyn(*parts))

    # 2. kenar profili: B-B kesiti (kalınlık 30) ve büyüteçte DT-1
    t = T_C[1]
    a, b, _c, depth = (v * S for v in SLOT)
    notch = lambda x, d: f"M{f(x)} {f(SEC_Y + a)}h{f(d)}v{f(b)}h{f(-d)}"      # noqa: E731
    sec = (f'<g class="mI"><rect class="stone" x="{OX}" y="{SEC_Y}" width="{f(W0)}" height="{f(TH)}"/>'
           f'<path class="ink" d="M{OX} {SEC_Y}H{f(x1)}M{OX} {f(SEC_Y + TH)}H{f(x1)}"/></g>'
           f'<path class="ink" d="M{OX} {SEC_Y}v{f(TH)}"/><path class="cut" d="{notch(OX, depth)}"/>'
           f'<g class="mF"><path class="ink" d="M{f(x1)} {SEC_Y}v{f(TH)}"/><path class="cut" d="{notch(x1, -depth)}"/></g>')
    parts = [f'<g class="{M.cls("show", t, 0.4)}">{sec}'
             + text(OX - 9, SEC_Y + TH / 2 + 4.5, str(THICK), "nb", None, ' text-anchor="end"') + "</g>"]
    # büyüteç
    zt, zh = ZY - THICK * ZS / 2 + 8, THICK * ZS       # taşın büyüteçteki üstü ve kalınlığı
    ze = ZX + 22                                       # taşın uç yüzü
    za, zb, zc, zd = (v * ZS for v in SLOT)
    stone = f"M{ZX - ZR - 6} {f(zt)}H{ze}V{f(zt + za)}H{f(ze - zd)}V{f(zt + za + zb)}H{ze}V{f(zt + zh)}H{ZX - ZR - 6}"
    ticks = "".join(f"M{ze + 3} {f(y)}h7" for y in (zt, zt + za, zt + za + zb, zt + zh)) + f"M{ze + 6.5} {f(zt)}V{f(zt + zh)}"
    deep = f"M{f(ze - zd)} {f(zt + zh + 9)}H{ze}M{f(ze - zd)} {f(zt + zh + 5)}v8M{ze} {f(zt + zh + 5)}v8"
    zoom = (f'<circle class="lens" cx="{ZX}" cy="{ZY}" r="{ZR}"/>'
            f'<g clip-path="url(#{NS}-zoom)"><path class="stone" d="{stone}Z"/><path class="ink" d="{stone}"/></g>'
            f'<path class="dm" d="{ticks}{deep}"/>'
            + text(ze + 14, zt + za / 2 + 4, str(SLOT[0]), "zn") + text(ze + 14, zt + za + zb / 2 + 4, str(SLOT[1]), "zn")
            + text(ze + 14, zt + za + zb + zc / 2 + 4, str(SLOT[2]), "zn")
            + text(ze - zd / 2, zt + zh + 22, str(SLOT[3]), "zn", None, ' text-anchor="middle"')
            + f'<circle class="ring" cx="{ZX}" cy="{ZY}" r="{ZR}"/>')
    parts.append(f'<path class="lead {M.cls("show", t + 0.3, 0.3)}" d="M{f(x1 + 3)} {f(SEC_Y + TH / 2)}H{ZX - ZR}"/>')
    parts.append(f'<g class="{M.cls("pop", t + 0.3, 0.4)}">{zoom}</g>')
    parts.append(f'<g class="{M.cls("show", t + 0.5, 0.3)}">' + text(ZX - ZR - 4, ZY - ZR + 14, "kenar profili", "cp", "edge profile", ' text-anchor="end"') + "</g>")

    # 3. montaj yönü: kesitin dış ve iç yüzü
    t = T_C[2]
    ax = OX + 34
    arrow = lambda y0, y1_: f"M{ax} {f(y0)}V{f(y1_)}m-4.5 {-6 if y1_ > y0 else 6}l4.5 {6 if y1_ > y0 else -6}l4.5 {-6 if y1_ > y0 else 6}"      # noqa: E731
    parts.append(drawn("arw", arrow(SEC_Y - 26, SEC_Y - 4), t, 0.4) + drawn("arw", arrow(SEC_Y + TH + 26, SEC_Y + TH + 4), t + 0.2, 0.4))
    parts.append(f'<g class="{M.cls("show", t + 0.3, 0.3)}">' + text(ax + 11, SEC_Y - 12, "OUT", "io") + text(ax + 11, SEC_Y + TH + 22, "IN", "io")
                 + text(ax + 54, SEC_Y - 12, "montaj yönü", "cp", "assembly orientation") + "</g>")

    # 4. konum kodu: panelin üstünde
    t = T_C[3]
    for k, (code, *_rest) in enumerate(ROWS):
        parts.append(swap(k, t, text(OX + 16, OY + 28, PREFIX + code, "cd")))
    parts.append(f'<g class="{M.cls("show", t + 0.3, 0.3)}">' + text(OX + 16, OY + 46, "konum kodu", "cp", "position code") + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: paftadaki tablo
def table():
    o = ['<g class="p2">']
    bottom = ROW0 + (N - 1) * ROW_H + 20
    o.append('<g class="fade" style="--d:.3s">' + text(0, 36, f"pafta {SHEET}", "tt", f"sheet {SHEET}")
             + text(COL[0], 74, "kod", "th", "code") + text(COL[1], 74, "L1 mm", "th", None, ' text-anchor="end"')
             + text(COL[2], 74, "L2 mm", "th", None, ' text-anchor="end"') + text(COL[3], 74, "adet", "th", "qty", ' text-anchor="end"')
             + f'<path class="rule" d="M0 84H{TAB_W}M0 {bottom}H{TAB_W}"/></g>')
    # etkin satır
    # (kayma ve belirme ayrı gruplarda: aynı öğede iki animasyon birbirini ezer)
    o.append(dyn(f'<g class="mT"><g class="{M.cls("show", 0.5, 0.4)}"><rect class="hw" x="0" y="{ROW0 - 21}" width="{TAB_W}" height="{ROW_H}"/>'
                 f'<rect class="hb" x="0" y="{ROW0 - 21}" width="3" height="{ROW_H}"/></g></g>'))
    rows = ""
    for k, (code, l1, l2, n) in enumerate(ROWS):
        y = ROW0 + k * ROW_H
        rows += (text(COL[0], y, PREFIX + code, "td") + text(COL[1], y, str(l1), "td", None, ' text-anchor="end"')
                 + text(COL[2], y, str(l2), "td", None, ' text-anchor="end"') + text(COL[3], y, str(n), "td", None, ' text-anchor="end"'))
    o.append(f'<g class="fade" style="--d:.4s">{rows}</g>')
    total = sum(r[3] for r in ROWS)
    o.append('<g class="fade" style="--d:.6s">' + text(0, bottom + 28, f"tek şablon · {N} kod · {total} adet", "ft",
                                                         f"one template · {N} codes · {total} pieces") + "</g>")
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def track(name, fmt):
    """Tablonun satırlarına sırayla geçen dönüşüm: fmt(k) k. satırdaki transform'u verir."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    rows = [f"0%,{p(T_ROW[1])}%{{transform:{fmt(0)};animation-timing-function:{EASE}}}"]
    for k in range(1, N):
        hold = p(T_ROW[k + 1]) if k + 1 < N else R0
        ease = f";animation-timing-function:{EASE}" if k + 1 < N else ""
        rows.append(f"{p(T_ROW[k] + D_ROW)}%,{hold}%{{transform:{fmt(k)}{ease}}}")
    rows.append(f"{R1}%,100%{{transform:{fmt(0)}}}")
    return kf(name, *rows) + f".{NS} .{name}{{transform:{fmt(N - 1)};animation:{NS}-{name} {loop}}}"


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"

    def d(k):
        w, h = size(k)
        return w - W0, h - H0, w / W0, h / H0

    tracks = "\n".join([
        track("mA", lambda k: f"translateY({pc(d(k)[1])}px)"),
        track("mB", lambda k: f"translate({pc(d(k)[0])}px,{pc(d(k)[1])}px)"),
        track("mC", lambda k: f"translateY({pc(d(k)[1])}px) scaleX({pc(d(k)[2])})"),
        track("mD", lambda k: f"translate({pc(d(k)[0] / 2)}px,{pc(d(k)[1])}px)"),
        track("mE", lambda k: f"translateX({pc(d(k)[0])}px) scaleY({pc(d(k)[3])})"),
        track("mF", lambda k: f"translateX({pc(d(k)[0])}px)"),
        track("mH", lambda k: f"translate({pc(d(k)[0])}px,{pc(d(k)[1] / 2)}px)"),
        track("mI", lambda k: f"scaleX({pc(d(k)[2])})"),
        track("mJ", lambda k: f"scaleY({pc(d(k)[3])})"),
        track("mK", lambda k: f"scale({pc(d(k)[2])},{pc(d(k)[3])})"),
        track("mT", lambda k: f"translateY({k * ROW_H}px)"),
    ])
    morph = ",".join(f".{NS} .m{c}" for c in "ABCDEFHIJK")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
{morph}{{transform-origin:{OX}px {OY}px}}
.{NS} .face{{fill:var(--hot);fill-opacity:.1}}
.{NS} .slot{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:5 4;vector-effect:non-scaling-stroke}}
.{NS} .stone{{fill:var(--ink);fill-opacity:.1}}
.{NS} .cut{{fill:var(--paper);stroke:var(--ink);stroke-width:1;stroke-linejoin:round}}
.{NS} .dm{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .arw{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .lead{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 4;stroke-linecap:round}}
.{NS} .lens{{fill:var(--paper)}}
.{NS} .ring{{fill:none;stroke:var(--ink2);stroke-width:1.3}}
.{NS} .rule{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .hw{{fill:var(--hot);fill-opacity:.14}}
.{NS} .hb{{fill:var(--hot)}}
.{NS} .cp{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .nb{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .zn{{font-size:11.5px;fill:var(--ink)}}
.{NS} .io{{font-size:12.5px;font-weight:600;fill:var(--hot)}}
.{NS} .cd{{font-size:14.5px;font-weight:600;fill:var(--hot)}}
.{NS} .tt{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .th{{font-size:12px;fill:var(--ink3)}}
.{NS} .td{{font-size:14px;fill:var(--ink2)}}
.{NS} .ft{{font-size:13px;fill:var(--ink3)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{tracks}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .cp,.{NS} .io{{font-size:15px}}.{NS} .nb,.{NS} .cd,.{NS} .tt{{font-size:17px}}.{NS} .zn{{font-size:13px}}.{NS} .th{{font-size:14.5px}}.{NS} .td{{font-size:16.5px}}.{NS} .ft{{font-size:15.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS} .dm{{stroke-width:1.5}}.{NS} .arw{{stroke-width:2.1}}.{NS} .ring{{stroke-width:1.6}}.{NS} .cp,.{NS} .io{{font-size:15px}}.{NS} .nb,.{NS} .cd,.{NS} .tt{{font-size:17px}}.{NS} .zn{{font-size:13.5px}}.{NS} .th{{font-size:14.5px}}.{NS} .td{{font-size:16.5px}}.{NS} .ft{{font-size:15.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = panel() + table()
    defs = f'<defs><clipPath id="{NS}-zoom"><circle cx="{ZX}" cy="{ZY}" r="{ZR}"/></clipPath></defs>'
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert sum(SLOT[:3]) == THICK                                       # 16 + 4 + 10 = 30
    assert N == 7 and sum(r[3] for r in ROWS) == 100                    # paftadaki tablo: yedi kod, 100 adet
    wmax, hmax = max(r[1] for r in ROWS) * S, max(r[2] for r in ROWS) * S
    assert OX + wmax + DIM + 50 < 520 and OY + hmax + DIM + 26 < H      # en büyük panel ve ölçüleri sığar
    assert ZY + ZR < OY and ZX + ZR < 520 and OX + wmax < ZX - ZR + 6   # büyüteç panelin üstünde, kesitin ucunda
    assert ROW0 + (N - 1) * ROW_H + 54 < H and COL[3] <= TAB_W <= 520
    assert T_C[3] + 1 < T_ROW[1] and T_ROW[-1] + D_ROW + 1.4 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "victory-park-panel.svg"), build())
