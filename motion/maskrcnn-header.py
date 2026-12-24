# -*- coding: utf-8 -*-
"""MaskRCNN in Grasshopper başlık animasyonunun üreteci.

Tek bir cephe görseli, eklentinin sekiz bileşeninden oluşan Grasshopper
zincirinden geçer. Görselin küçük bir kopyası telde bileşenden bileşene
ilerler; büyük çizim her bileşende değişir:

  (giriş)                  görselin elle çizilmiş etiketleri belirir: etiketli veri
  Environment Setup        ortam hazır: görsel zincire girer
  Dataset Splitter         arkadaki görsel yığınından bir sayfa sola ayrılır: iki set
  Dataset Merger           iki sete de yeni görsel eklenir
  Dataset Cleaner & Fixer  köşesi kaymış etiket düzelir
  Model Training           model etiketlerin üstünden geçer; etiketler çekilir
  Detection & Inference    aynı cephede pencereler ve kapı maskelenir, kutulanır
  Model Analyzer           sonuç, etiketlerle üst üste konup karşılaştırılır
  Model Comparator         öteki modellerin kutuları belirip söner; en iyisi kalır

Yazı yalnız bileşen adlarıdır (sayfadaki adlarla). Sayı yoktur: yığınlardaki
görsel sayısı, bölme oranı ve kutuların yeri şemadır. Dataset Cleaner'ın dört
hatası sayfa içi animasyonun işidir; burada tek, adsız bir düzeltme vardır.

Geniş ekranda sekiz ad zincirin altında durur. Dar ekranda zincir sıkışır ve
yalnız çalışan bileşenin adı görünür; cephe çerçeveyi doldurur.

Kullanım:  python motion/maskrcnn-header.py     -> motion/maskrcnn-header.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, dyn           # noqa: E402

kit.seed(101)
NS = "mmr"

# bileşenler, sayfadaki adlarıyla: geniş ekranda iki satır, dar ekranda tek satır
NAMES = [("Environment", "Setup"), ("Dataset", "Splitter"), ("Dataset", "Merger"), ("Dataset Cleaner", "&amp; Fixer"),
         ("Model", "Training"), ("Detection", "&amp; Inference"), ("Model", "Analyzer"), ("Model", "Comparator")]
N = len(NAMES)

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 420
ZOOM = 2                                 # dar ekranda kök bu kadar büyür: görünen genişlik W / ZOOM
VIS = W / ZOOM
H_M = 770                                # dar ekran çerçevesi: --ar-m: 1200 / 770

# cephe görseli: çerçeve, duvar, açıklıklar
FX, FY, FW, FH = 330, 30, 540, 248
WALL0, WALL1 = FX + 34, FX + FW - 34
EAVE, GROUND = FY + 28, FY + FH - 20
MID = (EAVE + GROUND) / 2                # kat silmesi
BAYS, DOOR_BAY = 5, 2
BAY = (WALL1 - WALL0) / BAYS
WIN_W, WIN_H, DOOR_W, DOOR_H = 50, 56, 46, 84
LAB_M, BOX_M = 6, 2.5                    # elle çizilen etiketin ve modelin kutusunun açıklığa payı
CROOKED, CROOK = 3, (17, -10)            # köşesi kaymış etiket (üst sıra, dördüncü pencere) ve kayma
PHONE_DX = FX - 22                       # dar ekranda cephe sola çekilir


def bay_cx(k):
    return WALL0 + BAY * (k + 0.5)


# açıklıklar: (tür, x, y, en, boy); üst kat beş pencere, alt kat dört pencere ve bir kapı
OPEN = [("window", bay_cx(k) - WIN_W / 2, EAVE + 22, WIN_W, WIN_H) for k in range(BAYS)]
OPEN += [("door", bay_cx(k) - DOOR_W / 2, GROUND - DOOR_H, DOOR_W, DOOR_H) if k == DOOR_BAY
         else ("window", bay_cx(k) - WIN_W / 2, MID + 20, WIN_W, WIN_H) for k in range(BAYS)]
ORDER = sorted(range(len(OPEN)), key=lambda j: (OPEN[j][1], OPEN[j][2]))      # soldan sağa


def quad_around(o, m, jitter=0.0):
    _, x, y, w, h = o
    pts = [(x - m, y - m), (x + w + m, y - m), (x + w + m, y + h + m), (x - m, y + h + m)]
    return [(kit.jit(a, jitter), kit.jit(b, jitter)) for a, b in pts]


LABELS = [quad_around(o, LAB_M, 2.2) for o in OPEN]                  # elle tıklanmış gibi hafif oynak
BAD = list(LABELS[CROOKED])
BAD[1] = (BAD[1][0] + CROOK[0], BAD[1][1] + CROOK[1])

# görsel yığını: arkadaki sayfalar her sırada biraz yana ve yukarı kayar (artı sıra sağda, eksi sıra solda)
SHEET = (6, -5)
MAIN = (1, 2, 3)                         # sağ üstte kalan sayfalar: eğitim seti
MOVER = (4, -1)                          # Splitter'ın ayırdığı sayfa: sağdaki yığından soldaki yerine geçer (doğrulama seti)
NEW_MAIN, NEW_VAL = 4, -2                # Merger'in iki sete eklediği yeni sayfalar

# zincir, geniş ekran
PITCH, WY = 140, 330
BW, BH, BAND = 70, 46, 13
TW, TH = 30, 22                          # telde ilerleyen küçük görsel
NAME_Y = 377

# zincir, dar ekran
PITCH_N, WY_N = 66, 310
BW_N, BH_N, BAND_N = 39, 28, 8
TILE_N = 0.74
NAME_Y_N = 364
CORNER_N = 57                            # dar ekranda sağ alt köşe boş kalır (durdur / oynat düğmesinin 32 px'lik payı)
FS = 13.4                                # ad, geniş ekran (px)
FS_MID = ((769, 850, 19.1), (851, 1000, 17.3), (1001, 1100, 14.7))   # ara genişliklerde ad boyu
FS_N = 21                                # ad, dar ekran


def cx(i):
    return 110 + PITCH * i


def cxn(i):
    return 69 + PITCH_N * i


STOPS = [cx(0) - PITCH / 2] + [cx(i) + PITCH / 2 for i in range(N)]            # karonun durakları
STOPS_N = [cxn(0) - PITCH_N / 2] + [cxn(i) + PITCH_N / 2 for i in range(N)]

# ------------------------------------------------------------------ zamanlama (sn)
T = 16.0
D0 = 1.0
T_LAB, LAB_STEP, LAB_DRAW = 0.02, 0.055, 0.4         # etiketler: başlangıç, sıradaki etikete geçiş, çizim süresi
TS = [1.0, 2.2, 3.5, 4.8, 6.3, 8.1, 9.9, 11.4]       # bileşenlerin çalışmaya başladığı anlar
T_END = 12.9                                         # son bileşen bitti
MOVE = 0.6                                           # karonun bir bileşenin arkasından geçmesi
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 14.5, 14.9, 15.0, 15.2, 15.6
EASE = "cubic-bezier(.5,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)
LOOP = "var(--T) linear var(--d0) infinite backwards"


def poly(pts):
    return "M" + "L".join(f"{f(a)} {f(b)}" for a, b in pts) + "Z"


def box(x, y, w, h):
    return f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}Z"


def around(o, m, dx=0.0, dy=0.0):
    _, x, y, w, h = o
    return box(x - m + dx, y - m + dy, w + 2 * m, h + 2 * m)


def handles(pts):
    return "".join(f'<rect class="hd" x="{f(a - 2.4)}" y="{f(b - 2.4)}" width="4.8" height="4.8"/>' for a, b in pts)


# ------------------------------------------------------------------ cephe görseli
def sheet_xy(k):
    return FX + SHEET[0] * k, FY + SHEET[1] * abs(k)


def sheet(k, cls="ink h"):
    x, y = sheet_xy(k)
    return f'<path class="cover" d="{box(x, y, FW, FH)}"/><path class="{cls}" d="{kit.rect_sk(x, y, FW, FH, 0.35, 1.6)}"/>'


def pile():
    """Görselin arkasındaki yığın: Splitter bir sayfayı sola ayırır, Merger iki sete de yeni görsel ekler."""
    o = ['<g class="fade" style="--d:.45s">']
    o.append(dyn(f'<g class="{M.cls("drop", TS[2] + 0.6, 0.45)}">{sheet(NEW_VAL, "ns")}</g>',
                 f'<g class="vs">{sheet(MOVER[1])}</g>',
                 f'<g class="{M.cls("drop", TS[2] + 0.4, 0.45)}">{sheet(NEW_MAIN, "ns")}</g>'))
    o += [sheet(k) for k in reversed(MAIN)]
    o.append("</g>")
    return o


def building():
    """Görselin kendisi: iki katlı bir cephe, beş aks; üstte pencereler, altta ortada kapı."""
    o = [f'<path class="cover" d="{box(FX, FY, FW, FH)}"/>',
         f'<g class="fade" style="--d:.1s"><rect class="img" x="{FX}" y="{FY}" width="{FW}" height="{FH}"/></g>',
         draw_path("ink", kit.rect_sk(FX, FY, FW, FH, 0.4, 2.2), 0.0, 0.7)]
    wall = (seg(FX + 10, GROUND, FX + FW - 10, GROUND, 0.4, 0, 0.6) + seg(WALL0, GROUND, WALL0, EAVE - 7, 0.4, 0, 0.4)
            + seg(WALL1, GROUND, WALL1, EAVE - 7, 0.4, 0, 0.4) + seg(WALL0 - 12, EAVE, WALL1 + 12, EAVE, 0.4, 0, 0.5)
            + seg(WALL0 - 12, EAVE - 7, WALL1 + 12, EAVE - 7, 0.4, 0, 0.5)
            + seg(WALL0 - 12, EAVE, WALL0 - 12, EAVE - 7, 0.3, 0, 0) + seg(WALL1 + 12, EAVE, WALL1 + 12, EAVE - 7, 0.3, 0, 0))
    o.append(draw_path("fa", wall, 0.15, 0.7))
    o.append(draw_path("fb thin", seg(WALL0, MID, WALL1, MID, 0.3, 0, 0.4), 0.4, 0.5))
    parts = ""
    for kind, x, y, w, h in OPEN:
        if kind == "window":
            parts += (kit.rect_sk(x, y, w, h, 0.3, 0.9) + seg(x + w / 2, y, x + w / 2, y + h, 0.3, 0, 0.2)
                      + seg(x, y + h * 0.36, x + w, y + h * 0.36, 0.3, 0, 0.2) + seg(x - 4, y + h + 3.5, x + w + 4, y + h + 3.5, 0.3, 0, 0.2))
        else:
            parts += (seg(x, y + h, x, y, 0.3, 0, 0.2) + seg(x, y, x + w, y, 0.3, 0.9, 0.2) + seg(x + w, y, x + w, y + h, 0.3, 0, 0.2)
                      + kit.rect_sk(x + 7, y + 8, w - 14, h * 0.4, 0.3, 0.5) + kit.rect_sk(x + 7, y + 16 + h * 0.4, w - 14, h * 0.36, 0.3, 0.5)
                      + kit.circ(x + w - 5.5, y + h * 0.56, 1.3))
    o.append(f'<g class="fade" style="--d:.45s"><path class="fb" d="{parts}"/></g>')
    return o


def hatch(o, step=7.5):
    """Kapı maskesinin taraması: sınıfı pencereden ayırır."""
    _, x, y, w, h = o
    d = ""
    s = x + y + step
    while s < x + w + y + h:
        x0, x1 = max(x + 1, s - (y + h - 1)), min(x + w - 1, s - (y + 1))
        if x1 - x0 > 2:
            d += f"M{f(x0)} {f(s - x0)}L{f(x1)} {f(s - x1)}"
        s += step
    return d


def overlays():
    """Görselin üstünde değişen her şey: etiketler, düzeltme, öğrenme, maskeler, karşılaştırmalar."""
    t_gone = TS[4] + 1.25                             # model öğrendi: etiketler çekilir
    parts = []
    # etiketler: elle çizilmiş çokgenler ve köşe tutamakları
    for n, j in enumerate(ORDER):
        t = T_LAB + n * LAB_STEP
        if j == CROOKED:                              # Dataset Cleaner: kaymış köşe yerine oturur
            tc = TS[3]
            lab = (f'<g class="{M.cls("hide", tc + 0.35, 0.3)}"><path class="lab {M.cls("draw", t, LAB_DRAW)}" pathLength="1" d="{poly(BAD)}"/>'
                   f'<g class="{M.cls("show", t + 0.27, 0.2)}">{handles(BAD)}</g></g>'
                   f'<g class="{M.cls("show", tc + 0.55, 0.3)}"><path class="lab" d="{poly(LABELS[j])}"/>{handles(LABELS[j])}</g>'
                   f'<g class="{M.cls("hide", tc + 1.05, 0.35)}"><path class="fix {M.cls("draw", tc + 0.35, 0.55)}" pathLength="1" d="{poly(LABELS[j])}"/></g>')
        else:
            lab = (f'<path class="lab {M.cls("draw", t, LAB_DRAW)}" pathLength="1" d="{poly(LABELS[j])}"/>'
                   f'<g class="{M.cls("show", t + 0.27, 0.2)}">{handles(LABELS[j])}</g>')
        # Model Training: vurgu çizgisi etiketin üstünden geçer
        trace = f'<path class="trc {M.cls("draw", TS[4] + 0.3 + n * 0.05, 0.7)}" pathLength="1" d="{poly(LABELS[j])}"/>'
        parts.append(f'<g class="{M.cls("hide", t_gone, 0.4)}">{lab}{trace}</g>')
    # Detection & Inference: maske ve kutu, açıklık açıklık
    for n, j in enumerate(ORDER):
        kind, x, y, w, h = OPEN[j]
        t = TS[5] + 0.45 + n * 0.07
        if kind == "door":
            mask = (f'<g class="{M.cls("pop", t, 0.3)}"><rect class="mask d" x="{f(x + 1)}" y="{f(y + 1)}" width="{f(w - 2)}" height="{f(h - 2)}"/>'
                    f'<path class="hat" d="{hatch(OPEN[j])}"/></g>')
        else:
            mask = f'<rect class="mask {M.cls("pop", t, 0.3)}" x="{f(x + 1)}" y="{f(y + 1)}" width="{f(w - 2)}" height="{f(h - 2)}"/>'
        parts.append(mask + f'<path class="bbox {M.cls("draw", t + 0.12, 0.4)}" pathLength="1" d="{around(OPEN[j], BOX_M)}"/>')
    # Model Analyzer: etiketler kesikli çizgiyle geri gelir, sonuçla üst üste durur
    truth = "".join(f'<path class="gt" d="{poly(q)}"/>' for q in LABELS)
    parts.append(f'<g class="{M.cls("hide", TS[6] + 1.1, 0.3)}"><g class="{M.cls("show", TS[6] + 0.4, 0.3)}">{truth}</g></g>')
    # Model Comparator: öteki modellerin kutuları belirir, söner; en iyisinin kutuları kalınlaşır
    others = [("".join(f'<path class="gh" d="{around(o, 10)}"/>' for o in OPEN), 0.4),
              ("".join(f'<path class="gh" d="{around(o, 5.5, -4.5, 3.5)}"/>' for o in OPEN), 0.62)]
    ghosts = "".join(f'<g class="{M.cls("show", TS[7] + dt, 0.25)}">{g}</g>' for g, dt in others)
    parts.append(f'<g class="{M.cls("hide", TS[7] + 1.1, 0.3)}">{ghosts}</g>')
    best = "".join(f'<path class="bold" d="{around(o, BOX_M)}"/>' for o in OPEN)
    parts.append(f'<g class="{M.cls("show", TS[7] + 1.05, 0.3)}">{best}</g>')
    return [dyn(*parts)]


# ------------------------------------------------------------------ zincir
def tile(cls, y, k=1.0):
    """Telde ilerleyen küçük cephe görseli; tespitten sonra açıklıkları vurgu rengine döner."""
    r = lambda a, b, c, d: f"M{f(a * k)} {f(b * k)}h{f(c * k)}v{f(d * k)}h{f(-c * k)}Z"       # noqa: E731
    holes = "".join(r(*q) for q in ((-11, -6, 6, 8), (-3, -3, 6, 10), (5, -6, 6, 8)))
    body = (f'<path class="tb" d="{r(-TW / 2, -TH / 2, TW, TH)}"/><path class="tg" d="M{f(-12 * k)} {f(7 * k)}H{f(12 * k)}{holes}"/>'
            f'<path class="tm {M.cls("show", TS[5] + 0.7, 0.3)}" d="{holes}"/>')
    return dyn(f'<g transform="translate(0 {y})"><g class="{cls}"><g class="{M.cls("pop", 0.1, 0.3)}">{body}</g></g></g>')


def node(i, x, y, w, h, band, delay):
    x0, y0 = x - w / 2, y - h / 2
    o = [f'<g class="fade" style="--d:{pc(delay)}s">', f'<path class="cover" d="{box(x0, y0, w, h)}"/>',
         dyn(f'<g class="{M.cls("show", TS[i] + 0.25, 0.3)}">{kit.wash(x0, y0, w, h)}</g>'),
         f'<path class="ink" d="{kit.rect_sk(x0, y0, w, h, 0.4, 1.8)}"/>',
         f'<path class="solid" d="{kit.quad(x, y, band, h - h * 0.26, 0.5)}"/>']
    for side in (-1, 1):
        o.append(f'<circle class="grip" cx="{f(x + side * w / 2)}" cy="{f(y)}" r="{f(h * 0.07)}"/>')
    o.append("</g>")
    return o


def chain_wide():
    o = ['<g class="wide">', draw_path("wire", seg(14, WY, W - 14, WY, 0.3, 0, 0.5), 0.1, 0.7), tile("tl", WY)]
    for i, (a, b) in enumerate(NAMES):
        x = cx(i)
        o += node(i, x, WY, BW, BH, BAND, 0.2 + i * 0.06)
        o.append(f'<g class="fade" style="--d:{pc(0.3 + i * 0.06)}s"><text class="nm n{i}" x="{f(x)}" y="{NAME_Y}" text-anchor="middle">'
                 f'<tspan x="{f(x)}">{a}</tspan><tspan x="{f(x)}" dy="1.22em">{b}</tspan></text></g>')
    o.append("</g>")
    return o


def name_slot(i, size=FS_N, adv=0.62):
    """Dar ekranda çalışan bileşenin adı, bileşenin altında; kenara ya da sağ alt köşeye taşacaksa oraya yaslanır."""
    w = len(" ".join(NAMES[i]).replace("&amp;", "&")) * size * adv
    x = cxn(i)
    if x - w / 2 < 10:
        return 10, "start", w
    if x + w / 2 > VIS - CORNER_N:
        return VIS - CORNER_N, "end", w
    return x, "middle", w


def chain_narrow():
    o = ['<g class="narrow">', draw_path("wire", seg(8, WY_N, VIS - 8, WY_N, 0.3, 0, 0.4), 0.1, 0.7), tile("tln", WY_N, TILE_N)]
    names = []
    for i, (a, b) in enumerate(NAMES):
        x = cxn(i)
        o += node(i, x, WY_N, BW_N, BH_N, BAND_N, 0.2 + i * 0.06)
        tx, anchor, _ = name_slot(i)
        y = WY_N + BH_N / 2
        label = (f'<path class="car" d="M{f(x - 5.5)} {f(y + 13)}L{f(x)} {f(y + 5.5)}L{f(x + 5.5)} {f(y + 13)}"/>'
                 f'<text class="nn" x="{f(tx)}" y="{NAME_Y_N}" text-anchor="{anchor}">{a} {b}</text>')
        shown = f'<g class="{M.cls("show", TS[i] + 0.15, 0.25)}">{label}</g>'
        names.append(shown if i == N - 1 else f'<g class="{M.cls("hide", TS[i + 1], 0.2)}">{shown}</g>')
    o.append(dyn(*names))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def travel(name, stops):
    """Karo aralıklarda bekler; her bileşenin sırası gelince arkasından geçip sonraki aralığa çıkar."""
    rows = [f"0%,{p(TS[0])}%{{transform:translateX({f(stops[0])}px);animation-timing-function:{EASE}}}"]
    for i in range(N):
        until = TS[i + 1] if i < N - 1 else T_RESET - 0.01
        rows.append(f"{p(TS[i] + MOVE)}%,{p(until)}%{{transform:translateX({f(stops[i + 1])}px);animation-timing-function:{EASE}}}")
    rows.append(f"{R1}%,100%{{transform:translateX({f(stops[0])}px)}}")
    return (f"@keyframes {NS}-{name}{{{''.join(rows)}}}"
            f".{NS} .{name}{{transform:translateX({f(stops[-1])}px);animation:{NS}-{name} {LOOP}}}")


def names_css():
    """Geniş ekranda adlar: sırası gelmemiş soluk, çalışan vurgu renginde, biten siyah."""
    out = []
    for i in range(N):
        a, c = TS[i], (TS[i + 1] if i < N - 1 else T_END)
        out.append(f"@keyframes {NS}-n{i}{{0%,{p(a)}%{{fill:var(--ink3)}}{p(a + 0.25)}%,{p(c)}%{{fill:var(--hot)}}"
                   f"{p(c + 0.3)}%,{p(T_DIP0)}%{{fill:var(--ink)}}{p(T_DIP1)}%,100%{{fill:var(--ink3)}}}}"
                   f".{NS} .n{i}{{animation:{NS}-n{i} {LOOP}}}")
    return "\n".join(out)


def css():
    ts = TS[1] + 0.35
    (ax, ay), (bx, by) = sheet_xy(MOVER[0]), sheet_xy(MOVER[1])
    back = f"transform:translate({f(ax - bx)}px,{f(ay - by)}px)"       # ayrılan sayfa önce sağdaki yığının arkasında durur
    split = (f"@keyframes {NS}-vs{{0%,{p(ts)}%{{{back};animation-timing-function:{EASE}}}"
             f"{p(ts + 0.7)}%,{R0}%{{transform:translate(0,0)}}{R1}%,100%{{{back}}}}}"
             f".{NS} .vs{{animation:{NS}-vs {LOOP}}}")
    mid = "".join(f"@media (min-width:{a}px) and (max-width:{b}px){{.{NS} .nm{{font-size:{pc(s)}px}}}}" for a, b, s in FS_MID)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{pc(T)}s;--d0:{pc(D0)}s}}
.{NS} .narrow{{display:none}}
.{NS} .img{{fill:var(--ink);fill-opacity:.05}}
.{NS} .fa{{fill:none;stroke:var(--ink);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .fb{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .fb.thin{{stroke:var(--ink3);stroke-width:.9}}
.{NS} .ns{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round}}
.{NS} .lab{{fill:none;stroke:var(--ink);stroke-width:1.2;stroke-linejoin:round}}
.{NS} .hd{{fill:var(--paper);stroke:var(--ink);stroke-width:1.1}}
.{NS} .fix,.{NS} .trc{{fill:none;stroke:var(--hot);stroke-width:2.1;stroke-linejoin:round;stroke-linecap:round}}
.{NS} .mask{{fill:var(--hot);fill-opacity:.34}}
.{NS} .mask.d{{fill-opacity:.13}}
.{NS} .hat{{fill:none;stroke:var(--hot);stroke-width:1.3;stroke-linecap:round}}
.{NS} .bbox{{fill:none;stroke:var(--hot);stroke-width:1.2}}
.{NS} .bold{{fill:none;stroke:var(--hot);stroke-width:2.3;stroke-linejoin:round}}
.{NS} .gt{{fill:none;stroke:var(--ink);stroke-width:1.2;stroke-dasharray:3.5 3;stroke-linejoin:round}}
.{NS} .gh{{fill:none;stroke:var(--hot);stroke-width:1;stroke-dasharray:3 3}}
.{NS} .wire{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .grip{{fill:var(--paper);stroke:var(--ink);stroke-width:1.3}}
.{NS} .tb{{fill:var(--paper);stroke:var(--ink);stroke-width:1.3;stroke-linejoin:round}}
.{NS} .tg{{fill:none;stroke:var(--ink2);stroke-width:.9;stroke-linecap:round}}
.{NS} .tm{{fill:var(--hot)}}
.{NS} .car{{fill:none;stroke:var(--hot);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .nm{{font-size:{pc(FS)}px;fill:var(--ink)}}
.{NS} .nn{{font-size:{pc(FS_N)}px;fill:var(--ink)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {LOOP}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{split}
{travel("tl", STOPS)}
{travel("tln", STOPS_N)}
{names_css()}
{M.css()}
{mid}
@media (max-width:768px){{.{NS} .root{{transform:scale({ZOOM})}}.{NS} .fac{{transform:translateX({f(-PHONE_DX)}px)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}.{NS} .fa{{stroke-width:1.9}}.{NS} .fb{{stroke-width:1.5}}.{NS} .fb.thin{{stroke-width:1.2}}.{NS} .ns{{stroke-width:2}}.{NS} .lab,.{NS} .gt{{stroke-width:1.6}}.{NS} .hd{{stroke-width:1.4}}.{NS} .fix,.{NS} .trc{{stroke-width:2.7}}.{NS} .hat{{stroke-width:1.6}}.{NS} .bbox{{stroke-width:1.6}}.{NS} .bold{{stroke-width:2.9}}.{NS} .gh{{stroke-width:1.4}}.{NS} .wire{{stroke-width:1.6}}.{NS} .grip,.{NS} .tb{{stroke-width:1.6}}.{NS} .tg{{stroke-width:1.1}}{kit.phone_fonts(NS, {"nn": FS_N}, W, ZOOM)}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = ['<g class="fac">'] + pile() + building() + overlays() + ["</g>"] + chain_wide() + chain_narrow()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert N == 8 and len(TS) == N and len(STOPS) == N + 1                # sayfadaki sekiz modül
    # cephe: açıklıklar duvarın içinde, birbirine değmiyor; tek kapı ve zemine oturuyor
    assert [o[0] for o in OPEN].count("door") == 1 and len(OPEN) == 2 * BAYS
    for kind, x, y, w, h in OPEN:
        assert WALL0 + 8 < x and x + w < WALL1 - 8 and EAVE + 8 < y and y + h <= GROUND
        assert (y + h == GROUND) == (kind == "door")
    assert BAY - WIN_W > 2 * (LAB_M + 10) + 4                             # komşu etiketler ve hayalet kutular çakışmaz
    assert EAVE + 22 + WIN_H + 3.5 < MID - 8                              # üst sıra denizliği kat silmesinin üstünde
    assert abs((FX + FW / 2) - W / 2) < 1                                 # geniş ekranda cephe ortada
    for q in LABELS + [BAD]:                                              # etiketler görselin içinde
        assert all(FX + 4 < a < FX + FW - 4 and FY + 4 < b < FY + FH - 4 for a, b in q)
    assert BAD[1][0] + 6 < OPEN[CROOKED + 1][1] - LAB_M - 2.2             # kaymış köşe komşu etikete girmez
    # yığın: sayfalar çerçevenin içinde; dar ekranda iki yığın da görünür
    slots = MAIN + MOVER + (NEW_MAIN, NEW_VAL)
    top = min(sheet_xy(k)[1] for k in slots)
    left, right = min(sheet_xy(k)[0] for k in slots), max(sheet_xy(k)[0] for k in slots) + FW
    assert top > 4 and left - PHONE_DX >= 8 and right - PHONE_DX <= VIS - 8 and right < W - 4
    assert MOVER[0] == max(MAIN) + 1 and NEW_MAIN == MOVER[0]              # yeni sayfa, ayrılanın boşalttığı yere gelir
    assert MOVER[1] == -1 and NEW_VAL == -2                                # soldaki yığın: ayrılan sayfa ve yeni gelen
    # zincir: bileşenler ve karo çerçevede, karo iki bileşenin arasına sığar
    assert cx(0) - BW / 2 > 0 and cx(N - 1) + BW / 2 < W and FY + FH + 12 < WY - BH / 2
    assert STOPS[0] - TW / 2 > 6 and STOPS[-1] + TW / 2 < W - 6 and PITCH - BW >= TW + 16
    assert STOPS_N[0] - TW * TILE_N / 2 > 4 and STOPS_N[-1] + TW * TILE_N / 2 < VIS - 4 and PITCH_N - BW_N >= TW * TILE_N + 4
    assert FY + FH + 10 < WY_N - BH_N / 2 and NAME_Y_N + FS_N * 0.3 < H_M / ZOOM and NAME_Y + FS_MID[0][2] * 1.6 < H
    kit.phone_frame(W, H_M)
    for i in range(N):                                                    # dar ekranda ad çerçeveye sığar
        x, anchor, w = name_slot(i)
        left = x if anchor == "start" else x - w if anchor == "end" else x - w / 2
        assert left >= 8 and left + w <= VIS - CORNER_N, (i, left, w)
    # dar ekranda sağ alt köşe: zincir köşenin üstünde, son bileşenin imi köşenin solunda kalır
    assert WY_N + BH_N / 2 + 2 < H_M / ZOOM - CORNER_N and cxn(N - 1) + 5.5 < VIS - CORNER_N
    for size in (FS, FS_MID[0][2]):                                       # geniş ekranda komşu adlar birbirine değmez
        for row in (0, 1):
            half = [len(nm[row].replace("&amp;", "&")) * size * 0.62 / 2 for nm in NAMES]
            assert all(half[i] + half[i + 1] + size * 0.5 < PITCH for i in range(N - 1)), (size, row)
    for a, b, size in FS_MID:                                             # ara genişliklerde ad en az 11 px (çerçeve: ekranın %90'ı)
        assert a * 0.9 / W * size >= 11, (a, size)
    assert 1101 * 0.9 / W * FS >= 11
    # zaman: her bileşende karo geçer, değişim görülür; sonuç bir süre durur
    assert T_LAB + (len(OPEN) - 1) * LAB_STEP + LAB_DRAW + 0.08 <= TS[0]   # etiketler, ilk bileşen çalışmadan önce tamam
    assert all(TS[i + 1] - TS[i] >= MOVE + 0.5 for i in range(N - 1)) and T_END - TS[-1] >= 1.4
    assert TS[4] + 1.25 + 0.4 <= TS[5] + 0.45 and T_DIP0 - T_END >= 1.5 and T_DIP1 <= T_RESET <= T_UP0 < T_UP1 < T
    assert 12 <= T <= 18


if __name__ == "__main__":
    check()
    svg = build()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "maskrcnn-header.svg"), svg)
