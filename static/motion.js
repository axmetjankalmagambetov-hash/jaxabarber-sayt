/* "Motion" salon page: the clipper video as an image sequence, drawn on a canvas fixed behind the whole page and
   scrubbed by scroll (no library).

   Frames: <base>/{s,m,d}/NNN.{avif,webp} (tools/video_to_frames.py). The 480 px set "s" loads first for every frame
   so the page is scrubbable at once; then the sharp set ("m" 1080 px for phones, "d" 1440 px for large screens,
   chosen by the DRAWN size in device pixels) fills in, frames near the current position first.
   Drawing: neighbour frames are blended by the fractional position (no jumps at any scroll speed); the progress
   follows the scroll through a soft spring (a small swing back when the thumb stops); at rest the clipper rocks
   gently; on a laptop it leans toward the pointer.
   No JS / reduced motion / save-data: the page stays a normal static page (see motion.css). */
(function () {
  "use strict";
  var doc = document, root = doc.documentElement, body = doc.body;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var conn = navigator.connection || {};
  var track = doc.getElementById("hero"), canvas = doc.getElementById("seq");

  if (reduce || conn.saveData || !track || !canvas || !canvas.getContext) { return; }

  var total = parseInt(body.getAttribute("data-frames"), 10) || 0, base = body.getAttribute("data-base");
  var version = body.getAttribute("data-v") ? "?v=" + body.getAttribute("data-v") : "";
  if (!total || !base) { return; }
  root.classList.add("js");

  var ctx = canvas.getContext("2d"), load = doc.getElementById("load");
  var beats = [].slice.call(doc.querySelectorAll(".beat")), fab = doc.getElementById("fab"), bar = doc.getElementById("mtop");
  var finalCall = doc.getElementById("final"), cards = [].slice.call(doc.querySelectorAll(".sheet > *"));
  var preview = new Array(total), sharp = new Array(total), sharpSet = "m", ext = "webp";
  var width = 0, height = 0, ratio = 1, phone = window.innerWidth <= 760;
  var target = 0, current = 0, velocity = 0, lastKey = "", lastTick = 0, lastScroll = 0, idle = 0;
  var pointerX = 0, pointerY = 0, leanX = 0, leanY = 0;
  var INK = "#0a0a0b", ACCENT = "229,36,59";

  function pad(n) { return (n < 10 ? "00" : n < 100 ? "0" : "") + n; }
  function clamp(x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
  function now() { return window.performance && performance.now ? performance.now() : Date.now(); }

  function drawSize() {
    return phone ? Math.min(width * 1.18, height * 0.62) : Math.min(height * 0.9, width * 0.56);
  }

  function resize() {
    phone = window.innerWidth <= 760;
    ratio = Math.min(window.devicePixelRatio || 1, 2);
    width = canvas.clientWidth; height = canvas.clientHeight;
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    lastKey = "";
  }

  /* the best loaded picture for frame i: the sharp one, else the preview, else the nearest loaded preview */
  function frameAt(i) {
    if (sharp[i] && sharp[i].ok) { return sharp[i].img; }
    if (preview[i] && preview[i].ok) { return preview[i].img; }
    for (var d = 1; d < total; d++) {
      if (preview[i - d] && preview[i - d].ok) { return preview[i - d].img; }
      if (preview[i + d] && preview[i + d].ok) { return preview[i + d].img; }
    }
    return null;
  }

  /* frame position (float) for a progress p: the hero plays once (0..1), then runs back and forth behind the page */
  function position(p) {
    var last = total - 1;
    if (p <= 1) { return Math.max(0, p) * last; }
    var x = p * last, lap = Math.floor(x / last), rest = x - lap * last;
    return lap % 2 ? last - rest : rest;
  }

  /* behind the content the picture also turns and breathes, so the same frames never look the same twice */
  function drift(p) {
    if (p <= 1) { return { angle: 0, scale: 1 }; }
    var q = p - 1;
    return { angle: 0.14 * Math.sin(q * 1.9) + 0.06 * Math.sin(q * 4.3), scale: 1 + 0.07 * Math.sin(q * 1.4) };
  }

  function draw(x, middle, ring, grow, move) {
    var i0 = Math.floor(x), i1 = Math.min(total - 1, i0 + 1), a = x - i0;
    var img0 = frameAt(i0), img1 = a > 0.02 ? frameAt(i1) : null;
    if (!img0) { return false; }
    var size = drawSize() * move.scale;
    var cx = width * (phone ? 0.5 : 0.66 - 0.16 * middle) + leanX * 14, cy = height * (phone ? 0.36 + 0.14 * middle : 0.5) + leanY * 10;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = INK;
    ctx.fillRect(0, 0, width, height);
    var glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 0.62);  /* a soft red light behind the clipper */
    glow.addColorStop(0, "rgba(" + ACCENT + ",0.20)");
    glow.addColorStop(1, "rgba(" + ACCENT + ",0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);
    ctx.translate(cx, cy);
    ctx.rotate(move.angle + leanX * 0.05);
    ctx.drawImage(img0, -size / 2, -size / 2, size, size);
    if (img1 && img1 !== img0) {  /* blend the next frame in: no visible jump between frames */
      ctx.globalAlpha = a;
      ctx.drawImage(img1, -size / 2, -size / 2, size, size);
      ctx.globalAlpha = 1;
    }
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    if (ring > 0.01) {  /* the accent ring around the last beat */
      ctx.beginPath();
      ctx.arc(cx, cy, Math.min(size * 0.44, width * 0.46) * grow, 0, Math.PI * 2);
      ctx.lineWidth = Math.max(1.5, size / 300);
      ctx.strokeStyle = "rgba(" + ACCENT + "," + (0.9 * ring).toFixed(3) + ")";
      ctx.shadowColor = "rgba(" + ACCENT + "," + (0.7 * ring).toFixed(3) + ")";
      ctx.shadowBlur = size / 30;
      ctx.stroke();
      ctx.shadowBlur = 0;
    }
    return true;
  }

  /* 0..1 over the hero, then it keeps growing down the page */
  function progress() {
    var span = track.offsetHeight - window.innerHeight;
    var p = span > 0 ? (window.pageYOffset - track.offsetTop) / span : 0;
    return p < 0 ? 0 : p;
  }

  function showBeats(p) {
    for (var i = 0; i < beats.length; i++) {
      var from = parseFloat(beats[i].getAttribute("data-from")), to = parseFloat(beats[i].getAttribute("data-to"));
      var o = clamp(Math.min((p - from) / 0.05, (to - p) / 0.05));
      beats[i].style.setProperty("--o", o.toFixed(3));
      beats[i].classList.toggle("is-on", o > 0.5);
    }
  }

  /* safety net: anything on screen is shown even if an IntersectionObserver callback never came (in-app browsers) */
  var paints = 0;
  function sweep() {
    var pending = doc.querySelectorAll(".rise:not(.is-in)");
    for (var i = 0; i < pending.length; i++) {
      var r = pending[i].getBoundingClientRect();
      if (r.top < window.innerHeight && r.bottom > 0) { pending[i].classList.add("is-in"); }
    }
  }

  /* a text card in the middle of the screen: the clipper moves half as much (never dimmed) */
  function overCard() {
    var middle = window.innerHeight / 2;
    for (var i = 0; i < cards.length; i++) {
      var box = cards[i].getBoundingClientRect();
      if (box.top < middle + 60 && box.bottom > middle - 60) { return true; }
    }
    return false;
  }

  function paint(t) {
    if (++paints % 12 === 0) { sweep(); }
    var p = Math.max(0, current);
    var calm = overCard() ? 0.5 : 1;
    var middle = clamp((p - 0.9) / 0.25);
    var leave = clamp((p - 1.0) / 0.16);
    var ring = clamp((p - 0.86) / 0.12) * (1 - leave), grow = 1 + 1.8 * leave * leave;
    var move = drift(p);
    move.angle *= calm;
    move.scale = 1 + (move.scale - 1) * calm;
    /* at rest the clipper rocks around where it stopped: a few frames forward and back */
    var rock = idle * 3.5 * Math.sin((t || 0) / 520) * calm;
    var x = Math.max(0, Math.min(total - 1, position(p) + rock));
    var key = x.toFixed(2) + "|" + middle.toFixed(3) + "|" + ring.toFixed(2) + "|" + grow.toFixed(2) + "|"
      + move.angle.toFixed(3) + "|" + leanX.toFixed(3) + leanY.toFixed(3);
    if (key !== lastKey && draw(x, middle, ring, grow, move)) { lastKey = key; }
    showBeats(p);
    if (fab) {  /* hidden while another booking button is on screen: the hero's first screen, the last beat, the final call */
      var atFinal = finalCall && finalCall.getBoundingClientRect().top < window.innerHeight * 0.8;
      fab.classList.toggle("is-on", !atFinal && ((p > 0.14 && target < 0.74) || target >= 1.08));
    }
    if (bar) { bar.classList.toggle("is-solid", target >= 1); }
  }

  function tick(t) {
    var stamp = t || now();
    lastTick = stamp;
    target = progress();
    /* under-damped spring: follows the scroll, overshoots a little and swings back when the thumb stops */
    velocity += (target - current) * 0.075;
    velocity *= 0.72;
    current += velocity;
    if (Math.abs(target - current) < 0.0002 && Math.abs(velocity) < 0.0002) { current = target; velocity = 0; }
    var resting = stamp - lastScroll > 1500;
    idle += ((resting ? 1 : 0) - idle) * (resting ? 0.02 : 0.2);
    leanX += (pointerX - leanX) * 0.06;
    leanY += (pointerY - leanY) * 0.06;
    paint(stamp);
    window.requestAnimationFrame(tick);
  }

  /* animation frames can stall (a background tab, an in-app browser under load): then follow the scroll directly */
  function onScroll() {
    var t = now();
    lastScroll = t;
    if (t - lastTick > 250) { target = current = progress(); velocity = 0; paint(t); sweep(); }
  }

  if (finePointer) {
    window.addEventListener("pointermove", function (event) {
      pointerX = (event.clientX / window.innerWidth) * 2 - 1;
      pointerY = (event.clientY / window.innerHeight) * 2 - 1;
    }, { passive: true });
  }

  /* lossy frames shift the flat background by a shade: paint the canvas with the frame's own corner colour */
  function matchInk(img) {
    try {
      var probe = doc.createElement("canvas");
      probe.width = probe.height = 1;
      var pc = probe.getContext("2d");
      pc.drawImage(img, 0, 0, 2, 2, 0, 0, 1, 1);
      var d = pc.getImageData(0, 0, 1, 1).data;
      INK = "rgb(" + d[0] + "," + d[1] + "," + d[2] + ")";
      body.style.background = INK;
    } catch (e) { /* keep the default */ }
  }

  function fetchFrame(list, folder, index, done) {
    var img = new Image();
    list[index] = { img: img, ok: false };
    img.decoding = "async";
    img.onload = function () {
      list[index].ok = true;
      lastKey = "";
      if (done) { done(img); }
      onScroll();
    };
    img.src = base + "/" + folder + "/" + pad(index) + "." + ext + version;
  }

  /* every 4th frame first: the whole story is scrubbable early, the rest fills in */
  function spread(count) {
    var order = [], i;
    for (i = 0; i < count; i += 4) { order.push(i); }
    for (i = 0; i < count; i++) { if (i % 4) { order.push(i); } }
    return order;
  }

  /* sharp frames: those near the current position first, a few at a time so the preview set is never starved */
  function fetchSharp() {
    var centre = Math.round(position(progress())), order = [];
    for (var d = 0; d < total; d++) {
      if (centre + d < total) { order.push(centre + d); }
      if (d && centre - d >= 0) { order.push(centre - d); }
    }
    var next = 0, running = 0;
    function pump() {
      while (running < 6 && next < order.length) {
        running++;
        fetchFrame(sharp, sharpSet, order[next++], function () { running--; pump(); });
      }
    }
    pump();
  }

  function start() {
    resize();
    var device = drawSize() * ratio;
    sharpSet = device > 1150 ? "d" : "m";
    var loaded = 0;
    spread(total).forEach(function (i) {
      fetchFrame(preview, "s", i, function (img) {
        loaded++;
        if (loaded === 1) { matchInk(img); }
        if (load) {
          load.style.width = (loaded / total * 100) + "%";
          if (loaded === total) { load.style.opacity = "0"; }
        }
        if (loaded === total) { fetchSharp(); }
      });
    });
    window.addEventListener("resize", function () { resize(); onScroll(); });
    window.addEventListener("scroll", onScroll, { passive: true });
    window.requestAnimationFrame(tick);
  }

  /* AVIF when the browser decodes it (smaller and sharper), WebP otherwise */
  var probe = new Image();
  probe.onload = function () { ext = probe.width === 1 ? "avif" : "webp"; start(); };
  probe.onerror = function () { ext = "webp"; start(); };
  probe.src = "data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAIQAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAAAQAAAAEAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAAKW1kYXQSAAoIGAAGiAhoNCAyExlHh4Yhh5555oAAAJBAyRxhQr4=";

  /* beat lines: split into words that rise one after another (driven by the beat's --o) */
  [].slice.call(doc.querySelectorAll("[data-lines]")).forEach(function (line) {
    var words = line.textContent.trim().split(/\s+/);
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
  window.addEventListener("load", sweep);

  /* facts: count up once when they enter the screen (the final value is already in the markup) */
  function countUp(el) {
    var text = el.getAttribute("data-count"), end = parseFloat(text.replace(/\s/g, "")), decimals = (text.split(".")[1] || "").length;
    if (!isFinite(end) || end <= 0) { return; }
    var begin = null;
    function step(t) {
      if (begin === null) { begin = t; }
      var k = Math.min(1, (t - begin) / 1100);
      var value = end * (1 - Math.pow(1 - k, 3));
      el.textContent = decimals ? value.toFixed(decimals) : String(Math.round(value)).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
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
  var rising = [].slice.call(doc.querySelectorAll(".rise"));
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
