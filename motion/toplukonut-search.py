# -*- coding: utf-8 -*-
"""Toplu Konut sayfa içi animasyonu: evrimsel arama nasıl ilerler.

Sayfanın "Evrimsel Algoritma ile Optimizasyon" bölümü: "Galapagos genetik algoritma
çözücüsü, her iterasyonda bina yönelimi ve konumunu değiştirerek Ladybug ile gün ışığı
simülasyonu çalıştırmış ve ortalama DA150 değerini maksimize eden parametre
kombinasyonunu belirlemiştir."

Başlık animasyonu sonucu (mevcut -> en iyi), senaryolar animasyonu üç senaryonun
karşılaştırmasını gösterir. Bu çizim sonucu değil aramanın kendisini gösterir:

  - solda vaziyet: her iterasyonda bir grup aday yerleşim (farklı yönelim ve konum) çıkar;
    zayıflar soluk bir ize döner, kalan ikisinden yeni adaylar türer; yelpaze her
    iterasyonda daralır ve tek bir yerleşimde toplanır
  - sağda aynı adaylar nokta olarak: yukarısı daha yüksek ortalama DA150. Elenen nokta
    çarpıya döner (sayfadaki Galapagos ekran görüntüsünde de elenenler çarpıdır), bant
    daralır, en iyinin çizgisi her iterasyonda biraz daha yukarı çıkar

Şematiktir: sayfada nesil sayısı, aday sayısı ve ara adayların DA değeri yazmadığı için
eksenlerde sayı yoktur; aday ve iterasyon sayısı temsilidir. Noktaların yüksekliği,
adayın son yerleşime uzaklığından (önce açı, az da olsa konum) türetilen sırayı gösterir;
ölçülmüş değer değildir. Gerçek olan iki şey: aramanın başladığı mevcut yerleşim ve
toplandığı yerleşim (döndürme + taşıma senaryosu).

Vaziyetin ölçüleri (blok izi, salonlar, komşular, son yerleşimin açısı ve kayması)
başlık animasyonunun üretecindeki (toplukonut-header.py) ölçülerdir; senaryo görselinden
ölçülmüştür. Açı ve taşıma miktarı yazılmaz (sayfada metin ile görsel açıda ayrışıyor).

Dar ekranda vaziyet ile grafik alt alta dizilmez, aynı karede sırayla durur: önce vaziyette
arama oynar; son yerleşim dolunca vaziyet söner, yerine grafik gelir ve soldan sağa açılır
(aynı iterasyonların özeti). Hareketsiz hâlde dar ekranda grafik, geniş ekranda ikisi görünür.

Kullanım:  python motion/toplukonut-search.py   -> motion/toplukonut-search.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

kit.seed(5983)
NS = "mtke"

# ------------------------------------------------------------------ vaziyet (senaryo görselinin pikseli)
# toplukonut-header.py ile aynı ölçüler
BLOCK = [(290, 208), (416, 208), (416, 276), (432, 276), (432, 344), (440, 344), (440, 380), (452, 380),
         (452, 460), (416, 460), (416, 476), (392, 476), (392, 460), (354, 460), (354, 388), (176, 388),
         (176, 298), (290, 298)]
CENTROID = (340, 333)
SALONS = [(202, 311, 225, 354), (236, 306, 269, 351), (295, 221, 331, 262), (367, 225, 408, 255),
          (382, 292, 430, 326), (320, 339, 358, 370), (395, 380, 448, 408)]
NEIGHBOURS = [  # (merkez x, merkez y, boy, en, açı)
    (278, 71, 190, 76, 34.6), (161, 190, 108, 66, -46.1), (58, 196, 130, 70, -45.0), (117, 478, 130, 125, 0.0),
    (351, 594, 120, 62, 14.9), (498, 532, 139, 65, -53.9), (565, 320, 60, 60, 30.0), (565, 449, 46, 42, 30.0)]
ROT2, SHIFT2 = -235, (-5, -45)                       # döndürme + taşıma senaryosu (başlıktaki ölçü)

# ------------------------------------------------------------------ adaylar
# Her aday: (açı, kayma x, kayma y, ebeveyn). Açı mevcut yerleşime göre derece (saat yönü artı),
# kayma piksel. İlk iterasyonun adayları rastgele dağılır (ebeveynleri yoktur); sonrakilerde
# ebeveyn bir önceki iterasyondan kalan adayın sırasıdır. Parsel dardır: her duruş komşulara
# değmeyecek biçimde seçilmiştir (check). Son iterasyonun en iyisi döndürme + taşıma
# senaryosunun yerleşimidir.
FINAL = (ROT2 + 360, SHIFT2[0], SHIFT2[1])           # 125 derece: -235 ile aynı duruş
GENS = [
    [(-135, 16, -4, None), (-80, -12, 2, None), (-20, 10, -20, None),
     (45, -8, 4, None), (104, 22, 8, None), (170, -8, 4, None)],
    [(96, 24, 16, 4), (107, 30, 24, 4), (117, 14, -20, 4),
     (168, -8, -6, 5), (178, -12, 12, 5), (140, 0, -26, 5)],
    [(112, 18, -10, 2), (118, 10, -28, 2), (123, 4, -36, 2),
     (147, 2, -18, 5), (137, -2, -32, 5), (130.5, -4, -40, 5)],
    [(117, 7, -31, 2), (123.2, 0, -41, 2), (128.3, 3, -38, 2),
     (137.7, -6, -36, 5), (131.7, -3, -42, 5), (125.8, -6, -44, 5)],
    [(122.5, -2, -42, 1), (124, -3, -44, 1), (127.3, -1, -43, 1),
     FINAL + (5,), (127.9, -7, -46, 5), (129.5, -5, -47, 5)],
]
NG, N, KEEP = len(GENS), len(GENS[0]), 2             # iterasyon, aday ve kalan sayısı (temsili)
MIN_CLEAR = 5                                        # adayın komşu binalara en az uzaklığı (piksel)
W_SHIFT = 0.12                                       # sıralamada bir piksel kaymanın açı karşılığı (konum az etkili)
COST_MAX, GAMMA = 170.0, 0.5                         # sıranın grafikteki yüksekliğe çevrilmesi


def cost(c):
    """Adayın son yerleşime uzaklığı: açı farkı ve az ağırlıkla konum farkı. Küçük olan iyidir."""
    da = abs(c[0] - FINAL[0]) % 360
    return min(da, 360 - da) + W_SHIFT * math.hypot(c[1] - FINAL[1], c[2] - FINAL[2])


COST = [[cost(c) for c in gen] for gen in GENS]
SURV = [sorted(sorted(range(N), key=lambda i: COST[g][i])[:KEEP]) for g in range(NG)]   # her iterasyonda kalanlar
BEST = [min(range(N), key=lambda i: COST[g][i]) for g in range(NG)]
FRAC = [[(c / COST_MAX) ** GAMMA for c in row] for row in COST]                         # 0 en iyi, 1 en kötü


def parent_pose(g, i):
    """Adayın türediği duruş; ilk iterasyonda ebeveyn yoktur (aday yerinde çizilir)."""
    par = GENS[g][i][3]
    return GENS[g][i][:3] if par is None else GENS[g - 1][par][:3]


# ------------------------------------------------------------------ geometri
W, H = 1200, 440
CROP = (70, 100, 540, 420)                           # görselden gösterilen pencere: x, y, en, boy (piksel)
CW, CH = CROP[2], CROP[3]
PLAN = (36, 46, 0.9)                                 # geniş ekranda vaziyetin sol üst köşesi ve ölçeği
CX, CY = CENTROID[0] - CROP[0], CENTROID[1] - CROP[1]

# dar ekran (kök M_SCALE kat büyür; ölçüler büyümeden önceki birimle)
M_SCALE = 2
M_W = W / M_SCALE
M_PLAN = (32.5, 8, 0.9905)
H_M = 960                                            # dar ekranda çerçevenin oranı: 1200 / H_M

# grafiğin iki ölçüsü: geniş ekranda vaziyetin sağında, dar ekranda vaziyetin yerinde (sırayla görünürler).
# tx0, tx1, ty: iki değişkenin adı. Geniş ekranda vaziyetin üstünde iki uçta; dar ekranda vaziyetin altında
# solda yan yana (tx1 ikincinin sol kenarı). Sayfanın denetimi çerçevenin sağ alt köşesini boş ister:
# "iterasyon" yazısı ve dar ekrandaki adlar o köşenin solunda, eksen oku ile vaziyet üstünde kalır.
WIDE = dict(ax=606, ay=394, ytop=46, ybest=88, yworst=370, cols=[672 + 110 * g for g in range(NG)], xend=1172,
            r=5.2, title=(604, 28), xlab=(1156, 420), tx0=36, tx1=522, ty=28, gs=14, flat=0.27, live=True)
NARROW = dict(ax=44, ay=418, ytop=44, ybest=84, yworst=392, cols=[104 + 104 * g for g in range(NG)], xend=582,
              r=7, title=(22, 24), xlab=(540, 445), tx0=32.5, tx1=215, ty=459, gs=17, flat=0.31, live=False)
CORNER_PX = {"wide": 28, "narrow": 32}               # denetlenen köşenin kenarı (durdur / oynat düğmesinin boyu)
WIDE_FRAME_MIN = 870                                 # denetimin baktığı en dar geniş ekran çerçevesi (1024 px ekran)
CHAR_W = 0.62                                        # eş aralıklı yazıda bir harfin eni (yazı boyuna oranı, üst sınır)

LABELS = {"vr": ("yönelim", "orientation"), "vp": ("konum", "position"),
          "ya": ("ortalama DA₁₅₀", "average DA₁₅₀"), "xa": ("iterasyon", "iteration")}


def X(px):
    return px - CROP[0]


def Y(py):
    return py - CROP[1]


def poly(points):
    return "M" + "L".join(f"{f(X(x))} {f(Y(y))}" for x, y in points) + "Z"


BLOCK_D = poly(BLOCK)
SALON_D = "".join(f"M{f(X(a))} {f(Y(b))}H{f(X(c))}V{f(Y(e))}H{f(X(a))}Z" for a, b, c, e in SALONS)

# ------------------------------------------------------------------ zamanlama (sn)
T = 16.4
D0 = 1.2
APPEAR = (0.4, 3.2, 5.6, 7.8, 9.85)                  # iterasyonun ilk adayının çıktığı an
STAG = (0.16, 0.13, 0.11, 0.09, 0.08)                # adaylar arası gecikme (arama hızlanır)
MOVE = (0.6, 0.55, 0.5, 0.45, 0.4)                   # adayın çizilme ya da ebeveyninden kendi yerine varma süresi
SELECT = (2.3, 4.8, 7.0, 9.05, 11.0)                 # eleme anı
T_FIN, FIN = 11.5, 0.6                               # son yerleşim dolar
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 15.7, 16.1, 16.15, 16.2, 16.35
# dar ekran: vaziyet ile grafik aynı karede sırayla durur
FADE = 0.3                                           # bir panelin sönme ya da belirme süresi
SEQ = 12.9                                           # vaziyet sönmüştür, grafik belirmeye başlar
M_WIPE0, M_WIPE = 13.0, 1.0                          # grafik soldan sağa açılır
M_RING = M_WIPE0 + M_WIPE - 0.05                     # en iyinin halkası
EASE = "cubic-bezier(.3,0,.2,1)"
LIVE, TRACE = 0.92, 0.14                             # yaşayan adayın ve bıraktığı izin görünürlüğü

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def arrive(g, i):
    return APPEAR[g] + i * STAG[g] + MOVE[g]


def pose(rot, sx, sy):
    """Bloğun duruşu: ağırlık merkezi çevresinde döner, sonra kayar (dönme merkezi .cand ve .fin kuralında)."""
    return f"translate({pc(sx)}px,{pc(sy)}px) rotate({pc(rot)}deg)"


# ------------------------------------------------------------------ vaziyet
def in_view(cx, cy, ln, wd, _ang):
    r = math.hypot(ln, wd) / 2
    return CROP[0] - r < cx < CROP[0] + CW + r and CROP[1] - r < cy < CROP[1] + CH + r


def neighbour(cx, cy, ln, wd, ang, k):
    """Kırma çatılı komşu bina: dış çizgi, mahya ve dört sırt (başlıktaki çizim)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (X(cx + u * ca - v * sa), Y(cy + u * sa + v * ca))

    hl, hw = ln / 2, wd / 2
    c = [pt(-hl, -hw), pt(hl, -hw), pt(hl, hw), pt(-hl, hw)]
    r = max(hl - hw, 0)
    r0, r1 = pt(-r, 0), pt(r, 0)
    d = "".join(seg(c[i][0], c[i][1], c[(i + 1) % 4][0], c[(i + 1) % 4][1], 0.45, 1.8, 0.4) for i in range(4))
    ridge = f"M{f(r0[0])} {f(r0[1])}L{f(r1[0])} {f(r1[1])}"
    for corner, end in ((c[0], r0), (c[3], r0), (c[1], r1), (c[2], r1)):
        ridge += f"M{f(corner[0])} {f(corner[1])}L{f(end[0])} {f(end[1])}"
    fill = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in c) + "Z"
    return (f'<g class="fade" style="--d:{pc(0.15 + k * 0.07)}s"><path class="poche" d="{fill}"/>'
            f'<path class="nl" d="{d}"/><path class="ridge" d="{ridge}"/></g>')


