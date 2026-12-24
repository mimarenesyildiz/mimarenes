# -*- coding: utf-8 -*-
"""Tasarım Fakültesi sayfa içi animasyonu: program kolları.

Sayfadaki cümle: "Eğitim atölyeleri, çok amaçlı salon, idari birimler ve
kafeterya gibi programlar, merkezi avluya açılan ayrı kollar olarak tasarlandı.
Bu yaklaşım, her birimin kendi kimliğini korurken ortak bir merkez etrafında
buluşmasını sağlıyor."

Tek çizim: radyal kurgu (yedi modül, 20 m yarıçaplı çekirdek). Programlar
sayfadaki sırayla birer birer yanar; her programın adı, adını verdiği kolun
yanında durur ve yanında aynı 8 x 40 m modül o programın iç düzeniyle çizilir:
kol aynıdır, içi başkadır. Ayrı bir liste yoktur.

Hangi modülün hangi programa ait olduğu sayfadaki program organizasyon
eskizinden (tasarim-fakultesi-5) alınmıştır: eskizde turuncu iki paralel modül
çok amaçlı salon, mavi modül idari birimler, mor modül kafeterya, pembe iki
modül eğitim birimleri.

Yedinci kol: eskizde gri çizilmiştir ve adı yazılmamıştır; sayfa metni de
programları "gibi" diyerek sayar. Program uydurulmaz. Kol öbürleriyle aynı
kalemle çizilir, boyanmaz; en sonda nötr bir etiket ("eskizde adsız") bunun
bilerek boş bırakıldığını söyler.

Modülün iç düzenleri birer simgedir (masa sıraları, oturma yayları, oda
bölmeleri, yuvarlak masalar); kat planının ölçülü kopyası değildir. Geometri
başlık animasyonunun üretecinden okunur.

Dar ekranda aynı çizim kalır; sağdaki iki etiket kurgunun üstüne ve altına
taşınır (yan yana sığmaz). Alttaki etiket sağ alt köşeyi boş bırakacak kadar
solda durur; çizgisi kolun hizasında döner.

Kullanım:  python motion/tasarim-fakultesi-program.py   -> motion/tasarim-fakultesi-program.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, rect_sk, text, dyn            # noqa: E402

hdr = kit.sibling("tasarim-fakultesi-header.py")     # yedi modülün yeri, modül ve çekirdek ölçüleri orada
kit.seed(2014)                                       # yükleme başlığın tohumunu kurar; bizimki sonra gelir
NS = "mtfp"

# ------------------------------------------------------------------ veri
# sayfadaki sırayla: ad, İngilizce ad, modüller (eskizdeki renklerden)
PROGRAMS = [
    ("eğitim atölyeleri", "teaching workshops", (4, 5)),
    ("çok amaçlı salon", "multi-purpose hall", (0, 6)),
    ("idari birimler", "administrative units", (2,)),
    ("kafeterya", "cafeteria", (3,)),
]
UNASSIGNED = 1                                       # eskizde gri kalan, adı yazılmamış modül
UN_TR, UN_EN = "eskizde adsız", "unnamed in sketch"
SIZE = "8 × 40 m"                                    # modülün ölçüsü (sayfadaki modül diyagramından)

# ------------------------------------------------------------------ geometri
W, H = 1200, 440
S = 5.0                                              # 1 metre = 5 birim
MW, ML = 8 * S, 40 * S                               # modül: 8 m x 40 m
R = 20 * S                                           # çekirdek: 20 m yarıçap
# yedi kol, metre olarak, çekirdeğin merkezine göre (başlık animasyonundan)
ARMS = [((x - hdr.CX) / hdr.U, (y - hdr.CY) / hdr.U, a) for x, y, a in hdr.MODS]
PC = (668, 231)                                      # geniş ekranda çekirdeğin merkezi

# etiketler: modül yongasının sol kenarı ve orta yüksekliği (metre, çekirdeğe göre)
CHIP_L, CHIP_R = -101.7, 34.4                        # sol sütun, sağ sütun
CALL = [
    {"x": CHIP_L, "y": 24.0},                        # eğitim atölyeleri: sol altta, kol 5 ve 4'ün ucunda
    {"x": CHIP_L, "y": -12.0},                       # çok amaçlı salon: solda, kol 0 ve 6'nın ucunda
    {"x": CHIP_R, "y": -30.8, "m": (-15.6, -48.0)},  # idari birimler: sağ üstte; dar ekranda kurgunun üstünde
    {"x": CHIP_R, "y": 17.2, "m": (-31.9, 42.0)},    # kafeterya: sağda; dar ekranda kurgunun altında, sağ alt köşe boş kalacak kadar solda
]
UN_X = -59.0                                         # adsız kolun etiketi burada biter (sağa yaslı)

# dar ekran: kök büyütülür; görünen en W / PHONE_SCALE birim
PHONE_SCALE = 1.84
PC_M = (519.5, 295)                                  # dar ekranda çekirdeğin merkezi (kök birimi)
H_M = 1052                                           # dar ekranda çerçeve: --ar-m: 1200 / 1052
FS_NAME, FS_NOTE, FS_M = 15, 14.2, 20.7              # yazı boyları: adlar, notlar, dar ekran


def m2(x, y):
    """Metreden çizim birimine (çekirdeğin merkezi 0, 0)."""
    return x * S, y * S


def outer(k):
    """Kolun çekirdekten uzak ucuna bakan birim vektör."""
    x, y, a = ARMS[k]
    r = math.radians(a)
    c, s = math.cos(r), math.sin(r)
    return max(((c, s), (-c, -s)), key=lambda d: math.hypot(x + 20 * d[0], y + 20 * d[1]))


def dot_at(k):
    """Etiket çizgisinin kola bağlandığı nokta: kolun dış yarısında (metre)."""
    x, y, _a = ARMS[k]
    dx, dy = outer(k)
    return x + 14.4 * dx, y + 14.4 * dy


def corners(x, y, a):
    r = math.radians(a)
    c, s = math.cos(r), math.sin(r)
    return [(x + u * c - v * s, y + u * s + v * c) for u in (-20, 20) for v in (-4, 4)]


_pts = [q for arm in ARMS for q in corners(*arm)]
BOX = (min(q[0] for q in _pts), max(q[0] for q in _pts), min(q[1] for q in _pts), max(q[1] for q in _pts))   # metre

# ------------------------------------------------------------------ zamanlama (sn)
T = 14.4
D0 = 1.0
T_P = (0.6, 2.4, 4.2, 6.0)                           # programların yandığı anlar
T_U = 7.8                                            # adsız kolun etiketi
T_C = 9.2                                            # ortak merkez
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.4, 12.8, 12.9, 13.2, 13.6

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ parçalar
def icon(k):
    """Modülün içindeki simge (yerel koordinat: x 0..ML, y -MW/2..MW/2)."""
    if k == 0:                                       # atölye: masa sıraları
        w, h = 0.09 * ML, 0.22 * MW
        xs = [0.08 * ML + i * (0.84 * ML - w) / 5 for i in range(6)]
        return "".join(f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z" for x in xs for y in (-0.31 * MW, 0.09 * MW))
    if k == 1:                                       # salon: sahne ve oturma yayları
        d = f"M{f(0.09 * ML)} {f(-0.33 * MW)}V{f(0.33 * MW)}"
        for i in range(7):
            x = 0.245 * ML + i * 0.105 * ML
            d += f"M{f(x)} {f(-0.36 * MW)}Q{f(x + 0.04 * ML)} 0 {f(x)} {f(0.36 * MW)}"
        return d
    if k == 2:                                       # idari: koridor ve oda bölmeleri
        d = f"M{f(0.045 * ML)} {f(0.14 * MW)}H{f(0.955 * ML)}"
        return d + "".join(f"M{f(0.17 * ML + i * 0.155 * ML)} {f(-MW / 2)}V{f(0.14 * MW)}" for i in range(5))
    return "".join(kit.circ(round(0.13 * ML + i * 0.148 * ML, 1), round((-0.19 if i % 2 == 0 else 0.17) * MW, 1), round(0.15 * MW, 1))
                   for i in range(6))                # kafeterya: yuvarlak masalar


def line(*pts):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts)


def plan():
    """Radyal kurgu: çekirdek ve yedi kol; programı olan kolun lekesi sırası gelince yanar."""
    o = []
    owner = {m: k for k, (_tr, _en, mods) in enumerate(PROGRAMS) for m in mods}
    o.append(dyn(f'<circle class="cw" cx="0" cy="0" r="{f(R)}"/>'))
    o.append(f'<circle class="core draw" pathLength="1" cx="0" cy="0" r="{f(R)}" style="--d:.2s;--t:.9s"/>')
    for m, (x, y, a) in enumerate(ARMS):
        px, py = m2(x, y)
        wash = dyn(f'<rect class="wash w{owner[m]}" x="{f(-ML / 2)}" y="{f(-MW / 2)}" width="{f(ML)}" height="{f(MW)}"/>') if m in owner else ""
        o.append(f'<g class="fade" style="--d:{pc(0.25 + m * 0.06)}s"><g transform="translate({f(px)} {f(py)}) rotate({a})">{wash}'
                 f'<path class="ml" d="{rect_sk(-ML / 2, -MW / 2, ML, MW, 0.4, 2.4)}"/></g></g>')
    return o


def callout(k):
    """Bir programın etiketi: kola giden çizgi, aynı modül o programın iç düzeniyle, ad."""
    tr, en, mods = PROGRAMS[k]
    c = CALL[k]
    t = T_P[k]
    left = c["x"] < 0
    x0, yc = m2(c["x"], c["y"])
    y0 = yc - MW / 2
    dots = sorted((m2(*dot_at(m)) for m in mods), key=lambda q: abs(q[0] - (x0 + ML if left else x0)))
    o = []
    # çizgi: yongadan en yakın kola, oradan (varsa) programın öbür koluna
    start = (x0 + ML + 5, yc) if left else (x0 - 5, yc)
    lead = f'<path class="ld {M.cls("draw", t + 0.15, 0.5)}" pathLength="1" d="{line(start, *dots)}"/>'
    if "m" in c:                                     # dar ekranda yonga yer değiştirir
        mx, my = m2(*c["m"])
        dx, dy = dots[0]
        if mx <= dx <= mx + ML:                      # yonga kolun tam üstünde: çizgi kola dikey iner
            narrow = line((dx, my + MW / 2 + 5 if my < dy else my - MW / 2 - 5), (dx, dy))
        else:                                        # yonga yana kaçık: çizgi yongadan çıkar, kolun hizasında döner
            narrow = line((mx + ML + 5 if dx > mx else mx - 5, my), (dx, my), (dx, dy))
        lead = (f'<g class="wide">{lead}</g><g class="narrow">'
                f'<path class="ld {M.cls("draw", t + 0.15, 0.5)}" pathLength="1" d="{narrow}"/></g>')
    o.append(lead)
    o.append("".join(f'<circle class="dt {M.cls("pop", t + 0.1, 0.3)}" cx="{f(x)}" cy="{f(y)}" r="3.6"/>' for x, y in dots))
    # yonga: aynı 8 x 40 m modül, programın iç düzeniyle; ilk yonganın altında modülün ölçüsü
    chip = (f'<rect class="wash w{k}" x="{f(x0)}" y="{f(y0)}" width="{f(ML)}" height="{f(MW)}"/>'
            f'<path class="ml {M.cls("show", t + 0.25, 0.4)}" d="{rect_sk(x0, y0, ML, MW, 0.4, 2.4)}"/>'
            f'<g transform="translate({f(x0)} {f(yc)})"><path class="ic {M.cls("draw", t + 0.45, 0.9)}" pathLength="1" d="{icon(k)}"/></g>')
    name = text(x0 if left else x0 + ML, y0 - 8, tr, f"pn n{k}", en, "" if left else ' text-anchor="end"')
    if k == 0:
        name += text(x0 + ML / 2, y0 + MW + 23, SIZE, "nm", None, ' text-anchor="middle"')
    o.append(f'<g class="c{k}">{chip}<g class="{M.cls("show", t + 0.35, 0.4)}">{name}</g></g>')
    return dyn(*o)


def unnamed():
    """Adı yazılmamış kol: boyanmaz; nötr bir çizgi ve etiketle bilerek boş bırakıldığı söylenir."""
    dx, dy = m2(*dot_at(UNASSIGNED))
    xe = UN_X * S
    return dyn(f'<path class="lu {M.cls("draw", T_U, 0.5)}" pathLength="1" d="{line((xe + 7, dy), (dx, dy))}"/>',
               f'<circle class="du {M.cls("pop", T_U + 0.35, 0.3)}" cx="{f(dx)}" cy="{f(dy)}" r="3.6"/>',
               f'<g class="{M.cls("show", T_U + 0.2, 0.4)}">' + text(xe, dy + 5, UN_TR, "un", UN_EN, ' text-anchor="end"') + "</g>")


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = [], []
    for k, t in enumerate(T_P):
        nxt = T_P[k + 1] if k + 1 < len(T_P) else T_U
        # sırası gelen program koyu yanar, sıradaki gelince soluklaşıp kalır
        keys.append(kf(f"w{k}", f"0%,{p(t)}%{{fill-opacity:0}}", f"{p(t + 0.4)}%,{p(nxt)}%{{fill-opacity:.5}}",
                       f"{p(nxt + 0.4)}%,{R0}%{{fill-opacity:.24}}", f"{R1}%,100%{{fill-opacity:0}}"))
        rules.append(f".{NS} .w{k}{{animation:{NS}-w{k} {loop}}}")
    keys.append(kf("cw", f"0%,{p(T_C)}%{{fill-opacity:0}}", f"{p(T_C + 0.4)}%{{fill-opacity:.4}}", f"{p(T_C + 1.4)}%,{R0}%{{fill-opacity:.14}}",
                   f"{R1}%,100%{{fill-opacity:0}}"))
    # dar ekranda sağdaki iki yonga kurgunun üstüne ve altına taşınır; kafeteryanın adı yonganın altına iner
    move = "".join(f".{NS} .c{k}{{transform:translate({pc((c['m'][0] - c['x']) * S)}px,{pc((c['m'][1] - c['y']) * S)}px)}}"
                   for k, c in enumerate(CALL) if "m" in c)
    move += f".{NS} .n3{{transform:translateY({pc(MW + 8 + 7 + 0.78 * FS_M)}px)}}"
    fonts = kit.phone_fonts(NS, {"pn": FS_M, "un": FS_M, "nm": FS_M}, W, PHONE_SCALE)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .pl{{transform:translate({PC[0]}px,{PC[1]}px)}}
.{NS} .ml{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .wash{{fill:var(--hot);fill-opacity:.24}}
.{NS} .core{{fill:none;stroke:var(--hot);stroke-width:1.5}}
.{NS} .cw{{fill:var(--hot);fill-opacity:.14;animation:{NS}-cw {loop}}}
.{NS} .ld{{fill:none;stroke:var(--hot);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .dt{{fill:var(--hot)}}
.{NS} .lu{{fill:none;stroke:var(--ink3);stroke-width:1.2;stroke-linecap:round}}
.{NS} .du{{fill:var(--paper);stroke:var(--ink3);stroke-width:1.4}}
.{NS} .ic{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .pn{{font-size:{pc(FS_NAME)}px;font-weight:600;fill:var(--ink)}}
.{NS} .un,.{NS} .nm{{font-size:{pc(FS_NOTE)}px;fill:var(--ink3)}}
.{NS} .narrow{{display:none}}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:901px) and (max-width:1100px){{.{NS} .pn,.{NS} .un,.{NS} .nm{{font-size:17.5px}}}}
@media (min-width:769px) and (max-width:900px){{.{NS} .pn,.{NS} .un,.{NS} .nm{{font-size:20.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({PHONE_SCALE})}}.{NS} .pl{{transform:translate({pc(PC_M[0])}px,{pc(PC_M[1])}px)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{move}.{NS} .ml{{stroke-width:2}}.{NS} .core{{stroke-width:1.9}}.{NS} .ld{{stroke-width:1.7}}.{NS} .lu,.{NS} .du{{stroke-width:1.5}}.{NS} .ic{{stroke-width:1.4}}{fonts}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = ['<g class="pl">'] + plan() + [callout(k) for k in range(len(PROGRAMS))] + [unnamed(), "</g>"]
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    used = sorted(m for _tr, _en, mods in PROGRAMS for m in mods) + [UNASSIGNED]
    assert sorted(used) == list(range(len(ARMS))) == list(range(7))            # yedi kolun hepsi: altısı programlı, biri adsız
    assert abs(hdr.MOD_L / hdr.MOD_W - 5) < 1e-9 and ML / MW == 5              # 8 m x 40 m
    assert abs(hdr.R / hdr.U - 20) < 1e-9                                      # çekirdek 20 m
    assert [a for _x, _y, a in ARMS] == [30 * k for k in range(7)]             # her adım 30 derece
    # geniş ekran: kurgu ve yongalar karenin içinde
    x0, x1 = PC[0] + CHIP_L * S, PC[0] + (CHIP_R + 40) * S
    assert 60 < x0 and x1 < W - 60 and abs(x0 - (W - x1)) < 4, (x0, x1)       # iki yan dengeli
    assert PC[1] + BOX[2] * S > 22 and PC[1] + BOX[3] * S < H - 22, BOX
    assert CHIP_L + 40 + 5 < BOX[0] and BOX[1] + 5 < CHIP_R                    # yongalar kurgunun dışında
    for k, (_tr, _en, mods) in enumerate(PROGRAMS):                            # etiket, adını verdiği kolun yanında
        c = CALL[k]
        near = min(abs(dot_at(m)[0] - (c["x"] + 40 if c["x"] < 0 else c["x"])) for m in mods)
        assert near < 36, (k, near)
    # yazıların en uzunu yongaya / sütuna sığar (mono yazı: harf başına 0,6 em)
    longest = max(max(len(tr), len(en)) for tr, en, _m in PROGRAMS)
    assert longest * 0.6 * FS_NAME <= ML + 1
    # dar ekran: görünen en, çerçeve yüksekliği, yazı boyu
    vw = W / PHONE_SCALE
    assert PC_M[0] + CHIP_L * S > 6 and PC_M[0] + BOX[1] * S < vw - 6
    for tr, en, _m in PROGRAMS[:2]:                                            # sol sütundaki adlar kurguya değmez
        assert PC_M[0] + CHIP_L * S + max(len(tr), len(en)) * 0.6 * FS_M < PC_M[0] + BOX[0] * S - 4
    assert max(len(UN_TR), len(UN_EN)) * 0.6 * FS_M <= (UN_X - CHIP_L) * S + 6  # adsız kolun etiketi sütuna sığar
    top = PC_M[1] + (CALL[2]["m"][1] - 4) * S - 8 - FS_M
    bottom = PC_M[1] + (CALL[3]["m"][1] + 4) * S + 7 + 1.1 * FS_M
    assert top > 4 and bottom * PHONE_SCALE < H_M - 4, (top, bottom * PHONE_SCALE)
    assert kit.phone_frame(W, H_M) <= kit.PHONE_MAX_H
    # dar ekranda çerçevenin sağ alt köşesi (32 px'lik kare) boş kalır: denetim orayı durdur / oynat işaretinin köşesi sayıyor
    corner = 32 / (kit.PHONE_FRAME / W * PHONE_SCALE)
    assert PC_M[0] + (CALL[3]["m"][0] + 40) * S + 4 < vw - corner               # kafeterya yongası köşenin solunda biter
    assert PC_M[1] + CALL[3]["m"][1] * S + 4 < H_M / PHONE_SCALE - corner       # çizginin döndüğü yer köşenin üstünde kalır
    assert all(T_P[i] + 1.5 < T_P[i + 1] for i in range(len(T_P) - 1)) and T_P[-1] + 1.5 < T_U < T_C - 1 and T_C + 3 < T_DIP0
    assert 12 <= T <= 18


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "tasarim-fakultesi-program.svg"), build())
