# -*- coding: utf-8 -*-
"""GeoVisionAI sayfa içi animasyonu: altı yön görünüşünün yakalanması.

Sayfadaki "Cephe Görünüşlerinin Oluşturulması" bölümünü çizer:

  1. Mesh'in merkezindeki ortografik kamera sırayla altı yöne bakar: kuzey,
     güney, doğu, batı, tavan, taban. Bakış ortografik olduğu için görüş çerçevesi
     daralmadan, yüzey boyutunda ilerler (perspektif piramidi değil).
  2. Her görünüş bir imaj olur (PNG + JPEG).
  3. Alfa eşiği imajı siyah-beyaz maskeye çevirir: mesh'in olduğu yer beyaz,
     boşluk siyah (sayfadaki maske şeklinin b paneli). Ne yaptığı görülsün diye
     güney görünüşü büyür, eşik çizgisi üstünden geçer; sonra yerine döner ve
     öbür beşi de maskeye çevrilir. Güney görünüşü vurgulu kalır: sonraki
     animasyon (ölçekleme) o imajla başlar.

Maskede pencere delik değildir: pencere de mesh'in parçasıdır, beyaz kalır
(sayfadaki b panelinde de öyle). Maske yalnızca mesh'in imajdaki yerini verir.

Oda başlık animasyonundakiyle aynı odadır: kuzeyde kapı, güney ve doğuda birer
pencere, batıda yalnızca bir tablo. Kutunun ölçüleri şemadır; sayfada oda
ölçüsü yazmıyor, çizimde de sayı yok.

Dar ekranda iki panel aynı yerde sırayla görünür: önce oda ve kamera, sonra
görünüşler. Görünüşler orada, panel belirirken sırayla yerine oturur.

Kullanım:  python motion/geovisionai-capture.py    -> motion/geovisionai-capture.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, text, dyn                     # noqa: E402

kit.seed(3502)
NS = "mgvc"

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
H_M = 2 * H                                          # dar ekranda çerçeve: kök 2 kat büyür, tek panel görünür
PX = (40, 640)                                       # panellerin sol kenarı
A, B, HH = 176, 124, 104                             # kutunun genişliği, uzunluğu, yüksekliği (şema)
KR = 1.25                                            # odanın çizim ölçeği
C30, S30 = 0.866, 0.5
OX, OY = 260 - C30 * (A - B) / 2 * KR, 26 + HH * KR  # arka köşenin döşemedeki noktası (panel içi)
DIR_Y = 382                                          # bakılan yönün adının satırı
ORDER = ["N", "S", "E", "W", "ceil", "floor"]        # sayfadaki sıra: kuzey, güney, doğu, batı, tavan, taban
NAMES = {"N": ("kuzey", "north"), "S": ("güney", "south"), "E": ("doğu", "east"), "W": ("batı", "west"),
         "ceil": ("tavan", "ceiling"), "floor": ("taban", "floor")}
GRID = {"N": (0, 0), "E": (1, 0), "ceil": (2, 0), "S": (0, 1), "W": (1, 1), "floor": (2, 1)}
TW, TH, GX, ROW = 150, 96, 22, 138                   # görünüş karosu ve ızgara aralıkları
TY0, TOP_Y, LABEL_DY = 86, 64, 21                    # ızgaranın üstü, üst satır, karo adının karodan uzaklığı
GRID_W = 3 * TW + 2 * GX
K = 0.56                                             # yüzeyin karo içindeki ölçeği
ZOOM, ZS = "S", 2.3                                  # büyütülen görünüş ve büyütme oranı
ZCX, ZCY = GRID_W / 2, TY0 + (ROW + TH) / 2          # büyüyen karonun oturduğu yer: ızgaranın ortası
# yapı elemanları, yüzeyin kendi düzleminde: (tür, x, y, en, boy)
# Güney ve doğu pencereleri duvarın tam ortasındadır: kamera içeriden baktığı için bu iki
# duvarın görünüşü, kutuda dışarıdan çizilenin ayna görüntüsüdür; ortadaki pencere ikisinde de
# aynı yerde durur. Kuzey ve batı duvarı kutuda da içeriden göründüğü için böyle bir kısıt yok.
PARTS = {"N": ("door", 124, 34, 30, 70), "S": ("window", 51, 26, 74, 44), "E": ("window", 29, 26, 66, 44), "W": ("picture", 42, 30, 40, 24)}


def P(a, b, h):
    return OX + C30 * (a - b) * KR, OY + S30 * (a + b) * KR - h * KR


def size(name):
    """Yüzeyin eni ve boyu."""
    if name in ("N", "S"):
        return A, HH
    if name in ("E", "W"):
        return B, HH
    return A, B


def on_face(name, u, v):
    """Yüzeyin kendi düzlemindeki (u sağa, v aşağı) noktanın çizimdeki yeri."""
    if name == "N":
        return P(u, 0, HH - v)
    if name == "S":
        return P(u, B, HH - v)
    if name == "W":
        return P(0, B - u, HH - v)
    if name == "E":
        return P(A, B - u, HH - v)
    return P(u, v, HH if name == "ceil" else 0)


def quad(name, u0=0.0, v0=0.0, u1=None, v1=None):
    w, h = size(name)
    u1, v1 = (w if u1 is None else u1), (h if v1 is None else v1)
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in (on_face(name, u0, v0), on_face(name, u1, v0), on_face(name, u1, v1), on_face(name, u0, v1))) + "Z"


def tile_xy(name):
    col, row = GRID[name]
    return col * (TW + GX), TY0 + row * ROW


# yüzeyden kamera düzlemine (odanın ortasına) gidiş
OFFSET = {"N": (-C30 * B / 2 * KR, S30 * B / 2 * KR), "S": (C30 * B / 2 * KR, -S30 * B / 2 * KR),
          "W": (C30 * A / 2 * KR, S30 * A / 2 * KR), "E": (-C30 * A / 2 * KR, -S30 * A / 2 * KR),
          "floor": (0, -HH / 2 * KR), "ceil": (0, HH / 2 * KR)}

# ------------------------------------------------------------------ zamanlama (sn)
T = 15.2
D0 = 0.6
T_CAP, CAP_STEP, CAP_MOVE = 0.4, 0.95, 0.6           # altı yakalama
T_FMT = T_CAP + len(ORDER) * CAP_STEP + 0.1          # imajlar kaydedildi
SEQ = 6.5                                            # dar ekranda oda söner, görünüşler belirir
M_POP, M_STEP = SEQ + 0.1, 0.1                       # dar ekranda görünüşlerin yerine oturması
T_Z0, ZD = 7.5, 0.6                                  # güney görünüşü büyür
T_W0, T_W1 = 8.3, 9.6                                # eşik çizgisi geçer
T_Z1 = 10.3                                          # yerine döner
T_BW, BW_STEP = 11.0, 0.12                           # öbür beşi maskeye çevrilir
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 14.0, 14.4, 14.5, 14.7, 15.1
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def part_d(name, sx=1.0, ox=0.0, oy=0.0, flat=False):
    """Yüzeydeki yapı elemanının çizgisi; flat ise karonun içinde düz, değilse kutunun yüzeyinde."""
    kind, x, y, w, h = PARTS[name]

    def pt(u, v):
        return (ox + u * sx, oy + v * sx) if flat else on_face(name, u, v)

    d = "M" + "L".join(f"{f(a)} {f(b)}" for a, b in (pt(x, y), pt(x + w, y), pt(x + w, y + h), pt(x, y + h))) + "Z"
    if kind == "window":
        (a1, b1), (a2, b2) = pt(x + w / 2, y), pt(x + w / 2, y + h)
        d += f"M{f(a1)} {f(b1)}L{f(a2)} {f(b2)}"
    return d


# ------------------------------------------------------------------ sol panel: oda ve kamera
def room():
    o = ['<g class="p1">']
    back = "".join(quad(n) for n in ("floor", "N", "W"))
    o.append(f'<g class="fade" style="--d:.1s"><path class="bg" d="{back}"/><path class="tex" d="{back}" fill="url(#{NS}-dots)"/>'
             f'<path class="ink" d="{back}"/><path class="obj" d="{part_d("N")}{part_d("W")}"/>'
             f'<path class="ghost" d="{quad("S")}{quad("E")}{quad("ceil")}"/><path class="obj g" d="{part_d("S")}{part_d("E")}"/></g>')
    # kamera: kutunun merkezinde
    cx, cy = P(A / 2, B / 2, HH / 2)
    o.append(f'<g class="fade" style="--d:.4s"><rect class="cam" x="{f(cx - 11)}" y="{f(cy - 8)}" width="22" height="16" rx="3.5"/>'
             f'<circle class="lens" cx="{f(cx)}" cy="{f(cy)}" r="4.2"/></g>')
    # görüş çerçeveleri: kamera düzleminden yüzeye, daralmadan ilerler; altında bakılan yönün adı
    frames, labels = [], []
    for k, name in enumerate(ORDER):
        t0 = T_CAP + k * CAP_STEP
        frames.append(f'<path class="vf v{k}" d="{quad(name)}"/>')
        tr, en = NAMES[name]
        labels.append(f'<g class="{M.cls("hide", t0 + CAP_STEP - 0.1, 0.2)}"><g class="{M.cls("show", t0, 0.2)}">'
                      + text(260, DIR_Y, tr, "dir", en, ' text-anchor="middle"') + "</g></g>")
    o.append(dyn(*frames, *labels))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: altı görünüş
def silhouette(w, h, x0, y0):
    """Mesh'in imajdaki izi: kenarı oynak dikdörtgen (tarama kenarları düzgün değildir)."""
    pts = []
    n = 5
    for k in range(n):
        pts.append((x0 + w * k / n, y0))
    for k in range(3):
        pts.append((x0 + w, y0 + h * k / 3))
    for k in range(n):
        pts.append((x0 + w - w * k / n, y0 + h))
    for k in range(3):
        pts.append((x0, y0 + h - h * k / 3))
    return kit.blob(pts, 0.6, 2.2)