def plan():
    o = ['<g class="plan sa">', f'<g clip-path="url(#{NS}-clip)">']
    o += [neighbour(*n, k) for k, n in enumerate(n for n in NEIGHBOURS if in_view(*n))]
    o.append(f'<path class="was fade" d="{BLOCK_D}" style="--d:.55s"/>')
    cands = "".join(f'<use href="#{NS}-b" class="cand c{g}{i}"/>' for g in range(NG) for i in range(N))
    fin = (f'<g class="fin {M.cls("show", T_FIN, FIN)}"><path class="bpaper" d="{BLOCK_D}"/><path class="bwash" d="{BLOCK_D}"/>'
           f'<path class="salon" d="{SALON_D}"/><path class="salonl" d="{SALON_D}"/><path class="bline" d="{BLOCK_D}"/></g>')
    o.append(dyn(cands, fin))
    o.append("</g>")
    o.append(f'<path class="frame draw" pathLength="1" d="{kit.rect_sk(0, 0, CW, CH, 0.5, 2.4)}" style="--d:.1s;--t:.9s"/>')
    o.append("</g>")
    return o


# ------------------------------------------------------------------ değişkenlerin adı
def glyph_rot(x, y, s):
    """Dönme işareti: ok başlı yay (sol kenarı x, yazının taban çizgisi y, boyu s)."""
    cx, cy, r = x + s / 2, y - s * 0.36, s * 0.46
    a0, a1 = math.radians(-200), math.radians(70)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    d = f"M{f(x0)} {f(y0)}A{f(r)} {f(r)} 0 1 1 {f(x1)} {f(y1)}"
    tx, ty = -math.sin(a1), math.cos(a1)
    h = s * 0.34
    for turn in (150, -150):
        b = math.radians(turn)
        d += f"M{f(x1)} {f(y1)}l{f((tx * math.cos(b) - ty * math.sin(b)) * h)} {f((tx * math.sin(b) + ty * math.cos(b)) * h)}"
    return f'<path class="gl" d="{d}"/>'


