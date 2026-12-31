/*! texto-animado.js · 37 efectos de texto · código propio, sin dependencias · MIT
   HTML:  <h1 data-ta="wave">Texto</h1>   (se anima al verse en pantalla)
   Opciones: data-ta-on="view|load|hover"  data-ta-loop="4000"  data-ta-to="Palabra2|Palabra3"
   JS:    TA.play(el,'decode')  ·  TA.set(el,'S/ 32.50','odometer')  ·  TA.stop(el)  ·  TA.init(raiz)
   Respeta prefers-reduced-motion (y la clase .ta-reduce en <html>): deja el texto quieto. */
(function (w, d) {
  'use strict';
  if (w.TA) return;
  var SEG = w.Intl && Intl.Segmenter ? new Intl.Segmenter(undefined, { granularity: 'grapheme' }) : null;
  var graf = function (s) { return SEG ? Array.from(SEG.segment(s), function (x) { return x.segment; }) : Array.from(s); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };
  var mq = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  var reduced = function () { return mq.matches || d.documentElement.classList.contains('ta-reduce'); };
  var rnd = function (a, b) { return a + Math.random() * (b - a); };
  var px = function (el) { return parseFloat(getComputedStyle(el).fontSize) || 16; };

  // Temporizadores que se pueden cancelar juntos
  function timers() {
    var t = [], r = [];
    return {
      to: function (f, ms) { t.push(setTimeout(f, ms)); },
      iv: function (f, ms) { t.push(setInterval(f, ms)); },
      raf: function (f) { r.push(requestAnimationFrame(f)); },
      stop: function () { t.forEach(clearTimeout); r.forEach(cancelAnimationFrame); t = []; r = []; }
    };
  }

  // Filtros SVG para gooey y boil (se agregan una sola vez)
  function defs() {
    if (d.getElementById('ta-defs')) return;
    var s = d.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.id = 'ta-defs'; s.setAttribute('aria-hidden', 'true');
    s.setAttribute('style', 'position:absolute;width:0;height:0;overflow:hidden');
    var b = '';
    for (var i = 1; i < 4; i++) b += '<filter id="ta-b' + i + '"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="' + i * 7 + '"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter>';
    s.innerHTML = '<filter id="ta-goo"><feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 255 -140"/></filter>' + b;
    d.body.appendChild(s);
  }

  // Divide el texto en palabras y letras (respeta emojis y tildes). El texto real queda para lectores de pantalla.
  function split(el, text) {
    if (text == null) text = el.hasAttribute('data-ta-text') ? el.getAttribute('data-ta-text') : el.textContent;
    text = String(text).replace(/\s+/g, ' ').trim();
    el.setAttribute('data-ta-text', text);
    var i = 0;
    var vis = text.split(' ').map(function (wd) {
      var h = '<span class="ta-w">' + graf(wd).map(function (c) { return '<span class="ta-c" style="--i:' + (i++) + '">' + esc(c) + '</span>'; }).join('') + '</span>';
      i++; return h;
    }).join(' ');
    var pal = el.getAttribute('data-ta-por') === 'palabra';
    if (el._taOf) { el._taOf = null; }
    el.innerHTML = '<span class="ta-sr">' + esc(text) + '</span><span class="ta-v" aria-hidden="true">' + vis + '</span>';
    el.style.setProperty('--n', Math.max(1, i - 1));
    el.classList.add('ta');
    // data-ta-por="palabra": las letras de una palabra entran juntas
    if (pal) Array.prototype.forEach.call(el.querySelectorAll('.ta-w'), function (p, k) { Array.prototype.forEach.call(p.children, function (c) { c.style.setProperty('--i', k * 1.5); }); });
    return chars(el);
  }
  var chars = function (el) { return Array.prototype.slice.call(el.querySelectorAll('.ta-v .ta-c')); };
  var fixW = function (cs) { cs.forEach(function (c) { c.style.width = c.getBoundingClientRect().width + 'px'; c.style.textAlign = 'center'; }); };
  var unfixW = function (cs) { cs.forEach(function (c) { c.style.width = ''; c.style.textAlign = ''; }); };
  var words = function (el, o) {
    var to = o.to != null ? o.to : el.getAttribute('data-ta-to');
    var first = el.getAttribute('data-ta-text');
    var list = (to || '').split('|').filter(Boolean);
    if (list.length) return { w: [first].concat(list), loop: true };
    if (el._taPrev && el._taPrev !== first) return { w: [el._taPrev, first], loop: false };
    return null;
  };

  // ---------- Efectos con JS ----------
  function decode(el, cs) {
    var t = timers(), G = '!<>-_\\/[]{}=+*^?#01', fin = cs.map(function (c) { return c.textContent; }), f = 0;
    fixW(cs);
    t.iv(function () {
      var done = true;
      cs.forEach(function (c, i) {
        if (f >= i * 3 + 8) { c.textContent = fin[i]; c.classList.remove('ta-x'); }
        else { done = false; c.textContent = G[Math.random() * G.length | 0]; c.classList.add('ta-x'); }
      });
      f++; if (done) { t.stop(); unfixW(cs); }
    }, 45);
    return function () { t.stop(); cs.forEach(function (c, i) { c.textContent = fin[i]; c.classList.remove('ta-x'); }); unfixW(cs); };
  }

  function flap(el, cs) {
    var t = timers(), A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', fin = cs.map(function (c) { return c.textContent; }), f = 0;
    fixW(cs);
    var tick = function (c, s) { c.textContent = s; c.className = 'ta-c ' + (f % 2 ? 'ta-fa' : 'ta-fb'); };
    t.iv(function () {
      var done = true;
      cs.forEach(function (c, i) {
        if (f >= 4 + i * 2) { if (c.textContent !== fin[i]) tick(c, fin[i]); }
        else { done = false; tick(c, A[Math.random() * 36 | 0]); }
      });
      f++; if (done) t.stop();
    }, 70);
    return function () { t.stop(); cs.forEach(function (c, i) { c.textContent = fin[i]; c.className = 'ta-c'; }); unfixW(cs); };
  }

  function odoPre(el, cs) {
    var prev = graf(el._taPrev || ''), off = prev.length - cs.length;
    cs.forEach(function (c, i) {
      var ch = c.textContent; if (!/^\d$/.test(ch)) return;
      var p = prev[i + off]; p = /^\d$/.test(p || '') ? +p : 0;
      c.setAttribute('data-d', ch);
      c.innerHTML = '<span class="ta-od">' + '01234567890123456789'.split('').map(function (x) { return '<span>' + x + '</span>'; }).join('') + '</span>';
      c.firstChild.style.transform = 'translateY(' + (-p * 1.15) + 'em)';
    });
  }
  function odo(el, cs) {
    cs.forEach(function (c) { var s = c.firstChild; if (s && s.className === 'ta-od') s.style.transform = 'translateY(' + (-(+c.getAttribute('data-d') + 10) * 1.15) + 'em)'; });
    return function () { cs.forEach(function (c) { if (c.hasAttribute('data-d')) c.textContent = c.getAttribute('data-d'); }); };
  }

  function goo(el, cs, o) {
    var W = words(el, o); if (!W) return null;
    defs();
    var t = timers(), v = el.querySelector('.ta-v'), wrap = d.createElement('span');
    wrap.className = 'ta-gg'; wrap.setAttribute('aria-hidden', 'true'); wrap.innerHTML = '<span></span><span></span>';
    v.style.display = 'none'; el.appendChild(wrap);
    var A = wrap.children[0], B = wrap.children[1], k = 0, t0 = 0, morph = false, HOLD = 1500, M = 1000;
    var bl = function (f) { return Math.min(8 / f - 8, 100); };
    A.textContent = W.w[0];
    var end = function () { t.stop(); wrap.remove(); v.style.display = ''; };
    var step = function (ts) {
      if (!t0) t0 = ts; var e = ts - t0;
      if (!morph) {
        if (e >= (W.loop || k > 0 ? HOLD : 0)) {
          if (!W.loop && k > 0) return end();
          morph = true; t0 = ts; B.textContent = W.w[(k + 1) % W.w.length]; wrap.style.filter = 'url(#ta-goo)';
        }
      } else {
        var f = Math.min(1, e / M), g = 1 - f;
        B.style.filter = 'blur(' + bl(f) + 'px)'; B.style.opacity = Math.pow(f, .4);
        A.style.filter = 'blur(' + bl(g) + 'px)'; A.style.opacity = Math.pow(g, .4);
        if (f >= 1) {
          k = (k + 1) % W.w.length; A.textContent = B.textContent; A.style.filter = ''; A.style.opacity = 1;
          B.textContent = ''; wrap.style.filter = ''; morph = false; t0 = ts;
        }
      }
      t.raf(step);
    };
    t.raf(step);
    return end;
  }

  function retype(el, cs, o) {
    var W = words(el, o); if (!W) return null;
    var t = timers(), v = el.querySelector('.ta-v'), k = 0;
    var put = function (s) { v.innerHTML = '<span class="ta-w">' + graf(s).map(function (c) { return '<span class="ta-c">' + esc(c) + '</span>'; }).join('') + '</span>'; };
    var typeIt = function (arr, j) {
      put(arr.slice(0, j).join(''));
      if (j < arr.length) return t.to(function () { typeIt(arr, j + 1); }, 85);
      if (W.loop || k < W.w.length - 1) cycle();
    };
    var cycle = function () {
      t.to(function () {
        el.classList.add('ta-sel');
        t.to(function () { el.classList.remove('ta-sel'); k = (k + 1) % W.w.length; typeIt(graf(W.w[k]), 0); }, 550);
      }, W.loop ? 1400 : 300);
    };
    put(W.w[0]); cycle();
    return function () { t.stop(); el.classList.remove('ta-sel'); split(el); };
  }

  function varsPre(kind) {
    return function (el, cs) {
      var fs = px(el);
      if (kind === 'shuffle') {
        var xs = cs.map(function (c) { return c.getBoundingClientRect().left; });
        var p = cs.map(function (_, i) { return i; }).sort(function () { return Math.random() - .5; });
        cs.forEach(function (c, i) { c.style.setProperty('--x', (xs[p[i]] - xs[i]) + 'px'); c.style.setProperty('--y', rnd(-.7, .7) * fs + 'px'); });
      } else cs.forEach(function (c) {
        c.style.setProperty('--x', rnd(-1.5, 1.5) * fs + 'px');
        c.style.setProperty('--y', (kind === 'fall' ? rnd(.8, 2) : rnd(-1.5, 1.5)) * fs + 'px');
        c.style.setProperty('--r', rnd(-120, 120) + 'deg');
        c.style.setProperty('--dl', rnd(0, 400) + 'ms');
      });
    };
  }

  // Lienzo sobre el texto, con cada letra dibujada en su sitio
  function canvas(el, cs) {
    var R = el.getBoundingClientRect(), st = getComputedStyle(el), fs = px(el), pad = fs * .8, dpr = Math.min(2, w.devicePixelRatio || 1);
    var W = R.width + pad * 2, H = R.height + pad * 2, cv = d.createElement('canvas');
    cv.className = 'ta-cv'; cv.setAttribute('aria-hidden', 'true');
    cv.width = Math.ceil(W * dpr); cv.height = Math.ceil(H * dpr);
    cv.style.cssText = 'width:' + W + 'px;height:' + H + 'px;left:' + (-pad - el.clientLeft) + 'px;top:' + (-pad - el.clientTop) + 'px';
    var x = cv.getContext('2d');
    var draw = function (ctx, s) {
      ctx.save(); ctx.scale(s, s); ctx.font = st.fontWeight + ' ' + st.fontSize + ' ' + st.fontFamily; ctx.fillStyle = st.color; ctx.textBaseline = 'alphabetic';
      var m = ctx.measureText('M'), asc = m.fontBoundingBoxAscent || fs * .8, des = m.fontBoundingBoxDescent || fs * .2;
      cs.forEach(function (c) {
        var r = c.getBoundingClientRect();
        ctx.fillText(c.textContent, r.left - R.left + pad, r.top - R.top + pad + (r.height - asc - des) / 2 + asc);
      });
      ctx.restore();
    };
    el.appendChild(cv);
    return { cv: cv, x: x, W: W, H: H, dpr: dpr, fs: fs, draw: draw, color: st.color };
  }

  function particles(el, cs) {
    var t = timers(), C = canvas(el, cs), x = C.x, dpr = C.dpr;
    x.clearRect(0, 0, C.cv.width, C.cv.height); C.draw(x, dpr);
    var img = x.getImageData(0, 0, C.cv.width, C.cv.height).data, step = Math.max(2, Math.round(C.fs / 24 * dpr)), P = [];
    for (var y = 0; y < C.cv.height; y += step) for (var i = 0; i < C.cv.width; i += step) {
      if (img[(y * C.cv.width + i) * 4 + 3] > 120) P.push({ tx: i, ty: y, sx: rnd(-.2, 1.2) * C.cv.width, sy: rnd(-.4, 1.4) * C.cv.height, dl: Math.random() * .35, a: Math.random() < .18 });
    }
    var acc = getComputedStyle(el).getPropertyValue('--ta-acc').trim() || '#ff2e7e', t0 = 0, D = 1500;
    el.classList.add('ta-busy');
    var end = function () { t.stop(); C.cv.remove(); el.classList.remove('ta-busy'); };
    var frame = function (ts) {
      if (!t0) t0 = ts; var p = (ts - t0) / D;
      x.clearRect(0, 0, C.cv.width, C.cv.height);
      P.forEach(function (q) {
        var k = Math.max(0, Math.min(1, (p - q.dl) / (1 - .35))), e = 1 - Math.pow(1 - k, 3);
        x.fillStyle = q.a && k < 1 ? acc : C.color;
        x.fillRect(q.sx + (q.tx - q.sx) * e, q.sy + (q.ty - q.sy) * e, step * .85, step * .85);
      });
      if (p < 1) t.raf(frame); else end();
    };
    t.raf(frame);
    return end;
  }

  function pixelate(el, cs) {
    var t = timers(), C = canvas(el, cs), big = d.createElement('canvas'), sm = d.createElement('canvas');
    big.width = C.cv.width; big.height = C.cv.height; C.draw(big.getContext('2d'), C.dpr);
    var L = [.45, .32, .22, .14, .08, .04], n = 0;
    el.classList.add('ta-busy');
    var end = function () { t.stop(); C.cv.remove(); el.classList.remove('ta-busy'); };
    var tick = function () {
      if (n >= L.length) return end();
      var b = Math.max(1, C.fs * L[n] * C.dpr), sw = Math.max(1, Math.ceil(big.width / b)), sh = Math.max(1, Math.ceil(big.height / b));
      sm.width = sw; sm.height = sh; var s = sm.getContext('2d'); s.drawImage(big, 0, 0, sw, sh);
      C.x.clearRect(0, 0, big.width, big.height); C.x.imageSmoothingEnabled = false; C.x.drawImage(sm, 0, 0, sw, sh, 0, 0, sw * b, sh * b);
      n++; t.to(tick, 140);
    };
    tick();
    return end;
  }

  function ring(el, cs) {
    var t = timers(), R = el.querySelector('.ta-v').getBoundingClientRect(), fs = px(el), n = cs.length;
    var cx = R.left + R.width / 2, cy = R.top + R.height / 2, rad = Math.max(fs * .95, n * fs * .62 / (2 * Math.PI));
    var pos = cs.map(function (c) { var r = c.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
    var t0 = 0, D = 4200, ease = function (k) { return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
    var frame = function (ts) {
      if (!t0) t0 = ts; var p = Math.min(1, (ts - t0) / D);
      var k = p < .2 ? ease(p / .2) : p > .8 ? ease((1 - p) / .2) : 1, rot = Math.PI * 2 * .75 * ease(Math.max(0, Math.min(1, (p - .1) / .8)));
      cs.forEach(function (c, i) {
        var a = i / n * Math.PI * 2 + rot, dx = cx + rad * Math.sin(a) - pos[i][0], dy = cy - rad * Math.cos(a) - pos[i][1];
        c.style.transform = 'translate(' + dx * k + 'px,' + dy * k + 'px) rotate(' + a * k + 'rad)';
      });
      if (p < 1) t.raf(frame); else end();
    };
    var end = function () { t.stop(); cs.forEach(function (c) { c.style.transform = ''; }); };
    t.raf(frame);
    return end;
  }

  // 37 tachar: raya sobre el precio anterior, se achica y entra el nuevo. Al terminar quedan los dos.
  function tachar(el, o, quieto) {
    var W = words(el, o || {}); if (!W || W.w.length < 2) return null;
    if (el._taOf) el._taOf();
    var v = el.querySelector('.ta-v'), sr = el.querySelector('.ta-sr'), antes = W.w[0], ahora = W.w[1], of = d.createElement('span');
    of.className = 'ta-of' + (quieto ? '' : ' ta-of-on'); of.setAttribute('aria-hidden', 'true');
    of.innerHTML = '<span class="ta-viejo">' + esc(antes) + '</span><span class="ta-nuevo">' + esc(ahora) + '</span>';
    v.style.display = 'none'; el.appendChild(of);
    if (sr) sr.textContent = 'Antes ' + antes + ', ahora ' + ahora;
    var end = function () { of.remove(); v.style.display = ''; el._taOf = null; };
    el._taOf = end; el._taQuieto = function () { of.classList.remove('ta-of-on'); };
    return end;
  }

  // Tabla de efectos. loop: se repite solo. pre: prepara antes de arrancar. run: anima con JS.
  var L = { loop: true }, O = {};
  var FX = {
    typewriter: O, decode: { run: decode }, wave: L, glitch: L, shine: L, splitflap: { run: flap },
    blur: O, rise: O, stretch: L, outline: O, odometer: { pre: odoPre, run: odo }, gooey: { run: goo, loop: true },
    drop: O, pop: O, flip: O, fold: O, tracking: O, marker: O,
    squiggle: L, block: O, shuffle: { pre: varsPre('shuffle') }, boil: { loop: true, pre: defs }, neon: O, fallapart: { pre: varsPre('fall') },
    converge: { pre: varsPre('conv') }, particles: { run: particles }, swing: L, weight: L, skew: L, extrude: L,
    pixelate: { run: pixelate }, retype: { run: retype, loop: true }, hop: L, split: L, echo: L, ring: { run: ring },
    tachar: { run: function (el, cs, o) { return tachar(el, o); }, quieto: function (el, o) { return tachar(el, o, true); } }
  };

  function stop(el) {
    if (el._taStop) { try { el._taStop(); } catch (e) { } }
    el._taStop = null;
    if (el._taFx) el.classList.remove('ta-' + el._taFx);
    el.classList.remove('ta-on', 'ta-busy', 'ta-sel');
  }

  function play(el, name, o) {
    o = o || {};
    name = name || el.getAttribute('data-ta');
    var fx = FX[name]; if (!fx) return;
    stop(el);
    if (o.text != null || !el.hasAttribute('data-ta-text')) split(el, o.text);
    if (reduced()) { if (fx.quieto) el._taStop = fx.quieto(el, o); return; }
    var cs = chars(el);
    el._taFx = name; el.classList.add('ta-' + name);
    if (fx.pre) fx.pre(el, cs, o);
    void el.offsetWidth;
    el.classList.add('ta-on');
    if (fx.run) el._taStop = fx.run(el, cs, o) || null;
  }

  // Cambia el texto y lo anima (precios, estados, contadores)
  function set(el, text, name, o) {
    el._taPrev = el.getAttribute('data-ta-text');
    o = o || {}; o.text = text;
    play(el, name || el._taFx || el.getAttribute('data-ta'), o);
  }

  var io = 'IntersectionObserver' in w ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); start(e.target); } });
  }, { threshold: .35 }) : null;

  function start(el) {
    play(el);
    var ms = +el.getAttribute('data-ta-loop');
    var fx = FX[el.getAttribute('data-ta')];
    if (ms > 0 && fx && !fx.loop && !el._taLoop) el._taLoop = setInterval(function () { if (!reduced() && !d.hidden) play(el); }, ms);
  }

  function init(root) {
    root = root || d;
    var list = root.querySelectorAll ? root.querySelectorAll('[data-ta]') : [];
    if (root.hasAttribute && root.hasAttribute('data-ta')) list = [root].concat(Array.prototype.slice.call(list));
    Array.prototype.forEach.call(list, function (el) {
      if (el._taInit) return; el._taInit = 1;
      split(el);
      if (el.getAttribute('data-ta') === 'tachar' && el.getAttribute('data-ta-to')) el.querySelector('.ta-sr').textContent = 'Antes ' + el.getAttribute('data-ta-text') + ', ahora ' + el.getAttribute('data-ta-to').split('|')[0];
      var name = el.getAttribute('data-ta'), on = el.getAttribute('data-ta-on') || 'view';
      if (!reduced() && FX[name] && !FX[name].run) el.classList.add('ta-' + name);
      if (on === 'load') start(el);
      else if (on === 'hover') {
        var host = el.closest('a,button,[role=button]') || el, go = function () { play(el); };
        host.addEventListener('pointerenter', go); host.addEventListener('focus', go);
      } else if (io) io.observe(el); else start(el);
    });
  }

  if (mq.addEventListener) mq.addEventListener('change', function () { if (mq.matches) Array.prototype.forEach.call(d.querySelectorAll('.ta'), function (el) { if (el._taOf) el._taQuieto(); else stop(el); }); });

  var api = { init: init, play: play, set: set, stop: stop, split: split, reduced: reduced, effects: Object.keys(FX), info: FX };
  w.TA = w.TextoAnimado = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
  var me = d.currentScript;
  if (!(me && me.hasAttribute('data-manual'))) {
    if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { init(); }); else init();
  }
})(window, document);
