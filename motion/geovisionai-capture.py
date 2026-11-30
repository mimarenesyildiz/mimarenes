# -*- coding: utf-8 -*-
"""GeoVisionAI sayfa içi animasyonu: altı yön görünüşünün yakalanması.

Sayfadaki "Cephe Görünüşlerinin Oluşturulması" bölümünü çizer:

  1. Görüntü alanı (viewport) oranı denetlenir.
  2. Mesh'in merkezindeki ortografik kamera sırayla altı yöne bakar: kuzey,
     güney, doğu, batı, tavan, taban. Bakış ortografik olduğu için görüş çerçevesi
     daralmadan, yüzey boyutunda ilerler (perspektif piramidi değil).
  3. Her görünüş bir imaj olur (PNG + JPEG).
  4. Alfa eşiğiyle her imaj siyah-beyaz maskeye çevrilir: mesh'in olduğu yer
     beyaz, boşluk siyah (sayfadaki maske şeklinin b paneli).

Oda başlık animasyonundakiyle aynı odadır: kuzeyde kapı, güney ve doğuda birer
pencere, batıda yalnızca bir tablo. Kutunun ölçüleri şemadır; sayfada oda
ölçüsü yazmıyor, çizimde de sayı yok.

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
PX = (40, 640)                                       # panellerin sol kenarı
A, B, HH = 176, 124, 104                             # kutunun genişliği, uzunluğu, yüksekliği (şema)
C30, S30 = 0.866, 0.5
OX, OY = 260 - C30 * (A - B) / 2, 70 + HH            # arka köşenin döşemedeki noktası (panel içi)
ORDER = ["N", "S", "E", "W", "ceil", "floor"]        # sayfadaki sıra: kuzey, güney, doğu, batı, tavan, taban
NAMES = {"N": ("kuzey", "north"), "S": ("güney", "south"), "E": ("doğu", "east"), "W": ("batı", "west"),
         "ceil": ("tavan", "ceiling"), "floor": ("taban", "floor")}
GRID = {"N": (0, 0), "E": (1, 0), "ceil": (2, 0), "S": (0, 1), "W": (1, 1), "floor": (2, 1)}
TW, TH, GX, ROW = 150, 96, 22, 134                   # görünüş karosu ve ızgara aralıkları
TY0 = 52
K = 0.56                                             # yüzeyin karo içindeki ölçeği
# yapı elemanları, yüzeyin kendi düzleminde: (tür, x, y, en, boy)
# Güney ve doğu pencereleri duvarın tam ortasındadır: kamera içeriden baktığı için bu iki
# duvarın görünüşü, kutuda dışarıdan çizilenin ayna görüntüsüdür; ortadaki pencere ikisinde de
# aynı yerde durur. Kuzey ve batı duvarı kutuda da içeriden göründüğü için böyle bir kısıt yok.
PARTS = {"N": ("door", 124, 34, 30, 70), "S": ("window", 51, 26, 74, 44), "E": ("window", 29, 26, 66, 44), "W": ("picture", 42, 30, 40, 24)}


def P(a, b, h):
    return OX + C30 * (a - b), OY + S30 * (a + b) - h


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


OFFSET = {"N": (-C30 * B / 2, S30 * B / 2), "S": (C30 * B / 2, -S30 * B / 2), "W": (C30 * A / 2, S30 * A / 2),
          "E": (-C30 * A / 2, -S30 * A / 2), "floor": (0, -HH / 2), "ceil": (0, HH / 2)}      # yüzeyden kamera düzlemine

# ------------------------------------------------------------------ zamanlama (sn)
T = 14.5
D0 = 1.2
T_VP = 0.3
T_CAP, CAP_STEP, CAP_MOVE = 1.1, 1.0, 0.6
T_FMT = T_CAP + len(ORDER) * CAP_STEP + 0.2
T_BW = T_FMT + 1.0
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.6, 13.0, 13.1, 13.4, 13.8

M = kit.Moves(NS, T, T_RESET)
p = M.p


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
    # görüntü alanı denetimi
    o.append('<g class="fade" style="--d:.3s"><rect class="chip" x="6" y="14" width="26" height="18" rx="2"/>'
             + text(40, 28, "görüntü alanı uygun", "lb", "viewport OK") + "</g>")
    o.append(dyn(f'<g transform="translate(19 23)"><path class="tick {M.cls("pop", T_VP, 0.3)}" d="M-4 .2l3 3.2l5.2 -6.6"/></g>'))
    # kamera: kutunun merkezinde
    cx, cy = P(A / 2, B / 2, HH / 2)
    o.append(f'<g class="fade" style="--d:.5s"><rect class="cam" x="{f(cx - 9)}" y="{f(cy - 6.5)}" width="18" height="13" rx="3"/>'
             f'<circle class="lens" cx="{f(cx)}" cy="{f(cy)}" r="3.4"/></g>')
    o.append('<g class="fade" style="--d:.6s">' + text(260, 356, "merkezde ortografik kamera", "lb", "orthographic camera at the centre", ' text-anchor="middle"') + "</g>")
    # görüş çerçeveleri: kamera düzleminden yüzeye, daralmadan ilerler
    frames, labels = [], []
    for k, name in enumerate(ORDER):
        t0 = T_CAP + k * CAP_STEP
        frames.append(f'<path class="vf v{k}" d="{quad(name)}"/>')
        tr, en = NAMES[name]
        labels.append(f'<g class="{M.cls("hide", t0 + CAP_STEP - 0.1, 0.2)}"><g class="{M.cls("show", t0, 0.2)}">'
                      + text(260, 378, tr, "dir", en, ' text-anchor="middle"') + "</g></g>")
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


def tiles():
    o = ['<g class="p2">']
    o.append('<g class="fade" style="--d:.4s">'
             + "".join(f'<rect class="slot" x="{GRID[n][0] * (TW + GX)}" y="{TY0 + GRID[n][1] * ROW}" width="{TW}" height="{TH}"/>'
                       + text(GRID[n][0] * (TW + GX) + TW / 2, TY0 + GRID[n][1] * ROW + TH + 18, NAMES[n][0], "lb", NAMES[n][1], ' text-anchor="middle"')
                       for n in ORDER) + "</g>")
    parts = []
    for k, name in enumerate(ORDER):
        col, row = GRID[name]
        tx, ty = col * (TW + GX), TY0 + row * ROW
        w, h = size(name)
        sx, sy = tx + (TW - w * K) / 2, ty + (TH - h * K) / 2
        sil = silhouette(w * K, h * K, sx, sy)
        obj = part_d(name, K, sx, sy, True) if name in PARTS else ""
        t_in = T_CAP + k * CAP_STEP + CAP_MOVE
        frame = f"M{tx} {ty}h{TW}v{TH}h{-TW}Z"
        body = (f'<path class="bg" d="{frame}"/><path class="tex" d="{sil}" fill="url(#{NS}-dots)"/><path class="obj" d="{sil}{obj}"/>'
                f'<g class="{M.cls("show", T_BW + k * 0.15, 0.4)}"><path class="blk" d="{frame}"/><path class="wht" d="{sil}"/></g>'
                f'<path class="ink" d="{kit.rect_sk(tx, ty, TW, TH, 0.35, 1.6)}"/>')
        parts.append(f'<g class="{M.cls("pop", t_in, 0.35)}">{body}</g>')
    parts.append(f'<g class="{M.cls("show", T_FMT, 0.4)}">' + text(0, 30, "PNG + JPEG", "fmt") + "</g>")
    parts.append(f'<g class="{M.cls("show", T_BW, 0.4)}">' + text(108, 30, "→ alfa eşiği: siyah-beyaz maske", "lb", "→ alpha threshold: B/W mask") + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    frames = ""
    for k, name in enumerate(ORDER):
        t0 = T_CAP + k * CAP_STEP
        dx, dy = OFFSET[name]
        away = f"transform:translate({pc(dx)}px,{pc(dy)}px)"
        frames += (f"@keyframes {NS}-v{k}{{0%,{p(t0)}%{{{away};opacity:0}}{p(t0 + 0.08)}%{{{away};opacity:1;animation-timing-function:cubic-bezier(.5,0,.3,1)}}"
                   f"{p(t0 + CAP_MOVE)}%{{transform:translate(0px,0px);opacity:1}}{p(t0 + CAP_MOVE + 0.3)}%,100%{{transform:translate(0px,0px);opacity:0}}}}"
                   f".{NS} .v{k}{{animation:{NS}-v{k} {loop}}}")
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .bg{{fill:var(--paper)}}
.{NS} .tex{{fill-opacity:.55}}
.{NS} .dots{{fill:var(--ink3)}}
.{NS} .obj{{fill:none;stroke:var(--ink2);stroke-width:1.3;stroke-linejoin:round;stroke-linecap:round}}
.{NS} .obj.g{{stroke:var(--ink3);stroke-width:1}}
.{NS} .ghost{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .slot{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round}}
.{NS} .cam{{fill:var(--paper);stroke:var(--ink);stroke-width:1.6}}
.{NS} .lens{{fill:var(--hot)}}
.{NS} .chip{{fill:none;stroke:var(--ink2);stroke-width:1.3}}
.{NS} .tick{{fill:none;stroke:var(--hot);stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .vf{{fill:var(--hot);fill-opacity:.2;stroke:var(--hot);stroke-width:1.8;stroke-linejoin:round;opacity:0}}
.{NS} .blk{{fill:#161616}}
.{NS} .wht{{fill:#f4f4f4}}
.{NS} .lb{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .dir{{font-size:14px;font-weight:600;fill:var(--hot)}}
.{NS} .fmt{{font-size:13px;font-weight:600;fill:var(--ink)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{frames}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .lb{{font-size:15.5px}}.{NS} .dir{{font-size:17px}}.{NS} .fmt{{font-size:16px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS} .obj{{stroke-width:1.5}}.{NS} .vf{{stroke-width:2.2}}.{NS} .lb{{font-size:16px}}.{NS} .dir{{font-size:18px}}.{NS} .fmt{{font-size:16.5px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = room() + tiles()
    defs = (f'<defs><pattern id="{NS}-dots" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<circle class="dots" cx="2" cy="2" r=".9"/><circle class="dots" cx="6" cy="6" r=".9"/></pattern></defs>')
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
    assert 0 < min(xs) and max(xs) < 520 and 44 < min(ys) and max(ys) < 340
    assert 3 * TW + 2 * GX <= 520 and TY0 + ROW + TH + 22 < H
    assert max(size(n)[0] for n in ORDER) * K < TW - 16 and max(size(n)[1] for n in ORDER) * K < TH - 12
    assert T_BW + 6 * 0.15 + 2 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "geovisionai-capture.svg"), build())