def glyph_move(x, y, s):
    """Taşıma işareti: aynı köşeden çıkan yukarı ve sağa iki ok (sağ kenarı x + s)."""
    ox, oy, ln, h = x + s * 0.14, y - s * 0.02, s * 0.84, s * 0.26
    d = (f"M{f(ox)} {f(oy)}V{f(oy - ln)}m{f(-h * 0.8)} {f(h)}l{f(h * 0.8)} {f(-h)}l{f(h * 0.8)} {f(h)}"
         f"M{f(ox)} {f(oy)}H{f(ox + ln)}m{f(-h)} {f(-h * 0.8)}l{f(h)} {f(h * 0.8)}l{f(-h)} {f(h * 0.8)}")
    return f'<path class="gl" d="{d}"/>'


def titles(G):
    """Aramanın değiştirdiği iki değişken: yönelim ve konum. Geniş ekranda vaziyetin üstünde iki uçta,
    dar ekranda vaziyetin altında solda yan yana durur."""
    x0, x1, y, s = G["tx0"], G["tx1"], G["ty"], G["gs"]
    first = glyph_rot(x0, y, s) + text(x0 + s + 8, y, LABELS["vr"][0], "nt", LABELS["vr"][1])
    if G["live"]:
        second = text(x1 - s - 8, y, LABELS["vp"][0], "nt", LABELS["vp"][1], ' text-anchor="end"') + glyph_move(x1 - s, y, s)
    else:
        second = glyph_move(x1, y, s) + text(x1 + s + 8, y, LABELS["vp"][0], "nt", LABELS["vp"][1])
    return ['<g class="fade" style="--d:.3s">' + first + second + "</g>"]


