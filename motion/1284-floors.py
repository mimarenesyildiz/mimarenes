# -*- coding: utf-8 -*-
"""12/84 sayfa içi animasyonu: kat bazında bağımsızlık.

Gerçek bir ofis binasının kesiti, çizgiye indirgenmiş: dört kat, aynı düşey
dizide pencereler, hepsi ızgarada ama her katta başka yerde duran bölmeler ve
masalar. İki bölümdür.

1. Her katın düzeni kendine: katlar boştur ve bölmeler dört katta da üst üste
durur. Katlar aşağıdan yukarıya, teker teker, kendi yerlerine kayar; üstten 2.
katın gerçek düzeni zaten budur, o yüzden yerinde kalır. Kayan duvar turuncudur,
eski hizası kesik çizgidir; üç kat da yerleşince duvarlar siyaha döner, masalar
gelir. Bu hal modeldeki gerçek düzendir.

2. Düzen sonradan da değişir: üst üç katta sırayla birer revizyon olur:

  üstten 2. kat   duvar iki aks kayar: bir oda küçülür ve bir masası kalkar,
                  öbürü büyür; duvara bitişik masa duvarla birlikte gelir,
                  açılan yere bir masa eklenir
  en üst kat      iki odanın arasındaki duvar kalkar, masa sırası tamamlanır
  üstten 3. kat   toplantı odasına duvar örülür, yanında tek masalı yeni oda olur
  girişli kat     hiç değişmez

Her revizyonda sıra aynıdır: giden masa, duvar, gelen masa. Kalıcı olan siyah,
değişen turuncudur ve turuncu kalır; eski duvarın yeri kesik çizgidir. Üçü
birikince çizim yumuşakça söner ve boş katlara döner. Yazı yoktur.

Kat yükseklikleri, pencere dizisi, bölme yerleri ve masa düzeni modelden
okundu; mahal adı, ölçü ve kişi bilgisi alınmadı. Üst üste başlangıç ve
revizyonlar kurgudur; aynı ızgaraya ve 120 cm masaya uyar, odada geçiş payı
bırakır. Dolaplar ve kirişler, sade kalsın diye çizilmedi.

Ölçüler: 1 aks = 96 cm = 12 cm duvar + 84 cm açıklık. Bölme aksa oturur, pencere
iki aksın arasını doldurur; bu yüzden duvar nereye giderse gitsin cama gelmez.

Dar ekranda aynı çizim büyütülür: üst üç kat ve üç revizyonun geçtiği aralık.

Kullanım:  python motion/1284-floors.py            -> motion/1284-floors.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                                    # noqa: E402
from kit import f, pc                                         # noqa: E402

NS = "m1284f"

# ------------------------------------------------------------------ ölçüler (cm)
W = 1200
AXIS = 96.0                    # bir aks
G0 = 477.0                     # 0. bölme aksının modeldeki yeri
WALL = 12.0
GLASS = 84.0                   # pencere
INNER = (451.0, 2999.0)        # dış duvarların iç yüzü
OUTER = 19.0                   # dış duvar
SLAB = 24.0                    # döşeme kesiti
PASS = 90.0                    # masa eklenen odada kalması gereken en dar geçiş
CM = 43.0 / AXIS               # 1 cm'nin çizimdeki boyu
PAD = 12.0                     # çizimin üstünde ve altında kalan pay (px)

# kat -> (kattan kata, asma tavan, pencerenin altı, üstü); 0 girişli kat, 3 en üst
FLOORS = [(400, 310, 0, 270), (402, 318, 52, 318), (348, 264, 0, 264), (352, 264, 0, 264)]
NF = len(FLOORS)
WINDOWS = (2, 3, 5, 7, 9, 10, 12, 13, 15, 16, 18, 20, 22, 23)      # pencerenin solundaki aks
DOOR = (9, 11)                 # girişli katta iki aksın arası cam kapıdır
WALLS = {0: (9, 11, 14, 19, 22), 1: (5, 13, 16, 22), 2: (6, 11, 21), 3: (4, 7, 11, 18, 22)}   # değişmeyen bölmeler

# başlangıç: bölmeler her katta aynı akslarda, üst üste. FROM: kat -> {gerçek aks: başladığı aks};
# burada adı geçmeyen bölme yerinden oynamaz. Aynı akstan çıkan iki bölme ayrılarak iki oda sınırı olur.
ALIGNED = (6, 11, 16, 21)
FROM = {0: {9: 6, 14: 16, 19: 16, 22: 21}, 1: {5: 6, 13: 11, 22: 21}, 2: {}, 3: {4: 6, 7: 6, 15: 16, 18: 16, 22: 21}}

# değişmeyen mobilya: (tür, sol kenar)
FURNITURE = {
    3: [("desk", 471), ("desk", 591), ("boss", 905), ("desk", 1407), ("desk", 2079), ("desk", 2343), ("desk", 2463), ("meet", 2690)],
    2: [("team", 458), ("desk", 807), ("desk", 927), ("desk", 1065), ("team", 1329), ("team", 1547), ("team", 2289), ("team", 2507), ("desk", 2876)],
    1: [("sofa", 470), ("arm", 590), ("arm", 716), ("sofar", 833), ("meet", 1010), ("boss", 1795), ("desk", 2022), ("desk", 2342),
        ("desk", 2462), ("desk", 2757), ("desk", 2877)],
    0: [("desk", 455), ("desk", 575), ("desk", 695), ("desk", 955), ("desk", 1075), ("desk", 1195), ("desk", 1547), ("desk", 1834),
        ("desk", 1954), ("boss", 2370), ("desk", 2739), ("desk", 2859)],
}
WIDTH = {"desk": 120, "team": 190, "meet": 220, "boss": 150, "sofa": 99, "sofar": 99, "arm": 96}

# revizyonlar, oynadıkları sırayla. old/new: duvarın eski ve yeni aksı; room: değişen odanın
# son hali; out: kalkan, add: eklenen, drag: duvarla birlikte kayan mobilya (son yeri)
REV = [
    dict(id="a", k=2, old=16, new=14, room=(14, 21), out=[("desk", 1887)], drag=[("desk", 1830)], add=[("desk", 1950)]),
    dict(id="c", k=3, old=15, new=None, room=(11, 18), out=[("meet", 1600)], drag=[], add=[("desk", 1959), ("desk", 1839), ("desk", 1719)]),
    dict(id="b", k=1, old=None, new=10, room=(10, 13), out=[("meet", 1300)], drag=[], add=[("desk", 1597)]),
]

# dar ekran: üst üç kat, bu iki nokta arası
PHONE = (975.0, 2215.0)
M_PAD = 12.0

# ------------------------------------------------------------------ zamanlama (sn)
T = 21.5                       # döngü
D0 = 1.4                       # açılış çizimi bitince döngü başlar
SLIDE = ((0, 1.0), (1, 2.2), (3, 3.4))     # katların kendi düzenine kayması: (kat, an)
SLIDE_D = 1.0
SETTLE = (5.1, 0.5)            # duvarlar siyaha döner, kesik hizalar söner: (an, süre)
FURNISH = (5.2, 0.55, 0.15)    # masalar gelir: (an, süre, katların arası)
START = (6.9, 10.6, 14.3)      # revizyonların başı
OUT, MOVE, ADD = (0.0, 0.5), (0.5, 1.2), (1.65, 0.55)     # revizyonun içinde: (an, süre)
STAGGER = 0.14                 # eklenen masaların arası
RESET = 20.0                   # çizim sönükken başa dönülen an
DIP = (0.5, 0.6)               # sönme ve yeniden belirme
SOFT = "cubic-bezier(.6,0,.2,1)"

BASE = [sum(q[0] for q in FLOORS[:k]) for k in range(NF + 1)]         # katların döşeme üstü
X0 = (W - (INNER[1] - INNER[0] + 2 * OUTER) * CM) / 2                 # sol dış duvarın dış yüzü
H = round(2 * PAD + (BASE[NF] + SLAB) * CM)


def ax(n):
    """n. bölme aksının yeri (cm)."""
    return G0 + AXIS * n


def X(x):
    return X0 + (x - INNER[0] + OUTER) * CM


def Y(k, z):
    """k. katın döşemesinden z cm yukarısı."""
    return PAD + (BASE[NF] - BASE[k] - z) * CM


def clear(k):
    """Döşeme üstünden üst döşemenin altına (cm)."""
    return FLOORS[k][0] - SLAB


# ------------------------------------------------------------------ yol parçaları
def line(k, *pts):
    return "M" + "L".join(f"{f(X(x))} {f(Y(k, z))}" for x, z in pts)


def box(k, x, z, w, h):
    return f"M{f(X(x))} {f(Y(k, z + h))}h{f(w * CM)}v{f(h * CM)}h{f(-w * CM)}z"


def soft(k, x, z, w, h, r):
    """Köşeleri yuvarlak kutu."""
    a, b, c = f(r * CM), f((w - 2 * r) * CM), f((h - 2 * r) * CM)
    return (f"M{f(X(x + r))} {f(Y(k, z + h))}h{b}q{a} 0 {a} {a}v{c}q0 {a} -{a} {a}h-{b}q-{a} 0 -{a} -{a}v-{c}q0 -{a} {a} -{a}z")


def bar(cls, k, x, z, w, h):
    return (f'<rect class="{cls}" x="{f(X(x))}" y="{f(Y(k, z + h))}" width="{f(w * CM)}" height="{f(h * CM)}"/>')


# ------------------------------------------------------------------ mobilya
# Her çizim dört kalemin yollarını döndürür: pn dolu yüzey, ln ince çizgi, tb masa üstü, ch sandalye.
def back_chair(k, x):
    """Arkadan görünen sandalye."""
    return dict(ln=line(k, (x, 47), (x, 5)) + line(k, (x - 24, 5), (x + 24, 5)) + line(k, (x - 26, 47), (x + 26, 47)),
                ch=soft(k, x - 22, 54, 44, 44, 7))


def side_chair(k, x, d):
    """Yandan sandalye; d=1 sağa, d=-1 sola bakar."""
    return dict(ln=line(k, (x, 44), (x, 5)) + line(k, (x - 20, 5), (x + 20, 5)),
                ch=soft(k, x - 24, 43, 48, 10, 4) + soft(k, x - 24 * d - 5, 55, 10, 46, 4))


def table(k, a, b, inset=6):
    return dict(ln=line(k, (a + inset, 72), (a + inset, 0)) + line(k, (b - inset, 72), (b - inset, 0)), tb=line(k, (a, 74), (b, 74)))


def merge(*parts):
    return {c: "".join(q.get(c, "") for q in parts) for c in ("pn", "ln", "tb", "ch")}


def draw(k, kind, x):
    if kind == "desk":                                        # çalışma masası, arkadan
        return merge(dict(pn=box(k, x + 2, 76, 116, 34)), table(k, x + 1, x + 119), back_chair(k, x + 60))
    if kind == "team":                                        # dörtlü masa: arkadan bir, yandan iki sandalye
        return merge(side_chair(k, x + 24, 1), side_chair(k, x + 166, -1), dict(pn=box(k, x + 52, 76, 86, 30)),
                     table(k, x + 41, x + 149), back_chair(k, x + 95))
    if kind == "meet":                                        # toplantı masası: karşılıklı iki sandalye
        return merge(side_chair(k, x + 24, 1), side_chair(k, x + 196, -1), table(k, x + 55, x + 165, 14))
    if kind == "boss":                                        # önü kapalı masa, arkasında sandalye
        a, b, r = f(X(x + 53)), f(44 * CM - 6), "q0 -3 3 -3"
        chair = f"M{a} {f(Y(k, 76))}v{f(-22 * CM + 3)}{r}h{b}q3 0 3 3v{f(22 * CM - 3)}"
        return dict(pn=chair + box(k, x, 0, 150, 72), tb=line(k, (x - 4, 74), (x + 154, 74)))
    if kind in ("sofa", "sofar"):                             # yandan kanepe
        b, s = (x, x + 22) if kind == "sofa" else (x + 77, x)
        return dict(ch=soft(k, b, 8, 22, 66, 6) + soft(k, s, 8, 77, 34, 6), ln=line(k, (x + 10, 7), (x + 10, 0)) + line(k, (x + 89, 7), (x + 89, 0)))
    if kind == "arm":                                         # önden koltuk
        return dict(ch=soft(k, x, 14, 96, 56, 18) + soft(k, x + 17, 14, 62, 26, 6), ln=line(k, (x + 16, 13), (x + 16, 0)) + line(k, (x + 80, 13), (x + 80, 0)))
    raise KeyError(kind)


def ink(k, items):
    """Parçaları kalem kalem tek yolda toplar."""
    d = merge(*(draw(k, *it) for it in items))
    return "".join(f'<path class="{c}" d="{d[c]}"/>' for c in ("pn", "ln", "tb", "ch") if d[c])


# ------------------------------------------------------------------ yapı
def stroke(x1, y1, x2, y2, width, delay, t):
    """Kesilen parça: kalın tek kalem, ilk ucundan başlayıp çizilerek belirir."""
    return (f'<path class="sl draw" pathLength="1" d="M{f(x1)} {f(y1)}L{f(x2)} {f(y2)}" '
            f'style="stroke-width:{pc(width)}px;--d:{pc(delay)}s;--t:{pc(t)}s"/>')


def slab(k):
    """k. katın altındaki döşeme (NF: çatı)."""
    y = Y(0, 0) + SLAB * CM / 2 if k == 0 else Y(k - 1, FLOORS[k - 1][0] - SLAB / 2)
    return stroke(X(INNER[0] - OUTER), y, X(INNER[1] + OUTER), y, SLAB * CM, 0.05 + k * 0.08, 0.75)


def outer(k0, k1, top):
    """k0'dan k1'e kadar olan katların dış duvarları; top: son kattaki üst ucu (cm)."""
    y0, y1 = Y(k0, 0), Y(k1, top)
    return "".join(stroke(X(x), y0, X(x), y1, OUTER * CM, 0.15, 0.7) for x in (INNER[0] - OUTER / 2, INNER[1] + OUTER / 2))


def rooms(ks):
    """Odaların arka duvarı ve asma tavanın üstü."""
    w = INNER[1] - INNER[0]
    a = "".join(box(k, INNER[0], 0, w, FLOORS[k][1]) for k in ks)
    b = "".join(box(k, INNER[0], FLOORS[k][1], w, clear(k) - FLOORS[k][1]) for k in ks)
    return f'<path class="bk" d="{a}"/><path class="vo" d="{b}"/>'


def windows(ks):
    d = ""
    for k in ks:
        _, _, z0, z1 = FLOORS[k]
        for n in WINDOWS:
            if k == 0 and DOOR[0] <= n < DOOR[1]:
                continue
            d += box(k, ax(n) + WALL / 2, z0, GLASS, z1 - z0)
        if k == 0:                                            # cam kapı: iki kanat, üstünde sabit cam
            a, b = ax(DOOR[0]) + WALL, ax(DOOR[1]) - WALL
            d += box(k, a, 0, b - a, 262) + line(k, (a, 210), (b, 210)) + line(k, ((a + b) / 2, 210), ((a + b) / 2, 0))
    c = "".join(line(k, (INNER[0], FLOORS[k][1]), (INNER[1], FLOORS[k][1])) for k in ks)
    return f'<path class="wn" d="{d}"/><path class="ce" d="{c}"/>'


def partitions(ks):
    """Hiç oynamayan bölmeler."""
    return f'<path class="so" d="{"".join(box(k, ax(n) - WALL / 2, 0, WALL, clear(k)) for k in ks for n in WALLS[k] if n not in FROM[k])}"/>'


# ------------------------------------------------------------------ her kat kendi düzenine
def slid(k, n, *parts):
    """Hizalı başlangıçtan n. aksa kayan bölme; kayarken turuncudur."""
    hot = bar(f"nw hi hi-{k}", k, ax(n) - WALL / 2, 0, WALL, clear(k))
    return f'<g class="al-{k}" style="--s:{pc((FROM[k][n] - n) * AXIS * CM)}px">' + "".join(parts) + hot + "</g>"


def movers(k):
    return "".join(slid(k, n, bar("so", k, ax(n) - WALL / 2, 0, WALL, clear(k))) for n in WALLS[k] if n in FROM[k])


def aligned(k):
    """Bölmelerin ayrıldığı ortak hiza."""
    d = "".join(line(k, (ax(n), 0), (ax(n), clear(k))) for n in sorted(set(FROM[k].values())))
    return f'<path class="gh hi hi-{k}" d="{d}"/>'


# ------------------------------------------------------------------ revizyon parçaları
def delta(r):
    """Kayan duvarın başlangıçtaki uzaklığı (px)."""
    return (r["old"] - r["new"]) * AXIS * CM


def tint(r):
    """Değişen odanın rengi, pencereleriyle birlikte; duvar kayıyorsa onunla genişler."""
    a, b = ax(r["room"][0]), ax(r["room"][1])
    slide = r["old"] is not None and r["new"] is not None
    inner = bar("tn" + (" wide" if slide else ""), r["k"], a, 0, b - a, FLOORS[r["k"]][1])
    return f'<g class="lit-{r["id"]}">{inner}</g>'


def ghost(r):
    """Eski duvarın yeri."""
    if r["old"] is None:
        return ""
    x = ax(r["old"])
    return f'<path class="gh gh-{r["id"]}" d="{line(r["k"], (x, 0), (x, clear(r["k"])))}"/>'


def pieces(r):
    k, i = r["k"], r["id"]
    o = f'<g class="out-{i}">{ink(k, r["out"])}</g>'
    if r["drag"]:
        o += f'<g class="wall-{i}">{ink(k, r["drag"])}</g>'
    for j, it in enumerate(r["add"]):
        late = f' style="animation-delay:calc(var(--d0) + {pc(j * STAGGER)}s)"' if j else ""
        o += f'<g class="hot add-{i}"{late}>{ink(k, [it])}</g>'
    return o


def wall(r):
    """Duvar siyah başlar, revizyon gelince turuncuya döner."""
    k, i = r["k"], r["id"]
    x = ax(r["old"] if r["new"] is None else r["new"]) - WALL / 2
    black = bar("so", k, x, 0, WALL, clear(k)) if r["old"] is not None else ""
    o = f'<g class="mv wall-{i}">{black}{bar(f"nw nw-{i}", k, x, 0, WALL, clear(k))}</g>'
    return slid(k, r["old"], o) if r["old"] in FROM[k] else o


# ------------------------------------------------------------------ stil
def step(name, off, on, t, d, ease=SOFT):
    """`t` anında `off` halinden `on` haline geçer; çizim sönükken başa döner."""
    p = lambda s: pc(s / T * 100)                             # noqa: E731
    return (f"@keyframes {NS}-{name}{{0%,{p(t)}%{{{off};animation-timing-function:{ease}}}{p(t + d)}%,{p(RESET - 0.01)}%{{{on}}}"
            f"{p(RESET)}%,100%{{{off}}}}}.{NS} .{name}{{animation:{NS}-{name} var(--T) linear var(--d0) infinite backwards}}")


def settle():
    """İlk bölüm: katlar kendi düzenine kayar, sonra masalar gelir."""
    p = lambda s: pc(s / T * 100)                             # noqa: E731
    loop = "var(--T) linear var(--d0) infinite backwards"
    out = [f".{NS} .hi{{opacity:0}}"]
    for k, t in SLIDE:
        out.append(step(f"al-{k}", "transform:translateX(var(--s))", "transform:none", t, SLIDE_D))
        out.append(f"@keyframes {NS}-hi-{k}{{0%,{p(t - 0.2)}%{{opacity:0}}{p(t + 0.15)}%,{p(SETTLE[0])}%{{opacity:1}}{p(sum(SETTLE))}%,100%{{opacity:0}}}}"
                   f".{NS} .hi-{k}{{animation:{NS}-hi-{k} {loop}}}")
    for k in range(NF):
        t = FURNISH[0] + k * FURNISH[2]
        off = "opacity:0;transform:translateY(-8px)"
        out.append(f"@keyframes {NS}-fur-{k}{{0%,{p(t)}%{{{off};animation-timing-function:cubic-bezier(.2,.7,.2,1)}}{p(t + FURNISH[1])}%,{p(RESET - DIP[0])}%{{opacity:1;transform:none}}"
                   f"{p(RESET - 0.02)}%{{opacity:0;transform:none}}{p(RESET)}%,100%{{{off}}}}}.{NS} .fur-{k}{{animation:{NS}-fur-{k} {loop}}}")
    return out


def motion():
    """Animasyon kapalıyken görünen hal son haldir: üç revizyon da bitmiş."""
    p = lambda s: pc(s / T * 100)                             # noqa: E731
    out = [f"@keyframes {NS}-dip{{0%,{p(RESET - DIP[0])}%{{opacity:1}}{p(RESET - 0.02)}%,{p(RESET + 0.02)}%{{opacity:0}}"
           f"{p(RESET + DIP[1])}%,100%{{opacity:1}}}}.{NS} .dyn{{animation:{NS}-dip var(--T) linear var(--d0) infinite backwards}}"] + settle()
    for r, s in zip(REV, START):
        i, mv = r["id"], s + MOVE[0]
        out.append(f".{NS} .out-{i}{{opacity:0}}" + step(f"out-{i}", "opacity:1;transform:none", "opacity:0;transform:translateY(-8px)", s + OUT[0], OUT[1], "ease"))
        out.append(step(f"add-{i}", "opacity:0;transform:translateY(-10px)", "opacity:1;transform:none", s + ADD[0], ADD[1], "cubic-bezier(.2,.7,.2,1)"))
        if r["old"] is None:                                  # örülür
            out.append(step(f"wall-{i}", "transform:scaleY(0)", "transform:none", mv, MOVE[1]))
        elif r["new"] is None:                                # kalkar
            out.append(f".{NS} .wall-{i}{{transform:scaleY(0)}}" + step(f"wall-{i}", "transform:none", "transform:scaleY(0)", mv, MOVE[1]))
        else:                                                 # kayar; oda aynı hızla genişler
            out.append(step(f"wall-{i}", f"transform:translateX({pc(delta(r))}px)", "transform:none", mv, MOVE[1]))
            a, b = r["room"]
            out.append(step("wide", f"transform:scaleX({pc((b - r['old']) / (b - a))})", "transform:none", mv, MOVE[1]))
        early = r["old"] is not None and r["new"] is not None
        out.append(step(f"lit-{i}", "opacity:0", "opacity:1", s + 0.1 if early else mv + 0.3, 0.4 if early else 0.8, "ease"))
        if r["old"] is not None:
            out.append(step(f"nw-{i}", "opacity:0", "opacity:1", s + 0.1, 0.35, "ease"))
            out.append(step(f"gh-{i}", "opacity:0", "opacity:1", mv + 0.1, 0.4, "ease"))
    return "\n".join(out)


def phone():
    """Dar ekranda çizimin büyütmesi ve kayması."""
    s = W / ((PHONE[1] - PHONE[0]) * CM)
    return s, -X(PHONE[0]) * s, M_PAD - PAD * s


def mobile_height():
    return round(2 * M_PAD + (BASE[NF] - BASE[1] + SLAB) * CM * phone()[0])


def css():
    s, mx, my = phone()
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .bk{{fill:var(--gray-100,#f0f0f0)}}
.{NS} .vo{{fill:var(--ink);fill-opacity:.1}}
.{NS} .wn{{fill:var(--white,#fff);stroke:var(--ink3);stroke-opacity:.6;stroke-width:1}}
.{NS} .ce{{fill:none;stroke:var(--ink3);stroke-opacity:.7;stroke-width:1}}
.{NS} .sl{{fill:none;stroke:var(--ink)}}
.{NS} .so{{fill:var(--ink)}}
.{NS} .nw{{fill:var(--hot)}}
.{NS} .tn{{fill:var(--hot);fill-opacity:.17;transform-box:fill-box;transform-origin:100% 50%}}
.{NS} .gh{{fill:none;stroke:var(--hot);stroke-width:1.8;stroke-dasharray:5 5}}
.{NS} .ln{{fill:none;stroke:var(--ink2);stroke-width:1.1;stroke-linecap:round}}
.{NS} .pn{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.1;stroke-linejoin:round}}
.{NS} .ch{{fill:var(--gray-100,#f0f0f0);stroke:var(--ink2);stroke-width:1.1}}
.{NS} .tb{{fill:none;stroke:var(--ink);stroke-width:2;stroke-linecap:round}}
.{NS} .hot .ln,.{NS} .hot .pn,.{NS} .hot .ch{{stroke:var(--hot);stroke-width:1.6}}
.{NS} .hot .tb{{stroke:var(--hot);stroke-width:2.6}}
.{NS} .mv{{transform-box:fill-box;transform-origin:50% 100%}}
[data-theme="dark"] .{NS} .fr{{opacity:.82}}
[data-theme="dark"] .{NS} .so{{fill-opacity:.82}}
[data-theme="dark"] .{NS} .wn{{fill:var(--ink);fill-opacity:.2}}
[data-theme="dark"] .{NS} .tn{{fill-opacity:.3}}
{motion()}
@media (max-width:768px){{.{NS} .root{{transform:translate({pc(mx)}px,{pc(my)}px) scale({pc(s)})}}.{NS} .low{{display:none}}.{NS} .ln,.{NS} .pn,.{NS} .ch{{stroke-width:1.4}}.{NS} .tb{{stroke-width:2.5}}.{NS} .hot .ln,.{NS} .hot .pn,.{NS} .hot .ch{{stroke-width:1.9}}.{NS} .hot .tb{{stroke-width:3}}.{NS} .gh{{stroke-width:2.2}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def fade(delay, *parts, t=0.6):
    return f'<g class="fade" style="--d:{pc(delay)}s;--t:{pc(t)}s">' + "".join(parts) + "</g>"


def dyn(delay, *parts):
    return fade(delay, kit.dyn(*parts))


def furnish(k, body):
    """Mobilya her turda, duvarlar yerleşince gelir."""
    return f'<g class="fur-{k}">{body}</g>'


def build():
    top = (3, 2, 1)                                           # telefonda da görünen katlar
    low = (fade(0.35, rooms((0,))) + fade(0.5, windows((0,))) + kit.dyn(aligned(0)) + furnish(0, ink(0, FURNITURE[0]))
           + fade(0.6, partitions((0,)), kit.dyn(movers(0))) + '<g class="fr">' + slab(0) + outer(0, 0, clear(0)) + "</g>")
    body = [f'<g class="low">{low}</g>',
            fade(0.35, rooms(top)),
            fade(0.5, windows(top)),
            kit.dyn(*(tint(r) for r in REV), *(ghost(r) for r in REV), *(aligned(k) for k in top if FROM[k])),
            *(furnish(k, ink(k, FURNITURE[k])) for k in top),
            *(furnish(r["k"], pieces(r)) for r in REV),
            fade(0.6, partitions(top)),
            dyn(0.6, *(movers(k) for k in top), *(wall(r) for r in REV)),
            '<g class="fr">' + "".join(slab(k) for k in range(1, NF + 1)) + outer(1, NF - 1, FLOORS[NF - 1][0]) + "</g>"]
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check():
    assert WALL + GLASS == AXIS
    assert X0 >= 0 and Y(0, 0) + SLAB * CM <= H - PAD + 1
    for k in range(NF):
        for r in REV + [None]:                                # her katın ilk ve son hali
            if r is not None and r["k"] != k:
                continue
            for last in (False, True):
                walls, items = list(WALLS[k]), list(FURNITURE[k])
                if r is not None:
                    n = r["new"] if last else r["old"]
                    walls += [n] if n is not None else []
                    shift = 0 if last or not r["drag"] else (r["old"] - r["new"]) * AXIS
                    items += r["add"] if last else r["out"]
                    items += [(q, x + shift) for q, x in r["drag"]]
                elif any(q["k"] == k for q in REV):
                    continue
                assert all(float(n).is_integer() for n in walls)                        # bölmeler ızgarada
                edges = sorted([ax(n) - WALL / 2 for n in walls] + [ax(n) + WALL / 2 for n in walls] + list(INNER))
                spans = sorted((x, x + WIDTH[q]) for q, x in items)
                for a, b in spans:                                                      # mobilya bir odanın içinde kalır
                    assert any(u <= a and b <= v for u, v in zip(edges[::2], edges[1::2])), (k, last, a, b)
                assert all(p[1] <= q[0] for p, q in zip(spans, spans[1:])), (k, last)   # üst üste binmez
    real = {k: set(WALLS[k]) | {r["old"] for r in REV if r["k"] == k and r["old"] is not None} for k in range(NF)}
    for k in range(NF):                                       # başta dört katta aynı, sonra dördü de farklı
        assert {FROM[k].get(n, n) for n in real[k]} == set(ALIGNED) and set(FROM[k]) <= real[k], k
        assert bool(FROM[k]) == (k in dict(SLIDE))
    assert len({frozenset(v) for v in real.values()}) == NF
    assert all(b[1] - a[1] >= SLIDE_D + 0.15 for a, b in zip(SLIDE, SLIDE[1:]))         # katlar teker teker kayar
    assert SETTLE[0] - SLIDE[-1][1] - SLIDE_D >= 0.6                                    # dağılmış hal okunur
    assert START[0] - FURNISH[0] - FURNISH[1] - FURNISH[2] * (NF - 1) >= 0.6            # gerçek düzen okunur
    assert T - RESET - DIP[1] + SLIDE[0][1] >= 1.8                                      # hizalı hal okunur
    for r in REV:
        assert r["k"] > 0                                                               # girişli kat değişmez
        x = [ax(n) for n in (r["old"], r["new"]) if n is not None]
        x += [v for q, a in r["out"] + r["add"] + r["drag"] for v in (a, a + WIDTH[q])]
        assert PHONE[0] < min(x) and max(x) < PHONE[1]                                  # telefonda da görünür
        a, b = ax(r["room"][0]) + WALL / 2, ax(r["room"][1]) - WALL / 2                  # odada geçiş kalır
        used = sum(WIDTH[q] for q, x in FURNITURE[r["k"]] + r["add"] + r["drag"] if a <= x < b)
        assert b - a - used >= PASS, (r["id"], b - a - used)
    assert len({r["k"] for r in REV}) == len(REV)
    ends = [s + ADD[0] + ADD[1] + STAGGER * (len(r["add"]) - 1) for r, s in zip(REV, START)]
    assert all(b - a >= 1.2 for a, b in zip(ends, START[1:]))                           # iki kat birlikte oynamaz
    assert RESET - DIP[0] - ends[-1] >= 3 and RESET + DIP[1] < T
    kit.phone_frame(W, mobile_height())


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "1284-floors.svg"), build())
    print(f"--ar: {W} / {H}; --ar-m: {W} / {mobile_height()}  (telefonda {kit.phone_frame(W, mobile_height()):.0f} px)")
