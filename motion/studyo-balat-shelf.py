# -*- coding: utf-8 -*-
"""Stüdyo Balat sayfa içi animasyonu: tek ızgara, üç karakter.

Sayfadaki cümle: "Çelik raf sistemleri projenin her yerinde depolama ve
sergileme ihtiyaçlarına göre farklı karakterler kazandı: açık ofiste mekan
bölücü, yönetmen odalarında kitaplık, sosyal alanlarda sergileme ünitesi."

Çelik ızgara ön görünüşte üç bölme olarak sabit durur. Bölmeler o sırayla
dolar; döngü üç dolgunun yan yana durduğu karede biter (hareketsiz hâl de
odur). Her etiket adını verdiği bölmenin üstünde durur; ayrı liste yoktur.

Izgaranın ölçüleri sayfadaki yönetmen odası çiziminden (studyo-balat-12):
34 cm'lik gözler, aralarında 1 cm'lik çubuk, bölme eni 159 cm (dört göz ve
17 cm'lik bir yarım göz), yükseklik 210 cm (altı sıra). Ölçü yazılmaz: 159,
34'ün katı olmadığı için soru doğuruyordu. Oran çizimde durur; her bölmenin
sonundaki dar sütun o yarım gözdür.

Dolguların yeri birer şemadır; üç görseldeki düzenin kopyası değildir.
Karakterleri ayıran şey içindekiler ve yoğunluktur: bölücü seyrek, bir sağa
bir sola açılı panellerle geçirgen (açık ofis izometriği); kitaplık ahşap
kutulu, raflı ve kitaplı (yönetmen odası çizimi); sergileme ünitesi düz
panellerle neredeyse dolu, aralarda nesne duran ahşap kutular (sosyal alan
görseli).

Kullanım:  python motion/studyo-balat-shelf.py     -> motion/studyo-balat-shelf.svg
"""
import math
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
COLS_PER_BAY, ROWS, BAYS = 4, 6, 3
NCOL = COLS_PER_BAY + 1                              # bölmedeki sütun: dört göz + yarım göz
# sayfadaki sırayla, bölme bölme: yer, İngilizce yer, rol, İngilizce rol
ROLES = [
    ("açık ofis", "open office", "mekân bölücü", "space divider"),
    ("yönetmen odası", "director's room", "kitaplık", "bookshelves"),
    ("sosyal alan", "social area", "sergileme ünitesi", "display unit"),
]

# ------------------------------------------------------------------ geometri
W, H = 1200, 404
S = 1.5                                              # cm -> birim
GY = 70                                              # ızgaranın üst kenarı
GX = round((W - BAYS * BAY * S) / 2, 1)              # ızgara çerçevenin ortasında
PITCH = (CELL + BAR) * S
X_END, Y_END = GX + BAYS * BAY * S, GY + HEIGHT * S
ROLE_Y, PLACE_DY = GY - 16, 21                       # rol satırı; yer satırı onun üstünde

# dar ekran: ızgara çerçevenin enini doldurur
M_PAD = 30                                           # çerçeve kenarına boşluk (viewBox birimi)
M_K = (W - 2 * M_PAD) / (BAYS * BAY * S)
M_TX, M_TY = M_PAD - M_K * GX, 14
H_M = math.ceil((M_TY + M_K * (Y_END + 12)) / 4) * 4
# yazı boyları: sınıf -> (masaüstü, 921-1100, 769-920, telefon); yer satırının rol satırına uzaklığı aynı sırayla
FONT = {"pl": (14.5, 17, 20.5, 24), "rl": (16, 18.5, 21.5, 24)}
PLACE_UP = (0, 3, 6, 9)                              # büyük yazıda yer satırı bu kadar yukarı çıkar


def col_x(bay, i):
    """Bölmedeki i. sütunun sol kenarı ve eni (0-3 tam göz, 4 yarım göz)."""
    x = GX + bay * BAY * S + i * PITCH + BAR * S
    return x, (HALF if i == COLS_PER_BAY else CELL) * S


def cell(bay, i, r, cs=1, rs=1):
    """Gözlerin kapladığı dikdörtgen: x, y, en, boy."""
    x0, _ = col_x(bay, i)
    x1, w1 = col_x(bay, i + cs - 1)
    return x0, GY + r * PITCH + BAR * S, x1 + w1 - x0, rs * PITCH - BAR * S


# ------------------------------------------------------------------ dolgular: (tür, sütun, sıra, sütun sayısı, sıra sayısı, ek)
# fold: açılı panel (ek = menteşe yönü)   panel: düz panel
# box: masif ahşap kutu (ek = içindeki)   shelf: ahşap raf (ek = üstündeki)
DIVIDER = ([("fold", i, r, 1, 1, 1 if r % 2 == 0 else -1) for r in range(5) for i in range(COLS_PER_BAY)
            if (i + r) % 2 == 0 and (i, r) != (2, 2)]
           + [("shelf", 1, 2, 2, 1, "plant")])
