# -*- coding: utf-8 -*-
"""Motion animasyonlarının ortak çizim yardımcıları.

Bütün animasyonlar aynı kalemle çizilsin diye çizgi, leke ve giriş
hareketleri burada durur. Her üreteç (ör. 1284-header.py) bu dosyayı içe
aktarır, kendi tohumunu verir ve tek bir SVG dosyası yazar.

Ortak dil:
  - ince mürekkep çizgisi, hafif yaylı, köşelerde birbirini aşan uçlar
  - kalıcı olan siyah dolu, değişen şey sayfanın vurgu renginde (--accent)
  - çizginin dışına hafif taşan soluk leke
  - yazı yok ya da çok az; sayılar mono yazı tipiyle
"""
import math
import os
import random

rnd = random.Random()


def seed(n):
    """Sabit tohum: aynı betik her çalıştırmada aynı çizimi üretir."""
    rnd.seed(n)


# ------------------------------------------------------------------ sayı biçimleri
def f(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def pc(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s if s else "0"


def jit(v, r):
    return v + rnd.uniform(-r, r)


# ------------------------------------------------------------------ çizgi
def seg(x1, y1, x2, y2, r=0.5, over=0.0, bow=0.9):
    """Elle çekilmiş gibi hafif yaylı, uçları hafif oynak tek bir çizgi."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    x1, y1, x2, y2 = x1 - ux * over, y1 - uy * over, x2 + ux * over, y2 + uy * over
    b = rnd.uniform(-bow, bow) * min(1.0, ln / 240)
    cx, cy = (x1 + x2) / 2 - uy * b, (y1 + y2) / 2 + ux * b
    return f"M{f(jit(x1, r))} {f(jit(y1, r))}Q{f(cx)} {f(cy)} {f(jit(x2, r))} {f(jit(y2, r))}"


def rect_sk(x, y, w, h, r=0.45, over=2.4):
    """Köşeleri hafif taşan eskiz dikdörtgen."""
    return (seg(x, y, x + w, y, r, over, 0.5) + seg(x + w, y, x + w, y + h, r, over, 0.5)
            + seg(x + w, y + h, x, y + h, r, over, 0.5) + seg(x, y + h, x, y, r, over, 0.5))


def quad(cx, cy, w, h, r=0.5):
    """Köşeleri hafif oynak dolu dörtgen (kolon, dikme)."""
    pts = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
           (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    return "M" + "L".join(f"{f(jit(x, r))} {f(jit(y, r))}" for x, y in pts) + "Z"


def circ(cx, cy, r):
    return f"M{f(cx - r)} {f(cy)}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"


# ------------------------------------------------------------------ leke
def blob(pts, grow=1.6, rough=2.4):
    """Noktaları merkezden dışarı rastgele itip yumuşak kapalı bir eğri çizer."""
    n = len(pts)
    cx = sum(q[0] for q in pts) / n
    cy = sum(q[1] for q in pts) / n
    moved = []
    for px, py in pts:
        vx, vy = px - cx, py - cy
        ln = math.hypot(vx, vy) or 1
        off = grow + rnd.uniform(-rough, rough)
        moved.append((px + vx / ln * off, py + vy / ln * off))
    mids = [((moved[i][0] + moved[(i + 1) % n][0]) / 2, (moved[i][1] + moved[(i + 1) % n][1]) / 2)
            for i in range(n)]
    d = f"M{round(mids[-1][0])} {round(mids[-1][1])}"
    for i in range(n):
        d += f"Q{round(moved[i][0])} {round(moved[i][1])} {round(mids[i][0])} {round(mids[i][1])}"
    return d + "Z"


def wash(x, y, w, h, rx=0):
    """Çizginin dışına hafif taşan, kenarları oynak suluboya lekesi."""
    x, y = x + 1.8, y + 1.4
    step = 15
    pts = []

    def edge(x1, y1, x2, y2):
        n = max(2, round(math.hypot(x2 - x1, y2 - y1) / step))
        for k in range(n):
            pts.append((x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n))

    def arc(cx, cy, a0, a1):
        n = max(3, round(abs(a1 - a0) * rx / step))
        for k in range(n):
            a = a0 + (a1 - a0) * k / n
            pts.append((cx + rx * math.cos(a), cy + rx * math.sin(a)))

    if rx:
        edge(x + rx, y, x + w - rx, y)
        arc(x + w - rx, y + rx, -math.pi / 2, math.pi / 2)
        edge(x + w - rx, y + h, x + rx, y + h)
        arc(x + rx, y + rx, math.pi / 2, 3 * math.pi / 2)
    else:
        edge(x, y, x + w, y)
        edge(x + w, y, x + w, y + h)
        edge(x + w, y + h, x, y + h)
        edge(x, y + h, x, y)
    return f'<path class="top" d="{blob(pts, 0.8, 1.7)}"/>'


def wash_round(cx, cy, r):
    n = 9
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(0.1, 0.6)) / n
        pts.append((cx + 1.8 + r * math.cos(a), cy + 1.4 + r * math.sin(a)))
    return f'<path class="top" d="{blob(pts, 1.2, 1.8)}"/>'


# ------------------------------------------------------------------ ortak stil
def base_css(ns):
    """Her animasyonda aynı olan kalem, renk ve giriş kuralları.

    ns: animasyonun kök sınıfı (ör. "m1284w"); kurallar onun altına yazılır
    ki sayfaya gömülen birden çok SVG birbirine karışmasın.
    """
    return f"""
.{ns}{{--ink:var(--gray-900,#1a1a1a);--ink2:var(--gray-600,#444);--ink3:var(--gray-400,#6b6b6b);--paper:var(--bg,#f8f8f8);--hot:var(--accent,#C56F34)}}
.{ns} .ink{{fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round}}
.{ns} .ink.h{{stroke-width:1.2;opacity:.5}}
.{ns} .solid{{fill:var(--ink)}}
.{ns} .poche{{fill:var(--ink);fill-opacity:.1}}
.{ns} .fur{{fill:none;stroke:var(--ink2);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.{ns} .top{{fill:var(--hot);fill-opacity:.17;stroke:none}}
.{ns} .cover{{fill:var(--paper);stroke:none}}
.{ns} text{{font-family:var(--mono,'SF Mono','Fira Code',monospace);letter-spacing:0;font-variant-numeric:tabular-nums;user-select:none}}
.{ns} .draw{{stroke-dasharray:1 2;animation:{ns}-draw var(--t,.8s) cubic-bezier(.45,0,.2,1) var(--d,0s) backwards}}
.{ns} .pop{{transform-box:fill-box;transform-origin:50% 50%;animation:{ns}-pop var(--t,.35s) cubic-bezier(.3,1.5,.5,1) var(--d,0s) backwards}}
.{ns} .fade{{animation:{ns}-fade var(--t,.5s) ease var(--d,0s) backwards}}
@keyframes {ns}-draw{{from{{stroke-dashoffset:1.01}}}}
@keyframes {ns}-pop{{from{{transform:scale(0)}}}}
@keyframes {ns}-fade{{from{{opacity:0}}}}
""".strip()


def base_css_mobile(ns):
    """Dar ekranda çizim küçüldüğü için kalemi biraz kalınlaştırır (media sorgusunun içine konur)."""
    return (f".{ns} .ink{{stroke-width:2.2}}.{ns} .ink.h{{stroke-width:1.8}}"
            f".{ns} .fur{{stroke-width:2}}")


# ------------------------------------------------------------------ telefon kuralları
# Ölçüler 390 px genişliğinde bir telefon içindir: çerçeve 350 px genişliğindedir.
# Yazı en az 11 px okunur, çerçeve 440 px'i geçmez.
PHONE_FRAME = 350
PHONE_MIN_PX = 11
PHONE_MAX_H = 440


def phone_px(size, w, scale=1.0):
    """Kökün içinde `size` birim olan yazının telefonda kaç px göründüğü.

    w: viewBox genişliği; scale: dar ekranda köke verilen büyütme (.root{transform:scale(2)} ise 2).
    """
    return size * scale * PHONE_FRAME / w


def phone_fonts(ns, sizes, w, scale=1.0):
    """Dar ekran yazı boylarının CSS'ini üretir; 11 px'in altında kalan olursa durur.

    sizes: {"sınıf": boy}. Dönen metin @media (max-width:768px) bloğunun içine konur.
    """
    for cls, size in sizes.items():
        px = phone_px(size, w, scale)
        assert px >= PHONE_MIN_PX - 0.05, f".{cls}: telefonda {px:.1f} px, en az {PHONE_MIN_PX} olmalı"
    return "".join(f".{ns} .{cls}{{font-size:{pc(size)}px}}" for cls, size in sizes.items())


def phone_frame(w, h_m):
    """--ar-m: w / h_m oranındaki çerçevenin telefondaki yüksekliği (px); 440'ı geçerse durur."""
    px = PHONE_FRAME * h_m / w
    assert px <= PHONE_MAX_H + 0.5, f"telefonda çerçeve {px:.0f} px, en çok {PHONE_MAX_H} olmalı"
    return px


def phone_sequence(ns, period, slots, fade=0.5):
    """Dar ekranda panelleri üst üste dizmek yerine aynı karede sırayla gösterir.

    slots: [("p1", 0, 7), ("p2", 7, 14)] -> sınıf, göründüğü an, kaybolduğu an (saniye). İlk
    aralık 0'da başlamalı, son aralık döngünün sonunda (period) bitmelidir. İlk panel açılış
    çizimi boyunca görünür; tur biterken son panel söner, ilk panel yeniden belirir.

    Dönen CSS @media (max-width:768px) bloğunun içine konur; paneller aynı yere taşınmış
    olmalıdır. Animasyon kapalıyken yalnız son panel görünür: sonucu o taşımalıdır.
    """
    assert slots[0][1] == 0 and abs(slots[-1][2] - period) < 1e-6, "aralıklar 0'da başlayıp döngü sonunda bitmeli"

    def p(t):
        return pc(max(0.0, min(period, t)) / period * 100)

    loop = "var(--T) linear var(--d0) infinite backwards"
    out = []
    last = len(slots) - 1
    for k, (cls, a, b) in enumerate(slots):
        if k == 0:
            rows = (f"0%,{p(b - fade)}%{{opacity:1}}{p(b)}%,{p(period - fade)}%{{opacity:0}}100%{{opacity:1}}"
                    if last else "0%,100%{opacity:1}")
        elif k == last:
            rows = (f"0%,{p(a)}%{{opacity:0}}{p(a + fade)}%,{p(period - 2 * fade)}%{{opacity:1}}"
                    f"{p(period - fade)}%,100%{{opacity:0}}")
        else:
            rows = (f"0%,{p(a)}%{{opacity:0}}{p(a + fade)}%,{p(b - fade)}%{{opacity:1}}"
                    f"{p(b)}%,100%{{opacity:0}}")
        base = "" if k == last else "opacity:0;"
        out.append(f"@keyframes {ns}-sq{k}{{{rows}}}.{ns} .{cls}{{{base}animation:{ns}-sq{k} {loop}}}")
    return "".join(out)


# ------------------------------------------------------------------ zamanlanmış hareketler
class Moves:
    """Döngü içinde belli bir anda olan küçük hareketler için sınıf ve keyframes üretir.

    Her (tür, an, süre) üçlüsü bir kez yazılır, aynısı yeniden kullanılır. Hareketler
    döngünün sonunda, çizim görünmezken (dip) başa döner; bu yüzden hareketli parçalar
    `dyn(...)` ile sarılmalıdır. Hareketsiz durum (animasyon kapalıyken) son durumdur.

    Türler:
      show   belirir                  hide   kaybolur (son durumda yoktur)
      pop    ortasından büyür         draw   çizgi kendini çizer (pathLength="1" ister)
      grow   tabandan yukarı büyür    growx  soldan sağa büyür
      drop   yukarıdan yerine oturur
    """

    BASE = {"show": "", "hide": " h0", "pop": " pp", "draw": " dr", "grow": " gr", "growx": " gx", "drop": ""}

    def __init__(self, ns, period, reset):
        self.ns, self.period, self.reset = ns, period, reset
        self.keys = {}

    def p(self, t):
        return pc(t / self.period * 100)

    def cls(self, kind, t, dur=0.35):
        key = (kind, round(t, 3), round(dur, 3))
        if key not in self.keys:
            self.keys[key] = f"k{len(self.keys)}"
        return self.keys[key] + self.BASE[kind]

    def base_css(self):
        ns = self.ns
        return (f".{ns} .dr{{stroke-dasharray:1 2}}.{ns} .pp{{transform-box:fill-box;transform-origin:50% 50%}}"
                f".{ns} .gr{{transform-box:fill-box;transform-origin:50% 100%}}"
                f".{ns} .gx{{transform-box:fill-box;transform-origin:0 50%}}.{ns} .h0{{opacity:0}}")

    def css(self):
        ns, p = self.ns, self.p
        r0, r1 = p(self.reset - 0.01), p(self.reset)
        loop = "var(--T) linear var(--d0) infinite backwards"
        out = []
        for (kind, t, dur), name in self.keys.items():
            a, b = p(t), p(t + dur)
            if kind == "show":
                rows = f"0%,{a}%{{opacity:0}}{b}%,{r0}%{{opacity:1}}{r1}%,100%{{opacity:0}}"
            elif kind == "hide":
                rows = f"0%,{a}%{{opacity:1}}{b}%,{r0}%{{opacity:0}}{r1}%,100%{{opacity:1}}"
            elif kind == "draw":
                rows = (f"0%,{a}%{{stroke-dashoffset:1.01;animation-timing-function:cubic-bezier(.45,0,.2,1)}}"
                        f"{b}%,{r0}%{{stroke-dashoffset:0}}{r1}%,100%{{stroke-dashoffset:1.01}}")
            elif kind == "drop":
                up = "transform:translateY(-18px);opacity:0"
                rows = (f"0%,{a}%{{{up};animation-timing-function:cubic-bezier(.3,0,.2,1)}}"
                        f"{b}%,{r0}%{{transform:none;opacity:1}}{r1}%,100%{{{up}}}")
            else:
                zero = {"pop": "scale(0)", "grow": "scaleY(0)", "growx": "scaleX(0)"}[kind]
                ease = "cubic-bezier(.3,1.5,.5,1)" if kind == "pop" else "cubic-bezier(.3,0,.2,1)"
                rows = (f"0%,{a}%{{transform:{zero};animation-timing-function:{ease}}}"
                        f"{b}%,{r0}%{{transform:none}}{r1}%,100%{{transform:{zero}}}")
            out.append(f"@keyframes {ns}-{name}{{{rows}}}.{ns} .{name}{{animation:{ns}-{name} {loop}}}")
        return "\n".join(out)


def dyn(*parts):
    """Her turda sönüp baştan başlayan parçaları sarar (.dyn sınıfına dip animasyonu verilir)."""
    return '<g class="dyn">' + "".join(parts) + "</g>"


def sibling(filename):
    """Aynı klasördeki başka bir üreteci modül olarak yükler; ölçüler iki çizimde ortak kalsın diye.

    Üreteçlerin adında tire olduğu için düz `import` ile alınamazlar. Yükleme dosya yazmaz
    (üreteçler SVG'yi yalnız doğrudan çalıştırılınca yazar) ama o üretecin `seed` çağrısı
    çalışır: çağıran üreteç kendi tohumunu yüklemeden sonra kurmalıdır.
    """
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    spec = importlib.util.spec_from_file_location(os.path.splitext(filename)[0].replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ SVG parçaları
def draw_path(cls, d, delay, t=0.9):
    """Açılışta kendini çizen çizgi."""
    return f'<path class="{cls} draw" pathLength="1" d="{d}" style="--d:{pc(delay)}s;--t:{pc(t)}s"/>'


def text(x, y, tr, cls, en=None, extra=""):
    """Metin. İngilizce karşılığı verilirse js/motion.js İngilizce sayfada onu yazar."""
    data = f' data-en="{en}"' if en else ""
    return f'<text class="{cls}" x="{f(x)}" y="{f(y)}"{data}{extra}>{tr}</text>'


def svg_open(ns, w, h, par="xMidYMid meet"):
    return (f'<svg class="{ns}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'preserveAspectRatio="{par}" aria-hidden="true" focusable="false">')


def write(path, svg):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg + "\n")
    print(f"{path}: {len(svg) / 1024:.1f} KB")