def tile(name):
    """Bir görünüşün üç katmanı: imaj, siyah-beyaz maske, çerçeve çizgisi."""
    tx, ty = tile_xy(name)
    w, h = size(name)
    sx, sy = tx + (TW - w * K) / 2, ty + (TH - h * K) / 2
    sil = silhouette(w * K, h * K, sx, sy)
    obj = part_d(name, K, sx, sy, True) if name in PARTS else ""
    frame = f"M{tx} {ty}h{TW}v{TH}h{-TW}Z"
    image = f'<path class="bg" d="{frame}"/><path class="tex" d="{sil}" fill="url(#{NS}-dots)"/><path class="obj" d="{sil}{obj}"/>'
    mask = f'<path class="blk" d="{frame}"/><path class="wht" d="{sil}"/>'
    return image, mask, kit.rect_sk(tx, ty, TW, TH, 0.35, 1.6)


def label(name, cls="lb"):
    tx, ty = tile_xy(name)
    return text(tx + TW / 2, ty + TH + LABEL_DY, NAMES[name][0], cls, NAMES[name][1], ' text-anchor="middle"')


def slot(name):
    tx, ty = tile_xy(name)
    return f'<rect class="slot" x="{tx}" y="{ty}" width="{TW}" height="{TH}"/>'