BOOKCASE = [("shelf", 0, 0, 2, 1, "books"), ("box", 2, 0, 2, 1, "books"),
            ("box", 0, 1, 2, 1, "books"), ("shelf", 2, 1, 2, 1, "vase"), ("shelf", 4, 1, 1, 1, "books"),
            ("fold", 0, 2, 1, 1, 1), ("shelf", 1, 2, 2, 1, "books"), ("fold", 3, 2, 1, 1, -1),
            ("shelf", 0, 3, 2, 1, "plant"), ("box", 2, 3, 2, 1, "books"), ("shelf", 4, 3, 1, 1, "books"),
            ("box", 0, 4, 2, 1, "books"), ("shelf", 2, 4, 2, 1, "books"),
            ("shelf", 0, 5, 2, 1, "books")]
DISPLAY = [("box", 0, 0, 1, 1, "vase"), ("panel", 1, 0, 1, 2, ""), ("panel", 2, 0, 2, 1, ""), ("panel", 4, 0, 1, 2, ""),
           ("panel", 0, 1, 1, 1, ""), ("panel", 2, 1, 1, 1, ""), ("box", 3, 1, 1, 1, "plant"),
           ("panel", 0, 2, 2, 1, ""), ("panel", 2, 2, 1, 2, ""), ("panel", 3, 2, 1, 1, ""),
           ("box", 0, 3, 1, 1, "vase"), ("panel", 1, 3, 1, 1, ""), ("panel", 3, 3, 1, 2, ""), ("panel", 4, 3, 1, 2, ""),
           ("panel", 0, 4, 1, 2, ""), ("panel", 1, 4, 2, 1, ""),
           ("panel", 1, 5, 1, 1, ""), ("box", 2, 5, 1, 1, "plant"), ("panel", 3, 5, 1, 1, "")]
VARIANTS = (DIVIDER, BOOKCASE, DISPLAY)

# ------------------------------------------------------------------ zamanlama (sn)
T = 12.4
D0 = 1.0
T_V = (0.6, 3.3, 6.0)                                # üç bölmenin dolmaya başladığı an
WAVE = 0.09                                          # dolgu çaprazlama dalga hâlinde oturur
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 10.5, 10.9, 11.0, 11.3, 11.7

M = kit.Moves(NS, T, T_RESET)
p = M.p


# ------------------------------------------------------------------ nesneler
def books(x, base, n, hmax, step=6.5):
    """Yan yana duran kitap sırtları."""
    return "".join(f"M{f(x + k * step)} {f(base)}v{f(-hmax * (0.92, 0.74, 1.0, 0.82, 0.66, 0.88)[k % 6])}" for k in range(n))


def vase(cx, b, hh=20):
    return (f"M{f(cx - 4)} {f(b)}h8l2.5 {f(-hh * 0.42)}q0 {f(-hh * 0.22)} -4.5 {f(-hh * 0.28)}v{f(-hh * 0.3)}h-4"
            f"v{f(hh * 0.3)}q-4.5 {f(hh * 0.06)} -4.5 {f(hh * 0.28)}Z")


def plant(cx, b):
    pot = f"M{f(cx - 5)} {f(b - 9)}h10l-1.5 9h-7Z"
    leaves = "".join(f"M{f(cx)} {f(b - 9)}q{dx * 0.3:.1f} {-h * 0.7:.1f} {dx} {-h}" for dx, h in ((-9, 12), (-3, 19), (4, 18), (9, 11)))
    return pot, leaves


