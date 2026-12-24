# -*- coding: utf-8 -*-
"""Üsküdar Meydanı sayfa içi animasyonu: beş koşu, iki aralık çubuğu.

Başlık animasyonu sonucu haritada gösterir (45 ağaç, 221 görünürlük); bu animasyon
yöntemi anlatır ve o sonucu yinelemez. Sayfadaki "Sonuçlar" ve "Entegre Optimizasyon"
bölümlerinin beş Galapagos koşusu doğrudan ölçeklerin üstünde oynar:

  1, 2   görünürlük: numaralı işaret önce en çoğu (244), sonra en azı (74) bulur;
         iki uç arasına aralık çizilir                        -> fark 170
  3, 4   termal konfor: 47.042.226 ve 45.877.169              -> fark 1.165.057
  5      iki fark alttaki eksene iner ve birleşir; beşinci koşu en yüksek
         fitness'i arar                                       -> 8.058

Her sayı bir kez yazılır: bulunduğu ucun altına. Koşunun numarası bulduğu ucun yanında
durur; ayrı bir liste yoktur. En çoğu arayan işaret sağa, en azı arayan sola gider.

Sayfada yazmadığı için çizilmeyenler:
  - Beşinci adımın formülü. İki farkın nasıl birleştirildiği sayfada yok; yalnız iki
    aralığın aynı eksene indiği gösterilir.
  - Çözümün termal konfor değeri. Konfor ekseninde çözüm işareti yoktur.
  - Fitness ekseninin alt ucu. En düşük fitness aranmadı; eksenin yalnız bulunan üst ucu
    (8.058) işaretlenir.
8.058 sayfadaki yazımıyla kullanılır (İngilizce sayfada 8,058); birimi ve nasıl
hesaplandığı sayfada olmadığı için çizim ona başka bir anlam yüklemez.

İşaretin arama sırasındaki salınımı bir yakınsama simgesidir; Galapagos grafiklerinin
kopyası değildir.

Telefonda aynı SVG'nin içindeki ayrı, dar sürüm görünür (.narrow): etiket çubuğun
üstüne çıkar, yazılar büyür. Geniş sürüm .wide grubundadır.

Kullanım:  python motion/uskudar-steps.py      -> motion/uskudar-steps.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, text, dyn                     # noqa: E402

kit.seed(8058)
NS = "muss"

# ------------------------------------------------------------------ veri (sayfadaki Sonuçlar ve Entegre Optimizasyon)
VIS = (74, 244)                                      # görünürlük: en az, en çok
COMFORT = (45877169, 47042226)                       # termal konfor: en az, en çok
FITNESS = 8058                                       # beşinci koşunun bulduğu en yüksek fitness
# satırlar: ad, İngilizce ad, (en az, en çok) ya da None, o satırda oynayan koşular (önce en çok, sonra en az)
ROWS = [
    ("görünürlük", "visibility", VIS, (0, 1)),
    ("termal konfor", "thermal comfort", COMFORT, (2, 3)),
    ("fitness", "fitness", None, (4,)),
]


def num(v, en=False):
    """Binlik ayraçlı sayı: Türkçe nokta, İngilizce virgül."""
    s = f"{v:,}"
    return s if en else s.replace(",", ".")


# ------------------------------------------------------------------ yerleşim
W, H = 1200, 336
H_M = 860                                            # dar ekranda çerçeve: --ar-m: 1200 / 860
# x0, x1: çubuğun uçları · rows: üç eksenin y'si · lab: etiketin yeri (x, eksene göre dy)
# num_dy: uç sayılarının taban çizgisi · big_dy: sonuç sayısının taban çizgisi · r: koşu işaretinin yarıçapı
# gap: işaretin çubuk ucuna uzaklığı · fs: yazı boyları (etiket, uç sayısı, fark, işaret, sonuç)
LAY = {
    "wide": dict(x0=320, x1=1100, rows=(62, 158, 262), lab=(60, 5), num_dy=30, big_dy=46, r=14, gap=24,
                 fs=dict(nm=14.5, ev=14.5, gp=14.5, dn=14.5, big=38)),
    "narrow": dict(x0=70, x1=530, rows=(84, 218, 352), lab=(28, -38), num_dy=34, big_dy=54, r=15, gap=26,
                   fs=dict(nm=20, ev=19.5, gp=19, dn=19, big=44)),
}
MID = dict(nm=17.5, ev=17.5, gp=17.5, dn=17.5)       # 901 – 1100 px: geniş sürümün yazıları
LOW = dict(nm=20.5, ev=20.5, gp=20.5, dn=20.5)        # 769 – 900 px
CH = 0.6                                             # mono yazıda bir harfin genişliği (em)

# ------------------------------------------------------------------ zamanlama (sn)
T = 16.0
D0 = 0.8
T_K = (0.5, 2.3, 4.5, 6.3, 9.6)                      # beş koşunun başlangıcı
POP, SEARCH = 0.3, 1.1                               # işaret belirir, sonra arar
T_MERGE, MERGE, MERGE_LAG = 8.6, 0.75, 0.2           # iki fark alttaki eksene iner
SINK = 16                                            # inen çizginin görünür yolu (yazıların üstünden geçmez)
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 14.6, 15.0, 15.1, 15.4, 15.8
# arama: (sürenin kesri, yolun kesri) -> ileri atılır, geri çekilir, uca oturur
WOBBLE = ((0.24, 0.62), (0.44, 0.40), (0.64, 0.88), (0.82, 0.76), (1.0, 1.0))

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def found(k):
    """k. koşunun ucu bulduğu an."""
    return T_K[k] + POP + SEARCH


def t_range(row):
    """Satırın iki ucu da bulununca aralığın çizildiği an."""
    return found(ROWS[row][3][-1]) + 0.15


# ------------------------------------------------------------------ çizim
def marker(lay, sfx, k, x, y):
    """Koşu işareti: numaralı dolu daire. Ucun yanında durur; arama sırasında eksen boyunca gezer."""
    return (f'<g class="mk r{k}{sfx}"><circle class="dk" cx="{f(x)}" cy="{f(y)}" r="{lay["r"]}"/>'
            + text(x, y, str(k + 1), "dn", None, ' text-anchor="middle" dy=".35em"') + "</g>")


def scene(name):
    lay = LAY[name]
    sfx = name[0]                                    # w / n: iki sürümün keyframe adları ayrı
    x0, x1 = lay["x0"], lay["x1"]
    xm = (x0 + x1) / 2
    ya, yb, yc = lay["rows"]
    lx, ldy = lay["lab"]
    o = [f'<g class="{name}">']
    # kalıcı iskelet: eksenlerin adları ve iki hedefin boş ekseni
    for (tr, en, rng, _), y in zip(ROWS, lay["rows"]):
        o.append('<g class="fade" style="--d:.25s">' + text(lx, y + ldy, tr, "nm", en)
                 + (f'<path class="ax" d="M{x0} {y}H{x1}"/>' if rng else "") + "</g>")
    # fitness ekseni önce boştur; iki fark inince onların çizgisi eksenin kendisi olur
    parts = [f'<path class="ax {M.cls("hide", T_MERGE + 0.35, 0.4)}" d="M{x0} {yc}H{x1}"/>']
    for row, ((tr, en, rng, runs), y) in enumerate(zip(ROWS[:2], (ya, yb))):
        lo, hi = rng
        k_hi, k_lo = runs
        # en çok: sağ uç · en az: sol uç. Sayı, işaret uca oturunca yazılır.
        parts.append(f'<g class="{M.cls("show", found(k_hi), 0.3)}"><path class="tk" d="M{x1} {y - 8}v16"/>'
                     + text(x1, y + lay["num_dy"], num(hi), "ev", num(hi, True), ' text-anchor="end"') + "</g>")
        parts.append(f'<g class="{M.cls("show", found(k_lo), 0.3)}"><path class="tk" d="M{x0} {y - 8}v16"/>'
                     + text(x0, y + lay["num_dy"], num(lo), "ev", num(lo, True)) + "</g>")
        parts.append(f'<path class="rg {M.cls("growx", t_range(row), 0.5)}" d="M{x0} {y}H{x1}"/>')
        parts.append(f'<g class="{M.cls("show", t_range(row) + 0.2, 0.35)}">'
                     + text(xm, y + lay["num_dy"], f"fark {num(hi - lo)}", "gp", f"range {num(hi - lo, True)}",
                            ' text-anchor="middle"') + "</g>")
        parts.append(marker(lay, sfx, k_hi, x1 + lay["gap"], y))
        parts.append(marker(lay, sfx, k_lo, x0 - lay["gap"], y))
    # beşinci adım: iki fark alttaki eksene iner (üst üste iki çizgi), ok yönü gösterir.
    # Çizgi kendi ekseninde vurgulanıp söner, alttaki eksende belirir: yazıların üstünden geçmez.
    y_from, y_to = yb + lay["num_dy"] + 12, yc - 15
    parts.append(f'<path class="arw {M.cls("draw", T_MERGE, 0.5)}" pathLength="1" '
                 f'd="M{f(xm)} {y_from}V{y_to}l-5 -7l5 7l5 -7"/>')          # tek parça: uç, gövde bitince çizilir
    for key, y, dy in (("a", ya, -3), ("b", yb, 3)):
        parts.append(f'<path class="gh gs gs{key}" d="M{x0} {y}H{x1}"/>')
        parts.append(f'<path class="gh gd{key}" d="M{x0} {yc + dy}H{x1}"/>')
    # beşinci koşu: en yüksek fitness
    parts.append(f'<g class="{M.cls("show", found(4), 0.3)}"><path class="tk" d="M{x1} {yc - 8}v16"/></g>')
    parts.append(f'<g class="{M.cls("pop", found(4), 0.4)}">'
                 + text(x1, yc + lay["big_dy"], num(FITNESS), "big", num(FITNESS, True), ' text-anchor="end"') + "</g>")
    parts.append(marker(lay, sfx, 4, x1 + lay["gap"], yc))
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def marker_kf(name):
    """Koşu işaretlerinin araması: eksenin ortasında belirir, salınarak ucuna oturur."""
    lay = LAY[name]
    sfx = name[0]
    travel = (lay["x1"] - lay["x0"]) / 2 + lay["gap"]
    loop = "var(--T) linear var(--d0) infinite backwards"
    out = []
    for k in range(5):
        side = -1 if k in (1, 3) else 1              # en az sola, en çok sağa
        t = T_K[k]
        off = lambda q: f"translateX({pc(-side * travel * (1 - q))}px)"      # noqa: E731
        rows = [f"0%,{p(t)}%{{transform:{off(0)} scale(0);animation-timing-function:cubic-bezier(.3,1.5,.5,1)}}",
                f"{p(t + POP)}%{{transform:{off(0)} scale(1);animation-timing-function:ease-in-out}}"]
        for tf, q in WOBBLE[:-1]:
            rows.append(f"{p(t + POP + SEARCH * tf)}%{{transform:{off(q)} scale(1);animation-timing-function:ease-in-out}}")
        rows += [f"{p(found(k))}%,{R0}%{{transform:translateX(0px) scale(1)}}", f"{R1}%,100%{{transform:{off(0)} scale(0)}}"]
        out.append(f"@keyframes {NS}-r{k}{sfx}{{{''.join(rows)}}}.{NS} .r{k}{sfx}{{animation:{NS}-r{k}{sfx} {loop}}}")
    return "\n".join(out)


def merge_kf():
    """İki farkın alttaki eksene inişi: kaynak çizgi vurgulanıp aşağı doğru söner, hedef çizgi yukarıdan yerine oturur."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    down, up = f"transform:translateY({SINK}px)", f"transform:translateY({-SINK}px)"
    out = []
    for key, lag in (("a", 0.0), ("b", MERGE_LAG)):
        t = T_MERGE + lag
        src = (f"0%,{p(t)}%{{transform:none;opacity:0}}{p(t + 0.2)}%{{transform:none;opacity:1;animation-timing-function:ease-in}}"
               f"{p(t + 0.55)}%,100%{{{down};opacity:0}}")
        dst = (f"0%,{p(t + 0.35)}%{{{up};opacity:0;animation-timing-function:ease-out}}"
               f"{p(t + MERGE)}%,{R0}%{{transform:none;opacity:1}}{R1}%,100%{{{up};opacity:0}}")
        out.append(f"@keyframes {NS}-gs{key}{{{src}}}.{NS} .gs{key}{{animation:{NS}-gs{key} {loop}}}")
        out.append(f"@keyframes {NS}-gd{key}{{{dst}}}.{NS} .gd{key}{{animation:{NS}-gd{key} {loop}}}")
    return "\n".join(out)


