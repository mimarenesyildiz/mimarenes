# -*- coding: utf-8 -*-
"""12/84 sayfa içi animasyonu: kat bazında bağımsızlık.

Üç katlı bir kesit. Döşemeler, kolonlar ve şaft siyahtır; üç katta da aynı
yerde durur ve hiç kıpırdamaz. Her katın bölme duvarları başka akslardadır.
Yalnız orta katın duvarları (vurgu renginde) sırayla kayar: duvar bir masanın
öbür yanına geçer, bir birim bir masa genişler, komşusu daralır. Masalar
yerinden oynamaz. Duvarın eski yeri kesik çizgiyle, kazanılan genişlik lekeyle
kalır. Alt ve üst katta hiçbir şey olmaz.

Başlangıçta orta katın kayacak her duvarı komşu bir kattaki duvarla üst üstedir
(ikisi alttakiyle, biri üsttekiyle). Kaydıklarında komşu kattaki duvar yerinde
kalır; sonunda hiçbir duvar başka kattakiyle çakışmaz. Hiçbir duvar kolonla
arasında tek açıklıklık atıl bir şerit bırakmaz.

Sayfadaki cümle: "Duvar konumları kattan kata tamamen bağımsız belirlenebilir;
alt kattaki bir birim genişlerken üst katı etkilemez." Çizim yeni sayı eklemez,
yazı taşımaz.

Yatay ölçüler başlıktaki planla aynıdır: 1 aks = 96 cm = 12 cm duvar + 84 cm
açıklık; kolon iki aksın arasındaki 84 cm'lik açıklığı doldurur ve dokuz aksta
bir yinelenir; bölme 12 cm'dir ve aksa oturur.

Düşey ölçüler ve kesitin mantığı Arnavutköy modelinin üç ofis katından
okundu (24 Aralık 2026, salt okuma) ve soyutlandı:
  - kattan kata 3,50 m; döşeme 20 cm, kaplaması 12-14 cm (burada 34 cm tek bant)
  - asma tavan bitmiş döşemeden 2,64 m yukarıda (22 x 12 cm); üstünde 52 cm ara;
    tavanda her aksta 12 cm'lik şerit (kesitte küçük dolu işaret)
  - hafif bölmeler 12,5 cm; alçı levha olanlar döşemeden üst döşemenin altına
    kadar çıkar (cam bölmeler asma tavanda biter; burada hepsi döşemeden
    döşemeye çizildi); boylarının %81-87'si 96 cm'lik ızgaranın 12'lik
    bandının ekseninde durur
  - aynı ayak izinde bölme konumlarının kabaca üçte biri katlar arasında
    çakışır, gerisi kattan kata değişir; odaların çoğu 3-6 aks, en genişleri
    8 aks kadardır (burada alt kat az bölmeli, açık ofis gibi tutuldu)
  - çekirdek ve şaftlar kat planının ortasında, en alttan çatıya kesintisiz
Modelden bilerek alınmayanlar: mahal, kurum ve kişi adları, gerçek duvar
yerleri, mobilya ve oturma düzeni, zemin kat ile bodrumlar, düzensiz taşıyıcı
aksları (uzun açıklıklar 8,5-9,3 m; burada başlıktaki dokuz aks = 8,64 m).
Kolonlar modelde tek tek çizili olmadığından kolon eni de başlıktaki kuraldan
gelir.

Dar ekranda aynı kesitin şafta kadar olan sol yarısı çizilir.

Kullanım:  python motion/1284-floors.py            -> motion/1284-floors.svg
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                                    # noqa: E402
from kit import f, pc, seg, draw_path, dyn                    # noqa: E402

SEED = 128403
kit.seed(SEED)
NS = "m1284f"

# ------------------------------------------------------------------ ölçüler
W, H = 1200, 500
MOB_H = 2 * H                  # dar ekranda kök iki kat büyür
M = 40.0                       # 1 aks = 96 cm
CM = M / 96.0                  # 1 cm
WALL = 12 * CM                 # 12 cm bölme
COL = M - WALL                 # kolon 84 cm'lik açıklığı doldurur
COL_STEP = 9                   # iki kolon arası (aks)
FLOOR_CM, SLAB_CM, CLEAR_CM = 350, 34, 264      # kattan kata, döşeme + kaplama, asma tavan yüksekliği
FLOOR_H, SLAB, CLEAR = FLOOR_CM * CM, SLAB_CM * CM, CLEAR_CM * CM
PLENUM = FLOOR_H - SLAB - CLEAR                 # asma tavan arası: 52 cm
NF = 3                         # kat sayısı
ACTIVE = 1                     # duvarları değişen kat (0 alt, 2 üst)
MIN_ROOM = 3                   # en dar oda: üç aks
Y_ROOF = 32.0                  # çatı döşemesinin üstü
GROUND = Y_ROOF + NF * FLOOR_H + SLAB
DESK_W, DESK_H, HEAD_H, HEAD_R = 125 * CM, 75 * CM, 121 * CM, 5.2   # masa ve oturan kişi
SHOULDER_W, SHOULDER_H = 20.0, 11.5                               # omuz genişliği, masa üstünden yüksekliği
STRIP = 3.2                    # tavandaki 12 cm'lik şeridin kesitteki boyu
ARROW_Y = CLEAR * 0.27         # yön okunun asma tavandan aşağı uzaklığı

# her düzen: aks sayısı, sol kenar, zemin çizgisinin taşması, kolonların ve şaftın oturduğu
# açıklıklar, katların bölme aksları (alttan üste), orta katın hamleleri (duvarın sırası,
# yeni aksı) ve hamlelerin başladığı an
WIDE = dict(key="wide", n=28, x0=40.0, over=26, cols=(0, 9, 18, 27), shaft=13, cut=False,
            floors=((5, 23), (5, 9, 19, 23), (4, 9, 21, 24)),
            moves=((0, 3), (3, 25), (1, 7)), beats=(1.2, 4.5, 7.8))
# dar ekran: aynı kesitin şafta kadar olan sol yarısı; orada iki hamle var
NARROW = dict(key="narrow", n=14, x0=20.0, over=14, cols=(0, 9), shaft=13, cut=True,
              floors=tuple(tuple(w for w in walls if w < 13) for walls in WIDE["floors"]),
              moves=((0, 3), (1, 7)), beats=(1.6, 6.4))
LAYOUTS = (WIDE, NARROW)

# ------------------------------------------------------------------ zamanlama (sn)
T = 13.0                       # döngü
D0 = 2.0                       # açılış çizimi bittikten sonra döngünün başladığı an
MOVE = 1.1                     # duvarın kayma süresi
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 11.4, 11.8, 12.0, 12.2, 12.6   # döngü sonu
EASE = "cubic-bezier(.7,0,.2,1)"

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)   # sıfırlama, katman görünmezken yapılır


def ax(c, i):
    """i. aksın ekseni."""
    return c["x0"] + M * i


def y_floor(k):
    """k. katın döşeme üstü (0 alt kat ... NF çatı döşemesi)."""
    return Y_ROOF + (NF - k) * FLOOR_H


def y_ceil(k):
    """k. katın asma tavanı."""
    return y_floor(k) - CLEAR


def y_soffit(k):
    """k. katın üstündeki döşemenin altı."""
    return y_floor(k + 1) + SLAB


def states(c):
    """Orta katın durumları: başlangıç ve her hamleden sonrası."""
    cur = list(c["floors"][ACTIVE])
    out = [tuple(cur)]
    for idx, new in c["moves"]:
        cur[idx] = new
        out.append(tuple(cur))
    return out


def rooms(c, walls):
    """Bir kattaki odalar: (sol aks, sağ aks). Uçlar, şaftın duvarları ve bölmeler ayırır."""
    s = c["shaft"]
    d = sorted(set(walls) | {0, c["n"], s, s + 1})
    return [(a, b) for a, b in zip(d, d[1:]) if a != s]


def free_runs(c, a, b):
    """(a, b) odasındaki kolonsuz açıklık dizileri: (ilk açıklık, dizinin sağ aksı)."""
    runs, start = [], None
    for bay in list(range(a, b)) + [None]:
        free = bay is not None and bay not in c["cols"]
        if free and start is None:
            start = bay
        if not free and start is not None:
            runs.append((start, b if bay is None else bay))
            start = None
    return runs


def desk_xs(c, a, b):
    """(a, b) odasındaki masaların eksenleri: kolonsuz her iki açıklığa bir masa."""
    xs = []
    for r0, r1 in free_runs(c, a, b):
        k = (r1 - r0) // 2
        xs += [ax(c, r0) + (r1 - r0) * M * (j + 0.5) / k for j in range(k)]
    return xs


def desk_axes(c, walls):
    """Bir kattaki bütün masaların eksenleri."""
    return sorted({round(x, 3) for room in rooms(c, walls) for x in desk_xs(c, *room)})


def sweeps(c):
    """Orta katın her hamlesinde duvarın süpürdüğü aralık: (sol eksen, sağ eksen)."""
    out, cur = [], list(c["floors"][ACTIVE])
    for idx, new in c["moves"]:
        out.append((ax(c, min(cur[idx], new)), ax(c, max(cur[idx], new))))
        cur[idx] = new
    return out


# ------------------------------------------------------------------ taşıyıcı: döşeme, kolon, şaft
def bar(cls, x1, y1, x2, y2, width, delay, t=0.6):
    """Kalın tek kalem: döşeme, kolon, duvar. İlk ucundan başlayıp çizilerek belirir."""
    return (f'<path class="{cls} draw" pathLength="1" d="M{f(x1)} {f(y1)}L{f(x2)} {f(y2)}" '
            f'style="stroke-width:{pc(width)}px;--d:{pc(delay)}s;--t:{pc(t)}s"/>')


def structure(c):
    o = []
    n, s = c["n"], c["shaft"]
    xl = ax(c, 0) - WALL / 2
    xr = ax(c, n) + (9 if c["cut"] else WALL / 2)
    sa, sb = ax(c, s) - WALL / 2, ax(c, s + 1) + WALL / 2          # şaftın dış yüzleri
    # zemin çizgisi ve taraması
    gx0, gx1 = xl - c["over"], (xr if c["cut"] else xr + c["over"])
    o.append(draw_path("ink", seg(gx0, GROUND, gx1, GROUND, 0.4, 0, 0.6), 0.05, 0.7))
    hatch = "".join(f"M{f(x)} {f(GROUND + 3)}l-6 7" for x in range(int(gx0 + 12), int(gx1), 13))
    o.append(f'<path class="hatch fade" d="{hatch}" style="--d:.5s"/>')
    # kolonlar: zeminden çatıya tek parça; uçtaki kolon dış duvarla tek kalemde çizilir
    for j, b in enumerate(c["cols"]):
        x0 = xl if b == 0 else ax(c, b) + WALL / 2
        x1 = xr if b == n - 1 else ax(c, b + 1) - WALL / 2
        o.append(bar("bar", (x0 + x1) / 2, GROUND, (x0 + x1) / 2, Y_ROOF, x1 - x0, 0.2 + j * 0.07))
    # şaft: iki duvarı çatının üstüne çıkar, içinden iki boru geçer
    top = Y_ROOF - 14
    for x in (sa + WALL / 2, sb - WALL / 2):
        o.append(bar("bar", x, GROUND, x, top, WALL, 0.4))
    o.append(bar("bar", sa - 2, top - 2, sb + 2, top - 2, 4, 0.9, 0.3))
    for dx in (0.36, 0.64):
        x = sa + (sb - sa) * dx
        o.append(draw_path("ink h", seg(x, GROUND - 2, x, top + 2, 0.3, 0, 0.5), 0.9, 0.8))
    # döşemeler: şaftta delik; uçları şaft duvarının içine girer
    for k in range(NF + 1):
        y = y_floor(k) + SLAB / 2
        d = 0.45 + k * 0.12
        o.append(bar("bar sl", xl, y, sa + 1, y, SLAB, d, 0.7))
        o.append(bar("bar sl", sb - 1, y, xr, y, SLAB, d + 0.1, 0.7))
    # çatı parapeti
    for x in ((xl,) if c["cut"] else (xl, xr - WALL)):
        o.append(bar("bar", x + WALL / 2, Y_ROOF + 1, x + WALL / 2, Y_ROOF - 12, WALL, 0.95, 0.3))
    # kırılma çizgisi: kesit sağa doğru sürer
    if c["cut"]:
        ym = (Y_ROOF + GROUND) / 2
        o.append(draw_path("ink h", f"M{f(xr)} {f(Y_ROOF - 16)}V{f(ym - 12)}l-6 6l12 12l-6 6V{f(GROUND + 12)}", 1.0, 0.8))
    return o


# ------------------------------------------------------------------ dolgu: tavan, bölmeler, masalar
def desk(x, yf):
    """Kesitte bir çalışma masası ve oturan kişi."""
    w = DESK_W / 2
    yt = yf - DESK_H
    d = (seg(x - w, yt, x + w, yt, 0.3, 1.5, 0.3) + seg(x - w + 4, yt, x - w + 4, yf, 0.3, 0, 0.2)
         + seg(x + w - 4, yt, x + w - 4, yf, 0.3, 0, 0.2))
    hw = SHOULDER_W / 2
    sh = (f"M{f(x - hw)} {f(yt)}c0 {f(-SHOULDER_H * 0.6)} {f(hw * 0.4)} {f(-SHOULDER_H)} {f(hw)} {f(-SHOULDER_H)}"
          f"s{f(hw)} {f(SHOULDER_H * 0.4)} {f(hw)} {f(SHOULDER_H)}")
    return (f'<path class="seat" d="{sh}"/><circle class="seat" cx="{f(x)}" cy="{f(yf - HEAD_H)}" r="{HEAD_R}"/>'
            f'<path class="fur" d="{d}"/>')


def infill(c):
    """Kıpırdamayan ince işler: asma tavanlar ve 12 cm'lik şeritleri, alt ve üst katın bölmeleri ve masaları."""
    o = []
    n, s = c["n"], c["shaft"]
    sides = ((0, s), (s + 1, n))                                  # şaftın solu ve sağı
    for k in range(NF):
        yf, yc = y_floor(k), y_ceil(k)
        for a, b in sides:
            x0 = ax(c, a) + WALL / 2
            x1 = ax(c, b) + (9 if c["cut"] and b == n else -WALL / 2)
            o.append(draw_path("cl", seg(x0, yc, x1, yc, 0.3, 0, 0.5), 1.05 + k * 0.1, 0.7))
        # her aksta bir şerit: duvarın oturabileceği yerler
        strips = "".join(f"M{f(ax(c, i) - WALL / 2)} {f(yc)}v{f(-STRIP)}h{f(WALL)}v{f(STRIP)}z"
                         for a, b in sides for i in range(a + 1, b))
        o.append(f'<path class="st fade" d="{strips}" style="--d:{pc(1.25 + k * 0.08)}s"/>')
        if k == ACTIVE:
            continue
        walls = c["floors"][k]
        o.append(f'<g class="fade" style="--d:{pc(1.5 + k * 0.05)}s">'
                 + "".join(desk(x, yf - 0.5) for x in desk_axes(c, walls)) + "</g>")
        for j, i in enumerate(walls):
            o.append(bar("pw", ax(c, i), yf, ax(c, i), y_soffit(k), WALL, 1.3 + j * 0.05, 0.5))
    return o