# ------------------------------------------------------------------ grafik
def swarm(cx, ys, r):
    """Aynı sütundaki işaretleri yana açar; en iyi ortada kalır. Yakınsayan adayların işaretleri
    birbirine çok yakındır: hafifçe üst üste binmelerine izin verilir."""
    step, gap = 2 * r * 0.84, 2 * r * 0.8
    placed = {}
    for i in sorted(range(len(ys)), key=lambda k: ys[k]):
        for off in (0, 1, -1, 2, -2, 3, -3):
            x = cx + off * step
            if all(math.hypot(x - qx, ys[i] - qy) >= gap for qx, qy in placed.values()):
                placed[i] = (x, ys[i])
                break
        else:
            raise AssertionError("işaret sığmadı")
    return [placed[i] for i in range(len(ys))]


def dots(G):
    """Her iterasyonun işaretleri: (x, y) listesi; yukarısı daha iyi."""
    span = G["yworst"] - G["ybest"]
    return [swarm(G["cols"][g], [G["ybest"] + span * FRAC[g][i] for i in range(N)], G["r"]) for g in range(NG)]


def band_edges(G):
    """Bandın görünen ucu: her iterasyon bitince o sütunun düzlüğünün sonuna kadar açılır."""
    cols = G["cols"]
    flat = (cols[1] - cols[0]) * G["flat"]
    return flat, [cols[0] - flat] + [x + flat for x in cols]