def tiles():
    others = [n for n in ORDER if n != ZOOM]
    o = ['<g class="p2">']
    # öbür beş görünüş: güney büyürken geri çekilir
    parts = []
    for i, name in enumerate(others):
        k = ORDER.index(name)
        image, mask, ink = tile(name)
        parts.append(f'<g class="{M.cls("pop", T_CAP + k * CAP_STEP + CAP_MOVE, 0.35)}"><g class="pq q{k}">{image}'
                     f'<g class="{M.cls("show", T_BW + i * BW_STEP, 0.4)}">{mask}</g><path class="ink" d="{ink}"/></g></g>')
    o.append('<g class="oth"><g class="fade" style="--d:.4s">' + "".join(slot(n) + label(n) for n in others) + "</g>"
             + dyn(*parts) + "</g>")
    # üst satır ve güney görünüşü
    o.append(f'<g class="fade" style="--d:.4s">{slot(ZOOM)}</g>')
    k = ORDER.index(ZOOM)
    tx, ty = tile_xy(ZOOM)
    image, mask, ink = tile(ZOOM)
    clip = f'clip-path="url(#{NS}-tile)"'
    # eşik çizgisi soldan sağa geçer: maske, çizginin geçtiği yerde belirir. Kırpma kutusu çizgiyle
    # birlikte kayar (wa), içindeki maske ters yöne kayarak yerinde kalır (wb).
    wipe = f'<g {clip}><g class="wa"><g {clip}><g class="wb">{mask}</g></g></g></g>'
    south = (f'<g class="{M.cls("pop", T_CAP + k * CAP_STEP + CAP_MOVE, 0.35)}"><g class="pq q{k}"><g class="zm">{image}{wipe}'
             f'<path class="wl" d="M{tx} {ty - 2}V{ty + TH + 2}"/><path class="ink" d="{ink}"/>'
             f'<g class="{M.cls("show", T_Z0, 0.4)}"><path class="hl" d="{kit.rect_sk(tx, ty, TW, TH, 0.3, 1.2)}"/></g></g></g></g>')
    o.append(dyn(
        f'<g class="{M.cls("hide", T_Z0, 0.4)}">{label(ZOOM)}</g><g class="{M.cls("show", T_Z0, 0.4)}">{label(ZOOM, "lb h")}</g>',
        f'<g class="{M.cls("show", T_FMT, 0.4)}">' + text(0, TOP_Y, "PNG + JPEG", "fmt") + "</g>",
        f'<g class="alf"><g class="{M.cls("show", T_W0, 0.4)}">'
        + text(0, TOP_Y, "→ alfa eşiği: siyah-beyaz maske", "lb", "→ alpha threshold: B/W mask") + "</g></g>",
        south))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
