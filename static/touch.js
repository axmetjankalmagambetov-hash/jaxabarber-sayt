/* Touch life for phones (owner, 2026-11-13: "the buttons move nicely on the computer, but people use phones").
   The phone side of pointer.js: coarse pointers only, nothing with prefers-reduced-motion. Transforms and opacity only,
   passive listeners, no layout reads in loops (one rect read per press).

   press      buttons, service rows and cards answer a press with a red ripple from the finger (CSS .ripple)
   booking    a short vibration on Android when a booking button is pressed (not on iOS: no API there)
   clipper    the clipper leans toward the finger while it drags, and on Android follows the phone's tilt
              (deviceorientation without a permission prompt; iOS asks for permission, so it is skipped there)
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
  doc.addEventListener("touchmove", function (event) {
    var t = event.touches[0];
    if (t) { lean((t.clientX / window.innerWidth) * 2 - 1, (t.clientY / window.innerHeight) * 2 - 1); }
  }, { passive: true });
  doc.addEventListener("touchend", function () { lean(0, 0); }, { passive: true });

  var needsPermission = window.DeviceOrientationEvent && typeof window.DeviceOrientationEvent.requestPermission === "function";
  if (window.DeviceOrientationEvent && !needsPermission) {
    var rest = null;
    window.addEventListener("deviceorientation", function (event) {
      if (event.gamma === null || event.beta === null) { return; }
      if (rest === null) { rest = event.beta; }           /* however the phone is held, that is "straight" */
      rest += (event.beta - rest) * 0.01;                  /* and it slowly follows a new grip */
      lean(event.gamma / 25, (event.beta - rest) / 25);
    }, { passive: true });
  }
})();
