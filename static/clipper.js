/* The clipper renderer (owner, 2026-11-13: "the clipper freezes when the headings pass; that is the main thing").

   It runs in a Worker with an OffscreenCanvas when the browser can (motion.js decides), so layout, fonts or a busy
   in-app browser on the main thread can no longer stop it; otherwise the same code runs on the main thread.
   Rules that keep it smooth:
   - only DECODED ImageBitmaps are drawn (fetch -> createImageBitmap at the drawn size); a frame that is not ready yet
     is replaced by the nearest ready one, never waited for;
   - memory is bounded: every preview frame stays decoded (small), sharp frames live in a window around the current
     position (prefetched in the scroll direction) and are closed when they leave it;
   - one clearRect + 1-2 drawImage + a pre-rendered glow per frame, and only when something changed; the loop sleeps
     when nothing moves; idle rocking runs at 30 fps on phones and fades out after 20 s without input.

   Messages from motion.js: init {canvas, base, total, version, width, height, ratio, phone},
   size {width, height, ratio, phone}, state {p?, calm?, finalTop?, leanX?, leanY?, input?}, pause, resume.
   Messages to motion.js: progress {loaded, total}, ready {ext}. */
(function (scope) {
  "use strict";

  function now() { return scope.performance && performance.now ? performance.now() : Date.now(); }
  function clamp(x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
  function pad(n) { return (n < 10 ? "00" : n < 100 ? "0" : "") + n; }
  function smooth(x) { x = clamp(x); return x * x * (3 - 2 * x); }

  var AVIF = "AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAIQAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAAAQAAAAEAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAAKW1kYXQSAAoIGAAGiAhoNCAyExlHh4Yhh5555oAAAJBAyRxhQr4=";

  function create(canvas, o, post) {
    var ctx = canvas.getContext("2d");
    var total = o.total, base = o.base, version = o.version ? "?v=" + o.version : "";
    var raf = scope.requestAnimationFrame ? function (f) { scope.requestAnimationFrame(f); }
      : function (f) { setTimeout(function () { f(now()); }, 16); };
    var W = 1, H = 1, ratio = 1, phone = false;
    var target = 0, current = 0, velocity = 0, idle = 0, lastScroll = -1e9, lastInput = now();
    var calmTo = 1, calm = 1, leanToX = 0, leanToY = 0, leanX = 0, leanY = 0, finalTop = 1e9, finalK = 0;
    var previews = new Array(total), sharp = {}, sharpCount = 0, inflight = {}, queue = [], running = 0;
    var previewSize = 320, sharpSize = 1080, sharpSet = "m", sharpExt = "webp", cap = 16, sharpOn = false;
    var loaded = 0, scheduled = false, paused = false, lastKey = "", dirty = true, skip = false, centre = -99;
    var glow = makeGlow();

    function makeGlow() {
      var size = 256, g = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(size, size)
        : scope.document.createElement("canvas");
      g.width = g.height = size;
      var c = g.getContext("2d"), r = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
      r.addColorStop(0, "rgba(229,36,59,0.20)");
      r.addColorStop(0.55, "rgba(229,36,59,0.08)");
      r.addColorStop(1, "rgba(229,36,59,0)");
      c.fillStyle = r;
      c.fillRect(0, 0, size, size);
      return g;
    }

    function drawSize() { return phone ? Math.min(W * 1.18, H * 0.62) : Math.min(H * 0.9, W * 0.56); }

    /* decoded sizes follow the DRAWN size in device pixels; the sharp window follows the memory budget */
    function plan() {
      var device = drawSize() * ratio * 1.08;
      sharpSet = device > 1150 ? "d" : "m";
      var size = Math.round(Math.min(sharpSet === "d" ? 1440 : 1080, device));
      if (Math.abs(size - sharpSize) / sharpSize > 0.25) { dropSharp(); }
      sharpSize = size;
      previewSize = Math.round(Math.max(200, Math.min(480, device * 0.5)));
      var budget = (phone ? 120 : 220) * 1048576;
      var previewBytes = previewSize * previewSize * 4 * total;
      cap = Math.max(8, Math.min(48, Math.floor((budget - previewBytes) / (sharpSize * sharpSize * 4))));
    }

    function size(m) {
      W = Math.max(1, m.width); H = Math.max(1, m.height); ratio = m.ratio || 1; phone = !!m.phone;
      var cw = Math.round(W * ratio), ch = Math.round(H * ratio);
      if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }  /* a resize clears it */
      if (ctx.imageSmoothingQuality) { ctx.imageSmoothingQuality = "high"; }
      plan();
      lastKey = ""; wake();
    }

    function decode(blob, px) {
      if (!scope.createImageBitmap) { return Promise.reject(new Error("no createImageBitmap")); }
      return scope.createImageBitmap(blob, { resizeWidth: px, resizeHeight: px, resizeQuality: "high" })
        .catch(function () { return scope.createImageBitmap(blob); });
    }

    function fetchBitmap(folder, index, ext, px) {
      return fetch(base + "/" + folder + "/" + pad(index) + "." + ext + version)
        .then(function (r) { if (!r.ok) { throw new Error(r.status); } return r.blob(); })
        .then(function (blob) { return decode(blob, px); });
    }

    /* ---- previews: every 4th frame first, so the whole story is scrubbable early ---- */
    function loadPreviews() {
      var order = [], i, next = 0, busy = 0;
      for (i = 0; i < total; i += 4) { order.push(i); }
      for (i = 0; i < total; i++) { if (i % 4) { order.push(i); } }
      function pump() {
        while (busy < 4 && next < order.length) {
          busy++;
          (function (index) {
            fetchBitmap("s", index, "webp", previewSize).then(function (bmp) {
              previews[index] = bmp;
              if (Math.abs(index - Math.round(position(current))) < 3) { dirty = true; }
            }).catch(function () { /* the nearest other frame is drawn */ }).then(function () {
              busy--; loaded++;
              if (loaded % 6 === 0 || loaded === total) { post({ type: "progress", loaded: loaded, total: total }); }
              if (loaded === 1 || loaded === total) { dirty = true; }
              if (loaded === Math.min(total, 24)) { startSharp(); }
              wake(); pump();
            });
          })(order[next++]);
        }
      }
      pump();
    }

    /* ---- sharp frames: pick the format that DECODES faster here (bytes matter less than smoothness) ---- */
    function startSharp() {
      var probe = new Blob([Uint8Array.from(atob(AVIF), function (c) { return c.charCodeAt(0); })], { type: "image/avif" });
      scope.createImageBitmap(probe).then(function (bmp) { bmp.close(); return true; }, function () { return false; })
        .then(function (avif) {
          if (!avif) { return "webp"; }
          var timing = {};
          function time(ext) {
            return fetch(base + "/" + sharpSet + "/000." + ext + version).then(function (r) { return r.blob(); })
              .then(function (blob) {
                var t = now();
                return decode(blob, sharpSize).then(function (bmp) { timing[ext] = now() - t; bmp.close(); });
              });
          }
          return time("webp").then(function () { return time("avif"); })
            .then(function () { return timing.avif < timing.webp * 0.9 ? "avif" : "webp"; }, function () { return "webp"; });
        })
        .then(function (ext) { sharpExt = ext; sharpOn = true; post({ type: "ready", ext: ext }); refill(true); });
    }

    function dropSharp() {
      for (var k in sharp) { if (sharp[k]) { sharp[k].close(); } }
      sharp = {}; sharpCount = 0; queue = []; inflight = {};
    }

    /* the window: the current frame, then mostly ahead in the direction of travel */
    function refill(force) {
      if (!sharpOn) { return; }
      var c = Math.round(position(current));
      if (!force && Math.abs(c - centre) < 2) { return; }
      centre = c;
      var dir = velocity < 0 ? -1 : 1, ahead = Math.ceil(cap * 0.65), behind = cap - ahead - 1;
      var want = [c], seen = {}, a = 0, b = 0;
      seen[c] = true;
      for (var d = 1; want.length < cap && d < total; d++) {
        var f = c + dir * d, r = c - dir * d;
        if (a < ahead && f >= 0 && f < total && !seen[f]) { want.push(f); seen[f] = true; a++; }
        if (b < behind && r >= 0 && r < total && !seen[r]) { want.push(r); seen[r] = true; b++; }
        if (f >= total && r < 0) { break; }
      }
      for (var k in sharp) {  /* evict what left the window */
        if (!seen[k] && sharp[k]) { sharp[k].close(); delete sharp[k]; sharpCount--; }
      }
      queue = want.filter(function (i) { return !sharp[i] && !inflight[i]; });
      pumpSharp();
    }

    function pumpSharp() {
      var limit = phone ? 2 : 3;
      while (running < limit && queue.length) {
        var index = queue.shift();
        if (sharp[index] || inflight[index]) { continue; }
        running++; inflight[index] = true;
        (function (i, setAtStart, sizeAtStart) {
          fetchBitmap(sharpSet, i, sharpExt, sharpSize).then(function (bmp) {
            if (setAtStart !== sharpSet || sizeAtStart !== sharpSize || !inflight[i]) { bmp.close(); return; }
            sharp[i] = bmp; sharpCount++;
            if (Math.abs(i - position(current)) < 2) { dirty = true; wake(); }
          }).catch(function () {}).then(function () {
            delete inflight[i]; running--; pumpSharp();
          });
        })(index, sharpSet, sharpSize);
      }
    }

    function frameAt(i) {
      if (sharp[i]) { return sharp[i]; }
      if (previews[i]) { return previews[i]; }
      for (var d = 1; d < total; d++) {
        if (previews[i - d]) { return previews[i - d]; }
        if (previews[i + d]) { return previews[i + d]; }
      }
      return null;
    }

    /* frame position (float): the hero plays once (0..1), then runs back and forth behind the page */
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

    function paint(t) {
      var p = Math.max(0, current);
      var middle = clamp((p - 0.9) / 0.25), leave = clamp((p - 1.0) / 0.16);
      var ring = clamp((p - 0.86) / 0.12) * (1 - leave), grow = 1 + 1.8 * leave * leave;
      var move = drift(p);
      move.angle *= calm; move.scale = 1 + (move.scale - 1) * calm;
      var fade = clamp(1 - (t - lastInput - 20000) / 3000);
      var rock = idle * fade * 3.5 * Math.sin(t / 520) * calm;
      var x = Math.max(0, Math.min(total - 1, position(p) + rock));
      var size = drawSize() * move.scale * (1 - 0.3 * finalK);
      var cx = W * (phone ? 0.5 : 0.66 - 0.16 * middle) + leanX * 14;
      var cy = H * (phone ? 0.36 + 0.14 * middle : 0.5) + leanY * 10;
      /* the final call: the clipper rides above it and leaves the text on clear black (owner, 2026-11-13) */
      if (finalK > 0) { cy += (Math.min(cy, finalTop - size * 0.45) - cy) * finalK; }
      var key = x.toFixed(2) + "|" + cx.toFixed(1) + "|" + cy.toFixed(1) + "|" + size.toFixed(1) + "|"
        + move.angle.toFixed(4) + "|" + ring.toFixed(3) + "|" + grow.toFixed(3) + "|" + (leanX * 0.05).toFixed(4);
      if (key === lastKey && !dirty) { return; }
      var i0 = Math.floor(x), i1 = Math.min(total - 1, i0 + 1), a = x - i0;
      var img0 = frameAt(i0), img1 = a > 0.02 ? frameAt(i1) : null;
      if (!img0) { return; }
      lastKey = key; dirty = false;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.globalAlpha = 1;
      ctx.translate(cx, cy);
      ctx.rotate(move.angle + leanX * 0.05);
      /* the frames' background IS the page black and their edges fade into it (tools/video_to_frames.py), so a
         rotated frame meets the page with no visible square */
      ctx.drawImage(img0, -size / 2, -size / 2, size, size);
      if (img1 && img1 !== img0) {  /* blend the next frame in: no visible jump between frames */
        ctx.globalAlpha = a;
        ctx.drawImage(img1, -size / 2, -size / 2, size, size);
        ctx.globalAlpha = 1;
      }
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      /* a soft red light around the clipper: "lighten" keeps the brighter of the two, so it only lights the black
         around the clipper (and its darkest parts a little), never covers it */
      var g = size * 0.62;
      ctx.globalCompositeOperation = "lighten";
      ctx.drawImage(glow, cx - g, cy - g, g * 2, g * 2);
      ctx.globalCompositeOperation = "source-over";
      if (ring > 0.01) {  /* the accent ring around the last beat */
        ctx.beginPath();
        ctx.arc(cx, cy, Math.min(size * 0.44, W * 0.46) * grow, 0, Math.PI * 2);
        ctx.lineWidth = Math.max(1.5, size / 300);
        ctx.strokeStyle = "rgba(229,36,59," + (0.9 * ring).toFixed(3) + ")";
        ctx.shadowColor = "rgba(229,36,59," + (0.7 * ring).toFixed(3) + ")";
        ctx.shadowBlur = size / 30;
        ctx.stroke();
        ctx.shadowBlur = 0;
      }
    }

    function tick(t) {
      scheduled = false;
      if (paused) { return; }
      /* under-damped spring: follows the scroll, overshoots a little and swings back when the thumb stops */
      velocity += (target - current) * 0.075;
      velocity *= 0.72;
      current += velocity;
      if (Math.abs(target - current) < 0.0002 && Math.abs(velocity) < 0.0002) { current = target; velocity = 0; }
      var resting = t - lastScroll > 1500;
      idle += ((resting ? 1 : 0) - idle) * (resting ? 0.02 : 0.2);
      var finalTo = finalTop < H ? smooth((H - finalTop) / (H * 0.6)) : 0;
      var moves = Math.abs(leanToX - leanX) + Math.abs(leanToY - leanY) + Math.abs(calmTo - calm) + Math.abs(finalTo - finalK);
      leanX += (leanToX - leanX) * 0.06; leanY += (leanToY - leanY) * 0.06;
      calm += (calmTo - calm) * 0.08; finalK += (finalTo - finalK) * 0.2;
      var rocking = idle > 0.001 && t - lastInput < 23000;
      var busy = velocity !== 0 || moves > 0.0005 || dirty;
      refill(false);
      /* phones: the idle rocking alone is drawn at 30 fps (half the work, the eye does not see it) */
      skip = !busy && rocking && phone ? !skip : false;
      if (!skip) { paint(t); }
      if (busy || rocking || loaded < total) { wake(); }
    }

    function wake() {
      if (!scheduled && !paused) { scheduled = true; raf(tick); }
    }

    function state(m) {
      var t = now();
      if (typeof m.p === "number" && m.p !== target) { target = m.p; lastScroll = t; }
      if (typeof m.calm === "number") { calmTo = m.calm; }
      if (typeof m.finalTop === "number") { finalTop = m.finalTop; }
      if (typeof m.leanX === "number") { leanToX = m.leanX; leanToY = m.leanY || 0; }
      if (m.input) { lastInput = t; }
      wake();
    }

    size(o);
    if (typeof o.p === "number") { target = current = o.p; }
    loadPreviews();
    return {
      size: size,
      state: state,
      pause: function () { paused = true; },
      resume: function () { paused = false; lastInput = now(); dirty = true; wake(); }
    };
  }

  if (typeof WorkerGlobalScope !== "undefined" && scope instanceof WorkerGlobalScope) {
    var renderer = null;
    scope.onmessage = function (event) {
      var m = event.data;
      if (m.type === "init") {
        renderer = create(m.canvas, m, function (msg) { scope.postMessage(msg); });
      } else if (renderer && renderer[m.type]) {
        renderer[m.type](m);
      }
    };
  } else {
    scope.NavbatClipper = { create: create };
  }
})(self);
