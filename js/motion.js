/* ============================================================
   Motion figures
   <figure class="motion" data-motion="/motion/dosya.svg"> yuvalarına
   SVG'yi satır içi gömer (tema renklerini sayfadan alabilsin diye),
   yeterince görününce oynatır, ekrandan çıkınca duraklatır.

   Ziyaretçi şekle tıklayarak ya da dokunarak, klavyeyle de köşedeki
   düğmeden animasyonu durdurup yeniden oynatabilir.

   SVG içindeki data-en taşıyan metinler İngilizce sayfada o değerle
   değiştirilir; böylece iki dil aynı dosyayı kullanır.
   ============================================================ */
(function () {
  'use strict';

  var supportsIO = 'IntersectionObserver' in window;
  var isEn = /^en/i.test(document.documentElement.lang || '');
  var reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  var PLAY_AT = 0.6;       // şeklin beşte üçü göründüğünde oynamaya başlar
  var FILL_AT = 0.85;      // ekrandan uzun şekil: ekranın bu kadarını doldurduğunda
  var HEADER_WAIT = 650;   // başlık bloğu yerine otururken başlık animasyonu bu kadar bekler (ms)
  var bootTime = Date.now();

  var LABELS = isEn
    ? { pause: 'Pause animation', play: 'Play animation' }
    : { pause: 'Animasyonu durdur', play: 'Animasyonu oynat' };

  var ICONS = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    + '<path class="i-pause" d="M9.5 7.5v9M14.5 7.5v9"/>'
    + '<path class="i-play" d="M9.5 7.2l7.3 4.8-7.3 4.8z"/></svg>';

  // Yakına gelince yükle
  var loadObserver = supportsIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      loadObserver.unobserve(entry.target);
      load(entry.target);
    });
  }, { rootMargin: '600px 0px' }) : null;

  // Yeterince görününce oynat, tamamen çıkınca durdur
  var steps = [];
  for (var i = 0; i <= 20; i++) steps.push(i / 20);

  function needed(entry) {
    var view = entry.rootBounds ? entry.rootBounds.height : window.innerHeight;
    var height = entry.boundingClientRect.height || 1;
    return Math.min(PLAY_AT, FILL_AT * view / height);
  }

  var playObserver = supportsIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      var fig = entry.target._motionFigure;
      if (!fig) return;
      if (!entry.isIntersecting) fig._motion.seen = false;
      else if (entry.intersectionRatio >= needed(entry)) fig._motion.seen = true;
      else return;
      apply(fig);
    });
  }, { threshold: steps }) : null;

  // Bir şekil üç nedenle durur: ekranda değildir (seen), başlığın oturmasını
  // bekliyordur (wait) ya da ziyaretçi durdurmuştur (held).
  function apply(fig) {
    var state = fig._motion;
    var playing = state.seen && !state.wait && !state.held;
    fig.classList.toggle('is-paused', !playing);
    fig.classList.toggle('is-held', state.held);
    if (state.button) {
      var label = state.held ? LABELS.play : LABELS.pause;
      state.button.setAttribute('aria-label', label);
      state.button.title = label;
    }
    if (playing) startCounting();
  }

  function localize(root) {
    if (!isEn) return;
    Array.prototype.forEach.call(root.querySelectorAll('[data-en]'), function (el) {
      el.textContent = el.getAttribute('data-en');
    });
  }

  // Sayaçlar: data-count taşıyan metinler, CSS animasyonunun yürüttüğü
  // --motion-count değerini gösterir. Sayının zaman içindeki seyri SVG'nin
  // kendi keyframe'lerinde durur; burada yalnızca ekrana yazılır.
  var counters = [];
  var counting = false;

  function count() {
    var active = false;
    counters.forEach(function (c) {
      if (c.fig.classList.contains('is-paused')) return;
      active = true;
      var value = Math.round(parseFloat(getComputedStyle(c.el).getPropertyValue('--motion-count')));
      if (isNaN(value) || value === c.last) return;
      c.last = value;
      c.el.textContent = value.toLocaleString(isEn ? 'en-US' : 'tr-TR');
    });
    if (active) requestAnimationFrame(count); else counting = false;
  }

  function startCounting() {
    if (counting || !counters.length) return;
    counting = true;
    requestAnimationFrame(count);
  }

  function collectCounters(fig, root) {
    Array.prototype.forEach.call(root.querySelectorAll('[data-count]'), function (el) {
      counters.push({ fig: fig, el: el, last: null });
    });
  }

  // Durdur / oynat: şeklin tamamı tıklanır; köşedeki düğme klavye ve ekran okuyucu içindir
  function addToggle(fig, frame) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'motion-toggle';
    button.innerHTML = ICONS;
    frame.appendChild(button);
    fig._motion.button = button;
    frame.addEventListener('click', function () {
      fig._motion.held = !fig._motion.held;
      apply(fig);
    });
  }

  // Başlık animasyonu, başlık bloğu yerine oturduktan sonra başlar
  function holdHeader(fig) {
    var left = HEADER_WAIT - (Date.now() - bootTime);
    if (left <= 0) return;
    fig._motion.wait = true;
    setTimeout(function () {
      fig._motion.wait = false;
      apply(fig);
    }, left);
  }

  function load(fig) {
    var src = fig.getAttribute('data-motion');
    var frame = fig.querySelector('.motion-frame');
    if (!frame) {
      frame = document.createElement('div');
      frame.className = 'motion-frame';
      fig.insertBefore(frame, fig.firstChild);
    }
    fetch(src)
      .then(function (res) {
        if (!res.ok) throw new Error(res.status);
        return res.text();
      })
      .then(function (svg) {
        var art = document.createElement('div');
        art.className = 'motion-art';
        art.innerHTML = svg;
        localize(art);

        // Erişilebilir ad çizime taşınır; yoksa figürün içindeki düğme ekran okuyucudan saklanırdı
        var label = fig.getAttribute('aria-label');
        if (label) {
          art.setAttribute('role', 'img');
          art.setAttribute('aria-label', label);
        }
        fig.removeAttribute('role');
        fig.removeAttribute('aria-label');

        // Ekrana girene kadar başlamasın: açılış çizimi görülmeden bitmesin
        fig._motion = { seen: !playObserver, wait: false, held: false, button: null };
        if (!reduced && fig.classList.contains('motion--header')) holdHeader(fig);
        apply(fig);

        frame.textContent = '';
        frame.appendChild(art);
        collectCounters(fig, art);
        if (!reduced) addToggle(fig, frame);
        apply(fig);
        if (playObserver) {
          frame._motionFigure = fig;
          playObserver.observe(frame);
        }
      })
      .catch(function () { fig.hidden = true; });
  }

  function boot() {
    var figs = document.querySelectorAll('[data-motion]:not([data-motion-ready])');
    Array.prototype.forEach.call(figs, function (fig) {
      fig.setAttribute('data-motion-ready', '');
      // İlk ekrandakiler (başlık animasyonu) beklemeden yüklenir
      var nearTop = fig.getBoundingClientRect().top < window.innerHeight * 1.5;
      if (nearTop || !loadObserver) load(fig); else loadObserver.observe(fig);
    });
  }

  boot();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  }
})();