# Sayfa içi şeklin çerçevesi pencere genişliğinin bu kadarıdır (css; 1280 px'ten sonra 1088 px'te durur).
# Ara genişliklerde çizim küçüldükçe yazı boyu basamak basamak büyür: hiçbir genişlikte 11 px'in altına inmez.
BLOCK_SHARE = 0.85
FONT_STEPS = ((1200, None), (1000, 1199), (769, 999))    # (en dar pencere, en geniş pencere): masaüstü, iki ara basamak


def wide_fonts(sizes, vw):
    """Bir basamağın yazı boyları; basamağın en dar penceresinde (vw) 11 px'in altında kalan olursa durur."""
    for cls, size in sizes.items():
        px = size * BLOCK_SHARE * vw / W
        assert px >= kit.PHONE_MIN_PX - 0.05, f".{cls}: {vw} px pencerede {px:.1f} px, en az {kit.PHONE_MIN_PX} olmalı"
    return "".join(f".{NS} .{cls}{{font-size:{pc(size)}px}}" for cls, size in sizes.items())


FONTS = ({"lb": 13, "dir": 15, "fmt": 13}, {"lb": 15.6, "dir": 17, "fmt": 15.6}, {"lb": 20.5, "dir": 21.5, "fmt": 20.5})
ALF_X = (98, 112, 143, 134)                          # üst satırdaki ikinci yazının başı: üç basamak ve dar ekran


def view_frames(loop):
    out = ""
    for k, name in enumerate(ORDER):
        t0 = T_CAP + k * CAP_STEP
        dx, dy = OFFSET[name]
        away = f"transform:translate({pc(dx)}px,{pc(dy)}px)"
        out += (f"@keyframes {NS}-v{k}{{0%,{p(t0)}%{{{away};opacity:0}}{p(t0 + 0.08)}%{{{away};opacity:1;animation-timing-function:cubic-bezier(.5,0,.3,1)}}"
                f"{p(t0 + CAP_MOVE)}%{{transform:translate(0px,0px);opacity:1}}{p(t0 + CAP_MOVE + 0.3)}%,100%{{transform:translate(0px,0px);opacity:0}}}}"
                f".{NS} .v{k}{{animation:{NS}-v{k} {loop}}}")
    return out


