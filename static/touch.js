/* Touch life for phones (owner, 2026-11-13: "the buttons move nicely on the computer, but people use phones").
   The phone side of pointer.js: coarse pointers only, nothing with prefers-reduced-motion. Transforms and opacity only,
   passive listeners, no layout reads in loops (one rect read per press).

   press      buttons, service rows and cards answer a press with a red ripple from the finger (CSS .ripple)
   booking    a short vibration on Android when a booking button is pressed (not on iOS: no API there)
   clipper    no finger lean (a finger on a phone means scrolling); on Android the clipper follows the phone's tilt
              only while the page rests, filtered, with a dead zone (no permission prompt; skipped on iOS)
   Cards settle in with a light 3D turn by CSS scroll-driven animations (motion.css); nothing is hidden. */
(function () {
  "use strict";
  var doc = document, media = window.matchMedia;
  if (!media || !media("(pointer: coarse)").matches || media("(prefers-reduced-motion: reduce)").matches) { return; }
  doc.documentElement.classList.add("touch");

  var PRESSABLE = ".btn, .svc__go, .svc__row, .tile:not(.tile--photo), .step, .rev, .faq__item summary, .fab, .mtop__nav a, .social__item";
  doc.addEventListener("pointerdown", function (event) {
    if (event.pointerType === "mouse" || !event.target.closest) { return; }
    var target = event.target.closest(PRESSABLE);
    if (!target || target.closest("[data-editing] [data-edit]")) { return; }
    var box = target.getBoundingClientRect(), size = Math.max(box.width, box.height) * 2.2;
    var ripple = doc.createElement("i");
    ripple.className = "ripple";
    ripple.setAttribute("aria-hidden", "true");
    ripple.style.width = ripple.style.height = size + "px";
    ripple.style.left = (event.clientX - box.left - size / 2) + "px";
    ripple.style.top = (event.clientY - box.top - size / 2) + "px";
    target.classList.add("has-ripple");
    target.appendChild(ripple);
    ripple.addEventListener("animationend", function () { ripple.remove(); });
  }, { passive: true });
  /* on click, not on press: a phone grants vibration only after the finger is lifted */
  doc.addEventListener("click", function (event) {
    var book = event.target.closest && event.target.closest("[data-e=book], .fab");
    if (book && navigator.vibrate && !book.closest("[data-editing] [data-edit]")) {
      try { navigator.vibrate(8); } catch (e) { /* some browsers refuse */ }
    }
  });

  /* the clipper: finger drag and phone tilt -> a lean message for the renderer (via motion.js) */
  var send = function (x, y) {
    if (window.NavbatLean) { window.NavbatLean(x, y); }
  };
  var lastX = 0, lastY = 0;
  function lean(x, y) {
    x = Math.max(-1, Math.min(1, x)); y = Math.max(-1, Math.min(1, y));
    if (Math.abs(x - lastX) + Math.abs(y - lastY) < 0.03) { return; }
    lastX = x; lastY = y;
    send(x, y);
  }
  /* owner, 2026-11-14: the clipper moved against the swipe. A finger on a phone means scrolling, so it no longer leans
     the clipper; the tilt works only while the page rests, low-pass filtered, with a dead zone (?harakat=eski: old way) */
  var legacy = new URLSearchParams(location.search).get("harakat") === "eski";
  var scrolling = false, touching = false, settle = 0;
  function moving() {
    scrolling = true;
    clearTimeout(settle);
    settle = setTimeout(function () { scrolling = false; }, 300);
    lean(0, 0);
  }
  window.addEventListener("scroll", function () { if (!legacy) { moving(); } }, { passive: true });
  doc.addEventListener("touchstart", function () { touching = true; }, { passive: true });
  doc.addEventListener("touchend", function () { touching = false; if (legacy) { lean(0, 0); } }, { passive: true });
  if (legacy) {
    doc.addEventListener("touchmove", function (event) {
      var t = event.touches[0];
      if (t) { lean((t.clientX / window.innerWidth) * 2 - 1, (t.clientY / window.innerHeight) * 2 - 1); }
    }, { passive: true });
  }

  var needsPermission = window.DeviceOrientationEvent && typeof window.DeviceOrientationEvent.requestPermission === "function";
  if (window.DeviceOrientationEvent && !needsPermission) {
    var rest = null, gx = 0, gy = 0, last = 0;
    window.addEventListener("deviceorientation", function (event) {
      if (event.gamma === null || event.beta === null) { return; }
      if (rest === null) { rest = event.beta; }           /* however the phone is held, that is "straight" */
      rest += (event.beta - rest) * 0.01;                  /* and it slowly follows a new grip */
      if (legacy) { lean(event.gamma / 25, (event.beta - rest) / 25); return; }
      var t = Date.now(), k = last ? Math.min(1, (t - last) / 400) : 1;  /* low-pass, ~400 ms */
      last = t;
      gx += (event.gamma - gx) * k;
      gy += (event.beta - rest - gy) * k;
      if (scrolling || touching) { return; }               /* the page moves: no lean at all */
      function dead(v) { return Math.abs(v) < 2 ? 0 : v - (v > 0 ? 2 : -2); }  /* a still hand does nothing */
      lean(dead(gx) / 25, dead(gy) / 25);
    }, { passive: true });
  }
})();