def active(c):
    """Orta kat: vurgu rengindeki bölmeler, hamleler ve masalar."""
    k = ACTIVE
    yf, yc, ys = y_floor(k), y_ceil(k), y_soffit(k)
    ya = yc + ARROW_Y
    key = c["key"][0]
    walls, beats = c["floors"][k], c["beats"]
    moved = {idx: (beat, new) for beat, (idx, new) in enumerate(c["moves"])}
    loop = "var(--T) linear var(--d0) infinite backwards"
    tints, fixed, front, rules, keys = [], [], [], [], []

    # masalar yerinde durur; yalnız duvarın önünden geçtiği masa o sırada kalkar
    body = ""
    for x in desk_axes(c, walls):
        one = desk(x, yf - 0.5)
        hits = [beats[m] for m, (lo, hi) in enumerate(sweeps(c)) if lo < x < hi]
        if hits:
            name = f"b{key}{len(keys)}"
            one = f'<g class="{name}">{one}</g>'
            keys.append(blink(name, hits))
            rules.append(f".{NS} .{name}{{animation:{NS}-{name} {loop}}}")
        body += one
    desks = f'<g class="fade" style="--d:1.55s">{body}</g>'

    for j, i in enumerate(walls):
        x = ax(c, i)
        body = (f'<path class="aw draw" pathLength="1" d="M{f(x)} {f(yf)}V{f(ys)}" '
                f'style="--d:{pc(1.45 + j * 0.07)}s;--t:.5s"/>')
        if j not in moved:
            fixed.append(body)
            continue
        beat, new = moved[j]
        t0, t1 = beats[beat], beats[beat] + MOVE
        dx = (new - i) * M
        sgn = 1 if dx > 0 else -1
        # kazanılan genişlik: duvarla birlikte açılan leke
        tints.append(f'<path class="tn g{key}{beat}" pathLength="1" '
                     f'd="M{f(x + sgn * WALL / 2)} {f((yc + 1 + yf) / 2)}H{f(x + dx - sgn * WALL / 2)}" '
                     f'style="stroke-width:{pc(yf - yc - 1)}px"/>')
        # eski yer: kesik çizgili boş duvar
        front.append(f'<rect class="gh {MV.cls("show", t0 + 0.15, 0.3)}" x="{f(x - WALL / 2)}" y="{f(ys + 1)}" '
                     f'width="{f(WALL)}" height="{f(yf - ys - 1)}"/>')
        # yön oku: eski yerden yeni yere, tek kalemde
        a0, a1 = x + (WALL / 2 + 5) * sgn, x + dx - (WALL / 2 + 6) * sgn
        arrow = f"M{f(a0)} {f(ya)}H{f(a1)}l{-6 * sgn} -5l{6 * sgn} 5l{-6 * sgn} 5"
        front.append(f'<path class="ar {MV.cls("draw", t0 + 0.25, MOVE)}" pathLength="1" d="{arrow}"/>')
        # duvarın kendisi
        front.append(f'<g class="w{key}{beat}">{body}</g>')
        keys.append(kf(f"w{key}{beat}",
                       f"0%,{p(t0)}%{{transform:translateX(0);animation-timing-function:{EASE}}}",
                       f"{p(t1)}%,{R0}%{{transform:translateX({pc(dx)}px)}}",
                       f"{R1}%,100%{{transform:translateX(0)}}"))
        keys.append(kf(f"g{key}{beat}",
                       f"0%,{p(t0)}%{{stroke-dashoffset:1.01;animation-timing-function:{EASE}}}",
                       f"{p(t1)}%,{R0}%{{stroke-dashoffset:0}}",
                       f"{R1}%,100%{{stroke-dashoffset:1.01}}"))
        rules.append(f".{NS} .w{key}{beat}{{transform:translateX({pc(dx)}px);animation:{NS}-w{key}{beat} {loop}}}")
        rules.append(f".{NS} .g{key}{beat}{{animation:{NS}-g{key}{beat} {loop}}}")
    # leke masaların arkasında, duvarlar önünde. Döngü sonunda yalnız kayan duvarlar ve izleri
    # sönüp baştaki yerlerinde yeniden belirir; masalar ve kaymayan duvar hep görünür.
    return [dyn(*tints), desks] + fixed + [dyn(*front)], rules, keys


