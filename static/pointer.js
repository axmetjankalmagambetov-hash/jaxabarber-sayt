/* Pointer life for the "motion" page (owner, 2026-11-13: "buttons and cards must move with the mouse").
   Fine pointers only (laptops, desktops); phones keep the CSS :active feedback. prefers-reduced-motion: nothing.
   One pointermove listener, one requestAnimationFrame loop, transforms and CSS variables only.

   [data-magnet]  buttons drift toward the cursor inside a 60 px zone (max 8 px), the label a little more
   [data-tilt]    cards lean toward the cursor (max 6 deg) and lift; a spotlight follows it (--mx, --my)
   .mtop__nav     a pill slides under the hovered link
   cursor         a dot + a lagging ring; over a booking button the ring grows and shows its word */
(function () {
  "use strict";
  var doc = document;
  var media = window.matchMedia;
  if (!media || !media("(hover: hover) and (pointer: fine)").matches || media("(prefers-reduced-motion: reduce)").matches) {
    return;
  }
  doc.documentElement.classList.add("pointer");

  var mx = -100, my = -100, rx = -100, ry = -100, dirty = true;
  var magnets = [].slice.call(doc.querySelectorAll("[data-magnet]"));
  var tilts = [].slice.call(doc.querySelectorAll("[data-tilt]"));

  /* ---- cursor ---- */
  var dot = doc.createElement("i"), ring = doc.createElement("i"), label = doc.createElement("span");
  dot.className = "cur cur--dot"; ring.className = "cur cur--ring"; label.className = "cur__label";
  ring.appendChild(label);
  doc.body.appendChild(ring); doc.body.appendChild(dot);

  doc.addEventListener("pointermove", function (event) {
    mx = event.clientX; my = event.clientY; dirty = true;
    var hit = event.target.closest ? event.target.closest("a, button, summary, [data-tilt]") : null;
    var book = hit && hit.getAttribute && hit.getAttribute("data-e") === "book";
    ring.classList.toggle("is-link", !!hit && !book);
    ring.classList.toggle("is-book", !!book);
    label.textContent = book ? (doc.body.getAttribute("data-book-word") || "") : "";
  }, { passive: true });
  doc.addEventListener("pointerleave", function () { mx = my = -100; dirty = true; });
  doc.addEventListener("pointerdown", function () { ring.classList.add("is-down"); });
  doc.addEventListener("pointerup", function () { ring.classList.remove("is-down"); });

  /* ---- nav pill ---- */
  var nav = doc.querySelector(".mtop__nav");
  if (nav) {
    var pill = doc.createElement("i");
    pill.className = "mtop__pill";
    nav.insertBefore(pill, nav.firstChild);
    [].slice.call(nav.querySelectorAll("a")).forEach(function (link) {
      link.addEventListener("pointerenter", function () {
        pill.style.width = link.offsetWidth + "px";
        pill.style.transform = "translateX(" + link.offsetLeft + "px)";
        pill.classList.add("is-on");
      });
    });
    nav.addEventListener("pointerleave", function () { pill.classList.remove("is-on"); });
  }

  function frame() {
    if (dirty || Math.abs(rx - mx) > 0.3 || Math.abs(ry - my) > 0.3) {
      dirty = false;
      rx += (mx - rx) * 0.18; ry += (my - ry) * 0.18;
      dot.style.transform = "translate3d(" + mx + "px," + my + "px,0)";
      ring.style.transform = "translate3d(" + rx + "px," + ry + "px,0)";

      for (var i = 0; i < magnets.length; i++) {
        var el = magnets[i], box = el.getBoundingClientRect();
        var cx = box.left + box.width / 2, cy = box.top + box.height / 2, dx = mx - cx, dy = my - cy;
        var reach = Math.max(box.width, box.height) / 2 + 60, d = Math.sqrt(dx * dx + dy * dy);
        if (d < reach) {
          var pull = (1 - d / reach) * 0.35;
          var x = Math.max(-8, Math.min(8, dx * pull)), y = Math.max(-8, Math.min(8, dy * pull));
          el.style.setProperty("--tx", x.toFixed(2) + "px"); el.style.setProperty("--ty", y.toFixed(2) + "px");
          el.classList.add("is-near");
        } else if (el.classList.contains("is-near")) {
          el.style.setProperty("--tx", "0px"); el.style.setProperty("--ty", "0px");
          el.classList.remove("is-near");
        }
      }

      for (var j = 0; j < tilts.length; j++) {
        var card = tilts[j], r = card.getBoundingClientRect();
        var inside = mx >= r.left && mx <= r.right && my >= r.top && my <= r.bottom;
        if (inside) {
          var px = (mx - r.left) / r.width, py = (my - r.top) / r.height;
          var max = card.offsetHeight > 360 ? 2 : 6;  /* big cards lean less */
          card.style.setProperty("--rx", ((0.5 - py) * max).toFixed(2) + "deg");
          card.style.setProperty("--ry", ((px - 0.5) * max).toFixed(2) + "deg");
          card.style.setProperty("--mx", (px * 100).toFixed(1) + "%");
          card.style.setProperty("--my", (py * 100).toFixed(1) + "%");
          card.classList.add("is-hot");
        } else if (card.classList.contains("is-hot")) {
          card.style.setProperty("--rx", "0deg"); card.style.setProperty("--ry", "0deg");
          card.classList.remove("is-hot");
        }
      }
    }
    window.requestAnimationFrame(frame);
  }
  window.requestAnimationFrame(frame);
})();
