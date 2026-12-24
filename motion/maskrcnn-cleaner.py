# -*- coding: utf-8 -*-
"""MaskRCNN in Grasshopper sayfa içi animasyonu: veri seti temizliği.

Başlık animasyonunda Dataset Cleaner tek, adsız bir düzeltmedir; burada yakın plandır.
Sayfada adı geçen dört yaygın etiketleme hatası sırayla bulunur ve onarılır:

  1. yetim görsel            veri setinde etiketi olmayan görsel
  2. sınır dışı koordinat    köşeleri görselin çerçevesi dışında kalan poligon
  3. kendini kesen poligon   köşe sırası bozuk, kenarları kesişen poligon
  4. dejenere maske          alanı olmayan poligon

Ayrı bir liste yoktur. Geniş ekranda her hatanın adı çizimde, adını verdiği
parçanın yanında durur: hata bulununca belirir, onarılınca yanına onay konur.
Dar ekranda adlar çizimin üstünde tek satırda sırayla görünür (etkin hata);
satırın sonundaki dört kutu onarılanları sayar.

Sayfa onarımın nasıl yapıldığını anlatmaz; buradaki onarımlar (ayıklama,
çerçeveye kırpma, köşeleri yeniden sıralama, silme) bu hataların alışılmış
çözümleridir ve bir yorumdur. Çizimde sayı yoktur.

Görsel bir örnektir: bir kapı, bir pencere ve görselin sağ kenarında kesilen
ikinci bir pencere; üstlerinde VIA tarzı poligon etiketleri (sayfa etiketlerin
VIA JSON poligonu olduğunu söyler). Kesilen pencerenin etiketi görselin dışına
taşar; kırpılınca pencerenin görünen kısmını tam sarar.

Kullanım:  python motion/maskrcnn-cleaner.py      -> motion/maskrcnn-cleaner.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

kit.seed(9502)
NS = "mmrc"

# sayfadaki sırayla ve sayfadaki adlarla: ad, İngilizce ad
CHECKS = [
    ("yetim görsel", "orphaned image"),
    ("sınır dışı koordinat", "out-of-bounds coordinate"),
    ("kendini kesen poligon", "self-intersecting polygon"),
    ("dejenere maske", "degenerate mask"),
]
DONE = ("etiketler temiz: eğitime hazır", "labels clean: ready for training")
SET = ("veri seti", "dataset")

# ------------------------------------------------------------------ geometri
W, H = 1200, 420
ZOOM = 2.15                                          # dar ekranda kök bu kadar büyür
VIS = W / ZOOM                                       # dar ekranda görünen genişlik
H_M = 872                                            # dar ekran çerçevesi: --ar-m: 1200 / 872
IMG = (298, 52, 500, 236)                            # etiketli görsel: x, y, en, boy
IX, IY, IW, IH = IMG
EDGE = IX + IW                                       # görselin sağ kenarı
GROUND = IY + IH - 26
ROOF_Y = IY + 30
WALL_X = IX + 30
DOOR = (IX + 62, GROUND - 108, 58, 108)              # x, y, en, boy
WIN_A = (IX + 190, IY + 62, 100, 72)
WIN_B = (IX + 372, IY + 62, 128, 72)                 # sağ kenarda kesilen pencerenin görünen kısmı
OVER = 20                                            # B'nin etiketi çerçeveden bu kadar taşar
SLIVER = ((IX + 44, ROOF_Y), (IX + 89, ROOF_Y), (IX + 134, ROOF_Y))   # alanı olmayan poligon: üç köşe aynı doğruda
TH_Y, TH_W, TH_H, TH_DX = 312, 76, 50, 94            # veri seti şeridi: küçük görseller
N_TH = 5
ORPHAN = N_TH - 1                                    # etiketi olmayan görsel: şeridin sonunda, adı yanına sığsın diye
PHONE_DX = IX - 10                                   # dar ekranda çizim sola çekilir
ROW_N = 32                                           # dar ekranda etkin hata satırının taban çizgisi
BOX, BOX_GAP = 18, 6                                 # dar ekranda onay kutuları
SET_Y_N = TH_Y + TH_H + 26                           # dar ekranda "veri seti" yazısı
FS, FS_OK = 14.2, 14.5                               # geniş ekran yazı boyları
FS_MID = ((769, 850, 20.2), (851, 1000, 18.3), (1001, 1100, 15.6))    # ara genişliklerde yazı boyu
FS_N, FS_CP_N = 19.5, 18.5                           # dar ekran


def rect_pts(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.0
T_E = (0.9, 3.3, 5.7, 8.1)                           # dört hatanın bulunduğu anlar
FIX, TICK = 1.0, 1.8                                 # bulunduktan sonra onarım ve onay
T_DONE = T_E[-1] + TICK + 0.6
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.0, 13.4, 13.5, 13.8, 14.2
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)
LOOP = "var(--T) linear var(--d0) infinite backwards"
TICK_D = "M-5 .5l3.6 3.8l6.4 -8"


def dots(pts):
    return "".join(f'<circle class="vx" cx="{f(x)}" cy="{f(y)}" r="2.8"/>' for x, y in pts)


def polygon(pts, cls="an"):
    d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
    return f'<path class="{cls}" d="{d}"/>{dots(pts)}'


def found(k, shape):
    """Hatanın bulunduğu yer: kesikli işaret; onarım onaylanınca kaybolur."""
    t = T_E[k]
    return f'<g class="{M.cls("hide", t + TICK + 0.2, 0.3)}"><g class="{M.cls("pop", t, 0.35)}">{shape}</g></g>'


def ring(x, y, r):
    return f'<circle class="ring" cx="{f(x)}" cy="{f(y)}" r="{r}"/>'


def tick(k, x, y):
    return f'<g transform="translate({f(x)} {f(y)})"><path class="tick {M.cls("draw", T_E[k] + TICK, 0.3)}" pathLength="1" d="{TICK_D}"/></g>'


def label(k, x, y, anchor, leader):
    """Hatanın adı, çizimde adını verdiği parçanın yanında. Onay işareti adla parça arasında durur."""
    tr, en = CHECKS[k]
    tx = x + 22 if anchor == "start" else x - 22
    lab = (f'<g class="{M.cls("show", T_E[k] + 0.15, 0.3)}"><path class="ld" d="{leader}"/>'
           + text(tx, y, tr, "nm", en, f' text-anchor="{anchor}"') + "</g>")
    return lab + tick(k, x + (7 if anchor == "start" else -7), y - 5)


# ------------------------------------------------------------------ çizim: etiketli görsel ve veri seti
def drawing():
    o = ['<g class="p1">']
    # görsel: cephe eskizi; cephe sağda görselin dışına sürer
    bx, by, bw, bh = WIN_B
    facade = (seg(IX + 12, GROUND, EDGE, GROUND, 0.4, 0, 0.6) + seg(WALL_X, GROUND, WALL_X, ROOF_Y, 0.4, 0, 0.4)
              + seg(IX + 18, ROOF_Y, EDGE, ROOF_Y, 0.4, 0, 0.5))
    for x, y, w, h in (DOOR, WIN_A):
        facade += kit.rect_sk(x + 5, y + 5, w - 10, h - (5 if (x, y, w, h) == DOOR else 10), 0.3, 1.0)
    facade += seg(WIN_A[0] + WIN_A[2] / 2, WIN_A[1] + 5, WIN_A[0] + WIN_A[2] / 2, WIN_A[1] + WIN_A[3] - 5, 0.3, 0, 0.2)
    facade += (seg(EDGE, by + 5, bx + 5, by + 5, 0.3, 0, 0.3) + seg(bx + 5, by + 5, bx + 5, by + bh - 5, 0.3, 0.8, 0.3)
               + seg(bx + 5, by + bh - 5, EDGE, by + bh - 5, 0.3, 0, 0.3) + seg(bx + 71, by + 5, bx + 71, by + bh - 5, 0.3, 0, 0.2))
    o.append(f'<g class="fade" style="--d:.1s"><rect class="img" x="{IX}" y="{IY}" width="{IW}" height="{IH}"/>'
             f'<path class="fc" d="{facade}"/><path class="ink" d="{kit.rect_sk(IX, IY, IW, IH, 0.4, 2)}"/></g>')
    parts = [f'<g class="fade" style="--d:.5s">{polygon(rect_pts(*DOOR))}</g>']

    # 2. sınır dışı koordinat: B'nin etiketi görselin dışına taşar; onarımda çerçeveye kırpılır
    t = T_E[1]
    bad = [(bx, by), (EDGE + OVER, by), (EDGE + OVER, by + bh), (bx, by + bh)]
    good = rect_pts(bx, by, EDGE - bx, bh)
    d = lambda pts: "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"                    # noqa: E731
    parts.append(f'<g class="fade" style="--d:.6s"><path class="an {M.cls("hide", t + FIX + 0.25, 0.45)}" d="{d(bad)}"/>'
                 f'<path class="an {M.cls("show", t + FIX + 0.25, 0.45)}" d="{d(good)}"/>'
                 f'{dots([good[0], good[3]])}<g class="vb">{dots([good[1], good[2]])}</g></g>')
    parts.append(found(1, f'<rect class="ring" x="{f(EDGE + OVER - 13)}" y="{f(by - 13)}" width="26" height="{f(bh + 26)}" rx="13"/>'))
    parts.append('<g class="wide">' + label(1, EDGE + OVER + 46, by + bh / 2 + 5, "start",
                                            f"M{f(EDGE + OVER + 17)} {f(by + bh / 2)}H{f(EDGE + OVER + 36)}") + "</g>")

    # 3. kendini kesen poligon: A penceresinin köşe sırası bozuk
    t = T_E[2]
    a = rect_pts(*WIN_A)
    acx = WIN_A[0] + WIN_A[2] / 2
    parts.append(f'<g class="fade" style="--d:.7s"><g class="{M.cls("hide", t + FIX, 0.3)}">{polygon([a[0], a[2], a[1], a[3]])}</g>'
                 f'<g class="{M.cls("show", t + FIX, 0.3)}">{polygon(a)}</g></g>')
    parts.append(found(2, ring(acx, WIN_A[1] + WIN_A[3] / 2, 22)))
    parts.append('<g class="wide">' + label(2, acx - 100, IY - 18, "start", f"M{f(acx)} {f(IY - 10)}V{f(WIN_A[1] - 9)}") + "</g>")

    # 4. dejenere maske: alanı olmayan poligon silinir
    t = T_E[3]
    parts.append(f'<g class="fade" style="--d:.8s"><g class="{M.cls("hide", t + FIX, 0.4)}">{polygon(list(SLIVER))}</g></g>')
    parts.append(found(3, ring(SLIVER[1][0], SLIVER[1][1], 15)))
    parts.append('<g class="wide">' + label(3, IX - 36, ROOF_Y + 5, "end", f"M{f(IX - 26)} {ROOF_Y}H{f(SLIVER[0][0] - 9)}") + "</g>")

    # 1. yetim görsel: veri seti şeridinde etiketi olmayan görsel ayıklanır
    t = T_E[0]
    mid_y = TH_Y + TH_H / 2
    o.append('<g class="fade wide" style="--d:.3s">' + text(IX - 22, mid_y + 5, SET[0], "cp", SET[1], ' text-anchor="end"') + "</g>")
    o.append('<g class="fade narrow" style="--d:.3s">' + text(IX, SET_Y_N, SET[0], "cp", SET[1]) + "</g>")
    for i in range(N_TH):
        x = IX + i * TH_DX
        thumb = (f'<rect class="img" x="{x}" y="{TH_Y}" width="{TH_W}" height="{TH_H}"/>'
                 f'<path class="fc" d="M{x + 9} {TH_Y + TH_H - 9}h{TH_W - 18}M{x + 16} {TH_Y + TH_H - 9}v-27h{TH_W - 32}v27"/>'
                 f'<path class="ink h" d="{kit.rect_sk(x, TH_Y, TH_W, TH_H, 0.3, 1.2)}"/>')
        mark = f'<path class="an" d="M{x + 28} {TH_Y + 20}h20v15h-20z"/>'
        if i == ORPHAN:
            # küçük görsel şeritte kalır, yalnız soluklaşır; üstündeki çizgi her turda yeniden çizilir
            o.append(f'<g class="fade" style="--d:{pc(0.4 + i * 0.06)}s"><g class="orph">{thumb}</g></g>')
            parts.append(f'<path class="strike {M.cls("draw", t + FIX, 0.4)}" pathLength="1" d="M{x + 7} {TH_Y + TH_H - 7}L{x + TH_W - 7} {TH_Y + 7}"/>')
            parts.append(found(0, ring(x + TH_W / 2, mid_y, 24)))
            parts.append('<g class="wide">' + label(0, x + TH_W + 26, mid_y + 5, "start", f"M{x + TH_W + 6} {f(mid_y)}H{x + TH_W + 17}") + "</g>")
        else:
            o.append(f'<g class="fade" style="--d:{pc(0.4 + i * 0.06)}s">{thumb}{mark}</g>')
    parts.append(f'<g class="wide {M.cls("show", T_DONE, 0.5)}">' + text(IX, H - 20, DONE[0], "ok", DONE[1]) + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ dar ekran: tek satırlık etkin hata göstergesi
def box_x(k):
    return VIS - 12 - (len(CHECKS) - k) * BOX - (len(CHECKS) - 1 - k) * BOX_GAP


def indicator():
    o = ['<g class="narrow">']
    parts = []
    for k, (tr, en) in enumerate(CHECKS):
        t = T_E[k]
        x = box_x(k)
        o.append(f'<g class="fade" style="--d:{pc(0.4 + k * 0.06)}s"><rect class="box" x="{f(x)}" y="{ROW_N - BOX + 3}" width="{BOX}" height="{BOX}" rx="3"/></g>')
        parts.append(tick(k, x + BOX / 2, ROW_N - BOX / 2 + 3.5))
        until = T_E[k + 1] - 0.2 if k < len(CHECKS) - 1 else T_DONE - 0.1
        name = ring(10 + 9, ROW_N - 6.5, 8) + text(10 + 26, ROW_N, tr, "nm", en)
        parts.append(f'<g class="{M.cls("hide", until, 0.2)}"><g class="{M.cls("show", t, 0.3)}">{name}</g></g>')
    parts.append(f'<g class="{M.cls("show", T_DONE + 0.1, 0.5)}">' + text(10, ROW_N, DONE[0], "ok", DONE[1]) + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def css():
    t = T_E[0] + FIX
    orph = (f"@keyframes {NS}-orph{{0%,{p(t)}%{{opacity:1}}{p(t + 0.5)}%,{p(T_DIP1)}%{{opacity:.25}}{p(T_UP1)}%,100%{{opacity:1}}}}"
            f".{NS} .orph{{opacity:.25;animation:{NS}-orph {LOOP}}}")
    t = T_E[1] + FIX
    out = f"transform:translateX({OVER}px)"                    # taşan iki köşe çerçeveye çekilir
    clamp = (f"@keyframes {NS}-vb{{0%,{p(t)}%{{{out};animation-timing-function:{EASE}}}{p(t + 0.7)}%,{R0}%{{transform:translateX(0)}}"
             f"{R1}%,100%{{{out}}}}}.{NS} .vb{{animation:{NS}-vb {LOOP}}}")
    mid = "".join(f"@media (min-width:{a}px) and (max-width:{b}px){{.{NS} .nm,.{NS} .cp,.{NS} .ok{{font-size:{pc(s)}px}}}}"
                  for a, b, s in FS_MID)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{pc(T)}s;--d0:{pc(D0)}s}}
.{NS} .narrow{{display:none}}
.{NS} .img{{fill:var(--ink);fill-opacity:.05}}
.{NS} .fc{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .an{{fill:var(--hot);fill-opacity:.16;stroke:var(--hot);stroke-width:1.6;stroke-linejoin:round}}
.{NS} .vx{{fill:var(--paper);stroke:var(--hot);stroke-width:1.4}}
.{NS} .ring{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-dasharray:3 3}}
.{NS} .strike{{fill:none;stroke:var(--ink);stroke-width:1.6;stroke-linecap:round}}
.{NS} .ld{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 3;stroke-linecap:round}}
.{NS} .box{{fill:none;stroke:var(--ink2);stroke-width:1.3}}
.{NS} .tick{{fill:none;stroke:var(--hot);stroke-width:2.3;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .nm{{font-size:{pc(FS)}px;fill:var(--ink)}}
.{NS} .cp{{font-size:{pc(FS)}px;fill:var(--ink3)}}
.{NS} .ok{{font-size:{pc(FS_OK)}px;font-weight:600;fill:var(--hot)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {LOOP}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{orph}
{clamp}
{M.css()}
{mid}
@media (max-width:768px){{.{NS} .root{{transform:scale({ZOOM})}}.{NS} .p1{{transform:translateX({f(-PHONE_DX)}px)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}.{NS} .fc{{stroke-width:1.4}}.{NS} .an{{stroke-width:2}}.{NS} .ring{{stroke-width:1.8}}.{NS} .strike{{stroke-width:2}}.{NS} .box{{stroke-width:1.6}}.{NS} .tick{{stroke-width:2.6}}{kit.phone_fonts(NS, {"nm": FS_N, "cp": FS_CP_N, "ok": FS_N}, W, ZOOM)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = drawing() + indicator()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def width(s, size, adv=0.62):
    """Yazının kaplayacağı en çok genişlik (eş aralıklı yazı tipi, harf başına en çok 0,62 em)."""
    return len(s) * size * adv


def check():
    assert len(CHECKS) == 4                                                # sayfada adı geçen dört hata
    for x, y, w, h in (DOOR, WIN_A):                                       # kapı ve pencere görselin içinde
        assert IX < x and x + w < EDGE and IY < y and y + h <= GROUND
    assert WIN_B[0] + WIN_B[2] == EDGE and WIN_A[0] + WIN_A[2] + 40 < WIN_B[0]      # B görselin kenarında kesilir
    assert OVER > 12 and SLIVER[-1][0] + 30 < WIN_A[0]
    assert len({q[1] for q in SLIVER}) == 1 and IX < SLIVER[0][0]          # dejenere poligonun köşeleri aynı doğruda
    assert IY + IH + 12 < TH_Y and IX + (N_TH - 1) * TH_DX + TH_W <= EDGE and ORPHAN == N_TH - 1
    # adlar, en büyük yazı boyunda da yanındaki parçaya ve çerçeveye sığar (iki dilde)
    big = FS_MID[0][2]
    for lang in (0, 1):
        n = [c[lang] for c in CHECKS]
        assert IX + ORPHAN * TH_DX + TH_W + 26 + 22 + width(n[0], big) < W - 10          # yetim görsel: şeridin sağında
        assert EDGE + OVER + 46 + 22 + width(n[1], big) < W - 10                          # sınır dışı: görselin sağında
        assert WIN_A[0] + WIN_A[2] / 2 - 100 + 22 + width(n[2], big) < W - 10             # kendini kesen: görselin üstünde
        assert IX - 36 - 22 - width(n[3], big) > 10                                       # dejenere: görselin solunda
        assert IX - 22 - width(SET[lang], big) > 10 and IX + width(DONE[lang], big) < W - 10
        # dar ekran: ad ya da sonuç, onay kutularına değmez
        assert 10 + 26 + width(max(n, key=len), FS_N) < box_x(0) - 8 and 10 + width(DONE[lang], FS_N) < box_x(0) - 8
    assert IY - 18 - big > 4 and H - 20 + big * 0.3 < H and TH_Y + TH_H + 14 + big < H - 20 + 2
    # dar ekran: çizim, taşan etiket ve işareti çerçevede
    assert IX - PHONE_DX >= 8 and EDGE + OVER + 13 - PHONE_DX <= VIS - 6 and box_x(3) + BOX <= VIS - 8
    assert ROW_N + 8 < IY and SET_Y_N + FS_CP_N * 0.3 < H_M / ZOOM
    kit.phone_frame(W, H_M)
    for a, b, size in FS_MID:                                              # ara genişliklerde yazı en az 11 px (çerçeve: ekranın %85'i)
        assert a * 0.85 / W * size >= 11, (a, size)
    assert 1101 * 0.85 / W * FS >= 11
    assert all(T_E[k] + TICK + 0.5 < T_E[k + 1] for k in range(3)) and T_DONE + 2 < T_DIP0 and 12 <= T <= 18


if __name__ == "__main__":
    check()
    svg = build()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "maskrcnn-cleaner.svg"), svg)
