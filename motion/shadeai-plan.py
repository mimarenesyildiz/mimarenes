# -*- coding: utf-8 -*-
"""ShadeAI sayfa içi animasyonu: cephe mi, oturan mı?

Sayfadaki karşılaştırma kartlarının (tek ışık ölçerli cephe sistemleri: "cepheyi
korur"; ShadeAI: "çalışanın noktasını korur") planda hareketli hali. Aynı üç ofis
ve aynı güneş yan yana iki kez oynar; soru tektir: hangi pencerenin perdesi iner?

  tek ışık ölçer   cepheye bakan ölçer güneşi görür, altı perdenin altısı da iner;
                   güneş yürür, hiçbir şey değişmez
  ShadeAI          güneş bir oturma yerine varınca o masa vurgu rengine döner ve
                   o yerden güneşe çizgi çekilir ("oturulan noktadan güneşe çizgi");
                   yalnızca çizginin geçtiği pencerenin perdesi iner, güneş o
                   pencerede kesilir; öbür pencereler açık kalır

Başlık animasyonu aynı kararı kesitte gösterir (perde ne kadar iner); bu çizim
planda gösterir (hangi perde iner). İkisi aynı ofisi kullanır: göz, perde ve masa
ölçüleri `shadeai-header.py` üretecinden okunur.

Ölçülerin ve kabullerin kaynağı:
  - Plan şematiktir, binanın planı değildir. 1 m = 45 birim; oda 3,60 m, bölme
    0,10 m, pencere 1,20 m, pencere arası dolu duvar 0,40 m genel ofis ölçüleridir.
    Oda aşağı doğru sürer, koridor duvarı çizilmez.
  - Plan, oturan gözün hizasından (1,20 m) kesilmiştir. İçerideki leke döşemedeki
    güneş lekesi değil, güneşin o hizada ulaştığı bölgedir: bu bölgedeki bir göz
    güneşi camdan görür. Lekenin derinliği başlıktaki kesitten gelir (perde
    kasasının alt köşesini sıyıran ışın), yanları pencere boşluğunun köşelerinden.
  - Güneşin yönü ve yüksekliği gerçek bir yoldan alınır: 41° enlem, güneye bakan
    cephe, güneş sapması -10° (şubat ortası, ekim sonu). Yalnız yön ve profil açısı
    kullanılır; güneşin hızı ölçekli değildir, saat yazılmaz.
  - Cam kenarındaki iki masa başlıktaki masadır (göz perdeden 1,35 m). Derindeki
    dört oturma yerine güneş hiç ulaşmaz: sayfadaki oturma planlarında da cepheye
    yakın sıralar "perde gereken yer", derindekiler "öteki oturma yerleri".
  - Tek ışık ölçerli sistemin "güneş cepheye vurunca bütün perdeler iner" diye
    çizilmesi, karttaki "cepheyi korur" ifadesinin okumasıdır.
  - Pencerenin iki hali ayrı çizilir. Açık: boşluktan içeri leke girer, toplu perde
    (kesit düzleminin üstünde) ince kesik çizgidir. Kapalı: boşluğu kalın dolu bir
    şerit kapatır, dışarıdan gelen ışık o şeritte biter, içeride leke kalmaz.
  - İnik ShadeAI perdesinin arkası lekesiz çizilir: perde, oturanın gözüne giden
    güneşi keser. Perdenin altından giren güneş göz hizasında oturanın önünde biter
    (aşağıda denetlenir); o parça kesitte (başlık) görülür, planda çizilmez. Perdenin
    ne kadar indiği de bu çizimin konusu değildir.
  - Sayı yoktur.

Dar ekranda iki plan alt alta gelir (çerçeve 440 px'in altında kalır): karşılaştırma
iki planı birlikte görmeyi ister.

Kullanım:  python motion/shadeai-plan.py     -> motion/shadeai-plan.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                           # noqa: E402
from kit import f, pc, seg, draw_path, text, dyn     # noqa: E402

hdr = kit.sibling("shadeai-header.py")               # kesitteki ofis: ölçüler ortak
kit.seed(5417)
NS = "msp"

# ------------------------------------------------------------------ kesitten gelen ölçüler (m)
HM = hdr.M
SEAT = (hdr.X_BLIND - hdr.EYE[0]) / HM               # göz, perde düzleminden 1,35 m
RISE = (hdr.EYE[1] - hdr.Y_CASS) / HM                # gözden perde kasasının altına 1,45 m
CASS = hdr.CASS_W / 2 / HM                           # kasanın odaya taşan yarısı
REVEAL = (hdr.X_HEAD - hdr.X_BLIND) / HM             # perde düzleminden cephenin dış yüzüne 0,20 m
GLASS = (hdr.X_GLASS - hdr.X_BLIND) / HM             # cam, perdenin 0,10 m dışında
DESK_Y = ((hdr.X_BLIND - hdr.DESK[1]) / HM, (hdr.X_BLIND - hdr.DESK[0]) / HM)   # masa: perdeden uzaklık
HEAD_BACK = 8.5 * hdr.K / HM                         # baş merkezi gözün bu kadar gerisinde
HEAD_R = 9.5 * hdr.K / HM
CHAIR = (9 * hdr.K / HM, 26 * hdr.K / HM)            # oturak: gözün önünde ve arkasında
MARGIN = hdr.MARGIN / HM                             # perde, çizgiyi kestiği yerin bu kadar altına iner

# ------------------------------------------------------------------ plan (panel içi koordinat)
W, H = 1200, 358
PX = (40.0, 640.0)             # panellerin sol kenarı
MOB_PX = 34.0                  # dar ekranda (2 kat büyür, paneller alt alta) panelin sol kenarı
PANEL_W = 520.0
M = 45.0                       # 1 metre
X0 = 8.0                       # ilk bölme duvarının sol yüzü
N = 3                          # oda sayısı
ROOM, PART = 3.60, 0.10        # oda genişliği, bölme duvarı
WINS = ((0.40, 1.60), (2.00, 3.20))                  # bir odadaki pencereler (oda içi m)
WIN_W = WINS[0][1] - WINS[0][0]
DESK_W = 1.40
CHAIR_W = 0.46
Y_OUT = 134.0                  # cephenin dış yüzü
Y_IN = Y_OUT + REVEAL * M      # perde düzlemi (cephenin iç yüzü)
Y_GLASS = Y_IN - GLASS * M
Y_BL = Y_IN + 2.0              # perde çizgisi
BL_W = (6.0, 7.5)              # inik perdenin şeridi: geniş ve dar ekrandaki kalınlığı
SHOWN = 4.25                   # planda görünen oda derinliği (m)
Y_BOT = Y_IN + SHOWN * M
ROOM_U, PART_U = ROOM * M, PART * M
X_END = X0 + N * ROOM_U + (N + 1) * PART_U
XC = (X0 + X_END) / 2
DEEP = SEAT + 2.25             # derindeki oturma yerlerinin gözü
WSEATS = {"C": (2, 2.85, 1), "A": (0, 0.75, 0)}      # cam kenarı: oda, x (m), güneşin geldiği pencere
DSEATS = ((0, 2.75), (1, 0.95), (1, 2.65), (2, 0.85))
L0, E0 = 100.0, 110.0          # leke ve dış ışın demetinin ölçeklenmeden önceki boyu


def rx(room, xm):
    return X0 + PART_U + room * (ROOM_U + PART_U) + xm * M


def ry(depth):
    return Y_IN + depth * M


def windows():
    """(oda, pencere sırası, sol, sağ) panel koordinatında."""
    return [(i, j, rx(i, a), rx(i, b)) for i in range(N) for j, (a, b) in enumerate(WINS)]


# ------------------------------------------------------------------ güneş
LAT, DECL = 41.0, -10.0
A_START, A_END = -38.0, 9.0    # güneşin cephe normalinden sapması (derece; eksi: solda)


def sun_table():
    """Gün içinde (yön, tan profil açısı) çiftleri: güneye bakan cephe için."""
    la, de = math.radians(LAT), math.radians(DECL)
    out = []
    for i in range(-280, 281):
        h = math.radians(i * 0.25)
        alt = math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(h))
        az = math.asin(math.cos(de) * math.sin(h) / math.cos(alt))
        out.append((math.degrees(az), math.tan(alt) / math.cos(az)))
    return out


SUN = sun_table()


def tan_profile(a):
    for (a0, p0), (a1, p1) in zip(SUN, SUN[1:]):
        if a0 <= a <= a1:
            return p0 + (p1 - p0) * (a - a0) / (a1 - a0)
    raise ValueError(a)


def reach(a):
    """Güneşin göz hizasında odaya girdiği derinlik (perde düzleminden, m)."""
    return RISE / tan_profile(a) - CASS


def aperture(a, w0, w1):
    """Pencere boşluğundan geçen ışığın perde düzlemindeki aralığı: duvar kalınlığı bir yanı gölgeler."""
    t = math.tan(math.radians(abs(a))) * REVEAL
    return (w0 + t, w1) if a < 0 else (w0, w1 - t)


def cross_x(sx, a, depth=SEAT):
    """Oturma yerinden güneşe çizginin perde düzlemini kestiği x (oda içi m)."""
    return sx + depth * math.tan(math.radians(a))


def lit(sx, a, win, depth=SEAT):
    lo, hi = aperture(a, *win)
    return lo <= cross_x(sx, a, depth) <= hi and depth <= reach(a)


def entry(sx, win):
    """Çizginin camdan geçmeye başladığı yön."""
    lo, hi = A_START, A_END
    assert not lit(sx, lo, win) and lit(sx, hi, win)
    for _ in range(50):
        mid = (lo + hi) / 2
        if lit(sx, mid, win):
            hi = mid
        else:
            lo = mid
    return hi


def under_hem(a):
    """İnik ShadeAI perdesinin altından giren güneşin göz hizasında vardığı derinlik (m): çizilmez, denetlenir."""
    return SEAT - MARGIN / tan_profile(a)


# güneş simgesi: plandaki yönü gösterir, cephenin önünde yatık bir yay üstünde yürür
SUN_R = 8.0
SUN_EXT = SUN_R + 7.0          # simgenin, ışın çizgileriyle birlikte yarıçapı
SUN_G = 200.0                  # yay, yön çizgisinin plandaki dayanağından bu kadar yukarıda
SUN_Y, SUN_SAG = 84.0, 8.0
PATH_PAD = 25.0                # noktalı yol, simgenin yürüdüğü aralığın iki yanına bu kadar taşar


def sun_x(a):
    return XC + SUN_G * math.tan(math.radians(a))


SUN_X = (sun_x(A_START), sun_x(A_END))               # simgenin yürüdüğü aralık
PATH_X = (SUN_X[0] - PATH_PAD, SUN_X[1] + PATH_PAD)  # noktalı yolun çizildiği aralık


def sun_y(x):
    u = (x - (SUN_X[0] + SUN_X[1]) / 2) / ((SUN_X[1] - SUN_X[0]) / 2)
    return SUN_Y + SUN_SAG * u * u


def sun_xy(a):
    x = sun_x(a)
    return x, sun_y(x)


# tek ışık ölçer: cephenin dış yüzünde yarım kubbe, üstünde iki algı yayı
DOME_R = 6.0
ARCS = (10.5, 15.0)

# yazılar: başlık ve alt başlığın taban çizgisi; alt başlığın alt ucu (ç, ş kuyrukları)
TT_Y, SUB_Y = 28.0, 52.0
SUB_BOTTOM = SUB_Y + 5.0
FONT = {"tt": (16.5, 22, 21), "sb": (14.5, 20.5, 19.5)}       # yazı boyu: geniş, orta, dar ekran
TITLES = {"man": (("tek ışık ölçer", "single photosensor"), ("cepheyi korur", "protects the façade")),
          "sys": (("ShadeAI", None), ("çalışanın noktasını korur", "protects the person's position"))}


# ------------------------------------------------------------------ zamanlama (sn)
T = 13.8
D0 = 2.4
EASE = "cubic-bezier(.45,0,.2,1)"
T_SUN = 0.5                    # güneş belirir
T_BEAM = 0.9                   # ışık içeri girer
T_SENSE = 1.6                  # ölçer güneşi görür
T_DOWN = 1.9                   # tek ölçer: bütün perdeler iner
T_MOVE0, T_MOVE1 = 3.0, 9.4    # güneş yürür
# ShadeAI, güneş bir oturma yerine vardıktan sonra: çizgi uzar, perde iner, leke o pencerede kesilir
HIT_LINE, HIT_DOWN, HIT_CUT = 0.05, 0.4, 0.45
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 12.4, 12.8, 12.9, 13.2, 13.6
STEPS = 24

MV = kit.Moves(NS, T, T_RESET)
p = MV.p
R0, R1 = p(T_RESET - 0.01), p(T_RESET)


def smooth(u):
    return u * u * (3 - 2 * u)


def a_of(t):
    u = min(max((t - T_MOVE0) / (T_MOVE1 - T_MOVE0), 0.0), 1.0)
    return A_START + (A_END - A_START) * smooth(u)


def t_of(a):
    lo, hi = T_MOVE0, T_MOVE1
    for _ in range(50):
        mid = (lo + hi) / 2
        if a_of(mid) < a:
            lo = mid
        else:
            hi = mid
    return hi


SAMPLES = [T_MOVE0 + (T_MOVE1 - T_MOVE0) * k / STEPS for k in range(STEPS + 1)]
# ShadeAI'de inen perdeler: (oda, pencere) -> (oturma yeri, çizginin camdan geçmeye başladığı an)
HITS = {}
for _name, (_room, _sx, _j) in WSEATS.items():
    HITS[(_room, _j)] = (_name, t_of(entry(_sx, WINS[_j])))


# ------------------------------------------------------------------ parçalar
def poly(pts, r=0.4):
    return "M" + "L".join(f"{f(kit.jit(x, r))} {f(kit.jit(y, r))}" for x, y in pts) + "Z"


def box(x0, y0, x1, y1, r=0.4):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r)


def d_(v):
    return f"--d:{pc(v)}s"


def structure(dl):
    """Kesilen yapı: cephe duvarı (pencere boşluklarıyla), bölme duvarları, cam."""
    cuts = [X0] + [v for (_, _, a, b) in windows() for v in (a, b)] + [X_END]
    solid = "".join(box(cuts[k], Y_OUT, cuts[k + 1], Y_IN) for k in range(0, len(cuts), 2))
    for i in range(N + 1):
        x = X0 + i * (ROOM_U + PART_U)
        solid += box(x, Y_IN - 1, x + PART_U, Y_BOT, 0.3)
    glass = ""
    for (_, _, a, b) in windows():
        glass += seg(a, Y_GLASS - 1.1, b, Y_GLASS - 1.1, 0.2, 0, 0.2) + seg(a, Y_GLASS + 1.1, b, Y_GLASS + 1.1, 0.2, 0, 0.2)
    return [f'<path class="solid fade" d="{solid}" style="{d_(dl + .1)}"/>', draw_path("gls", glass, dl + 0.5, 0.8)]


def seats():
    """(oda, x, göz derinliği, ad) : önce cam kenarındakiler."""
    out = [(room, sx, SEAT, name) for name, (room, sx, _) in WSEATS.items()]
    return out + [(room, sx, DEEP, None) for room, sx in DSEATS]


def desk_box(room, sx, depth):
    """Masanın oda içindeki yeri (m): x0, y0, x1, y1."""
    return sx - DESK_W / 2, depth - SEAT + DESK_Y[0], sx + DESK_W / 2, depth - SEAT + DESK_Y[1]


def furniture(dl):
    fur, heads, eyes = "", "", ""
    for room, sx, depth, _ in seats():
        x0, y0, x1, y1 = desk_box(room, sx, depth)
        fur += kit.rect_sk(rx(room, x0), ry(y0), (x1 - x0) * M, (y1 - y0) * M, 0.3, 1.4)
        fur += kit.rect_sk(rx(room, sx - CHAIR_W / 2), ry(depth - CHAIR[0]), CHAIR_W * M, (CHAIR[0] + CHAIR[1]) * M, 0.3, 1.0)
        yb = ry(depth + CHAIR[1] + 0.03)
        fur += seg(rx(room, sx - 0.2), yb, rx(room, sx + 0.2), yb, 0.2, 0, 0.3)
        heads += kit.circ(rx(room, sx), ry(depth + HEAD_BACK), round(HEAD_R * M, 1))
        eyes += f'<circle class="eye0" cx="{f(rx(room, sx))}" cy="{f(ry(depth))}" r="2"/>'
    return [f'<g class="fade" style="{d_(dl + .9)}"><path class="fur" d="{fur}"/><path class="head" d="{heads}"/>{eyes}</g>']


def beams(kind):
    """Dışarıdan gelen ışın demetleri ve içerideki lekeler: hepsi güneşle birlikte yatar.

    Perdesi inen pencerenin lekesi söner: ışık o pencerede, perdenin şeridinde biter.
    """
    wu = WIN_W * M
    outs, ins = "", [""] * N
    for (i, j, a, _) in windows():
        outs += (f'<g transform="translate({f(a)} {f(Y_IN)})"><g class="bm">'
                 f'<rect fill="url(#{NS}-bg)" x="0" y="{f(-E0)}" width="{f(wu)}" height="{f(E0)}"/></g></g>')
        cell = f'<g transform="translate({f(a)} {f(Y_IN)})"><g class="bm">{kit.wash(0, 0, wu, L0)}</g></g>'
        if kind == "sys" and (i, j) in HITS:
            cell = f'<g class="{MV.cls("hide", HITS[(i, j)][1] + HIT_CUT, 0.4)}">{cell}</g>'
        ins[i] += cell
    inside = "".join(f'<g clip-path="url(#{NS}-r{i})">{ins[i]}</g>' for i in range(N))
    if kind == "man":
        inside = f'<g class="{MV.cls("hide", T_DOWN + 0.1, 0.3)}">{inside}</g>'
    return [dyn(f'<g class="{MV.cls("show", T_BEAM, 0.5)}"><g clip-path="url(#{NS}-sky)">{outs}</g>{inside}</g>')]


def hatch():
    """Tek ölçer: perdeleri kapanan odalar (başlıktaki manuel perdeli oda gibi taranır)."""
    o = ""
    height = Y_BOT - Y_IN
    for i in range(N):
        x0, x1 = rx(i, 0), rx(i, ROOM)
        lines, x = "", x0 - height + 7
        while x < x1:
            lines += seg(x + height, Y_IN, x, Y_BOT, 0.3, 0, 0.5)
            x += 13.0
        o += (f'<g clip-path="url(#{NS}-r{i})"><rect class="veil" x="{f(x0)}" y="{f(Y_IN)}" width="{f(x1 - x0)}" height="{f(height)}"/>'
              f'<path class="hat" d="{lines}"/></g>')
    return [dyn(f'<g class="{MV.cls("show", T_DOWN + 0.3, 0.6)}">{o}</g>')]


def reached():
    """ShadeAI: güneşin vardığı masa vurgu rengine döner (neden); perde ondan sonra iner (sonuç)."""
    o = []
    for name, (room, sx, j) in WSEATS.items():
        t = HITS[(room, j)][1]
        x0, y0, x1, y1 = desk_box(room, sx, SEAT)
        x, y, w, h = rx(room, x0), ry(y0), (x1 - x0) * M, (y1 - y0) * M
        o.append(f'<g class="{MV.cls("show", t, 0.3)}">{kit.wash(x, y, w, h)}'
                 f'<path class="dsk" d="{kit.rect_sk(x, y, w, h, 0.3, 1.4)}"/></g>')
    return [dyn(*o)]


def blinds(kind, dl):
    """Her pencerede bir perde: toplu olan ince kesik çizgi, inen boşluğu kapatan kalın dolu şerit."""
    up = "".join(f"M{f(a + 2)} {f(Y_BL)}H{f(b - 2)}" for (_, _, a, b) in windows())
    o = [f'<path class="blu fade" d="{up}" style="{d_(dl + 1.2)}"/>']
    down = []
    for (i, j, a, b) in windows():
        if kind == "man":
            t = T_DOWN + abs((a + b) / 2 - XC) / 250 * 0.25         # ölçerden dışarı doğru sırayla
        elif (i, j) in HITS:
            t = HITS[(i, j)][1] + HIT_DOWN                          # çizgi pencereye vardıktan sonra
        else:
            continue
        down.append(f'<path class="bld {MV.cls("show", t, 0.25)}" d="M{f(a)} {f(Y_BL)}H{f(b)}"/>')
    o.append(dyn(*down))
    return o


def sight_lines():
    """ShadeAI: güneşin vardığı oturma yerinden güneşe çizgi; yön güneşle birlikte döner."""
    o = []
    for name, (room, sx, _j) in WSEATS.items():
        t = HITS[(room, _j)][1]
        x, y = rx(room, sx), ry(SEAT)
        ticks = ""
        for a in (-44, -23, 23, 44):
            ca, sa = math.sin(math.radians(a)), -math.cos(math.radians(a))
            ticks += f"M{f(5.5 * ca)} {f(5.5 * sa)}L{f(11.5 * ca)} {f(11.5 * sa)}"
        o.append(f'<g clip-path="url(#{NS}-ln)"><g transform="translate({f(x)} {f(y)})"><g class="ln">'
                 f'<path class="glr glr-{name}" d="{ticks}"/>'
                 f'<path class="sight {MV.cls("grow", t + HIT_LINE, 0.35)}" d="M0 -3V-150"/></g></g></g>')
        o.append(f'<circle class="eye {MV.cls("pop", t, 0.3)}" cx="{f(x)}" cy="{f(y)}" r="2.8"/>')
    return [dyn(*o)]


def sun(dl):
    xs = [PATH_X[0] + (PATH_X[1] - PATH_X[0]) * k / 20 for k in range(21)]
    path = "M" + "L".join(f"{f(x)} {f(sun_y(x))}" for x in xs)
    ticks = ""
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        ticks += f"M{f((SUN_R + 3) * math.cos(a))} {f((SUN_R + 3) * math.sin(a))}L{f(SUN_EXT * math.cos(a))} {f(SUN_EXT * math.sin(a))}"
    icon = (f'<g class="sunp"><g class="{MV.cls("pop", T_SUN, 0.4)}">{kit.wash_round(-1.8, -1.4, SUN_R + 4)}'
            f'<circle class="sun" cx="0" cy="0" r="{f(SUN_R)}"/><path class="sunr" d="{ticks}"/></g></g>')
    return [f'<path class="pth fade" d="{path}" style="{d_(dl + 1.4)}"/>', dyn(icon)]


def sensor(dl):
    """Tek ışık ölçer: cephenin dış yüzünde, orta odanın iki penceresi arasındaki dolu duvarda."""
    dome = f"M{f(XC - DOME_R)} {f(Y_OUT)}A{f(DOME_R)} {f(DOME_R)} 0 0 1 {f(XC + DOME_R)} {f(Y_OUT)}Z"
    arcs = []
    for k, r in enumerate(ARCS):
        dx, dy = r * math.sin(math.radians(52)), r * math.cos(math.radians(52))
        arcs.append(f'<path class="sns {MV.cls("show", T_SENSE + 0.15 * k, 0.25)}" '
                    f'd="M{f(XC - dx)} {f(Y_OUT - dy)}A{f(r)} {f(r)} 0 0 1 {f(XC + dx)} {f(Y_OUT - dy)}"/>')
    return [f'<path class="solid pop" d="{dome}" style="{d_(dl + 1.3)}"/>', dyn(*arcs)]


def titles(kind, dl):
    tt, sb = TITLES[kind]
    return [text(X0, TT_Y, tt[0], "tt fade", tt[1], f' style="{d_(dl + .2)}"'),
            text(X0, SUB_Y, sb[0], "sb fade", sb[1], f' style="{d_(dl + .35)}"')]


def panel(kind, cls, dl):
    body = beams(kind)
    if kind == "man":
        body += hatch()
    body += furniture(dl)
    if kind == "sys":
        body += reached()
    body += structure(dl) + blinds(kind, dl)
    if kind == "sys":
        body += sight_lines()
    body += sun(dl)
    if kind == "man":
        body += sensor(dl)
    body += titles(kind, dl)
    return [f'<g class="{cls} {kind}">'] + body + ["</g>"]


# ------------------------------------------------------------------ stil
def kf(name, *rows):
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def bm_tf(a):
    """Pencere genişliğinde birim dikdörtgeni o andaki ışık demetine çevirir."""
    t = math.tan(math.radians(abs(a))) * REVEAL
    dx = t * M if a < 0 else 0.0
    return f"translateX({pc(dx)}px) skewX({pc(-a)}deg) scale({pc((WIN_W - t) / WIN_W)},{pc(reach(a) * M / L0)})"


def sun_tf(a):
    x, y = sun_xy(a)
    return f"translate({pc(x)}px,{pc(y)}px)"


def sweep(name, fmt):
    """Güneş yürürken her adımda yeniden hesaplanan dönüşüm."""
    rows = [f"0%,{p(SAMPLES[0])}%{{transform:{fmt(A_START)}}}"]
    rows += [f"{p(t)}%{{transform:{fmt(a_of(t))}}}" for t in SAMPLES[1:-1]]
    rows += [f"{p(SAMPLES[-1])}%,{R0}%{{transform:{fmt(A_END)}}}", f"{R1}%,100%{{transform:{fmt(A_START)}}}"]
    return kf(name, *rows)


def keyframes():
    out = [sweep("bm", bm_tf), sweep("ln", lambda a: f"rotate({pc(a)}deg)"), sweep("sun", sun_tf)]
    for name, t in HITS.values():
        # göz kamaşması: güneş vardığı an yanar, perde inince söner
        out.append(kf(f"glr-{name}", f"0%,{p(t - 0.2)}%{{opacity:0}}", f"{p(t)}%,{p(t + HIT_DOWN)}%{{opacity:1}}",
                      f"{p(t + HIT_DOWN + 0.25)}%,100%{{opacity:0}}"))
    out.append(kf("dip", f"0%,{p(T_DIP0)}%{{opacity:1}}", f"{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}", f"{p(T_UP1)}%,100%{{opacity:1}}"))
    return "\n".join(out)


def fonts(i):
    return "".join(f".{NS} .{c}{{font-size:{pc(v[i])}px}}" for c, v in FONT.items())


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    glr = "".join(f".{NS} .glr-{name}{{animation:{NS}-glr-{name} {loop}}}" for name, _ in HITS.values())
    phone = kit.phone_fonts(NS, {c: v[2] for c, v in FONT.items()}, W, 2)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{T}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({pc(PX[0])}px,0)}}
.{NS} .p2{{transform:translate({pc(PX[1])}px,0)}}
.{NS} .gls{{fill:none;stroke:var(--ink);stroke-width:.9;stroke-linecap:round}}
.{NS} .head{{fill:var(--paper);stroke:var(--ink);stroke-width:1.5}}
.{NS} .eye0{{fill:var(--ink3)}}
.{NS} .eye{{fill:var(--hot)}}
.{NS} .dsk{{fill:none;stroke:var(--hot);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.{NS} .g0{{stop-color:var(--hot);stop-opacity:0}}
.{NS} .g1{{stop-color:var(--hot);stop-opacity:.2}}
.{NS} .bm{{transform:{bm_tf(A_END)};animation:{NS}-bm {loop}}}
.{NS} .veil{{fill:var(--ink);fill-opacity:.05}}
.{NS} .hat{{fill:none;stroke:var(--ink3);stroke-width:1;stroke-linecap:round;opacity:.5}}
.{NS} .blu{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:3 3.5}}
.{NS} .bld{{fill:none;stroke-width:{pc(BL_W[0])}}}
.{NS} .man .bld{{stroke:var(--ink2)}}
.{NS} .sys .bld{{stroke:var(--hot)}}
.{NS} .ln{{transform:rotate({pc(A_END)}deg);animation:{NS}-ln {loop}}}
.{NS} .sight{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-dasharray:4 4.5;stroke-linecap:round}}
.{NS} .glr{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round;opacity:0}}
.{NS} .pth{{fill:none;stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:1.5 6;stroke-linecap:round}}
.{NS} .sunp{{transform:{sun_tf(A_END)};animation:{NS}-sun {loop}}}
.{NS} .sun{{fill:var(--paper);stroke:var(--hot);stroke-width:2}}
.{NS} .sunr{{fill:none;stroke:var(--hot);stroke-width:1.5;stroke-linecap:round}}
.{NS} .sns{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linecap:round}}
{fonts(0)}
.{NS} .tt{{font-weight:600;fill:var(--ink2)}}
.{NS} .sys .tt{{fill:var(--hot)}}
.{NS} .sb{{fill:var(--ink3)}}
{glr}
{MV.base_css()}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{keyframes()}
{MV.css()}
[data-theme="dark"] .{NS} .top{{fill-opacity:.36}}
@media (min-width:769px) and (max-width:1100px){{{fonts(1)}}}
@media (max-width:768px){{.{NS} .root{{transform:scale(2)}}.{NS} .p1{{transform:translate({pc(MOB_PX)}px,0)}}.{NS} .p2{{transform:translate({pc(MOB_PX)}px,0)}}@keyframes {NS}-sq0{{0%,48.5%{{opacity:1}}50%,98.5%{{opacity:0}}100%{{opacity:1}}}}@keyframes {NS}-sq1{{0%,48.5%{{opacity:0}}50%,98.5%{{opacity:1}}100%{{opacity:0}}}}.{NS} .p1{{opacity:0;animation:{NS}-sq0 calc(var(--T)*2) linear var(--d0) infinite backwards}}.{NS} .p2{{animation:{NS}-sq1 calc(var(--T)*2) linear var(--d0) infinite backwards}}{kit.base_css_mobile(NS)}.{NS} .gls{{stroke-width:1.2}}.{NS} .head{{stroke-width:1.9}}.{NS} .dsk{{stroke-width:2.3}}.{NS} .hat{{stroke-width:1.3}}.{NS} .blu{{stroke-width:1.5}}.{NS} .bld{{stroke-width:{pc(BL_W[1])}}}.{NS} .sight,.{NS} .glr,.{NS} .sunr{{stroke-width:1.9}}.{NS} .pth{{stroke-width:1.5}}.{NS} .sun{{stroke-width:2.4}}.{NS} .sns{{stroke-width:1.8}}{phone}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = panel("man", "p1", 0.0) + panel("sys", "p2", 0.3)
    rooms = "".join(f'<clipPath id="{NS}-r{i}"><rect x="{f(rx(i, 0))}" y="{f(Y_IN)}" width="{f(ROOM_U)}" height="{f(Y_BOT - Y_IN)}"/></clipPath>'
                    for i in range(N))
    defs = (f'<defs>{rooms}'
            f'<clipPath id="{NS}-sky"><rect x="-40" y="{f(Y_SKY)}" width="{f(PANEL_W + 80)}" height="{f(Y_IN - Y_SKY)}"/></clipPath>'
            f'<clipPath id="{NS}-ln"><rect x="-40" y="{f(Y_LINE)}" width="{f(PANEL_W + 80)}" height="{f(Y_BOT - Y_LINE)}"/></clipPath>'
            f'<linearGradient id="{NS}-bg" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" class="g0"/><stop offset="1" class="g1"/></linearGradient></defs>')
    # stil en son yazılır: hareket sınıfları gövde üretilirken kaydedilir
    return "\n".join([kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", defs, '<g class="root">'] + body + ["</g></svg>"])


Y_SKY = 64.0                   # dış ışın demetlerinin göründüğü bölgenin üstü
Y_LINE = Y_OUT - 24.0          # oturma yerinden güneşe çizgi cephenin bu kadar dışına uzanır


def text_w(s, size):
    """Mono yazının genişliği (harf 0,6 em)."""
    return len(s) * 0.6 * size


def check():
    # ölçüler başlıktaki kesitle aynı (m)
    assert abs(SEAT - 1.35) < 1e-9 and abs(RISE - 1.45) < 1e-9 and abs(REVEAL - 0.20) < 1e-9 and abs(MARGIN - 0.10) < 1e-9
    assert abs(N * ROOM + (N + 1) * PART - (X_END - X0) / M) < 1e-9 and X_END <= PANEL_W
    # pencereler: oda içinde, aralarında ve iki yanında dolu duvar
    assert WINS[0][0] >= 0.3 and WINS[1][0] - WINS[0][1] >= 0.3 and ROOM - WINS[1][1] >= 0.3
    assert all(abs((b - a) - WIN_W) < 1e-9 for a, b in WINS)
    # mobilya: masalar odanın içinde, birbirine ve bölme duvarına değmez; sandalye masanın arkasında
    boxes = {}
    for room, sx, depth, _ in seats():
        x0, y0, x1, y1 = desk_box(room, sx, depth)
        assert 0.04 <= x0 and x1 <= ROOM - 0.04 and y0 >= 0.25, (room, sx)
        assert depth - CHAIR[0] > y1 + 0.05                              # oturak masaya girmez
        assert depth + CHAIR[1] + 0.2 < SHOWN                            # sandalye çizimin içinde
        for bx in boxes.get(room, []):
            assert x1 + 0.2 < bx[0] or bx[2] + 0.2 < x0 or y1 + 0.5 < bx[1] or bx[3] + 0.5 < y0, (room, sx)
        boxes.setdefault(room, []).append((x0, y0, x1, y1))
    # güneş: bütün yürüyüşte cam kenarındaki göze ulaşır, derindeki oturma yerlerine ve masalarına ulaşmaz
    for k in range(0, 201):
        a = A_START + (A_END - A_START) * k / 200
        assert SEAT + 0.2 < reach(a) < DEEP - SEAT + DESK_Y[0] - 0.4, a
        # inen perde çizgiyi keser: altından giren güneş göz hizasında oturanın önünde biter (bu parça çizilmez)
        assert 0.9 < under_hem(a) < SEAT - 0.1, a
        hit = {name: [j for j, w in enumerate(WINS) if lit(sx, a, w)] for name, (room, sx, _) in WSEATS.items()}
        for name, (room, sx, j) in WSEATS.items():
            assert hit[name] in ([], [j]), (name, a)                       # yalnız kendi penceresinden
            if hit[name]:
                x = cross_x(sx, a)                                         # çizgi boşluğun içinden geçer
                assert WINS[j][0] < x < WINS[j][1] and WINS[j][0] < cross_x(sx, a, SEAT + REVEAL) < WINS[j][1]
    # başta kimseye güneş gelmez; önce C, sonra A; ikisi de sona kadar sürer
    assert not any(lit(sx, A_START, w) for _, (_, sx, _) in WSEATS.items() for w in WINS)
    (_, t_c), (_, t_a) = HITS[(2, 1)], HITS[(0, 0)]
    assert T_MOVE0 + 0.8 < t_c < t_a - 1.2 and t_a + 1.5 < T_MOVE1
    # altı pencereden yalnız ikisinin perdesi iner; önce neden (masa, çizgi), sonra sonuç (perde, kesilen ışık)
    assert len(windows()) == 6 and len(HITS) == 2 and 0 < HIT_LINE < HIT_LINE + 0.3 <= HIT_DOWN <= HIT_CUT
    assert BL_W[0] >= 5 and Y_BL - BL_W[1] / 2 >= Y_GLASS + 1.1               # şerit camın iç yüzünde, cam çizgilerini örtmez
    for name, (room, sx, j) in WSEATS.items():
        lo, hi = aperture(A_END, *WINS[j])
        assert lo + 0.08 < cross_x(sx, A_END) < hi - 0.08                 # son karede çizgi boşluğun kenarına değmez
        # başta leke oturana değmez: baş, lekenin yan kenarından uzakta
        for j2, w in enumerate(WINS):
            lo, hi = aperture(A_START, *w)
            x = cross_x(sx, A_START)
            assert x < lo - HEAD_R - 0.08 or x > hi + HEAD_R + 0.08, (name, j2)
    # güneş simgesi, noktalı yolunun her yerinde: alt başlığın altında, cephenin dışında, panelin içinde;
    # ölçerin üstünden geçerken algı yaylarına değmez
    path = [(x, sun_y(x)) for x in (PATH_X[0] + (PATH_X[1] - PATH_X[0]) * k / 100 for k in range(101))]
    for x, y in path:
        assert SUB_BOTTOM + 8 < y - SUN_EXT and y + SUN_EXT < Y_OUT - 4 and SUN_R + 8 < x < PANEL_W - SUN_R - 8
        assert abs(x - XC) > DOME_R + SUN_EXT + 2 or y + SUN_EXT < Y_OUT - ARCS[-1] - 2
    assert PATH_PAD > SUN_EXT + 6                                      # yol, simgenin iki yanında da görünür
    assert Y_SKY < Y_LINE < Y_OUT - 16 and Y_BOT + 12 < H              # çizgi cephenin dışına taşar
    # oturma yerinden güneşe çizginin ucu: panelin içinde; noktalı yola ve güneş simgesine değmez
    for name, (room, sx, j) in WSEATS.items():
        t0 = HITS[(room, j)][1]
        for k in range(0, 101):
            a = a_of(t0 + (T_MOVE1 - t0) * k / 100)
            ex = rx(room, sx) + (ry(SEAT) - Y_LINE) * math.tan(math.radians(a))
            assert 6 < ex < PANEL_W - 6, (name, a)
            assert min(math.hypot(ex - x, Y_LINE - y) for x, y in path) > 18, (name, a)
            assert math.hypot(ex - sun_x(a), Y_LINE - sun_y(sun_x(a))) > SUN_EXT + 12, (name, a)
    # yazılar: en büyük boyda (orta ekran) panele sığar; başlık ile alt başlık birbirine değmez
    for i in range(3):
        for kind in TITLES:
            for (tr, en), cls in zip(TITLES[kind], ("tt", "sb")):
                assert X0 + max(text_w(s, FONT[cls][i]) for s in (tr, en) if s) < PANEL_W, (kind, cls, i)
        assert TT_Y - FONT["tt"][i] * 0.8 >= 8 and SUB_Y - FONT["sb"][i] * 0.8 >= TT_Y + FONT["tt"][i] * 0.24, i
        assert SUB_BOTTOM >= SUB_Y + FONT["sb"][i] * 0.24, i
    # yerleşim: iki panel çerçevenin içinde; dar ekranda (2 kat) bir panel sığar, iki panel alt alta 440 px'i geçmez
    assert PX[0] + PANEL_W <= 600 and PX[1] + PANEL_W <= W - 20 and PX[1] - (PX[0] + PANEL_W) >= 60
    assert MOB_PX + X0 >= 36 and MOB_PX + X_END <= 600 - 36
    kit.phone_frame(W, 2 * H)
    assert T_SUN < T_BEAM < T_SENSE < T_DOWN < T_MOVE0 < T_MOVE1 < T_DIP0 - 2.5 and T_DIP0 < T_DIP1 <= T_RESET < T_UP0 < T_UP1 < T


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "shadeai-plan.svg"), build())
    print("  ".join(f"{name}: {t:.2f} sn ({a_of(t):.1f} derece)" for name, t in HITS.values()),
          f" erim {reach(A_START):.2f}-{reach(0):.2f} m  perde altı {under_hem(A_START):.2f}-{under_hem(0):.2f} m"
          f"  oran 1200/{H}, dar 1200/{2 * H} ({kit.phone_frame(W, 2 * H):.0f} px)")
