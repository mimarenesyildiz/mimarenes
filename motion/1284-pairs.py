# -*- coding: utf-8 -*-
"""12/84 sayfa içi animasyonu: 15 seçenekten 276 seçeneğe.

Sayfadaki Mekansal Uyum İndeksi: geleneksel yöntemle 15, 12/84 ile 276 plan
konfigürasyonu; "duvar yerleştirme noktalarının birleşimiyle oluşan mekân kurma
potansiyeli". Çizim bunu şöyle okur: cephe boyunca duvar noktaları durur, her
yay iki nokta arasına kurulabilecek bir mekândır, yayların sayısı seçenek
sayısıdır. 15 ve 276'yı veren nokta sayıları (6 ve 24: C(6,2) = 15,
C(24,2) = 276) üretecin yorumudur, sayfada yazmaz; bu yüzden çizimde yalnızca
nokta olarak durur, yazıyla söylenmez.

Döngü (her turda baştan kurulur):
  1. Okuma anahtarı: solda iki noktaya duvar dikilir, arası bir mekân olur,
     üstüne tek bir yay çizilir. Sayaç 1.
  2. Sol panel kurulur: her yeni nokta öncekilerin hepsine bağlanır. Sayaç 15.
  3. Sağ panelde aynı örnek, ardından aynı kuruluş: sayaç 276'ya çıkar.
  4. Üç örnek mekân sırayla öne çıkar; sonuncusu iki sistemin en dar mekânıdır.

Dar ekranda iki panel alt alta dizilmez: başlıklar ve sayaçlar üstte yan yana
kalır, çizim aynı yerde önce geleneksel sistemi, sonra 12/84'ü gösterir.

Kullanım:  python motion/1284-pairs.py            -> motion/1284-pairs.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                              # noqa: E402
from kit import f, pc, seg, quad, draw_path, text       # noqa: E402

kit.seed(276)
NS = "m1284p"

# ------------------------------------------------------------------ geometri
W, H = 1200, 390
PX = (40, 640)             # panellerin sol kenarı
BX0, BX1 = 20, 500         # ilk ve son duvar noktası (panel içi)
BY = 300                   # yayların oturduğu çizgi
BT = 10                    # cephe bandının kalınlığı
N_L, N_R = 6, 24           # duvar noktası sayıları (yazıyla söylenmez)

# okuma anahtarı olan ilk mekân ve kuruluştan sonra öne çıkan örnekler (nokta çiftleri)
FIRST = ((1, 3), (6, 15))                       # sol, sağ: ikisi de bandın ortasında, benzer ende
SHOWS = [((0, 1), (2, 6)), ((0, 5), (0, 23)), ((3, 4), (14, 15))]

# dar ekran: kök iki kat büyür (görünen en 600 birim); gövdeler aynı yere, başlıklar iki köşeye
M_SCALE = 2
M_BODY_X = round((W / M_SCALE - (BX0 + BX1)) / 2)
M_HEAD_X = (12, 572)       # sol başlık sola, sağ başlık sağa yaslı
M_H = H * M_SCALE          # dar ekranda çerçevenin boyu (viewBox birimi)

# ------------------------------------------------------------------ zamanlama (sn)
T = 17.0
D0 = 0.7                   # açılış çizimi biter bitmez döngü başlar
ARC_T = 0.4                # bir yayın çizilme süresi
KEY_ARC = 0.6              # örnek yayın çizilme süresi
# okuma anahtarı (panelin başından sayılır): duvarlar, aradaki mekân, yay; bir süre durur,
# sonra örnek söner ve kuruluş başlar. Soldaki ilk örnek daha uzun durur: şeklin nasıl
# okunacağı orada öğrenilir; sağdaki onun tekrarıdır.
KEYS = ({"wall": 0.3, "bar": 0.6, "arc": 1.0, "off": 2.7, "build": 2.8},
        {"wall": 0.3, "bar": 0.6, "arc": 1.0, "off": 2.1, "build": 2.2})
T_L, DT_L = 0.2, 0.4       # sol panelin başladığı an, iki nokta arası
T_R, DT_R = 5.55, 0.16     # sağ panel
T_SHOW0, SHOW_STEP = 11.9, 1.2
T_DIP0, T_DIP1, T_RESET, T_UP0, T_UP1 = 16.2, 16.55, 16.6, 16.65, 16.9
M_SWITCH, M_FADE = 5.35, 0.35   # dar ekranda sol panelden sağ panele geçiş

mv = kit.Moves(NS, T, T_RESET)


def p(t):
    return pc(t / T * 100)


def px(n, k):
    return BX0 + (BX1 - BX0) * k / (n - 1)


def pairs(k):
    return k * (k - 1) // 2


def order(n, first):
    """Noktaların bağlanma sırası: önce örnek çift, sonra kalanlar soldan sağa."""
    return list(first) + [k for k in range(n) if k not in first]


def step_times(n, t0, dt, key):
    """Sıradaki her noktanın bağlandığı an. İlk iki nokta örnek mekândır (tek yay)."""
    out = [None, t0 + key["arc"]]
    out += [t0 + key["build"] + i * dt for i in range(n - 2)]
    return out


def done(n, t0, dt, key):
    """Panelin son yayının da çizildiği an."""
    return step_times(n, t0, dt, key)[-1] + ARC_T


# ------------------------------------------------------------------ panel
def arc(x_from, x_to):
    """x_from'dan x_to'ya, bandın üstünden geçen yarım daire."""
    r = abs(x_to - x_from) / 2
    return f"M{f(x_from)} {BY}A{f(r)} {f(r)} 0 0 {1 if x_to > x_from else 0} {f(x_to)} {BY}"


def room(n, a, b, pw, cls="", parts=("", "", "")):
    """Örnek mekân: iki duvar, aralarındaki açıklık ve üstündeki yay."""
    xa, xb = px(n, a), px(n, b)
    c_wall, c_bar, c_arc = parts
    wall = (f'<rect class="hlw {c_wall}" x="{{x}}" y="{BY - 2}" width="{pw + 2}" height="{BT + 22}" rx="1.5"/>')
    return (f'<g class="hl {cls}">'
            f'<path class="hla {c_arc}" pathLength="1" d="{arc(xa, xb)}"/>'
            f'<rect class="hlb {c_bar}" x="{f(xa)}" y="{BY + BT + 9}" width="{f(xb - xa)}" height="8" rx="4"/>'
            + wall.format(x=f(xa - pw / 2 - 1)) + wall.format(x=f(xb - pw / 2 - 1)) + '</g>')


def panel(idx, n, title, t0, dt, d0):
    side = "pl" if idx == 0 else "pr"
    first = FIRST[idx]
    key = KEYS[idx]
    seq = order(n, first)
    times = step_times(n, t0, dt, key)
    pw = 10 if n == N_L else 5
    o = [f'<g class="p p{idx + 1} {side}">']

    # başlık ve sayaç: sayaç ilk yayla birlikte belirir. Birim yazısı iki kez durur: sayaç 1 iken
    # İngilizce sayfada tekil ("option"), 2 olduğu anda çoğul yazılır; Türkçede ikisi de aynıdır.
    t_two = times[2] + dt / 4
    o.append('<g class="hd">')
    o.append(text(BX0 - 6, 28, title, "ttl fade", "CONVENTIONAL" if idx == 0 else None, f' style="--d:{pc(d0 + 0.2)}s"'))
    o.append(kit.dyn(f'<g class="{mv.cls("show", t0 + key["arc"] + KEY_ARC / 2, 0.3)}">'
                     f'<text class="num" x="{BX0 - 8}" y="84" data-count="">{pairs(n)}</text>'
                     + text(BX0 - 6, 106, "seçenek", "unit " + mv.cls("hide", t_two, 0.01), "option")
                     + text(BX0 - 6, 106, "seçenek", "unit " + mv.cls("show", t_two, 0.01), "options") + '</g>'))
    o.append("</g>")

    # gövde: cephe bandı, yaylar, örnek mekânlar, duvar noktaları
    o.append(f'<g class="bd b{idx + 1}">')
    o.append(f'<rect class="poche fade" x="{BX0 - 12}" y="{BY}" width="{BX1 - BX0 + 24}" height="{BT}" style="--d:{pc(d0 + 0.6)}s"/>')
    o.append(draw_path("ink", seg(BX0 - 18, BY, BX1 + 19, BY, 0.4, 0, 1.0), d0 + 0.1))
    o.append(draw_path("ink", seg(BX0 - 16, BY + BT, BX1 + 17, BY + BT, 0.4, 0, 1.0), d0 + 0.18))

    # yaylar: sıradaki her nokta, kendinden önce bağlanmış bütün noktalara bir yayla bağlanır
    dyn = ['<g class="arcs">']
    for m in range(1, n):
        dur = KEY_ARC if m == 1 else ARC_T
        cls = mv.cls("draw", times[m], dur)
        dyn.append("".join(f'<path class="arc {cls}" pathLength="1" d="{arc(px(n, seq[m]), px(n, seq[i]))}"/>'
                           for i in range(m - 1, -1, -1)))
    dyn.append("</g>")

    # okuma anahtarı: ilk yay tek başına, duvarları ve mekânıyla çizilir; kuruluş başlarken söner
    dyn.append(room(n, first[0], first[1], pw, f"hx x{side}",
                    (mv.cls("pop", t0 + key["wall"], 0.3), mv.cls("growx", t0 + key["bar"], 0.45),
                     mv.cls("draw", t0 + key["arc"], KEY_ARC))))
    # kuruluştan sonra öne çıkan örnekler; sonuncusu yerinde kalır (hareketsiz karede de o görünür)
    for j, show in enumerate(SHOWS):
        a, b = show[idx]
        if j < len(SHOWS) - 1:
            dyn.append(room(n, a, b, pw, f"hx e{j}"))
        else:
            dyn.append(room(n, a, b, pw, mv.cls("show", T_SHOW0 + j * SHOW_STEP, 0.25)))
    o.append(kit.dyn(*dyn))

    # duvar noktaları: kalıcı
    for k in range(n):
        o.append(f'<path class="solid pop" d="{quad(px(n, k), BY + BT / 2, pw, BT + 2, 0.4)}" '
                 f'style="--d:{pc(d0 + 0.5 + k * (0.5 / n))}s;--t:.3s"/>')
    o.append(text((BX0 + BX1) / 2, BY + BT + 56, "duvar noktaları", "unit mid fade", "wall points",
                  f' style="--d:{pc(d0 + 0.9)}s"'))
    o.append("</g></g>")
    return o


# ------------------------------------------------------------------ stil
def kf_count(name, n, t0, dt, key):
    """Sayaç: örnek mekânla 1 olur, sonra her yeni noktayla çift sayısı kadar artar."""
    times = step_times(n, t0, dt, key)
    rows = [f"0%,{p(times[1])}%{{--motion-count:0}}", f"{p(times[1] + KEY_ARC)}%{{--motion-count:1}}"]
    for m in range(2, n):
        rows.append(f"{p(times[m])}%{{--motion-count:{pairs(m)}}}")
    rows.append(f"{p(times[n - 1] + ARC_T)}%,{p(T_RESET - 0.01)}%{{--motion-count:{pairs(n)}}}")
    rows.append(f"{p(T_RESET)}%,100%{{--motion-count:0}}")
    # sayaç 2'ye, üçüncü noktanın adımının dörtte birinde yuvarlanır (1'den 3'e doğrusal çıkar):
    # birim yazısının tekilden çoğula geçtiği an budur
    assert pairs(2) == 1 and pairs(3) == 3
    return f"@keyframes {NS}-{name}{{{''.join(rows)}}}"


def kf_shows():
    out = []
    # okuma anahtarı: kuruluş başlarken söner
    for side, t0, key in (("pl", T_L, KEYS[0]), ("pr", T_R, KEYS[1])):
        t = t0 + key["off"]
        out.append(f"@keyframes {NS}-x{side}{{0%,{p(t)}%{{opacity:1}}{p(t + 0.4)}%,100%{{opacity:0}}}}")
    # aradaki örnekler: belirir, bir sonraki gelirken söner
    for j in range(len(SHOWS) - 1):
        t = T_SHOW0 + j * SHOW_STEP
        out.append(f"@keyframes {NS}-e{j}{{0%,{p(t)}%{{opacity:0}}{p(t + 0.25)}%,{p(t + SHOW_STEP - 0.05)}%{{opacity:1}}"
                   f"{p(t + SHOW_STEP + 0.2)}%,100%{{opacity:0}}}}")
    out.append(f"@keyframes {NS}-dip{{0%,{p(T_DIP0)}%{{opacity:1}}{p(T_DIP1)}%,{p(T_UP0)}%{{opacity:0}}"
               f"{p(T_UP1)}%,100%{{opacity:1}}}}")
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    shows = "".join(f".{NS} .{c}{{animation:{NS}-{c} {loop}}}"
                    for c in ["xpl", "xpr"] + [f"e{j}" for j in range(len(SHOWS) - 1)])
    phone = kit.phone_fonts(NS, {"ttl": 19, "unit": 20}, W, M_SCALE)
    seq = kit.phone_sequence(NS, T, [("b1", 0, M_SWITCH), ("b2", M_SWITCH, T)], M_FADE)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{pc(T)}s;--d0:{D0}s}}
.{NS} .p1{{transform:translate({PX[0]}px,0)}}
.{NS} .p2{{transform:translate({PX[1]}px,0)}}
.{NS} .arc{{fill:none;stroke-linecap:round}}
.{NS} .pl .arc{{stroke:var(--ink2);stroke-width:1.3;opacity:.85}}
.{NS} .pr .arc{{stroke:var(--hot);stroke-width:1;opacity:.6}}
.{NS} .ttl{{font-size:15px;letter-spacing:.1em;fill:var(--ink3)}}
.{NS} .num{{font-size:46px;font-weight:600;fill:var(--ink);--motion-count:{pairs(N_L)};animation:{NS}-cl {loop}}}
.{NS} .pr .num{{fill:var(--hot);--motion-count:{pairs(N_R)};animation-name:{NS}-cr}}
.{NS} .unit{{font-size:14px;fill:var(--ink3)}}
.{NS} .mid{{text-anchor:middle}}
.{NS} .hx{{opacity:0}}
.{NS} .hla{{fill:none;stroke:var(--ink);stroke-width:2.6;stroke-linecap:round}}
.{NS} .hlb{{fill:var(--ink);fill-opacity:.85}}
.{NS} .hlw{{fill:var(--ink)}}
.{NS} .dyn{{animation:{NS}-dip {loop}}}
{mv.base_css()}
{mv.css()}
{shows}
{kf_shows()}
{kf_count("cl", N_L, T_L, DT_L, KEYS[0])}
{kf_count("cr", N_R, T_R, DT_R, KEYS[1])}
@media (min-width:769px) and (max-width:1100px){{.{NS} .ttl{{font-size:19px}}.{NS} .unit{{font-size:18px}}}}
@media (min-width:769px) and (max-width:900px){{.{NS} .ttl,.{NS} .unit{{font-size:21px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({M_SCALE})}}.{NS} .p1,.{NS} .p2{{transform:none}}.{NS} .bd{{transform:translate({M_BODY_X}px,0)}}.{NS} .p1 .hd{{transform:translate({M_HEAD_X[0]}px,0)}}.{NS} .p2 .hd{{transform:translate({M_HEAD_X[1]}px,0)}}.{NS} .p2 .hd text{{text-anchor:end}}{kit.base_css_mobile(NS)}.{NS} .pl .arc{{stroke-width:1.9}}.{NS} .pr .arc{{stroke-width:1.5}}.{NS} .hla{{stroke-width:3.4}}{phone}{seq}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    body = panel(0, N_L, "GELENEKSEL", T_L, DT_L, 0) + panel(1, N_R, "12/84", T_R, DT_R, 0.15)
    o = [kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">']
    o += body
    o.append("</g></svg>")
    return "\n".join(o)


def check():
    # sayfanın verdiği iki sayı
    assert pairs(N_L) == 15 and pairs(N_R) == 276
    for idx, n in enumerate((N_L, N_R)):
        seq = order(n, FIRST[idx])
        assert sorted(seq) == list(range(n)), "her nokta bir kez bağlanır"
        # sıradaki m. nokta m yay ekler: toplam, nokta çiftlerinin sayısıdır
        assert sum(range(1, n)) == pairs(n)
        for a, b in [FIRST[idx]] + [s[idx] for s in SHOWS]:
            assert 0 <= a < b < n, (a, b)
    # son örnek, iki sistemin en dar mekânı: komşu iki nokta
    assert all(b - a == 1 for a, b in SHOWS[-1])
    # zaman: sol panel biter, sonra sağ panel başlar; örnekler kuruluş bitince gelir
    left_done = done(N_L, T_L, DT_L, KEYS[0])
    right_done = done(N_R, T_R, DT_R, KEYS[1])
    for key in KEYS:        # örnek tamamlanır, en az yarım saniye durur, kuruluş o sönerken başlar
        assert key["wall"] < key["bar"] < key["arc"] and key["arc"] + KEY_ARC + 0.5 <= key["off"] < key["build"]
    assert KEYS[0]["off"] > KEYS[1]["off"], "ilk örnek daha uzun durur"
    assert left_done + 0.5 < T_R and right_done + 0.3 < T_SHOW0, (left_done, right_done)
    assert T_SHOW0 + (len(SHOWS) - 1) * SHOW_STEP + 1.0 < T_DIP0 < T_DIP1 < T_RESET < T_UP0 < T_UP1 <= T
    assert 12 <= T <= 18
    # dar ekran: sol panel kurulur, kısa bir an durur, söner; sağ panelin her şeyi o belirdikten sonra olur
    assert left_done + 0.4 <= M_SWITCH - M_FADE + 1e-9, (left_done, M_SWITCH)
    assert M_SWITCH + M_FADE + 0.1 <= T_R + KEYS[1]["wall"] + 1e-9
    # dar ekranda başlıklar yayların kubbesine değmez (kubbenin yarıçapı bandın yarısı)
    r, cx = (BX1 - BX0) / 2, M_BODY_X + (BX0 + BX1) / 2
    for x_text, y_text in ((M_HEAD_X[0] + BX0 + 150, 34), (M_HEAD_X[0] + BX0 + 90, 112)):
        assert BY - (r * r - (cx - x_text) ** 2) ** 0.5 > y_text, (x_text, y_text)
    kit.phone_frame(W, M_H)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "1284-pairs.svg"), build())
    print(f"--ar: {W} / {H}; --ar-m: {W} / {M_H}  (telefonda {kit.phone_frame(W, M_H):.0f} px)")