def zoom_css(loop):
    """Güney görünüşünün büyümesi, eşik çizgisi ve büyürken kalemin aynı kalması."""
    cx, cy = tile_xy(ZOOM)[0] + TW / 2, tile_xy(ZOOM)[1] + TH / 2
    back = f"translate({pc(-cx)}px,{pc(-cy)}px)"
    small = f"transform:translate({pc(cx)}px,{pc(cy)}px) scale(1) {back}"
    big = f"transform:translate({pc(ZCX)}px,{pc(ZCY)}px) scale({ZS}) {back}"
    ease = f"animation-timing-function:{EASE}"
    a0, a1, b0, b1 = p(T_Z0), p(T_Z0 + ZD), p(T_Z1), p(T_Z1 + ZD)
    out = [f"@keyframes {NS}-zm{{0%,{a0}%{{{small};{ease}}}{a1}%,{b0}%{{{big};{ease}}}{b1}%,100%{{{small}}}}}",
           f".{NS} .zm{{animation:{NS}-zm {loop}}}"]
    for name, var, sel in (("zi", "--wi", ".zm .ink"), ("zo", "--wo", ".zm .obj"), ("zh", "--wh", ".zm .hl")):
        out.append(f"@keyframes {NS}-{name}{{0%,{a0}%{{stroke-width:var({var});{ease}}}"
                   f"{a1}%,{b0}%{{stroke-width:calc(var({var}) / {ZS});{ease}}}{b1}%,100%{{stroke-width:var({var})}}}}"
                   f".{NS} {sel}{{animation:{NS}-{name} {loop}}}")
    out.append(f"@keyframes {NS}-oth{{0%,{p(T_Z0 - 0.1)}%{{opacity:1}}{p(T_Z0 + 0.3)}%,{p(T_Z1 + 0.2)}%{{opacity:.2}}{b1}%,100%{{opacity:1}}}}"
               f".{NS} .oth{{animation:{NS}-oth {loop}}}")
    w0, w1 = p(T_W0), p(T_W1)
    for name, sign in (("wa", -1), ("wb", 1)):
        hid = f"transform:translateX({sign * TW}px)"
        out.append(f"@keyframes {NS}-{name}{{0%,{w0}%{{{hid}}}{w1}%,{R0}%{{transform:translateX(0px)}}{R1}%,100%{{{hid}}}}}"
                   f".{NS} .{name}{{animation:{NS}-{name} {loop}}}")
    out.append(f"@keyframes {NS}-wl{{0%,{p(T_W0 - 0.15)}%{{opacity:0;transform:translateX(0px)}}{w0}%{{opacity:1;transform:translateX(0px)}}"
               f"{w1}%{{opacity:1;transform:translateX({TW}px)}}{p(T_W1 + 0.2)}%,100%{{opacity:0;transform:translateX({TW}px)}}}}"
               f".{NS} .wl{{animation:{NS}-wl {loop}}}")
    return "\n".join(out)


def phone_pops(loop):
    """Dar ekranda görünüşler, panelleri belirirken sırayla yerine oturur.

    Hareket karonun iç sargısındadır (q0..q5) ve yalnız dar ekran bloğunda tanımlıdır. Dış sargıdaki
    masaüstü hareketine dokunulmaz: aynı elemanın animation-name'i ekran genişliğine göre değişseydi
    genişlik eşiği her aşıldığında o hareket baştan başlar, döngünün geri kalanından kopardı.
    """
    out = f".{NS} .pq{{transform-box:fill-box;transform-origin:50% 50%}}"
    for k in range(len(ORDER)):
        t = M_POP + k * M_STEP
        out += (f"@keyframes {NS}-mp{k}{{0%,{p(t)}%{{transform:scale(0);animation-timing-function:cubic-bezier(.3,1.5,.5,1)}}"
                f"{p(t + 0.35)}%,{R0}%{{transform:none}}{R1}%,100%{{transform:scale(0)}}}}"
                f".{NS} .q{k}{{animation:{NS}-mp{k} {loop}}}")
    return out


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    phone = kit.phone_fonts(NS, {"lb": 19, "dir": 20, "fmt": 19}, W, 2)
    wide_fonts(FONTS[0], FONT_STEPS[0][0])                                   # masaüstü boyları aşağıda elle yazılı
    steps = "".join(f"@media (min-width:769px) and (max-width:{hi}px){{{wide_fonts(FONTS[k], lo)}.{NS} .alf{{transform:translate({ALF_X[k]}px,0)}}}}"
                    for k, (lo, hi) in enumerate(FONT_STEPS) if hi)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s;--wi:1.7px;--wo:1.3px;--wh:2px}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .bg{{fill:var(--paper)}}
