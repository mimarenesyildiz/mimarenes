# -*- coding: utf-8 -*-
"""MaskRCNN in Grasshopper sayfa içi animasyonu: veri seti temizliği.

Başlık animasyonunda Dataset Cleaner sekiz sahneden biridir; burada yakın plandır.
Sayfada adı geçen dört etiketleme hatası sırayla bulunur ve onarılır:

  1. yetim görsel            veri setinde etiketi olmayan görsel
  2. sınır dışı koordinat    köşesi görselin çerçevesi dışında kalan poligon
  3. kendini kesen poligon   köşe sırası bozuk, kenarları kesişen poligon
  4. dejenere maske          alanı olmayan poligon

Sayfa "altı farklı tanılama kontrolü" der ama dört hatayı sayar; çizim de
dördünü gösterir ve bunu altta söyler. Sayfa onarımın nasıl yapıldığını
anlatmaz; buradaki onarımlar (ayıklama, çerçeveye kırpma, köşeleri yeniden
sıralama, silme) bu hataların alışılmış çözümleridir ve bir yorumdur.

Soldaki cephe bir örnektir: bir kapı, iki pencere, üstlerinde VIA tarzı
poligon etiketleri (sayfa etiketlerin VIA JSON poligonu olduğunu söyler).

Kullanım:  python motion/maskrcnn-cleaner.py      -> motion/maskrcnn-cleaner.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

kit.seed(9502)
NS = "mmrc"

# sayfadaki sırayla: ad, İngilizce ad
CHECKS = [
    ("yetim görsel", "orphaned image"),
    ("sınır dışı koordinat", "out-of-bounds coordinate"),
    ("kendini kesen poligon", "self-intersecting polygon"),
    ("dejenere maske", "degenerate mask"),
]
TOTAL_CHECKS = 6                                     # sayfadaki "altı farklı tanılama kontrolü"

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
IMG = (20, 56, 420, 212)                             # etiketli görsel: x, y, en, boy
GROUND = IMG[1] + IMG[3] - 22
DOOR = (74, GROUND - 100, 54, 100)                    # x, y, en, boy
WIN_A = (184, 102, 84, 62)
WIN_B = (326, 102, 80, 62)
OUT = (IMG[0] + IMG[2] + 18, 94)                     # çerçevenin dışında kalan köşe
ROOF_Y = 80
SLIVER = ((196, ROOF_Y), (230, ROOF_Y), (264, ROOF_Y))   # alanı olmayan poligon: üç köşe aynı doğruda
TH_Y, TH_W, TH_H, TH_DX = 296, 66, 44, 84            # veri seti şeridi: küçük görseller
ORPHAN = 3                                           # etiketi olmayan görsel (sıfırdan sayılır)
ROW0, ROW_H = 112, 52                                # sağ panelde denetim satırları
ROW_W = 440


def rect_pts(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.2
T_E = (0.9, 3.3, 5.7, 8.1)                           # dört hatanın bulunduğu anlar
FIX, TICK = 1.0, 1.8                                 # bulunduktan sonra onarım ve onay
T_DONE = T_E[-1] + TICK + 0.6
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.0, 13.4, 13.5, 13.8, 14.2
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def polygon(pts, cls="an"):
    d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
    dots = "".join(f'<circle class="vx" cx="{f(x)}" cy="{f(y)}" r="2.6"/>' for x, y in pts)
    return f'<path class="{cls}" d="{d}"/>{dots}'


def spot(k, x, y, r=15):
    """Hatanın bulunduğu yer: halka ve numara; onarım onaylanınca kaybolur."""
    t = T_E[k]
    return (f'<g class="{M.cls("hide", t + TICK + 0.2, 0.3)}"><g class="{M.cls("pop", t, 0.35)}"><circle class="ring" cx="{f(x)}" cy="{f(y)}" r="{r}"/>'
            f'<circle class="dk" cx="{f(x + r + 4)}" cy="{f(y - r - 2)}" r="9"/>'
            + text(x + r + 4, y - r + 2, str(k + 1), "dn", None, ' text-anchor="middle"') + "</g></g>")


# ------------------------------------------------------------------ sol panel: etiketli görsel ve veri seti
def image():
    ix, iy, iw, ih = IMG
    o = ['<g class="p1">']
    o.append('<g class="fade" style="--d:.2s">' + text(ix, iy - 14, "etiketli görsel", "cp", "labelled image") + "</g>")
    # görsel: cephe eskizi
    facade = (seg(ix + 12, GROUND, ix + iw - 12, GROUND, 0.4, 0, 0.6) + seg(ix + 26, GROUND, ix + 26, ROOF_Y, 0.4, 0, 0.4)
              + seg(ix + iw - 26, GROUND, ix + iw - 26, ROOF_Y, 0.4, 0, 0.4) + seg(ix + 18, ROOF_Y, ix + iw - 18, ROOF_Y, 0.4, 0, 0.5))
    for x, y, w, h in (DOOR, WIN_A, WIN_B):
        facade += kit.rect_sk(x + 5, y + 5, w - 10, h - (5 if (x, y, w, h) == DOOR else 10), 0.3, 1.0)
    o.append(f'<g class="fade" style="--d:.1s"><rect class="img" x="{ix}" y="{iy}" width="{iw}" height="{ih}"/>'
             f'<path class="fc" d="{facade}"/><path class="ink" d="{kit.rect_sk(ix, iy, iw, ih, 0.4, 2)}"/></g>')
    parts = [f'<g class="fade" style="--d:.5s">{polygon(rect_pts(*DOOR))}</g>']
    # 2. sınır dışı koordinat: B penceresinin bir köşesi çerçevenin dışında; onarımda çerçeveye çekilir
    t = T_E[1]
    bx, by, bw, bh = WIN_B
    edge = (ix + iw, OUT[1] + 2)
    bad = [(bx, by), OUT, (bx + bw, by + bh), (bx, by + bh)]
    good = [(bx, by), edge, (bx + bw, by + bh), (bx, by + bh)]
    parts.append(f'<g class="fade" style="--d:.6s"><g class="{M.cls("hide", t + FIX + 0.5, 0.25)}">{polygon(bad)}</g>'
                 f'<g class="{M.cls("show", t + FIX + 0.5, 0.25)}">{polygon(good)}</g></g>')
    parts.append(spot(1, *OUT))
    # 3. kendini kesen poligon: A penceresinin köşe sırası bozuk
    t = T_E[2]
    a = rect_pts(*WIN_A)
    parts.append(f'<g class="fade" style="--d:.7s"><g class="{M.cls("hide", t + FIX, 0.3)}">{polygon([a[0], a[2], a[1], a[3]])}</g>'
                 f'<g class="{M.cls("show", t + FIX, 0.3)}">{polygon(a)}</g></g>')
    parts.append(spot(2, WIN_A[0] + WIN_A[2] / 2, WIN_A[1] + WIN_A[3] / 2, 20))
    # 4. dejenere maske: alanı olmayan poligon silinir
    t = T_E[3]
    parts.append(f'<g class="fade" style="--d:.8s"><g class="{M.cls("hide", t + FIX, 0.4)}">{polygon(list(SLIVER))}</g></g>')
    parts.append(spot(3, SLIVER[1][0], SLIVER[1][1]))
    # 1. yetim görsel: veri seti şeridinde etiketi olmayan görsel ayıklanır
    t = T_E[0]
    o.append('<g class="fade" style="--d:.3s">' + text(ix, TH_Y - 10, "veri seti", "cp", "dataset") + "</g>")
    for i in range(5):
        x = ix + i * TH_DX
        thumb = (f'<rect class="img" x="{x}" y="{TH_Y}" width="{TH_W}" height="{TH_H}"/>'
                 f'<path class="fc" d="M{x + 8} {TH_Y + TH_H - 8}h{TH_W - 16}M{x + 14} {TH_Y + TH_H - 8}v-24h{TH_W - 28}v24"/>'
                 f'<path class="ink h" d="{kit.rect_sk(x, TH_Y, TH_W, TH_H, 0.3, 1.2)}"/>')
        label = f'<path class="an" d="M{x + 24} {TH_Y + 18}h18v13h-18z"/>'
        if i == ORPHAN:
            parts.append(f'<g class="fade" style="--d:{pc(0.4 + i * 0.06)}s"><g class="orph">{thumb}</g>'
                         f'<path class="strike {M.cls("draw", t + FIX, 0.4)}" pathLength="1" d="M{x + 6} {TH_Y + TH_H - 6}L{x + TH_W - 6} {TH_Y + 6}"/></g>')
            parts.append(spot(0, x + TH_W / 2, TH_Y + TH_H / 2, 24))
        else:
            o.append(f'<g class="fade" style="--d:{pc(0.4 + i * 0.06)}s">{thumb}{label}</g>')
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: denetim listesi
def checklist():
    o = ['<g class="p2">']
    o.append('<g class="fade" style="--d:.3s">' + text(0, 40, "Dataset Cleaner &amp; Fixer", "tt")
             + f'<path class="rule" d="M0 {ROW0 - 34}H{ROW_W}"/></g>')
    parts = []
    for k, (tr, en) in enumerate(CHECKS):
        y = ROW0 + k * ROW_H
        t = T_E[k]
        o.append(f'<g class="fade" style="--d:{pc(0.4 + k * 0.08)}s"><circle class="dk" cx="12" cy="{y - 4.5}" r="10"/>'
                 + text(12, y, str(k + 1), "dn", None, ' text-anchor="middle"') + text(36, y, tr, "nm", en)
                 + f'<rect class="box" x="{ROW_W - 22}" y="{y - 15}" width="20" height="20" rx="3"/></g>')
        # sırası gelen satır yanar, onarım bitince onay işareti konur
        parts.append(f'<g class="{M.cls("hide", t + TICK + 0.4, 0.3)}"><rect class="hl {M.cls("show", t, 0.3)}" x="-8" y="{y - 26}" width="{ROW_W + 16}" height="42" rx="4"/></g>')
        parts.append(f'<g transform="translate({ROW_W - 12} {y - 5})"><path class="tick {M.cls("draw", t + TICK, 0.3)}" pathLength="1" d="M-5 .5l3.6 3.8l6.4 -8"/></g>')
    bottom = ROW0 + (len(CHECKS) - 1) * ROW_H + 28
    o.append(f'<g class="fade" style="--d:.7s"><path class="rule" d="M0 {bottom}H{ROW_W}"/>'
             + text(0, bottom + 24, "altı tanılama kontrolünden dördü", "cp", "four of the six diagnostic checks") + "</g>")
    parts.append(f'<g class="{M.cls("show", T_DONE, 0.5)}">' + text(0, bottom + 58, "etiketler temiz: eğitime hazır", "ok", "labels clean: ready for training") + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    t = T_E[0] + FIX
    orph = (f"@keyframes {NS}-orph{{0%,{p(t)}%{{opacity:1}}{p(t + 0.5)}%,{R0}%{{opacity:.25}}{R1}%,100%{{opacity:1}}}}"
            f".{NS} .orph{{opacity:.25;animation:{NS}-orph {loop}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .img{{fill:var(--ink);fill-opacity:.05}}
.{NS} .fc{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .an{{fill:var(--hot);fill-opacity:.16;stroke:var(--hot);stroke-width:1.6;stroke-linejoin:round}}
.{NS} .vx{{fill:var(--paper);stroke:var(--hot);stroke-width:1.4}}
.{NS} .ring{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-dasharray:3 3}}
.{NS} .dk{{fill:var(--ink)}}
.{NS} .dn{{font-size:11.5px;font-weight:600;fill:var(--paper)}}
.{NS} .strike{{fill:none;stroke:var(--ink);stroke-width:1.6;stroke-linecap:round}}
.{NS} .rule{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .box{{fill:none;stroke:var(--ink2);stroke-width:1.3}}
.{NS} .hl{{fill:var(--hot);fill-opacity:.14}}
.{NS} .tick{{fill:none;stroke:var(--hot);stroke-width:2.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .tt{{font-size:15px;font-weight:600;fill:var(--ink)}}
.{NS} .nm{{font-size:14.5px;fill:var(--ink)}}
.{NS} .cp{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .ok{{font-size:14px;font-weight:600;fill:var(--hot)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{orph}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .tt{{font-size:17.5px}}.{NS} .nm{{font-size:17px}}.{NS} .cp{{font-size:15px}}.{NS} .ok{{font-size:16.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS} .fc{{stroke-width:1.4}}.{NS} .an{{stroke-width:2}}.{NS} .ring{{stroke-width:1.9}}.{NS} .box{{stroke-width:1.6}}.{NS} .tt{{font-size:17.5px}}.{NS} .nm{{font-size:17px}}.{NS} .cp{{font-size:15px}}.{NS} .ok{{font-size:16.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = image() + checklist()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    ix, iy, iw, ih = IMG
    assert len(CHECKS) == 4 and TOTAL_CHECKS == 6                         # sayfada altı kontrol, dört ad
    for x, y, w, h in (DOOR, WIN_A, WIN_B):                                # kapı ve pencereler görselin içinde
        assert ix < x and x + w < ix + iw and iy < y and y + h <= GROUND
    assert OUT[0] > ix + iw and OUT[0] + 40 < 520                          # sınır dışı köşe gerçekten dışarıda
    assert len({q[1] for q in SLIVER}) == 1                                # dejenere poligonun köşeleri aynı doğruda
    assert TH_Y + TH_H + 20 < H and ix + 4 * TH_DX + TH_W <= ix + iw
    assert all(T_E[k] + TICK + 0.5 < T_E[k + 1] for k in range(3)) and T_DONE + 2 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "maskrcnn-cleaner.svg"), build())