def blink(name, times):
    """Duvar önünden geçerken masa kalkar, duvar yerine otururken geri gelir."""
    rows, prev = [], "0%"
    for t0 in times:
        rows.append(f"{prev},{p(t0 - 0.05)}%{{opacity:1}}")
        rows.append(f"{p(t0 + 0.25)}%,{p(t0 + MOVE * 0.64)}%{{opacity:0}}")
        prev = f"{p(t0 + MOVE)}%"
    rows.append(f"{prev},100%{{opacity:1}}")
    return kf(name, *rows)


def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


# ------------------------------------------------------------------ stil
def css(rules, keys):
    loop = "var(--T) linear var(--d0) infinite backwards"
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .narrow{{display:none}}
.{NS} .hatch{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .st{{fill:var(--ink2)}}
.{NS} .cl{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .bar{{fill:none;stroke:var(--ink)}}
.{NS} .pw{{fill:none;stroke:var(--ink2)}}
.{NS} .tn{{fill:none;stroke:var(--hot);stroke-opacity:.17;stroke-dasharray:1 2}}
.{NS} .fur{{stroke-width:1.3}}
.{NS} .seat{{fill:var(--paper);stroke:var(--ink2);stroke-width:1.3}}
.{NS} .aw{{fill:none;stroke:var(--hot);stroke-width:{pc(WALL)}}}
.{NS} .gh{{fill:none;stroke:var(--hot);stroke-width:1.3;stroke-dasharray:4 3}}
.{NS} .ar{{fill:none;stroke:var(--hot);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}}
{"".join(rules)}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{chr(10).join(keys)}
{MV.css()}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}.{NS} .hatch{{stroke-width:1.4}}.{NS} .cl{{stroke-width:1.6}}.{NS} .fur,.{NS} .seat{{stroke-width:1.7}}.{NS} .gh{{stroke-width:1.7}}.{NS} .ar{{stroke-width:2}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def parts():
    """Her düzen için (kıpırdamayan dolgu, orta katın hareketli katmanı, taşıyıcı) ve ortak stil parçaları."""
    out, rules, keys = [], [], []
    for c in LAYOUTS:
        moving, r, k = active(c)
        out.append((c, infill(c), moving, structure(c)))
        rules += r
        keys += k
    return out, rules, keys


def build():
    groups, rules, keys = parts()
    body = []
    for c, still, moving, frame in groups:
        body += [f'<g class="{c["key"]}">'] + still + moving + frame + ["</g>"]
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css(rules, keys)}</style>", '<g class="root">']
                     + body + ["</g></svg>"])


