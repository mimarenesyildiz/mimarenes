# -*- coding: utf-8 -*-
"""Üsküdar Meydanı sayfa içi animasyonu: üç analiz, aynı plan.

Sayfadaki "Simülasyon Süreci" bölümünün altında durur. Başlık animasyonu optimizasyonun
sonucunu (45 ağaç, 221 görünürlük), uskudar-steps beş koşuyu gösterir; bu animasyon onlardan
önce gelen girdileri gösterir: aynı meydan planı üç analizde üç ayrı şey söyler.

  1. görüş    metro çıkışlarından kıyıya ve camilere görüş hatları çekilir; araya giren
              ağaç hattı keser                                      -> görünürlük
  2. güneş    ikinci katman planın üstüne biner: güneş gökyüzünde yürür, ağaçların
              gölgesi onunla döner
  3. rüzgâr   üçüncü katman biner: rüzgâr meydanın üstünden akar
              güneş ve rüzgâr birlikte                               -> termal konfor (UTCI)
  İki ölçüt optimizasyona girer.

Her katmanda aynı ağaçlar durur: görüş hattını kesen ağaç, gölgeyi veren ağaçtır.
Optimizasyonun neden gerektiği budur.

Geometri başlık animasyonuyla ortaktır (motion/uskudar-header.json); ağaçlar,
uskudar-header.py'nin ağaçlandırılabilir alana serptiği 224 konumdan seçilir.

Sayfada yazmadığı için şematik kalanlar (hiçbirine sayı yazılmaz):
  - Ağaçlar bir aday yerleşimdir, optimizasyonun sonucu değildir: 224 konumdan alana
    yayılmış 46'sı (sayfadaki 43 – 224 aralığının içinde). Hangi hattın açık kaldığı bu
    seçime bağlıdır; çizim okunsun diye hatların yarısı açık bırakıldı.
  - Görüş hatları: 4 çıkış noktası x 4 ana nokta = 16 hat (başlıkta 7 x 4). Sayfadaki 56
    görüş açısının hangi çiftler olduğu yazmıyor.
  - Güneşin yolu ve gölgenin boyu: doğudan batıya genel bir gün; belirli bir tarih ya da
    saat değildir. Gölge, kuzey yarımkürede olduğu gibi batıdan kuzeye, oradan doğuya döner.
  - Rüzgârın yönü sayfada yazmıyor. Çizimde kuzeydoğudan eser; EPW verisinden okunmuş
    değildir. Akış hesabı yapılmadığı için çizgiler ağaçların çevresinde bükülmez.
  - UTCI değeri ve 15 konfor noktasının yeri sayfada yok: çizilmez.

Telefonda aynı SVG'nin içindeki ayrı, dar sürüm görünür (.narrow): katmanlar daha dik
durur, ad katmanın üstündeki aralığa çıkar, "optimizasyon" ve "UTCI" yazıları kalkar.

Kullanım:  python motion/uskudar-layers.py      -> motion/uskudar-layers.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, text, dyn                # noqa: E402

HD = kit.sibling("uskudar-header.py")                # geometri ve ağaç konumları başlıkla ortak
kit.seed(4346)                                       # yüklemeden sonra: başlığın tohumu bunu ezmesin
NS = "musl"
GEO = HD.GEO

# ------------------------------------------------------------------ sayfadaki sayılar
TREES_MIN, TREES_MAX = HD.TREES_MIN, HD.TREES_MAX    # ağaç sayısı aralığı: 43 – 224

# ------------------------------------------------------------------ plan (başlığın harita pikseli, yaklaşık 1 m)
PX0, PY0, PX1, PY1 = 34.0, 22.0, 592.0, 410.0        # katmanın haritadan kestiği pencere
PW, PH = PX1 - PX0, PY1 - PY0
N_TREES = 46                                         # aday yerleşimdeki ağaç sayısı
R_TREE = 7.0                                         # 1,0 modelinin taç yarıçapı (üç model: 0,85 / 1,0 / 1,2)
CLEAR = 2.5                                          # açık hattın ağaç tacına en az uzaklığı
EXITS = (0, 3, 5, 6)                                 # hat çekilen çıkış noktaları (batıdan doğuya)
OPEN = {(0, 2), (0, 3), (3, 0), (3, 2), (5, 0), (5, 3), (6, 1), (6, 3)}      # açık kalan hatlar: (çıkış, ana nokta)
SD_LEN, SD_R = 2.4, 0.92                             # gölge: boyu ve yarı genişliği (taç yarıçapının katı)
SD_ORG = SD_R / (SD_LEN + 2 * SD_R)                  # gölgenin döndüğü nokta (ağacın dibi), kutunun eninin kesri
# gölgenin yönü (plan açısı: 0 doğu, -90 kuzey) ve boyu: sabah batıya uzun, öğlen kuzeye kısa, öğleden sonra kuzeydoğuya
SD_KEYS = ((-180.0, 1.0), (-90.0, 0.6), (-40.0, 0.86))
WIND_FROM = 45.0                                     # rüzgârın geldiği yön: kuzeyden doğuya derece (şematik)
N_WIND = 7
CH = 0.6                                             # mono yazıda bir harfin genişliği (em)


def radius(i):
    return R_TREE * HD.TREES[i]["m"]


def gap(i, j):
    a, b = HD.TREES[i]["p"], HD.TREES[j]["p"]
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pick_trees():
    """Aday yerleşim: açık kalacak hatlara değmeyen konumlardan, birbirine en uzak olanlar sırayla."""
    lines = [(HD.METRO[m], HD.KEYS[k]) for m, k in sorted(OPEN)]
    ok = [i for i, t in enumerate(HD.TREES)
          if all(HD.seg_dist(t["p"], a, b) > radius(i) + CLEAR for a, b in lines)]
    cx = sum(HD.TREES[i]["p"][0] for i in ok) / len(ok)
    cy = sum(HD.TREES[i]["p"][1] for i in ok) / len(ok)
    keep = [min(ok, key=lambda i: math.hypot(HD.TREES[i]["p"][0] - cx, HD.TREES[i]["p"][1] - cy))]
    while len(keep) < N_TREES:
        keep.append(max((i for i in ok if i not in keep), key=lambda i: min(gap(i, j) for j in keep)))
    return sorted(keep)


TREES = pick_trees()
LINES = [(m, k) for m in EXITS for k in range(len(HD.KEYS))]


def blocker(m, k):
    """Hattı kesen ilk ağaç: (hat boyunca kesir, ağaç). Kesen yoksa None."""
    a, b = HD.METRO[m], HD.KEYS[k]
    dx, dy = b[0] - a[0], b[1] - a[1]
    hits = []
    for i in TREES:
        q = HD.TREES[i]["p"]
        if HD.seg_dist(q, a, b) < radius(i) - 1.0:
            hits.append((((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy), i))
    return min(hits) if hits else None


CUT = {ln: blocker(*ln) for ln in LINES}


def pin_tree():
    """Üç katmanda da işaretlenen ağaç: uzun bir hattı ortasına yakın bir yerde kesen."""
    best = None
    for (m, k), hit in sorted(CUT.items()):
        if hit is None:
            continue
        a, b = HD.METRO[m], HD.KEYS[k]
        score = math.hypot(b[0] - a[0], b[1] - a[1]) * (1 - abs(hit[0] - 0.5))
        if best is None or score > best[0]:
            best = (score, hit[1])
    return best[1]


PIN = pin_tree()

# ------------------------------------------------------------------ yerleşim
W, H = 1200, 452
H_M = 1296                                           # dar ekranda çerçeve: --ar-m: 1200 / 1296
# ox: katmanın sol alt köşesi · sc: harita pikseli -> çizim birimi · k: kuzeye doğru sağa kayma
# s: derinlik kısalması · top, gap: ilk katmanın üstü ve katmanlar arası boşluk · fs: yazı boyları
LAY = {
    "wide": dict(ox=200.0, sc=0.80, k=0.50, s=0.42, top=18.0, gap=13.6, fs=dict(lb=14.5, ob=14.5, sub=14.5),
                 sun=dict(r=6.5, ray=12.0, park=(32.0, 52.0), start=(520.0, 100.0), rise=150.0)),
    "narrow": dict(ox=24.0, sc=0.79, k=0.34, s=0.56, top=30.0, gap=30.0, fs=dict(lb=19.5, ob=19.5),
                   sun=dict(r=7.0, ray=13.0, park=(28.0, 34.0), start=(497.0, 138.0), rise=190.0)),
}
MID = dict(lb=17.5, ob=17.5, sub=17.5)               # 901 – 1100 px: geniş sürümün yazıları
LOW = dict(lb=20.5, ob=20.5, sub=20.5)               # 769 – 900 px
LABELS = (("rüzgâr", "wind"), ("güneş", "sun"), ("görüş", "sightlines"))      # üstten alta
OUT_V = ("görünürlük", "visibility")
OUT_C = ("termal konfor", "thermal comfort")
OUT_F = ("optimizasyon", "optimization")
ARROW = (44.0, 18.0, 22.0)                           # okların yazılara uzaklığı: UTCI'nin altı, yazının üstü, yazının altı

# ------------------------------------------------------------------ zamanlama (sn)
T = 16.7
D0 = 0.6
T_LN0, LN_STEP, LN_DUR = 0.3, 0.13, 0.45             # görüş hatları çıkış sırasıyla çekilir
T_OUT_V = 2.9                                        # -> görünürlük
T_SUN_IN, DROP = 3.6, 0.5                            # güneş katmanı biner
T_SUN0, T_SUN1 = 4.5, 7.5                            # güneş yürür, gölge döner
T_WIND_IN = 8.0                                      # rüzgâr katmanı biner
T_WIND0, WIND_STEP = 8.6, 0.1                        # akış çizgileri belirir
T_OUT_C = 9.9                                        # -> termal konfor
T_PIN = 10.9                                         # aynı ağaç üç katmanda işaretlenir
T_FIN = 11.9                                         # -> optimizasyon
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 15.3, 15.7, 15.8, 16.1, 16.5

M = kit.Moves(NS, T, T_RESET)
p = M.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


# ------------------------------------------------------------------ izdüşüm
class Proj:
    """Planı eğik bir katmana çevirir: kuzey sağa kayar (k), derinlik kısalır (s)."""

    def __init__(self, name):
        lay = LAY[name]
        self.name, self.lay = name, lay
        self.ox, self.sc, self.k, self.s = lay["ox"], lay["sc"], lay["k"], lay["s"]
        self.sw = self.sc * (PW + self.k * PH)       # katmanın ekrandaki eni
        self.sh = self.sc * self.s * PH              # ve boyu
        self.tri = self.sc * self.k * PH             # eğik kenarın yatay payı
        self.tops = [lay["top"] + j * (self.sh + lay["gap"]) for j in range(3)]
        # dairenin izdüşümü: eğik bir elips
        a, b, d = self.sc, -self.sc * self.k, self.sc * self.s
        m11, m22, m12 = a * a + b * b, d * d, b * d
        root = math.hypot(m11 - m22, 2 * m12)
        self.e1 = math.sqrt((m11 + m22 + root) / 2)
        self.e2 = math.sqrt((m11 + m22 - root) / 2)
        self.eth = 0.5 * math.atan2(2 * m12, m11 - m22)

    def xy(self, px, py):
        return self.ox + self.sc * ((px - PX0) + self.k * (PY1 - py)), self.sc * self.s * (py - PY0)

    def vec(self, dx, dy):
        return self.sc * (dx - self.k * dy), self.sc * self.s * dy

    def matrix(self):
        sc, k, s = self.sc, self.k, self.s
        return f"matrix({pc(sc)} 0 {pc(-sc * k)} {pc(sc * s)} {pc(self.ox - sc * PX0 + sc * k * PY1)} {pc(-sc * s * PY0)})"

    def ring(self, px, py, r):
        """Plandaki dairenin katmandaki elipsi (tek alt yol)."""
        x, y = self.xy(px, py)
        rx, ry, deg = r * self.e1, r * self.e2, math.degrees(self.eth)
        ux, uy = rx * math.cos(self.eth), rx * math.sin(self.eth)
        arc = f"a{f(rx)} {f(ry)} {f(deg)} 1 0 "
        return f"M{f(x - ux)} {f(y - uy)}{arc}{f(2 * ux)} {f(2 * uy)}{arc}{f(-2 * ux)} {f(-2 * uy)}z"

    def edge_x(self, y, right=False):
        """Katmanın sol (ya da sağ) eğik kenarının, üstten y kadar aşağıdaki x'i."""
        return self.ox + (self.sc * PW if right else 0.0) + self.tri * (1 - y / self.sh)