def fonts(sizes, scope=""):
    return "".join(f".{NS} {scope}.{c}{{font-size:{pc(s)}px}}" for c, s in sizes.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    phone = kit.phone_fonts(NS, {f"narrow .{c}": s for c, s in LAY["narrow"]["fs"].items()}, W, 2)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .narrow{{display:none}}
.{NS} .ax{{fill:none;stroke:var(--ink3);stroke-width:1.2;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .rg{{fill:none;stroke:var(--ink);stroke-width:2.6}}
.{NS} .tk{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .arw{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .gh{{fill:none;stroke:var(--hot);stroke-width:3}}
.{NS} .gs{{opacity:0}}
.{NS} .dk{{fill:var(--hot)}}
.{NS} .mk{{transform-box:fill-box;transform-origin:50% 50%}}
.{NS} .dn{{font-weight:600;fill:var(--paper)}}
.{NS} .nm{{fill:var(--ink)}}
.{NS} .ev{{font-weight:600;fill:var(--ink)}}
.{NS} .gp{{fill:var(--ink3)}}
.{NS} .big{{font-weight:600;fill:var(--hot)}}
{fonts(LAY["wide"]["fs"])}
{phone}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{M.css()}
{marker_kf("wide")}
{marker_kf("narrow")}
{merge_kf()}
@media (min-width:901px) and (max-width:1100px){{{fonts(MID)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(LOW)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}.{NS} .ax{{stroke-width:1.5}}.{NS} .rg{{stroke-width:3}}.{NS} .tk,.{NS} .arw{{stroke-width:2.1}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = scene("wide") + scene("narrow")
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check_layout(name, sizes, width, height):
    """Yazılar birbirine ve işaretlere değmez, çerçeveden taşmaz (en uzun yazım: İngilizce)."""
    lay = LAY[name]
    x0, x1, r, gap = lay["x0"], lay["x1"], lay["r"], lay["gap"]
    xm = (x0 + x1) / 2
    wide = lambda s, size: len(s) * CH * size        # noqa: E731
    assert x0 - gap - r > 0 and x1 + gap + r < width                      # işaretler çerçevede
    lx, ldy = lay["lab"]
    for tr, en, rng, _ in ROWS:
        label = max(wide(tr, sizes["nm"]), wide(en, sizes["nm"]))
        if ldy > 0:                                                       # etiket eksenle aynı satırda
            assert lx + label + 8 < x0 - gap - r, (name, tr)
        else:                                                             # etiket eksenin üstünde
            assert lx + label < width and -ldy - 6 > r, (name, tr)
        if rng:
            lo, hi = rng
            left = max(wide(num(lo), sizes["ev"]), wide(num(lo, True), sizes["ev"]))
            right = max(wide(num(hi), sizes["ev"]), wide(num(hi, True), sizes["ev"]))
            mid = max(wide(f"fark {num(hi - lo)}", sizes["gp"]), wide(f"range {num(hi - lo, True)}", sizes["gp"]))
            assert x0 + left + 12 < xm - mid / 2 and xm + mid / 2 + 12 < x1 - right, (name, tr)
    ya, yb, yc = lay["rows"]
    top = (lambda y: y - r) if ldy > 0 else (lambda y: y + ldy - sizes["nm"])     # satırın en üstü: işaret ya da etiket
    assert top(ya) > 4
    assert ya + lay["num_dy"] + 6 < top(yb) and yb + lay["num_dy"] + 12 + 20 < yc - 15     # sayıların altı; okun boyu
    assert yb + lay["num_dy"] + 6 < top(yc) or ldy > 0
    assert yc + lay["big_dy"] + 8 < height
    assert sizes["dn"] * 0.74 < 2 * r - 6 and sizes["dn"] * CH < 2 * r - 6       # rakam dairenin içinde


def check():
    assert VIS[1] - VIS[0] == 170 and COMFORT[1] - COMFORT[0] == 1165057          # sayfadaki farklar
    assert num(FITNESS) == "8.058" and num(FITNESS, True) == "8,058"              # sayfadaki yazım (TR / EN)
    # koşular sırayla: biri ucu bulmadan öteki başlamaz; aralık iki uçtan sonra; birleşme dördüncüden sonra
    assert all(found(k) + 0.3 <= T_K[k + 1] for k in range(4))
    assert t_range(0) + 0.5 <= T_K[2] and t_range(1) + 0.5 <= T_MERGE
    assert T_MERGE + MERGE_LAG + MERGE <= T_K[4] and found(4) + 3 <= T_DIP0
    assert T_DIP1 <= T_RESET <= T_UP0 and T_UP1 < T and 12 <= T <= 18
    assert WOBBLE[-1] == (1.0, 1.0) and all(a[0] < b[0] for a, b in zip(WOBBLE, WOBBLE[1:]))
    # geniş sürüm üç yazı boyunda da sığar; dar sürüm telefon çerçevesine sığar
    for sizes in (LAY["wide"]["fs"], {**LAY["wide"]["fs"], **MID}, {**LAY["wide"]["fs"], **LOW}):
        check_layout("wide", sizes, W, H)
    check_layout("narrow", LAY["narrow"]["fs"], W / 2, H_M / 2)
    # ara genişliklerde yazı 11 px'in altına düşmez (çerçeve: 1101 px'te 936, 901'de 766, 769'da 654 px)
    for sizes, frame in ((LAY["wide"]["fs"], 936), ({**LAY["wide"]["fs"], **MID}, 766), ({**LAY["wide"]["fs"], **LOW}, 654)):
        assert min(sizes.values()) * frame / W >= 11, (sizes, frame)
    px = kit.phone_frame(W, H_M)
    print(f"telefon çerçevesi {px:.0f} px; en küçük yazı {kit.phone_px(min(LAY['narrow']['fs'].values()), W, 2):.1f} px")


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "uskudar-steps.svg"), build())