def chart(G):
    ax, ay, r = G["ax"], G["ay"], G["r"]
    cols, pts = G["cols"], dots(G)
    o = []
    # eksenler: yukarı daha yüksek ortalama DA150, sağa iterasyon; sayı yok
    axes = (seg(ax, ay, ax, G["ytop"], 0.4, 0, 0.4) + f"M{f(ax - 4.5)} {f(G['ytop'] + 8)}L{f(ax)} {f(G['ytop'])}L{f(ax + 4.5)} {f(G['ytop'] + 8)}"
            + seg(ax, ay, G["xend"], ay, 0.4, 0, 0.4) + f"M{f(G['xend'] - 8)} {f(ay - 4.5)}L{f(G['xend'])} {f(ay)}L{f(G['xend'] - 8)} {f(ay + 4.5)}")
    ticks = "".join(f"M{f(x)} {f(ay)}v{f(r + 1)}" for x in cols)
    o.append(f'<path class="ink draw" pathLength="1" d="{axes}" style="--d:.35s;--t:.8s"/>')
    o.append(f'<path class="ink h fade" d="{ticks}" style="--d:.9s"/>')
    o.append('<g class="fade" style="--d:.5s">' + text(G["title"][0], G["title"][1], LABELS["ya"][0], "nt", LABELS["ya"][1])
             + text(G["xlab"][0], G["xlab"][1], LABELS["xa"][0], "xl", LABELS["xa"][1], ' text-anchor="end"') + "</g>")

    # bant: her iterasyonda adayların yayıldığı aralık. Sütunun çevresinde düz, sütunlar arasında yumuşak
    # bir geçişle daralır
    pad = r + 5
    top = [min(y for _, y in col) - pad for col in pts]
    bot = [max(y for _, y in col) + pad for col in pts]
    flat, edge = band_edges(G)

    def run(ys, xs):
        """Sütun düzlüklerini yatay teğetli eğrilerle birbirine bağlar."""
        d = f"{f(xs[0][0])} {f(ys[0])}H{f(xs[0][1])}"
        for g in range(1, NG):
            mid = (xs[g - 1][1] + xs[g][0]) / 2
            d += f"C{f(mid)} {f(ys[g - 1])} {f(mid)} {f(ys[g])} {f(xs[g][0])} {f(ys[g])}H{f(xs[g][1])}"
        return d

    band = ("M" + run(top, [(x - flat, x + flat) for x in cols])
            + "L" + run(bot[::-1], [(x + flat, x - flat) for x in cols[::-1]]) + "Z")
    best = [pts[g][BEST[g]] for g in range(NG)]
    bx, by = best[-1]
    k = r * 0.72

    def cross(x, y, cls):
        return f'<path class="{cls}" d="M{f(x - k)} {f(y - k)}l{f(2 * k)} {f(2 * k)}M{f(x - k)} {f(y + k)}l{f(2 * k)} {f(-2 * k)}"/>'

    if not G["live"]:
        # dar ekranda grafik vaziyetten sonra görünür: işaretler yerindedir (elenenler çarpı, kalanlar nokta),
        # üstlerindeki örtü soldan sağa çekilir, en son en iyinin halkası belirir
        marks = "".join(cross(x, y, "xm") for g in range(NG) for i, (x, y) in enumerate(pts[g]) if i not in SURV[g])
        line = '<path class="best" d="M' + "L".join(f"{f(x)} {f(y)}" for x, y in best) + '"/>'
        discs = "".join(f'<circle class="dot" cx="{f(x)}" cy="{f(y)}" r="{f(r)}"/>'
                        for g in range(NG) for i, (x, y) in enumerate(pts[g]) if i in SURV[g])
        wipe = (f'<rect class="wipe" x="{f(edge[0] - 2)}" y="{f(min(top) - 2)}" width="{f(edge[-1] - edge[0] + 4)}" '
                f'height="{f(max(bot) - min(top) + 4)}"/>')
        ring = f'<circle class="ring {M.cls("pop", M_RING, 0.35)}" cx="{f(bx)}" cy="{f(by)}" r="{f(r * 2.1)}"/>'
        o.append(f'<path class="band" d="{band}"/>' + marks + line + discs + wipe + ring)
        return o

    # geniş ekranda grafik arama ile eşzamanlı dolar: iterasyon bitince o dilimin örtüsü kalkar
    covers = "".join(f'<rect class="cover {M.cls("hide", arrive(g, N - 1), 0.5)}" x="{f(edge[g] - (1 if g else 2))}" y="{f(min(top) - 2)}" '
                     f'width="{f(edge[g + 1] - edge[g] + 2)}" height="{f(max(bot) - min(top) + 4)}"/>' for g in range(NG))
    o.append(dyn(f'<path class="band" d="{band}"/>', covers))

    # en iyinin çizgisi: her elemeden sonra bir parça uzar
    line = "".join(f'<path class="best {M.cls("draw", SELECT[g] + 0.15, 0.5)}" pathLength="1" '
                   f'd="M{f(best[g - 1][0])} {f(best[g - 1][1])}L{f(best[g][0])} {f(best[g][1])}"/>' for g in range(1, NG))
    crosses, discs = [], []
    for g in range(NG):
        for i, (x, y) in enumerate(pts[g]):
            dot = f'<circle class="dot {M.cls("pop", arrive(g, i) - 0.15, 0.3)}" cx="{f(x)}" cy="{f(y)}" r="{f(r)}"/>'
            if i in SURV[g]:
                discs.append(dot)
            else:                                    # elenen: nokta söner, yerinde çarpı kalır
                discs.append(f'<g class="{M.cls("hide", SELECT[g], 0.3)}">{dot}</g>')
                crosses.append(cross(x, y, "xm " + M.cls("show", SELECT[g] + 0.1, 0.3)))
    ring = f'<circle class="ring {M.cls("pop", T_FIN + 0.15, 0.4)}" cx="{f(bx)}" cy="{f(by)}" r="{f(r * 2.1)}"/>'
    o.append(dyn("".join(crosses), line, "".join(discs), ring))     # çarpılar altta, kalanların noktaları üstte
    return o


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def cand_css():
    """Her adayın hareketi. İlk iterasyonun adayları yerlerinde çizilir (rastgele başlangıç);
    sonrakiler ebeveyninin duruşundan (--a) çıkıp kendi yerine (--b) varır. Elenen ya da yerini
    yeni iterasyona bırakan aday soluk bir ize döner; kalanlar eleme anında belirginleşir."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = [], []
    for g in range(NG):
        for i, c in enumerate(GENS[g]):
            end = pose(*c[:3])
            ta, tb = APPEAR[g] + i * STAG[g], arrive(g, i)
            kept = i in SURV[g]
            if not kept:
                t0 = SELECT[g]
            elif g < NG - 1:
                t0 = APPEAR[g + 1] + 0.2
            else:
                t0 = T_FIN
            if g:                                    # ebeveynden türeyen aday: duruş değişir
                a, b, base = "transform:var(--a)", "transform:var(--b)", f"--a:{pose(*parent_pose(g, i))};--b:{end};transform:var(--b)"
                rows = [f"0%,{p(ta)}%{{{a};opacity:0;animation-timing-function:{EASE}}}", f"{p(ta + 0.2)}%{{opacity:{LIVE}}}"]
            else:                                    # ilk adaylar: çizgi kendini çizer
                a, b, base = "stroke-dashoffset:1.01", "stroke-dashoffset:0", f"transform:{end};stroke-dasharray:1 2"
                rows = [f"0%,{p(ta)}%{{{a};opacity:0;animation-timing-function:cubic-bezier(.45,0,.2,1)}}", f"{p(ta + 0.08)}%{{opacity:{LIVE}}}"]
            rows.append(f"{p(tb)}%{{{b}}}")
            if kept:
                rows += [f"{p(SELECT[g])}%{{opacity:{LIVE};stroke-width:var(--cw);fill-opacity:0}}",
                         f"{p(SELECT[g] + 0.3)}%,{p(t0)}%{{opacity:1;stroke-width:var(--cw2);fill-opacity:.1}}",
                         f"{p(t0 + 0.45)}%{{opacity:{TRACE};stroke-width:var(--cw);fill-opacity:0}}"]
            else:
                rows += [f"{p(t0)}%{{opacity:{LIVE}}}", f"{p(t0 + 0.45)}%{{opacity:{TRACE}}}"]
            rows += [f"{R0}%{{{b};opacity:{TRACE}}}", f"{R1}%,100%{{{a};opacity:0}}"]
            keys.append(kf(f"c{g}{i}", *rows))
            rules.append(f".{NS} .c{g}{i}{{{base};animation:{NS}-c{g}{i} {loop}}}")
    return "".join(rules), "\n".join(keys)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    rules, keys = cand_css()
    px, py, sc = PLAN
    mx, my, msc = M_PLAN
    phone = kit.phone_fonts(NS, {"nt": 19, "xl": 19}, W, M_SCALE) + kit.phone_sequence(NS, T, [("sa", 0, SEQ), ("sb", SEQ, T)], FADE)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s;--cw:1.25px;--cw2:2.1px}}
.{NS} .plan{{transform:translate({px}px,{py}px) scale({pc(sc)})}}
.{NS} .narrow{{display:none}}
.{NS} .nl{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{NS} .ridge{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round}}
.{NS} .was{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-dasharray:5 4}}
.{NS} .frame{{fill:none;stroke:var(--ink2);stroke-width:1.3;stroke-linecap:round}}
.{NS} .cand{{fill:var(--hot);fill-opacity:0;stroke:var(--hot);stroke-width:var(--cw);stroke-linejoin:round;opacity:{TRACE};transform-origin:{pc(CX)}px {pc(CY)}px}}
.{NS} .fin{{transform:{pose(*FINAL)};transform-origin:{pc(CX)}px {pc(CY)}px}}
.{NS} .bpaper{{fill:var(--paper)}}
.{NS} .bwash{{fill:var(--hot);fill-opacity:.1}}
.{NS} .bline{{fill:none;stroke:var(--hot);stroke-width:2.9;stroke-linejoin:round}}
.{NS} .salon{{fill:var(--hot);fill-opacity:.62}}
.{NS} .salonl{{fill:none;stroke:var(--hot);stroke-width:1.1}}
.{NS} .gl{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .band{{fill:var(--hot);fill-opacity:.1}}
.{NS} .best{{fill:none;stroke:var(--hot);stroke-width:1.8;stroke-linecap:round}}
.{NS} .dot{{fill:var(--hot)}}
.{NS} .xm{{fill:none;stroke:var(--ink3);stroke-width:1.3;stroke-linecap:round}}
.{NS} .ring{{fill:none;stroke:var(--hot);stroke-width:1.8}}
.{NS} .wipe{{fill:var(--paper);transform-box:fill-box;transform-origin:100% 50%;transform:scaleX(0);animation:{NS}-wipe {loop}}}
.{NS} .nt{{font-size:15.5px;font-weight:600;fill:var(--ink)}}
.{NS} .xl{{font-size:15.5px;fill:var(--ink2)}}
{rules}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
@keyframes {NS}-wipe{{0%,{p(M_WIPE0)}%{{transform:none;animation-timing-function:cubic-bezier(.4,0,.6,1)}}{p(M_WIPE0 + M_WIPE)}%,{R0}%{{transform:scaleX(0)}}{R1}%,100%{{transform:none}}}}
{keys}
{M.css()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .nt{{font-size:20.5px}}.{NS} .xl{{font-size:20.5px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({M_SCALE})}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}.{NS} .plan{{transform:translate({mx}px,{my}px) scale({pc(msc)})}}{kit.base_css_mobile(NS)}.{NS}{{--cw:1.7px;--cw2:2.8px}}.{NS} .nl{{stroke-width:2.2}}.{NS} .ridge{{stroke-width:1.3}}.{NS} .was{{stroke-width:1.8}}.{NS} .frame{{stroke-width:1.8}}.{NS} .bline{{stroke-width:3.8}}.{NS} .salonl{{stroke-width:1.4}}.{NS} .gl{{stroke-width:2.1}}.{NS} .best{{stroke-width:2.3}}.{NS} .xm{{stroke-width:1.7}}.{NS} .ring{{stroke-width:2.3}}{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = plan()
    body += ['<g class="wide">'] + titles(WIDE) + chart(WIDE) + ["</g>"]
    # dar ekranda sırayla görünen iki panel: sa = vaziyet ve iki değişkenin adı, sb = grafik
    body += ['<g class="narrow"><g class="sa">'] + titles(NARROW) + ['</g><g class="sb">'] + chart(NARROW) + ["</g></g>"]
    defs = (f'<defs><clipPath id="{NS}-clip"><rect x="0" y="0" width="{CW}" height="{CH}"/></clipPath>'
            f'<path id="{NS}-b" pathLength="1" d="{BLOCK_D}"/></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


# ------------------------------------------------------------------ denetim
def placed(rot, sx, sy):
    """Bloğun verilen duruştaki köşeleri (görsel pikseli)."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    cx, cy = CENTROID
    return [(cx + sx + (x - cx) * ca - (y - cy) * sa, cy + sy + (x - cx) * sa + (y - cy) * ca) for x, y in BLOCK]


