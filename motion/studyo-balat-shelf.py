# -*- coding: utf-8 -*-
"""Stüdyo Balat sayfa içi animasyonu: tek ızgara, üç karakter.

Sayfadaki cümle: "Çelik raf sistemleri projenin her yerinde depolama ve
sergileme ihtiyaçlarına göre farklı karakterler kazandı: açık ofiste mekan
bölücü, yönetmen odalarında kitaplık, sosyal alanlarda sergileme ünitesi."

Solda çelik ızgara ön görünüşte sabit durur; dolgular o sırayla üç kez
değişir. Sağda üç rol satır satır yanar.

Izgaranın ölçüleri sayfadaki yönetmen odası çiziminden (studyo-balat-12):
34 cm'lik gözler, aralarında 1 cm'lik çubuk, bölme eni 159 cm (dört göz ve
17 cm'lik bir yarım göz), yükseklik 210 cm (altı sıra). İki bölme çizilir.

Dolguların yeri birer şemadır; üç görseldeki düzenin kopyası değildir.
Karakterleri ayıran şey yoğunluktur: bölücü seyrek ve geçirgen (açık ofis
izometriği), kitaplık kutulu ve raflı (yönetmen odası çizimi), sergileme
ünitesi panellerle neredeyse dolu (sosyal alan görseli).

Kullanım:  python motion/studyo-balat-shelf.py     -> motion/studyo-balat-shelf.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

kit.seed(2104)
NS = "mbls"

# ------------------------------------------------------------------ veri (yönetmen odası çizimi)
CELL, BAR = 34, 1                                    # göz ve çubuk (cm)
HALF = 17                                            # bölme sonundaki yarım göz (cm)
BAY = 159                                            # bölme eni (cm)
HEIGHT = 210                                         # yükseklik (cm)
COLS_PER_BAY, ROWS, BAYS = 4, 6, 2
# sayfadaki sırayla: yer, İngilizce yer, rol, İngilizce rol
ROLES = [
    ("açık ofis", "open office", "mekân bölücü", "space divider"),
    ("yönetmen odası", "director's room", "kitaplık", "bookshelves"),
    ("sosyal alan", "social area", "sergileme ünitesi", "display unit"),
]

# ------------------------------------------------------------------ geometri
W, H = 1200, 400
PX = (40, 640)                                       # panellerin sol kenarı
S = 1.22                                             # cm -> birim
GX, GY = 56, 78                                      # ızgaranın sol üst köşesi
PITCH = (CELL + BAR) * S
ROW0, ROW_H = 104, 66                                # sağ panelde rol satırları
ROW_W = 440


def col_x(c):
    """c. gözün sol kenarı ve eni (her bölmede 0-3 tam göz, 4 yarım göz)."""
    bay, i = divmod(c, COLS_PER_BAY + 1)
    x = GX + bay * BAY * S + i * PITCH + BAR * S
    return x, (HALF if i == COLS_PER_BAY else CELL) * S


def cell(c, r, cs=1, rs=1):
    """Gözlerin kapladığı dikdörtgen: x, y, en, boy."""
    x0, _ = col_x(c)
    x1, w1 = col_x(c + cs - 1)
    return x0, GY + r * PITCH + BAR * S, x1 + w1 - x0, rs * PITCH - BAR * S


# ------------------------------------------------------------------ dolgular: (tür, sütun, sıra, sütun sayısı, sıra sayısı)
DIVIDER = [("fold", c, r, 1, 1) for r in range(4) for c in (0, 1, 2, 3, 5, 6, 7, 8) if (c + r) % 2 == 0 and (c, r) not in ((2, 2), (7, 3), (8, 2))]
DIVIDER += [("box", 2, 2, 2, 1), ("box", 7, 3, 2, 1), ("shelf", 0, 4, 2, 1), ("shelf", 5, 4, 2, 1), ("fold", 3, 4, 1, 1), ("fold", 8, 4, 1, 1)]
BOOKCASE = [("box", 2, 0, 2, 1), ("box", 0, 2, 2, 1), ("box", 2, 3, 2, 1), ("box", 6, 1, 2, 1), ("box", 5, 3, 2, 1), ("box", 7, 4, 2, 1),
            ("shelf", 0, 0, 2, 1), ("shelf", 2, 1, 2, 1), ("shelf", 0, 4, 2, 1), ("shelf", 5, 0, 2, 1), ("shelf", 7, 2, 2, 1), ("shelf", 5, 5, 2, 1),
            ("fold", 0, 1, 1, 1), ("fold", 1, 3, 1, 1), ("fold", 2, 2, 1, 1), ("fold", 8, 1, 1, 1), ("fold", 5, 2, 1, 1), ("fold", 2, 4, 1, 1)]
DISPLAY = [("panel", 0, 0, 2, 1), ("box", 2, 0, 1, 1), ("panel", 3, 0, 2, 1), ("panel", 5, 0, 1, 2), ("panel", 6, 0, 2, 1), ("box", 8, 0, 1, 1),
           ("box", 0, 1, 1, 1), ("panel", 1, 1, 2, 1), ("panel", 3, 1, 1, 2), ("panel", 6, 1, 2, 1), ("panel", 8, 1, 2, 1),
           ("panel", 0, 2, 2, 1), ("panel", 2, 2, 1, 2), ("box", 5, 2, 1, 1), ("panel", 6, 2, 1, 2), ("panel", 7, 2, 2, 1),
           ("panel", 0, 3, 1, 2), ("box", 1, 3, 1, 1), ("panel", 3, 3, 2, 1), ("panel", 5, 3, 1, 1), ("box", 7, 3, 1, 1), ("panel", 8, 3, 2, 1),
           ("panel", 1, 4, 2, 1), ("box", 3, 4, 1, 1), ("panel", 5, 4, 2, 1), ("panel", 7, 4, 1, 2), ("panel", 8, 4, 2, 1),
           ("panel", 0, 5, 1, 1), ("panel", 1, 5, 2, 1), ("panel", 3, 5, 2, 1), ("box", 5, 5, 1, 1), ("panel", 6, 5, 1, 1)]
VARIANTS = (DIVIDER, BOOKCASE, DISPLAY)

# ------------------------------------------------------------------ zamanlama (sn)
T = 15.0
D0 = 1.2
T_V = (1.0, 5.0, 9.0)                                # üç karakterin başlangıcı
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 13.0, 13.4, 13.5, 13.8, 14.2

M = kit.Moves(NS, T, T_RESET)
p = M.p


def piece(kind, c, r, cs, rs, t):
    x, y, w, h = cell(c, r, cs, rs)
    cls = M.cls("pop", t, 0.3)
    if kind == "box":                                # masif ahşap kutu: önü açık, arkası görünür
        return (f'<g class="{cls}"><rect class="bx" x="{f(x + 1.5)}" y="{f(y + 1.5)}" width="{f(w - 3)}" height="{f(h - 3)}"/>'
                f'<rect class="bi" x="{f(x + 7)}" y="{f(y + 7)}" width="{f(w - 14)}" height="{f(h - 14)}"/></g>')
    if kind == "panel":                              # düz panel
        return f'<rect class="pn {cls}" x="{f(x + 1.5)}" y="{f(y + 1.5)}" width="{f(w - 3)}" height="{f(h - 3)}"/>'
    if kind == "fold":                               # açılı duran panel
        return f'<path class="fd {cls}" d="M{f(x + 2)} {f(y + 1.5)}L{f(x + w * 0.62)} {f(y + 5)}V{f(y + h - 5)}L{f(x + 2)} {f(y + h - 1.5)}Z"/>'
    # raf: gözün altında tabla, üstünde birkaç kitap
    books = "".join(f"M{f(x + 8 + i * 6)} {f(y + h - 4)}v{-(h * 0.5 + (3 if i % 2 else 0)):.1f}" for i in range(4))
    return f'<g class="{cls}"><path class="sh" d="M{f(x + 1)} {f(y + h - 2.5)}h{f(w - 2)}"/><path class="bk" d="{books}"/></g>'


# ------------------------------------------------------------------ sol panel: ızgara ve dolgular
def grid():
    o = ['<g class="p1">']
    x_end = GX + BAYS * BAY * S
    y_end = GY + HEIGHT * S
    o.append(draw_path("ink", seg(GX - 26, y_end, x_end + 26, y_end, 0.4, 0, 0.6), 0.1, 0.6))
    lines = ""
    for bay in range(BAYS):
        for i in range(COLS_PER_BAY + 2):
            x = GX + bay * BAY * S + (i * PITCH if i <= COLS_PER_BAY else BAY * S) + BAR * S / 2
            lines += f"M{f(x)} {GY}V{f(y_end)}"
    for r in range(ROWS + 1):
        y = GY + r * PITCH + BAR * S / 2 if r < ROWS else y_end - BAR * S / 2
        lines += f"M{GX} {f(y)}H{f(x_end + BAR * S)}"
    o.append(draw_path("st", lines, 0.2, 1.0))
    # ölçüler: bir göz, bir bölme, yükseklik
    x0, w0 = col_x(0)
    xb = GX + BAY * S
    o.append(f'<g class="fade" style="--d:.9s"><path class="dm" d="M{f(x0)} {GY - 12}h{f(w0)}M{f(x0)} {GY - 17}v10M{f(x0 + w0)} {GY - 17}v10'
             f'M{f(GX)} {GY - 36}H{f(xb)}M{f(GX)} {GY - 41}v10M{f(xb)} {GY - 41}v10'
             f'M{f(x_end + 18)} {GY}V{f(y_end)}M{f(x_end + 13)} {GY}h10M{f(x_end + 13)} {f(y_end)}h10"/>'
             + text(x0 + w0 + 8, GY - 8, str(CELL), "nb") + text((GX + xb) / 2, GY - 42, str(BAY), "nb", None, ' text-anchor="middle"')
             + text(x_end + 26, (GY + y_end) / 2 + 5, str(HEIGHT), "nb") + text(x_end + 26, (GY + y_end) / 2 + 22, "cm", "cp") + "</g>")
    parts = []
    for v, items in enumerate(VARIANTS):
        body = "".join(piece(kind, c, r, cs, rs, T_V[v] + (k % 9) * 0.07) for k, (kind, c, r, cs, rs) in enumerate(items))
        if v < len(VARIANTS) - 1:
            body = f'<g class="{M.cls("hide", T_V[v + 1] - 0.45, 0.35)}">{body}</g>'
        parts.append(body)
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ sağ panel: üç rol
def roles():
    o = ['<g class="p2">']
    o.append('<g class="fade" style="--d:.3s">' + text(0, 40, "tek ızgara, üç karakter", "tt", "one grid, three characters") + "</g>")
    parts = []
    for k, (place, place_en, role, role_en) in enumerate(ROLES):
        y = ROW0 + k * ROW_H
        o.append(f'<g class="fade" style="--d:{pc(0.4 + k * 0.08)}s"><circle class="dk" cx="12" cy="{y - 5}" r="10"/>'
                 + text(12, y - 0.5, str(k + 1), "dn", None, ' text-anchor="middle"')
                 + text(36, y - 8, place, "cp", place_en) + text(36, y + 12, role, "rl", role_en) + "</g>")
        hl = f'<rect class="hl {M.cls("show", T_V[k], 0.3)}" x="-8" y="{y - 32}" width="{ROW_W + 16}" height="56" rx="4"/>'
        parts.append(hl if k == len(ROLES) - 1 else f'<g class="{M.cls("hide", T_V[k + 1] - 0.3, 0.3)}">{hl}</g>')
    bottom = ROW0 + (len(ROLES) - 1) * ROW_H + 40
    o.append(f'<g class="fade" style="--d:.7s"><path class="rule" d="M0 {bottom}H{ROW_W}"/>'
             f'<path class="st" d="M2 {bottom + 26}h22M2 {bottom + 20}v12M13 {bottom + 20}v12M24 {bottom + 20}v12"/>'
             + text(36, bottom + 31, "ızgara: siyah boyalı çelik", "cp", "grid: black-painted steel")
             + f'<rect class="bx" x="3" y="{bottom + 46}" width="20" height="14"/>'
             + text(36, bottom + 58, "kutular: masif ahşap", "cp", "boxes: solid timber") + "</g>")
    o.append(dyn(*parts))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .st{{fill:none;stroke:var(--ink);stroke-width:1.4;stroke-linecap:round}}
.{NS} .bx{{fill:var(--hot);fill-opacity:.3;stroke:var(--hot);stroke-width:1.5;stroke-linejoin:round}}
.{NS} .bi{{fill:var(--paper);fill-opacity:.55;stroke:var(--hot);stroke-width:1;stroke-linejoin:round}}
.{NS} .pn{{fill:var(--ink);fill-opacity:.1;stroke:var(--ink2);stroke-width:1.1}}
.{NS} .fd{{fill:var(--ink);fill-opacity:.16;stroke:var(--ink2);stroke-width:1;stroke-linejoin:round}}
.{NS} .sh{{fill:none;stroke:var(--hot);stroke-width:3;stroke-linecap:round}}
.{NS} .bk{{fill:none;stroke:var(--ink2);stroke-width:3;stroke-linecap:butt}}
.{NS} .dm{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-linecap:round}}
.{NS} .rule{{fill:none;stroke:var(--ink3);stroke-width:1}}
.{NS} .dk{{fill:var(--ink)}}
.{NS} .dn{{font-size:11.5px;font-weight:600;fill:var(--paper)}}
.{NS} .hl{{fill:var(--hot);fill-opacity:.14}}
.{NS} .tt{{font-size:15px;font-weight:600;fill:var(--ink)}}
.{NS} .nb{{font-size:13.5px;font-weight:600;fill:var(--ink)}}
.{NS} .cp{{font-size:12.5px;fill:var(--ink3)}}
.{NS} .rl{{font-size:15px;font-weight:600;fill:var(--ink)}}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .tt,.{NS} .rl{{font-size:17.5px}}.{NS} .nb{{font-size:15.5px}}.{NS} .cp{{font-size:15px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p2{{transform:translate({PX[0]}px,{H}px)}}{kit.base_css_mobile(NS)}.{NS} .st{{stroke-width:1.8}}.{NS} .bx{{stroke-width:1.9}}.{NS} .pn,.{NS} .fd{{stroke-width:1.4}}.{NS} .dm{{stroke-width:1.4}}.{NS} .tt,.{NS} .rl{{font-size:17.5px}}.{NS} .nb{{font-size:15.5px}}.{NS} .cp{{font-size:15px}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = grid() + roles()
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert COLS_PER_BAY * (CELL + BAR) + HALF + 2 * BAR == BAY                    # dört göz + yarım göz = 159 cm
    assert (ROWS - 1) * (CELL + BAR) + CELL + BAR == HEIGHT                        # altı sıra = 210 cm
    n_cols = BAYS * (COLS_PER_BAY + 1)
    for items in VARIANTS:                                                        # dolgular ızgaranın içinde, üst üste binmeden
        used = set()
        for kind, c, r, cs, rs in items:
            assert 0 <= c and c + cs <= n_cols and 0 <= r and r + rs <= ROWS, (kind, c, r)
            assert c // (COLS_PER_BAY + 1) == (c + cs - 1) // (COLS_PER_BAY + 1), (kind, c, r)     # bölmeyi aşmaz
            for cc in range(c, c + cs):
                for rr in range(r, r + rs):
                    assert (cc, rr) not in used, (kind, cc, rr)
                    used.add((cc, rr))
    assert GX + BAYS * BAY * S + 70 < 520 and GY + HEIGHT * S + 20 < H
    assert ROW0 + (len(ROLES) - 1) * ROW_H + 110 < H
    assert all(T_V[i] + 3 < T_V[i + 1] for i in range(2)) and T_V[-1] + 3 < T_DIP0


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "studyo-balat-shelf.svg"), build())