def check():
    # düşey ölçüler: kat yüksekliği tam dolar, asma tavan 12 cm'in tam katı
    assert SLAB_CM + CLEAR_CM < FLOOR_CM and CLEAR_CM % 12 == 0 and abs(SLAB + CLEAR + PLENUM - FLOOR_H) < 1e-9
    assert abs(WALL + COL - M) < 1e-9 and abs(WALL / CM - 12) < 1e-9                    # 12 + 84 = 96
    assert GROUND + 11 <= H and Y_ROOF - 18 >= 0
    assert ARROW_Y + 7 < CLEAR - HEAD_H - HEAD_R and DESK_H + SHOULDER_H < HEAD_H - HEAD_R    # ok başların üstünde
    assert 0 < STRIP < PLENUM
    kit.phone_frame(W, MOB_H)                                                           # dar ekranda çerçeve <= 440 px
    assert T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 < T and 12 <= T <= 18
    for c in LAYOUTS:
        n, s = c["n"], c["shaft"]
        right = ax(c, n) + (9 if c["cut"] else WALL / 2 + c["over"])
        assert c["x0"] - WALL / 2 - c["over"] >= 0 and right * (2 if c["cut"] else 1) <= W, c["key"]   # çerçeveye sığar
        assert not c["cut"] or n == s + 1                                               # dar ekranda kesit şaftta biter
        # taşıyıcı: kolonlar dokuz aksta bir, şaft kolona denk gelmez
        taken = set(c["cols"]) | {s}
        assert len(taken) == len(c["cols"]) + 1 and all(0 <= b < n for b in taken)
        assert c["cols"][0] == 0 and all(b - a == COL_STEP for a, b in zip(c["cols"], c["cols"][1:]))
        assert c["cut"] or c["cols"][-1] == n - 1                                        # iki uçta da kolon
        # bölmeler: aksa oturur, şafta girmez, hiçbir oda üç akstan dar değil
        assert len(c["floors"]) == NF
        every = [c["floors"][k] for k in range(NF) if k != ACTIVE] + states(c)
        for walls in every:
            assert all(isinstance(i, int) and 0 < i < n for i in walls), walls
            assert len(set(walls)) == len(walls) and not set(walls) & {s, s + 1}, walls
            assert all(b - a >= MIN_ROOM for a, b in rooms(c, walls)), (c["key"], walls)
            assert all(desk_xs(c, a, b) for a, b in rooms(c, walls)), (c["key"], walls)      # her odada en az bir masa
            # atıl şerit yok: kolonla duvar arasında tek açıklık kalmaz; masa duvara değmez
            assert all(r1 - r0 >= 2 for a, b in rooms(c, walls) for r0, r1 in free_runs(c, a, b)), (c["key"], walls)
            assert all(abs(x - ax(c, i)) >= DESK_W / 2 + WALL / 2 + 4 for x in desk_axes(c, walls) for i in walls)
        assert len({tuple(sorted(w)) for w in every}) == len(every), c["key"]           # her düzen başka
        # hamleler: her seferinde tek duvar, kolonun ya da şaftın önünden ve başka duvarın üstünden geçmez
        st, bt = states(c), c["beats"]
        assert len(c["moves"]) == len(bt) and len({idx for idx, _ in c["moves"]}) == len(bt)
        assert all(b - a >= MOVE + 1.5 for a, b in zip(bt, bt[1:])) and bt[-1] + MOVE + 2 <= T_DIP0
        # kayacak her duvar başlangıçta komşu bir kattaki duvarla üst üstedir; sonunda hiçbiri çakışmaz
        others = {w for k in (ACTIVE - 1, ACTIVE + 1) for w in c["floors"][k]}
        assert all(st[0][idx] in others for idx, _ in c["moves"]) and not others & set(st[-1]), c["key"]
        # orta katta masalar yerinden oynamaz; her hamlede duvar tek bir masanın öbür yanına geçer
        fixed = desk_axes(c, st[0])
        assert all(desk_axes(c, w) == fixed for w in st), c["key"]
        assert all(sum(lo < x < hi for x in fixed) == 1 for lo, hi in sweeps(c)), c["key"]
        for (idx, new), before, after in zip(c["moves"], st, st[1:]):
            old = before[idx]
            # duvarın eski yeri (kesik çizgi) hiçbir masaya değmez
            assert all(abs(x - ax(c, old)) >= DESK_W / 2 + WALL / 2 + 4 for x in fixed)
            lo, hi = min(old, new), max(old, new)
            assert old != new and not any(lo <= b < hi for b in taken), (c["key"], idx, old, new)
            assert not any(lo <= w <= hi for j, w in enumerate(before) if j != idx)
            # genişleyen birime en az bir masa eklenir
            was = {r: len(desk_xs(c, *r)) for r in rooms(c, before)}
            grown = [(r, q) for r in rooms(c, after) for q in was
                     if r not in was and new in r and (q[0] == r[0] or q[1] == r[1]) and q[1] - q[0] < r[1] - r[0]]
            assert len(grown) == 1 and len(desk_xs(c, *grown[0][0])) > was[grown[0][1]], (c["key"], idx, grown)
    # alt ve üst kat döngüde kıpırdamaz: döngü sınıfları yalnız orta katın katmanında
    groups, _rules, _keys = parts()
    loop_cls = re.compile(r'class="[^"]*\b(k\d+|[wgb][wn]\d)\b')
    for c, still, moving, frame in groups:
        assert not loop_cls.search("".join(still + frame)), c["key"]
        assert loop_cls.search("".join(moving)), c["key"]
        # taşıyıcı üç katta aynı: her döşeme aynı iki parçadan oluşur
        assert len([part for part in frame if 'class="bar sl draw"' in part]) == 2 * (NF + 1)


if __name__ == "__main__":
    check()
    kit.seed(SEED)                 # denetim de çizgi ürettiği için tohum yeniden kurulur
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "1284-floors.svg"), build())
