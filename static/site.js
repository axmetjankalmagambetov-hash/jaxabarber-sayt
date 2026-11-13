/* Marks today's row in the working hours on the visitor's device (Tashkent time). The page is a static file, so it
   cannot know the day when it was built. The word comes from <ul class="week" data-today="..."> (uz / qq / ru). */
(function () {
  "use strict";
  var list = document.querySelector(".week[data-today]");
  if (!list) { return; }
  var rows = list.querySelectorAll("li");
  if (rows.length !== 7) { return; }
  var now;
  try { now = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Tashkent" })); } catch (e) { now = new Date(); }
  var row = rows[(now.getDay() + 6) % 7];  /* Monday = 0 */
  var em = document.createElement("em");
  em.textContent = list.getAttribute("data-today");
  row.classList.add("is-today");
  row.firstElementChild.appendChild(document.createTextNode(" "));
  row.firstElementChild.appendChild(em);
})();

/* Sections on phones (owner, 2026-11-13). Variants for his pick, previewed with ?nav=a|b|c and ?ava=a|b (the page's
   default is on <html data-nav data-ava>): a = chips under the header, b = a "Bo'limlar" button + sheet, c = chips
   that hide while scrolling down. All variants: the chip of the section on screen is marked (scroll-spy). */
(function () {
  "use strict";
  var doc = document, root = doc.documentElement, nav = doc.getElementById("secnav"), bar = doc.getElementById("mtop");
  var params = new URLSearchParams(location.search);
  if (/^[abc]$/.test(params.get("nav") || "")) { root.setAttribute("data-nav", params.get("nav")); }
  if (/^[ab]$/.test(params.get("ava") || "")) { root.setAttribute("data-ava", params.get("ava")); }
  if (!nav || !bar) { return; }
  var links = [].slice.call(nav.querySelectorAll("a"));
  var sections = links.map(function (a) { return doc.querySelector(a.getAttribute("href")); });

  /* b: a button beside the languages opens a sheet with big rows */
  var sheet = null, shade = null;
  var button = doc.createElement("button");
  button.type = "button";
  button.className = "secbtn";
  var word = root.lang === "ru" ? "Разделы" : root.lang === "kaa" ? "Bólimler" : "Boʻlimlar";
  var icon = doc.createElement("span"), label = doc.createElement("span");
  icon.className = "secbtn__icon"; icon.setAttribute("aria-hidden", "true"); icon.textContent = "☰";
  label.className = "secbtn__label"; label.textContent = word;
  button.appendChild(icon); button.appendChild(label);
  button.setAttribute("aria-expanded", "false");
  var right = bar.querySelector(".mtop__right");
  if (right) { right.insertBefore(button, right.firstChild); }
  function closeSheet() {
    if (sheet) { sheet.hidden = true; shade.hidden = true; button.setAttribute("aria-expanded", "false"); }
  }
  button.addEventListener("click", function () {
    if (!sheet) {
      shade = doc.createElement("div"); shade.className = "secshade"; shade.addEventListener("click", closeSheet);
      sheet = doc.createElement("nav"); sheet.className = "secsheet"; sheet.setAttribute("aria-label", word);
      links.forEach(function (a) {
        var copy = a.cloneNode(true);
        copy.addEventListener("click", closeSheet);
        sheet.appendChild(copy);
      });
      doc.body.appendChild(shade); doc.body.appendChild(sheet);
    }
    var open = button.getAttribute("aria-expanded") !== "true";
    sheet.hidden = !open; shade.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
  });
  doc.addEventListener("keydown", function (event) { if (event.key === "Escape") { closeSheet(); } });

  /* scroll-spy: the section across the upper middle of the screen */
  function mark(index) {
    links.forEach(function (a, i) { a.classList.toggle("is-active", i === index); });
    if (sheet) { [].forEach.call(sheet.querySelectorAll("a"), function (a, i) { a.classList.toggle("is-active", i === index); }); }
    var chip = links[index];
    if (chip && nav.scrollWidth > nav.clientWidth) {
      nav.scrollTo({ left: Math.max(0, chip.offsetLeft - 16), behavior: "smooth" });
    }
  }
  if ("IntersectionObserver" in window) {
    var visible = [];
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        var i = sections.indexOf(entry.target);
        var at = visible.indexOf(i);
        if (entry.isIntersecting && at < 0) { visible.push(i); }
        if (!entry.isIntersecting && at >= 0) { visible.splice(at, 1); }
      });
      mark(visible.length ? Math.min.apply(null, visible) : -1);
    }, { rootMargin: "-35% 0px -55% 0px" });
    sections.forEach(function (s) { if (s) { spy.observe(s); } });
  }

  /* c: the chips step aside while scrolling down and come back on the way up */
  /* straight from the scroll event (one read, a class toggle only on change): animation frames stall in some
     in-app browsers */
  var lastY = window.pageYOffset, tucked = false;
  window.addEventListener("scroll", function () {
    if (root.getAttribute("data-nav") !== "c") { return; }
    var y = window.pageYOffset;
    if (Math.abs(y - lastY) < 6) { return; }
    var tuck = y > lastY && y > 200;
    if (tuck !== tucked) { tucked = tuck; bar.classList.toggle("is-tucked", tuck); }
    lastY = y;
  }, { passive: true });
})();

/* The hidden editor's door (owner, 2026-11-13): 3 taps on the round logo within a second, or #tahrir in the address,
   open the editor's login. Visitors download nothing more: static/editor.js loads only then. The real protection is
   the password checked on the server. */
(function () {
  "use strict";
  var doc = document, logo = doc.querySelector(".mtop__me");
  if (!logo || doc.body.hasAttribute("data-editing")) { return; }
  var taps = [], loading = false;
  function open() {
    if (window.NavbatEditor) { window.NavbatEditor.login(); return; }
    if (loading) { return; }
    loading = true;
    var version = doc.body.getAttribute("data-v") ? "?v=" + doc.body.getAttribute("data-v") : "";
    var css = doc.createElement("link");
    css.rel = "stylesheet";
    css.href = "/static/editor.css" + version;
    doc.head.appendChild(css);
    var script = doc.createElement("script");
    script.src = "/static/editor.js" + version;
    script.onload = function () { loading = false; window.NavbatEditor.login(); };
    script.onerror = function () { loading = false; };
    doc.head.appendChild(script);
  }
  logo.addEventListener("click", function (event) {
    var now = Date.now();
    taps = taps.filter(function (t) { return now - t < 1000; });
    taps.push(now);
    if (taps.length > 1) { event.preventDefault(); }  /* taps 2-3 never scroll the page away */
    if (taps.length >= 3) { taps = []; open(); }
  });
  if (location.hash === "#tahrir") { open(); }
})();