.{NS} .tex{{fill-opacity:.55}}
.{NS} .dots{{fill:var(--ink3)}}
.{NS} .obj{{fill:none;stroke:var(--ink2);stroke-width:var(--wo);stroke-linejoin:round;stroke-linecap:round}}
.{NS} .obj.g{{stroke:var(--ink3);stroke-width:1}}
.{NS} .ghost{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .slot{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .cam{{fill:var(--paper);stroke:var(--ink);stroke-width:1.6}}
.{NS} .lens{{fill:var(--hot)}}
.{NS} .vf{{fill:var(--hot);fill-opacity:.2;stroke:var(--hot);stroke-width:1.8;stroke-linejoin:round;opacity:0}}
.{NS} .blk{{fill:#161616}}
.{NS} .wht{{fill:#f4f4f4}}
.{NS} .hl{{fill:none;stroke:var(--hot);stroke-width:var(--wh);stroke-linecap:round}}
.{NS} .wl{{fill:none;stroke:var(--hot);stroke-width:calc(var(--wh) / {ZS});stroke-linecap:round;opacity:0}}
.{NS} .lb{{font-size:13px;fill:var(--ink3)}}
.{NS} .lb.h{{fill:var(--hot);font-weight:600}}
.{NS} .dir{{font-size:15px;font-weight:600;fill:var(--hot)}}
.{NS} .fmt{{font-size:13px;font-weight:600;fill:var(--ink)}}
.{NS} .alf{{transform:translate({ALF_X[0]}px,0)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{view_frames(loop)}
{M.css()}
{zoom_css(loop)}
{steps}
@media (max-width:768px){{.{NS}{{--wi:2.2px;--wo:1.5px;--wh:2.6px}}.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,0)}}{kit.base_css_mobile(NS)}.{NS} .vf{{stroke-width:2.2}}.{NS} .alf{{transform:translate({ALF_X[3]}px,0)}}{phone}{phone_pops(loop)}{kit.phone_sequence(NS, T, [("p1", 0, SEQ), ("p2", SEQ, T)])}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = room() + tiles()
    tx, ty = tile_xy(ZOOM)
    defs = (f'<defs><pattern id="{NS}-dots" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<circle class="dots" cx="2" cy="2" r=".9"/><circle class="dots" cx="6" cy="6" r=".9"/></pattern>'
            f'<clipPath id="{NS}-tile"><rect x="{tx}" y="{ty}" width="{TW}" height="{TH}"/></clipPath></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert ORDER == ["N", "S", "E", "W", "ceil", "floor"] and set(GRID) == set(ORDER)
    for name, (_, x, y, w, h) in PARTS.items():
        fw, fh = size(name)
        assert 0 < x and x + w < fw and 0 < y and y + h <= fh, name          # eleman yüzeyin içinde
        assert name not in ("S", "E") or 2 * x + w == fw, name               # içeriden bakılan ön duvarlarda ortada
    xs = [P(a, b, h)[0] for a in (0, A) for b in (0, B) for h in (0, HH)]
    ys = [P(a, b, h)[1] for a in (0, A) for b in (0, B) for h in (0, HH)]
    assert 0 < min(xs) and max(xs) < 520 and 16 < min(ys) and max(ys) < DIR_Y - 22 and DIR_Y + 8 < H
    assert GRID_W <= 520 and TY0 + ROW + TH + LABEL_DY + 8 < H
    assert max(size(n)[0] for n in ORDER) * K < TW - 16 and max(size(n)[1] for n in ORDER) * K < TH - 12
    # büyüyen görünüş ızgaranın içinde kalır; üst satırı ve alt sıranın adlarını örtmez
    assert 0 <= ZCX - TW * ZS / 2 and ZCX + TW * ZS / 2 <= GRID_W
    assert ZCY - TH * ZS / 2 > TOP_Y + 8 and ZCY + TH * ZS / 2 < TY0 + ROW + TH + LABEL_DY - 14
    assert ZOOM in PARTS and PARTS[ZOOM][0] == "window"                      # büyütülen imajda bir eleman var
    last = T_CAP + (len(ORDER) - 1) * CAP_STEP + CAP_MOVE                    # son görünüşün karoya varışı
    assert last + 0.35 < T_FMT < T_Z0 and T_Z0 + ZD < T_W0 < T_W1 < T_Z1 and T_Z1 + ZD <= T_BW
    assert T_BW + 4 * BW_STEP + 0.4 + 1.8 < T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T
    # dar ekran: oda görünürken yakalama biter; görünüşler paneli belirirken yerine oturur
    assert last <= SEQ - 0.5 and M_POP >= SEQ and M_POP + 5 * M_STEP + 0.35 <= T_Z0 and T_DIP1 <= T - 0.5 - 0.25
    # üst satır: ikinci yazı birincinin bitiminden sonra başlar, panelin içinde biter (mono yazıda harf eni 0,6 em)
    for em, x in zip([fonts["fmt"] for fonts in FONTS] + [19], ALF_X):
        assert len("PNG + JPEG") * 0.6 * em + 0.9 * em <= x, (em, x)
        assert x + len("→ alfa eşiği: siyah-beyaz maske") * 0.6 * em <= W - PX[1] - 8, (em, x)
    kit.phone_frame(W, H_M)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "geovisionai-capture.svg"), build())