def clip_poly(poly):
    """Çokgeni pencereye kırpar (Sutherland – Hodgman)."""
    def cut(pts, inside, cross):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if inside(b):
                if not inside(a):
                    out.append(cross(a, b))
                out.append(b)
            elif inside(a):
                out.append(cross(a, b))
        return out

    def at_x(x):
        return lambda a, b: (x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))

    def at_y(y):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y)

    pts = [tuple(q) for q in poly]
    pts = cut(pts, lambda q: q[0] >= PX0, at_x(PX0))
    pts = cut(pts, lambda q: q[0] <= PX1, at_x(PX1))
    pts = cut(pts, lambda q: q[1] >= PY0, at_y(PY0))
    return cut(pts, lambda q: q[1] <= PY1, at_y(PY1))


def clip_line(a, b, inset=0.0):
    """Doğru parçasını pencereye kırpar (Liang – Barsky). Dışarıdaysa None."""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for pp, q in ((-dx, a[0] - PX0 - inset), (dx, PX1 - inset - a[0]), (-dy, a[1] - PY0 - inset), (dy, PY1 - inset - a[1])):
        if pp == 0:
            if q < 0:
                return None
            continue
        r = q / pp
        if pp < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
    if t0 >= t1:
        return None
    return (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)


def resample(points, step):
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        n = max(1, round(math.hypot(x2 - x1, y2 - y1) / step))
        out += [(x1 + (x2 - x1) * j / n, y1 + (y2 - y1) * j / n) for j in range(n)]
    return out