def nb_corners(cx, cy, ln, wd, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-ln / 2, -wd / 2), (ln / 2, -wd / 2), (ln / 2, wd / 2), (-ln / 2, wd / 2))]


def clearance(P, Q):
    """İki çokgen arasındaki en kısa uzaklık; kesişiyorlarsa -1."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(pt, pg):
        x, y = pt
        hit = False
        for k in range(len(pg)):
            (x1, y1), (x2, y2) = pg[k], pg[(k + 1) % len(pg)]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                hit = not hit
        return hit

    def dist(pt, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        return math.hypot(pt[0] - a[0] - t * dx, pt[1] - a[1] - t * dy)

    best = 1e9
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        for j in range(len(Q)):
            c, d = Q[j], Q[(j + 1) % len(Q)]
            if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
                return -1.0
            best = min(best, dist(a, c, d), dist(c, a, b))
    return -1.0 if inside(P[0], Q) or inside(Q[0], P) else best


def check():
    # vaziyet: başlıktaki ölçülerle aynı blok, son duruş döndürme + taşıma senaryosu
    assert len(BLOCK) == 18 and sum(x + y for x, y in BLOCK) == 13316 and CENTROID == (340, 333)
    assert (FINAL[0] - ROT2) % 360 == 0 and FINAL[1:] == SHIFT2 and GENS[-1][BEST[-1]][:3] == FINAL
    xs, ys = [q[0] for q in BLOCK], [q[1] for q in BLOCK]
    for a, b, c, e in SALONS:                                                               # salonlar bloğun içinde
        assert min(xs) < a < c < max(xs) and min(ys) < b < e < max(ys)
    # her aday (ve ebeveyninden kendi yerine giderken geçtiği ara duruşlar) pencerenin içinde, komşulara değmeden
    nbs = [nb_corners(*n) for n in NEIGHBOURS]
    for g in range(NG):
        for i, c in enumerate(GENS[g]):
            a = parent_pose(g, i)
            for k in range(9):
                u = k / 8
                P = placed(*(a[j] + (c[j] - a[j]) * u for j in range(3)))
                assert min(clearance(P, q) for q in nbs) > MIN_CLEAR, (g, i, k)
                assert all(CROP[0] + 2 < x < CROP[0] + CW - 2 and CROP[1] + 2 < y < CROP[1] + CH - 2 for x, y in P), (g, i, k)
            assert (c[3] is None) == (g == 0), (g, i)
            if g:                                                                            # ebeveyn bir önceki iterasyondan kalanlardan
                assert c[3] in SURV[g - 1], (g, i)
                assert abs(c[0] - a[0]) < 45                                                 # çocuk ebeveyninin yakınında
    assert min(clearance(placed(0, 0, 0), q) for q in nbs) > MIN_CLEAR                       # mevcut yerleşim de öyle
    # arama yakınsar: her iterasyonda en iyi daha iyi, yayılma daha dar; kalanlar gerçekten en iyi ikisi
    bests = [min(row) for row in COST]
    spreads = [max(row) - min(row) for row in COST]
    assert all(a > b for a, b in zip(bests, bests[1:])) and bests[-1] == 0
    assert all(a > b for a, b in zip(spreads, spreads[1:]))
    for g in range(NG):
        assert len(SURV[g]) == KEEP and BEST[g] in SURV[g]
        assert max(COST[g][i] for i in SURV[g]) < min(COST[g][i] for i in range(N) if i not in SURV[g])
        assert all(0 <= v <= 1 for v in FRAC[g])
    # grafik: işaretler eksenlerin içinde, sütunlar birbirine karışmıyor; bant her iterasyonda daralıyor
    for G, width in ((WIDE, W), (NARROW, M_W)):
        pts = dots(G)
        flat, edge = band_edges(G)
        for g in range(NG):
            for x, y in pts[g]:
                assert G["ax"] + G["r"] < x < G["xend"] - G["r"] - 8 and G["ybest"] - 1e-6 <= y <= G["yworst"] + 1e-6
                assert abs(x - G["cols"][g]) + G["r"] <= flat                               # işaretler bandın düzlüğünde
        heights = [max(y for _, y in col) - min(y for _, y in col) for col in pts]
        assert all(a > b for a, b in zip(heights, heights[1:]))
        assert G["xend"] <= width - 12 and G["tx1"] <= width - 12 and edge[-1] < G["xend"] - 8
        assert G["ytop"] + 8 < G["ybest"] - G["r"] - 5 and G["yworst"] + G["r"] + 5 < G["ay"]
    # yazı: yalnız sayfadaki terimler, sayı yok (DA'nın alt simgesi dışında)
    for tr, en in LABELS.values():
        assert not any(ch.isdigit() for ch in (tr + en).replace("₁₅₀", ""))
    # zamanlama
    for g in range(NG):
        assert arrive(g, N - 1) + 0.3 < SELECT[g]
        assert SELECT[g] + 0.75 < (APPEAR[g + 1] if g < NG - 1 else T_FIN + FIN)
    assert SELECT[-1] + 0.3 <= T_FIN                                                         # son kalanlar belirginleşir, sonra dolar
    assert T_FIN + FIN + 2.5 < T_DIP0 < T_DIP1 <= T_RESET <= T_UP0 < T_UP1 < T and 12 <= T <= 18
    # dar ekran: vaziyet ile grafik aynı yerde sırayla durur; ikisi de çerçeveye sığar, çerçeve 440 px'i geçmez
    mx, my, msc = M_PLAN
    m_h = H_M / M_SCALE
    assert 12 <= mx and mx + CW * msc <= M_W - 12 and my + CH * msc + 8 <= m_h
    assert NARROW["xlab"][1] + 6 <= m_h and NARROW["ty"] + 6 <= m_h and not NARROW["live"] and WIDE["live"]
    kit.phone_frame(W, H_M)
    # sağ alt köşe boş: dar ekranda vaziyet ve eksen oku köşenin üstünde, yazılar solunda
    m_font = 19
    assert abs(kit.phone_px(m_font, W, M_SCALE) - 11.08) < 0.01
    cm = CORNER_PX["narrow"] / (kit.PHONE_FRAME * M_SCALE / W)
    longest = {k: max(len(LABELS[k][0]), len(LABELS[k][1])) * CHAR_W * m_font for k in LABELS}
    first_end = NARROW["tx0"] + NARROW["gs"] + 8 + longest["vr"]
    second_end = NARROW["tx1"] + NARROW["gs"] + 8 + longest["vp"]
    assert my + CH * msc + 1 <= m_h - cm and NARROW["ay"] + 4.5 + 1.5 <= m_h - cm
    assert first_end + 14 <= NARROW["tx1"] and second_end + 4 <= M_W - cm and NARROW["xlab"][0] + 4 <= M_W - cm
    assert my + CH * msc + 8 <= NARROW["ty"] - m_font * 0.8                                   # adlar vaziyetin altında
    assert NARROW["title"][0] + longest["ya"] <= M_W - 12 and NARROW["xlab"][0] - longest["xa"] >= NARROW["ax"]
    # geniş ekranda da öyle (en dar çerçevede köşe en büyük yeri tutar)
    cw = CORNER_PX["wide"] / (WIDE_FRAME_MIN / W)
    assert WIDE["xlab"][0] + 2 <= W - cw and WIDE["ay"] + 4.5 + 1.5 <= H - cw
    # sıra: son yerleşim görülür, sonra vaziyet söner; grafik belirirken açılır ve okunacak kadar durur.
    # Baştan kurulum grafik sönmüşken, vaziyet geri gelmeden olur
    assert T_FIN + FIN + 0.5 <= SEQ - FADE + 1e-6 and SEQ <= M_WIPE0 and M_RING + 0.35 + 1.5 <= T - 2 * FADE + 1e-6
    assert T_DIP1 - 1e-6 <= T - FADE <= T_RESET
    px, py, sc = PLAN
    assert px + CW * sc + 40 < WIDE["ax"] and py + CH * sc <= H - 8 and WIDE["xlab"][1] + 6 <= H


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "toplukonut-search.svg"), build())