def piece(bay, kind, i, r, cs, rs, extra):
    x, y, w, h = cell(bay, i, r, cs, rs)
    cls = M.cls("pop", round(T_V[bay] + (i + r) * WAVE, 2), 0.3)
    if kind == "panel":                              # düz panel; birden çok gözü kaplayan panel arkasındaki çubuğu örter
        box = f'x="{f(x + 2)}" y="{f(y + 2)}" width="{f(w - 4)}" height="{f(h - 4)}"'
        return f'<g class="{cls}"><rect class="un" {box}/><rect class="pn" {box}/></g>'
    if kind == "fold":                               # açılı duran panel; menteşesi bir solda bir sağda
        a, b = (x + 2, x + w * 0.64) if extra > 0 else (x + w - 2, x + w * 0.36)
        return f'<path class="fd {cls}" d="M{f(a)} {f(y + 1.5)}L{f(b)} {f(y + 6)}V{f(y + h - 6)}L{f(a)} {f(y + h - 1.5)}Z"/>'
    if kind == "box":                                # masif ahşap kutu: önü açık, içi görünür
        box = f'x="{f(x + 1.5)}" y="{f(y + 1.5)}" width="{f(w - 3)}" height="{f(h - 3)}"'
        o = (f'<rect class="un" {box}/><rect class="bx" {box}/>'
             f'<rect class="bi" x="{f(x + 7)}" y="{f(y + 7)}" width="{f(w - 14)}" height="{f(h - 14)}"/>')
        base = y + h - 7.6
        if extra == "books":
            o += f'<path class="bk" d="{books(x + 13, base, 7, h - 20)}"/>'
        elif extra == "vase":
            o += f'<path class="ob" d="{vase(x + w / 2, base, 21)}"/>'
        elif extra == "plant":
            pot, leaves = plant(x + w / 2, base)
            o += f'<path class="ob" d="{pot}"/><path class="lf" d="{leaves}"/>'
        return f'<g class="{cls}">{o}</g>'
    # raf: gözün altında ahşap tabla, üstünde duranlar
    base = y + h - 4.4
    o = f'<path class="sh" d="M{f(x + 1.5)} {f(y + h - 2.4)}h{f(w - 3)}"/>'
    if extra == "books":
        o += f'<path class="bk" d="{books(x + 8, base, 2 if w < 40 else 9, h * 0.6)}"/>'
    elif extra == "vase":
        o += f'<path class="ob" d="{vase(x + w * 0.27, base, 23)}"/><path class="bk" d="{books(x + w * 0.56, base, 4, h * 0.56)}"/>'
    else:
        pot, leaves = plant(x + w * 0.3, base)
        o += f'<path class="ob" d="{pot}"/><path class="lf" d="{leaves}"/><path class="bk" d="{books(x + w * 0.62, base, 3, h * 0.5)}"/>'
    return f'<g class="{cls}">{o}</g>'


# ------------------------------------------------------------------ ızgara, dolgular, etiketler
def grid():
    o = [draw_path("ink", seg(GX - 30, Y_END, X_END + 30, Y_END, 0.4, 0, 0.6), 0.1, 0.7)]
    lines = ""
    for bay in range(BAYS):
        for i in range(NCOL + (1 if bay == BAYS - 1 else 0)):     # bölmenin son çizgisi sonraki bölmenin ilkidir
            x = GX + bay * BAY * S + (i * PITCH if i <= COLS_PER_BAY else BAY * S) + BAR * S / 2
            lines += f"M{f(x)} {GY}V{f(Y_END)}"
    for r in range(ROWS + 1):
        y = GY + r * PITCH + BAR * S / 2 if r < ROWS else Y_END - BAR * S / 2
        lines += f"M{f(GX)} {f(y)}H{f(X_END + BAR * S)}"
    o.append(draw_path("st", lines, 0.2, 1.0))
    return o


def fills():
    parts = []
    for bay, items in enumerate(VARIANTS):
        place, place_en, role, role_en = ROLES[bay]
        x0, x1 = GX + bay * BAY * S + BAR * S, GX + (bay + 1) * BAY * S
        cx = (x0 + x1) / 2
        # etiket bölmenin üstünde; ince ayraç bölmenin enini gösterir
        parts.append(f'<g class="{M.cls("show", round(T_V[bay] - 0.25, 2), 0.4)}">'
                     f'<path class="brk" d="M{f(x0 + 3)} {GY - 4}v-4H{f(x1 - 3)}v4"/>'
                     + text(cx, ROLE_Y - PLACE_DY, place, "pl", place_en) + text(cx, ROLE_Y, role, "rl", role_en) + "</g>")
        parts.append("".join(piece(bay, *it) for it in items))
    return dyn(*parts)


# ------------------------------------------------------------------ stil
def css():
    loop = "var(--T) linear var(--d0) infinite backwards"

    def fonts(k):
        return "".join(f".{NS} .{c}{{font-size:{pc(v[k])}px}}" for c, v in FONT.items()) + f".{NS} .pl{{transform:translateY(-{PLACE_UP[k]}px)}}"
    phone = kit.phone_fonts(NS, {c: v[3] for c, v in FONT.items()}, W, M_K) + f".{NS} .pl{{transform:translateY(-{PLACE_UP[3]}px)}}"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .st{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-linecap:round}}