def coast_points():
    """Kıyı çizgisinin pencerede kalan parçası (kuzeydoğudan batıya)."""
    pts = []
    line = GEO["water"][1:]
    for a, b in zip(line, line[1:]):
        c = clip_line(a, b)
        if c:
            if not pts or math.hypot(pts[-1][0] - c[0][0], pts[-1][1] - c[0][1]) > 1e-6:
                pts.append(c[0])
            pts.append(c[1])
    return pts


def wind_lines():
    """Rüzgâr çizgileri: pencereyi aynı yönde kesen koşut doğrular (geldiği uçtan gittiği uca)."""
    a = math.radians(WIND_FROM)
    d = (-math.sin(a), math.cos(a))                  # estiği yön (plan: x doğu, y güney)
    n = (d[1], -d[0])
    cs = [n[0] * x + n[1] * y for x in (PX0, PX1) for y in (PY0, PY1)]
    out = []
    for j in range(N_WIND):
        c = min(cs) + (max(cs) - min(cs)) * (j + 0.5) / N_WIND
        mid = (n[0] * c, n[1] * c)
        far = 2000.0
        seg_ = clip_line((mid[0] - d[0] * far, mid[1] - d[1] * far), (mid[0] + d[0] * far, mid[1] + d[1] * far), 14.0)
        if seg_ and math.hypot(seg_[1][0] - seg_[0][0], seg_[1][1] - seg_[0][1]) > 110:
            out.append(seg_)
    return out, d


WIND, WIND_DIR = wind_lines()


# ------------------------------------------------------------------ parçalar (katmanın üstü y = 0)
def corners(g):
    return [g.xy(PX0, PY0), g.xy(PX1, PY0), g.xy(PX1, PY1), g.xy(PX0, PY1)]


def ground(g):
    """Planın zemini: katmanın kenarı, deniz, kıyı. Üç katmanda da aynıdır."""
    o = []
    cs = corners(g)
    o.append('<path class="pg" d="M' + "L".join(f"{f(x)} {f(y)}" for x, y in cs) + 'Z"/>')
    sea = [g.xy(*q) for q in clip_poly(GEO["water"])]
    o.append(f'<path class="sea" d="{kit.blob(resample(sea, 15), 0.2, 1.1)}"/>')
    coast = [g.xy(*q) for q in coast_points()]
    o.append('<path class="ink coast" d="M' + "L".join(f"{f(kit.jit(x, 0.4))} {f(kit.jit(y, 0.4))}" for x, y in coast) + '"/>')
    edge = "".join(seg(a[0], a[1], b[0], b[1], 0.3, 1.6, 0.4) for a, b in zip(cs, cs[1:] + cs[:1]))
    o.append(f'<path class="ink ol" d="{edge}"/>')
    return "".join(o)


