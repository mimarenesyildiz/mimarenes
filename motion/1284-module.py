# -*- coding: utf-8 -*-
"""12/84 sayfa içi animasyonu: iki parça birleşir, aks ve koridor kurulur.

Sistemin iki parçası vardır (sayfadaki ispat görseli): 12 cm'lik duvar modülü
ile 84 cm'lik kullanım modülü. Parçalar yuvalarından çıkıp cetvelin üstünde
yan yana gelir:

    12 + 84      = 96    aks
    84 + 12 + 84 = 180   koridor

Kullanım parçası yedi kutudur (84 = 7 x 12); cetvelin her çentiği 12 cm'dir.
Parçaların kopyaları önce aksı, sonra koridoru kurar. Parçalar oturunca vurgu
renginde bir ölçü çizgisi cetvel boyunca ilerler, sonuna varınca toplam yazılır
ve çizgi söner. Toplamlar kısa bir süre durur, sonra parçalar geldikleri yuvaya
geri uçar: döngüde çizim hiç sönmez, yalnızca kurulur ve çözülür (dönüşte
sayılar ve sonuç söner, yalnız kutular uçar). Hareketsiz hâl iki toplamın da
kurulu olduğu karedir.

Geniş ekranda parçalar üstte ortada, iki toplam altta yan yanadır. Dar ekranda
aynı gruplar alt alta dizilir (aks, parçalar, koridor): parçalar ortada durur
ki uçan kutular kurulmuş bir toplamın üstünden geçmesin.

Kullanım:  python motion/1284-module.py            -> motion/1284-module.svg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit                                                # noqa: E402
from kit import f, pc, seg, quad, draw_path, text         # noqa: E402

kit.seed(1296)
NS = "m1284m"

# ------------------------------------------------------------------ ölçüler (cm)
M = 12                         # temel modül: cetvelin bir çentiği
WALL, USE = 12, 84             # duvar modülü, kullanım modülü
# (grup, ad, İngilizce ad, soldan sağa parçalar: W duvar, U kullanım)
SUMS = [
    ("ga", "AKS", "AXIS", "WU"),
    ("gb", "KORİDOR", "CORRIDOR", "UWU"),
]
CM = {"W": WALL, "U": USE}

# ------------------------------------------------------------------ geometri
W, H = 1200, 330
CP, CW, CH = 36, 32, 40        # 12 cm'lik kutu: adımı, eni, boyu
GAP = CP - CW
NUM_Y = -12                    # parçanın üstündeki sayı (taban çizgisi)
RULE_Y = CH + 7                # cetvel
RES_Y = RULE_Y + 33            # cetvelin altındaki sonuç satırı
KIT_NAME_Y = CH + 24           # yuvadaki parçanın adı
KIT_USE_X = 3 * CP + CW        # yuvada kullanım parçasının başladığı yer
KIT_W = KIT_USE_X + (USE // M) * CP - GAP


def cells_of(kind):
    return CM[kind] // M


def width_of(kinds):
    """Yan yana dizilmiş parçaların çizimdeki eni."""
    return sum(cells_of(k) for k in kinds) * CP - GAP


def centred(w, room):
    return round((room - w) / 2)


# grupların yeri: geniş ekran (parçalar üstte ortada, toplamlar altta yan yana)
SUM_GAP = 140
_x0 = centred(width_of("WU") + SUM_GAP + width_of("UWU"), W)
POS = {"kit": (centred(KIT_W, W), 54), "ga": (_x0, 218), "gb": (_x0 + width_of("WU") + SUM_GAP, 218)}
# dar ekran: kök iki kat büyür, görünen en 600 birim olur; gruplar alt alta
M_SCALE = 2
M_W = W / M_SCALE
M_POS = {"ga": (centred(width_of("WU"), M_W), 44), "kit": (centred(KIT_W, M_W), 198),
         "gb": (centred(width_of("UWU"), M_W), 334)}
M_PAD = 30                     # sonuç satırının altında kalan boşluk
M_H = (M_POS["gb"][1] + RES_Y + M_PAD) * M_SCALE   # dar ekranda çerçevenin boyu (viewBox birimi)

# ------------------------------------------------------------------ zamanlama (sn)
T = 12.0                       # döngü
D0 = 0.9                       # açılış çizimi bittikten sonra döngü başlar
FLY, BACK = 1.15, 0.9          # parçanın gidişi, dönüşü
EASE = "cubic-bezier(.5,0,.15,1)"
T_OFF = 9.6                    # toplamlar çözülmeye başlar
# her toplamın parçaları: (tür, gidiş anı, dönüş anı); sıra soldan sağa yuva sırasıdır
FLIGHTS = {
    "ga": [("W", 0.30, 10.60), ("U", 1.15, 10.40)],
    "gb": [("U", 3.90, 10.10), ("W", 4.75, 9.90), ("U", 5.60, 9.70)],
}
# parçalar oturunca: (artı işaretleri belirir, ölçü çizgisi başlar, çizginin süresi, sonuç belirir)
T_SUM = {"ga": (2.40, 2.40, 0.7, 3.00), "gb": (6.85, 6.85, 0.9, 7.65)}
MEASURE_HOLD, MEASURE_FADE = 0.55, 0.5   # sonuç yazıldıktan sonra çizgi bu kadar durur, bu sürede söner


def p(t):
    return pc(t / T * 100)


# ------------------------------------------------------------------ parçalar
def cells(kind, entry=None):
    """Bir parçanın kutuları. entry verilirse açılışta sırayla belirirler.

    Kullanım parçası yarı saydam boyanır; altına kâğıt renginde bir zemin konur ki uçan
    kopya yuvadaki parçanın ya da cetvelin üstünden geçerken renkler üst üste binip koyulaşmasın.
    """
    cls = "cw" if kind == "W" else "co"
    out = []
    if kind == "U":
        out.append(f'<rect class="cb" x="-1" y="-1" width="{cells_of(kind) * CP - GAP + 2}" height="{CH + 2}"/>')
    for j in range(cells_of(kind)):
        d = quad(j * CP + CW / 2, CH / 2, CW, CH, 0.6)
        if entry is None:
            out.append(f'<path class="{cls}" d="{d}"/>')
        else:
            out.append(f'<path class="{cls} pop" d="{d}" style="--d:{pc(entry + j * 0.05)}s;--t:.3s"/>')
    return "".join(out)


def mid_of(kind):
    """Parçanın ortası (sayısı buraya yazılır)."""
    return (cells_of(kind) * CP - GAP) / 2


def slots(kinds):
    """Parçaların yuva başlangıçları (grup içi x)."""
    out, x = [], 0
    for k in kinds:
        out.append(x)
        x += cells_of(k) * CP
    return out


def kit_group():
    """Yuva: iki parça, sayıları ve adları. Kopyalar buradan çıkar, buraya döner."""
    o = ['<g class="kit">']
    o.append(cells("W", 0.15))
    o.append(f'<g transform="translate({KIT_USE_X} 0)">{cells("U", 0.25)}</g>')
    o.append(text(mid_of("W"), NUM_Y, str(WALL), "pn fade", None, ' style="--d:.45s"'))
    o.append(text(KIT_USE_X + mid_of("U"), NUM_Y, str(USE), "pn fade", None, ' style="--d:.6s"'))
    o.append(text(mid_of("W"), KIT_NAME_Y, "DUVAR", "nm fade", "WALL", ' style="--d:.5s"'))
    o.append(text(KIT_USE_X + mid_of("U"), KIT_NAME_Y, "KULLANIM", "nm fade", "USABLE", ' style="--d:.65s"'))
    o.append("</g>")
    return o


def sum_group(cls, name, name_en, kinds, k0):
    """Bir toplam: cetvel, üstüne oturan parçalar, artı işaretleri, sonuç satırı."""
    n = sum(cells_of(k) for k in kinds)
    w = width_of(kinds)
    total = sum(CM[k] for k in kinds)
    xs = slots(kinds)
    d = 0.3 if cls == "ga" else 0.4
    o = [f'<g class="{cls}">']

    # cetvel: her çentik 12 cm
    ticks = "".join(f"M{f(j * CP - GAP / 2)} {RULE_Y}v6" for j in range(n + 1))
    o.append(draw_path("ink", seg(-GAP / 2 - 4, RULE_Y, w + GAP / 2 + 4, RULE_Y, 0.4, 0, 0.6), d, 0.7))
    o.append(f'<path class="tk fade" d="{ticks}" style="--d:{pc(d + 0.35)}s"/>')
    # ölçü çizgisi: ilk çentikten son çentiğe; parçalar oturunca soldan sağa ilerler, sonra söner
    o.append(f'<rect class="ms m{cls}" x="{f(-GAP / 2)}" y="{f(RULE_Y - 2)}" width="{n * CP}" height="4"/>')

    # sonuç satırı: ad baştan görünür (hedef), toplam parçalar oturunca belirir
    name_w = len(name) * 14 * 0.7
    res = f"= {total} cm"
    res_w = len(res) * 20 * 0.6
    x_join = w / 2 + (name_w - res_w) / 2
    o.append(text(x_join - 6, RES_Y, name, "rn fade", name_en, f' style="--d:{pc(d + 0.4)}s"'))
    o.append(text(x_join + 6, RES_Y, res, f"rt s{cls}"))

    # parçalar: yerlerinde çizilir, yuvadan buraya uçar
    for j, kind in enumerate(kinds):
        o.append(f'<g transform="translate({xs[j]} 0)"><g class="pc f{k0 + j}">{cells(kind)}'
                 f'{text(mid_of(kind), NUM_Y, str(CM[kind]), "pn pv")}</g></g>')

    # artı işaretleri: iki komşu sayının ortasında
    mids = [xs[j] + mid_of(kind) for j, kind in enumerate(kinds)]
    for a, b in zip(mids, mids[1:]):
        o.append(text((a + b) / 2, NUM_Y, "+", f"op o{cls}"))
    o.append("</g>")
    return o


def flight_offsets(pos):
    """Her uçan parçanın yuvadaki konumu ile yerindeki konumu arasındaki fark."""
    out = []
    kx, ky = pos["kit"]
    for cls, _, _, kinds in SUMS:
        gx, gy = pos[cls]
        for x, kind in zip(slots(kinds), kinds):
            src = kx + (0 if kind == "W" else KIT_USE_X)
            out.append((src - (gx + x), ky - gy))
    return out


# ------------------------------------------------------------------ stil
def keyframes():
    out = []
    k = 0
    for cls, _, _, kinds in SUMS:
        for kind, t_out, t_back in FLIGHTS[cls]:
            away = "transform:translate(var(--fx),var(--fy))"
            out.append(
                f"@keyframes {NS}-f{k}{{0%,{p(t_out)}%{{{away};opacity:0}}"
                f"{p(t_out + 0.01)}%{{{away};opacity:1;animation-timing-function:{EASE}}}"
                f"{p(t_out + FLY)}%,{p(t_back)}%{{transform:none;opacity:1;animation-timing-function:{EASE}}}"
                f"{p(t_back + BACK)}%{{{away};opacity:1}}"
                f"{p(t_back + BACK + 0.01)}%,100%{{{away};opacity:0}}}}")
            k += 1
        t_plus, t_m, m_dur, t_res = T_SUM[cls]
        for name, t in (("o", t_plus), ("s", t_res)):
            out.append(f"@keyframes {NS}-{name}{cls}{{0%,{p(t)}%{{opacity:0;transform:translateY(5px)}}"
                       f"{p(t + 0.35)}%,{p(T_OFF)}%{{opacity:1;transform:none}}"
                       f"{p(T_OFF + 0.3)}%,100%{{opacity:0;transform:none}}}}")
        t_fade = t_res + 0.35 + MEASURE_HOLD
        out.append(f"@keyframes {NS}-m{cls}{{0%,{p(t_m)}%{{transform:scaleX(0);opacity:1;"
                   f"animation-timing-function:cubic-bezier(.4,0,.3,1)}}"
                   f"{p(t_m + m_dur)}%,{p(t_fade)}%{{transform:none;opacity:1}}"
                   f"{p(t_fade + MEASURE_FADE)}%,100%{{transform:none;opacity:0}}}}")
    # parçanın sayısı: toplam çözülürken söner, parça yuvadan yeniden çıkarken geri gelmiştir
    out.append(f"@keyframes {NS}-pv{{0%,{p(T_OFF)}%{{opacity:1}}{p(T_OFF + 0.3)}%,100%{{opacity:0}}}}")
    return "\n".join(out)


def css():
    loop = "var(--T) linear var(--d0) infinite backwards"
    n_fl = sum(len(v) for v in FLIGHTS.values())
    place = "".join(f".{NS} .{g}{{transform:translate({x}px,{y}px)}}" for g, (x, y) in POS.items())
    place_m = "".join(f".{NS} .{g}{{transform:translate({x}px,{y}px)}}" for g, (x, y) in M_POS.items())
    off = "".join(f".{NS} .f{k}{{--fx:{f(x)}px;--fy:{f(y)}px;animation:{NS}-f{k} {loop}}}"
                  for k, (x, y) in enumerate(flight_offsets(POS)))
    off_m = "".join(f".{NS} .f{k}{{--fx:{f(x)}px;--fy:{f(y)}px}}"
                    for k, (x, y) in enumerate(flight_offsets(M_POS)))
    assert len(flight_offsets(POS)) == n_fl
    shows = "".join(f".{NS} .o{c}{{animation:{NS}-o{c} {loop}}}.{NS} .s{c}{{animation:{NS}-s{c} {loop}}}"
                    f".{NS} .m{c}{{animation:{NS}-m{c} {loop}}}"
                    for c, _, _, _ in SUMS)
    phone = kit.phone_fonts(NS, {"pn": 20, "op": 20, "nm": 19, "rn": 19, "rt": 22}, W, M_SCALE)
    return f"""
{kit.base_css(NS)}
.{NS}{{--T:{pc(T)}s;--d0:{D0}s}}
{place}
.{NS} .cw{{fill:var(--hot)}}
.{NS} .co{{fill:var(--hot);fill-opacity:.3}}
.{NS} .cb{{fill:var(--paper)}}
.{NS} .tk{{fill:none;stroke:var(--ink2);stroke-width:1.2;stroke-linecap:round}}
.{NS} .ms{{fill:var(--hot);opacity:0;transform-box:fill-box;transform-origin:0 50%}}
.{NS} .pn,.{NS} .op{{font-size:17px;fill:var(--ink2);text-anchor:middle}}
.{NS} .nm{{font-size:14px;letter-spacing:.1em;fill:var(--ink3);text-anchor:middle}}
.{NS} .rn{{font-size:14px;letter-spacing:.1em;fill:var(--ink3);text-anchor:end}}
.{NS} .rt{{font-size:20px;font-weight:600;fill:var(--ink)}}
{off}
{shows}
.{NS} .pv{{animation:{NS}-pv {loop}}}
{keyframes()}
@media (min-width:769px) and (max-width:1100px){{.{NS} .pn,.{NS} .op{{font-size:19px}}.{NS} .nm,.{NS} .rn{{font-size:18px}}.{NS} .rt{{font-size:22px}}}}
@media (min-width:769px) and (max-width:900px){{.{NS} .pn,.{NS} .op,.{NS} .nm,.{NS} .rn{{font-size:21px}}}}
@media (max-width:768px){{.{NS} .root{{transform:scale({M_SCALE})}}{place_m}{off_m}{phone}{kit.base_css_mobile(NS)}.{NS} .tk{{stroke-width:1.6}}}}
""".strip()


# ------------------------------------------------------------------ çizim
def build():
    o = [kit.svg_open(NS, W, H, "xMidYMin meet"), f"<style>{css()}</style>", '<g class="root">']
    o += kit_group()
    k0 = 0
    for cls, name, name_en, kinds in SUMS:
        o += sum_group(cls, name, name_en, kinds, k0)
        k0 += len(kinds)
    o.append("</g></svg>")
    return "\n".join(o)


def check():
    # sayılar: sayfadaki ispat görselinin toplamları
    assert WALL + USE == 96 and USE + WALL + USE == 180
    assert USE % M == 0 and WALL == M and USE // M == 7
    for cls, _, _, kinds in SUMS:
        assert [k for k, _, _ in FLIGHTS[cls]] == list(kinds), cls
        total = sum(CM[k] for k in kinds)
        assert total % M == 0 and sum(cells_of(k) for k in kinds) == total // M
    # zaman: bir toplam kurulmadan sonucu yazılmaz; her parça dönüşünü döngü bitmeden tamamlar
    last_back = 0
    for cls, flights in FLIGHTS.items():
        landed = max(t + FLY for _, t, _ in flights)
        t_plus, t_m, m_dur, t_res = T_SUM[cls]
        assert landed <= t_plus <= t_m and t_m + m_dur - 0.15 <= t_res < T_OFF, cls
        # ölçü çizgisi toplam çözülmeden sönmüş olur
        assert t_res + 0.35 + MEASURE_HOLD + MEASURE_FADE < T_OFF, cls
        for _, t_out, t_back in flights:
            assert t_out + FLY < T_OFF <= t_back, (cls, t_out, t_back)
            last_back = max(last_back, t_back + BACK)
    assert T_SUM["ga"][3] + 0.35 < FLIGHTS["gb"][0][1], "önce aks kurulur ve yazılır, sonra koridor"
    assert last_back < T - 0.4 and 12 <= T <= 18
    # yerleşim: gruplar çerçevenin içinde ve birbirine değmeden durur
    for pos, room, height in ((POS, W, H), (M_POS, M_W, M_H / M_SCALE)):
        for cls, _, _, kinds in SUMS:
            x, y = pos[cls]
            assert 16 <= x and x + width_of(kinds) <= room - 16, (cls, x)
            assert y + NUM_Y - 22 >= 0 and y + RES_Y + 8 <= height, (cls, y)
        kx, ky = pos["kit"]
        assert 40 <= kx and kx + KIT_W <= room - 16
        assert ky + NUM_Y - 22 >= 0
    ax_, bx = POS["ga"][0], POS["gb"][0]
    assert ax_ + width_of("WU") + 60 <= bx
    assert M_POS["ga"][1] + RES_Y + 30 < M_POS["kit"][1] + NUM_Y - 22
    assert M_POS["kit"][1] + KIT_NAME_Y + 30 < M_POS["gb"][1] + NUM_Y - 22
    kit.phone_frame(W, M_H)


if __name__ == "__main__":
    check()
    here = os.path.dirname(os.path.abspath(__file__))
    kit.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "1284-module.svg"), build())
    print(f"--ar: {W} / {H}; --ar-m: {W} / {pc(M_H)}  (telefonda {kit.phone_frame(W, M_H):.0f} px)")
