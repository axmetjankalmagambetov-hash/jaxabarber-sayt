/* "Motion" salon page: the clipper image sequence on a canvas fixed behind the whole page, scrubbed by scroll.

   The drawing itself lives in static/clipper.js: in a Worker with an OffscreenCanvas when the browser can (so nothing
   on the main thread can freeze it), on the main thread otherwise. This file only measures the page (on resize and
   layout changes, never per frame), turns the scroll into a progress number and posts it, and drives the DOM bits:
   the hero beats, the booking bar, the top bar, the loading line.
   Per scroll frame: one scroll read, then writes only (beat opacity, class toggles); no layout reads in the loop.
   No JS / reduced motion / save-data / no createImageBitmap: the page stays a normal static page (see motion.css). */
(function () {
  "use strict";
  var doc = document, root = doc.documentElement, body = doc.body;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var conn = navigator.connection || {};
  var track = doc.getElementById("hero"), canvas = doc.getElementById("seq");

  if (reduce || conn.saveData || !track || !canvas || !canvas.getContext || !window.createImageBitmap) { return; }

  var total = parseInt(body.getAttribute("data-frames"), 10) || 0, base = body.getAttribute("data-base");
  var version = body.getAttribute("data-v") || "";
  if (!total || !base) { return; }
  root.classList.add("js");

  var load = doc.getElementById("load"), fab = doc.getElementById("fab"), bar = doc.getElementById("mtop");
  var finalCall = doc.querySelector(".final__title") || doc.getElementById("final"), cards = [];  /* the clipper rides above the final title */  /* no cards over the clipper any more (Fade, 2026-12-10) */
  var beats = [].slice.call(doc.querySelectorAll(".beat")).map(function (el) {
    return { el: el, from: parseFloat(el.getAttribute("data-from")), to: parseFloat(el.getAttribute("data-to")), o: -1, on: null };
  });
  var trackTop = 0, span = 1, finalDocTop = 1e9, viewH = window.innerHeight;
  var send = function () {}, lastFrame = 0, scheduled = false, fabOn = null, solid = null, underFab = [];
  /* the signature: the blade line crosses the name over the first 55% of the hero, on the same number as the frames */
  var name = doc.getElementById("name"), bladeX = -1, bladeO = -1, resting = null;

  function clamp(x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
  function now() { return window.performance && performance.now ? performance.now() : Date.now(); }
  function phone() { return window.innerWidth <= 760; }
  /* a finger, not the width, decides how the clipper moves: a phone held sideways (844 x 390) is still a phone */
  var touch = !!(window.matchMedia && window.matchMedia("(pointer: coarse)").matches);

  /* ---- the renderer: a worker when possible ---- */
  function sizes() {
    var small = phone();
    return { width: canvas.clientWidth, height: canvas.clientHeight, phone: small, touch: touch || small,
             ratio: Math.min(window.devicePixelRatio || 1, small || touch ? 1.5 : 2) };
  }

  var query = new URLSearchParams(location.search);
  var legacy = query.get("harakat") === "eski", overlay = null;
  if (query.get("fps") === "1") {  /* ?fps=1: numbers for the owner's phone (nothing of this runs without it) */
    overlay = doc.createElement("pre");
    overlay.setAttribute("aria-hidden", "true");
    overlay.style.cssText = "position:fixed;z-index:99;left:8px;top:120px;margin:0;padding:8px 10px;border-radius:10px;"
      + "font:600 12px/1.45 ui-monospace,Consolas,monospace;color:#fff;background:rgba(0,0,0,.78);pointer-events:none;";
    overlay.textContent = "fps: surib koʻring";
    body.appendChild(overlay);
  }

  function onRenderer(m) {
    if (m.type === "stats" && overlay) {
      overlay.textContent = "kadr/s  " + m.fps + "\ntushgan " + m.dropped + "\nxira %  " + m.fallback
        + "\ntiniq   " + m.decoded + " (" + m.set + ")\nxotira  " + m.mb + " MB\nharakat " + m.mode
        + "\noqim    " + (root.getAttribute("data-renderer") || "?");
    }
    if (m.type === "progress" && load) {
      load.style.width = (m.loaded / m.total * 100) + "%";
      if (m.loaded >= m.total) { load.style.opacity = "0"; }
    }
  }

  function startRenderer() {
    var init = sizes();
    init.type = "init"; init.base = base; init.total = total; init.version = version;
    init.legacy = legacy; init.stats = !!overlay; init.memory = navigator.deviceMemory || 0;
    init.p = progress(window.pageYOffset);
    var src = "/static/clipper.js" + (version ? "?v=" + version : "");
    if (canvas.transferControlToOffscreen && window.Worker) {
      try {
        var worker = new Worker(src), offscreen = canvas.transferControlToOffscreen();
        init.canvas = offscreen;
        worker.onmessage = function (event) { onRenderer(event.data); };
        worker.postMessage(init, [offscreen]);
        send = function (m) { worker.postMessage(m); };
        root.setAttribute("data-renderer", "worker");
        return;
      } catch (e) { /* fall through to the main thread */ }
    }
    var script = doc.createElement("script");
    script.src = src;
    script.onload = function () {
      var renderer = window.NavbatClipper.create(canvas, init, onRenderer);
      send = function (m) { if (renderer[m.type]) { renderer[m.type](m); } };
      root.setAttribute("data-renderer", "main");
      resting = null;  /* the pause / resume state is sent again to the renderer that exists now */
      update();
    };
    doc.head.appendChild(script);
  }

  /* ---- measure once per layout change, never per frame ---- */
  function measure() {
    var y = window.pageYOffset;
    viewH = window.innerHeight;
    trackTop = track.getBoundingClientRect().top + y;
    span = Math.max(1, track.offsetHeight - viewH);
    finalDocTop = finalCall ? finalCall.getBoundingClientRect().top + y : 1e9;
  }

  /* 0..1 over the hero, then it keeps growing down the page */
  function progress(y) {
    var p = (y - trackTop) / span;
    return p < 0 ? 0 : p;
  }

  function update() {
    scheduled = false;
    lastFrame = now();
    var y = window.pageYOffset, p = progress(y), finalTop = finalDocTop - y;
    send({ type: "state", p: p, finalTop: finalTop, input: true });
    for (var i = 0; i < beats.length; i++) {
      var b = beats[i], o = clamp(Math.min((p - b.from) / 0.05, (b.to - p) / 0.05));
      if (Math.abs(o - b.o) > 0.002) { b.o = o; b.el.style.setProperty("--o", o.toFixed(3)); }
      var on = o > 0.5;
      if (on !== b.on) { b.on = on; b.el.classList.toggle("is-on", on); }
    }
    if (fab) {  /* hidden while another booking button is on screen: the hero's first screen, the last beat, the final call */
      var show = finalTop > viewH * 0.8 && ((p > 0.14 && p < 0.74) || p >= 1.08) && !underFab.length;
      if (show !== fabOn) { fabOn = show; fab.classList.toggle("is-on", show); }
    }
    if (bar && (p >= 1) !== solid) { solid = p >= 1; bar.classList.toggle("is-solid", solid); }
    if (name) {
      var x = Math.round(clamp(p / 0.55) * 1000) / 10, edge = Math.min(x, 100 - x);
      var o = Math.round(clamp(edge / 4) * 100) / 100;
      if (x !== bladeX) { bladeX = x; name.style.setProperty("--x", x); }
      if (o !== bladeO) { bladeO = o; name.style.setProperty("--blade", o); }
    }
    /* below the hero the page is solid black over the clipper: the renderer sleeps until the final call comes near */
    var away = p > 1.15 && finalTop > viewH * 1.4;
    if (away !== resting) { resting = away; send({ type: away ? "pause" : "resume" }); }
  }

  /* safety net: anything on screen is shown even if an IntersectionObserver callback never came (in-app browsers);
     it runs when the scroll settles, not per frame */
  function sweep() {
    var pending = doc.querySelectorAll(".rise:not(.is-in), .sec:not(.is-in)");
    for (var i = 0; i < pending.length; i++) {
      var r = pending[i].getBoundingClientRect();
      if (r.top < window.innerHeight && r.bottom > 0) { pending[i].classList.add("is-in"); }
    }
  }

  /* animation frames can stall (an in-app browser under load): then update straight from the scroll event */
  var settle = 0;
  function onScroll() {
    if (!scheduled) { scheduled = true; window.requestAnimationFrame(update); }
    if (now() - lastFrame > 250) { update(); }
    clearTimeout(settle);
    settle = setTimeout(sweep, 200);
  }

  function relayout() { measure(); update(); }

  /* a booking button of the page itself in the bottom quarter (where the bar sits): the bar steps aside */
  if (fab && "IntersectionObserver" in window) {
    var below = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        var at = underFab.indexOf(entry.target);
        if (entry.isIntersecting && at < 0) { underFab.push(entry.target); }
        if (!entry.isIntersecting && at >= 0) { underFab.splice(at, 1); }
      });
      if (!scheduled) { scheduled = true; window.requestAnimationFrame(update); }
    }, { rootMargin: "-75% 0px 0px 0px" });
    [].slice.call(doc.querySelectorAll('[data-e="book"]:not(.fab), .svc__go')).forEach(function (el) { below.observe(el); });
  }

  /* a text card across the middle of the screen: the clipper moves half as much (never dimmed) */
  if ("IntersectionObserver" in window && cards.length) {
    var crossing = [];
    var middle = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        var at = crossing.indexOf(entry.target);
        if (entry.isIntersecting && at < 0) { crossing.push(entry.target); }
        if (!entry.isIntersecting && at >= 0) { crossing.splice(at, 1); }
      });
      send({ type: "state", calm: crossing.length ? 0.5 : 1 });
    }, { rootMargin: "-45% 0px -45% 0px" });
    cards.forEach(function (card) { middle.observe(card); });
  }

  if (finePointer) {
    var leanQueued = false, lx = 0, ly = 0;
    window.addEventListener("pointermove", function (event) {
      lx = (event.clientX / window.innerWidth) * 2 - 1;
      ly = (event.clientY / window.innerHeight) * 2 - 1;
      if (!leanQueued) {
        leanQueued = true;
        window.requestAnimationFrame(function () {
          leanQueued = false;
          send({ type: "state", leanX: lx, leanY: ly, input: true });
        });
      }
    }, { passive: true });
  }

  /* phones: touch.js reports the tilt at rest; it is not "input", so the idle rocking still fades out */
  window.NavbatLean = function (x, y) { send({ type: "state", leanX: x, leanY: y }); };

  doc.addEventListener("visibilitychange", function () { send({ type: doc.hidden || resting ? "pause" : "resume" }); });

  measure();
  startRenderer();
  update();
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", function () {
    measure();
    var m = sizes();
    m.type = "size";
    send(m);
    update();
  });
  window.addEventListener("load", function () { relayout(); sweep(); });
  if (doc.fonts && doc.fonts.ready) { doc.fonts.ready.then(relayout); }
  if ("ResizeObserver" in window) { new ResizeObserver(relayout).observe(body); }

  /* beat lines: split into words that rise one after another when the beat turns on (CSS transitions) */
  [].slice.call(doc.querySelectorAll("[data-lines]")).forEach(function (line) {
    var words = line.textContent.trim().split(/[ \t\r\n]+/);  /* a no-break space keeps its words together */
    line.textContent = "";
    words.forEach(function (word, i) {
      var span = doc.createElement("span");
      span.className = "w";
      span.style.setProperty("--i", i);
      span.textContent = word;
      line.appendChild(span);
      if (i < words.length - 1) { line.appendChild(doc.createTextNode(" ")); }
    });
  });

  /* facts: count up once when they enter the screen (the final value is already in the markup) */
  function countUp(el) {
    var text = el.getAttribute("data-count"), end = parseFloat(text.replace(/\s/g, "")), decimals = (text.split(".")[1] || "").length;
    if (!isFinite(end) || end <= 0) { return; }
    var begin = null;
    function step(t) {
      if (begin === null) { begin = t; }
      var k = Math.min(1, (t - begin) / 1100);
      var value = end * (1 - Math.pow(1 - k, 3));
      el.textContent = decimals ? value.toFixed(decimals) : String(Math.round(value)).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
      if (k < 1) { window.requestAnimationFrame(step); } else { el.textContent = el.getAttribute("data-show") || text; }
    }
    window.requestAnimationFrame(step);
  }

  /* gallery lightbox: keyboard, swipe, close button */
  var box = doc.getElementById("lb"), thumbs = [].slice.call(doc.querySelectorAll("[data-lightbox]"));
  if (box && thumbs.length) {
    var shown = 0, picture = doc.getElementById("lb-img"), touchX = null, opener = null;
    var show = function (i) {
      shown = (i + thumbs.length) % thumbs.length;
      picture.src = thumbs[shown].getAttribute("href");
    };
    var close = function () { box.hidden = true; picture.removeAttribute("src"); if (opener) { opener.focus(); } };
    thumbs.forEach(function (thumb, i) {
      thumb.addEventListener("click", function (event) {
        event.preventDefault();
        opener = thumb;
        box.hidden = false;
        show(i);
        box.querySelector("[data-lb=close]").focus();
      });
    });
    box.addEventListener("click", function (event) {
      var action = event.target.getAttribute("data-lb");
      if (action === "prev") { show(shown - 1); } else if (action === "next") { show(shown + 1); }
      else if (action === "close" || event.target === box) { close(); }
    });
    doc.addEventListener("keydown", function (event) {
      if (box.hidden) { return; }
      if (event.key === "Escape") { close(); }
      else if (event.key === "ArrowLeft") { show(shown - 1); }
      else if (event.key === "ArrowRight") { show(shown + 1); }
    });
    box.addEventListener("touchstart", function (event) { touchX = event.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (event) {
      if (touchX === null) { return; }
      var dx = event.changedTouches[0].clientX - touchX;
      touchX = null;
      if (Math.abs(dx) > 40) { show(shown + (dx < 0 ? 1 : -1)); }
    });
  }

  /* content: a small rise, never hidden */
  var rising = [].slice.call(doc.querySelectorAll(".rise, .sec"));
  if ("IntersectionObserver" in window) {
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) { return; }
        entry.target.classList.add("is-in");
        var numbers = entry.target.querySelectorAll ? entry.target.querySelectorAll("[data-count]") : [];
        for (var n = 0; n < numbers.length; n++) { countUp(numbers[n]); }
        seen.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -6% 0px" });
    rising.forEach(function (el) { seen.observe(el); });
  } else {
    rising.forEach(function (el) { el.classList.add("is-in"); });
  }
})();