def solids(g):
    """Tarihi yapılar: kalıcı, siyah dolu. Analiz çizgilerinin üstünde durur."""
    return "".join('<path class="solid" d="M' + "L".join(f"{f(kit.jit(x, 0.3))} {f(kit.jit(y, 0.3))}"
                                                           for x, y in (g.xy(*q) for q in poly)) + 'Z"/>'
                   for poly in GEO["historic"])


def slot(g):
    """Henüz binmemiş katmanın yeri: noktalı boş çerçeve."""
    return '<path class="ph" d="M' + "L".join(f"{f(x)} {f(y)}" for x, y in corners(g)) + 'Z"/>'


def trees(g):
    return '<path class="tr" d="' + "".join(g.ring(*HD.TREES[i]["p"], radius(i)) for i in TREES) + '"/>'


def view_lines(g):
    """Görüş hatları: açık olan ana noktaya varır; kesilen, ağaçta biter ve kalanı soluk kalır."""
    o = []
    for n, (m, k) in enumerate(LINES):
        a, b = HD.METRO[m], HD.KEYS[k]
        x1, y1 = g.xy(*a)
        x2, y2 = g.xy(*b)
        ln = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / ln, (y2 - y1) / ln
        t0 = T_LN0 + n * LN_STEP
        hit = CUT[(m, k)]
        sx, sy = x1 + ux * 4, y1 + uy * 4
        ex, ey = x2 - ux * 7, y2 - uy * 7
        if hit is None:
            o.append(f'<path class="vl {M.cls("draw", t0, LN_DUR)}" pathLength="1" d="M{f(sx)} {f(sy)}L{f(ex)} {f(ey)}"/>')
            continue
        cx, cy = x1 + (x2 - x1) * hit[0], y1 + (y2 - y1) * hit[0]       # ağacın tacının içinde kalan nokta
        dur = round(LN_DUR * max(0.45, hit[0]), 2)
        o.append(f'<path class="vl {M.cls("draw", t0, dur)}" pathLength="1" d="M{f(sx)} {f(sy)}L{f(cx)} {f(cy)}"/>')
        o.append(f'<path class="vg {M.cls("show", round(t0 + dur, 2), 0.3)}" d="M{f(cx)} {f(cy)}L{f(ex)} {f(ey)}"/>')
    return o


def view_points(g):
    o = []
    for j, m in enumerate(EXITS):
        x, y = g.xy(*HD.METRO[m])
        o.append(f'<circle class="mp pop" cx="{f(x)}" cy="{f(y)}" r="{g.lay["dot"]}" style="--d:{pc(0.7 + j * 0.05)}s"/>')
    for j, q in enumerate(HD.KEYS):
        x, y = g.xy(*q)
        o.append(f'<g class="pop" style="--d:{pc(0.85 + j * 0.06)}s"><circle class="kr" cx="{f(x)}" cy="{f(y)}" r="{g.lay["key"]}"/>'
                 f'<circle class="kd" cx="{f(x)}" cy="{f(y)}" r="{pc(g.lay["key"] * 0.4)}"/></g>')
    return o


def shadows(g):
    """Ağaç gölgeleri: plan düzleminde, ağacın dibinden uzanan birer şerit; hepsi güneşle birlikte döner."""
    o = [f'<g class="sds" transform="{g.matrix()}">']
    for i in TREES:
        x, y = HD.TREES[i]["p"]
        r = radius(i) * SD_R
        ln = radius(i) * SD_LEN
        o.append(f'<path class="sd" d="M{f(x)} {f(y - r)}h{f(ln)}a{f(r)} {f(r)} 0 0 1 0 {f(2 * r)}h{f(-ln)}a{f(r)} {f(r)} 0 0 1 0 {f(-2 * r)}z"/>')
    o.append("</g>")
    return "".join(o)


def wind(g):
    o = []
    vx, vy = g.vec(*WIND_DIR)
    ln = math.hypot(vx, vy)
    ux, uy = vx / ln, vy / ln
    for j, (a, b) in enumerate(WIND):
        x1, y1 = g.xy(*a)
        x2, y2 = g.xy(*b)
        hx, hy = x2 - ux * 8, y2 - uy * 8
        head = (f"M{f(hx - uy * 4)} {f(hy + ux * 4)}L{f(x2)} {f(y2)}L{f(hx + uy * 4)} {f(hy - ux * 4)}")
        o.append(f'<g class="{M.cls("show", round(T_WIND0 + j * WIND_STEP, 2), 0.4)}">'
                 f'<path class="wl" d="M{f(x1)} {f(y1)}L{f(x2 - ux * 3)} {f(y2 - uy * 3)}" style="animation-delay:-{pc(j * 0.17)}s"/>'
                 f'<path class="wa" d="{head}"/></g>')
    return "".join(o)


