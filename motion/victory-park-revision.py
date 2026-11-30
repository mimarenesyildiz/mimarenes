# -*- coding: utf-8 -*-
"""Victory Park sayfa içi animasyonu: elle çizim ve algoritma.

Sayfadaki karşılaştırma kartlarının hareketli hali. İki panelde aynı iş var:
bir taş kılıfın (dikmenin) imalat paftaları.

  elle        paftalar tek tek çizilir ("her panel için ayrı çizim"); revizyon
              gelince çizilenler geçersiz kalır, baştan başlanır ("revizyon
              süreçleri uzun")
  algoritma   paftalar modelden bir kerede çıkar ("otomatik panel
              boyutlandırma"); revizyonda hepsi birlikte güncellenir ("anlık
              revizyon ve güncelleme")

Tırnak içindeki ifadeler sayfadaki kartlardandır. Sayı yoktur: sayfa süreyi
"aylar" ve "önemli ölçüde kısaldı" diye anlatır, oran vermez. On iki pafta bir
temsildir; elle çizimde üçünün bitmiş olması bir oran iddiası değildir.

Dikme ve pafta sayfadaki montaj şemasından (VTP-TAS-230): dikmenin derzleri o
paftadaki panel boylarıyla (319, 754, yedi kez 718, 779), paftadaki üç şerit
yüz enleriyle (775, 450, 383) orantılıdır. Revizyon örnek olarak bir paneli
eksiltir; gerçek bir revizyonun kaydı değildir.

Kullanım:  python motion/victory-park-revision.py  -> motion/victory-park-revision.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(7438)
NS = "mvpr"

# ------------------------------------------------------------------ veri (pafta VTP-TAS-230)
PANELS = [319, 754] + [718] * 7 + [779]              # bir yüzdeki panel boyları, üstten alta (mm)
FACES = [775, 450, 383]                              # üç yüzün eni (mm)
REVISED = PANELS[:2] + PANELS[3:]                    # revizyon örneği: bir panel eksik

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
PIER_X, PIER_W = 4, 32                               # dikme (modeldeki taş kılıf)
GROUND = 366
PIER_H = 270
MM = PIER_H / sum(PANELS)                            # dikmede mm -> birim
SW, SH = 60, 84                                      # pafta
COLS, ROWS = 4, 3
GX0, GY0, GDX, GDY = 170, 88, 78, 94                 # pafta ızgarası
NODE = (72, 206, 54, 40)                             # algoritma bileşeni: x, y, en, boy
DRAWN = 3                                            # elle çizimde revizyona kadar biten pafta
REDRAWN = 2                                          # revizyondan sonra yeniden çizilen


def slot(j):
    return GX0 + (j % COLS) * GDX, GY0 + (j // COLS) * GDY


# ------------------------------------------------------------------ zamanlama (sn)
T = 14.5
D0 = 1.2
DUR = 1.4                                            # bir paftanın elle çizimi
T_A = (1.0, 2.7, 4.4)                                # elle: ilk üç pafta
T_ALG = 1.0                                          # algoritma çalışır
T_REV = 6.6                                          # revizyon
T_OLD = 7.1                                          # elle çizilenler geçersiz kalır
T_UPD = 7.3                                          # algoritma hepsini günceller
T_B = (7.9, 9.6)                                     # elle: yeniden çizim
T_LBL = 8.3
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.6, 13.0, 13.1, 13.4, 13.8
EASE = "cubic-bezier(.6,0,.25,1)"

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ ortak parçalar
def pier_d(panels):
    """Dikme: iki düşey çizgi, üst kenar ve panel derzleri (zemine oturur)."""
    h = sum(panels) * MM
    top = GROUND - h
    x0, x1 = PIER_X, PIER_X + PIER_W
    d = seg(x0, GROUND, x0, top, 0.3, 1.5, 0.4) + seg(x1, GROUND, x1, top, 0.3, 1.5, 0.4) + seg(x0, top, x1, top, 0.3, 1.5, 0.3)
    y = top
    for mm in panels[:-1]:
        y += mm * MM
        d += f"M{x0} {f(y)}h{PIER_W}"
    return d, top


def sheet_def(name, panels):
    """Pafta: üstte antet, üç yüzün panel şeritleri, solda ölçü çizgisi, altta not kutusu.

    <use> ile çoğaldığı için kuralları tek sınıflıdır.
    """
    y0 = 15
    mm = 50 / sum(PANELS)                            # şeritlerde mm -> birim (ilk haliyle 50 birim)
    h = sum(panels) * mm
    k = 31 / sum(FACES)                              # şerit enleri yüz enleriyle orantılı
    strips, x = "", 12
    for face in FACES:
        w = face * k
        joints, y = "", y0
        for pm in panels[:-1]:
            y += pm * mm
            joints += f"M{f(x)} {f(y)}h{f(w)}"
        strips += f'<rect class="{NS}-st" x="{f(x)}" y="{y0}" width="{f(w)}" height="{f(h)}"/><path class="{NS}-sl" d="{joints}"/>'
        x += w + 5
    lines = (f"M0 9H{SW}M22 0v9M42 0v9"                                   # antet
             f"M0 {SH - 9}H{SW}M32 {SH - 9}v9"                            # not kutusu
             f"M6 {y0}V{f(y0 + h)}M4 {y0}h4M4 {f(y0 + h)}h4")              # ölçü çizgisi
    return (f'<g id="{NS}-{name}"><rect class="{NS}-sh" width="{SW}" height="{SH}" rx="1.5"/>{strips}'
            f'<path class="{NS}-sl" d="{lines}"/></g>')


def frame(title, sub):
    """İki panelde aynı olan: başlık, dikme (iki haliyle), revizyon etiketi, boş pafta yerleri."""
    o = [text(0, 30, title[0], "tt fade", title[1], ' style="--d:.1s"'), text(0, 50, sub[0], "sb fade", sub[1], ' style="--d:.2s"')]
    d1, top1 = pier_d(PANELS)
    d2, top2 = pier_d(REVISED)
    o.append(draw_path("ink", seg(PIER_X - 12, GROUND, PIER_X + PIER_W + 16, GROUND, 0.4, 0, 0.5), 0.1, 0.5))
    cut = f'<rect class="gone {M.cls("show", T_REV - 0.5, 0.3)}" x="{PIER_X}" y="{f(top1)}" width="{PIER_W}" height="{f(top2 - top1)}"/>'
    o.append('<g class="fade" style="--d:.3s">' + dyn(
        f'<g class="{M.cls("hide", T_REV, 0.4)}"><rect class="stone" x="{PIER_X}" y="{f(top1)}" width="{PIER_W}" height="{f(GROUND - top1)}"/>'
        f'<path class="pil" d="{d1}"/>{cut}</g>',
        f'<g class="{M.cls("show", T_REV, 0.4)}"><rect class="stone" x="{PIER_X}" y="{f(top2)}" width="{PIER_W}" height="{f(GROUND - top2)}"/>'
        f'<path class="pil" d="{d2}"/><rect class="slot" x="{PIER_X}" y="{f(top1)}" width="{PIER_W}" height="{f(top2 - top1)}"/></g>',
        f'<g class="{M.cls("pop", T_REV, 0.35)}">' + text(PIER_X, top1 - 12, "revizyon", "rv", "revision") + "</g>") + "</g>")
    slots = "".join(f'<rect class="slot" x="{slot(j)[0]}" y="{slot(j)[1]}" width="{SW}" height="{SH}" rx="1.5"/>' for j in range(COLS * ROWS))
    o.append(f'<g class="fade" style="--d:.4s">{slots}</g>')
    return o


def use(name, j, cls=""):
    x, y = slot(j)
    c = f' class="{cls}"' if cls else ""
    return f'<use{c} href="#{NS}-{name}" x="{x}" y="{y}"/>'


# ------------------------------------------------------------------ sol panel: elle
def manual():
    o = ['<g class="p1">'] + frame(("elle", "by hand"), ("her panel için ayrı çizim", "a separate drawing for every panel"))
    parts = []
    for j in range(DRAWN):
        x, y = slot(j)
        # ilk çizim: örtü yukarıdan aşağı açılır; revizyonda soluklaşır ve üstü çizilir
        old = (f'<g class="old">{use("s1", j)}<rect class="cv a{j}" x="{x - 2}" y="{y - 2}" width="{SW + 4}" height="{SH + 4}"/>'
               f'<path class="strike {M.cls("draw", T_OLD, 0.35)}" pathLength="1" d="M{x + 6} {y + SH - 8}L{x + SW - 6} {y + 8}"/></g>')
        parts.append(old)
        if j < REDRAWN:
            # yeniden çizim: eski pafta silinir, yenisi aynı yerde baştan çizilir
            parts.append(f'<g class="{M.cls("show", T_B[j], 0.02)}"><rect class="cover" x="{x - 2}" y="{y - 2}" width="{SW + 4}" height="{SH + 4}"/>'
                         f'{use("s2", j)}<rect class="cv b{j}" x="{x - 2}" y="{y - 2}" width="{SW + 4}" height="{SH + 4}"/></g>')
    # kalem: çizilen paftanın üstünde aşağı iner
    parts.append('<g class="pen"><path class="pb" d="M3 -3L17 -17"/><path class="pt" d="M0 0l5.5 -1.8l-3.7 -3.7z"/></g>')
    parts.append(f'<g class="{M.cls("show", T_LBL, 0.4)}">' + text(GX0, H - 12, "revizyon süreçleri uzun", "nt", "long revision cycles") + "</g>")
    o.append(dyn(*parts))
    # boş yerlerin noktalı çerçevesi örtünün üstünde de görünsün
    o.append("".join(f'<rect class="slot" x="{slot(j)[0]}" y="{slot(j)[1]}" width="{SW}" height="{SH}" rx="1.5"/>' for j in range(DRAWN)))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: algoritma
def algorithm():
    o = ['<g class="p2">'] + frame(("algoritma", "algorithm"), ("otomatik panel boyutlandırma", "automatic panel sizing"))
    nx, ny, nw, nh = NODE
    cy = ny + nh / 2
    # modelden bileşene, bileşenden pafta sıralarına teller
    wires = f"M{PIER_X + PIER_W + 4} {f(cy)}C{nx - 16} {f(cy)} {nx - 16} {f(cy)} {nx} {f(cy)}"
    for r in range(ROWS):
        ty = GY0 + r * GDY + SH / 2
        wires += f"M{nx + nw} {f(cy)}C{nx + nw + 22} {f(cy)} {GX0 - 30} {f(ty)} {GX0 - 8} {f(ty)}"
    o.append(draw_path("wire", wires, 0.4, 0.8))
    o.append(f'<g class="fade" style="--d:.4s"><rect class="node" x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="5"/>'
             f'<path class="nl" d="M{nx + 12} {ny + 13}h{nw - 24}M{nx + 12} {ny + 20}h{nw - 30}M{nx + 12} {ny + 27}h{nw - 24}"/>'
             f'<circle class="port" cx="{nx}" cy="{f(cy)}" r="3"/><circle class="port" cx="{nx + nw}" cy="{f(cy)}" r="3"/></g>')
    parts = [f'<rect class="glow" x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="5"/>']
    for j in range(COLS * ROWS):
        x, y = slot(j)
        parts.append(f'<g class="{M.cls("pop", T_ALG + 0.3 + j * 0.06, 0.3)}">{use("s1", j)}</g>')
        parts.append(f'<g class="{M.cls("show", T_UPD + j * 0.03, 0.25)}">{use("s2", j)}</g>')
        parts.append(f'<rect class="flash" x="{x}" y="{y}" width="{SW}" height="{SH}" rx="1.5"/>')
    parts.append(f'<g class="{M.cls("show", T_LBL, 0.4)}">' + text(GX0, H - 12, "anlık revizyon ve güncelleme", "nt h", "instant revisions and updates") + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def pen_track():
    """Kalemin yolu: çizilen paftanın üstünden altına iner, sonra sıradakine geçer."""
    def at(j, bottom):
        x, y = slot(j)
        return f"translate({x + SW - 14}px,{y + (SH - 6 if bottom else 6)}px)"

    rows = [f"0%,{p(T_A[0])}%{{transform:{at(0, False)}}}"]
    for j, t in enumerate(T_A):
        rows.append(f"{p(t)}%{{transform:{at(j, False)}}}")
        rows.append(f"{p(t + DUR)}%{{transform:{at(j, True)};animation-timing-function:{EASE}}}")
    rows.append(f"{p(T_OLD)}%{{transform:{at(DRAWN - 1, True)};animation-timing-function:{EASE}}}")
    for j, t in enumerate(T_B):
        rows.append(f"{p(t)}%{{transform:{at(j, False)}}}")
        rows.append(f"{p(t + DUR)}%{{transform:{at(j, True)};animation-timing-function:{EASE}}}")
    rest = at(REDRAWN, False)
    rows.append(f"{p(T_B[-1] + DUR + 0.4)}%,{R0}%{{transform:{rest}}}")
    rows.append(f"{R1}%,100%{{transform:{at(0, False)}}}")
    return kf("pen", *rows), rest


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    covers = ""
    for name, times in (("a", T_A), ("b", T_B)):
        for j, t in enumerate(times):
            covers += kf(f"{name}{j}", f"0%,{p(t)}%{{transform:scaleY(1)}}", f"{p(t + DUR)}%,{R0}%{{transform:scaleY(0)}}", f"{R1}%,100%{{transform:scaleY(1)}}")
            covers += f".{NS} .{name}{j}{{animation:{NS}-{name}{j} {loop}}}"
    pen, pen_rest = pen_track()
    pulse = lambda t: f"{p(t - 0.15)}%{{opacity:0}}{p(t + 0.1)}%{{opacity:.55}}{p(t + 0.7)}%{{opacity:0}}"      # noqa: E731
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS}-sh{{fill:var(--paper);stroke:var(--ink);stroke-width:1.2}}
.{NS}-st{{fill:var(--hot);fill-opacity:.22;stroke:var(--ink2);stroke-width:.8}}
.{NS}-sl{{fill:none;stroke:var(--ink2);stroke-width:.8;stroke-linecap:round}}
.{NS} .stone{{fill:var(--ink);fill-opacity:.07}}
.{NS} .pil{{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linecap:round}}
.{NS} .gone{{fill:var(--hot);fill-opacity:.4}}
.{NS} .slot{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 4.5;stroke-linecap:round}}
.{NS} .cv{{fill:var(--paper);transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0)}}
.{NS} .old{{opacity:.3;animation:{NS}-old {loop}}}
.{NS} .strike{{fill:none;stroke:var(--ink);stroke-width:1.6;stroke-linecap:round}}
.{NS} .pen{{transform:{pen_rest};animation:{NS}-pen {loop}}}
.{NS} .pb{{fill:none;stroke:var(--ink);stroke-width:5;stroke-linecap:round}}
.{NS} .pt{{fill:var(--hot);stroke:var(--hot);stroke-width:1;stroke-linejoin:round}}
.{NS} .wire{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .node{{fill:var(--paper);stroke:var(--ink);stroke-width:1.5}}
.{NS} .nl{{fill:none;stroke:var(--ink3);stroke-width:1.2;stroke-linecap:round}}
.{NS} .port{{fill:var(--paper);stroke:var(--ink);stroke-width:1.3}}
.{NS} .glow{{fill:var(--hot);opacity:0;animation:{NS}-glow {loop}}}
.{NS} .flash{{fill:var(--hot);opacity:0;animation:{NS}-flash {loop}}}
.{NS} .tt{{font-size:15.5px;font-weight:600;fill:var(--ink)}}
.{NS} .sb{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .rv{{font-size:12.5px;font-weight:600;fill:var(--hot)}}
.{NS} .nt{{font-size:13px;fill:var(--ink2)}}
.{NS} .nt.h{{font-weight:600;fill:var(--hot)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{kf("old", f"0%,{p(T_OLD)}%{{opacity:1}}", f"{p(T_OLD + 0.4)}%,{R0}%{{opacity:.3}}", f"{R1}%,100%{{opacity:1}}")}
{kf("glow", "0%{opacity:0}", pulse(T_ALG), pulse(T_REV + 0.5), "100%{opacity:0}")}
{kf("flash", f"0%,{p(T_UPD - 0.1)}%{{opacity:0}}", f"{p(T_UPD + 0.15)}%{{opacity:.5}}", f"{p(T_UPD + 0.9)}%,100%{{opacity:0}}")}
{pen}
{covers}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .tt{{font-size:18px}}.{NS} .sb,.{NS} .rv{{font-size:15px}}.{NS} .nt{{font-size:15.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS}-sh{{stroke-width:1.5}}.{NS}-st,.{NS}-sl{{stroke-width:1}}.{NS} .pil{{stroke-width:1.6}}.{NS} .slot{{stroke-width:1.3}}.{NS} .wire{{stroke-width:1.5}}.{NS} .tt{{font-size:18px}}.{NS} .sb,.{NS} .rv{{font-size:15px}}.{NS} .nt{{font-size:15.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = manual() + algorithm()
    defs = f'<defs>{sheet_def("s1", PANELS)}{sheet_def("s2", REVISED)}</defs>'
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert len(PANELS) == 10 and PANELS.count(718) == 7 and len(REVISED) == 9      # paftadaki panel dizisi
    assert slot(COLS * ROWS - 1)[0] + SW <= 520 and slot(COLS * ROWS - 1)[1] + SH < H - 28
    assert NODE[0] > PIER_X + PIER_W + 20 and NODE[0] + NODE[2] < GX0 - 30
    assert GROUND - PIER_H > 86                                                     # dikmenin üstünde etikete yer var
    assert all(T_A[i] + DUR < T_A[i + 1] for i in range(len(T_A) - 1)) and T_A[-1] + DUR < T_REV < T_OLD < T_UPD < T_B[0]
    assert T_B[0] + DUR < T_B[1] and T_B[-1] + DUR + 1.4 < T_DIP0 and DRAWN == len(T_A) and REDRAWN == len(T_B)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "victory-park-revision.svg"), build())
