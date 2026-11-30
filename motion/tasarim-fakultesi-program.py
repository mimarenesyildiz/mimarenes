# -*- coding: utf-8 -*-
"""Tasarım Fakültesi sayfa içi animasyonu: program kolları.

Sayfadaki cümle: "Eğitim atölyeleri, çok amaçlı salon, idari birimler ve
kafeterya gibi programlar, merkezi avluya açılan ayrı kollar olarak tasarlandı.
Bu yaklaşım, her birimin kendi kimliğini korurken ortak bir merkez etrafında
buluşmasını sağlıyor."

Solda başlık animasyonundaki radyal kurgu (yedi modül, 20 m yarıçaplı çekirdek);
programlar sayfadaki sırayla birer birer yanar. Sağda aynı 8 x 40 m modül dört
kez, her biri kendi programıyla: kol aynıdır, içi başkadır.

Hangi modülün hangi programa ait olduğu sayfadaki program organizasyon
eskizinden (tasarim-fakultesi-5) alınmıştır: eskizde turuncu iki paralel modül
çok amaçlı salon, mavi modül idari birimler, mor modül kafeterya, pembe iki
modül eğitim birimleri. Eskizde gri kalan modüle program yazılmamıştır; burada
da boş bırakılır. Geometri başlık animasyonunun üretecinden okunur.

Sağdaki iç düzenler birer simgedir (masa sıraları, oturma yayları, oda
bölmeleri, yuvarlak masalar); kat planının ölçülü kopyası değildir.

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
UNASSIGNED = 1                                       # eskizde gri kalan modül

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
K = 1.2                                              # başlıktaki çizime göre ölçek
MW, ML = hdr.MOD_W * K, hdr.MOD_L * K                # modül: 8 m x 40 m
P1C = (260, 204)                                     # kurgunun sol paneldeki merkezi
ROW0, ROW_H = 100, 76                                # sağ panelde satırlar
MX = 40                                              # sağ panelde modülün sol kenarı
NAME_X = MX + ML + 62                               # adların sol kenarı ("8 m" ölçüsünün sağında)
DISC = 10


def corners(x, y, a):
    r = math.radians(a)
    c, s = math.cos(r), math.sin(r)
    return [(x + u * c - v * s, y + u * s + v * c) for u in (-hdr.MOD_L / 2, hdr.MOD_L / 2) for v in (-hdr.MOD_W / 2, hdr.MOD_W / 2)]


_pts = [q for m in hdr.MODS for q in corners(*m)]
BOX = (min(q[0] for q in _pts), max(q[0] for q in _pts), min(q[1] for q in _pts), max(q[1] for q in _pts))


def at(x, y):
    """Başlıktaki koordinattan sol paneldeki yere."""
    return P1C[0] + (x - (BOX[0] + BOX[1]) / 2) * K, P1C[1] + (y - (BOX[2] + BOX[3]) / 2) * K


def tag_at(k):
    """Numara diskinin yeri: modülün çekirdekten uzak yarısında."""
    x, y, a = hdr.MODS[k]
    r = math.radians(a)
    cand = [(x + s * hdr.MOD_L * 0.3 * math.cos(r), y + s * hdr.MOD_L * 0.3 * math.sin(r)) for s in (-1, 1)]
    return at(*max(cand, key=lambda q: math.hypot(q[0] - hdr.CX, q[1] - hdr.CY)))


# ------------------------------------------------------------------ zamanlama (sn)
T = 14.0
D0 = 1.2
T_P = (0.8, 2.6, 4.4, 6.2)                           # programların yandığı anlar
T_C = 8.2                                            # ortak merkez
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.0, 12.4, 12.5, 12.8, 13.2

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def disc(x, y, n, t):
    return (f'<g class="{M.cls("pop", t, 0.35)}"><circle class="dk" cx="{f(x)}" cy="{f(y)}" r="{DISC}"/>'
            + text(x, y + 4.2, str(n), "dn", None, ' text-anchor="middle"') + "</g>")


# ------------------------------------------------------------------ sol panel: radyal kurgu
def plan():
    o = ['<g class="p1">']
    cx, cy = at(hdr.CX, hdr.CY)
    r = hdr.R * K
    owner = {m: k for k, (_tr, _en, mods) in enumerate(PROGRAMS) for m in mods}
    # çekirdek: 20 m yarıçap
    o.append(dyn(f'<circle class="cw" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/>'))
    o.append(f'<circle class="core draw" pathLength="1" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" style="--d:.2s;--t:.9s"/>')
    # yedi modül: programı olanın lekesi sırası gelince yanar
    for m, (x, y, a) in enumerate(hdr.MODS):
        px, py = at(x, y)
        wash = dyn(f'<rect class="wash w{owner[m]}" x="{f(-ML / 2)}" y="{f(-MW / 2)}" width="{f(ML)}" height="{f(MW)}"/>') if m in owner else ""
        o.append(f'<g class="fade" style="--d:{pc(0.25 + m * 0.06)}s"><g transform="translate({f(px)} {f(py)}) rotate({a})">{wash}'
                 f'<path class="{"ml u" if m == UNASSIGNED else "ml"}" d="{rect_sk(-ML / 2, -MW / 2, ML, MW, 0.4, 2.2)}"/></g></g>')
    tags = []
    for k, (_tr, _en, mods) in enumerate(PROGRAMS):
        for m in mods:
            tags.append(disc(*tag_at(m), k + 1, T_P[k] + 0.2))
    o.append(dyn(*tags))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: aynı modül, dört program
def icon(k):
    """Modülün içindeki simge (yerel koordinat: x 0..ML, y -MW/2..MW/2)."""
    h = MW / 2
    if k == 0:                                       # atölye: masa sıraları
        return "".join(f"M{f(14 + 27 * i)} {y}h16v8h-16z" for i in range(6) for y in (-11, 3))
    if k == 1:                                       # salon: sahne ve oturma yayları
        return "M16 -12V12" + "".join(f"M{44 + 19 * i} -13Q{51 + 19 * i} 0 {44 + 19 * i} 13" for i in range(7))
    if k == 2:                                       # idari: koridor ve oda bölmeleri
        return f"M8 5H{f(ML - 8)}" + "".join(f"M{30 + 28 * i} {f(-h)}V5" for i in range(5))
    return "".join(kit.circ(24 + 26 * i, -7 if i % 2 == 0 else 6, 5.5) for i in range(6))        # kafeterya: yuvarlak masalar


def key():
    o = ['<g class="p2">']
    # modülün ölçüsü: ilk satırın üstünde ve yanında
    y0 = ROW0
    o.append(f'<g class="fade" style="--d:.5s"><path class="dm" d="M{MX} {f(y0 - MW / 2 - 12)}H{f(MX + ML)}M{MX} {f(y0 - MW / 2 - 17)}v10M{f(MX + ML)} {f(y0 - MW / 2 - 17)}v10'
             f'M{f(MX + ML + 12)} {f(y0 - MW / 2)}V{f(y0 + MW / 2)}M{f(MX + ML + 7)} {f(y0 - MW / 2)}h10M{f(MX + ML + 7)} {f(y0 + MW / 2)}h10"/>'
             + text(MX + ML / 2, y0 - MW / 2 - 20, "40 m", "nm", None, ' text-anchor="middle"') + text(MX + ML + 20, y0 + 4.5, "8 m", "nm") + "</g>")
    for k, (tr, en, mods) in enumerate(PROGRAMS):
        y = ROW0 + k * ROW_H
        t = T_P[k]
        n = len(mods)
        o.append(f'<path class="ml fade" d="{rect_sk(MX, y - MW / 2, ML, MW, 0.4, 2.2)}" style="--d:{pc(0.4 + k * 0.08)}s"/>')
        o.append(dyn(
            f'<rect class="wash w{k}" x="{MX}" y="{f(y - MW / 2)}" width="{f(ML)}" height="{f(MW)}"/>',
            disc(MX - 26, y, k + 1, t),
            f'<g transform="translate({MX} {f(y)})"><path class="ic {M.cls("draw", t + 0.3, 0.9)}" pathLength="1" d="{icon(k)}"/></g>',
            f'<g class="{M.cls("show", t + 0.2, 0.4)}">' + text(NAME_X, y + 1, tr, "pn", en)
            + text(NAME_X, y + 19, f"{n} kol", "ps", f"{n} wing{'s' if n > 1 else ''}") + "</g>"))
    o.append(dyn(f'<g class="{M.cls("show", T_C + 0.5, 0.5)}">' + text(MX - 36, H - 16, "ayrı kollar, ortak merkez", "fn", "separate wings, one shared centre") + "</g>"))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = [], []
    for k, t in enumerate(T_P):
        nxt = T_P[k + 1] if k + 1 < len(T_P) else T_C
        # sırası gelen program koyu yanar, sıradaki gelince soluklaşıp kalır
        keys.append(kf(f"w{k}", f"0%,{p(t)}%{{fill-opacity:0}}", f"{p(t + 0.4)}%,{p(nxt)}%{{fill-opacity:.5}}",
                       f"{p(nxt + 0.4)}%,{R0}%{{fill-opacity:.24}}", f"{R1}%,100%{{fill-opacity:0}}"))
        rules.append(f".{NS} .w{k}{{animation:{NS}-w{k} {loop}}}")
    keys.append(kf("cw", f"0%,{p(T_C)}%{{fill-opacity:0}}", f"{p(T_C + 0.4)}%{{fill-opacity:.4}}", f"{p(T_C + 1.4)}%,{R0}%{{fill-opacity:.14}}",
                   f"{R1}%,100%{{fill-opacity:0}}"))
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .ml{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .ml.u{{stroke:var(--ink3);stroke-width:1.2}}
.{NS} .wash{{fill:var(--hot);fill-opacity:.24}}
.{NS} .core{{fill:none;stroke:var(--hot);stroke-width:1.5}}
.{NS} .cw{{fill:var(--hot);fill-opacity:.14;animation:{NS}-cw {loop}}}
.{NS} .dk{{fill:var(--hot)}}
.{NS} .dn{{font-size:12px;font-weight:600;fill:var(--paper)}}
.{NS} .ic{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .dm{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-linecap:round}}
.{NS} .nm{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .pn{{font-size:14.5px;font-weight:600;fill:var(--ink)}}
.{NS} .ps{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .fn{{font-size:14px;font-weight:600;fill:var(--hot)}}
{"".join(rules)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .nm,.{NS} .ps{{font-size:15px}}.{NS} .pn{{font-size:17px}}.{NS} .fn{{font-size:16.5px}}.{NS} .dn{{font-size:13px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}.{NS} .ml{{stroke-width:2.1}}.{NS} .ml.u{{stroke-width:1.5}}.{NS} .core{{stroke-width:1.9}}.{NS} .ic,.{NS} .dm{{stroke-width:1.5}}.{NS} .nm,.{NS} .ps{{font-size:15px}}.{NS} .pn{{font-size:17px}}.{NS} .fn{{font-size:16.5px}}.{NS} .dn{{font-size:13px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = plan() + key()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    used = sorted(m for _tr, _en, mods in PROGRAMS for m in mods) + [UNASSIGNED]
    assert sorted(used) == list(range(len(hdr.MODS)))                 # yedi modülün hepsi: altısı programlı, biri boş
    assert hdr.MOD_L / hdr.MOD_W == 5                                 # 8 m x 40 m
    for x, y in [at(*q) for q in _pts]:                               # kurgu sol panelin içinde
        assert 20 < x < 500 and 20 < y < H - 20, (x, y)
    assert ROW0 + (len(PROGRAMS) - 1) * ROW_H + MW / 2 + 40 < H and NAME_X + 180 < 520
    assert all(T_P[i] + 1.5 < T_P[i + 1] for i in range(len(T_P) - 1)) and T_P[-1] + 1.5 < T_C and T_C + 3 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "tasarim-fakultesi-program.svg"), build())