def pin(g):
    """Aynı ağaç, üç katmanda: çevresine birer halka, halkaların arasına düşey ince bir çizgi."""
    px, py = HD.TREES[PIN]["p"]
    r = radius(PIN) + 5.5
    x, y = g.xy(px, py)
    half = r * g.sc * g.s + 2                        # halkanın düşey yarı boyu
    o = []
    for a, b in ((0, 1), (1, 2)):
        o.append(f'<path class="pl {M.cls("show", T_PIN + 0.15, 0.5)}" d="M{f(x)} {f(g.tops[a] + y + half)}V{f(g.tops[b] + y - half)}"/>')
    for level in range(3):
        o.append(f'<g transform="translate(0 {f(g.tops[level])})">'
                 f'<path class="pn {M.cls("pop", round(T_PIN + 0.12 * level, 2), 0.4)}" d="{g.ring(px, py, r)}"/></g>')
    return o


def sun_track(g):
    """Güneşin yolu: (kesir, durduğu yere göre dx, dy). Doğuda alçakta başlar, yükselir, batıda durur."""
    sun = g.lay["sun"]
    (x0, y0), (x1, y1) = sun["start"], sun["park"]
    n = 10
    out = []
    for j in range(n + 1):
        u = j / n
        out.append((u, x0 + (x1 - x0) * u - x1, y0 + (y1 - y0) * u - sun["rise"] * math.sin(math.pi * u) ** 2 - y1))
    return out


def sun(g):
    s = g.lay["sun"]
    x, y = g.ox + s["park"][0], g.tops[1] + s["park"][1]
    rays = "".join(f"M{f(x + math.cos(a) * (s['r'] + 2.5))} {f(y + math.sin(a) * (s['r'] + 2.5))}"
                   f"L{f(x + math.cos(a) * s['ray'])} {f(y + math.sin(a) * s['ray'])}"
                   for a in (math.pi * j / 4 for j in range(8)))
    return f'<g class="sn sn{g.name[0]}"><path class="sr" d="{rays}"/><circle class="sc" cx="{f(x)}" cy="{f(y)}" r="{s["r"]}"/></g>'


def label(g, level, extra=""):
    tr, en = LABELS[level]
    if g.name == "wide":                              # katmanın sol üstündeki boş üçgende, sağa dayalı
        return text(g.ox + g.tri - 37, g.tops[level] + 17, tr, "lb" + extra, en, ' text-anchor="end"')
    return text(g.ox, g.tops[level] - 8, tr, "lb" + extra, en)      # dar: katmanın üstündeki aralıkta


def outputs(g):
    mid = [t + g.sh / 2 for t in g.tops]
    xr = g.ox + g.sc * PW + g.tri / 2                # sağ kenar, katmanın orta yüksekliğinde
    y_tk, y_gv = (mid[0] + mid[1]) / 2, mid[2]
    o = []
    if g.name == "wide":
        x0, xb, xt = xr + 12, g.ox + g.sw + 14, g.ox + g.sw + 32       # çentik katmanın ortasından çıkar, köşesinin dışından iner
        o.append(f'<path class="cn {M.cls("draw", T_OUT_V, 0.4)}" pathLength="1" d="M{f(x0)} {f(y_gv)}H{f(xt - 8)}"/>')
        o.append(f'<g class="{M.cls("show", T_OUT_V + 0.25, 0.35)}">' + text(xt, y_gv, OUT_V[0], "ob", OUT_V[1], ' dy=".35em"') + "</g>")
        o.append(f'<path class="cn {M.cls("draw", T_OUT_C, 0.55)}" pathLength="1" d="M{f(x0)} {f(mid[0])}H{f(xb)}V{f(mid[1])}H{f(x0)}"/>')
        o.append(f'<path class="cn {M.cls("draw", T_OUT_C + 0.35, 0.3)}" pathLength="1" d="M{f(xb)} {f(y_tk)}H{f(xt - 8)}"/>')
        o.append(f'<g class="{M.cls("show", T_OUT_C + 0.5, 0.35)}">' + text(xt, y_tk, OUT_C[0], "ob", OUT_C[1], ' dy=".35em"')
                 + text(xt, y_tk, "UTCI", "sub", None, ' dy="1.75em"') + "</g>")
        # iki ölçüt optimizasyona girer: aynı sütunda, iki ok ortadaki yazıda buluşur
        ym, xa = (y_tk + y_gv) / 2, xt + 14
        o.append(f'<path class="cn {M.cls("draw", T_FIN, 0.45)}" pathLength="1" d="M{f(xa)} {f(y_tk + ARROW[0])}V{f(ym - ARROW[1])}l-4 -6l4 6l4 -6"/>')
        o.append(f'<path class="cn {M.cls("draw", T_FIN, 0.45)}" pathLength="1" d="M{f(xa)} {f(y_gv - ARROW[1])}V{f(ym + ARROW[2])}l-4 6l4 -6l4 6"/>')
        o.append(f'<g class="{M.cls("show", T_FIN + 0.4, 0.35)}">' + text(xt, ym, OUT_F[0], "ob", OUT_F[1], ' dy=".35em"') + "</g>")
        return o
    # dar: görünürlük alttaki katmanın altında; termal konfor üstteki iki katmanın arasındaki aralıkta
    xb = g.lay["bracket"]
    x0 = xr + 8
    o.append(f'<path class="cn {M.cls("draw", T_OUT_C, 0.55)}" pathLength="1" d="M{f(x0)} {f(mid[0])}H{f(xb)}V{f(mid[1])}H{f(x0)}"/>')
    o.append(f'<path class="cn {M.cls("draw", T_OUT_C + 0.35, 0.3)}" pathLength="1" d="M{f(xb)} {f(y_tk)}h-10"/>')
    o.append(f'<g class="{M.cls("show", T_OUT_C + 0.5, 0.35)}">'
             + text(xb - 16, y_tk, OUT_C[0], "ob", OUT_C[1], ' text-anchor="end" dy=".35em"') + "</g>")
    yb = g.tops[2] + g.sh
    yt = yb + g.lay["row"]
    o.append(f'<path class="cn {M.cls("draw", T_OUT_V, 0.4)}" pathLength="1" d="M{f(g.ox + 12)} {f(yb + 5)}V{f(yt)}h10"/>')
    o.append(f'<g class="{M.cls("show", T_OUT_V + 0.25, 0.35)}">' + text(g.ox + 28, yt, OUT_V[0], "ob", OUT_V[1], ' dy=".35em"') + "</g>")
    return o