.{NS} .un{{fill:var(--paper)}}
.{NS} .bx{{fill:var(--hot);fill-opacity:.28;stroke:var(--hot);stroke-width:1.5;stroke-linejoin:round}}
.{NS} .bi{{fill:var(--paper);fill-opacity:.62;stroke:var(--hot);stroke-width:1;stroke-linejoin:round}}
.{NS} .pn{{fill:var(--ink);fill-opacity:.09;stroke:var(--ink2);stroke-width:1.1}}
.{NS} .fd{{fill:var(--ink);fill-opacity:.14;stroke:var(--ink2);stroke-width:1;stroke-linejoin:round}}
.{NS} .sh{{fill:none;stroke:var(--hot);stroke-width:3.2;stroke-linecap:round}}
.{NS} .bk{{fill:none;stroke:var(--ink2);stroke-width:3.6;stroke-linecap:butt}}
.{NS} .ob{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.2;stroke-linejoin:round}}
.{NS} .lf{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .brk{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .pl{{fill:var(--ink3);text-anchor:middle}}
.{NS} .rl{{font-weight:600;fill:var(--ink);text-anchor:middle}}
{fonts(0)}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{M.css()}
@media (min-width:921px) and (max-width:1100px){{{fonts(1)}}}
@media (min-width:769px) and (max-width:920px){{{fonts(2)}}}
@media (max-width:768px){{.{NS} .root{{transform:translate({pc(M_TX)}px,{M_TY}px) scale({pc(M_K)})}}{kit.base_css_mobile(NS)}.{NS} .st{{stroke-width:1.9}}.{NS} .bx{{stroke-width:1.9}}.{NS} .bi{{stroke-width:1.3}}.{NS} .pn,.{NS} .fd{{stroke-width:1.5}}.{NS} .ob,.{NS} .lf{{stroke-width:1.5}}.{NS} .brk{{stroke-width:1.5}}{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = grid() + [fills()]
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def cover(items):
    """Dolgunun kapladığı gözler: {(sütun, sıra)}; üst üste binme ve taşma olursa durur."""
    used = set()
    for kind, i, r, cs, rs, _ in items:
        assert 0 <= i and i + cs <= NCOL and 0 <= r and r + rs <= ROWS, (kind, i, r)
        for cc in range(i, i + cs):
            for rr in range(r, r + rs):
                assert (cc, rr) not in used, (kind, cc, rr)
                used.add((cc, rr))
    return used


def check():
    assert COLS_PER_BAY * (CELL + BAR) + HALF + 2 * BAR == BAY                    # dört göz + yarım göz = 159 cm
    assert (ROWS - 1) * (CELL + BAR) + CELL + BAR == HEIGHT                        # altı sıra = 210 cm
    assert len(VARIANTS) == len(ROLES) == BAYS
    n = [len(cover(items)) for items in VARIANTS]
    assert n[0] < n[1] < n[2] and n[0] <= NCOL * ROWS * 0.4 and n[2] >= NCOL * ROWS * 0.9      # seyrek, orta, neredeyse dolu
    assert all(k == "fold" or k == "shelf" for k, *_ in DIVIDER)                   # bölücüde kutu ve düz panel yok
    assert sum(1 for k, *rest in BOOKCASE if rest[-1] == "books") >= 8             # kitaplığı kitaplar tanıtır
    assert all(k in ("panel", "box") for k, *_ in DISPLAY)
    assert GX > 150 and abs(GX + X_END - W) < 1 and Y_END + 14 <= H
    # yazı: masaüstünde en dar çerçevede (1101 px) ve iki ara dilimin başında 11 px'in altına inmez
    for k, vw in ((0, 1101), (1, 921), (2, 769)):
        assert min(v[k] for v in FONT.values()) * 0.85 * vw / W >= 10.95, (k, vw)
    # etiketler bölmesinin içinde kalır (tek aralıklı yazıda harf eni en çok 0,62 em sayıldı); dar ekranda taşma çerçevede kalır
    for k, room in ((0, 0), (1, 0), (2, 0), (3, (M_PAD - 6) / M_K)):
        for place, place_en, role, role_en in ROLES:
            for s, c in ((place, "pl"), (place_en, "pl"), (role, "rl"), (role_en, "rl")):
                assert len(s) * 0.62 * FONT[c][k] <= BAY * S + 2 * room, (s, k)
        assert ROLE_Y - PLACE_DY - PLACE_UP[k] - FONT["pl"][k] * 0.78 >= 4, k       # üst satır çerçevenin içinde
    assert kit.phone_frame(W, H_M) <= kit.PHONE_MAX_H and M_TY + M_K * (Y_END + 6) <= H_M
    assert M_K * GX + M_TX >= M_PAD - 0.5 and M_K * X_END + M_TX <= W - M_PAD + 0.5
    assert 12 <= T <= 18 and all(T_V[i] + 2.5 <= T_V[i + 1] for i in range(2))
    assert T_V[-1] + (NCOL + ROWS - 2) * WAVE + 0.3 + 2.5 <= T_DIP0 and T_UP1 < T


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "studyo-balat-shelf.svg"), build())