LAY["wide"].update(dot=2.8, key=5.6)
LAY["narrow"].update(dot=3.6, key=6.6, bracket=584.0, row=24.0)


def scene(name):
    g = Proj(name)
    ground_s, top_s = ground(g), solids(g) + trees(g)
    place = lambda level, body: f'<g transform="translate(0 {f(g.tops[level])})">{body}</g>'      # noqa: E731
    o = [f'<g class="{name}">']
    # üstteki iki katmanın yeri baştan bellidir: noktalı boş çerçeve
    o.append('<g class="fade" style="--d:.3s;--t:.7s">' + place(0, slot(g)) + place(1, slot(g)) + "</g>")
    # görüş: planın kendisi kalıcıdır; hatlar her turda yeniden çekilir
    o.append(place(2, f'<g class="fade" style="--d:.1s;--t:.7s">{ground_s}</g>' + dyn(*view_lines(g))
                   + f'<g class="fade" style="--d:.45s;--t:.6s">{top_s}</g>' + "".join(view_points(g))))
    o.append('<g class="fade" style="--d:.5s">' + label(g, 2) + "</g>")
    parts = [
        # güneş: katman biner, sonra güneş yürür ve gölgeler döner
        f'<g class="{M.cls("drop", T_SUN_IN, DROP)}">' + place(1, ground_s + shadows(g) + top_s) + label(g, 1) + "</g>",
        sun(g),
        # rüzgâr: katman biner, akış çizgileri belirir
        f'<g class="{M.cls("drop", T_WIND_IN, DROP)}">' + place(0, ground_s + wind(g) + top_s) + label(g, 0) + "</g>",
    ]
    o.append(dyn(*parts, *pin(g), *outputs(g)))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ stil
def sun_kf(name):
    g = Proj(name)
    loop = "var(--T) linear var(--d0) infinite backwards"
    track = sun_track(g)
    at = lambda q: f"translate({pc(q[1])}px,{pc(q[2])}px)"       # noqa: E731
    rows = [f"0%,{p(T_SUN0 - 0.3)}%{{transform:{at(track[0])} scale(0);animation-timing-function:cubic-bezier(.3,1.5,.5,1)}}",
            f"{p(T_SUN0)}%{{transform:{at(track[0])} scale(1)}}"]
    for q in track[1:-1]:
        rows.append(f"{p(T_SUN0 + (T_SUN1 - T_SUN0) * q[0])}%{{transform:{at(q)} scale(1)}}")
    rows += [f"{p(T_SUN1)}%,{R0}%{{transform:translate(0px,0px) scale(1)}}", f"{R1}%,100%{{transform:{at(track[0])} scale(0)}}"]
    sfx = name[0]
    return f"@keyframes {NS}-sn{sfx}{{{''.join(rows)}}}.{NS} .sn{sfx}{{animation:{NS}-sn{sfx} {loop}}}"


def shadow_css():
    """Gölgelerin dönüşü: güneş yolunun ilk yarısında batıdan kuzeye, ikinci yarısında kuzeyden doğuya doğru."""
    loop = "var(--T) linear var(--d0) infinite backwards"
    pose = lambda q: f"rotate({pc(q[0])}deg) scaleX({pc(q[1])})"         # noqa: E731
    a, b, c = SD_KEYS
    rows = (f"0%,{p(T_SUN0)}%{{transform:{pose(a)}}}{p((T_SUN0 + T_SUN1) / 2)}%{{transform:{pose(b)}}}"
            f"{p(T_SUN1)}%,{R0}%{{transform:{pose(c)}}}{R1}%,100%{{transform:{pose(a)}}}")
    return (f".{NS} .sd{{fill:var(--hot);transform-box:fill-box;transform-origin:{pc(SD_ORG * 100)}% 50%;"
            f"transform:{pose(c)};animation:{NS}-sd {loop}}}\n@keyframes {NS}-sd{{{rows}}}")


def fonts(sizes, scope=""):
    return "".join(f".{NS} {scope}.{c}{{font-size:{pc(s)}px}}" for c, s in sizes.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    phone = kit.phone_fonts(NS, {f"narrow .{c}": s for c, s in LAY["narrow"]["fs"].items()}, W, 2)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .narrow{{display:none}}
.{NS} .pg{{fill:var(--ink);fill-opacity:.03}}
.{NS} .sea{{fill:var(--hot);fill-opacity:.1}}
.{NS} .ol{{stroke-width:1.1;opacity:.6}}
.{NS} .ph{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 5;stroke-linecap:round;opacity:.7}}
.{NS} .coast{{stroke-width:1.4;stroke-linejoin:round}}
.{NS} .tr{{fill:var(--paper);stroke:var(--ink);stroke-width:1.1}}
.{NS} .vl{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round}}
.{NS} .vg{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-dasharray:1.5 4;stroke-linecap:round}}
.{NS} .mp{{fill:var(--ink);stroke:var(--paper);stroke-width:1.2}}
.{NS} .kr{{fill:var(--paper);stroke:var(--hot);stroke-width:1.8}}
.{NS} .kd{{fill:var(--hot)}}
.{NS} .sds{{opacity:.5}}
{shadow_css()}
.{NS} .wl{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round;stroke-dasharray:9 7;animation:{NS}-wf 1s linear infinite}}
@keyframes {NS}-wf{{to{{stroke-dashoffset:-16}}}}
.{NS} .wa{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .sn{{transform-box:fill-box;transform-origin:50% 50%}}
.{NS} .sc{{fill:var(--paper);stroke:var(--hot);stroke-width:1.7}}
.{NS} .sr{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round}}
.{NS} .pn{{fill:none;stroke:var(--hot);stroke-width:1.7}}
.{NS} .pl{{fill:none;stroke:var(--hot);stroke-width:1.2;stroke-dasharray:1.5 4.5;stroke-linecap:round}}
.{NS} .cn{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .lb{{fill:var(--ink)}}
.{NS} .ob{{font-weight:600;fill:var(--ink)}}
.{NS} .sub{{fill:var(--ink3)}}
{fonts(LAY["wide"]["fs"])}
{phone}
{M.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}{p(T_UP1)}%,100%{{opacity:1}}}}
{M.css()}
{sun_kf("wide")}
{sun_kf("narrow")}
@media (min-width:901px) and (max-width:1100px){{{fonts(MID)}}}
@media (min-width:769px) and (max-width:900px){{{fonts(LOW)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .wide{{display:none}}.{NS} .narrow{{display:inline}}{kit.base_css_mobile(NS)}.{NS} .ol,.{NS} .ph{{stroke-width:1.5}}.{NS} .coast{{stroke-width:1.9}}.{NS} .tr{{stroke-width:1.5}}.{NS} .vl,.{NS} .wl,.{NS} .wa,.{NS} .sr{{stroke-width:2}}.{NS} .vg{{stroke-width:1.4}}.{NS} .kr,.{NS} .sc{{stroke-width:2.2}}.{NS} .cn,.{NS} .pl{{stroke-width:1.7}}.{NS} .pn{{stroke-width:2.2}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = scene("wide") + scene("narrow")
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">'] + body + ["</g></svg>"])


def check_layout(name, sizes, width, height):
    """Katmanlar ve yazılar çerçeveye sığar, birbirine değmez (en uzun yazım: İngilizce ya da Türkçe)."""
    g = Proj(name)
    wide = lambda pair, size: max(len(s) for s in pair) * CH * size       # noqa: E731
    assert g.ox > 0 and g.ox + g.sw < width and g.tops[0] > 0
    assert all(a + g.sh + 8 < b for a, b in zip(g.tops, g.tops[1:]))            # katmanlar üst üste binmez
    mid = [t + g.sh / 2 for t in g.tops]
    xr = g.ox + g.sc * PW + g.tri / 2
    s = g.lay["sun"]
    if name == "wide":
        assert g.tops[2] + g.sh + 10 < height
        for pair in LABELS:                          # ad, sol üstteki boş üçgende: eğik kenara değmez, çerçeveden taşmaz
            right = g.ox + g.tri - 37
            assert right + 6 < g.edge_x(17 + sizes["lb"] * 0.3) and right - wide(pair, sizes["lb"]) > 8, (name, pair)
            assert 17 - sizes["lb"] * 0.8 > 0
        # güneşin durduğu yer adın altında, üçgenin içinde
        assert s["park"][1] - s["ray"] > 17 + sizes["lb"] * 0.3 + 3
        assert g.ox + s["park"][0] + s["ray"] + 6 < g.edge_x(s["park"][1] + s["ray"])
        # sağ sütun: üç yazı aynı hizada; çerçeveye sığar (sağ alt köşe de boş kalır), oklar yazılara değmez
        xt = g.ox + g.sw + 32
        assert xt + max(wide(q, sizes["ob"]) for q in (OUT_C, OUT_V, OUT_F)) < width - 34, (name, sizes)
        y_tk, y_gv = (mid[0] + mid[1]) / 2, mid[2]
        ym = (y_tk + y_gv) / 2
        assert y_tk + 1.75 * sizes["sub"] + 6 < y_tk + ARROW[0] < ym - ARROW[1] - 20        # UTCI'nin altı, okun boyu
        assert ym - ARROW[1] + 8 < ym - 0.4 * sizes["ob"] and ym + 0.6 * sizes["ob"] + 6 < ym + ARROW[2]
        assert ym + ARROW[2] + 20 < y_gv - ARROW[1] and y_gv - ARROW[1] + 8 < y_gv - 0.4 * sizes["ob"]
    else:
        for pair in LABELS:                          # ad, katmanın üstündeki aralıkta
            assert g.lay["gap"] >= sizes["lb"] + 9 and g.lay["top"] >= sizes["lb"] + 9
            assert g.ox + wide(pair, sizes["lb"]) < g.lay["bracket"] - 16 - wide(OUT_C, sizes["ob"]) - 20, (name, pair)
        assert g.ox + s["park"][0] + s["ray"] + 6 < g.edge_x(s["park"][1] + s["ray"])
        assert g.ox + g.sw + 10 < g.lay["bracket"] < width - 8
        yt = g.tops[2] + g.sh + g.lay["row"]
        assert yt + sizes["ob"] * 0.5 + 6 < height and g.ox + 28 + wide(OUT_V, sizes["ob"]) < width - 60     # sağ alt köşe boş
        assert yt - sizes["ob"] * 0.5 > g.tops[2] + g.sh + 6
    # güneş yolu çerçevenin içinde kalır
    for _, dx, dy in sun_track(g):
        x, y = g.ox + s["park"][0] + dx, g.tops[1] + s["park"][1] + dy
        assert s["ray"] < x < width - s["ray"] and y > s["ray"], (name, x, y)


def check():
    # ağaçlar: sayfadaki aralığın içinde, dikilebilir alanda, pencerenin içinde, taçları birbirine değmeden
    assert TREES_MIN <= N_TREES <= TREES_MAX and len(TREES) == len(set(TREES)) == N_TREES
    assert all(HD.plantable(HD.TREES[i]["p"]) for i in TREES)
    for i in TREES:
        x, y = HD.TREES[i]["p"]
        r = radius(i) * (SD_LEN + SD_R + 0.2)        # gölge de pencerede kalır
        assert PX0 + r < x < PX1 - r and PY0 + r < y < PY1 - r, i
    assert all(gap(i, j) > radius(i) + radius(j) + 1 for i in TREES for j in TREES if i < j)
    # tarihi yapılar ve noktalar pencerenin içinde
    for poly in GEO["historic"]:
        assert all(PX0 + 4 < x < PX1 - 4 and PY0 + 4 < y < PY1 - 4 for x, y in poly)
    assert all(PX0 + 8 < q[0] < PX1 - 8 and PY0 + 8 < q[1] < PY1 - 8 for q in list(HD.METRO) + list(HD.KEYS))
    # görüş hatları: açık denenler gerçekten açık, kalanlar gerçekten bir ağaca çarpıyor
    for (m, k), hit in CUT.items():
        a, b = HD.METRO[m], HD.KEYS[k]
        clear = min(HD.seg_dist(HD.TREES[i]["p"], a, b) - radius(i) for i in TREES)
        if (m, k) in OPEN:
            assert hit is None and clear > CLEAR, (m, k, clear)
        else:
            assert hit is not None and 0.03 < hit[0] < 0.97, (m, k, clear)
    assert OPEN <= set(LINES)
    n_open = len(OPEN)
    assert 5 <= n_open <= len(LINES) - 5              # ikisi de görünür: açık kalan ve kesilen
    # gölge: güneş doğudayken batıya, öğlen kuzeye, sonda (güneş batıda) doğuya ve biraz kuzeye düşer; öğlen en kısadır
    (a0, l0), (a1, l1), (a2, l2) = SD_KEYS
    assert math.cos(math.radians(a0)) < -0.99 and math.sin(math.radians(a1)) < -0.99
    assert math.cos(math.radians(a2)) > 0.5 and math.sin(math.radians(a2)) < 0 and l1 < l2 < l0 <= 1
    for name in LAY:                                  # güneş doğuda başlar, batıda durur
        s = LAY[name]["sun"]
        assert s["start"][0] > s["park"][0] + 300
    # rüzgâr: çizgilerin hepsi aynı yönde ve pencerenin içinde
    assert len(WIND) >= 5
    for a, b in WIND:
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        assert abs((b[0] - a[0]) / ln - WIND_DIR[0]) < 1e-6 and abs((b[1] - a[1]) / ln - WIND_DIR[1]) < 1e-6
    # zaman: her adım bir öncekinden sonra; son kare okunacak kadar durur; sıfırlama görünmezken
    last_line = T_LN0 + (len(LINES) - 1) * LN_STEP + LN_DUR
    assert last_line <= T_OUT_V and T_OUT_V + 0.6 <= T_SUN_IN and T_SUN_IN + DROP <= T_SUN0 - 0.3
    assert T_SUN1 + 0.4 <= T_WIND_IN and T_WIND_IN + DROP <= T_WIND0
    assert T_WIND0 + len(WIND) * WIND_STEP + 0.4 <= T_OUT_C and T_OUT_C + 0.85 <= T_PIN
    assert T_PIN + 0.8 <= T_FIN and T_FIN + 0.9 + 2.5 <= T_DIP0
    assert PIN in TREES and any(hit and hit[1] == PIN for hit in CUT.values())      # işaretlenen ağaç gerçekten bir hattı keser
    assert T_DIP1 <= T_RESET <= T_UP0 and T_UP1 < T and 12 <= T <= 18
    # yerleşim: geniş sürüm üç yazı boyunda, dar sürüm telefon çerçevesinde
    for sizes in (LAY["wide"]["fs"], MID, LOW):
        check_layout("wide", sizes, W, H)
    check_layout("narrow", LAY["narrow"]["fs"], W / 2, H_M / 2)
    # ara genişliklerde yazı 11 px'in altına düşmez (çerçeve: 1101 px'te 936, 901'de 766, 769'da 654 px)
    for sizes, frame in ((LAY["wide"]["fs"], 936), (MID, 766), (LOW, 654)):
        assert min(sizes.values()) * frame / W >= 11, (sizes, frame)
    px = kit.phone_frame(W, H_M)
    cut = sorted(ln for ln, hit in CUT.items() if hit)
    print(f"ağaç {len(TREES)} (aralık {TREES_MIN} – {TREES_MAX}); hat {len(LINES)}: açık {n_open}, kesilen {len(cut)}; "
          f"rüzgâr çizgisi {len(WIND)}; telefon çerçevesi {px:.0f} px, en küçük yazı "
          f"{kit.phone_px(min(LAY['narrow']['fs'].values()), W, 2):.1f} px")


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "uskudar-layers.svg"), build())
